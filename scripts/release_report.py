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
    for group, names in (("full", [("model", "Ridge"), ("average", "Recent")]),
                         ("common", [("model", "Ridge"), ("average", "Recent"), ("llm", "Gemini")])):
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
        f'Individual coverage {interval["coverage"]:.2%} against 80% nominal. '
        f'Mean width {num(interval["width"], 1)} views and interval score {num(interval["score"], 1)}.',
        "", "| Ceiling | Policy | Cutoffs | Total spend | Observed views | Delivery observed | W / T / L |",
        "|---|---|---:|---:|---:|---:|---:|",
        *["| " + " | ".join(row) + " |" for row in replay_rows(metrics)], "",
        "The replay compares observed yield with the archived subscriber ranking at the same ceiling. "
        "Subscriber snapshot timing is unknown. Fees are simulated. Missing delivery contributes no observed views. "
        "This sampled archive cannot establish actual delivery or sponsorship effects.",
    ]
    rows.extend(["", "Ridge had higher raw and log MAE than the recent average. Its slightly higher rank correlation "
                 "has no established statistical significance. The average policy led at both budgets. "
                 "Two dates cannot support reliable replay uncertainty. Removing trend left totals unchanged.",
                 "", "The original continuous calendar failed. Later publication support selected six dates "
                 "retrospectively. Reproduction and selection limits are in " +
                 REPO + "/blob/main/docs/ADAPTIVE_CALENDAR_PROTOCOL.md."])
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
            "" if site else "DRAFT   /   FINAL VERIFICATION PENDING")
    path = dest / f"{STEM}.pdf"
    c = Canvas(str(path), pagesize=(WIDTH, HEIGHT), invariant=1, pageCompression=1)
    c.setTitle("Backed  /  Spend It Right" + ("  /  Draft" if draft else ""))
    c.setAuthor("Gaurav Singh · outlier")
    p = Page(c, draft)
    p.start(1, "The decision", "Which creators earn a place in a ₹10 lakh plan?",
            "Backed helps a manager allocate limited spend when the largest following may yield fewer views.")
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
    p.finish(1, "Gaurav Singh   /   outlier     ·     Spend It Right     ·     EnCode 2027     ·     IIT Guwahati   ×   Live2.ai")

    p.start(2, "Data", "What could a planner have known at the time?",
            "Earlier post outcomes enter features eight days after publication. We chose the dates retrospectively.")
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
                   f'      ·      {counts["public_creators"]:,} creators', 11, color=MUTED)
    for i, (name, detail) in enumerate([
        ("Brief", "Gemini or rules"), ("Specialists", "Topic, history, risk"),
        ("Forecast", "Mean + quantiles"), ("Uncertainty", "Calibrated bounds"),
        ("Selection", "Budget solver"), ("Approval", "Versioned export")]):
        x = 34 + 131*i
        p.rect(x, 311, 118, 54, INK, 7)
        p.line(x+8, 332, name, 12, True, LIME, width=102)
        p.line(x+8, 351, detail, 10.5, color=PAPER, width=102)
        if i < 5:
            p.line(x+118, 342, "›", 15, True, TEAL, width=12)
    p.line(34, 395, "What goes into the model", 14, True, TEAL)
    p.prose(34, 418, 363, "SMTPD records daily views. We removed conflicting IDs and used YouTube to check public status and publication dates. The target is Day 7 views on the first observed organic post in the next week. The model sees earlier histories only.", 6)
    p.line(434, 395, "Why the calendar changed", 14, True, TEAL)
    p.prose(434, 418, 370, "The longest continuous run was 15 days. Six complete windows across separate runs preserved eight-day maturity gaps. Selecting active dates after observing later publication patterns can bias evaluation. Coverage of a day says little about any one creator.", 6)
    p.line(34, 534, "SMTPD   /   SHA-256     " + SMTPD, 10.5, color=MUTED)
    p.finish(2, "Sources   /   arxiv.org/abs/2503.04446   ·   huggingface.co/datasets/zw773577332/SMTPD   ·   YouTube Data API v3")

    winner = manifest["selection"]["winner"]
    head = "Ridge with log smearing" if winner == "ridge" else "Tweedie LightGBM"
    p.start(3, "Forecast", "How well does the next-post estimate hold up?" if fixture else "Recent averages made smaller errors than Ridge",
            "The mean drives spend. A separate median describes a typical post. Quantile errors calibrate individual ranges."
            if fixture else f"{head} had the lowest tuning RMSE among trained models. The recent average was a separate benchmark.")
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
        p.line(34, 318, "Ridge had higher raw and log MAE. The small Spearman advantage has no established significance.", 12, True, TEAL)
        p.line(34, 339, f'Gemini   /   {llm["model"]}   ·   {llm["completed"]} successful of {llm["requested"]} posts   ·   '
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
    p.line(34, 451, ("Pending" if fixture else f'{interval["coverage"]:.2%} observed') + "   /   80% nominal", 13, True)
    detail = ("Width and interval score require untouched posts." if fixture else
              f'Mean width {num(interval["width"], 1)} views. Interval score {num(interval["score"], 1)}.')
    p.prose(34, 476, 355, detail + " Time drift can invalidate future coverage.", 4)
    slices = metrics.get("slices", {}).get("history", {})
    failure = "History slices need enough later observations."
    if slices and not fixture:
        name, worst = max(slices.items(), key=lambda kv: kv[1]["model"]["mae"])
        failure = (f'Ridge struggled most on creators with {name} mature posts '
                   f'(n = {worst["model"]["n"]:,}). Its MAE was {num(worst["model"]["mae"], 0)} views '
                   f'against {num(worst["average"]["mae"], 0)} for the recent average.')
    p.prose(434, 405, 368, failure, 4)
    p.prose(434, 478, 368, "The mean can exceed the upper bound. Separate LightGBM quantiles set the range. The small Gemini sample limits comparisons.", 4)
    p.finish(3, "Calibration   /   Romano et al. (2019), arxiv.org/abs/1905.03222   ·   Barber et al. (2022), arxiv.org/abs/2202.13415")

    p.start(4, "Allocation", "Would a follower-first plan have done better?" if fixture else "Recent averages led at both spending limits",
            "Two dates offer weak evidence. Simulated fees, one booking per creator and the same ceilings apply to all policies.")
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
        p.line(34, 372, "Wins / ties / losses vs archived subscriber rank of unknown vintage. Missing posts add zero views to the recorded totals.",
               11, color=MUTED, width=774)
    p.line(34, 405, "How the solver spends", 15, True, TEAL)
    p.prose(34, 429, 366, "Maximize the sum of mean − λ × max(0, mean − lower bound). Balanced λ is 0.4. Default caps limit one creator to 30% and all flagged creators to 25%. Locks and exclusions apply. The planner combines simulated shocks without a portfolio coverage guarantee.", 7)
    p.line(435, 405, "What changed the outcome", 15, True, TEAL)
    p.prose(435, 429, 366, ("Review the comparison after training." if fixture else
            "The downside plan beat follower rank at ₹10 lakh and lost at ₹6 lakh. Removing trend left views unchanged. Two dates cannot support a reliable bootstrap. ") +
            f'In the demo, cutting the budget changes planned spend from {money(demo["spend"])} to {money(demo["revised_spend"])}.', 7)
    p.finish(4, "The solver can leave funds unused. Review flags call for investigation. They cannot establish fraud.")

    p.start(5, "Reproduction", "From an offline experiment to an approved plan",
            "Gaurav Singh   /   outlier     ·     EnCode 2027     ·     Spend It Right")
    screen = work / "evidence.png"
    if site and not fixture:
        require(screen.is_file(), "Signed-out evidence screenshot missing")
        p.rect(34, 139, 385, 190, INK, 10)
        c.drawImage(str(screen), 42, HEIGHT - 321, 369, 174, preserveAspectRatio=True, anchor="c")
    else:
        p.rect(34, 139, 385, 190, PALE, 10)
        p.line(52, 239, "Public verification pending", 18, True)
    p.line(437, 162, "Verify the decision", 15, True, TEAL)
    p.prose(437, 187, 360, "The public Next.js planner scores the exported model locally on the server. Browser controls keep the budget editable when Gemini is unavailable. Approval belongs to one version. Export its facts as JSON or print the plan.", 5)
    p.prose(437, 270, 364, "Release checks cover artifact checksums, Python and TypeScript parity, and signed-out desktop and mobile journeys. The adaptive notebook records the recovery.", 4)
    p.line(34, 349, "Measured locally" + ("   /   development fixture" if fixture else ""), 14, True, TEAL)
    p.line(34, 370, f'Inference {num(bench["inference_ms"], 2)} ms   ·   Planner cold / warm '
           f'{num(bench.get("optimizer_cold_ms", bench["cold_ms"]), 2)} / {num(bench["warm_ms"], 2)} ms   ·   Bundle '
           f'{bench["bundle_bytes"]/1048576:.2f} MiB   ·   Build {bench["build_bytes"]/1048576:.1f} MiB', 12)
    latency = bench.get("latency_ms")
    p.line(34, 390, ("Live language response unverified." if not live or latency is None else
                     f'Live language response {num(latency, 0)} ms.') +
           " Paid delivery, targeting and creative effects need independent validation.", 11.5, color=MUTED)
    for i, (title, url) in enumerate([("Repository", REPO), ("Application", site), ("Evidence", site + "/evidence" if site else None), ("Demo video", video)]):
        y = 415 + 25*i
        p.line(34, y, title, 12, True)
        address = url or ("See the accompanying 120-second MP4" if title == "Demo video" else "Pending public verification")
        if len(address) > 93:
            address = address[:88] + "…  (open)"
        p.line(157, y, address, 12, color=TEAL, width=650)
        if url:
            c.linkURL(url, (150, HEIGHT-y-4, 808, HEIGHT-y+15), relative=0)
    p.line(34, 528, "Training commit   /   " + ("Pending" if fixture else manifest["code_sha"] + "     ·     Model   /   " + manifest["model_version"]), 11, color=MUTED)
    p.finish(5, "Reproduction   /   docs/ADAPTIVE_CALENDAR_PROTOCOL.md   ·   notebooks/02_adaptive_calendar_recovery.ipynb")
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
