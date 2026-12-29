# Release ledger

Run `git log --reverse --oneline` and `python scripts/guard.py --reserve 1` before the final link phase. The absolute ceiling is 23 reachable commits, including all parents. The guard must see full history.

| Position | Purpose |
|---|---|
| 1–20 | Development through `c3601836045c2585f8dcd1c0f902cbeeb21f9536`, the pinned training library |
| 21 | `f408351cc6787571fdfdec08c15593e7bcb8c527` imported the verified SMTPD archive |
| 22 | One combined update for the calendar supplement, planner and evidence, tests, documentation and verified media |
| 23 | Reserved for the public demo URL, linked report and final package metadata |

Use the guarded [links phase](RELEASE.md) after the owner supplies the public watch URL. Check [release status](../release_status.json) for outstanding items. On an interrupted push, verify the existing local commit and retry that push without creating a second release commit.
