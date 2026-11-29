# CTA Circle Line trip planner (draft)

https://circle.stevevance.net/

A rough-draft trip planner that compares Chicago-area transit trips today with trips on
the proposed CTA Circle Line, a re-routed and extended Purple Line, in either of its two
phases. It can also compare an assumed Western Avenue bus rapid transit line
(Howard to 79th) and the CrossTowner tunnel with the Red Line Extension, each alone
and all together.

**This is a draft.** The schedule and alignment are Jeff Sriver's DRAFT of 26 August 2026,
and they may change. Routed with Conveyal R5 (r5r) by Steven Vance. Map data ©
OpenStreetMap contributors.

## How it's built

The page and its data are at the repo root. `build/` holds the scripts that make
`data/` from Jeff's schedule (see `build/README.md`); the routing step reuses the
BuildTheTunnel repo's r5r scripts and networks. Jeff's source files aren't in the
repo.

Address search goes through the BuildTheTunnel planner's Cloudflare Worker, which
lists `https://circle.stevevance.net` in `ALLOWED_ORIGINS`.
