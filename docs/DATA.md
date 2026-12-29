# Data and prediction protocol

## Source and reproducible audit

Backed uses the public YouTube post trajectories released by Xu et al. in
[SMTPD, CVPR 2025](https://arxiv.org/abs/2503.04446).
The [code](https://github.com/zhuwei321/SMTPD) and
[dataset metadata](https://huggingface.co/datasets/zw773577332/SMTPD)
indicate Apache-2.0. The card's prose remains an incomplete template.
Research access conveys no advertising rights to creators' content.
The dataset authors filtered missing, incomplete, deleted and outlying
trajectories. This curation and today's availability filter can both bias the sample.

Use Python 3.11 in the project environment for the private audit.

```sh
python scripts/prepare_data.py --data-root private --output-root private/prepared --max-requests 2100
```

The command downloads [basic_view_pn.csv](https://huggingface.co/datasets/zw773577332/SMTPD/resolve/main/basic_view_pn.csv)
when the exact file is absent. The mixed dataset's online viewer can fail.
No image archive, scraping or live engagement statistics are needed.
Source revision at inspection was `455c030cf97efd1614d32cd009b903db87edb146`.
The required file has 608,627,296 bytes and SHA-256
`1c7647f513d69c5926319bc690004b5efabd6f058938c741a81c979cd84a1ed5`.
Missing credentials leave a blocked readiness record and a nonzero exit.
The full training notebook calls the same preparation function.

The following counts were computed from that exact file on 28 December 2026,
before any date lookup. These are source checks, separate from evaluation.

| Check | Count |
| --- | ---: |
| Source rows | 282,481 |
| Distinct video IDs | 282,161 |
| IDs quarantined in full for conflicting records | 197 |
| Remaining posts after also collapsing exact repeats | 281,964 |
| Distinct archived creator URL strings | 153,174 |
| Groups with at least five posts before validating URL strings | 6,960 |
| Posts in those groups | 96,566 |
| Posts under one invalid single-character URL placeholder | 11,292 |
| Valid repeated creator groups | 6,959 |
| Eligible posts before public-status checks | 85,274 |
| Repeated groups with varying normalized subscriber values | 6,455 |
| Missing subscriber values among eligible posts | 0 |
| First whole-group prefix at seed 2027 | 30,004 posts, 2,582 groups |

The placeholder cannot identify one account. Grouping those rows together
would create a spurious creator. Keep URL path case, trim trailing slashes
and collapse recognized YouTube host variants. No display names are used as
keys. After duplicate checks, keep whole groups with at least five posts.
This is a retrospective cohort restriction. Sort by SHA-256 of the namespace,
seed and normalized URL, then issue sequential pseudonyms. Aliases are
reproducible and potentially reversible. Publication ties use video ID order.

## Private hydration and terms

The CSV has no calendar dates. With the owner's restricted `YOUTUBE_API_KEY`,
[videos.list](https://developers.google.com/youtube/data/reference/rest/v3/videos/list)
requests only IDs, publication timestamps and privacy status. These are
later-retrieved event metadata. A change in visibility can affect
[publishedAt](https://developers.google.com/youtube/data/reference/rest/v3/videos).
Reject dates before the platform existed, in the future or after the
original paper. Keep only explicitly public records. Report omitted,
non-public, malformed and pending records separately.

Check the project's available free quota in Google Cloud before running.
The [quota table](https://developers.google.com/youtube/data/determine_quota_cost)
lists one unit per videos.list request. At 50 IDs per batch the initial
prefix takes 601 calls. The original 96,566 rows would require 1,932.
After excluding the invalid group, all valid rows take about 1,706 plus
partial batches and retries. One request runs at a time. Stop on 403 or
429, count every attempt and allow at most two retries for transient
failures. No paid fallback is implemented.

The private SQLite checkpoint stores retrieval times, response digests,
HTTP success codes, classifications and UTC times. Reuse a trusted
private `backed_private/` directory from prior output under `DATA_ROOT`
to resume. Omitted and private records are cached as well. Hydration
purges entries at 29 days and counts changed classifications on refresh.
An idle notebook cannot clean old files. Delete or refresh every stored
copy within 30 days, including local backups and previous Kaggle versions.
Keep notebook outputs private except for the validated anonymous archive.

Review [YouTube's developer policies](https://developers.google.com/youtube/terms/developer-policies)
before using the API. Section III.E.4 restricts retention and derivation of
metrics from API data. Section III.L describes additional permissions for
audited developers. Confirm authorization for the proposed timing analyses
and their release. This repository cannot establish permission. Engagement
labels come from SMTPD. Backed produces its own forecasts and scenarios
independently of YouTube's services.

## Chronology and support gates

The rules below describe the first attempt. The longest run lasted 15 days. The released model instead uses [the subsequent adaptive search](ADAPTIVE_CALENDAR_PROTOCOL.md) across six complete prediction windows. See that record for the selection limitations and actual dates.

1. Expand along fixed creator prefixes of 30,000 posts, 60,000 posts,
   then all valid repeated groups. Include the entire group crossing a
   boundary. Stop at the first sufficient prefix. Support uses publication
   times and counts only.
2. Identify uninterrupted calendar runs with at least one sampled post
   per UTC day. Try a 14-day search window, then 7, 3 and 1 days if needed.
   For each width inspect the longest runs first, earliest on ties.
   Every eligible cutoff has a complete next-post window within the run.
   Each released post has a full 30-day trajectory, covering follow-up.
3. Allow nine days for initial history and eight days between adjacent
   partitions for label maturity. Align the final search window to the
   last day's end. Divide nonoverlapping windows between training,
   tuning, calibration and test with each later partition assigned
   15% rounded to the nearest integer, at least one. Evenly sample
   up to 18, 5, 5 and 5 cutoffs respectively for bounded runtime.
4. Each cutoff needs a creator with mature history and a subsequently
   observed post. Require at least 40, 8, 12 and 10 such examples per
   partition, respectively. These are engineering floors. Small samples
   still yield weak estimates. Insufficient support blocks release.
5. At each decision include creators with a known prior posting. The label
   is the first subsequent sampled post in the window. Right-censored
   events, complete windows without a post, unavailable outcomes and
   observed posts are distinct states. Only observed outcomes enter
   regression. A complete sampled window does not prove complete
   coverage of a creator's actual activity.

The release's `data_readiness.json` records daily counts, attrition by
topic and history length, cutoffs, target support, embargoes and trend
statistics. A creator can recur over time. Target videos never recur.
Calibration labels must mature before the first test decision.

## Features and interpretation

Invert each daily popularity score with float64 as
`views = day * (2**score - 1)`. Check finiteness, nonnegativity and
within-post decreases over 1.5 views. The largest decrease in the actual
file was about 0.000000328 views. The Day 7 observation is cumulative,
recorded on a daily cadence. It measures neither exact rolling 168-hour
activity nor unique people. A prior outcome is eligible only after eight
days including the observation lag.

Use arithmetic means of the last 3, 5 and 10 mature posts before logging.
Also include robust spread, prior posting frequency and recency, support
flags and past topic proportions. For zero mature history, use the topic
mean shrunk by ten global pseudo-observations, frozen at the first training
decision. A sparse-history feature shrinks up to ten recent views toward
that prior with weight three. No future creative or early target-day
statistics enter predictors. Historical categories and sanitized title
lengths are treated as publication-time proxies. Archived text and images
could have been recorded or edited later.

Ignore supplied normalized duration, length and subscriber fields in the
strict model. The follower comparator separately uses median archived
subscriber rank over retained posts, with minimum rank for sensitivity.
Snapshot timing is unknown. These values cannot establish follower counts.

Trend Scout compares three weekly posting shares in the sampled corpus.
It weights the last two changes 0.65 and 0.35, damps the slope by half,
and shrinks it by `n/(n+40)`. The seven-day projection is compared with
the latest flat share. Require at least six active dates per week,
20 topic posts and a nonzero current share. Report insufficient evidence
otherwise. The last 21 days of mature outcomes provide topic context.
Lifestyle pools Howto & Style with People & Blogs. It provides a broad
content proxy and cannot verify sunscreen affinity, location or student age.

Optional text fusion embeds only sanitized historical titles with
[multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
at Apache-2.0 revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`.
The encoder is frozen. Batched private embeddings use GPU mixed precision
when available. Average the last ten, append dispersion, and fit PCA only
on training events. No source text or raw vectors enter the public bundle.
The default metadata mode needs no transformer or image download.
