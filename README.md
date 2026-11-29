# CTA Circle Line trip planner (draft)

https://circle.stevevance.net/

A rough-draft trip planner that compares Chicago-area transit trips today with trips on
the proposed CTA Circle Line, a re-routed and extended Purple Line, in either of its two
phases.

**This is a draft.** The schedule and alignment are Jeff Sriver's DRAFT of 26 August 2026,
and they may change. Routed with Conveyal R5 (r5r) by Steven Vance. Map data ©
OpenStreetMap contributors.

## How it's built

This repo holds only the static page and its data. Everything in `data/` is generated
in the BuildTheTunnel repo's `analysis/circle/` (branch `worktree-circle-line-planner`)
by `analysis/circle/run_circle_precompute.sh`, then copied here:

```
rsync -a --delete --exclude CNAME --exclude README.md --exclude .nojekyll \
  --exclude .gitignore --exclude .git <BuildTheTunnel>/circleline/ ~/Sites/circleline/
```

Address search goes through the BuildTheTunnel planner's Cloudflare Worker, which must
list `https://circle.stevevance.net` in `ALLOWED_ORIGINS`.
