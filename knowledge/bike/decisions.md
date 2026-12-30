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
| P10 | The shell width (68, 73, 83, 86,5, 89,5, 92 mm) is part of the standard; «68/73» is a list; no width on the page = unknown | Park Tool, Wheels Manufacturing | `bb_width` | standard (block) | park_bb_width, wheels_bb_measure (sheldon_bb_width dropped in R3-8) |
| P11 | The bottom bracket bearings and the crank spindle have one diameter (24 mm Hollowtech II, 30 mm, DUB 28,99 mm, GXP); square taper, Octalink and ISIS also need the axle length (unknown) | Park Tool, Sheldon Brown | `bb_spindle` | standard (block) | park_bb_spindle, sheldon_bb_spindle |
| P12 | A seatpost larger than the seat tube does not go in (block); a smaller one only with a shim (warning) | Park Tool, Sheldon Brown | `seatpost_diameter`, `seatpost_small` | physical (block), practice (warn) | park_post_large, sheldon_post_ream, park_post_small, park_post_shim |
| P13 | The bar diameter at the clamp and the stem clamp are the same: a thicker bar does not enter the stem (block); a thinner bar only with a shim (warning). The same for a stem bought for the bar the buyer has | Park Tool flat bars, Sheldon Brown handlebar crib sheet | `handlebar_clamp`, `handlebar_small`, `stem_bar_clamp`, `stem_bar_small` | physical (block), practice (warn) | park_bar_same, sheldon_bar_ita, park_bar_shim |
| P14 | The stem inside diameter is the fork steerer diameter (1 1/8" = 28,6 mm, 1 1/4", 1,5"): a thicker steerer does not enter (block); a thinner one only with a shim (warning) | Park Tool threadless stem, Cane Creek (headset maker) | `stem_steerer`, `stem_steerer_big` | physical (block), practice (warn) | park_steerer, canecreek_steerer (sheldon_stem_id dropped in R3-8) |
| P16 | A cassette goes with a shifter and rear derailleur made for its number of cogs: another speed count (the same freehub body or not) is «nu știm», never a fit. The rule never blocks (no source read says which counts work together) | Park Tool «How a rear derailleur works», «Chain Compatibility» | `cassette_speeds` | practice (unknown only) | park_index_shifter, park_cog_sets |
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
- Tyre width vs rim inner width (ETRTO table), headset standards (SHIS), pad and caliper model lists,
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

## Round 2 (2026-12-11, 12 built shops, task agent; waiting for Alex)
Found by reading the roles and every fit verdict of the 12 built shops over the reference buyers (`hosts.json`).

| id | finding | change | rule / file | source |
|---|---|---|---|---|
| R2-1 | a 10-speed (or 8-speed) HG cassette **fit** an 11-speed (or 9-speed) HG buyer: only the freehub was checked (false fit, 8 verdicts) | new rule `cassette_speeds`: another speed count = «nu știm» | engine/rules.json | park_index_shifter, park_cog_sets |
| R2-2 | quill (threaded, wedge «pană») stems were stems with a 1 1/8" steerer: a false fit for a threadless buyer was possible | a quill word sends the stem to the review queue | role_rules.json (stem veto) | park_steerer (sheldon_quill_222 dropped in R3-8; a veto sends to the review queue and needs no block source) |
| R2-3 | tubulars («baieu», «anvelopă tubulară») were clincher tyres | new role `bike_tubular` with no rule: always unknown | roles, types, scope, role_rules | - |
| R2-4 | moto, scooter, ATV, wheelchair, pram and solid tyres and tubes («120/90-17», «3.00-10», TR4) were bicycle tyres / tubes | out of scope (review queue) | role_rules.json | - |
| R2-5 | tools (cheie monobloc, extractor), pedals and cleats, dropper cartridges, «Seatpost Carrier» racks, chainrings and crank arms, rim tape, valve caps, «lanternă», «lănțișor» had part roles | out of scope (review queue); chainrings and arms have no port to read | role_rules.json | - |
| R2-6 | missed titles: «Pinion casetat», «Pinion de 9V pe casetă», «Bloc de pinioane pe casetă», «Pinion ... 10spd 12-28», «Pinion pe filet 7V», brand-first «BBB Tija sa», «Zoom Ghidon» | read | role_rules.json | - |
| R2-7 | Continental valve codes S42/S60/S80 = Presta, A34/A40 = Schrader, D26/D40 = Dunlop; Schwalbe AV/SV item codes | read (Schwalbe SV only next to «Schwalbe»: another maker writes «SV48 ... Valva Auto») | attr_synonyms valve | conti_valve_header, conti_valve_codes, schwalbe_av_code, schwalbe_sv_code |
| R2-8 | «650x18/25C», «650x23C», «650C» | read as BSD 571 | attr_synonyms bsd | park_650c, sheldon_650c |
| R2-9 | «SQ 110,5», «Hollowtech» without «II», «Octalink», «68x113», «Shimano Press-Fit», «Press Fit 92», bar «35x800» | SQ = square; Hollowtech alone not read; Octalink read; 68x113 = width 68; PF41 names read; 35 mm bar read | attr_synonyms | park_pf41_names, park_pf46_widths |
| R2-10 | «Press Fit 86,5» alone | not read (BB86 is PF41, BB386EVO is PF46) | attr_synonyms bb_shell | park_pf46_widths |
| R2-11 | a clean «Balon [mm]» spec value | read as tyre width | attr_synonyms tyre_width_mm | - |
| R2-12 | AI judgment calls: centerlook, holowtech II, 1.1/8, AV13F | now read by patterns | attr_synonyms | as R2-7, R2-9 |
| R2-13 | AI judgment calls: «MegaExo 24» = spindle 24, «203 x47 mm» = BSD 203 | dropped from the shop AI reads (no maker page read; 203 is not an ETRTO size of that tyre) | data only | - |
| R2-14 | BSDs 501, 541, 609, 642, 152, 456, 585 in titles | not read: unknown (Sheldon Brown lists some, no maker or standard list read) | known_gaps.json | sheldon_650c |
| R2-15 | 1" steerer, BMX Mid bottom bracket, 5-speed chains | not read (Park Tool lists them, but no width or enum value is sourced) | known_gaps.json | park_steerer, park_bmx_mid, park_chain_678 |

Funnel after round 2 (12 shops, 5 590 products): products in scope 1 024 (was 1 083, the wrong roles left), checkable 875, no value
16,2 % (was 21,3 %). Market gap: 25,6 % of 993 pairs missing (was 32,3 % of 1 096).

## Round 3 (2026-12-12, review round 1 fixes 1-10, task agent; waiting for Alex)
| # | review finding | change | file | quotes |
|---|---|---|---|---|
| R3-1 | the tyre width was never checked (138 false fits: 50-65 mm tyres for the 28 mm road buyer, 23-35 mm for the 57 mm MTB buyer) | new rules `tyre_width` (practice: the buyer's own width +/- 1 mm fits; another width = «nu știm»: rim inner width and frame clearance are not given), `tyre_width_missing` (no width on the page = «nu știm») and `tyre_rim_width` (practice warn outside 0.75-1.33 x the buyer's width: Park Tool's loose rule tyre = 1.5-2 x rim). No block: the buyer gives no rim width, and the charts disagree (Sheldon Brown's chart «may err a bit on the side of caution»). An inch size alone («29x2.25») is still not converted: no maker table was read (the page usually also writes the ETRTO size) | engine/rules.json | schwalbe_width_1mm, schwalbe_width_rim, park_width_rule, sheldon_wide_narrow |
| R3-2 | a tyre + tube set was checked as a tyre only (an AV tube fit the Presta buyer) | new role `bike_tyre_tube_set` (catalogue, types, scope, groups): ports bsd, tyre_width_mm, valve; rules `tyre_bsd`, `tyre_width`, `tyre_rim_width` and `tube_valve` | role_rules.json, types.json, rules.json | park_valve_hole |
| R3-3 | a freehub body titled «Caseta ... Instant Drive ... Micro Spline 12S» was a cassette | cassette veto: «Instant Drive», «corp caseta / liber / pinioane», «freehub / driver body» -> uncertain | role_rules.json | - |
| R3-4 | a tube with no width range fit (tube_width stays silent) | new rule `tube_width_missing`: no range on the page and a buyer width = «nu știm»; «25/35-622» at the title start and «700x25/38 C» are read (tests) | engine/rules.json | schwalbe_tube_label, park_tube_narrow |
| R3-5 | `tube_bsd` warned on any BSD difference (a 305 tube on a 622 rim) | `tube_bsd` is a table (physical): same BSD fits; 630 / 622 warns (Park Tool's near pair); 100 mm or more apart blocks (the tube must match the tyre diameter closely; only the labelled sizes are approved); any other difference = «nu știm» (27,5 / 29 tubes exist; no source gives a span) | engine/rules.json | park_tube_match, park_tube_close, park_tube_630, schwalbe_tube_label |
| R3-6 | a cassette with no speed count and a rotor with no diameter could fit | `cassette_speeds`: no speed count + buyer speeds = «nu știm»; `rotor_size`: no `applies`, a missing diameter = «nu știm» (missing_prod) | engine/rules.json | park_index_shifter, park_rotor_size |
| R3-7 | Hometrainer and airless / solid tyres; moto, wheelchair, scooter tubes and pads | tyre veto (home trainer, trainer, Tannus, airless, solid, full rubber) -> uncertain; a category with moto / scuter / trotinetă / handicap / scaun rulant / cărucior -> uncertain (before every other rule); tube veto for 8" and 8 1/2" sizes and BSD 110 | role_rules.json | - |
| R3-8 | weak second sources of `stem_steerer` (a table heading and a threaded-table quote) and `bb_width` (one table cell) | `stem_steerer`: Cane Creek (headset maker) «Most modern fork steerers are 28.6mm ...»; `bb_width`: Wheels Manufacturing (bottom bracket maker) «... always measure the ID and width.»; sheldon_stem_id, sheldon_quill_222, sheldon_bb_width dropped | evidence/bike.json | canecreek_steerer, wheels_bb_measure |
| R3-9 | «seen in» wrong for quill and dropper | recounted from the canonical rows of the 12 built shops with narrow patterns | terms.md | - |
| R3-10 | `bb_spindle` printed an empty value when both sides miss the spindle; the twin test found `seatpost_diameter` and `handlebar_clamp` silent on a missing diameter | `bb_spindle` first case: both missing; new rules `seatpost_missing`, `handlebar_missing` («nu știm» when the page has no diameter and the buyer gave one) | engine/rules.json | park_post_large, park_bar_same |
| R3-11 | (found reading the round 3 fit verdicts) road cranksets (Ultegra FC-R8100, Dura-Ace FC-R9200) fit the BSA 73 mm buyer on the 24 mm spindle alone | new rule `crank_shell` (practice): a buyer who gave his shell width gets «nu știm» for a crankset (the page gives no axle length) | engine/rules.json | park_bb_width, wheels_bb_measure |

## Round 4 (2026-12-12, review round 2 fixes 1-6, task agent; waiting for Alex)
| # | review finding | change | file | quotes |
|---|---|---|---|---|
| R4-1 | a clean build asked 27 category questions (moto tyres, tools, valve caps, Hometrainer and airless tyres) | answered in session mode (null = outside the market or vetoed); stored in the data folder `shops/<id>/ai/` | data only | - |
| R4-2 | «Latime 89.5 mm» press-fit bottom bracket blocked the BB92 buyer | `bb_width`: `aliases` {92: 89.5}: BB89.5 and BB92 are one PF41 MTB shell class, never a block between them; labels «89,5 mm (BB92)», «92 mm (BB92)» | engine/rules.json, engine/labels.json | park_pf41_names |
| R4-3 | the tyre width came from the first row of a size table («54-622» in the title, 65 read); «K935 - 622» gave 935 mm; «54-622,» (a comma after the size) was not read | width 10-139 mm, never after a letter; a comma or a full stop after the BSD ends the size (bsd, tyre and tube patterns); veto `several_sizes` / `several_french_sizes`: a page that writes two different widths gives «nu știm» (the title size is not preferred over a table: the build has no title-wins option for numbers; a title and a text that disagree are a conflict = unknown) | attr_synonyms tyre_width_mm, tube_width_mm, bsd | schwalbe_width_1mm |
| R4-4 | «Diametru: 27.2 mm, 31.6 mm» gave 27,2 | veto `two_diameters` on `seatpost_mm` and `bar_clamp_mm`: two different diameters in one list = «nu știm» | attr_synonyms | park_post_large, park_bar_same |
| R4-5 | an empty value in «Nu știm» texts when both sides miss the value (`tube_width`, `freehub`, `chain_speed`, `rotor_mount`, `tube_valve`) | first case «both missing» in `tube_valve`, `chain_speed`, `freehub`, `rotor_mount`, `tube_bsd`; `tube_width` missing_host names the page range from `sp.tube_width_mm.lo/hi` (`{range}` is not set before the buyer value is known) | engine/rules.json | - |
| R4-6 | the 100 mm `tube_bsd` block threshold has no quote | see below | - | park_tube_match, schwalbe_tube_label |

Why the 100 mm `tube_bsd` threshold is safe: the sources say a tube must match the tyre size and that only the labelled sizes are
approved (Schwalbe), and a tube stretches only a little (Park Tool's near pair 630 / 622, 8 mm). No source gives a stretch span, so
every difference under 100 mm is «nu știm», never a fit. The threshold only decides where a BSD difference becomes a block: the
nearest pairs it blocks are about 100 mm apart (a 406 tube on a 507 rim: 101 mm, 20" on 24"), more than ten times the one pair a source
allows; the common far pairs (305 on 622, 406 on 559) are 250 mm or more apart. A 100 mm wider rim never fits a tube labelled for a
smaller wheel, and a 100 mm smaller rim leaves the tube folded inside the tyre; both are outside every labelled range.

## Round 5 (2026-12-12, review round 3 fixes 2-5, task agent; waiting for Alex)
| # | review finding | change | file | quotes |
|---|---|---|---|---|
| R5-1 | `bb_width` aliased 92 to 89,5 with no quote that one bottom bracket fits both shells | no maker quote found: Park Tool (read live 2026-12-12) lists BB89.5 and BB92 only as names of the PF41 standard; Shimano product pages refuse plain GETs (403); SRAM and Shimano press-fit bottom brackets ship other spacers for 89,5 and 92 mm. So the alias is gone: new rule `bb_width_pf41` (practice) gives «nu știm» for 89,5 vs 92, `bb_width` skips that pair (`applies`), never a fit and never a block. «BB92» / «PF92» in a title is read as 92 mm only (was 89,5 and 92); a page that writes «89.5/92 mm» names both. Labels «89,5 mm», «92 mm» | engine/rules.json, engine/labels.json, attr_synonyms bb_width | park_pf41_names |
| R5-2 | 30 tyres with an ETRTO size in the title lost the width: «700x35C (37-622)» read 37 and 35 (a «list»); the French veto fired on pages with an ETRTO size | a French size is read only when no ETRTO size stands next to it or after it in the same text (`700xNNC (WW-622)` and `WW-622 / 700xNNC` are one tyre: the ETRTO width); a French size after «înlocui (și)» or «sau» is another tyre; `several_french_sizes` fires only on a text with no ETRTO size. Kept: `several_sizes` (two ETRTO widths in the title or the text, e.g. a size table of the model) still drops every width, the title size too: the build reads the veto on the title and the text alike, so a title-wins rule needs a build option (see the round 5 report); a table never gives a width | attr_synonyms tyre_width_mm | schwalbe_width_1mm |
| R5-3 | «pagina nu scrie lățimea» when a veto dropped several sizes | the engine data does not say why a value is missing (no veto flag in `p`), so the missing texts of `tyre_width_missing`, `seatpost_missing`, `handlebar_missing` and `stem_values` say «pagina nu dă o singură ... (nu o scrie sau scrie mai multe mărimi)» | engine/rules.json | - |
| R5-4 | single chainrings («Angrenaj ... 44T») in bike_crankset | role veto: «Angrenaj <words> NNT» with no crank arm length, axle or crank model code on the title or the page → uncertain. Most such titles are single-ring cranksets (the page gives «lungime brat 170 mm»): they stay cranksets | role_rules | - |

## Fix round 2026-12-31 (independent test)

| id | what | why | basis |
|---|---|---|---|
| F1 | `tube_width_far` blocks a tube whose top width is far below the tyre (about 1.5 times); smaller gaps still warn | a far too narrow tube is stretched thin and fails | physical (Park Tool, Schwalbe tube FAQ); the limit is our decision |
| F2 | a tube for another rim diameter warns (`tube_bsd`), no longer «nu știm»; never a block | close diameters only sometimes share a tube | practice (Park Tool, Schwalbe) |
| F3 | «Ventil Auto» read as car valve; inch ranges read as tube width, used by `tube_width_in` only when no mm range | inch names are nominal, so only a warning | practice |
| F4 | quill stems get the stem role; `stem_fork` blocks a quill stem on a threadless fork; new buyer slot fork_type | a quill stem goes inside a threaded steerer | standard (Sheldon Brown, Park Tool) |
| F5 | seatpost with «1 Surub» in the title keeps the role; «Ax pedalier ... cuve» is a bottom bracket; a square/Octalink/ISIS axle against another axle standard blocks (`bb_spindle`) | the standards do not mate | standard |
| F6 | tyre 2-3 mm wider or narrower, same diameter: warning (`tyre_width` tol 2) | a small width change usually fits the same rim | practice |
| F7 | `rotor_no_cl`: a 6-bolt rotor whose page says «nu Center Lock» blocks on a Center Lock hub; a threaded-flange rotor is «nu știm» | the page excludes it; a threaded flange is another mount | page quote |
| F8 | `stem_fork` gives «nu știm» for a stem with no type AND no steerer diameter, when the buyer states a fork type. A stem with a steerer diameter and no quill words gets no fork verdict | every quill word the pages use gives the type; a stem page with a steerer diameter and none of them is not treated as quill (limit: an unmarked quill stem would not be caught) | pack choice |
