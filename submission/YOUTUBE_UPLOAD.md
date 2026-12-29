# Upload the demo

Upload `outlier_Backed_demo_120s.mp4` in [YouTube Studio](https://studio.youtube.com/). Choose **Unlisted**, select the accurate audience setting, save and wait for processing. Open the watch URL in a signed-out window to confirm that it plays. Use the watch URL for the link release.

## Title

Backed | AI-Native Creator Campaign Planning | EnCode 2027 | outlier

## Description

A sunscreen launch has ₹10 lakh to spend. Which creators fit, who would be displaced by a different booking, and what changes when the budget falls to ₹6 lakh?

Backed turns a fictional brief into an editable plan with creator histories, forecast ranges, simulated fees and review limits. Watch the manager compare alternatives, revise the budget and approve a version for export.

The historical test predicts Day 7 organic views conditional on observing a next post. Recent averages had lower absolute error than Ridge on 4,412 later posts. Individual 80% ranges covered 83.66% of observations. Two replay dates provide weak evidence, and the campaign scenarios cannot establish sponsored lift or delivery.

EnCode 2027 · Spend It Right · IIT Guwahati / Live2.ai
Team outlier · Gaurav Singh

Planner https://backed-campaigns.vercel.app

Evidence https://backed-campaigns.vercel.app/evidence

Code https://github.com/GauravSRC/backed-campaigns

## Final link release

From the repository root in PowerShell, run the following after the verified watch URL is available. The first line prompts for the URL. The release pipeline checks the deployment and links, reuses the approved recording and updates the README and package. Leave off `--include-mp4` if the portal requires a smaller upload and accepts a video link.

```powershell
$env:BACKED_VIDEO = Read-Host 'Paste the verified YouTube watch URL'
$env:PYTHONUTF8 = '1'
python scripts/launch.py --phase links --site-url https://backed-campaigns.vercel.app --video-url "$env:BACKED_VIDEO" --include-mp4 --commit --push
```

Check the regenerated PDF and ZIP, latest CI, organizer confirmation of solo eligibility, and the account's upload limit before submitting the single ZIP.
