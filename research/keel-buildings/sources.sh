# Which files make up each program. Sourced by check.sh and web/build.sh; run from the root of the repository.
P=research/keel-physics; H=research/keel-buildings
ENGINE="research/keel-twin/lib/science/real.cap $P/lib/number.cap $P/lib/solid.cap $P/lib/body.cap $P/lib/contact.cap $P/lib/solve.cap $P/lib/joint.cap $P/lib/world.cap $P/lib/vehicle.cap $P/lib/clash.cap"
HOUSES="$H/lib/makes.cap $H/lib/crumbs.cap $H/lib/pillar.cap $H/lib/rubble.cap $H/lib/upright.cap $H/lib/building.cap $H/lib/houses.cap $H/lib/craft.cap $H/lib/wreck.cap"
