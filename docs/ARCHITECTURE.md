# The decision loop

## Language and trust boundaries

The browser sends a fictional brief and revision number to the same-origin POST handler. The server keeps the Gemini key out of the browser, treats the brief as untrusted data and checks a strict schema. It rejects mismatched explicit amounts, unsupported actions, unknown aliases and stale revisions. The provider cannot invoke tools, spend money or approve. A client can request local rules. A failed interpretation leaves the prior revision intact. Use the amount and risk controls if the provider is unavailable.

The brief endpoint limits provider attempts to 12 per minute per running server instance. Cold starts reset this counter and parallel instances have separate counters. This limits accidental bursts only. A public production service with a shared spend budget would need durable rate limits and abuse monitoring. Do not submit confidential briefs. Drafts persist in the local browser, and provider calls can send brief text to Gemini.

## Forecast and allocation

A local draft contains a manager request, editable assumptions and an immutable history of revisions. Only an explicit click approves a specific revision. The server validates untrusted language and compact model files. The same TypeScript policy solves the interactive plan and the offline replay. Python owns archive access, temporal materialization, supervised learning and evaluation.

```
SMTPD + minimal public status and publication metadata
  -> mature histories at chronological campaign cutoffs
  -> train / tune -> freeze -> calibrate -> later observed outcomes
  -> numeric model + anonymous catalog + residuals + evaluation
  -> validated import -> Next.js server scoring
  -> constrained offers -> common scenarios -> review -> approval
```

The app never needs the original archive or a Python service. A development bundle exercises the decisions until a validated release replaces it. A model is usable as evidence only after acquisition, chronology, training, actual baselines, coverage, replay and parity pass. A deployment is separately verified against its model version.
