# build_grid.R -- The Circle Line planner's hexagon grid: hexagons 1/5 mile
# (1,056 ft) across, flat side to flat side, in Illinois State Plane East
# (EPSG:3435), covering every municipality with a CTA rail station (from the
# Census TIGERweb incorporated places, cta_rail_municipalities.geojson).
#
# Writes build/grid/hexes.geojson (polygons) and hex_points.csv
# (id, lat, lon of each centroid -- r5r's origins and destinations).
#
# Usage:  Rscript build/grid/build_grid.R   (from the circleline repo root)
suppressMessages(library(sf))
DIR <- "build/grid"
muni <- st_transform(st_read(file.path(DIR, "cta_rail_municipalities.geojson"), quiet=TRUE), 3435)
area <- st_union(muni)
hex <- st_make_grid(area, cellsize=1056, square=FALSE)
hex <- hex[lengths(st_intersects(hex, area)) > 0]
hex <- st_sf(id=sprintf("h%05d", seq_along(hex)), geometry=hex)
pts <- st_transform(st_centroid(hex), 4326)
xy <- st_coordinates(pts)
write.csv(data.frame(id=hex$id, lat=round(xy[,2], 6), lon=round(xy[,1], 6)),
          file.path(DIR, "hex_points.csv"), row.names=FALSE)
st_write(st_transform(hex, 4326), file.path(DIR, "hexes.geojson"), delete_dsn=TRUE, quiet=TRUE)
cat(nrow(hex), "hexagons\n")
