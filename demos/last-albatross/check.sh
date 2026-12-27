set -eu
# Compile in the same module as the private prototype decoders.
root=../../..
cat "$root/lib/halyard/core.cap" > Combined.cap
sed '/^import "core.cap";/d' "$root"/lib/halyard/{shanty,deadeye}.cap >> Combined.cap
cat Check.cap >> Combined.cap
"$root/bin/capstan" build --strict "$root/lib/std/text.cap" Combined.cap -o filmcheck
"$root/bin/capstan-launch" ./filmcheck
