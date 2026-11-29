# The Circle Line planner's routing environment: R + r5r (R5) + JDK 21 + Python,
# for the precompute chain (BuildTheTunnel's precompute_legs_8am.R,
# merge_median_into_legs.R, add_leg_frequency.py). Built and run on a temporary
# droplet by build/run_on_droplet.sh; the scripts, inputs and outputs are mounted.
FROM rocker/r2u:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
      openjdk-21-jdk-headless python3 \
      r-cran-data.table r-cran-jsonlite r-cran-sf r-cran-rjava r-cran-remotes r-cran-checkmate \
      r-cran-cli r-cran-sfheaders r-cran-zip r-cran-rlang \
 && R CMD javareconf \
 && rm -rf /var/lib/apt/lists/*

# Same r5r as the Mac runs, so results match the earlier networks.
RUN Rscript -e 'remotes::install_version("r5r", version = "2.4.0", upgrade = "never", repos = "https://cloud.r-project.org")' \
 && Rscript -e 'library(r5r); f <- get0("download_r5", asNamespace("r5r")); if (!is.null(f)) f(quiet = TRUE); cat("r5r", as.character(packageVersion("r5r")), "\n")'

COPY run_network.sh run_all.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/run_network.sh /usr/local/bin/run_all.sh
WORKDIR /work
