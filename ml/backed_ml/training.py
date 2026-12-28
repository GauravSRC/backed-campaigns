"""Fit and freeze next-post regressors. No calibration or test outcomes in model choice."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import lightgbm as lgb
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

OBSERVED = "observed_post_with_outcome"
PARTITIONS = ("train", "tune", "calibration", "test")


def split_events(events):
    """Fail closed on immature, reused or temporally impossible labels."""
    parts = {k: [] for k in PARTITIONS}
    seen = set()
    for e in events:
        if e["latest_feature_available_at"] > e["decision_at"]:
            raise ValueError("late feature")
        if e["partition"] not in parts:
            raise ValueError("unknown partition")
        if e["status"] != OBSERVED:
            if e["views"] is not None:
                raise ValueError("unexpected target on incomplete event")
            continue
        if not e["target_id"] or e["target_id"] in seen:
            raise ValueError("reused target")
        seen.add(e["target_id"])
        if not e["decision_at"] < e["published_at"] <= e["label_available_at"]:
            raise ValueError("target not strictly after cutoff")
        if not np.isfinite(e["views"]) or e["views"] < 0:
            raise ValueError("invalid Day 7 count")
        parts[e["partition"]].append(e)
    splits = {}
    last_maturity = ""
    for name, rows in parts.items():
        if not rows:
            raise ValueError(f"No mature events for {name}")
        dates = [e["decision_at"] for e in events if e["partition"] == name]
        start = min(dates)
        if start < last_maturity:
            raise ValueError(f"Immature earlier labels at {name}")
        last_maturity = max(e["label_available_at"] for e in rows)
        splits[name] = dict(start=start, end=max(dates), labels_mature_at=last_maturity,
                            n=len(rows), creators=len({e["alias"] for e in rows}))
    return parts, splits


def X(rows):
    return np.asarray([e["features"] for e in rows], dtype=np.float64)


def y(rows):
    return np.asarray([e["views"] for e in rows], dtype=np.float64)


def project_text(events, names, seed):
    """Cache-only numeric representations. Fit components just on earlier training inputs."""
    dims = [i for i, k in enumerate(names) if k.startswith("embedding_")]
    if not dims:
        return names, None
    start = dims[0]
    if dims != list(range(start, len(names))):
        raise ValueError("Expected trailing embedding block")
    emb = np.nan_to_num(X(events)[:, start:])
    train = [e["partition"] == "train" and e["status"] == OBSERVED for e in events]
    pca = PCA(n_components=min(12, sum(train), len(dims)), random_state=seed)
    pca.fit(emb[train])
    for e, row in zip(events, pca.transform(emb), strict=True):
        e["features"] = e["features"][:start] + row.tolist()
    return names[:start] + [f"text_pc_{i+1}" for i in range(pca.n_components_)], {
        "input": len(dims), "components": pca.n_components_, "fit": "observed train only",
        "explained_variance": float(np.nan_to_num(pca.explained_variance_ratio_).sum())}


@dataclass
class SmearingRidge:
    """log1p response with a training-only Duan smearing estimate in the intercept."""
    impute: np.ndarray
    coefficients: np.ndarray
    intercept: float

    @classmethod
    def fit(cls, x, target):
        medians = np.array([np.nanmedian(c) if np.isfinite(c).any() else 0.0 for c in x.T])
        x = np.where(np.isnan(x), medians, x)
        scaler = StandardScaler()
        z = scaler.fit_transform(x)
        logs = np.log1p(target)
        fitted = Ridge(alpha=10).fit(z, logs)
        smear = np.mean(np.exp(logs - fitted.predict(z)))
        coef = fitted.coef_ / scaler.scale_
        return cls(medians, coef, float(fitted.intercept_ - scaler.mean_ @ coef + np.log(smear)))

    def predict(self, x):
        return np.maximum(0, np.expm1(np.where(np.isnan(x), self.impute, x) @ self.coefficients
                                      + self.intercept))

    def export(self):
        return dict(model_kind="linear", link="expm1", impute=self.impute.tolist(),
                    coefficients=self.coefficients.tolist(), intercept=self.intercept)


def export_node(node):
    if "leaf_value" in node:
        return float(node["leaf_value"])
    if node["decision_type"] != "<=" or node["missing_type"] not in {"None", "NaN"}:
        raise ValueError("Unsupported LightGBM split type")
    # LightGBM treats NaN as numeric zero when the split has no missing bin.
    missing_left = node["default_left"] if node["missing_type"] == "NaN" else node["threshold"] >= 0
    return dict(f=node["split_feature"], t=node["threshold"], m=bool(missing_left),
                l=export_node(node["left_child"]), r=export_node(node["right_child"]))


def export_head(head, link):
    if isinstance(head, SmearingRidge):
        return head.export()
    dump = head.dump_model()
    if dump["average_output"] or dump["num_tree_per_iteration"] != 1:
        raise ValueError("Only additive scalar regression is supported")
    return dict(model_kind="gbdt", link=link,
                trees=[export_node(t["tree_structure"]) for t in dump["tree_info"]])


def order_statistic(scores, nominal=0.8):
    rank = math.ceil((len(scores) + 1) * nominal)
    if rank > len(scores):
        raise ValueError("Insufficient calibration support for a finite interval")
    return float(np.partition(scores, rank - 1)[rank - 1])


@dataclass(frozen=True)
class Frozen:
    point: Any
    quantiles: tuple
    ridge: SmearingRidge
    selection: dict

    def export(self, names):
        return {"version": 1, "features": names, "mean": export_head(self.point, "exp"),
                **{k: export_head(head, "identity") for k, head in
                   zip(("q10", "q50", "q90"), self.quantiles, strict=True)}}

    def raw(self, x):
        point = self.point.predict(x)
        q = np.sort(np.asarray([head.predict(x, num_threads=2) for head in self.quantiles]), axis=0)
        return point, q

    def predict(self, x, correction):
        point, (low, mid, high) = self.raw(x)
        vs = [point, np.expm1(mid), np.expm1(low - correction), np.expm1(high + correction)]
        if not np.isfinite(vs).all():
            raise ValueError("Nonfinite forecast")
        return np.maximum(vs, 0)


def fit(train, tune, seed):
    x, target, xt, yt = X(train), y(train), X(tune), y(tune)
    ridge = SmearingRidge.fit(x, target)
    common = dict(verbosity=-1, seed=seed, num_threads=2, learning_rate=0.075,
                  min_data_in_leaf=max(3, min(20, len(train) // 12)),
                  deterministic=True, force_col_wise=True)

    def boost(labels, **options):
        ds = lgb.Dataset(x, label=labels, params={"feature_pre_filter": False})
        return lgb.train({**common, **options}, ds, num_boost_round=65)

    candidates = {"ridge": ridge}
    for leaves in (7, 15):
        candidates[f"tweedie_{leaves}"] = boost(target, objective="tweedie",
                                                 tweedie_variance_power=1.5, num_leaves=leaves)
    # Count-scale squared loss targets the conditional mean. Never select on held-out test.
    rmses = {k: float(np.sqrt(np.mean(np.square(h.predict(xt) - yt))))
             for k, h in candidates.items()}
    winner = min(rmses, key=rmses.get)
    qs = tuple(boost(np.log1p(target), objective="quantile", alpha=a, num_leaves=7)
               for a in (0.1, 0.5, 0.9))
    return Frozen(candidates[winner], qs, ridge,
                  dict(winner=winner, tune_rmse=rmses, params=common, rounds=65,
                       ridge_alpha=10, quantile_leaves=7, tweedie_power=1.5,
                       average_tune_rmse=float(np.sqrt(np.mean(np.square(
                           np.array([e["recent_average"] for e in tune]) - yt))))))


def calibrate(frozen, rows, seed):
    mean, (lo, _, hi) = frozen.raw(X(rows))
    z = np.log1p(y(rows))
    scores = np.maximum.reduce([lo - z, z - hi, np.zeros_like(z)])
    correction = order_statistic(scores)
    available = max(e["label_available_at"] for e in rows)
    calibration = dict(version=1, nominal=0.8, correction=correction, support=len(rows),
                       available_at=available)
    ids = np.random.default_rng(seed).choice(len(rows), min(512, len(rows)), replace=False)
    scenario = dict(version=1, method="log1p_residual",
                    residuals=(z - np.log1p(mean))[ids].tolist(), seed=seed, support=len(rows),
                    groups=[dict(topic=rows[i]["topic"], decision_at=rows[i]["decision_at"])
                            for i in ids], available_at=available,
                    assumptions="Calibration reservoir only. Compare independent and common shocks. "
                                "Repeat posts within a creator share a shock. Dependence is unknown.")
    return calibration, scenario


def references(frozen, calibration, rows):
    x = X(rows)
    normal = x[0].copy()
    extreme = x[np.nan_to_num(x).max(axis=1).argmax()].copy()
    # Extreme value on one axis, bounded to keep the log-linear reference numerically finite.
    extreme[0] = np.nan_to_num(extreme[0]) + 4 / max(abs(frozen.ridge.coefficients[0]), 0.01)
    boundary = normal.copy()
    for q in frozen.quantiles:
        root = q.dump_model()["tree_info"][0]["tree_structure"]
        if "threshold" in root:
            boundary[root["split_feature"]] = root["threshold"]
            break
    labels = ["normal", "missing", "exact_threshold", "extreme", "interval"]
    inputs = np.array([normal, np.full_like(normal, np.nan), boundary, extreme, x[-1]])
    pred = frozen.predict(inputs, calibration["correction"])
    cases = [dict(name=name, features=[None if np.isnan(v) else float(v) for v in row],
                  mean=float(m), median=float(md), lower=float(lo), upper=float(hi))
             for name, row, (m, md, lo, hi) in zip(labels, inputs, pred.T, strict=True)]
    return dict(atol=1e-5, rtol=1e-7, cases=cases)
