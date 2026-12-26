# Keel furniture

Furniture you can ask for by name, and a room to photograph it in. Capstan only: no C, no JavaScript, no outside library, no picture files. Whole numbers throughout, so the same program gives the same picture to the last bit.

```java
int main() {
    Room here = room();
    furnish(here, chair(), 0, 0, 25);                          // mm from the middle of the floor; degrees turned
    if (let folder = host_start_directory("write,create")) {
        png_write(folder, "chair.png", here.photograph(camera(p3(700,1150,-2050), p3(0,480,0), 50), 600, 750, 32));
    }
    return 0;
}
```

![A sitting room](images/sitting-room.jpg)

## Making things

Every piece is asked for the same way. Say as much as you want to, in any order:

```java
chair()
chair().of_wood(walnut_wood())
chair().in_style(Style.Windsor).of_wood(ash_wood())
chair_of(dimensions(480, 1000, 500), Style.Windsor, ash_wood())            // size (breadth, height, depth, mm), style, wood
sofa().measuring(1800, 800, 850).covered(hide_cover())
chair().cut(FOR_PHOTOS)                                                         // how finely it is cut: FOR_TOWNS, FOR_GAMES, FOR_ROOMS, FOR_PHOTOS
```

Capstan has no constructors with parameters: `new Chair { ... }` must name every field. So these are ordinary functions, and nothing in the compiler was changed for them. Each choice gives a new `Wanted` and leaves the old one alone, so one can be the pattern for many.

| | |
|---|---|
| Pieces | `chair` `stool` `bench` `armchair` `sofa` `table` `coffee_table` `desk` `bookcase` `chest_of_drawers` `sideboard` `wardrobe` `bed`, each with its `_of(size, style, wood)`; to put on them, `pile_of_books(4)` and `jar(240, 0xD9D4C7)` |
| Styles | `Style.Shaker` `Style.Windsor` `Style.Farmhouse` `Style.Modern`: old common patterns, or this library's own. No maker's design is copied |
| Woods | `white_oak_wood()` `walnut_wood()` `jarrah_wood()` `spotted_gum_wood()` `ironbark_wood()` `hoop_pine_wood()` `red_gum_wood()` `oregon_wood()` `baltic_pine_wood()` `huon_pine_wood()` `ash_wood()` `beech_wood()` `cherry_wood()` `teak_wood()` `maple_wood()` `mountain_ash_wood()` `karri_wood()`, each `.finished(UNFINISHED)`, `OILED`, `SATINED` or `POLISHED` |
| Coverings | `wool_cover()` `linen_cover()` `hide_cover()`, each `.coloured(0x5F6F78)` |
| Also | `bookcase().filled()` puts books in it |

- **A size that cannot be made is held to the nearest that can**, and `piece().wide`, `.high` and `.deep` say what you got.
- **A mistake does not compile.** The wood where the style goes, a wood given as text, a bare number for a size, a wood put in the room, or a weight used without asking whether there is one: `refused/` holds each, and `check.sh` requires the compiler to refuse it.
- **A picture takes up to about a million dots,** which is Shroud's limit for a PNG.

### What a piece knows

```java
if (let g = table().of_wood(jarrah_wood()).piece().weight()) { ... } else { ... }      // grams
piece.breaks_at()      // newtons at the middle of its longest bearer
piece.gives(80)        // hundredths of a millimetre under 80 kg there
```

These are the [materials library's](../keel-materials/README.md) figures. Walnut has none there yet, so it answers `none`, never nought.

> **Not a safe load.** `breaks_at()` is a textbook sum for one clear, straight-grained board under a slow load, with joints that hold. Real furniture fails at its joints, and sooner.

### Your own

`lib/maker.cap` is the bench the pieces were made at: `board`, `stick`, `turned`, `bent`, `top`, `cushion`, `knob`. A piece is anything with an `impl Furniture<...>`; then `furnish()` takes it.

![One chair, walnut and wool](images/chair.jpg)

![Thirteen kinds of piece](images/catalogue.jpg)

## Egypt and Palestine, about 1917

Eighty-six pieces for the houses, cafes, offices, wards, schools, shops, camps, horse lines, a railway station, the wells, a field dressing station and the army's workshops at Beersheba, all of the Middle Eastern campaign, asked for in the same way, four kinds of room to put them in, and open country.

```java
Room r = stone_room(dimensions(5200, 3300, 4600), FLOOR_FLAGS, 0xE6DECD);      // limewash, barred windows; or FLOOR_EARTH
Room o = open_country(true);                                                    // bare ground at evening, a round table dug in it
Room c = cafe_room(dimensions(5600, 3500, 4600));                               // cement tiles, a painted dado
Room p = press_room();                                                          // limewash, a deal roof on trusses
Room l = lean_to(true);                                                         // rough stone, open bays, falling rafters; false: plaster, the other way about
furnish(r, divan().measuring(3700, 760, 960).covered(wool_cover().coloured(0x8A4436)), 0, 1800, 0);
furnish(r, roorkhee_chair().of_wood(teak_wood()), 250, 350, 32);
println(roorkhee_chair().piece().rests);                                        // what its form and size rest on
```

| | |
|---|---|
| Houses | `divan` `dinner_stool` (with its tray) `inlaid_table` `dowry_chest` `quran_stand` `straw_stool` `straw_chair` `reed_mat` `water_pipe` `brazier` `basin_and_ewer` `water_jar` `lattice_screen` |
| Cafes and hotels | `bentwood_chair` `terrace_table` `coffee_house_bench` `coffee_house_shelves` `wicker_armchair` `upright_piano` |
| Offices and camps | `ottoman_desk` `pigeonholes` `bentwood_armchair` `hurricane_lamp` `roorkhee_chair` `camp_table` `trestle_table` `camp_bed` `ammunition_box` |
| In the field | `campaign_chair` `packing_case` `covered_box` `dug_table` `bivouac_sheet` `camel_tank` `canvas_bucket` `dixie`, and a `mug(rgb)` |
| Horse lines and signals | `field_forge` `anvil` `horse_trough` `troopers_saddle` `heliograph` `field_telephone` |
| At the station | `ticket_window` `ticket_rack` `ticket_dater` `morse_receiver` `telegraph_table` `station_clock` `station_bench` `luggage_trolley` `platform_scales` |
| At the wells | `sakiya` (a water wheel turned by a camel) `water_cart` `well_bucket` `round_jar` |
| Field dressing station | `operating_table` `instrument_case` `medical_pannier` `thomas_splint` `sand_cart` `camel_litters` |
| Workshops at Beersheba | `type_cabinet` `wire_stitcher` `press_room_table` `board_counter` `glazed_cupboard` `process_camera` `cylinder_press` `tailors_sewing_machine` `coat_rail` `cobblers_table` `pair_of_boots` |
| Wards | `iron_bedstead` `stretcher` `stretcher_trestle` `washstand` `bedside_box` `ward_screen` |
| Schools and shops | `school_form` `schoolmasters_table` `school_desk` `blackboard` `shop_counter` `grain_sack` |
| Of palm rib | `palm_crate` `palm_bed` |

![A Light Horse camp](images/light-horse-camp.jpg)

![Horse lines: a forge, an anvil, a trough, a saddle, a heliograph and a telephone](images/horse-lines.jpg)

![A small station: bench, barrow, scales, ticket window, telegraph table, clock and tickets](images/station.jpg)

![At the wells of Beersheba: the wheel, a trough, a captured Turkish water cart, a jar and a bucket](images/wells.jpg)

![A field dressing station: table, instruments, panniers, splint, stretcher, sand cart and camel litters](images/dressing-station.jpg)

**Three real rooms.** The press of the *Desert* newspaper, the army's tailors and its boot makers were photographed at Beersheba between 1914 and 1917. These are drawn from those photographs, and seen from where the photographer stood. [PERIOD.md](PERIOD.md#workshops-at-beersheba) says what is left out.

![The press of the Desert newspaper, Beersheba: type cabinet, stitcher, counter, camera, cupboard and the Optima press](images/press-room.jpg)

![The military tailors, Beersheba: treadle sewing machines along a rough stone wall](images/tailors.jpg)

![The army boot makers, Beersheba: low tables and box seats in a lean-to](images/boot-makers.jpg)

**The wheel turns.** `sakiya()` stands still, like any other piece. To turn it, ask for its moving parts:

```java
Waterwheel w = waterwheel(FOR_GAMES);
Carved now = w.at(turn, true);              // one mesh, the camel's bar so far round: WHOLE_TURN is once
int u = w.upright_turn(turn);               // or move w.flat, w.upright and w.pot yourself: flat_at(), axle_at(),
List<Hung> l = w.pots(turn);                // and where each pot hangs, and how far it has tipped
```

`programs/wheel_film.cap` films it. There is no camel to pull it, and no water in the pots.

**The round table is dug, not built.** At Shellal in May 1917, five months before the charge at Beersheba, a trooper of the 3rd Light Horse Regiment wrote "Note round table" on a photograph of four men at their evening meal. They sit on the ground with their legs in a ring dug round it, and the table is the earth left standing in the middle. `dug_table()` is that. Stand it at minus its height and its rim is flush with the floor; ask for it broader than three metres and it is the ground of a whole scene.

![A hotel terrace in Cairo](images/hotel-terrace.jpg)

**Every piece says how far to trust it.** Twenty-two take their size from a recorded object, five more in part; thirty-six are drawn from photographs, most of them taken in Egypt and Palestine between 1903 and 1918; twelve follow a description of the kind; eleven are supposed outright. [PERIOD.md](PERIOD.md) lists each with its source. The rooms are supposed, but for the three workshops at Beersheba.

`.in_style()` does nothing to these, and `.of_wood()` changes only what is plain timber. Pieces of shell, metal, clay or palm give no weight and no strength, and nor does `upright_piano()`. `open_piano()` shows the works of the same piano, and [it can be dropped from a third floor](PERIOD.md#dropping-it).

### A whole room at once

```java
furnish_for(r, FOR_OFFICE, 4600, 4600);                     // or FOR_SITTING, SLEEPING, COOKING, TEACHING, SELLING, WARD, WAITING
Soup s = suite_soup(FOR_WARD, 6555, 5230, DOOR_NEAR);       // the same as one mesh, for Keel's other renderers
```

The uses and doors are numbered as `buildings/rooms` numbers them in the Beersheba work (#1240), and #1240 now furnishes them so. The checks try each set in the 57 different rooms of Beersheba's houses, shops, offices, school, station and sheds: nothing goes through a wall or into anything else, and a metre is left clear at the door.

![A government office](images/office.jpg)

![A ward](images/ward.jpg)

![A schoolroom](images/schoolroom.jpg)

![A shop](images/shop.jpg)

![A sitting room, as it might be in Beersheba](images/beersheba-room.jpg)

![A Cairo cafe](images/cairo-cafe.jpg)

![A piano by a window](images/cairo-piano.jpg)

![An officer's quarters](images/officers-quarters.jpg)

![Twenty of the pieces](images/levant.jpg)

![And twenty-one more](images/stations.jpg)

![And eight for the field](images/camp.jpg)

![And nine for a railway station](images/station-pieces.jpg)

## How it looks

- **Wood is worked out in the solid** (`lib/grain.cap`). Every point knows where it lay in the tree: rings run over an arris and end as arcs on the end grain, and make contours round a turned leg. Pores, spring and summer wood, ray flecks in oak and beech, and glued boards each cut from its own tree.
- **Edges are truly round**, worked at 1/1280 mm and kept at 1/32, so they catch the light.
- **Light is followed** (`lib/darkroom.cap`): window, sun, bounces, gleam. The surface's own colour is kept apart from the light on it, so `lib/polish.cap` can smooth chance speckle out of the light without blurring the grain.

![Four timbers, close](images/timbers.jpg)

## How fast

Native x86-64, one core of a shared cloud machine that was also drawing pictures; `programs/bench.cap`.

| | |
|---|---|
| A Windsor chair | 4,232 triangles in 12 ms (FOR_GAMES), 25,880 in 60 ms (FOR_ROOMS), 66,088 in 144 ms (FOR_PHOTOS) |
| 400,000 rays at the finest | 0.67 s with `lib/glade.cap`; 1.11 s with `render/tree` over the same chair in whole millimetres |
| Forty chairs in a room | 34,904 triangles kept for 1,044,224 seen: each piece is kept once |

**This is a reference renderer, not a game's.** A picture takes minutes. For play, use `FOR_GAMES` and `piece().soup()`, which gives a `core/mesh` mesh in whole millimetres with K7's materials, for the renderers Keel already has. The solid grain does not go with it: K7 paints its own timber.

The C back end draws the same pictures, bit for bit, about three times faster. The pictures here were drawn that way; the checks run native.

## What is not true of it

- **Colours, ring widths, pores and flecks are by eye.** No board was measured.
- **All of Keel barely fits in one program with this.** One program may hold 250,000 syntax nodes, and everything together is within a few hundred of that. `check.sh` therefore builds three: the furniture with the ships and people, the furniture with the physics, and those without the furniture. Every two files meet in one of them. The two with furniture have about 41,000 and 58,000 nodes to spare. A program that needs furniture, people and physics at once must leave something out.
- **Only the thirty-eight pieces drawn from photographs, the bedstead, the ticket dater, the Morse receiver, the operating table, the instrument case and the splint have been compared with a photograph,** and by eye. The rooms are plain, and the window looks out on plain brightness.
- Joints are not cut: parts run into each other. `weight()` counts the timber in a joint twice, and leaves out coverings and metal.
- Cloth is drawn, not simulated: cushions do not dent, and nothing opens.
- Light through a clear window, glass and caustics are left out. Smoothing takes out some true detail in shadows and leaves patches where few samples agree, plainly in the floor's glare in the sitting and dining rooms. More samples lessen both.
- Canvas and cushions let no light through, coals do not glow, and the lamp's globe is drawn white, not clear.

## Checks

`research/keel-furniture/check.sh`, after `make native`: 208 pieces stand on the floor and measure what was asked to within 25 mm; the timber of 52 is closed; the short ways of asking equal the long one; the ray tree agrees with trying every triangle on 3,000 rays; a shelf's strength and give agree with sums by hand; the eighty-six period pieces pass the same tests at five sizes and levels of detail, and each says what it rests on; the room sets fit every room of Beersheba; six wrong programs are refused; and it builds in one program with the ships, people and materials, and in another with the physics.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies.
