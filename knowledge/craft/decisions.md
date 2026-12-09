# Market principles decided by Alex (beads and jewelry findings)

These are rules for the WHOLE market (every shop of `craft`, beads part). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.

| date | id | principle | decision | applied as |
|---|---|---|---|---|
| 2026-11-29 | M1 | A seed bead with a nominal size only («11/0», «2 mm») and no hole on the page. Makers' holes differ (retailers give Miyuki 11/0 about 0,8 mm, Toho 11/0 about 0,7 mm; «Industry standards vary by manufacturer», Wikipedia «Seed bead») | **Nu știm**: the hole is never derived from the size. No maker table is used | rules `bead_gap`, `bead_gap_wire` (unchanged); test `craft_hole_parts/seed_no_hole_unknown`; said in `terms_beads.md` |
| 2026-11-29 | M2 | A hole written as a range («gaură 0,8–1,1 mm», «orificiu 1 ~ 2,5 mm»: the pieces of the pack differ) | Read it as a range. Thicker than the LARGEST hole = **Nu se potrivește**; inside the range (both ends included) = **Atenție** (it passes only the pieces with a bigger hole); thinner than the SMALLEST hole = **Se potrivește** | port value `hole_range` {lo, hi} (pack `attr_synonyms`), rules `bead_cord_range`, `bead_wire_range` (kind `table`, basis physical for the block); tests `craft_hole_range/*`. No clearance margin is added below the smallest hole. A product with ONE hole value keeps the one-value rule |
| 2026-11-29 | M3 | A flat cord («șnur plat 4x1 mm», «lățime 3 mm», «elastic plat») or a band against a round hole | **Nu știm**: two sizes, neither is a diameter | role `flat_cord`, rule `flat_cord_hole` (unchanged); test `craft_hole_parts/flat_cord_unknown` |
| 2026-11-29 | M4 | An elastic cord a little thicker than the hole (it gets thinner when stretched) | **Nu se potrivește** when the elastic is thicker than the hole: the same rule as a cord. No stretch allowance | rule `elastic_hole` (unchanged); test `craft_headpin/elastic_block` |
| 2026-11-29 | M5 | The clearance a cord or a wire needs in a hole. The sources state the relation, not a number | Stays as it is: 0,2 mm for a cord, 0,1 mm for wire / elastic / pin. Inside the margin = **Atenție**; **Nu se potrivește** only when the part is thicker than the hole. The margins stay marked `source: assumed` | rules `bead_cord`, `bead_wire`, `cord_hole`, `wire_hole`, `elastic_hole`, `headpin_hole` (unchanged) |

## Decided for the measure, not for the market (it changes shared code)
| date | id | principle | decision | applied as |
|---|---|---|---|---|
| 2026-11-29 | G8m | The catch-all role `other` (no verdict, no shelf of its own) | It counts as «no role», like `uncertain`, everywhere | v2: `portmatch/measure/round_score.py` `roles_pct`, audit `no_role_pct`. v1 history: `teste/gate.py` `role_coverage`, `teste/test_gate_roles.py`, `tools/test_round_score.py` case 1b. Wheel shops: 0% `other`, nothing moves |
| 2026-11-29 | G18m | «Nu știm» for a value the shop NEVER writes (shop-d.example.test: no hole on 0 of 2.177 beads, pendants, connectors; shop-b.example.test writes it on 78%) | The threshold «nu știm» ≤ 25% reads only the cases where the page gives the value; the shop gaps are reported apart (they go to the shop admin). We measure the tools, not the shop | REPLACED on 2026-11-29 by G19 of main («nu știm» split by cause for every market; the threshold reads ours only). v1 history (files not in v2). Was: `rounds_beads.json` `unknown_excludes_shop_gaps: true` (beads only); `tools/round_score.py` `shop_gaps`, `unknown_pct_page`, the line «shop gaps» in every round; test `tools/test_round_score.py` cases 9-11. The wheels market keeps the old count (its verdicts do not move; the line is shown as information) |

## Open principles (Alex decides; until then the prudent verdict stays)
None.

**Open principle M6 (2026-11-30, beads 19m h51, h52; impact 2 of 52 cases = 3,8%, below the 10% stop):** a jump ring with a clasp. The checker read it as: the ring's WIRE (gauge, «Grosime 0,92 mm») must pass the clasp's eye (2 mm) = fits. The pack rule `jump_ring` reads: the ring's INNER diameter ≥ the eye + 1 mm. Prudent until Alex decides: «nu știm» (the pack rule needs the inner diameter, which the page does not write). Choices: (a) the wire through the eye (needs a port for the ring's wire thickness), (b) keep the pack rule, (c) both.
