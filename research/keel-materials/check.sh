#!/bin/sh
# Builds Keel's materials library with the native Capstan compiler (no C compiler, no other language) and runs its checks.
#   research/keel-materials/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-materials; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; rm -f "$N/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@" && chmod 700 "$N/build/$out"; }
bad=0
make_ record_checks $RECORD $PROOF "$N/programs/record_checks.cap"
"$N/build/record_checks" || bad=1
make_ stuffs_checks $STUFFS $PROOF $TIMBER "$N/programs/stuffs_checks.cap"
"$N/build/stuffs_checks" || bad=1
make_ pairs_checks $PAIRS $PROOF "$N/programs/pairs_checks.cap"
"$N/build/pairs_checks" || bad=1
make_ load_checks $STUFFS $PROOF $TIMBER "$N/programs/load_checks.cap"
"$N/build/load_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes load_checks short); long=$(bytes load_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every load formula called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ more_checks $MORE $PROOF "$N/programs/more_checks.cap"
"$N/build/more_checks" || bad=1
short=$(bytes more_checks short); long=$(bytes more_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of change.cap and force.cap called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ wells_checks $MORE $PROOF "$N/programs/wells_checks.cap"
"$N/build/wells_checks" || bad=1
make_ canvas_checks $MORE $PROOF "$N/programs/canvas_checks.cap"
"$N/build/canvas_checks" || bad=1
short=$(bytes canvas_checks short); long=$(bytes canvas_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of canvas.cap called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ rigging_checks $MORE $PROOF "$N/programs/rigging_checks.cap"
"$N/build/rigging_checks" || bad=1
short=$(bytes rigging_checks short); long=$(bytes rigging_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of rigging.cap called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ aloft_checks $MORE $PROOF "$N/programs/aloft_checks.cap"
"$N/build/aloft_checks" || bad=1
short=$(bytes aloft_checks short); long=$(bytes aloft_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of aloft.cap called 100 times and 10,000: the same $short bytes allocated"; else echo "FAIL: 100 rounds allocate '$short' bytes and 10,000 '$long'"; bad=1; fi
make_ heel_checks $MORE $PROOF "$N/programs/heel_checks.cap"
"$N/build/heel_checks" || bad=1
short=$(bytes heel_checks short); long=$(bytes heel_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of heel.cap called 100 times and 1,000: the same $short bytes allocated"; else echo "FAIL: 100 rounds allocate '$short' bytes and 1,000 '$long'"; bad=1; fi
make_ squall_checks $MORE $PROOF "$N/programs/squall_checks.cap"
"$N/build/squall_checks" || bad=1
short=$(bytes squall_checks short); long=$(bytes squall_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a ship rolled for 1,000 steps and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ crew_checks $MORE $PROOF "$N/programs/crew_checks.cap"
"$N/build/crew_checks" || bad=1
short=$(bytes crew_checks short); long=$(bytes crew_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a crewed ship for 1,000 steps and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ wall_checks $MORE $PROOF "$N/programs/wall_checks.cap"
"$N/build/wall_checks" || bad=1
short=$(bytes wall_checks short); long=$(bytes wall_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of wall.cap called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ arch_checks $MORE $PROOF "$N/programs/arch_checks.cap"
"$N/build/arch_checks" || bad=1
short=$(bytes arch_checks short); long=$(bytes arch_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: an arch loaded 10 times and 200: the same $short bytes allocated"; else echo "FAIL: 10 arches allocate '$short' bytes and 200 '$long'"; bad=1; fi
make_ chimney_checks $MORE $PROOF "$N/programs/chimney_checks.cap"
"$N/build/chimney_checks" || bad=1
short=$(bytes chimney_checks short); long=$(bytes chimney_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a chimney asked 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ damp_checks $MORE $PROOF "$N/programs/damp_checks.cap"
"$N/build/damp_checks" || bad=1
short=$(bytes damp_checks short); long=$(bytes damp_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: damp and frost for 1,000 steps and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ rot_checks $MORE $PROOF "$N/programs/rot_checks.cap"
"$N/build/rot_checks" || bad=1
short=$(bytes rot_checks short); long=$(bytes rot_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: rot for 1,000 rounds and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ worm_checks $MORE $PROOF "$N/programs/worm_checks.cap"
"$N/build/worm_checks" || bad=1
short=$(bytes worm_checks short); long=$(bytes worm_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: shipworm for 1,000 rounds and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ trapped_checks $MORE $PROOF "$N/programs/trapped_checks.cap"
"$N/build/trapped_checks" || bad=1
short=$(bytes trapped_checks short); long=$(bytes trapped_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: trapped water for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ salt_checks $MORE $PROOF "$N/programs/salt_checks.cap"
"$N/build/salt_checks" || bad=1
short=$(bytes salt_checks short); long=$(bytes salt_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: salted timber for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ rust_checks $MORE $PROOF "$N/programs/rust_checks.cap"
"$N/build/rust_checks" || bad=1
short=$(bytes rust_checks short); long=$(bytes rust_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bolt rusting for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ copper_checks $MORE $PROOF "$N/programs/copper_checks.cap"
"$N/build/copper_checks" || bad=1
short=$(bytes copper_checks short); long=$(bytes copper_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: every formula of copper.cap called 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 rounds allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ ageing_checks $MORE $PROOF "$N/programs/ageing_checks.cap"
"$N/build/ageing_checks" || bad=1
short=$(bytes ageing_checks short); long=$(bytes ageing_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a joint aged 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ row_checks $MORE $PROOF "$N/programs/row_checks.cap"
"$N/build/row_checks" || bad=1
short=$(bytes row_checks short); long=$(bytes row_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a row of bolts pulled 10 times and 1,000: the same $short bytes allocated"; else echo "FAIL: 10 pulls allocate '$short' bytes and 1,000 '$long'"; bad=1; fi
make_ waves_checks $MORE $PROOF "$N/programs/waves_checks.cap"
"$N/build/waves_checks" || bad=1
short=$(bytes waves_checks short); long=$(bytes waves_checks long)
make_ rusty_checks $MORE $PROOF "$N/programs/rusty_checks.cap"
"$N/build/rusty_checks" || bad=1
short=$(bytes rusty_checks short); long=$(bytes rusty_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a rusting joint worked by 1,000 seas and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 seas allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ zinc_checks $MORE $PROOF "$N/programs/zinc_checks.cap"
"$N/build/zinc_checks" || bad=1
short=$(bytes zinc_checks short); long=$(bytes zinc_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a coated bolt followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ pegs_checks $MORE $PROOF "$N/programs/pegs_checks.cap"
"$N/build/pegs_checks" || bad=1
short=$(bytes pegs_checks short); long=$(bytes pegs_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a pegged joint followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ bronze_checks $MORE $PROOF "$N/programs/bronze_checks.cap"
"$N/build/bronze_checks" || bad=1
short=$(bytes bronze_checks short); long=$(bytes bronze_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a copper bolt followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ lye_checks $MORE $PROOF "$N/programs/lye_checks.cap"
"$N/build/lye_checks" || bad=1
short=$(bytes lye_checks short); long=$(bytes lye_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bolt in lye followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ mixed_checks $MORE $PROOF "$N/programs/mixed_checks.cap"
"$N/build/mixed_checks" || bad=1
short=$(bytes mixed_checks short); long=$(bytes mixed_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: bolts and pegs together followed for 1,000 days and 5,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 5,000 '$long'"; bad=1; fi
make_ drawn_checks $MORE $PROOF "$N/programs/drawn_checks.cap"
"$N/build/drawn_checks" || bad=1
short=$(bytes drawn_checks short); long=$(bytes drawn_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a plank pulled off 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 pulls allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ wedged_checks $MORE $PROOF "$N/programs/wedged_checks.cap"
"$N/build/wedged_checks" || bad=1
short=$(bytes wedged_checks short); long=$(bytes wedged_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a wedged peg pulled 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 pulls allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ slack_checks $MORE $PROOF "$N/programs/slack_checks.cap"
"$N/build/slack_checks" || bad=1
short=$(bytes slack_checks short); long=$(bytes slack_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bolt held through 1,000 changes of damp and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 changes of damp allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ clamped_checks $MORE $PROOF "$N/programs/clamped_checks.cap"
"$N/build/clamped_checks" || bad=1
short=$(bytes clamped_checks short); long=$(bytes clamped_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a clamp followed for 1,000 days and 20,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
make_ play_checks $MORE $PROOF "$N/programs/play_checks.cap"
"$N/build/play_checks" || bad=1
short=$(bytes play_checks short); long=$(bytes play_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bolt met by 1,000 waves and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 waves allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ knock_checks $MORE $PROOF "$N/programs/knock_checks.cap"
"$N/build/knock_checks" || bad=1
short=$(bytes knock_checks short); long=$(bytes knock_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bolt knocked through 1,000 seas and 50,000: the same $short bytes allocated"; else echo "FAIL: 1,000 seas allocate '$short' bytes and 50,000 '$long'"; bad=1; fi
make_ strake_checks $MORE $PROOF "$N/programs/strake_checks.cap"
"$N/build/strake_checks" || bad=1
short=$(bytes strake_checks short); long=$(bytes strake_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a plank followed for 5 days and seas and for 100: the same $short bytes allocated"; else echo "FAIL: 5 days allocate '$short' bytes and 100 '$long'"; bad=1; fi
make_ caulked_checks $MORE $PROOF "$N/programs/caulked_checks.cap"
"$N/build/caulked_checks" || bad=1
short=$(bytes caulked_checks short); long=$(bytes caulked_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a seam followed for 1,000 days and 50,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 50,000 '$long'"; bad=1; fi
make_ swollen_checks $MORE $PROOF "$N/programs/swollen_checks.cap"
"$N/build/swollen_checks" || bad=1
short=$(bytes swollen_checks short); long=$(bytes swollen_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a hull's seams pressed 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 presses allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ stiffer_checks $MORE $PROOF "$N/programs/stiffer_checks.cap"
"$N/build/stiffer_checks" || bad=1
short=$(bytes stiffer_checks short); long=$(bytes stiffer_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: timber that softens followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ crushing_checks $MORE $PROOF "$N/programs/crushing_checks.cap"
"$N/build/crushing_checks" || bad=1
short=$(bytes crushing_checks short); long=$(bytes crushing_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: timber that crushes sooner followed for 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ washer_checks $MORE $PROOF "$N/programs/washer_checks.cap"
"$N/build/washer_checks" || bad=1
short=$(bytes washer_checks short); long=$(bytes washer_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a ring pressed 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 presses allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ crosswise_checks $MORE $PROOF "$N/programs/crosswise_checks.cap"
"$N/build/crosswise_checks" || bad=1
short=$(bytes crosswise_checks short); long=$(bytes crosswise_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: hardwoods across the grain, 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 times allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ softwood_checks $MORE $PROOF "$N/programs/softwood_checks.cap"
"$N/build/softwood_checks" || bad=1
short=$(bytes softwood_checks short); long=$(bytes softwood_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: softwoods across the grain, 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 times allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ banded_checks $MORE $PROOF "$N/programs/banded_checks.cap"
"$N/build/banded_checks" || bad=1
short=$(bytes banded_checks short); long=$(bytes banded_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a banded spar, 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ layers_checks $MORE $PROOF "$N/programs/layers_checks.cap"
"$N/build/layers_checks" || bad=1
short=$(bytes layers_checks short); long=$(bytes layers_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: damp through a plank, 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ cupping_checks $MORE $PROOF "$N/programs/cupping_checks.cap"
"$N/build/cupping_checks" || bad=1
short=$(bytes cupping_checks short); long=$(bytes cupping_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a plank that cups, 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ drying_checks $MORE $PROOF "$N/programs/drying_checks.cap"
"$N/build/drying_checks" || bad=1
short=$(bytes drying_checks short); long=$(bytes drying_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a plank that splits as it dries, 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ rent_checks $MORE $PROOF "$N/programs/rent_checks.cap"
"$N/build/rent_checks" || bad=1
short=$(bytes rent_checks short); long=$(bytes rent_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a spar that splits as it dries, 1,000 days and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 days allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ rift_checks $MORE $PROOF "$N/programs/rift_checks.cap"
"$N/build/rift_checks" || bad=1
short=$(bytes rift_checks short); long=$(bytes rift_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a split spar bent and twisted 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 times allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ bored_checks $MORE $PROOF "$N/programs/bored_checks.cap"
"$N/build/bored_checks" || bad=1
short=$(bytes bored_checks short); long=$(bytes bored_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a bored spar worked out 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 times allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ pole_checks $MORE $PROOF "$N/programs/pole_checks.cap"
"$N/build/pole_checks" || bad=1
short=$(bytes pole_checks short); long=$(bytes pole_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a whole spar worked out 10 times and 200: the same $short bytes allocated"; else echo "FAIL: 1,000 times allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ guyed_checks $MORE $PROOF "$N/programs/guyed_checks.cap"
"$N/build/guyed_checks" || bad=1
short=$(bytes guyed_checks short); long=$(bytes guyed_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a stayed mast worked out 5 times and 50: the same $short bytes allocated"; else echo "FAIL: 5 times allocate '$short' bytes and 50 '$long'"; bad=1; fi
make_ topmast_checks $MORE $PROOF "$N/programs/topmast_checks.cap"
"$N/build/topmast_checks" || bad=1
short=$(bytes topmast_checks short); long=$(bytes topmast_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a mast and topmast worked out 5 times and 50: the same $short bytes allocated"; else echo "FAIL: 5 times allocate '$short' bytes and 50 '$long'"; bad=1; fi
make_ tossed_checks $MORE $PROOF "$N/programs/tossed_checks.cap"
"$N/build/tossed_checks" || bad=1
short=$(bytes tossed_checks short); long=$(bytes tossed_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a mast rolled 2 ways and 10: the same $short bytes allocated"; else echo "FAIL: 2 ways allocate '$short' bytes and 10 '$long'"; bad=1; fi
make_ snatch_checks $MORE $PROOF "$N/programs/snatch_checks.cap"
"$N/build/snatch_checks" || bad=1
short=$(bytes snatch_checks short); long=$(bytes snatch_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a mast followed for 1,000 steps and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ eased_checks $MORE $PROOF "$N/programs/eased_checks.cap"
"$N/build/eased_checks" || bad=1
short=$(bytes eased_checks short); long=$(bytes eased_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a rope followed for 10 days and 1,000: the same $short bytes allocated"; else echo "FAIL: 10 days allocate '$short' bytes and 1,000 '$long'"; bad=1; fi
make_ pitched_checks $MORE $PROOF "$N/programs/pitched_checks.cap"
"$N/build/pitched_checks" || bad=1
short=$(bytes pitched_checks short); long=$(bytes pitched_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a mast pitched for 1,000 steps and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ whipped_checks $MORE $PROOF "$N/programs/whipped_checks.cap"
"$N/build/whipped_checks" || bad=1
short=$(bytes whipped_checks short); long=$(bytes whipped_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a whipping mast followed for 1,000 steps and 20,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
make_ sailed_checks $MORE $PROOF "$N/programs/sailed_checks.cap"
"$N/build/sailed_checks" || bad=1
short=$(bytes sailed_checks short); long=$(bytes sailed_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a sail let fly and hauled in over 1,000 steps and 20,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
make_ gybed_checks $MORE $PROOF "$N/programs/gybed_checks.cap"
"$N/build/gybed_checks" || bad=1
short=$(bytes gybed_checks short); long=$(bytes gybed_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: gybing over and over for 1,000 steps and 20,000: the same $short bytes allocated"; else echo "FAIL: 1,000 steps allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
make_ marks_checks $MARKS $PROOF "$N/programs/marks_checks.cap"
"$N/build/marks_checks" || bad=1
short=$(bytes marks_checks short); long=$(bytes marks_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: marks filled in 1,000 times and 100,000: the same $short bytes allocated"; else echo "FAIL: 1,000 marks allocate '$short' bytes and 100,000 '$long'"; bad=1; fi
make_ precious_checks $PRECIOUS $PROOF "$N/programs/precious_checks.cap"
"$N/build/precious_checks" || bad=1
make_ replicas_checks $STUFFS "$N/lib/replicas.cap" $PROOF "$N/programs/replicas_checks.cap"
"$N/build/replicas_checks" || bad=1
make_ figures $STUFFS "$N/programs/figures.cap"; "$N/build/figures" > "$N/build/FIGURES.md"
if cmp -s "$N/build/FIGURES.md" "$N/FIGURES.md"; then echo "PASS: FIGURES.md is what the library says"; else echo "FAIL: FIGURES.md differs from the library: copy build/FIGURES.md over it"; bad=1; fi
# Top-level names are unique across a program, so it must build together with the physics engine, the planked ship and everything that draws.
# That is more than the 250,000 syntax nodes a program may have, so two programs do it: one leaves out the buildings and the airfield, which it has
# stand-ins for, and the other the ships' crews. Every file of theirs must be in one or the other. They meet each other in keel-furniture's check.
OURS=$(ls "$N"/lib/*.cap); HERE=$N; N=research/keel-physics; . "$N/sources.sh"; drawing; THEIRS="$PICTURES $DEMOS $ABOARD"; N=$HERE
one_() { printf '%s\n' "$@" | awk '!seen[$0]++'; }
CREWED=$(one_ $THEIRS | sed "s|/buildings/fabric\.cap|/buildings/no_buildings.cap|;s|/land/airfield\.cap|/land/no_airfield.cap|" | grep -Ev '/render/(estate|indoors|path|film|clean)\.cap|/land/(groundplan|sward)\.cap')
BUILT="$(one_ $THEIRS | grep -Ev '/(people|motion|yard|twin|navy)/') research/keel-twin/lib/yard/loft.cap"
for f in $(one_ $THEIRS); do one_ $CREWED $BUILT | grep -qx "$f" || { echo "FAIL: $f meets the materials in neither program"; bad=1; }; done
for half in "$CREWED" "$BUILT"; do
    if make_ together $(one_ $half $OURS "$PROOF" "$N/programs/together.cap"); then echo "PASS: builds in one program with the physics, the ship and the renderers"; else echo "FAIL: does not build with the physics, the ship and the renderers"; bad=1; fi
done
exit $bad
