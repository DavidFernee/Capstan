# Keel cloth

**Status:** research prototype, stacked on #1219. Not a supported contract.

Clothes that hang, swing, blow, soak, cling and freeze because of what they are made of. All of it is Capstan: the cloth, the weather, the photograph reader and the renderer. It uses #1219's people and meshes, and Shroud's pixels and PNG writer, and changes neither. There is no C host, shader, graphics card or other language. `check.sh` only starts the compiler and the programs.

![Four outfits in four kinds of weather](images/four.jpg)

*Nobody here is posed by hand. Left to right: tartan flannel in sun; oilskin in a squall; a wool cape in a gale; and a skirt whose cloth came from a photograph of brick paving. The tartan is invented, and so is everybody in it.*

## Use it

```
Outfit o=dress(person_from(2));              // somebody, in the layer that is under everything
o.wear(trousers(denim()));                   // inside first
o.wear(coat(oilskin()));
walk_for(o,gale().raining(20),200);          // two seconds of walking in it
photo_of(o,gale(),here,"picture.png");
```

That is `programs/hello_cloth.cap`, nearly whole. For finer control, `o.stand(joints)`, `o.live(weather,joints)` for each hundredth of a second, and `o.soak(weather,seconds)` for time in the rain with nobody moving.

| To choose | Write |
|---|---|
| A garment | `skirt` `shirt` `jumper` `trousers` `coat` `cape` `scarf` `sundress`, each given a fabric; `longer(g,120)`, `fuller(g,150)` |
| A summer dress | `dress_for_summer(person)` instead of `dress`, then `sundress(f)` with `halter`, `one_shouldered`, `with_slit` or `tiered(g,3)`; `longer(g,60)` is above the knee, `longer(g,140)` to the ankle |
| A fabric | `cotton_poplin` `linen` `jersey` `denim` `wool_coating` `wool_serge` `tartan_wool` `silk_satin` `oilskin` `velvet` `knitted_wool` `viscose` `canvas_duck`; then `.dyed(0x23304A)`, `.weighing(210)`, `.checked(stripes)`, `.spotted(0x23365E,26)` |
| Weather | `fine` `breeze` `gale` `downpour` `hard_frost`; then `.windy(cm_s,towards)` `.gusting` `.raining(mm_h)` `.at_sea(spray)` `.degrees` `.humid` `.sunny` |

### A cloth from a photograph

```
match(made_from(AS_COAT,here,"tweed.jpg",120)){          // the picture spans 120 mm of cloth
    case Made(g){o.wear(g);}
    case NotMade(why){println(why);}
}
```

`in_photo(coat(canvas_duck()),here,"tweed.jpg",120)` does the same over a fabric you name. PNG and ordinary JPEG are read, in Capstan. The light is evened out, the pattern's repeat is found, the edges are joined, and relief is read from shading. Photograph the cloth flat, square on and in even shade.

What it does **not** do: find a garment, an object or a person in a picture. A photograph cannot say how heavy or stiff a cloth is, so that still comes from the fabric.

![Four summer dresses](images/summer.jpg)

*Square neck, halter with a slit, one shoulder, and three tiers. General styles, not anybody's designs.*

## Nothing comes through what is worn over it

1. **Moving:** every free point of cloth is put outside the body a thousand times a second. On the trunk each garment lies on the one beneath it, and sleeves and trouser legs already on make a limb stouter for the next.
2. **Fitting:** the layer under the clothes lies 7 mm inside the surface that clothes rest on, so cloth stretched between two points clears it.
3. **Drawing:** the picture is built from the skin outward, a garment at a time in the order they were put on. Where something is in front of a garment that goes over it, by no more than its own thickness, it has come through, and the garment is drawn. A coat below its buttons and a scarf are allowed only 40 mm, because a leg may step out of one and a hand may pass in front of the other.

Hands are the exception: a hand can truly be outside a skirt, so each is drawn wholly in or wholly out.

The under layer is opaque and has no way to be taken off. It goes from neck to wrists and ankles; for summer, from the top of the chest to the middle of the thigh, as #1219's `bare_of` does. Wet cloth gets darker and never clearer. [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies here.

## How it works

| File | What it has |
|---|---|
| `lib/fabric` | Weight, bending length, stretch, openness, water held and shed, friction, weave and shine of thirteen cloths |
| `lib/weather` | Wind with gusts that travel, rain, spray, sun, drying (Penman 1948) and frost |
| `lib/cloth` | A sheet of cloth: extended position-based dynamics in steps of a millisecond, in whole numbers |
| `lib/shape`, `lib/wearer` | What cloth lies on: the skin of #1219's people, carried by their joints |
| `lib/outfit` | Cutting and wearing garments. Cloth spans hollows: a front goes straight across the bust and falls from its fullest part |
| `lib/photo` | PNG and JPEG readers; a seamless tile from a picture |
| `lib/draw`, `lib/easy` | Pictures: threads, nap, satin, wet, raindrops, sun, sky and shadow |

## Checked

After `make native`: `research/keel-cloth/check.sh`.

| What | Result |
|---|---|
| Droop of a strip at twice its bending length (Peirce's test), three cloths, three spacings | 39.0 to 41.5 degrees; theory 41.5 |
| Stretch of a hanging strip under its own weight, jersey and knitted wool | 10 to 12% over theory |
| Fall through air in a quarter of a second | 257 mm; theory 264 |
| Lean in a steady stream, denim and duck, 3 to 4.5 m/s | Within 1.3 degrees of theory |
| Water: caught against held, dripped and dried | Equal to the microgram |
| Eleven garments, walking in a gale and then drenched, seen from eight sides | No covered part of the body shows, in 492,225 places |
| Four outfits of two and three garments, walking in a gale | Nothing shows in front of a garment worn over it, in 540,578 places. The drawing had to correct 5,636 of them (1.0%) |
| Twenty-four people in the under layer alone, winter and summer | No skin where there should be none |
| 753 damaged picture files | Each read or refused; the program never stops |
| Programs the compiler must refuse (`refused/`) | 3 of 3 |
| Native and C compiler back ends | The same result for every check, and two film frames the same to the byte |

39 checks in all. Tolerances were chosen here, not taken from a standard.

## Known limits

- **The fabric figures are typical values from general knowledge.** None was measured or taken from a cited source. The solver is held to theory; the fabrics are not held to real cloth.
- **Slow.** On one processor core, one person's clothes take roughly 4 to 10 seconds for each second of movement built with the native compiler, about half that through the C back end. A picture takes 1 to 4 seconds. This is not for live display.
- **Cloth does not feel itself.** Folds of one garment can pass through one another. Between garments the drawing puts right what the movement misses, so an outer garment may look flatter there than it should. Arms pass through skirts and coats rather than pushing them.
- **Stiff cloth is a little too stretchy**: the solver looks at each thread once a millisecond. Denim stretches about four times what it should, which is still under a thousandth.
- **Steady wind is right, flutter is not checked.** In these tests denim starts to flutter somewhere between 4 and 6 m/s, and hangs lower then than the steady formula says.
- **Water runs down rows, not true downhill**, does not pass from one garment to another, and rain does not know what is sheltered by an arm or a hood.
- **Freezing stiffens a cloth but does not keep its shape.**
- **Not photorealistic.** Skin looks like plastic, hands are stiff, and there are no seams, darts, buttons or zips. #1223's light in tissue is the way to better skin.
- Everybody walks in place. Hats are not drawn. Eyes are plain, because #1219 paints them in a shader.
- Relief from a photograph is a guess that darker is deeper: right for threads, wrong for print.
- Progressive JPEG and HEIC are refused, with a reason. A photograph's stored rotation is ignored.
- **The photograph readers decode untrusted bytes with `Tainted.at()`**, as `lib/shroud/ttf.cap` does. When the implicit-flow work (#1109 to #1128) lands they will need auditing as decoders like that one.
- `lib/draw` repeats the visibility and sky-light methods of #1222's renderer. They should become one library when both have landed.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Sources

- M. Macklin, M. Müller and N. Chentanez, *XPBD* (2016); M. Macklin and others, *Small Steps in Physics Simulation* (2019).
- M. Bergou and others, *A Quadratic Bending Model for Inextensible Surfaces* (2006).
- F. T. Peirce, *The "handle" of cloth as a measurable quantity* (1930): the strip test, and the 41.5 degree rule.
- H. L. Penman, *Natural evaporation from open water, bare soil and grass* (1948).
- PNG: RFC 2083; DEFLATE: RFC 1951; JPEG: ITU-T T.81.
- The brick photograph is scikit-image's `brick` sample, which that project lists as CC0. It is not in this repository.
