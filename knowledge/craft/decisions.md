# Market principles decided by Alex (beads and jewelry findings)

These are rules for the WHOLE market (every shop of `craft`, beads part). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Sources are in `evidence/craft.json` (quote ids in the column «quotes»; every URL read with GET and every quote checked on the live page on
2026-12-11). Makers: MIYUKI (beads, hole tables), Soft Flex Company (beading wire and crimp tubes). Standard body: Craft Yarn Council
(Standard Yarn Weight System). Retailer guides (Fire Mountain Gems and Beads and two others) are the second domain, never the only basis
of a block. Beadalon (bot check), Beadsmith (JavaScript wall) and Pepperell (HTTP 429) refused automated reading and are not cited.
No ISO, EN or ASTM text covers bead holes, cords or findings: the pack converts no wire gauge (AWG / SWG), so no gauge table is used.

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| M1 (Alex, 2026-11-29) | A seed bead with a nominal size only («11/0») and no hole on the page: **nu știm**. The hole is never derived from the size: makers give it per bead type and lot | MIYUKI Round Rocailles and Delica specification («Hole Diameter Approx. 0.8 mm»; values vary by lot) | `bead_gap`, `bead_gap_wire` | practice (unknown only) | miyuki_hole_varies |
| M2 (Alex, 2026-11-29) | A hole written as a range («gaură 0,8–1,1 mm», «Orificii: 1.2~1.5mm»): thicker than the LARGEST hole = **Nu se potrivește**; inside the range = **Atenție**; thinner than the smallest = **Se potrivește** | MIYUKI (holes are approximate maker values), Soft Flex, Fire Mountain Gems | `bead_cord_range`, `bead_wire_range` | physical (block above the largest) | miyuki_hole_varies, miyuki_macrame_cords, softflex_thickest, fmg_cord_through, fmg_headpin_gauge |
| M3 (Alex, 2026-11-29) | A flat cord («șnur plat 4x1 mm») against a round hole: **nu știm** (two sizes, neither is a diameter) | Fire Mountain Gems (the hole must be large enough for the cord) | `flat_cord_hole` | practice (unknown only) | fmg_cord_through |
| M4 (Alex, 2026-11-29) | An elastic a little thicker than the hole: **Nu se potrivește**, the same rule as a cord; no stretch allowance | Fire Mountain Gems (a 1 mm hole takes a 0,8 or 1 mm stretch cord), MIYUKI (hole size decides the cord) | `elastic_hole`, `hole_gap_elastic` | physical (block) | miyuki_macrame_cords, fmg_stretch_hole |
| M5 (Alex, 2026-11-29) | Clearance: 0,2 mm for a cord, 0,1 mm for wire / elastic / pin, 0,5 mm for a cord in a clasp eye. Inside the margin = **Atenție**; **Nu se potrivește** only when the part is thicker than the hole. The margins stay `source: assumed` and never block | Soft Flex («use the thickest wire that will fit under your beads»): the relation, not a number | `bead_cord`, `bead_wire`, `cord_hole`, `wire_hole`, `elastic_hole`, `headpin_hole`, `hole_gap_cord`, `hole_gap_wire`, `hole_gap_headpin` | physical (block at the edge), assumed margin (warn) | miyuki_macrame_cords, softflex_thickest, softflex_fit_once, fmg_cord_through, fmg_headpin_gauge |
| M6 (open 2026-11-30, closed 2026-12-11) | A jump ring with a clasp. The pack now reads the ring wire («grosime 0,8 mm», port `ring_wire_mm`): the wire must pass the clasp eye (`jump_ring_wire`, choice (a), it blocks above the eye); the inner diameter rule stays (`jump_ring`, choice (b), warn only): both apply, choice (c) | Soft Flex (a wire must fit), retailer guide («Slide the unopened ring through ... clasp loop»), Fire Mountain Gems («OD = ID + (Gauge x 2)») | `jump_ring`, `jump_ring_wire` | physical (`jump_ring_wire`), practice (`jump_ring`) | softflex_thickest, ret_clasp_loop, ret_barely_fits, fmg_jump_od |
| S1 (review craft round 1, 2026-12-11) | An oval or slot hole «AxB mm» under a hole key («Orificii: 10.5x4mm»): a round cord or wire passes only when it is not thicker than the SMALLER side (geometry). The larger side is never the hole (it was read so for 440 of 448 products) | the hole relation of M5 (MIYUKI, Soft Flex, Fire Mountain Gems) | `bead_cord_slot`, `bead_wire_slot` | physical (block above the smaller side) | miyuki_macrame_cords, softflex_thickest, fmg_cord_through, fmg_headpin_gauge |
| C1 | The page itself says the bead cannot be strung («nu are gaură», «semigăurite», half-drilled): **Nu se potrivește** for a cord or wire, quoting the page | a retailer «Half-Drilled» category (drilled only part of the way through) | `not_strung` | list (blocks only with the page quote; was physical) | ret_half_drilled |
| C2 | A crimp tube: a wire thicker than its inside diameter cannot enter (block); two passes side by side need 2x the wire (block); the chart minimum 2x / 4x / 6x the wire for 1 / 2 / 3 strands is a warning; how many strands is asked, never guessed | Soft Flex tube table («4 strands = a 2 strand necklace running through the crimp twice»), Fire Mountain Gems minimum inside diameter chart | `crimp_floor`, `crimp_passes`, `crimp_strands`, `crimp_gap`, `crimp_gap_prod` | physical (floor, passes), practice (chart) | softflex_crimp_strands, fmg_crimp_min |
| C3 | A cord, wire or elastic through the eye of a clasp, or into a cord end: thicker than the opening = **Nu se potrivește** (the same geometry as a bead hole). No findings maker sheet was found: the maker side is the hole relation of MIYUKI and Soft Flex, the second domain a retailer guide or chart. Tried as warn on 2026-12-11: 3 false allows on held-out sets (a 5 mm and a 10 mm cord, a 3 mm cord through a 2 mm clasp ring), so kept as a block; Alex decides (open_questions.json) | MIYUKI, Soft Flex, retailer guide, Fire Mountain Gems cord cap chart | `cord_clasp`, `clasp_cord`, `clasp_gap`, `wire_clasp`, `elastic_clasp`, `cord_end_cord`, `cord_end_gap`, `attach_gap_cord`, `attach_gap_wire`, `attach_gap_ring` | physical (block), unknown companions | miyuki_macrame_cords, softflex_thickest, ret_clasp_loop, fmg_stretch_hole, fmg_cordcap |
| C4 (review craft round 2, 2026-12-12) | A cord at most a third of a cord end's inside (a 4 mm end, a 1 mm cord) enters it but is not held: **Atenție** (glue it or double it). The factor 3 is assumed (no source gives a number); the cord cap chart pairs each hole with a recommended cord size | Fire Mountain Gems cord cap chart | `cord_end_thin` | practice (warn only) | fmg_cordcap |
| R2 (review craft round 2, 2026-12-12) | Finished jewelry and other goods are not thin parts: a title that starts with «Brățară» (a «Brățară elastică» on elastic) and the category «Brățări gata de purtat» are finished jewelry, never elastic cord, cord or wire; «ace (cu) gămălie» and «bolduri» are dressmaker pins (`sewing_pin`), not head pins; «benzi elastice» sets are loom bands (`loom_band`), not elastic cord; a plywood crochet base with holes is a crochet accessory. A cord or elastic whose title or page states a width («lățime 10 mm», «5 mm lățime») is a flat cord or band (`flat_cord`, M3: unknown against a round hole); a parcel size under a spec key «lățime (cm): 1.9» is not a width of the cord. A crystal, bead, pearl or stone size and a width («dimensiune cristal: 1.9mm, lățime 2mm», «pentru mărgele de 4 mm») are never read as a cord, elastic or wire diameter | the product's own title and category | role rules (pack/role_rules.json), attr_synonyms `diameter_mm`, `thickness_mm` | identity of the product | none (the page itself) |
| R3 (review craft round 3, 2026-12-12) | A page that lists three or more sizes («Dimensiune: 0,12mm ; 0,15mm ; ... 1 mm») sells a variant choice: the cord, elastic, wire or pin diameter is **nu știm**, never the first size (veto `several_sizes`). Soldered or closed rings («Zale sudate», «Zale închise», «întregi») do not open and cannot be threaded through a closed clasp eye: role `closed_ring`, no fit («nesudate» = open and the colour «argintiu închis» stay jump rings). A cord or necklace sold with its clasp («... cu închizătoare, 45cm», «pentru coliere cu închizătoare») is a finished cord (`finished_cord`), not a stringing cord. Bag and key-fob hardware (buckles, carabiner rings, swivels, bag closures, purse frames, key rings) is `bag_hardware`, never a jewelry clasp, blank or pendant. Crimp beads, bead tips and earring hooks sold among clasps take their own roles (`crimp_end`, `finding`, `earring_hook`); a chain tab «Terminație lanț» is `chain`, not a cord end. A clasp with a tube for leather («pt piele, interior 4 mm») is a cord end with a clasp: the cord-end rules apply, so a far thinner cord warns (`cord_end_thin`). A locket's «diametru interior» is the box inside, not the hole (veto `locket`) | the product's own title, category and page | role rules (pack/role_rules.json), attr_synonyms `thickness_mm`, `diameter_mm`, `headpin_d`, `hole_mm` | identity of the product; the size list is the page's own words | none (the page itself) |
| Y1 | Knitting yarn: the needle or hook the label recommends ±0,5 mm (assumed). Outside = **Atenție**, never a block (the standard says «guidelines only»). The hook range is kept apart from the needle range | Craft Yarn Council, Standard Yarn Weight System | `needle_range`, `needle_one`, `needle_gap`, `hook_range`, `hook_one`, `hook_gap` | practice (warn) | cyc_needle, cyc_hook, cyc_guidelines |

Block rules and their two independent domains (one a maker): `bead_cord`, `bead_cord_range`, `bead_cord_slot`, `cord_hole`, `elastic_hole`
(www.miyuki-beads.co.jp and www.firemountaingems.com); `bead_wire`, `bead_wire_range`, `bead_wire_slot`, `wire_hole`, `headpin_hole`
(softflexcompany.com and www.firemountaingems.com; the range rules also MIYUKI); `crimp_floor`, `crimp_passes` (softflexcompany.com and
www.firemountaingems.com); `cord_clasp`, `clasp_cord`, `elastic_clasp`, `cord_end_cord` (www.miyuki-beads.co.jp and www.gr8beads.com or
www.firemountaingems.com); `wire_clasp`, `jump_ring_wire` (softflexcompany.com and www.gr8beads.com). `not_strung` blocks only on the page own
words (basis list). For the six clasp-eye and cord-end rules the maker quote is about bead holes (the same geometry); see C3. The MIYUKI macrame quote
(`miyuki_macrame_cords`) ties large holes to thicker cords but does not state the pass relation itself (marked `states_relation: false` in
evidence/craft.json and in the rules' `src`); no maker page that states it was found on 2026-12-12 (MIYUKI, Beadalon, Griffin, Preciosa searched).
Every tolerance is `assumed` (it only widens a warn band) or a quote id (`crimp_floor`, `crimp_passes`, `crimp_strands`, `cord_end_cord`: 0 mm,
the physical edge).

Main slots (an unknown there is never lifted by a fitting optional part): `cord`, `wire`, `hole`, `attach`, `crimp`.

## The v1 rules (pack v1 `craft`: 34 graph rules in pack/rules.json; 15 converted engine rules in evidence/converted_craft.engine.json)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| 0 | seed bead hole vs cord thickness, 0,2 mm clearance (physical, block) | **kept** as `bead_cord` (+ `cord_hole`, `bead_cord_range`, `bead_cord_slot`, `bead_gap`) | block only when the cord is thicker than the hole; the 0,2 mm clearance had no source: assumed, warn only (M5) |
| 1 | gemstone bead hole vs cord (physical, block) | **kept**, merged into `bead_cord` | the same relation for every role with a hole |
| 2 | seed bead hole vs beading wire, 0,1 mm (physical, block) | **kept** as `bead_wire` (+ `wire_hole`, `bead_wire_range`, `bead_wire_slot`, `bead_gap_wire`) | Soft Flex maker page; margin assumed (M5) |
| 3 | gemstone bead hole vs beading wire (physical, block) | **kept**, merged into `bead_wire` | same |
| 4 | gemstone and seed bead holes within 0,2 mm on one cord (practice, warn) | **dropped** | a design advice between two products, no buyer value; no source |
| 5 | head pin vs seed bead hole, 0,1 mm (physical, block) | **kept** as `headpin_hole` (+ `hole_gap_headpin`) | Fire Mountain Gems «Choose the gauge that will go through the bead hole», Soft Flex |
| 6 | head pin vs gemstone bead hole (physical, block) | **kept**, merged into `headpin_hole` | same |
| 7 | cord vs clasp eye, +0,5 mm (physical, block) | **changed** to `cord_clasp`, `clasp_cord` (+ `clasp_gap`) | block only above the eye (C3); the 0,5 mm clearance had no source: assumed, warn only |
| 8 | crimp tube ID >= 2x wire + 0,5 mm (physical, warn) | **refuted**, replaced by `crimp_floor`, `crimp_passes`, `crimp_strands` | the Fire Mountain Gems chart gives 2x / 4x / 6x the wire without +0,5 mm (open_questions.json); the floor is physical |
| 9 | jump ring inner diameter >= clasp eye + 1 mm (physical, warn) | **changed** to `jump_ring` (practice, warn) and `jump_ring_wire` (physical) | M6 closed: both apply; the +1 mm has no source (assumed, warn) |
| 10 | beading wire replaces cord (practice, suggest) | **dropped** | a suggestion, not a fit; no v3 kind for suggestions |
| 11 | kit completes seed beads (suggest) | **dropped** | no kit kind in v3 |
| 12 | kit includes pins for the hole (suggest) | **dropped** | no kit kind in v3 |
| 13 | kit theme vs clasp type (suggest) | **dropped** | no kit kind in v3 |
| 14 | paint coverage vs canvas area (suggest) | **dropped** | art supplies are not in the beads part of this market; no source |
| 364 | acrylic paint replaces paint (suggest) | **dropped** | another market (models / art) |
| 365 | brush material for acrylic (suggest) | **dropped** | another market |
| 366 | airbrush nozzle >= 0,3 mm for paint (physical, warn) | **dropped** | another market (models); no source |
| 367 | varnish finish vs paint (suggest) | **dropped** | another market |
| 368 | cutter vs wire thickness (suggest) | **dropped** | tools have no fit port here; no maker rating read |
| 369 | glue for cord ends / clasps (suggest) | **dropped** | a kit suggestion; no v3 kind |
| 392 | craft kit as a gift with a miniature (suggest) | **dropped** | gift hints are not engine rules |
| 395 | paint replaces paint across shops (suggest) | **dropped** | another market |
| 401 | stretched canvas replaces canvas (suggest) | **dropped** | another market |
| 429 | rotary cut-off disc cuts wire (suggest) | **dropped** | another market (powertools); no numeric rule |
| 436 | knitting yarn and buttons (suggest) | **dropped** | a kit suggestion |
| 507 | elastic vs seed bead hole, 0,1 mm (physical, block) | **kept** as `elastic_hole` (+ `hole_gap_elastic`) | M4 (no stretch allowance); MIYUKI and Fire Mountain Gems |
| 508 | elastic vs gemstone bead hole (physical, block) | **kept**, merged into `elastic_hole` | same |
| 522 | cord end inner diameter >= cord (physical, block) | **kept** as `cord_end_cord` (+ `cord_end_gap`) | C3; Fire Mountain Gems cord cap chart and the MIYUKI hole relation |
| 523 | crimp inner diameter >= wire (physical, block) | **kept** as `crimp_floor` | Soft Flex tube table and Fire Mountain Gems chart (C2) |
| 524 | a clasp needs 2 cord ends or crimps (practice, warn) | **dropped** | a kit count, not a fit; no v3 kind |
| 525 | a pair of earrings needs 2 hooks (practice, warn) | **dropped** | a kit count, not a fit |
| 526 | yarn needle range ±0,5 mm (practice, warn) | **kept** as `needle_range`, `needle_one`, `needle_gap` | Craft Yarn Council (Y1) |
| 527 | yarn hook range ±0,5 mm (practice, warn) | **kept** as `hook_range`, `hook_one`, `hook_gap` | Craft Yarn Council (Y1) |
| r15 (2 rules) | sewing machine needle Nm vs fabric weight (practice) | **dropped** | sewing is not built in v3 (no sewing role with data; known gap) |
| r16 (3 rules) | sewing thread Nm vs needle Nm (practice) | **dropped** | same |
| r17 | thread fibre vs fabric fibre (premise) | **dropped** | premise; sewing not built |
| r18 (2 rules) | interfacing construction and weight vs fabric (practice) | **dropped** | sewing not built |
| r25 (2 rules) | embroidery strands vs fabric count (practice) | **dropped** | v1 evidence `not_found`; embroidery not built |
| r529 (3 rules) | machine needle by fabric class (practice) | **dropped** | sewing not built |

New in v3 (no v1 rule): `not_strung` (a page that says it has no hole), `crimp_passes`, `crimp_gap`, `crimp_gap_prod`, `wire_clasp`,
`elastic_clasp`, `jump_ring_wire`, `bead_cord_slot`, `bead_wire_slot`, and the unknown companions `bead_gap`, `bead_gap_wire`, `hole_gap_cord`,
`hole_gap_wire`, `hole_gap_elastic`, `hole_gap_headpin`, `flat_cord_hole`, `clasp_gap`, `cord_end_gap`, `needle_gap`, `hook_gap`,
`attach_gap_cord`, `attach_gap_wire`, `attach_gap_ring` (2026-12-11, for tests/packs/test_unknown_twins.py: a cord, wire, elastic or ring with no
thickness on the page against a buyer clasp eye gives «Nu știm», never a fit). The bead twins `bead_gap`, `bead_gap_wire` now cover every role
of `bead_cord` (blanks, findings, earring hooks too); `crimp_gap_prod` moved to the slot `crimp_min` of `crimp_floor` (a main slot now).

## Decided for the measure, not for the market (it changes shared code)
| date | id | principle | decision | applied as |
|---|---|---|---|---|
| 2026-11-29 | G8m | The catch-all role `other` (no verdict, no shelf of its own) | It counts as «no role», like `uncertain`, everywhere | v2: `portmatch/measure/round_score.py` `roles_pct`, audit `no_role_pct`. v1 history: `teste/gate.py` `role_coverage`, `teste/test_gate_roles.py`, `tools/test_round_score.py` case 1b. Wheel shops: 0% `other`, nothing moves |
| 2026-11-29 | G18m | «Nu știm» for a value the shop NEVER writes (shop-d.example.test: no hole on 0 of 2.177 beads, pendants, connectors; shop-b.example.test writes it on 78%) | The threshold «nu știm» ≤ 25% reads only the cases where the page gives the value; the shop gaps are reported apart (they go to the shop admin). We measure the tools, not the shop | REPLACED on 2026-11-29 by G19 of main («nu știm» split by cause for every market; the threshold reads ours only). v1 history (files not in v2). Was: `rounds_beads.json` `unknown_excludes_shop_gaps: true` (beads only); `tools/round_score.py` `shop_gaps`, `unknown_pct_page`, the line «shop gaps» in every round; test `tools/test_round_score.py` cases 9-11. The wheels market keeps the old count (its verdicts do not move; the line is shown as information) |

## Review round 4 (2026-12-31)
| id | what | why | basis |
|---|---|---|---|
| R4a | `headpin_head`: warn when the stated head is not larger than the buyer's bead hole | A head no larger than the hole passes through the bead. Only one retailer guide says so (quote `perles_head`), no maker or standard body, so it warns, never blocks. No stated head: the wire verdict stays; the `headpin_hole` ok message asks for a head larger than the hole | physical |
| R4b | `clasp_tube_thin`: a thread at most a third of a magnetic tube warns | Same case as `cord_end_thin` (quote `fmg_cordcap`): the clasp is glued on the cord like a cord end | practice |
| R4c | No hole is read from a cabochon seat, a link disc diameter, a bead size, or a figure without unit above 30; title and text holes that differ give «nu știm» | These gave false fits | identity |
| R4d | Finished «pret-a-porter» cords, locking accessories, and long bag carabiners leave the stringing cord and jewelry clasp roles; «toggle decorativa» stays a jewelry clasp | These gave false fits | identity |
| R4e | `not_strung` ignores sentences about half-drilled companion pearls and about sewing holes; spacers and beads in blank categories keep their hole | These gave false blocks | page quote |

## Open principles (Alex decides; until then the prudent verdict stays)
None. M6 was closed on 2026-12-11 (see the table). Questions for Alex are in `pack/open_questions.json`.
