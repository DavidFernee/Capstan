set -e
cd /home/claude/w-snd2; N=research/beersheba-sound; . $N/sources.sh; mkdir -p $N/build
sed 's/^void rush(/export void rush(/;s/^void wind(/export void wind(/' $N/lib/scene.cap > $N/build/scene.cap; cp /home/claude/saddle/research/keel-maps/field/bake_sound.cap $N/build/bake.cap; cp /home/claude/saddle/research/keel-maps/field/bake_piano.cap $N/build/piano.cap
bin/capstan build --strict $(echo $SOUND | sed "s#$N/lib/scene.cap#$N/build/scene.cap#") $N/build/piano.cap $N/build/bake.cap -o $N/build/bake
python3 -I -S bin/capstan-launch $N/build/bake $N/build/reel.wav > /tmp/reel.txt
sh /home/claude/saddle/research/keel-maps/field/voice.sh $N/build/reel.wav /tmp/reel.txt /home/claude/saddle/build/campaign sergeant=/tmp/voice/sergeant.wav trooper=/tmp/voice/trooper.wav major=/tmp/voice/major.wav orders=/tmp/voice/orders.wav
