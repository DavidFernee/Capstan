#!/bin/zsh -f
# Start every kernel of a pack made by tests/helm/mac.py on this Mac, each in a virtual machine of its own. It writes only
# in ./out, and needs nothing that macOS does not have.
cd -- "${0:A:h}" || exit 1
mkdir -p out
: > out/ended.txt
for kernel in kernels/*(N); do
    name=${kernel:t}
    board=./board
    [[ $name == isolation ]] && board=./board-test
    $board -t 60 $kernel > out/$name.txt 2> out/$name.err
    print -r -- "$name $?" >> out/ended.txt
done
sw_vers > out/mac.txt
sysctl -n machdep.cpu.brand_string >> out/mac.txt
print -r -- "started $(wc -l < out/ended.txt | tr -d ' ') kernels; $(grep -c ' 0$' out/ended.txt) switched the board off"
print -r -- '----'; tail -n 1 -q out/*.txt | grep 'Helm: off' | sort | uniq -c
cat out/a_first.txt out/a_first.err; tail -n 25 out/robot.txt; cat out/robot.err out/isolation.err; cat out/mac.txt
