"""Caption a recording of the running site without covering the application."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont

from release_bundle import ROOT, parse, require, scan
from release_report import INK, LIME, PAPER, font_files, money

FILM = "outlier_Backed_demo_120s"


def media_tools():
    pair = []
    for name in ("ffmpeg", "ffprobe"):
        local = ROOT / ".tools" / (f"{name}.exe" if os.name == "nt" else name)
        exe = str(local) if local.exists() else shutil.which(name)
        if not exe:
            import static_ffmpeg
            static_ffmpeg.add_paths()
            exe = shutil.which(name)
        require(exe, f"{name} unavailable")
        subprocess.run([exe, "-version"], stdout=subprocess.DEVNULL, check=True)
        pair.append(exe)
    return pair


def stamp(second):
    return f"00:{second//60:02}:{second%60:02},000"


def script(demo, metrics, fixture, site):
    alias = demo["alias"]
    address = urlsplit(site).netloc if site else "Public demo pending"
    displacement = str(demo["displacement"]).strip()
    if len(displacement) > 125:
        displacement = displacement[:119].rsplit(" ", 1)[0] + "…"
    if fixture:
        checks = [
            "The real chronological test, recent-average comparison and Gemini guesses are pending.",
            "Interval coverage and same-budget replay need an accepted real bundle. These screens are a walkthrough.",
        ]
    else:
        coverage = metrics["interval"]["coverage"]
        llm = metrics["llm"]
        full = metrics["full"]
        def replay(budget, policy):
            return next(r["views"] for r in metrics["replay"] if r["budget"] == budget and r["policy"] == policy)
        beats = [replay(b, "downside") > replay(b, "followers") for b in (1_000_000, 600_000)]
        require(beats == [True, False] and all(replay(b, "recent") > replay(b, "downside")
                for b in (1_000_000, 600_000)), "Review replay narration for this model.")
        checks = [
            f'On {full["model"]["n"]:,} later posts, Ridge missed by {full["model"]["mae"]:,.0f} views on average. Recent averages missed by {full["average"]["mae"]:,.0f}. Gemini covered only {llm["completed"]} shared posts.',
            'Two dates only. The downside plan beat follower rank at ₹10 lakh and trailed at ₹6 lakh. Recent averages led at both budgets.',
        ]
    method = "Live Gemini" if demo.get("language") == "live" else "Local rules"
    revised = (f' and estimates {demo["revised_views"]:,.0f} organic views'
               if demo.get("revised_views") is not None else "")
    rows = [
        (0, "The brief", f"{method}. I have ₹10 lakh for a student sunscreen launch. Who should get a booking?"),
        (7, "A first plan", f'The plan spends {money(demo["spend"])} at simulated rates. Historical topics cannot verify audience age.'),
        (15, "Evidence", "Influencer Intel compares Ridge with recent posts. We wait eight days to use Day 7 views. The forecast assumes a next organic post."),
        (25, "Day 7 views", "Check the recent average and the individual range." if fixture else
         f'Ridge had the lowest tuning RMSE among trained models. The individual 80% ranges covered {coverage:.2%} of test posts.'),
        (35, "The trade-off", "Trend Scout ranks topics. Campaign Auditor flags volatile histories for review. A flag alone cannot establish fraud."),
        (45, "The decision", "The solver discounts downside risk and caps both per-creator spend and total review exposure. We can change these limits."),
        (55, "A challenge", f"Why didn’t {alias} make the plan? Require a booking and solve again under the same ceiling."),
        (64, "Displacement", displacement or "Inspect how forcing a booking changes the other offers."),
        (72, "Scenarios", "Compare spend and expected views. The range comes from campaign scenarios and carries no coverage guarantee."),
        (80, "A revision", "Now cut the ceiling to ₹6 lakh. Keep the campaign direction and constraints in place."),
        (89, "New version", f'The new mix spends {money(demo["revised_spend"])}{revised}. Archived views cannot establish sponsor lift.'),
        (98, "The test", checks[0]),
        (105, "The replay", checks[1]),
        (114, "Approval", f"Approve this version and export its evidence. Backed by outlier   /   {address}"),
    ]
    for i, (start, title, text) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else 120
        yield start, end, title, text


def probe(path, ffprobe):
    info = parse(subprocess.check_output([ffprobe, "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,codec_name", "-of", "json", str(path)], text=True))
    require(len(info["streams"]) == 1 and info["streams"][0]["codec_name"] == "h264"
            and info["streams"][0]["width"] == 1440 and info["streams"][0]["height"] == 920
            and abs(float(info["format"]["duration"]) - 120) < .05, "Expected a two-minute H.264 recording")
    return float(info["format"]["duration"])


def encode(dest, work, demo, metrics, fixture, site):
    ffmpeg, ffprobe = media_tools()
    regular, bold = font_files()
    rows = list(script(demo, metrics, fixture, site))
    source = work / "demo.webm"
    require(source.is_file() and source.stat().st_size > 1024, "Missing browser recording")
    chapter = ImageFont.truetype(str(bold), 22)
    subtitle = ImageFont.truetype(str(regular), 26)
    label = ImageFont.truetype(str(bold), 15)
    status = "DRAFT   /   FIXTURE" if fixture else (
        "LIVE GEMINI" if demo.get("language") == "live" else "LOCAL RULES")
    concat, narration, srt = [], [status], []
    for i, (start, end, title, text) in enumerate(rows, start=1):
        scan(text, "narration")
        img = Image.new("RGB", (1440, 110), INK)
        draw = ImageDraw.Draw(img)
        draw.text((36, 22), title, font=chapter, fill=LIME)
        draw.text((36, 60), status, font=label, fill=PAPER)
        draw.line((233, 21, 233, 88), width=1, fill="#568A7E")
        lines = [""]
        for token in text.split():
            test = (lines[-1] + " " + token).strip()
            if draw.textlength(test, font=subtitle) > 1125:
                lines.append(token)
            else:
                lines[-1] = test
        require(len(lines) <= 2 and all(draw.textlength(x, font=subtitle) <= 1125 for x in lines),
                "Caption too long")
        draw.multiline_text((266, 19 if len(lines) == 2 else 36), "\n".join(lines),
                            font=subtitle, fill=PAPER, spacing=8)
        name = f"caption-{i}.png"
        img.save(work / name)
        concat.extend([f"file '{name}'", f"duration {end-start}"])
        narration.append(f"{stamp(start)[:8]}   /   {title}\n{text}")
        srt.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n" + "\n".join(lines))
    concat.append(concat[-2])
    (work / "captions.txt").write_text("\n".join(concat) + "\n", encoding="ascii")
    (dest / f"{FILM}.txt").write_text("\n\n".join(narration) + "\n", encoding="utf-8")
    (dest / f"{FILM}.srt").write_text("\n\n".join(srt) + "\n", encoding="utf-8")
    output = work / "render.mp4"
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
        "-f", "concat", "-safe", "1", "-i", "captions.txt",
        "-filter_complex",
        "[0:v]setpts=PTS-STARTPTS,scale=1440:810,fps=24,tpad=stop_mode=clone:stop_duration=120[top];"
        "[1:v]fps=24[strip];[top][strip]vstack=inputs=2,format=yuv420p[out]",
        "-map", "[out]", "-an", "-t", "120", "-threads", "4", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-movflags", "+faststart", str(output)], cwd=work, check=True)
    probe(output, ffprobe)
    output.replace(dest / f"{FILM}.mp4")
