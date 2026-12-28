"""Editable source for the five-page presentation and compact metrics summary."""
from __future__ import annotations

import os
from pathlib import Path

import pymupdf
from fontTools.ttLib import TTFont as InspectFont
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from release_bundle import SMTPD, require, scan

REPO = "https://github.com/GauravSRC/backed-campaigns"
STEM = "outlier_Backed_EnCode2027"
WIDTH, HEIGHT = 842, 595
INK, TEAL, MUTED, PAPER, PALE, LIME = "#102E2B", "#006A58", "#415F58", "#F6F6F0", "#E2EEE5", "#C2FA7C"


def font_files():
    folders = [
        (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", "arial", "arialbd"),
        (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans", "DejaVuSans-Bold"),
        (Path("/System/Library/Fonts/Supplemental"), "Arial", "Arial Bold"),
        (Path(__file__).resolve().parents[1] / ".tools", "Regular", "Bold"),
    ]
    for folder, regular, bold in folders:
        pair = [folder / f"{f}.ttf" for f in (regular, bold)]
        if not all(p.is_file() for p in pair):
            continue
        def supports(path):
            with InspectFont(path) as font:
                return ord("₹") in font.getBestCmap()
        if all(map(supports, pair)):
            for name, path in zip(("Body", "Bold"), pair):
                pdfmetrics.registerFont(TTFont(name, str(path)))
            return pair
    raise ValueError("Install INR-capable Regular.ttf and Bold.ttf under .tools/")


def money(value):
    digits = str(round(value))
    whole, tail = digits[:-3], digits[-3:]
    while whole:
        tail = whole[-2:] + "," + tail
        whole = whole[:-2]
    return "₹" + tail


def num(value, digits=3):
    if value is None:
        return "n/a"
    return f"{value:,.{digits}f}" if abs(value) < 1e10 else f"{value:.4g}"


def score_rows(metrics):
    for group, names in (("full", [("model", "Trained"), ("average", "Recent"), ("ridge", "Ridge")]),
                         ("common", [("model", "Trained"), ("average", "Recent"), ("llm", "Gemini")])):
        for field, label in names:
            item = (metrics.get(group) or {}).get(field)
            if item:
                yield ["Full" if group == "full" else "Common", label, f'{item["n"]:,}',
                       num(item["log_mae"]), num(item["rmsle"]), num(item["mae"], 1), num(item["spearman"])]


def replay_rows(metrics):
    for budget in [1_000_000, 600_000]:
        for policy, label in [("downside", "Downside"), ("followers", "Most followed"),
                              ("recent", "Recent"), ("point", "Point")]:
            row = next((r for r in metrics["replay"] if r["budget"] == budget and r["policy"] == policy), None)
            if row:
                yield [money(budget), label, str(row["n"]), money(row["spend"]),
                       num(row["views"], 0), f'{row["coverage"]:.1%}',
                       f'{row["wins"]} / {row["ties"]} / {row["losses"]}']


def summary(manifest, metrics):
    interval, llm = metrics["interval"], metrics["llm"]
    rows = [
        f'Training commit \x60{manifest["code_sha"]}\x60. Day 7 cumulative organic views, conditional on an observed post.',
        "", "| Cohort | Predictor | n | log MAE | RMSLE | raw MAE | Spearman |",
        "|---|---|---:|---:|---:|---:|---:|",
        *["| " + " | ".join(row) + " |" for row in score_rows(metrics)], "",
        f'Gemini completed {llm["completed"]} of {llm["requested"]} attempts. Common rows are successful guesses only.',
        f'Individual coverage {interval["coverage"]:.1%} against 80% nominal. '
        f'Mean width {num(interval["width"], 1)} views and interval score {num(interval["score"], 1)}.',
        "", "| Ceiling | Policy | Cutoffs | Total spend | Observed views | Delivery observed | W / T / L |",
        "|---|---|---:|---:|---:|---:|---:|",
        *["| " + " | ".join(row) + " |" for row in replay_rows(metrics)], "",
        "The replay compares observed yield with the archived subscriber ranking at the same ceiling. "
        "Subscriber snapshot timing is unknown. Fees are simulated. Missing delivery contributes no observed views. "
        "This sampled archive cannot establish actual delivery or sponsorship effects.",
    ]
    return "\n".join(rows)


class Page:
    def __init__(self, canvas, draft):
        self.c = canvas
        self.draft = draft

    def rect(self, x, y, w, h, color, radius=0):
        self.c.setFillColor(HexColor(color))
        self.c.roundRect(x, HEIGHT - y - h, w, h, radius, stroke=0, fill=1)

    def line(self, x, y, content, size=12, bold=False, color=INK, width=None, right=False):
        font = "Bold" if bold else "Body"
        text = str(content)
        bound = width or (WIDTH - 30 - x)
        while pdfmetrics.stringWidth(text, font, size) > bound and size > 10:
            size -= .25
        require(pdfmetrics.stringWidth(text, font, size) <= bound + 0.1,
                f"Report content exceeds available width at ({x},{y})")
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        if right:
            self.c.drawRightString(x + bound, HEIGHT - y, text)
        else:
            self.c.drawString(x, HEIGHT - y, text)

    def prose(self, x, y, width, content, lines=4, size=12, color=MUTED):
        words = simpleSplit(content, "Body", size, width)
        while len(words) > lines and size > 11:
            size -= .25
            words = simpleSplit(content, "Body", size, width)
        require(len(words) <= lines, f"Report text overflows at ({x},{y})")
        for i, line in enumerate(words):
            self.line(x, y + i * (size + 4), line, size, color=color, width=width)

    def start(self, index, section, title, short):
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)
        self.rect(34, 23, 16, 16, TEAL, 5)
        self.line(37, 36, "B", 12, True, LIME)
        self.line(58, 36, "Backed", 16, True)
        self.line(150, 35, f"{index:02}   /   {section.upper()}", 11, True, TEAL)
        if self.draft:
            self.rect(491, 18, 317, 26, "#FDE8C7", 8)
            self.line(502, 35, self.draft, 11, True, "#6E390E", width=295, right=True)
        else:
            self.line(600, 35, "ENCODE 2027     /     OUTLIER", 11, True, MUTED, width=208, right=True)
        self.line(34, 89, title, 29, True, width=774)
        self.line(34, 116, short, 13, color=MUTED, width=774)

    def finish(self, index, references):
        self.rect(34, 552, 774, 1, "#C9D7CC")
        self.line(34, 575, references, 10.5, color=MUTED, width=712)
        self.line(751, 575, f"{index} / 5", 11, True, TEAL, width=57, right=True)
        self.c.showPage()

    def table(self, y, headers, rows, widths, height=26, x=34, left=2):
        for j, row in enumerate([headers, *rows]):
            offset = x
            self.rect(x, y + j*height, sum(widths), height, INK if j == 0 else PALE if j % 2 else "#FFFFFF")
            for k, (cell, width) in enumerate(zip(row, widths, strict=True)):
                self.line(offset + 9, y + j*height + height/2 + 4, cell, 11.5, j == 0 or k == 0,
                          PAPER if j == 0 else INK, width=width - 18, right=k >= left)
                offset += width


def report(dest, work, manifest, metrics, bench, demo, site, video, fixture, live, readiness=None):
    font_files()
    draft = "DRAFT   /   DEVELOPMENT FIXTURE   /   NO REAL RESULTS" if fixture else (
            "" if site and video and live else "DRAFT   /   FINAL VERIFICATION PENDING")
    path = dest / f"{STEM}.pdf"
    c = Canvas(str(path), pagesize=(WIDTH, HEIGHT), invariant=1, pageCompression=1)
    c.setTitle("Backed  /  Spend It Right" + ("  /  Draft" if draft else ""))
    c.setAuthor("Gaurav Singh · outlier")
    p = Page(c, draft)
    p.start(1, "The decision", "Which creators earn a place in a ₹10 lakh plan?",
            "A manager can trace the forecast, challenge a choice and approve one version of a campaign.")
    p.rect(34, 145, 506, 336, INK, 12)
    c.drawImage(str(work / "plan.png"), 45, HEIGHT - 470, 484, 314, preserveAspectRatio=True, anchor="c")
    for i, (label, body) in enumerate([
        ("01   /   State the goal", "A sunscreen launch for students. Enter a ceiling and review any unsupported audience assumptions."),
        ("02   /   Challenge a choice", "Force a creator into the plan. The same solver names the displaced offers and recomputes the trade-off."),
        ("03   /   Revise and approve", "Cut the ceiling to ₹6 lakh. Inspect the new mix, then save the approved version with its evidence.")]):
        p.line(562, 170 + i*111, label, 14, True, TEAL)
        p.prose(562, 193 + i*111, 245, body, 5)
    p.prose(34, 509, 774, "The objective is cumulative Day 7 views per observed organic post. "
            "Fees and campaign terms are simulated. Audience age, location, sales and incremental sponsorship effects are unverified.", 2)
    p.finish(1, "Spend It Right   /   EnCode 2027   ·   UDGAM, IIT Guwahati   ·   Live2.ai")

    p.start(2, "Data", "What could a planner have known at the time?",
            "Historical decisions use only earlier evidence. A prior Day 7 label needs one additional day to mature.")
    splits = manifest["splits"]
    if fixture:
        p.rect(34, 144, 774, 129, PALE, 10)
        p.line(55, 178, "No admissible training run has been imported.", 18, True)
        p.prose(55, 208, 720, "The public archive has no publication calendar. The YouTube API hydration step must establish "
                "public status, date support and enough mature labels before the chronological test can run.", 3)
    else:
        rows = [[key.capitalize(), val["start"][:10], val["end"][:10], val["labels_mature_at"][:10],
                 f'{val["n"]:,}', f'{val["creators"]:,}'] for key, val in ((k, splits[k]) for k in ("train", "tune", "calibration", "test"))]
        p.table(143, ["Window", "First UTC", "Last UTC", "Labels mature", "Events", "Creators"],
                rows, [134, 133, 133, 145, 118, 111], 27, left=1)
        if readiness:
            counts = readiness["counts"]
            p.line(34, 296, f'Confirmed public   /   {counts["public"]:,} of {counts["cohort"]:,} sampled posts'
                   f'      ·      Next-post window   /   {readiness["window_days"]} days'
                   f'      ·      Label lag   /   1 day', 11, color=MUTED)
    for x, title, body, extra in [
        (34, "Source and privacy",
         "Xu et al., SMTPD (CVPR 2025) track public YouTube posts daily. For the archived score p on day d, cumulative views equal d × (2^p – 1).",
         "Conflicting video records are quarantined. Stable aliases group archived channel URLs. IDs, original creative and links remain private."),
        (435, "Timing and selection",
         "Later-retrieved publication times and status limit the cohort to surviving public posts. The source already removes some outliers and incomplete series.",
         "The next observed post defines the label. Future creative, target Day 1 views and undated subscriber ranks stay out of training. Repeated creators can span windows.")]:
        p.line(x, 317, title, 15, True, TEAL)
        p.prose(x, 343, 365, body, 5)
        p.prose(x, 418, 365, extra, 5)
    p.line(34, 516, "Expected SMTPD CSV   /   SHA-256", 11.5, True, TEAL)
    p.line(34, 535, SMTPD, 11)
    p.finish(2, "Sources   /   arxiv.org/abs/2503.04446   ·   huggingface.co/datasets/zw773577332/SMTPD   ·   YouTube Data API v3")

    winner = manifest["selection"]["winner"]
    head = "Ridge with log smearing" if winner == "ridge" else "Tweedie LightGBM"
    p.start(3, "Forecast", "How well does the next-post estimate hold up?",
            "The mean drives spend. A separate median describes a typical post. Quantile errors calibrate individual ranges."
            if fixture else f"{head} won on tuning RMSE. LightGBM quantiles provide the median and conformalized range.")
    if fixture:
        p.rect(34, 142, 774, 183, INK, 10)
        p.line(57, 184, "Temporal evaluation pending", 19, True, LIME)
        p.prose(57, 222, 715, "The full test compares trained forecasts with a recent average and Ridge. "
                "The common subset compares the model, recent average and real Gemini guesses using the same earlier evidence.", 4, 14, PAPER)
        p.line(57, 296, "No fixture score counts toward these checks.", 13, True, PAPER)
    else:
        p.table(141, ["Rows", "Method", "n", "log MAE", "RMSLE", "MAE (views)", "Spearman"],
                list(score_rows(metrics)), [100, 100, 80, 115, 122, 143, 114], 25)
        llm = metrics["llm"]
        p.line(34, 339, f'Gemini   /   {llm["model"]}   ·   {llm["completed"]} successful of {llm["requested"]} attempts   ·   '
               f'{llm["failed"]} failed   ·   Common rows use successful guesses only.', 11, color=MUTED)
    p.line(34, 376, "Individual coverage", 15, True, TEAL)
    p.line(434, 376, "Where errors matter", 15, True, TEAL)
    p.rect(34, 405, 340, 20, "#CADBD2", 5)
    interval = metrics["interval"]
    if not fixture:
        fraction = interval["coverage"]
        if fraction > 0:
            p.rect(34, 405, 340*fraction, 20, TEAL)
    p.rect(34 + .8*340, 398, 2, 34, INK)
    p.line(34, 451, ("Pending" if fixture else f'{interval["coverage"]:.1%} observed') + "   /   80% nominal", 13, True)
    detail = ("Width and interval score require untouched posts." if fixture else
              f'Mean width {num(interval["width"], 1)} views. Interval score {num(interval["score"], 1)}.')
    p.prose(34, 476, 355, detail + " Time drift can invalidate future coverage.", 4)
    slices = metrics.get("slices", {}).get("history", {})
    failure = "History slices need enough later observations."
    if slices and not fixture:
        name, worst = max(slices.items(), key=lambda kv: kv[1]["model"]["log_mae"])
        failure = (f'Highest history-slice log MAE was {num(worst["model"]["log_mae"])} for {name} '
                   f'(n = {worst["model"]["n"]:,}). Recent average scored {num(worst["average"]["log_mae"])}.')
    p.prose(434, 405, 368, failure, 4)
    p.prose(434, 478, 368, "Scores are conditional on observing a later post. "
            "A small or selective Gemini subset can understate difficulty.", 4)
    p.finish(3, "Calibration   /   Romano et al. (2019), arxiv.org/abs/1905.03222   ·   Barber et al. (2022), arxiv.org/abs/2202.13415")

    p.start(4, "Allocation", "Would a follower-first plan have done better?",
            "Observational replay uses the same eligible pool, simulated fees, booking terms and ceiling at each cutoff.")
    if fixture:
        p.rect(34, 142, 774, 216, PALE, 10)
        p.line(54, 188, "Replay awaits real outcomes.", 19, True, TEAL)
        p.prose(54, 228, 713, "At each historical decision, choose one post per creator using a ₹10 lakh or ₹6 lakh ceiling. "
                "Compare a downside-aware plan, point forecasts, recent averages and the archived subscriber ranking.", 4, 14)
        p.prose(54, 300, 713, "A missing post contributes no observed yield. Missing observations cannot establish "
                "that a creator failed to publish.", 3, 13)
    else:
        p.table(137, ["Ceiling", "Policy", "Runs", "Total spend", "Views", "Observed", "W / T / L"],
                list(replay_rows(metrics)), [102, 128, 66, 146, 126, 95, 111], 24)
        p.line(34, 372, "W / T / L vs archived subscriber rank, snapshot timing unknown. Totals count no observed post as zero observed yield.",
               11, color=MUTED, width=774)
    p.line(34, 405, "What the solver trades", 15, True, TEAL)
    p.prose(34, 430, 365, "The exact discrete solver maximizes expected views less a chosen downside penalty. "
            "A review cap limits exposure to unstable histories. Scenario sums use shared or independent shocks. "
            "These ranges have no campaign coverage guarantee.", 7)
    p.line(435, 405, "A manager challenges the mix", 15, True, TEAL)
    p.prose(435, 430, 366, f'Force {demo["alias"]} into the plan under the same rules. {str(demo["displacement"])[:85]} '
            f'Then cut the original ceiling to ₹6 lakh. Planned spend changes from {money(demo["spend"])} to '
            f'{money(demo["revised_spend"])}. Approval resets.', 7)
    p.finish(4, "Replay   /   One booking per creator   ·   View yield is observational   ·   Delivery in a sampled archive may be incomplete")

    p.start(5, "Reproduction", "From an offline experiment to an approved plan",
            "Gaurav Singh   /   outlier     ·     EnCode 2027     ·     Spend It Right")
    for i, (label, body) in enumerate([
        ("01   /   Prepare and train", "Run the pinned Kaggle notebook with API keys. It verifies SMTPD, hydrates public dates, freezes the predictor before calibration and exports an anonymous bundle."),
        ("02   /   Verify and serve", "The importer reconciles metrics and runs Python / TypeScript parity. Next.js scores compact numeric models and solves the discrete allocation on demand."),
        ("03   /   Inspect and approve", "Gemini can interpret fictitious briefs. Typed controls keep forecasts and sums deterministic. The browser retains drafts, evidence and version-specific approval.")]):
        x = 34 + i*261
        p.rect(x, 144, 251, 169, PALE, 10)
        p.line(x+14, 171, label, 13, True, TEAL)
        p.prose(x+14, 196, 222, body, 7, 11.5)
    p.line(34, 341, "Measured locally" + ("   /   development fixture" if fixture else ""), 14, True, TEAL)
    p.line(34, 366, f'Inference {num(bench["inference_ms"], 2)} ms   ·   Planner cold / warm '
           f'{num(bench.get("optimizer_cold_ms", bench["cold_ms"]), 2)} / {num(bench["warm_ms"], 2)} ms   ·   Bundle '
           f'{bench["bundle_bytes"]/1048576:.2f} MiB   ·   Build {bench["build_bytes"]/1048576:.1f} MiB', 12)
    latency = bench.get("latency_ms")
    p.line(34, 387, ("Live language response unverified." if not live or latency is None else
                     f'Live language response {num(latency, 0)} ms.') +
           " Paid delivery, targeting and creative effects need independent validation.", 11.5, color=MUTED)
    for i, (title, url) in enumerate([("Repository", REPO), ("Application", site), ("Demo video", video)]):
        y = 425 + 29*i
        p.line(34, y, title, 12, True)
        address = "Pending public verification" if not url else url
        if len(address) > 93:
            address = address[:88] + "…  (open)"
        p.line(157, y, address, 12, color=TEAL, width=650)
        if url:
            c.linkURL(url, (150, HEIGHT-y-4, 808, HEIGHT-y+15), relative=0)
    p.line(34, 528, "Training commit   /   " + ("Pending" if fixture else manifest["code_sha"]), 11, color=MUTED)
    p.finish(5, "Reproduction   /   docs/MANUAL_ACTIONS.md   ·   notebooks/01_backed_train_evaluate_export.ipynb   ·   scripts/finalize.py")
    c.save()
    with pymupdf.open(path) as doc:
        require(len(doc) == 5, "PDF must have five pages")
        for i, page in enumerate(doc):
            require(all(page.rect.contains(pymupdf.Rect(*w[:4])) for w in page.get_text("words")),
                    "Clipped report text")
            content = page.get_text()
            require(("DRAFT" in content) == bool(draft), "Inconsistent report status")
            if i == 0:
                require("₹" in content, "Missing rupee glyph")
            scan(content.replace(site or " ", " ").replace(video or " ", " "), "PDF")
            page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(work / f"page-{i+1}.png")
    return path
