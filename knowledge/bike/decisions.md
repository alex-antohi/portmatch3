# Market principles (bicycle parts)

These are rules for the WHOLE market (every shop of `bike`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 pack `bike` (levers/pachete/bike.json, its overlay and converted engine rules),
the bike rules of the v1 `auto` make_engine module and new research. Nothing below is decided by Alex yet: the prudent verdict is used
until he decides. Sources are in `evidence/bike.json` (quote ids in the last column).
The v1 pack named a shop in its `built_from`, `seen_on`, `readable_sites` and rule evidence (a shop blog); none of that is carried over
(no shop name or domain in git). The v1 INFIRMATE corrections for bikes (ETRTO in mm replaces the inch wheel size) are kept.

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A tyre fits a rim only with the same bead seat diameter (BSD, the larger ISO 5775 / ETRTO number). The BSD is read only from the ETRTO notation (47-622, 28/47-622), the ETRTO field or a French size «700 x NN C» (= 622). An inch size (26", 28", 29", 27,5") is never read | ISO 5775 / ETRTO notation as Schwalbe and Park Tool explain it; Sheldon Brown | `tyre_bsd` | standard (block) | schwalbe_match, park_bsd_mix, sheldon_bsd, schwalbe_etrto, schwalbe_700c, park_700c, schwalbe_28, park_26_several |
| P2 | A tube should match the tyre BSD closely; tubes stretch (Park Tool: a 630 tube fits a 622 tyre), so another BSD is a warning | Park Tool, Schwalbe tube FAQ | `tube_bsd` | practice (warn) | park_tube_match, park_700c, schwalbe_28, park_26_several, schwalbe_tube_range |
| P3 | A tube covers a range of tyre widths (the page range «28/47-622»); a tyre outside the range is a warning | Park Tool, Schwalbe | `tube_width` | practice (warn) | park_tube_narrow, schwalbe_tube_range |
| P4 | The rim valve hole matches the valve: a car valve (Schrader, 8 mm) does not pass a Presta hole (6,5 mm); a Presta valve in a car-valve hole needs a grommet (warning). Dunlop stays unknown | Park Tool, Schwalbe valve FAQ | `tube_valve` | physical (block) | park_valve_hole, park_presta_6, schwalbe_sv_narrow, schwalbe_sv_tear |
| P5 | The chain follows the number of rear cogs. 6, 7 and 8 speeds are one class (7 mm). A chain for fewer speeds (wider) on more cogs blocks; a chain for more speeds (narrower) on fewer cogs warns; 12 vs 12 is unknown (Flattop, T-Type, Eagle, Shimano) | Park Tool «Chain Compatibility», Sheldon Brown | `chain_speed` | physical (block) | park_chain_cogs, sheldon_k10_thin, park_chain_narrower, park_flattop |
| P6 | A cassette fits the freehub body standard the page names: Micro Spline only on Micro Spline; XD / XDR cassettes (10-tooth start) never on HG; HG never on XD / XDR / Micro Spline. XD on XDR and HG 8-10 speed on the long 11-speed road body only with a spacer (warning). HG 11-12 speed or HG without a speed count stays unknown | SRAM XD/XDR article, ENVE, White Industries | `freehub` | standard (block) | enve_ms_only, enve_xd, enve_hg, sram_xdr_longer, sram_xd_spacer, sram_xd_10t, white_hg_spacer, white_ms |
| P7 | A Center Lock rotor never goes on a 6-bolt hub; a 6-bolt rotor goes on a Center Lock hub with an adapter (warning) | Park Tool, SRAM rotor overview | `rotor_mount` | physical (block) | park_rotor_cl, sram_rotor_two, park_rotor_interface, park_rotor_adapter |
| P8 | Another rotor diameter needs another caliper adapter (and a frame / fork that allows it): a warning | Park Tool, SRAM | `rotor_size` | practice (warn) | park_rotor_size, sram_rotor_adapter |
| P9 | A bottom bracket fits the frame shell standard it names (BSA, ITA, T47, PF41 = BB86/BB89.5/BB92, PF46 = PF30/BB386EVO, BB30); two standards on one page (an adapter) = unknown | Park Tool BB standards, Sheldon Brown crib sheet | `bb_shell` | standard (block) | park_bb_threads, sheldon_bb_ita, park_bb_pf41, park_bb_pf46 |
| P10 | The shell width (68, 73, 83, 86,5, 89,5, 92 mm) is part of the standard; «68/73» is a list; no width on the page = unknown | Park Tool, Sheldon Brown | `bb_width` | standard (block) | park_bb_width, sheldon_bb_width |
| P11 | The bottom bracket bearings and the crank spindle have one diameter (24 mm Hollowtech II, 30 mm, DUB 28,99 mm, GXP); square taper, Octalink and ISIS also need the axle length (unknown) | Park Tool, Sheldon Brown | `bb_spindle` | standard (block) | park_bb_spindle, sheldon_bb_spindle |
| P12 | A seatpost larger than the seat tube does not go in (block); a smaller one only with a shim (warning) | Park Tool, Sheldon Brown | `seatpost_diameter`, `seatpost_small` | physical (block), practice (warn) | park_post_large, sheldon_post_ream, park_post_small, park_post_shim |
| P13 | The bar diameter at the clamp and the stem clamp are the same: a thicker bar does not enter the stem (block); a thinner bar only with a shim (warning). The same for a stem bought for the bar the buyer has | Park Tool flat bars, Sheldon Brown handlebar crib sheet | `handlebar_clamp`, `handlebar_small`, `stem_bar_clamp`, `stem_bar_small` | physical (block), practice (warn) | park_bar_same, sheldon_bar_ita, park_bar_shim |
| P14 | The stem inside diameter is the fork steerer diameter (1 1/8" = 28,6 mm, 1 1/4", 1,5"): a thicker steerer does not enter (block); a thinner one only with a shim (warning) | Park Tool threadless stem, Sheldon Brown headset crib sheet | `stem_steerer`, `stem_steerer_big` | physical (block), practice (warn) | park_steerer, sheldon_stem_id |
| P15 | A stem has two fits: a missing bar clamp or steerer on the page is unknown on its own main slot, so the other value never makes the stem fit | 0 false allows | `stem_values` | physical (never blocks: unknown only) | park_bar_same, park_steerer |

Block rules and their two independent domains: `tyre_bsd` (schwalbe.com, parktool.com, sheldonbrown.com), `tube_valve` (parktool.com,
schwalbe.com), `chain_speed` (parktool.com, sheldonbrown.com), `freehub` (enve.com, sram.com, whiteind.com), `rotor_mount` (parktool.com, sram.com),
`bb_shell`, `bb_width`, `bb_spindle` (parktool.com, sheldonbrown.com), `seatpost_diameter` (parktool.com, sheldonbrown.com), `handlebar_clamp` and
`stem_bar_clamp` (parktool.com, sheldonbrown.com), `stem_steerer` (parktool.com, sheldonbrown.com). Park Tool, Schwalbe, SRAM, ENVE and White
Industries are makers; Sheldon Brown is a reference site. No block rule rests on practice, premise or an assumed tolerance: there is no
tolerance in this pack. ISO 5775 and the ETRTO manual are not open texts; Schwalbe and Park Tool give their notation. Shimano and SRAM
support pages refused automated reading (HTTP 403) on 2026-12-11 and are not cited.

Main slots (an unknown there is never lifted by a fitting optional part): `bsd`, `valve`, `chain`, `freehub`, `rotor_mount`, `bb_shell`,
`bb_width`, `spindle`, `seatpost`, `bar_clamp`, `steerer`. The tube width, rotor size and the shim warnings are optional.

What is read and what is not (0 false allows): an inch size alone (26", 28", 29", 27,5"), «650B», a model code (KMC X11, CS-HG400,
XG-1275, SM-RT56), «Hyperglide+», «HG L2», a 1" steerer on a stem page, «26» or «35» without decimals on a bar page and a shell width
of 100 mm or more are NOT read: they stay unknown. Two values for one port on one page (an adapter, «12 viteze Flattop») are a conflict = unknown.

## The v1 rules (pack `bike`, 7 engine rules; 5 graph rules; plus the bike rules of make_engine/auto.py)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `etrto` (enum_fit num, tol 0, standard; tubes and tyres) | ETRTO BSD of the product vs the rim | **changed** to `tyre_bsd` (standard, block) and `tube_bsd` (practice, warn) | the tyre BSD is a standard (Schwalbe, Park Tool, Sheldon Brown); a tube stretches (Park Tool: a 630 tube fits a 622 tyre), so its BSD only warns. «700 x NN C» is read as 622 (Schwalbe, Park Tool) |
| `speeds` (enum_fit num, tol 0, standard) | chain speeds equal to the cassette | **changed** to `chain_speed` (table, physical) | 6/7/8 are one width class (Park Tool); a wider chain blocks, a narrower one warns, 12 vs 12 is unknown (Flattop not cross-compatible). The v1 equality was an assumed tolerance 0 |
| `rotor_mount` (enum_fit, standard, block both ways) | rotor mount vs hub | **changed** to `rotor_mount` (table, physical) | Park Tool: a 6-bolt rotor goes on a Center Lock hub with an adapter (warn); the reverse is impossible (block). The v1 evidence was a shop page; now Park Tool and SRAM |
| `freehub` (enum_fit, standard) | cassette body vs wheel body, only when declared | **changed** to `freehub` (table, standard) | the v1 source was a shop blog (not carried over); now SRAM, ENVE and White Industries. XD on XDR and HG 8-10 on the long road body are spacer warnings; HG 11-12 speed stays unknown |
| `rider` (enum_fit, safety) | helmet adult / child vs the rider | **dropped** | a helmet fits by the head circumference, not by «adult / child»; helmets are out of this pack (known gap). No source was read |
| `valve` (table; physical block, practice warn; port note only, not verified) | tube valve vs rim hole | **kept** as `tube_valve` (table, physical) | now with sources (Park Tool, Schwalbe); Dunlop stays unknown (no source gives its hole) |
| `other_part` (table, list, always unknown) | pads, calipers, threaded freewheels | **dropped** | a rule that only says «unknown» adds nothing: a role with no rule is unknown already. Pads and freewheels stay roles in the scope (known gap) |

v1 make_engine/auto.py bike rules: `tube_etrto` (now `tyre_bsd` / `tube_bsd`), `tube_valve` (now `tube_valve`), `cassette_freehub` (now
`freehub`), `rotor_mount` (now `rotor_mount`), `chain_std` (HG-X11 / HG-X12 chain standard, not verified: dropped, a model code is not read;
the speed class decides), `pad_code` and `rotor_list` (caliper model lists, list basis, no list in v3: dropped, known gap). The v1 graph rules
1-5 (tube, chain, rotor, cassette, helmet) are the engine rules above; the v1 reco suggestions (chain with cassette, pads with rotor, lube with
chain, tube with tyre) have no kind in v3 (no kit kind).

New in v3 (no v1 rule): `tube_width`, `rotor_size`, `bb_shell`, `bb_width`, `bb_spindle`, `seatpost_diameter`, `seatpost_small`,
`handlebar_clamp`, `handlebar_small`, `stem_values`, `stem_bar_clamp`, `stem_bar_small`, `stem_steerer`, `stem_steerer_big`.

## Left out (no v3 kind or no source)
- Tyre width vs rim inner width (ETRTO table), cassette speeds vs the shifter, headset standards (SHIS), pad and caliper model lists,
  helmet size, kit suggestions: see known_gaps.json. Do not change the engine for them without Alex.
- The v1 tolerance 0 on ETRTO and speeds was `assumed`: not kept (the BSD equality is the standard; speeds are classes).

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | a tube of another BSD | warn | (a) keep, (b) block beyond a sourced difference |
| N2 | a narrower chain (more speeds) on fewer cogs | warn | (a) keep, (b) fits |
| N3 | «650B» and «29"» on a page | not read (unknown) | (a) keep, (b) read 650B = 584 and 29" = 622 with a second source |
| N4 | a Dunlop tube in a car-valve hole | unknown | (a) keep, (b) fits with a maker quote |
| N5 | HG 11-speed cassette on an HG body | unknown | (a) keep, (b) fits for MTB 11-speed with a maker quote |
| N6 | a 6-bolt rotor on a Center Lock hub, a smaller post, bar or steerer with a shim | warn | (a) keep, (b) unknown |
