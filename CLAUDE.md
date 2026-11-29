# Circle Line trip planner

Draft trip planner comparing Chicago transit trips today with the proposed CTA Circle Line
(Jeff Sriver's DRAFT schedule), an assumed Western Avenue BRT, and the CrossTowner + Red Line
Extension. See `README.md` (overview) and `build/README.md` (data pipeline).

## Live site and deploys

- https://circle.stevevance.net/ -- GitHub Pages from `main` of `stevevance/circleline`
  (legacy branch build, `CNAME` at the root; DNS is a CNAME at DreamHost to `stevevance.github.io`).
- Every push to `main` publishes the whole repo, so commit and push only when Steven asks.
- Changing the custom domain in the repo's Pages settings commits to `CNAME`: `git pull` afterward.
- The travel-time matrices (`data/matrix/`, about 610 MB) stay on GitHub Pages (Steven's
  decision); a full re-run adds that much again to git history.

## Credit and privacy

- Credit Steven as "Steven Vance" alone. The Circle Line is Jeff Sriver's proposal; the
  CrossTowner is Scott's (BuildTheTunnel).
- Jeff's DRAFT source files are in `build/jeff/`, gitignored. Never commit or publish them.
- No secrets in tracked files (droplet logs and `.droplet-name` are gitignored).

## Local testing

```
cd ~/Sites/circleline && python3 -m http.server 8000
```

Open http://localhost:8000/ and hard-reload (Cmd-Shift-R) after editing `app.js`. Address search
uses the BuildTheTunnel planner's Cloudflare Worker (`config.js` `workerBase`), whose
`ALLOWED_ORIGINS` (in `~/Sites/BuildTheTunnel/worker/wrangler.toml`) lists
`http://localhost:8000` and `https://circle.stevevance.net`.

## Data and routing

- Networks (`build/networks.json`) and matrix folders: `today`, `south`/`full` (Circle phase),
  `brt`, `x` (CrossTowner + RLE), and their combinations (`full_x_brt`, ...). Cells are
  `{m: median minutes over 8:00-8:30, legs: [...]}`; the legs are the 8:00 departure.
- The Circle replaces the Purple Line; the BRT replaces the X49 (#49 and #49B stay).
- Routing reuses BuildTheTunnel's r5r scripts (`$BTT`, default `~/Sites/BuildTheTunnel`;
  the `PLANNER_*` env overrides live in its `circle-line-planner` worktree) and its GTFS inputs.
- Don't run r5r on this Mac (it crashed it). Use `build/run_on_droplet.sh` (Docker on a temporary
  DigitalOcean `c-32`, 3 networks at a time; about 5 h and $5 for 9 networks). Keep r5r at 2.4.0.
  Never edit a shell script while it's running. After a restart, `ssh-add --apple-load-keychain`.
- Map-only data, no rerun needed: `build/build_bus_shapes.py` (CTA bus route paths) and the
  `brt_stop` positions written by `build/build_stations.py`.

## Writing

Sentence-case headings, American English, concise. Steven prefers tables for structured answers.
