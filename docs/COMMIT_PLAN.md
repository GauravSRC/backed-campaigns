# Release ledger

The public repository started with zero commits on main. Count every reachable ancestor with `python scripts/guard.py --reserve 3` before each development commit. The three slots cover that commit plus model import and final links. Always use full history. Preserve unrelated history even if that blocks release.

Group changes around working milestones. The roadmap covers architecture and budget, lockfiles and CI, data intake, hydration, event partitions, mature history, supervised models, calibration, parity, exact planning, specialist rules, revisions and alternatives, brief entry, intent interpretation, approval, responsive UI, replay, notebook and validation, submission assets and verified handoff. Combine dependent changes and keep under 21 development commits. The definitive ledger is `git log --reverse --oneline`.

| Phase | Slots reserved before commit | What changes |
| --- | ---: | --- |
| Development | 3 | Integrated code and tests |
| A | 2 | Accepted real bundle and regenerated results |
| Assets | No commit | Site checks and local recording |
| B | 1 | Verified links and release materials |

No merge, force push, empty commit or media upload is needed. Use `git push origin HEAD:main` only from this project.

Development closes at 20 reachable commits. The model commit will bring that count to 21 and the verified links commit to 22. This leaves one unused slot beneath the hard ceiling. Recheck the actual graph before any release action.
