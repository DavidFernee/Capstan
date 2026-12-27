# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
K=research/keel-k7/lib
SENSE="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap research/keel-twin/lib/science/real.cap"
MOVING="$SENSE $N/lib/bones.cap $N/lib/sinews.cap $N/lib/living.cap $N/lib/will.cap"
MOVING="$MOVING $N/lib/deeds.cap $N/lib/etude.cap $N/lib/practice.cap"
LINE="$MOVING $N/lib/line.cap $N/lib/heave.cap $N/lib/line_table.cap $N/lib/belay.cap $N/lib/clip.cap $N/lib/knife.cap"
SQUEEZED="$N/lib/bellows.cap $N/lib/player.cap"
LIGHT="research/keel-furniture/lib/carved.cap research/keel-furniture/lib/glade.cap research/keel-athletes/lib/build.cap research/keel-athletes/lib/rig.cap research/keel-visage/lib/putty.cap research/keel-athletes/lib/thews.cap $N/lib/nobody.cap research/keel-athletes/lib/lungs.cap research/keel-athletes/lib/breath.cap research/keel-athletes/lib/clay.cap research/keel-athletes/lib/skin_tone.cap research/keel-furniture/lib/polish.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
WORN="$SENSE $N/lib/bones.cap $N/lib/sinews.cap $N/lib/living.cap $N/lib/will.cap $LIGHT $PIXELS research/keel-athletes/lib/camera.cap $N/lib/studio.cap $N/lib/complexion.cap $N/lib/skin.cap $N/lib/worn.cap"          # all that a body needs to wear a hand
SEEN="$MOVING $LIGHT $PIXELS research/keel-athletes/lib/camera.cap $N/lib/studio.cap $N/lib/complexion.cap $N/lib/skin.cap $N/lib/worn.cap $N/lib/props.cap $N/lib/under.cap $N/lib/scenes.cap"
ON_LINE="$SEEN $N/lib/line.cap $N/lib/heave.cap $N/lib/line_table.cap $N/lib/belay.cap $N/lib/roped.cap"
GRIPPED="$SEEN $N/lib/pinch.cap $N/lib/cupped.cap $N/lib/penned.cap $N/lib/guided.cap"          # a thin stick, a tumbler, a spoon or pen, a table knife: from Keel eating (#1400)
AT_BOARD="$ON_LINE $N/lib/knife.cap $N/lib/sliced.cap"
RECORDED="$MOVING $SQUEEZED $N/lib/recording.cap"
ASKED="$RECORDED $N/lib/line.cap research/keel-movement/lib/movement.cap $N/lib/asked.cap $N/lib/asked_line.cap $N/lib/whistle.cap $N/lib/piper.cap $N/lib/asked_pipe.cap"          # the movement is in #1366
VERSUCH="$MOVING $N/lib/scales.cap research/keel-movement/lib/movement.cap research/keel-movement/lib/bach.cap"          # as is the table of Bach's fingering
PASSAGES="$VERSUCH research/keel-movement/lib/bach_passages.cap $N/lib/passage.cap"          # his chords, thirds, held notes and leaps
HELD="$SEEN $SQUEEZED $N/lib/squeezed.cap"
REEDS="$MOVING $SQUEEZED research/keel-furniture/lib/carved.cap $N/lib/strings.cap $N/lib/room.cap $N/lib/reed.cap lib/halyard/wave_write.cap"          # as SOUND below
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_                # the piano, and what it is made of
PIANO="$FURNITURE research/keel-furniture/lib/glade.cap research/keel-furniture/lib/polish.cap research/keel-athletes/lib/build.cap research/keel-athletes/lib/rig.cap research/keel-visage/lib/putty.cap research/keel-athletes/lib/thews.cap $N/lib/nobody.cap research/keel-athletes/lib/lungs.cap research/keel-athletes/lib/breath.cap research/keel-athletes/lib/clay.cap research/keel-athletes/lib/skin_tone.cap $PIXELS $N/lib/bones.cap $N/lib/sinews.cap $N/lib/living.cap $N/lib/will.cap $N/lib/deeds.cap $N/lib/etude.cap $N/lib/practice.cap research/keel-athletes/lib/camera.cap $N/lib/studio.cap $N/lib/complexion.cap $N/lib/skin.cap $N/lib/props.cap $N/lib/under.cap $N/lib/scenes.cap $N/lib/recital.cap"
PLAYED="$MOVING $N/lib/scales.cap $SQUEEZED research/keel-furniture/lib/carved.cap $N/lib/strings.cap $N/lib/room.cap $N/lib/reed.cap $N/lib/wire.cap $N/lib/whistle.cap $N/lib/piper.cap $N/lib/line.cap $N/lib/heave.cap $N/lib/line_table.cap $N/lib/belay.cap $N/lib/clip.cap $N/lib/knife.cap"
SOUND="$MOVING research/keel-furniture/lib/carved.cap $N/lib/strings.cap $N/lib/room.cap $N/lib/wire.cap lib/halyard/wave_write.cap"          # the last is in #1247, whose compiler this needs
PIPED="$SEEN $N/lib/whistle.cap $N/lib/piper.cap $N/lib/piped.cap"
BOWED="$N/lib/whistle.cap $N/lib/piper.cap $N/lib/fiddler.cap $N/lib/bow.cap $N/lib/phrasing.cap $N/lib/bowed.cap $N/lib/nutcracker.cap $N/lib/bow_rows.cap"
WINDED="$BOWED $N/lib/woodwind.cap $N/lib/blown.cap $N/lib/breath.cap $N/lib/slide.cap"
DRUMMED="$BOWED $N/lib/sticks.cap"
ORCHESTRA="$MOVING $WINDED $N/lib/sticks.cap $N/lib/keyed.cap $N/lib/pedals.cap"
FIDDLED="$SEEN $BOWED $N/lib/violin.cap $N/lib/fiddled.cap"
TURNED="$FIDDLED $N/lib/woodwind.cap $N/lib/blown.cap $N/lib/breath.cap $N/lib/sticks.cap $N/lib/turned.cap $N/lib/line.cap $N/lib/winded.cap"
PIPE_SOUND="$SOUND $N/lib/whistle.cap $N/lib/piper.cap"
BACH="research/keel-movement/lib/movement.cap research/keel-movement/lib/bach.cap $N/lib/as_written.cap $N/lib/piece.cap"          # add to $PIANO or $SOUND
# Reading a score and playing it, whatever it is.
SIGHT="$ORCHESTRA lib/std/text.cap $(for f in score fingers sight reads; do echo research/keel-hands/lib/$f.cap; done)"
STRUNG="$SIGHT $N/lib/adorned.cap $N/lib/strung.cap"
