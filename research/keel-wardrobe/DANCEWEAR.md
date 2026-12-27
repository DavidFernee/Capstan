# Dancewear: a tutu and pointe shoes for anybody

The Dying Swan's skirt and shoes, moved here so that every dancer can wear them. Both are cut for whoever is given, so there are no sizes to choose.

```
Rig r=rigged(b,pose);  Clay q=body_clay(b,r);  Sharer s=sharer(b,r);

Tutu t=tutu(q,b,r);  t.settle(rig);  t.on(rig,ms);     // once, then for each picture
t.nets()  t.feathers()                                 // what to draw

List<Borne_> shoe=pointe_shoe(q,b,r,s,side);           // satin, binding, sole, bow and ribbons, carried by her foot
arch(tights,r,per);  in_shoes(tights,b,r);             // the foot inside: bent to the same arch, and left out where the shoe hides it
pointe_unworn(b,r,side)                                // the same shoe with nobody in it
```

| File | What is in it |
|---|---|
| `lib/tutu.cap` | A sheet of 9 rings of 64 points, sewn on just under the waist, with six nets and feathers hung from it. It is kept off legs, arms, hips and chest. |
| `lib/pointe.cap` | The last, measured off shops' photographs of empty shoes (none is kept), the shoe on it, its ribbons, and the arch. `pointe_look` is the satin close to. |
| `lib/dancewear.cap` | How net and feather look (`net_look`, `feather_look`) and how much light they stop (`stuff_covers`). |

`check_dancewear.sh` cuts both for women from 1.52 m and 41 kg to 1.63 m and 92 kg, and shoes for a man too. The skirt is sewn on 4 to 5 mm from the skin all the way round, no net or feather is in a limb, and
each platform is within 4 mm of where it should be for that foot.

What to know:

- A foot's own frame: from the ankle, y up the shin, z to the toes, x to her left. A foot is `tall * 152 / 1000` long from the ankle. The ballet studio's soft slipper uses the same.
- The camera has to let light through net. `research/keel-swan/lib/limelight.cap` does; a camera that does not will draw a skirt as solid as card.
- The shoe's box is as broad as the foot's length says. On a broad foot it closes on the toes by up to 9 mm, more than a real shoe would; nothing shows, since the foot inside is not drawn.
- For every picture, after posing, three calls: `arch_lies(piece,borne,rig,per)` on each piece of foot, shoe and ribbon, or she stands on a bridge when her foot is flat; and `rides_on(ribbon,tights,per)` once in the rest pose, then `.ride(ribbon,tights)`, or the tights come through the ribbons where an ankle bends; and `tucked(piece,rig,per)` on tights and then ribbons, which keeps them inside the heel of the shoe.
