# Plumbing pack, round 1: decisions

## Roles

| role | what |
|---|---|
| threaded_fitting | screwed fittings (nipple, sleeve, elbow, tee, reducer, plug, union) |
| pipe_fitting | press, weld, solder, compression and euroconus fittings on a pipe |
| pipe | PEX, PE-RT, multilayer, PPR, copper pipe |
| ball_valve | water ball valves |
| flex_hose | flexible water hoses |
| radiator_valve | radiator flow and return valves, also complete valve + head sets |
| thermo_head | thermostatic heads; smart heads too |
| circ_pump | heating and hot water circulation pumps |
| drain_part | HT, PP, KG and PVC sewer parts |

No role: tap cartridge, aerator, pressure reducer, siphon, manifold, angle valve with a 10 mm tube, gas parts, PE mains and electrofusion,
compressed air, hydraulic, car, pressure washer, irrigation, tools, seals, clips, insulation, screws, gutters, solar vessel, pump controller.
Reserve, not built: expansion vessel.

## Levels

| rule | block | warn | unknown | reason |
|---|---|---|---|---|
| thread_size | no end of the buyer size, all ends read | - | ends unread | ISO 228 |
| thread_gender | two equal written genders | - | gender not written or not bound to a size | ISO 228; R male in Rp/G female is never blocked |
| pipe_system | never | other system, PEX against multilayer | not read | no maker source says it cannot fit |
| pipe_od | other outside diameter | - | not read; open reducer | physical |
| pipe_wall | never | other wall (PEX, multilayer) | not read | maker table differs by series |
| head_mount | M30x1.5 against Danfoss RA | every other pair | M28x1.5, brand only | the text names the adapter |
| pump_len | never | shorter or longer | not read | extension piece; no source for a longer pump |
| pump_thread | written thread differs | - | thread not written; DN only | a DN is never turned into a thread |
| drain_mm | other diameter | - | not read; open reducer | the text says that a reducer is needed |

## Principles

| id | principle | standard or source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A G (parallel) or R thread is named by its size. Two different sizes do not screw together without a reducing part | ISO 228-1, ISO 7-1, Gardena reducing nipple | `thread_size` | standard (block) | iso228_scope, iso228_parallel, iso7_designation, gardena_reducer, gardena_title; parker_parallel and parker_taper (warn level) |
| P2 | An external thread goes in an internal thread. Two ends of the same written gender do not join | ISO 228-1, Wikipedia «British Standard Pipe» | `thread_gender` | standard (block) | iso228_parallel, wiki_mating |
| P3 | Plastic pipe systems are joined with their own method (press, weld). A part of another system is a warning only | PPI, Uponor, Wavin | `pipe_system` | practice (warn) | ppi_no_fusion, wiki_pex_melt, uponor_no_weld, ppi_pp_fused, ppi_pp_adapters, wavin_ppr_join, uponor_only_fittings |
| P4 | A pipe fitting is made for one outside diameter of the pipe. Physical reason: a fitting of another diameter does not go on the pipe or does not seal on it | EN 1057 (copper), Wavin size lists | `pipe_od` | physical (block) | wavin_tigris_od, wavin_ppr_od, wieland_1057; henco_wall_ml, henco_wall_pex (warn level) |
| P5 | Press and compression fittings are made for one wall thickness of a PEX or multilayer pipe. Another wall is a warning | Henco, Wavin, Uponor tables | `pipe_wall` | physical (warn only) | henco_wall_ml, henco_wall_pex, wavin_wall_table, uponor_only_fittings |
| P6 | A thermostatic head has one mechanical mount. Physical reason: the M30x1.5 union nut does not clamp on a Danfoss RA snap seat, and the reverse, without an adapter | IMI, Danfoss, Herz sheets | `head_mount` | physical (block for that pair) | imi_m30, imi_adapters, imi_ra_row, danfoss_redia_variants, danfoss_eco_ra, danfoss_raxk, herz_m30 |
| P7 | A pump of another face to face length does not fit the gap. Extension pieces exist, so it is a warning | Wilo, Grundfos | `pump_len` | practice (warn) | wilo_adaptor, grundfos_len, wilo_guide_len |
| P8 | The pump connection thread must be the written thread of the union | Grundfos and Wilo sheets; the G sizes are those of ISO 228-1 | `pump_thread` | standard (block) | grundfos_dn_g, wilo_inlet |
| P9 | A sewer part is made for one nominal diameter. Physical reason: a spigot of another diameter does not fit the socket and its seal ring. A change needs a reducer | DIBt, Marley, Ostendorf | `drain_mm` | physical (block) | marley_reducer, dibt_reducer, ostendorf_reducer |

### What the evidence does not show

- `pipe_od`: the block quotes are size lists. They show that the sizes are separate products. No quote says «a mismatch does not fit»; the block rests on the physical reason in P4. The lists do not name 64, 76, 89 and 108 mm.
- `thread_size`: the standard quotes name the size series. Only gardena_reducer supports that a change of size needs a part.
- `pump_thread`: the two quotes are maker pages (one is a copy on a reseller host). No standard quote is recorded for this rule.
- `drain_mm`: the quotes are about reducers for 75, 110 and 50 mm. The same physical reason covers the other sizes.

## Version 1 rules

Version 1 had no plumbing pack. The nearest version 1 rules are the 8 thread and pipe rules of `irigatii` (levers/pachete/irigatii.json). The irrigation market keeps its own decisions on them.

| v1 rule | what it did | here | why |
|---|---|---|---|
| `thr` | block: thread size | **kept** as `thread_size` | now ISO 228 and a maker page |
| `gen` | block: two male or two female ends | **changed**: `thread_gender` blocks only two written genders | the product word gives no gender |
| `std` | block: NPT against BSP, with a quote | **dropped** | an NPT end is read as size only, so the answer is unknown |
| `hose` | block: garden hose class | **dropped** | garden hoses are the irrigation market |
| `tube` | block: tube size against the holder, 16 = 17 band | **changed**: `pipe_od` blocks another outside diameter, no band | heating and water pipes are named by outside diameter |
| `sys` | block: system, only with a quote | **changed**: `pipe_system` warns | no maker source says that it cannot fit |
| `flow` | warn: flow of the emitters against the source | **dropped** | garden rule, not in this market |
| `pres` | block proposed, warn advised: maximum pressure | **dropped** | no pressure port; most parts state PN10 or more |

No version 1 rule was refuted by a source.

## Readers

- A thread value is the buyer end that the product end mates. The gender of the product word is never used.
- `th_mates`: size and gender written together. `th_halves`: size read, gender not read or not bound. `th_done`: every end read.
- `5/4` = 1 1/4 and `6/4` = 1 1/2 are assumed spellings: read only when the page has no other size; such a value never blocks.
- A list test in a table case uses `includes`; the engine reads arrays. A test keeps this.
- The pump thread is read from title and description only. The spec field often names the pipe side of the unions.
- A head adapter in the title gives no head value.

## Deviations from the design

- The thread rule is two rules (size, gender), so that each has its own evidence.
- The flexible hose tap end (M10) is handled in the thread rules: unknown only. There is no evidence for an own rule.
- Helper values `th_na`, `od_na`, `exp_od`, `th_alias` are in `port_optional.json`; no port is published for them.

## Known limits

- A size that is not in the rule list (for example 10.1 mm pipe) is not read.
- A diameter written only after an angle («45 grade 32») is not read.
- Pump codes without a length («25/1-8») give no length.

## Lead decisions after round 1 (2026-12-31)
| choice | why |
|---|---|
| The thread ports are never asked of an AI reader (`no_ai`) | the port holds the thread that the buyer must have, the opposite of the word on the page; a reader would turn it around and make false fits |
| A fitting without a thread, and a valve without a pipe end, do not count as missing that port | the piece does not have it |
| `head_mount` is a port of thermostatic heads only | 1 of 178 radiator valves writes it, and most of them are manual: a missing value there says nothing |
| A menu category with the word gas does not drop a product; gas in the title or the page text does | the category dropped 630 products of one shop |

## Fixes after review round 1 (2026-12-31)

| choice | why |
|---|---|
| A mixed size (1 1/4, 1.1/4, 11/4 after a DN, with '' or «tol») is never also the bare fraction | it gave false fits |
| `pump_thread` is never asked of an AI reader; «dimensiune racord» and «diametru racord» (not suction or discharge) block it | the union size is the pipe side |
| Helpers `sys_na` (steel press parts) and `pt_na` (flanged pumps): the port does not apply | the piece cannot have it |
| Copper II, IE and M-M no longer mark a part as threadless only by the code | they are gender codes of threaded parts too; copper is checked first |
| Drain sizes 80, 200, 250, 315, 400, 500, 630 and pipe sizes 64, 76, 89, 108 are read | they were counted as missing; no new quote |
| Drain and pipe size patterns are one pattern per value | more than 512 patterns made the regex cache recompile and the build 8 times slower |
