# As run

The scripts that baked what the game shows and that played it in a browser, as they stood on 25 December 2026. They are a record and not a tool: their
paths are those of the session that ran them (`/home/claude/w-...`, `/tmp/...`), and each needs a checkout of the branch it names. `../people.sh` is the
one that has been made to run anywhere, though it has not yet been run from end to end. No recording is here, or anywhere in the repository.

| Checkout | At | Baked |
|---|---|---|
| `w-tack2` | 1a16a650a | horses with saddles (bh2) |
| `w-life` | 8bb8c9215 | the living horses (bherd); #1300 with #1233 laid over it and the saddle's eased_ renamed |
| `w-arms2` | 3c5d50465 | weapons (barms2) |
| `w-depot` | 6ddf6343b | the remount depot (bt2) |
| `w-town` | 31c418af5 | Beersheba and the school (bsch) |
| `w-snd2` | 8b302d2c0 | sound (bs2) |
| `w-furn` | f11f49c29 | furniture, wells, rocks, Cairo, the piano, the aeroplane (bcairo, bfall, bgaza, brafa, bwell, bplane, bsummer, bjeru, bjericho, brelief); all but brelief and the rocks were made from 9c3fe24ba |
| `w-ath` | 42785dcaa | heads (heads, allheads) |
| `w-uni` | 638950d53 | uniforms (men3, allmen) |
| `w-hand` | 902496ee7 | hands (hands) |

`packall`, `packpeople` and `unpack.py` gather the baked text into what the page loads; `unpack.py` lifts scenery and animals back out of packs already made,
so that people can change alone. `tc` runs every first-person check, `gc` the war game's, `page` and `menu` draw the page, maps and title. `shots.py`,
`cam.py`, `parade.py` and `pages.py` take pictures in a browser, and `ata_run.py`, `jer_run.py` and `jri_run.py` play second Gaza, Jerusalem and Jericho through.
`sergeant-cuts.txt` says where each caption lies in the actor's draft recording, for `../voices.py`.
