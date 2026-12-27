# The game maker. A program lists $GAME_FRAME $GAME_STAGE $GAME_MAKER before its own files; the first two are the shared game frame's, which it stands on.
MK=${MK:-research/keel-maker}; N=research/keel-game; . $N/sources.sh
GAME_MAKER="$MK/lib/words.cap $MK/lib/sheet.cap $MK/lib/asks.cap $MK/lib/made.cap $MK/lib/forms.cap $MK/lib/seen.cap"
