# Which files make up each program. Sourced by check.sh and web/build.sh, from the top of the repository.
H=research/keel-fire
REAL=research/keel-twin/lib/science/real.cap
FIRE="$H/lib/water.cap $H/lib/cases.cap $H/lib/weather.cap $H/lib/spread.cap $H/lib/country.cap $H/lib/valley.cap $H/lib/fauna.cap"
INSIDE="$H/lib/water.cap $H/lib/inside.cap $H/lib/goods.cap $H/lib/quick.cap"      # fires in buildings; needs REAL and nothing else
