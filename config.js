/*
 * config.js -- runtime configuration for the CTA Circle Line trip planner
 * (rough draft; a copy of planner/config.js).
 */
window.PLANNER_CONFIG = {
  /* Cloudflare Worker base URL: serves /geocode (Geocode.earth proxy) and
   * /email (advocacy-list capture). Replace after `wrangler deploy`. */
  workerBase: "https://buildthetunnel-planner.buildthetunnel.workers.dev",

  /* Where the precomputed static data lives, relative to this page. */
  dataBase: "data",

  /* Cache-busting stamp for the static data, bumped whenever the matrix is
   * rebuilt. The station list and the matrix shards have to agree -- a browser
   * holding yesterday's stations.json against today's shards can't resolve the
   * station a leg names -- and GitHub Pages serves both with a short max-age,
   * so without this a returning visitor gets a few minutes of mismatch after a
   * deploy. Appended to every data URL, so a rebuild invalidates them together. */
  dataVersion: "circle-draft-1",

  /* Draft: log nothing to the Worker (it still proxies geocoding). */
  draft: true,

  /* Departure-time slice(s), matching planner/data/matrix/<net>/<slice>/.
   * A single weekday 8 AM departure: "the first/best trip if you leave at 8:00". */
  slices: [
    { id: "0800", label: "Weekday, leaving at 8 AM" }
  ],

  /* Network keys -> display labels. The scenario is the Circle Line phase
   * picked with the switch; its shards live in data/matrix/<phase>/. */
  networks: [
    { id: "today",    label: "Today" },
    { id: "scenario", label: "With the Circle Line" }
  ],
  phases: [
    { id: "south", label: "South Segment" },
    { id: "full",  label: "full loop" }
  ],
  defaultPhase: "south",

  /* Example locations shown as quick-pick chips under the From/To fields
   * (coords hardcoded so no geocode call is needed). The first two match the
   * input placeholders. */
  examples: [
    { label: "71st & Exchange, Chicago", lat: 41.7653, lon: -87.5658 },
    { label: "Chicago Botanic Garden",   lat: 42.1489, lon: -87.7887 },
    { label: "Arlington Heights",        lat: 42.0842, lon: -87.9836 }
  ],
  
  /* Curated example trips shown as one-click buttons (Option A). Coordinates
   * are the authoritative view_places station centroids. */
  predefined_trips: [
    {
      title: "Midway Airport to the Illinois Medical District",
      blurb: "Orange Line to Ashland/Archer, then the Circle Line up the new link to Congress.",
      from: { label: "Midway Airport (Gate B1)",   lat: 41.788456, lon: -87.742437 },
      to:   { label: "Rush University Medical Center", lat: 41.8746, lon: -87.6690 }
    },
    {
      title: "Evanston to the Illinois Medical District",
      blurb: "One seat from Davis Street down State Street and around to Paulina.",
      from: { label: "Davis Street (Evanston)",    lat: 42.048064, lon: -87.684822 },
      to:   { label: "Rush University Medical Center", lat: 41.8746, lon: -87.6690 }
    },
    {
      title: "Chinatown to the United Center",
      blurb: "Across the South and West sides without going through the Loop.",
      from: { label: "Chinatown (Cermak & Wentworth)", lat: 41.8527, lon: -87.6322 },
      to:   { label: "1901 W. Madison St. (United Center)", lat: 41.8810, lon: -87.6741 }
    },
    {
      title: "Pilsen to the Water Tower",
      blurb: "From the new Blue Island/Cermak station straight up State Street.",
      from: { label: "Pilsen (18th & Blue Island)", lat: 41.8578, lon: -87.6610 },
      to:   { label: "Water Tower (Michigan & Chicago)", lat: 41.8972, lon: -87.6244 }
    },
    {
      title: "Fulton Market to Chinatown",
      blurb: "Ashland/Lake to 18th/Clark on the Circle Line.",
      from: { label: "Fulton Market (Fulton & Ashland)", lat: 41.8868, lon: -87.6668 },
      to:   { label: "Chinatown (Cermak & Wentworth)",   lat: 41.8527, lon: -87.6322 }
    },
    {
      title: "West Town to the Illinois Medical District",
      blurb: "Switch to the full loop: the Ashland subway's Chicago/Ashland station.",
      from: { label: "West Town (Chicago & Ashland)", lat: 41.8962, lon: -87.6668 },
      to:   { label: "Rush University Medical Center", lat: 41.8746, lon: -87.6690 }
    },
    {
      title: "North/Clybourn to Pilsen",
      blurb: "Switch to the full loop: down the Ashland subway instead of through the Loop.",
      from: { label: "North & Clybourn",           lat: 41.9107, lon: -87.6492 },
      to:   { label: "Pilsen (18th & Blue Island)", lat: 41.8578, lon: -87.6610 }
    }
  ],

  /* Walk model -- must match precompute_matrix.R. */
  walkSpeedKmh: 4.43,   /* 2.75 mph */
  maxWalkMin: 20,       /* access/egress cap; also the matrix's max_walk_time */
  detourFactor: 1.3,    /* straight-line -> street-network fudge; only used when
                           the walking network can't be loaded (see walkBase) */
  /* Origin stations to try: the 8 closest by walking time. Each one costs a
   * matrix shard download (~11 KB gzipped), so they're capped; destination
   * stations cost nothing extra (they're cells in shards already loaded), so
   * every station within maxWalkMin of the destination is tried. In a test of
   * 91 sample trips, a cap of 3 lost a faster trip 5 times and 5 lost one
   * twice; 8 lost none against trying every station in reach. */
  nearestK: 8,

  /* The walking network: OpenStreetMap streets and paths, prebuilt into ~1 km
   * tiles by planner/tools/build-walk-tiles.mjs and uploaded to R2 with
   * planner/tools/upload-walk-tiles.sh <version>; the buildthetunnel-media
   * Worker (media-worker/) serves them, open to any origin. Each build gets its
   * own folder (the Worker's responses are cached for a year): after a rebuild,
   * upload it under a new version and set that here, at the end of walkBase and
   * as walkVersion. ("data/walk" reads a local build instead, for testing.) */
  walkBase: "https://buildthetunnel-media.buildthetunnel.workers.dev/walk/2026-11-27",
  walkVersion: "2026-11-27"
};
