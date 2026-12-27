# G1 contracts: citations after trains 4, 5 and 6

- **Status:** proposed, 27 December 2026, by Claude (G1/G2 readiness session). It acknowledges
  nothing. It is the post-merge citation check that `G1-DECISION-RECORD.md` §6 asks for I03, I05 and
  I06, done for all seven contracts.
- **Compared:** the lines each contract cites at its grounding commits (`main` `66ea208b`, or the
  train 4 stack `1a4204ec` where it says so) with `main` `8625c4983362c9fdf37dd0455b4183fb7ee4b626`,
  which has the tree of train 6, `fa12dbf5`.
- **Method:** a script read every citation written as a file name (or one of the contract's own
  abbreviations, such as `py`) followed by line numbers, and followed each line through
  `git diff`. It found 634 cited ranges: 284 are at the same lines, 318 moved with their text
  unchanged, 30 have changed text and were read one by one, and 2 were sentences that the script
  misread. A citation written another way was not found by the script.

The contracts keep their line numbers, which are those of the grounding commits they name. This
file gives the new ones.

## 1. Sections whose freeze depends on this check

| Contract | Sections | Result at `8625c498` |
| --- | --- | --- |
| I03 | §§4.2, 7 and 8 (the start-up check and status 104) | **Hold.** `runtime/capstan_startup_x64.s`, `tools/ccam_startup_x64.hex` and `verification/ccam_direct_elf.cap` are the same files as at `1a4204ec`. `tests/unit/native_direct_elf.py` is the same file too |
| I05 | §§4.2, 5.2 and 10 (the prologue) | **Hold**, for the same reason. §10 item 6 (sink context) is affected by train 6: I05 findings RG-13 and RG-14 |
| I06 | §§3.1 and 8.1 (the published image, and the prologue) | **Hold.** `tools/ccam_startup.py` gained two refusals after `1a4204ec`: a jump that does not land in the program, and a second wrap. Both strengthen §3.1. The published image's bytes are made the same way |

## 2. Citations whose text changed

| Contract | Citation | What changed | Effect on the contract |
| --- | --- | --- | --- |
| I01, I02 | `docs/STATUS.md` 29 | The row now says that #884 and #886 were merged as freeze candidates and that the close-out asks David which record stands | None. G1-C1 settled it; the row is due an update by the docs lane |
| I01 | `tools/native_driver.cap` 170–171, `compiler/main.cap` 533–534, `tools/lsp.cap` 1031 | `int remaining` is now `Tainted int remaining` | None. Same budget, same values |
| I04 | `verification/ccam_m_eval.cap` 410–445 | Train 6's labels were added between these functions; now 425–502 | None. The heap envelope is unchanged. It is a second reference (G1-C10) |
| I04 | `compiler/native.cap` 2126–4127 | A range quoted to say how far lines move | None |
| I04 | `runtime/capstan_gc.h` 456–481 | A train 4 citation: now 470–495, unchanged | None |
| I05 | `compiler/checker.cap` 5733–5744 | `args()`; now 5956–5967. It still gives `List<Tainted>`; the bounds' types changed | None. Condition Q3 still holds |
| I05 | `compiler/checker.cap` 5926–5940 | `trust()` was removed; now 6149–6152 | I05 finding RG-14 |
| I05 | `compiler/parser.cap` 1076–1081 | `public enum` parsing moved, with `data enum` added; now from 1084 | None |
| I05 | `tools/ccam_eval.cap` 80–92 | The reference evaluator prints its output escaped instead of raw | None. The machine still has byte output, and the direct profile still refuses it |
| I05 | `docs/architecture/CCAM-V02-MANAGED.md` 448–478 | `arg_count` gives a labelled number | None. Supporting evidence for v0.2-M only |
| I06 | `bin/capstan` 222–242 | The driver's `--direct` and assembler routes; now 395–426, with the start-up check linked in and a post-link check before the move | None: as I06 re-grounding R3 and R4 describe train 4. `native_check` is still never run (G1-C13's gap) |
| I06 | `compiler/native.cap` 4442–4461 | The Seachest seal; now 4459–4486 | None. A current-emitter detail (R7) |
| I06 | `tests/unit/native_direct_elf.py` 395–403 | The entry assertion became the start-up check's | None. R3 already says so |
| I06 | `lib/native/rt.cap` 274–302 | A train 4 citation: same lines, unchanged | None |
| I06 | `tools/native_check.cap` 1–210 | Numbers read from the image are typed `Tainted int`; the lines after the first change move down by 6 | None. Every check is still there with the same limits |
| I06 | `tools/aslr_dep_check.py` 128–179 | Entitlement checks for macOS were added to the self-test; now 138–221 | None. A strengthening outside I06's Linux scope |

## 3. Citations that only moved

Old lines, then lines at `8625c498`. The text is the same.

### I02

| File | Lines |
| --- | --- |
| `tests/run.sh` | 630→730 |

### I01

| File | Lines |
| --- | --- |
| `tests/run.sh` | 2378→2599, 1689–1698→1886–1895, 2533–2541→2756–2764 |
| `verification/ccam_lowering.cap` | 1267–1288→1268–1289, 1342–1373→1343–1374, 491–508→492–509, 1757–1799→1758–1800, 1573–1620→1574–1621, 734→735 |
| `compiler/checker.cap` | 352–357→370–375 |

### I03

| File | Lines |
| --- | --- |
| `bin/capstan` | 92–98→120–126, 251–257→401–407 |
| `docs/architecture/CCAM-NATIVE-BACKEND.md` | 184–185→200–201, 100–101→116–117, 115–116→131–132, 81–86→97–102, 66→82, 81–84→97–100 |
| `tests/unit/native_direct_elf.py` | 84–85→109–110, 55–61→80–86, 81→106, 48→73, 325→350, 408→452, 414→458, 451→495, 64–86→89–111, 54→79, 134–225→159–250, 149–156→174–181, 157–164→182–189, 166–168→191–193, 207–211→232–236, 443–446→487–490, 454–465→498–509, 262→287, 314→339, 250–260→275–285, 292–315→317–340, 479–488→523–532, 490–499→534–543, 455–465→499–509, 188–189→213–214, 251–258→276–283, 260→285, 296→321, 336→361, 101–104→126–129, 105–106→130–131, 114–115→139–140, 107–113→132–138, 118–130→143–155, 170–175→195–200, 176–178→201–203, 180–184→205–209, 185–187→210–212, 191–197→216–222, 198–200→223–225, 201–205→226–230, 212–220→237–245, 116–117→141–142, 222–225→247–250, 447–453→491–497, 320–328→345–353, 435–442→479–486, 466–467→510–511, 502→546, 50→75, 436–447→480–491, 380→405, 51→76, 42–51→67–76, 231–249→256–274, 101–130→126–155, 48–51→73–76, 435–453→479–497 |
| `tests/run.sh` | 1092→1252, 1205→1368 |

### I04

| File | Lines |
| --- | --- |
| `verification/ccam_lowering.cap` | 197→198 |
| `lib/native/rt.cap` | 464–478→713–727, 527–529→776–778, 714→963, 3008–3009→3257–3258, 3093–3097→3342–3346, 450–460→699–709, 925–934→1174–1183, 1375–1386→1624–1635, 275–307→524–556, 519–522→768–771, 350–391→599–640, 650–654→899–903, 531–532→780–781, 478→727, 533–553→782–802, 1057–1058→1306–1307, 869–873→1118–1122, 447–449→696–698, 940→1189, 350–362→599–611, 1123–1195→1372–1444, 1197–1244→1446–1493, 406–414→655–663 |
| `tests/run.sh` | 1424–1473→1621–1670, 1424–1445→1621–1642, 251–259→351–359, 597–615→697–715, 638–676→738–776, 1447–1458→1644–1655, 2063–2076→2260–2273, 2077–2091→2274–2288, 2092–2100→2289–2297, 2129–2158→2326–2355, 2188–2200→2385–2397, 2645–2664→2901–2920 |
| `compiler/native.cap` | 4118→4123, 4255→4272, 4167–4232→4184–4249, 3088–3182→3093–3187, 4167–4200→4184–4217, 4242–4244→4259–4261, 3940–3944→3945–3949, 4130–4141→4147–4158, 3125→3130, 3149→3154, 3169→3174 |
| `docs/SPEC.md` | 1361→1525 |
| `docs/architecture/CCAM-V02-MANAGED.md` | 426–446→424–444 |
| `runtime/capstan_gc.h` | 48–55→58–65, 1263→1447, 1291–1301→1489–1499, 1365–1377→1563–1575 |
| `verification/ccam_m_eval_tests.cap` | 331→343, 348→360 |

### I05

| File | Lines |
| --- | --- |
| `compiler/native.cap` | 4680–4683→4705–4708, 4690–4747→4715–4772, 4835–4894→4860–4919, 4707→4732, 4729→4754, 4707–4709→4732–4734 |
| `compiler/checker.cap` | 6660→6911, 15543–15545→16292–16294, 15668–15671→16417–16420, 5349–5389→5569–5609, 4917→5126, 15536→16285, 15374–15521→16123–16270, 15546→16295, 16231→16980, 5179–5192→5395–5408, 15066→15815, 16386–16520→17135–17269, 6026–6031→6269–6274 |
| `lib/native/rt.cap` | 3026–3043→3275–3292, 3006–3013→3255–3262, 4730–4733→4979–4982, 3419→3668, 3058–3075→3307–3324, 1337–1345→1586–1594, 2915–2922→3164–3171, 3077–3084→3326–3333, 4158–4187→4407–4436, 2480→2729, 2929→3178, 4734–4737→4983–4986, 5346→5595, 3412–3422→3661–3671, 527–529→776–778, 406–431→655–680, 2526→2775, 4189→4438, 3155–3156→3404–3405, 4975→5224, 406–414→655–663 |
| `tests/run.sh` | 1400→1597, 2496–2497→2717–2718, 1490–1493→1687–1690 |
| `tests/fs/fs_ops.py` | 70→76, 71→77, 68→74, 74–76→80–82 |
| `bin/capstan` | 252–264→402–414 |
| `docs/SPEC.md` | 966→1060, 967→1061 |
| `runtime/capstan_rt.h` | 1365→1368, 1570→1573, 741–856→744–859 |
| `compiler/main.cap` | 169→168 |
| `docs/architecture/CCAM-V02-MANAGED.md` | 311→309 |
| `verification/ccam_m_label_tests.cap` | 260→313, 276→329, 300→353 |

### I06

| File | Lines |
| --- | --- |
| `compiler/native.cap` | 4303–4313→4320–4330, 4316→4333, 4321–4323→4338–4340, 4293→4310, 4326–4336→4343–4353, 4380–4392→4397–4409, 4357–4377→4374–4394, 4472–4588→4497–4613, 4390→4407 |
| `bin/capstan` | 137–140→308–311, 92–98→120–126, 251–257→401–407, 141–163→312–334 |
| `tools/native_check.cap` | 198–210→204–216, 241–249→247–255, 216→222, 77→83, 211→217, 135→141, 151→157, 162→168, 183→189, 197→203 |
| `tools/native_driver.cap` | 274–277→278–281 |
| `compiler/main.cap` | 405–424→404–423, 435–444→434–443 |
| `tests/unit/native_direct_elf.py` | 436–442→480–486, 502→546, 402–403→433–434, 506–583→550–627, 520–531→564–575, 532–535→576–579, 537–543→581–587, 545–550→589–594, 552–558→596–602, 560–569→604–613, 571–578→615–622, 580–583→624–627, 394→419, 428→472, 45–65→70–90 |
| `tests/run.sh` | 1982→2179, 2322–2329→2519–2526, 2293–2296→2490–2493, 2297–2299→2494–2496, 2300–2319→2497–2516, 1092→1252, 1423→1620, 1414→1611 |
| `tools/aslr_dep_check.py` | 191–196→235–240 |

### I07

| File | Lines |
| --- | --- |
| `tools/artifact_evidence.py` | 105–120→108–123, 173–176→167–170, 44–46→47–49, 150→144, 158→152, 264–269→258–263, 259–332→253–326, 293–299→287–293, 300–305→294–299, 321–324→315–318, 306–316→300–310, 317–320→311–314, 277–282→271–276, 283–292→277–286, 220–255→214–249, 264–271→258–265, 107–122→110–125, 49–58→52–61, 44→47 |
| `tests/run.sh` | 1803–1836→2000–2033, 2398→2619, 118→174, 127–130→183–186, 1982→2179, 1850–1928→2047–2125, 1673→1870 |
