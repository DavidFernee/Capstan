#!/bin/sh
# Draws the line tight round a pin of her pin boards and writes capstan/fall_pin.cap. Run it again when keel-sailing's belaying.cap changes.
set -e
cd "$(dirname "$0")/../../.."
K=research/keel-k7
build/capstanc build --strict --release --root . -o $K/build/fall_pin.c $K/lib/materials/materials.cap $K/lib/core/mesh.cap $K/lib/core/noise.cap research/keel-sailing/lib/belaying.cap $K/tools/fall_pin.cap
cc -O2 -std=gnu11 -w -DCAP_ARENA=0 -Iruntime -o $K/build/fall_pin $K/build/fall_pin.c
{
    echo "// Written by tools/fall_pin.sh, not by hand. The line round a pin of her pin boards, as Keel sailing draws it tight: 55 mm from the pin to the"
    echo "// board's face, half a board of 28, and a line of 9 mm half through. x, y and z of each place in turn."
    echo "export const Pin FALL_PIN=new Pin{front:55,thick:28,r:9,lies:fall_lies_(\"$($K/build/fall_pin).\")};"
    cat <<'CAP'
// Whole numbers out of a line of them, spaces between and a full stop at the end.
export List<int> whole_numbers(string s){
    List<int> l=new List<int>();int n=0;bool less=false;bool more=true;
    for(int i=0;more;i+=1){int c=s.at(i);if(c==46){more=false;}
        if(!more||c==32){if(less){n=0-n;}l.push(n);n=0;less=false;}else if(c==45){less=true;}else{n=n*10+c-48;}}
    return l;
}
List<P3> fall_lies_(string s){List<int> n=whole_numbers(s);List<P3> l=new List<P3>();for(int i=0;i+2<n.len();i+=3){l.push(p3(n[i],n[i+1],n[i+2]));}return l;}
CAP
} > $K/build/fall_pin.out
mv $K/build/fall_pin.out $K/capstan/fall_pin.cap
