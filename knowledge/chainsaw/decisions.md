# Market principles (saw chains, guide bars, brush-cutter parts)

These are rules for the WHOLE market (every shop of `chainsaw`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-31 from new research; the lead read the levels below. Where a source is missing, the prudent verdict is used
(unknown or a warning). Sources are in `evidence/chainsaw.json` (quote ids in the last column). No ISO or EN standard text was opened.

## Principles
| id | principle | rule ids | basis | level | quotes |
|---|---|---|---|---|---|
| P1 | Chain, drive sprocket and bar nose have one pitch; another pitch does not run. 3/8 LP and full 3/8 are different chains. A page that says only «3/8» or «1/4» proves neither variant | `chain_pitch`, `bar_pitch` | physical | block on another stated pitch | stihl_ms_pitch, husq_pitch_both, oregon_pitch, stihl_lp_not_interchangeable |
| P2 | A drive link thicker than the bar groove does not go in; a thinner one runs loose | `chain_gauge`, `bar_gauge` | physical | block when thicker, warn when thinner | husq_gauge_thick, husq_gauge_thin, stihl_ms_gauge, oregon_gauge |
| P3 | The drive link count must match the bar and the saw; no maker text proves that one link more or less cannot mount | `chain_links`, `bar_links` | standard | warn, never a block; fits only when equal | husq_links_must, husq_links_bar |
| P4 | A round file has the diameter the maker names for the pitch; makers differ, so each pitch has a set | `file_size` | standard | warn outside the set | stihl_file_pitch, husq_file_h37, husq_file_h30 |
| P5 | A trimmer head is made for a largest line diameter | `line_max` | physical | warn above the maximum | husq_line_max, echo_line_max, oregon_line_max |
| P6 | The disc hole goes on the shoulder of the cutter shaft: a smaller hole does not go on; a larger one needs a reducer | `disc_bore` | physical | block when smaller, warn with a stated reducer | husq_bore, stihl_bore, oregon_reducer |
| P7 | A brush cutter has a largest approved disc diameter | `disc_max` | safety | warn (one maker names the diameter) | stihl_disc_max |
| P8 | Some cutters take no metal disc | `metal_disc` | safety | warn | husq_disc_approved |
| P9 | A head screws on one shaft thread: diameter, pitch, direction, nut or bolt | `head_thread` | physical | warn when different | echo_thread, husq_shaft_m12, husq_adapters |

## Research rules: kept, changed, refuted, dropped
| rule | what happened | why |
|---|---|---|
| `chain_pitch` | kept | block on another pitch; plain «3/8» or «1/4» against either variant is unknown |
| `chain_gauge` | changed | first draft blocked any other gauge; now only the thicker chain blocks, the thinner warns |
| `chain_links` | changed | first draft blocked two or more links away; refuted for lack of a source, so warn only and never a fit |
| `bar_pitch` | changed | an equal pitch is unknown, not a fit: the mount decides. A solid-nose bar has no pitch rule |
| `bar_gauge` | changed | a groove narrower than the chain blocks; a wider groove warns |
| `bar_links` | kept | warn when different |
| `file_size` | changed | one value per pitch became a set per pitch |
| `line_max` | changed | block became warn: the makers state a recommendation |
| `disc_bore` | kept | 25 against 25,4 is unknown; chain and flail discs are never a fit |
| `disc_max` | changed | block became warn: only one maker in the file names the diameter |
| `metal_disc` | added | buyer says the cutter takes no metal disc: warn |
| `head_thread` | changed | block became warn; a universal head with adapters is never a fit |
| `sprocket_pitch` | dropped | the role sprocket was dropped: too few products and no publishable port |
| `mower_len` | dropped | the role mower blade was dropped: no sourced length tolerance |

## Roles and reading choices
| choice | why |
|---|---|
| Six roles: saw chain, guide bar, chain file, trimmer line, trimmer head, brush disc | design table |
| No role for kits, sprockets, mower blades, flat and metal files, sharpening wheels, electric spools, gearbox heads, guard line cutters, snow, drive and bicycle chains | another product, or no rule could be honest |
| A chain fits only when pitch, gauge and links are all known and equal | one missing value is unknown |
| The gauge is never derived from the pitch; a maker code is read only when it is in the sourced table | invented values |
| «dinți» is never read as a link count | cutters are half of the drive links |
| Two different values on one page (title, table, text) are unknown | no guess |
| Bar length is not a buyer slot | the same length has different link counts and no rule uses it |
