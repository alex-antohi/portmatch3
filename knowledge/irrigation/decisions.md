# Market principles (garden irrigation and watering)

These are rules for the WHOLE market (every shop of `irrigation`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 packs `irigatii` and `gardening` (levers/pachete/irigatii.json, gardening.json)
and new research. Nothing below is decided by the lead session (Alex delegated, 2026-12-11) yet: the prudent verdict is used until he decides. Sources are in
`evidence/irrigation.json` (quote ids in the last column).

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A PE pipe, a drip line and their fittings are named by the OUTSIDE diameter (16, 20, 25, 32 ... mm); a fitting is made for one diameter. 17 mm (insert fittings for the 16 mm line) and 13 mm (a name by the inner diameter) stay unknown; a reducer with two sizes is a conflict = unknown | ISO 4427-2 (EN 12201-2), Rain Bird XFDe sheet, Gardena 25 mm connector | `pipe_diameter` | standard (block) | iso4427_pe, rainbird_xfd_od, rainbird_17mm, gardena_pipe25 |
| P2 | A pipe thread is designated by its size (1/2", 3/4", 1" ...); two sizes do not screw together. A page with two sizes («3/4 x 1/2») is a conflict = unknown | ISO 228-1, ISO 7-1, Gardena, Kärcher (G1) | `thread_size` | standard (block) | iso228_scope, iso7_designation, gardena_pipe25, kaercher_g1 |
| P3 | A joint is a male (FE) thread in a female (FI) one: two male or two female ends do not join | ISO 228-1, Wikipedia «British Standard Pipe», Gardena | `thread_gender` | physical (block) | iso228_parallel, wiki_bsp_mating, gardena_pipe25 |
| P4 | BSP (G / R, 55°, ISO 228 / ISO 7) and NPT (60°, North America) do not seal together; the rule writes a part only when the page names BSP / G or NPT; the same standard alone is never a fit (round 2) | ISO 228-1, ISO 7-1, Wikipedia «British Standard Pipe» | `thread_standard` | standard (block) | wiki_bsp_55, wiki_bsp_npt, iso228_scope, iso7_designation |
| P5 | A hose connector names the hose classes it takes (inner diameter: 1/2" = 12,5-13 mm, 5/8" = 15 or 16 mm, 3/4" = 19 mm, 1" = 25 mm); a hose of another class does not hold. Inside 5/8" only a pair the page proves fits (15 with 15, 16 with 16, a bare 5/8" hose only on a page that names both); any other 5/8" pair is unknown (N1) | Gardena connector sheets, Kärcher universal connector | `hose_size` | standard (block) | gardena_hose13, gardena_hose19, kaercher_hose3 |
| P6 | A mains controller drives 24 V AC solenoids; a battery controller drives 9 V DC latching solenoids; one does not drive the other. A «24 V» with no AC / DC written names no current: unknown against 24 V AC or DC, a block only against 9 V / 12 V (N2) | Rain Bird solenoid sheet, Gardena 24 V valve and 9 V control unit | `coil_voltage` | physical (block) | rainbird_dc_latching, rainbird_24vac, gardena_valve24, gardena_control9 |
| P7 | A page that states a maximum pressure: water above it needs a pressure reducer (warning) | the page value; Rain Bird XFDe sheet and design guide | `pressure_max` | list, out_lvl warn (warn) | rainbird_xfde_max, rainbird_zone_kit |
| P8 | A page that states a working pressure range: outside it the emitter or sprinkler works badly (warning) | the page value; Rain Bird XFD sheet | `pressure_range` | list, out_lvl warn (warn) | rainbird_xfd_range, rainbird_zone_kit |
| P9 | n emitters × the flow of one against the flow of the source; over 80 % of it is a warning | Rain Bird XF design guide | `emitter_flow` | practice (warn) | rainbird_total_flow, rainbird_xfd_flow |
| P10 | A surface pump lifts water only up to the suction height its page states | the page quote; Kärcher, Metabo pump sheets (8 m) | `pump_suction` | list (block with the page quote) | kaercher_suction, metabo_suction |
| P11 | A pump gives no water above the maximum delivery head its page states (the head is reached at zero flow) | the page quote; Kärcher, Metabo pump sheets (45 m) | `pump_head` | list (block with the page quote) | kaercher_head, metabo_head |
| P12 | A pump whose page gives no suction height (a surface pump) or no head is unknown for a buyer who gave his depth or lift, in a MAIN part: never a fit on the other value or the thread alone | the page (no value = no basis); Kärcher, Metabo pump sheets | `pump_unread` | list (unknown only) | kaercher_suction, metabo_suction, kaercher_head, metabo_head |

Block rules: `pipe_diameter`, `thread_size`, `thread_standard`, `hose_size` (standard) and `thread_gender`, `coil_voltage` (physical) cite
two independent domains, at least one a standard body (ISO, read on committee.iso.org) or a maker sheet (Gardena, Rain Bird, Kärcher).
`pump_suction` and `pump_head` are list rules: they block only with the quote of the product page (the engine turns a list block without a
quote into unknown). `pressure_max` and `pressure_range` are list rules capped at warn (`out_lvl: warn`). No block rule rests on practice,
premise or an assumed tolerance: every compare is an enum or a page value, never a tolerance.

Main slots (an unknown there is never lifted by a fitting optional part): `pipe`, `thread`, `hose`, `coil`. Gender, BSP / NPT, pressure,
flow and the pump slots are optional: a buyer who did not type them still sees the other verdicts.

## The v1 rules (21 engine rules: 9 of `irigatii`, 12 of `gardening`)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `thread` (irigatii, thread_pair, standard) | thread size, gender and BSP / NPT of a fitting against the buyer's end | **changed**: split into `thread_size` (enum_fit), `thread_gender` (table), `thread_standard` (enum_fit) | no `thread_pair` kind in v3; the three parts are separate rules with the same verdicts. The v1 NPT / BSP source was a shop page (not usable); now ISO + Wikipedia |
| `bridge` (irigatii, adapter_bridge, standard) | a reducer «3/4 x 1/2» joins two sizes | **dropped** | no `adapter_bridge` kind in v3; a reducer reads as a conflict = unknown; known gap |
| `hose` (irigatii, enum_fit, physical) | the hose class of a connector | **kept** as `hose_size` (table on a list of classes, 5/8" split into 15 / 16 mm) | the v1 source was a shop page (only a premise); now two maker domains (Gardena, Kärcher) |
| `tube` (irigatii, contain, physical, play 0,6 mm) | a fitting's tube size against the buyer's tube | **changed** to `pipe_diameter` (enum_fit) | no `contain` kind in v3 and the play was assumed; the size class is an enum now (16 ≠ 20), 17 mm unknown |
| `tubek` (irigatii, table, practice) | drip tape vs drip tube fittings | **dropped** | practice only and no maker source read; known gap |
| `sys` (irigatii, table, identity / list) | Gardena click system vs other click systems | **dropped** | no maker page says which click systems join; open question |
| `flow` (irigatii, range_fit, practice) | n × flow of the emitters vs the source flow | **kept** as `emitter_flow` (range_fit, practice = warn) | same formula and the 80 % edge; source Rain Bird design guide |
| `pres` (irigatii, quantity, physical) | the page pressure (max / recommended) vs the water pressure | **changed** to `pressure_max` and `pressure_range` (range_fit, list, warn) | no `quantity` kind in v3; a pressure above the page maximum is solved by a reducer: warn, never block |
| `roll` (irigatii, calc) | how many rolls for the needed length | **dropped** | no `calc` kind in v3; known gap |
| `hose_connector` (gardening 238 / 239, enum_fit, standard) | connector 13 / 15 / 19 mm vs the hose class | **kept** as part of `hose_size` | Gardena sheets read again; 19 mm also takes 16 mm (5/8") hoses, so the product value is a list of classes |
| `drip_connector` (gardening 243 / 526 / 527, enum_fit num, standard) | drip tee / cap / connector size = the tube size | **kept** as part of `pipe_diameter` | the v1 tolerance 0 was «assumed»; an enum class has no tolerance; v1 cited one shop page, now ISO + Rain Bird + Gardena |
| `drip_pressure` (gardening 515, range_fit, physical) | mains pressure above the drip line maximum (3,5 bar from one shop page) | **changed** to `pressure_max` (warn) | a premise from one shop page; the value now comes from each product page, and a reducer solves it |
| `reducer_thread` (gardening 528, thread_family, standard) | the reducer thread = the filter thread | **kept** as part of `thread_size` | no `thread_family` kind; the pressure reducer and the filter are thread roles |
| `blade_model` (gardening 241 / 455, model_list, list) | a mower blade or chainsaw bar for listed models | **dropped** | not irrigation (garden power tools, market `powertools`); no `model_list` kind |
| `chain_pitch` (gardening 242, enum_fit, standard) | chainsaw chain pitch | **dropped** | not irrigation (market `powertools`); its source was a shop page |
| `chain_gauge` (gardening 242, enum_fit, standard) | chainsaw chain gauge | **dropped** | not irrigation (market `powertools`) |
| `chain_links` (gardening 242, enum_fit, standard) | chainsaw drive links | **dropped** | not irrigation (market `powertools`) |
| `seed_zone` (gardening 244, enum_fit, practice) | seed climate zone | **dropped** | not irrigation; practice with no source |
| `fert_plant` (gardening 245, enum_fit, practice) | fertilizer plant type | **dropped** | not irrigation; practice with no source |
| `trimmer_line` (gardening 240, range_fit, physical) | trimmer line diameter vs the head | **dropped** | not irrigation (market `powertools`); its source was a shop page |
| `saucer` (gardening 246, range_fit, physical) | pot saucer diameter ≥ pot | **dropped** | not irrigation; no source, tolerance assumed |

Also in v1, outside the engine: the `irigatii` intents (rows, pots, lawn, gift), `calc` (plants → drippers) and `thread_pairing` notes (gender
read from the product's OWN text only: kept, the gender is read from the title and the spec, never from the description). The gardening
graph rules 417-421, 514, 516-518, 529 were practice or suggest relations with no source (filters upstream, drain valves, kit
completion): not ported, they make no fit verdict. Nothing was refuted: `INFIRMATE.md` of v1 holds no irrigation rule. The v1 evidence
files cited shop pages; none is cited here (no shop name or domain in git).

## Left out (no v3 kind or no source)
- Adapter bridge (two thread sizes), roll calculator, click systems, drip tape vs tube walls: no v3 kind or no maker source. Do not change the engine for them without Alex.
- Hunter Industries pages (solenoids, battery controllers) refused automated reading (HTTP 403); www.iso.org too (HTTP 403): ISO abstracts were read on committee.iso.org.

## Decided by Alex (lead decisions, 2026-12-11; docs/GOAL_STATUS.md «Irrigation pack: lead decisions»)
| id | question | decision | in the pack (round 2) |
|---|---|---|---|
| N1 | «5/8"» hose: one class or 15 mm and 16 mm | (b) a pair the sources do not prove is unknown, never a fit | `hose_in` reads 15 mm, 16 mm and a bare 5/8" apart; `hose_size` is a table: same class (1/2", 3/4", 1", 15, 16) named on the page = fits; a bare 5/8" hose fits only a page that names 15 and 16 mm; any other 5/8" pair (15 vs 16, a bare 5/8" on either side) = unknown; another class = block |
| N2 | «24 V» with no AC / DC | (b) unknown current, no AC assumed | `valve_v` reads a bare «24V» as `24v`; `coil_voltage` is a table: `24v` against 24 V AC / DC = unknown, against 9 V / 12 V = block; only an explicit AC / DC on the page (or a maker sheet quote for that product line, not read yet) sets the current |
| N3 | pressure above the page maximum | (a) keep: warn (a reducer solves it) | unchanged |
| N4 | a fitting for PE pipe or drip line with no thread on its page | (a) keep: no thread part (unknown) | unchanged |

## Round 2 (2026-12-11, AI answers of 11 shops and the review of the other markets)
A review of aquarium and 3dprint found false fits where a role's key check had no value and another rule alone said «fits». The same pattern
in this pack, and the fix (a test on invented rows for each in `tests/packs/test_irrigation_pack.py`):
| case | before | now |
|---|---|---|
| a fitting with FE / FI or BSP / NPT read and no thread size (a pe_fitting or drip_fitting «Cot compresiune 32 mm FE») | the size part was skipped; pipe + gender = fits | `thread_size` applies when the page names a gender or a standard: the size is unknown (main slot `thread`) |
| a sprinkler or a tap timer with no thread size read | skipped; the pressure alone = fits | `thread_size` always applies to a sprinkler and to a controller whose title names a tap («robinet») |
| a buyer who gave a gender (or BSP / NPT) and no size | the gender alone = fits | `thread_gender` and `thread_standard` (now a table) give unknown in the main slot `thread` while the size is unread on either side; two male / two female ends and BSP against NPT still block |
| a controller with no voltage read, a buyer with a voltage | skipped; the pressure alone = fits | `coil_voltage` applies to every valve and controller when the buyer gave a voltage (unknown when the page names none) |
| a surface pump with no suction height, or a pump with no head | skipped; the other value = fits | `pump_unread` (main): unknown; a pump titled submersible / well / drainage has no suction limit |
| a buyer who left the pipe size empty (a hose buyer looking at a PE pipe or a drip line) | skipped; the max pressure alone = fits | `pipe_diameter` writes `missing_host`: unknown |
| a buyer who left the hose size empty (a drip buyer looking at a garden hose) | skipped; the max pressure alone = fits | `hose_size` always applies to a hose and a hose connector: unknown |
| a buyer who gave no voltage, a valve or a controller that names one | skipped; the thread alone = fits | `coil_voltage` always applies to a valve, and to a controller when either side names a voltage: unknown |
| a buyer who names BSP / NPT, a threaded page that names neither | skipped; the size alone = fits (an NPT buyer and a 3/4" page) | `thread_standard`: unknown in the main slot `thread` |
| a fraction written as a thread on a hose connector («Adaptor cuplă rapidă 1/2'' FE») | read as a 1/2" hose | `hose_in` does not read a fraction followed by FE / FI / filet / BSP |
| a lone «46 m» cell in a description («Debit maxim, m3/h \| 46 m») | read as suction AND head (a false fit for water at 10 m) | no bare-number pattern for `suction_m` / `head_m`; a spec value under a height key gives its number |

A pump keeps its verdict on depth and lift when the buyer gave no thread (the thread is not its key check). Not changed: a dripper has no key port (no rule on the barb or the microtube), so its pressure range alone can say «fits» for the pressure; a
buyer who left a main slot empty (no pipe, no hose) gets the verdict of the slots he typed, as before.

Pattern gaps read now (spec, title, description and the AI quote check): «½», «¾», «1½», «1,5″», ’’ and ″ marks; «(F)», «(M)» after a size,
«femelă», «filet extern / intern»; «9VDC»; working ranges with «bari», «la», «între ... și», «~», «aprox.», U+2011, the keys «presiune lucru /
optimă / de operare», «interval de operare»; the max pressure «de lucru» / «recomandată», «Max. presiune», «(Bar)», «bari», «(35 PSI)»; the
head keys «descărcare», «evacuare», «(H-max)», a value after « | »; the suction keys «absorbție», «până la 9 m»; immersion depth is never
suction or head (`not_keys` and the pattern gap); a tee «16x16x16mm» = 16 (a «16x20x16» reducer stays unknown); «Diametru (Ø mm): 16».
Left out on purpose: «rezistent până la 5,5 bar» and «suportă o presiune de până la 10 bari» (it may be the burst pressure; the max pressure rule
cites the page as a maximum), a single working pressure (`ai_single: none`), «D17» / 17 mm (no maker source for a 17 mm class: unknown).

## Review round 1 (2026-12-11): fixes

The review found 9 false fits (7 products), all from a wrong role that skipped a key check, plus wrong values. Fixed in the pack (a test on
invented rows for each in `tests/packs/test_irrigation_pack.py`):
| case | before | now |
|---|---|---|
| a drip connector with a thread in a «picurare» category («Racord tub picurare16x1/2 fe», «Ø16×3/4″ FE») | drip_line: no thread rule, fit for the 3/4" FE tap | a drip_line title that starts with racord / conexiune / conector / cuplă / prelungitor / mufă is a `drip_fitting` (thread and pipe read: block) |
| gaskets, rings, valves, drills, cutters, punches, stakes, hooks, micro-tube in a «picurare» category | drip_line (pipe 16 = fit) | a drip_line title must start with tub / bandă / furtun; else `uncertain` (duză / diuză / ciupercă = dripper, reductor de presiune = pressure_reducer) |
| a PE compression adaptor «Racord FE D32x1″», «FI D32x3/4″» | threaded_fitting: no pipe rule, fit for the 25 mm pipe | «D32x» names the PE pipe: `pe_fitting`, pipe 32 read: block |
| «Wi-Fi» / «Hi-Fi» in a controller title | FI = female thread: FI-on-FI blocks for the PE buyer | the FI pattern skips «wi-» / «hi-» |
| a hose set «... 1/2 inch ... adaptor robinet 3/4-1/2 inch», «cu adaptor 1/2"» | hose_in 3/4 (the tap thread) = fit for a 3/4" hose | a size after «adaptor» / «robinet» is never the hose size |
| a sprinkler stand «2 1/2" X 2"» | thread_in 2 | «2 1/2"» and «3"» are read (outside the rule enum = unknown); both sizes = a conflict |
| «filet interior/exterior» | female only | both genders = a conflict, none read |
| a clamp «20-32MM» | pipe 32 | a size after «N-» is a range, never read |
| a threaded product whose page names no gender, a buyer who gave one (pumps, filters, tap timers, sprinklers, reducers) | the size alone = fit | lead decision: `thread_gender` applies where `thread_size` applies and gives unknown in the main slot `thread` (FE joins FI only) |
| industrial and other pumps (in-line circulation, normalised process pumps, pump series pages «22-262kW», sprayer, oil, hydraulic, vacuum, grease, AC condensate pumps) | garden_pump | `uncertain` (veto) |
| a 9 V battery, a cable, a rain sensor, an extension module | irrigation_controller (the battery fit the 9 V buyer) | `uncertain` |
| an AC condensate drain hose, an air hose, a saw part | garden_hose (the 16 mm drain hose was a 16 mm hose) | `uncertain`; air couplings, air filters, air regulators and paint guns leave hose_connector, irrigation_filter, pressure_reducer and spray_gun |
| boxes, covers, membranes, cables in a valve category; ball valves, fittings, stands and pipes in a sprinkler category | irrigation_valve / sprinkler | `uncertain` |
| `emitter_flow` 80 % edge | no source, no mark | `edge_source: assumed` (warn only, practice) and an open question |
Generic (portmatch/market/gap.py): a market_gap port row is left out when one shop gives more than 85 % of its should-have or of its missing
count (the rule of every pooled count; `pooled` is one function for all public files). The irrigation pump rows (one shop gave 88.6 %) drop.

## Review round 2 fixes and the twins round (2026-12-12)
A test on invented rows for each in `tests/packs/test_irrigation_pack.py` (`test_round3_roles`, `test_missing_thread_is_unknown_where_a_thread_is_needed`).
| case | before | now |
|---|---|---|
| drainage, dirty-water and sewage pumps («ape murdare», «drenaj», «reziduală») | garden_pump | `uncertain` (veto) |
| EN 733 end-suction surface pumps («32-125/1,1») | garden_pump | kept `garden_pump` (lead 2026-12-12: widely used to pump irrigation water from wells, tanks and reservoirs); a title that says heating, industrial or chemical: `uncertain` (veto); a category that says circulation, heating, industrial or chemical: `circulation_pump` (catalogue role outside this market; a category rule cannot give `uncertain`) |
| pond and fountain pumps («Pompe de iazuri» category; «iaz», «cascadă», «acvariu» in the title) | garden_pump | `pond_pump` (catalogue role outside this market: no port) |
| «Cot 25 x 1″ FI ... pentru electrovalve», «Racord 32 x 1″ FI ... electrovalve» | irrigation_valve | `pe_fitting` (veto) |
| elbows, tees, crosses, unions, «Distribuitor pentru N electrovane», «Manifold N electrovalve» | irrigation_valve | `threaded_fitting` (veto) |
| a tap timer whose title names a hose or «tap timer» but not «robinet» («Programator irigații pentru furtun 1 zonă») | no thread part: the voltage alone could fit | `thread_size` and `thread_gender` apply to a controller whose title names «robinet», «furtun» or «tap timer»: a missing thread is unknown |
| a PE or drip fitting with no thread on its page; a zone controller | no thread part | unchanged (N4: it joins by the pipe; a zone controller has no thread). Exempt in `tests/packs/test_unknown_twins.py`; every role that always joins by a thread gives «nu știm» on a missing thread |

Left as it is (lead 2026-12-12, in `known_gaps.json`): solenoid coils and «Robinet de grădină» keep `irrigation_valve`; with no thread read they are «nu știm» on the thread.

## 2026-12-31: error classes from an independent test

| what | why | basis |
|---|---|---|
| `hose_size`: title sizes and the sizes after «furtun» in the text with nothing in common (`hose_text`) = «nu știm» | a title 3/4" with a text 1/2" gave «se potrivește» | identity: two sources of one page disagree |
| `thread_multi`: a tap adaptor that lists several sizes in its title (`thread_sizes`) fits a listed size; an unlisted size is «nu știm», never a block | the list was a value conflict | standard (ISO 228-1 sizes) |
| `thread_gender`: a title with FE/FI (`thread_ends`) takes either gender of the buyer; `pipe_diameter` does not ask a pipe of such a part with no pipe read | two genders were a conflict, so the thread was never answered | physical |
| `thread_gender`: a tap timer's female inlet is read from the sentence about the tap (`inlet_fi`) | the outlet thread is in the same text, so only the tap sentence is read | physical + standard; an NPT buyer is «nu știm» |
| 3/8" added to `thread_size` | a part with 3/8" had no size | standard |
| «Conector apă», «Conector cu filet», «Robinet FE/FI» are `threaded_fitting`; a title «Adaptor…» or «Racord…» is no sprinkler | they had no role | pack words |
| a title «Solenoid…» / «Bobină…» gets no water pressure and no thread rule | a coil is chosen by voltage | identity |
| `pond_pump` is in the market with its maximum head only (`pump_head`, `pump_unread`) | pond pumps state Hmax and had no rule | list (the page quote) |
| `pressure_max`: for a garden hose «presiune de lucru N bar» is the stated maximum | layflat hoses state only the working pressure | list; `pressure_max` only warns above |

Not done: a maximum suction or head written as «label: | value» in one description cell is split by the generic sentence splitter (`text/mention_scope.py`), so the pack cannot read it. Lay-flat start connectors get no role (no lay-flat port).
