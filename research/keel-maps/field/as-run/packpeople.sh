set -e
cd /tmp/bk; for k in guard ours mine afoot crew camp cairo romani gaza summer ward theirs; do [ -s /tmp/men3-$k.txt ] && cp /tmp/men3-$k.txt men-$k.txt; done; for i in 0 1 2 3 4 5 6 7 8 9 26 27 30; do [ -s /tmp/heads/$i.txt ] && cp /tmp/heads/$i.txt head-$i.txt; done; :
cp /tmp/hand-*.txt /tmp/bk/; touch own.txt wells.txt house.txt; F=/home/claude/saddle/research/keel-maps/field; O=${1:-/tmp/try}
grep -v 'twelve\|herd\|saddled\|loose\|fall.json\|plane.json\|rafa.json\|jericho.json' $F/packs.sh | sed "s#\$(dirname \"\$0\")#$F#" > /tmp/packs-people.sh; sh /tmp/packs-people.sh /tmp/bk $O
cp /home/claude/saddle/research/keel-maps/web/field.js /home/claude/saddle/research/keel-maps/web/game.js $O/
