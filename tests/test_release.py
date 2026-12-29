"""Release guardrails. The development bundle is never eligible for production."""
import json
import stat
import zipfile
from pathlib import Path

import pytest

from release_bundle import FILES, ROOT, check_time, digest, installing, parse, read, scan, unpack, validate
from release_publish import verify_youtube_player


def test_youtube_playback_despite_offline_download_message():
    def watch(status="OK", private=False, duration="120"):
        return 'var messages = {"download":"Video unavailable offline"}; var ytInitialPlayerResponse = ' + json.dumps({
            "playabilityStatus": {"status": status},
            "videoDetails": {"videoId": "example", "lengthSeconds": duration, "isPrivate": private},
        }) + ';'
    verify_youtube_player(watch(), "example")
    for bad in ("<html></html>", watch("LOGIN_REQUIRED"), watch(private=True), watch(duration="60")):
        with pytest.raises(ValueError):
            verify_youtube_player(bad, "example")
    with pytest.raises(ValueError, match="ID mismatch"):
        verify_youtube_player(watch(), "different")


def hostile_archive(path, replace_name=None, permissions=stat.S_IFREG | 0o644):
    with zipfile.ZipFile(path, "w") as zf:
        for name in FILES:
            entry = zipfile.ZipInfo((replace_name or name) if name == "manifest.json" else name)
            entry.create_system = 3
            entry.external_attr = permissions << 16
            zf.writestr(entry, "x")


@pytest.mark.parametrize("name", ["../manifest.json", "C:/tmp/manifest.json", "/manifest.json",
                                  "models\\manifest.json", "config.exe", "raw.csv", ".env.local"])
def test_archive_exact_paths(tmp_path, name):
    archive = tmp_path / "bad.zip"
    hostile_archive(archive, name)
    with pytest.raises(ValueError, match="path"):
        unpack(archive, tmp_path / "stage")
    assert not (tmp_path / "manifest.json").exists()


@pytest.mark.parametrize("mode", [stat.S_IFLNK | 0o644, stat.S_IFREG | 0o755])
def test_archive_permissions(tmp_path, mode):
    archive = tmp_path / "bad.zip"
    hostile_archive(archive, permissions=mode)
    with pytest.raises(ValueError, match="permissions"):
        unpack(archive, tmp_path / "stage")


def test_partial_archive_and_duplicate_document(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("manifest.json", "{}")
    with pytest.raises(ValueError):
        unpack(archive, tmp_path / "stage")
    with pytest.raises(ValueError, match="Duplicate"):
        parse('{"version":1,"version":1}')
    with pytest.raises(ValueError, match="finite"):
        parse('{"views":NaN}')


def test_interrupted_install_restores_original(tmp_path):
    old, new = tmp_path / "production", tmp_path / "stage"
    old.mkdir()
    new.mkdir()
    (old / "manifest.json").write_text("original")
    (new / "manifest.json").write_text("new")
    with pytest.raises(RuntimeError):
        with installing(new, old):
            assert (old / "manifest.json").read_text() == "new"
            raise RuntimeError("simulated failed browser gate")
    assert (old / "manifest.json").read_text() == "original"
    assert (new / "manifest.json").read_text() == "new"
    with installing(new, old):
        pass
    assert (old / "manifest.json").read_text() == "new"


def test_immature_windows_rejected():
    def stamp(day):
        return f"2024-04-{day:02d}T00:00:00+00:00"
    manifest = {"splits": {name: {"start": stamp(idx), "end": stamp(idx), "labels_mature_at": stamp(idx + 1),
                                      "n": 40, "creators": 35}
                            for name, idx in zip(["train", "tune", "calibration", "test"], [1, 8, 16, 24])},
                "fit_available_at": stamp(10), "calibration_available_at": stamp(20)}
    check_time(manifest)
    manifest["splits"]["calibration"]["labels_mature_at"] = stamp(25)
    with pytest.raises(ValueError, match="immature"):
        check_time(manifest)


@pytest.mark.parametrize("content", ['{"user_id":"x"}', 'https://youtube.com/watch?v=example',
                                     "An @example handle", "AIza" + "k"*25])
def test_identity_leaks(content):
    with pytest.raises(ValueError):
        scan(content, "sample")


def test_development_never_installs_as_production(tmp_path):
    directory = tmp_path / "bundle"
    directory.mkdir()
    for name in FILES:
        target = directory / name
        target.parent.mkdir(exist_ok=True)
        target.write_text("{}")
    with pytest.raises(ValueError, match="Origin"):
        (directory / "manifest.json").write_text(
            '{"version":1,"target":"views_day_7","origin":"development"}')
        validate(directory)


def test_checked_fixture_and_metric_tampering(tmp_path):
    root = ROOT / "artifacts/development"
    if not (root / "evaluation/predictions.parquet").exists():
        root = ROOT / "private/fixture/bundle"
    if not (root / "evaluation/predictions.parquet").exists():
        pytest.skip("Full development fixture not checked in")
    validate(root, fixture=True)
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for name in FILES:
            zf.write(root / name, name)
    dest = tmp_path / "stage"
    unpack(archive, dest)
    scores = read(dest / "metrics.json")
    scores["full"]["model"]["mae"] += 100000
    (dest / "metrics.json").write_text(json.dumps(scores), encoding="utf8")
    with pytest.raises(ValueError, match="Checksum"):
        validate(dest, fixture=True)
    manifest = read(dest / "manifest.json")
    manifest["checksums"]["metrics.json"] = digest(dest / "metrics.json")
    (dest / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
    with pytest.raises(ValueError, match="Unreconciled"):
        validate(dest, fixture=True)


def test_release_phase_boundaries():
    pytest.importorskip("reportlab")
    pytest.importorskip("pymupdf")
    from finalize import parse_args
    for args in [
        ["--fixture", "--commit"],
        ["--phase", "assets", "--site-url", "https://example.com", "--commit"],
        ["--phase", "links", "--site-url", "https://example.com"],
        ["--phase", "model", "--artifact", "fixture.zip", "--push"],
    ]:
        with pytest.raises(ValueError):
            parse_args(args)
    assert parse_args(["--fixture"]).fixture
    assert parse_args(["--fixture", "--site-url", "https://example.com/"]).site_url == "https://example.com"
    assert parse_args(["--artifact", "results.zip"]).artifact == Path("results.zip")


def test_verified_public_demo_cannot_mark_the_trained_release_ready(tmp_path, monkeypatch):
    pytest.importorskip("reportlab")
    pytest.importorskip("pymupdf")
    import finalize
    flag = tmp_path / "flags.json"
    monkeypatch.setattr(finalize, "STATUS", flag)
    finalize.mark(True, deployed=True, recorded=True)
    status = read(flag)
    assert status["development_deployment_verified"]
    assert not any(status[k] for k in (
        "deployment_verified", "video_final", "submission_zip_ready", "real_model_trained",
        "temporal_test_complete", "llm_baseline_complete", "interval_check_complete",
        "creator_average_complete", "portfolio_replay_complete"))


def test_narration_timeline():
    pytest.importorskip("reportlab")
    pytest.importorskip("pymupdf")
    from release_video import script
    demo = {"alias": "C123", "spend": 950_000, "revised_spend": 597_000,
            "displacement": "Compare the other offers."}
    rows = list(script(demo, {}, True, None))
    assert rows[0][0] == 0 and rows[-1][1] == 120
    assert all(a[1] == b[0] for a, b in zip(rows, rows[1:]))
    assert any("₹5,97,000" in row[-1] for row in rows)
