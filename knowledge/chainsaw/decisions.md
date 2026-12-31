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
| P3 | A replacement chain has the saw's drive link count. Two or more links away blocks; one link away only warns (our prudent choice, no source sets that step). A bar with another count only warns: a saw takes several bar lengths | `chain_links`, `bar_links` | standard | chain: block at 2 or more, warn at 1; bar: warn; fits only when equal | husq_links_must, husq_links_bar, stihlusa_three_match |
| P4 | A round file has the diameter the maker names for the pitch; makers differ, so each pitch has a set | `file_size` | standard | warn outside the set | stihl_file_pitch, husq_file_h37, husq_file_h30 |
| P5 | A line thicker than the head's maximum must not be used | `line_max` | safety | block above the maximum | makita_line_heavier, greenworks_line_heavier, husq_line_max |
| P6 | The disc hole goes on the shoulder of the cutter shaft: a smaller hole does not go on; a larger one needs a reducer | `disc_bore` | physical | block when smaller, warn with a stated reducer | husq_bore, stihl_bore, oregon_reducer |
| P7 | A disc above the machine's largest approved diameter must not be mounted | `disc_max` | safety | block above the maximum | makita_disc_surpass, stihl_disc_max |
| P8 | A machine that takes no metal blade must not get one | `metal_disc` | safety | block when the page says the disc is metal, else warn | echo_no_metal_blade, makita_no_metal_blade, husq_disc_approved |
| P9 | A head screws on one shaft thread: diameter, pitch, direction, nut or bolt | `head_thread` | physical | block for another diameter or pitch; warn for another direction or nut/bolt | parktool_thread_match, trojan_thread_match, nist_h28_thread, echo_thread, husq_shaft_m12, husq_adapters |

## Research rules: kept, changed, refuted, dropped
| rule | what happened | why |
|---|---|---|
| `chain_pitch` | kept | block on another pitch; plain «3/8» or «1/4» against either variant is unknown |
| `chain_gauge` | changed | first draft blocked any other gauge; now only the thicker chain blocks, the thinner warns |
| `chain_links` | changed | round 1 warned only; after the first blind set two makers say the drive link count must match: block at 2 or more links, warn at 1 (our choice) |
| `bar_pitch` | changed | an equal pitch is unknown, not a fit: the mount decides. A solid-nose bar has no pitch rule |
| `bar_gauge` | changed | a groove narrower than the chain blocks; a wider groove warns |
| `bar_links` | kept | warn when different |
| `file_size` | changed | one value per pitch became a set per pitch |
| `line_max` | changed | round 1 warned; two makers say never to use a heavier line: block |
| `disc_bore` | kept | 25 against 25,4 is unknown; chain and flail discs are never a fit |
| `disc_max` | changed | round 1 warned (one maker); a second maker forbids a larger blade: block |
| `metal_disc` | changed | round 1 warned; two makers forbid a metal blade on a machine that takes none: block when the page says metal |
| `head_thread` | changed | another diameter or pitch blocks (three thread sources); direction and nut/bolt only warn; a universal head with adapters is never a fit |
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
| «53E», «72x» or a bare count after pitch and gauge is read only in a title that has both, from 28 to 120 | compact shop titles |
| The same number for cutters and for drive links on one page gives no count | the two cannot be equal |
| «picolo» is 3/8 LP; a disc is metal only when the title or table says so | shop words |
| Bicycle, earthing and animal chains and carburettor nozzle files get no role | another market |
| Two different values on one page (title, table, text) are unknown | no guess |
| A title «sina lant …» is a guide bar; a title «lant drujba … se ascute cu pila …» is a saw chain | «sina lant» is the bar; the file size there is advice |
| A drum titled «tambur fir» with 10 m or more is trimmer line; a drum for electric-fence wire and a sharpening kit get no role | another product |
| A head for a named electric tool, or a head «fără filet», has no thread ports; «motocoasă electrică» without a model stays counted | the page must say it |
| A reel («rola», 100 ft, 200 or more links) has no link count from any reading | a reel is cut to length |
| A «72Z» code is not read as drive links | the pages that write it say «dinți»; no page shows that it counts links |
| A disc size is read from a bare «255 mm» only in the title and in spec values; in the text only a labelled or dimension form | the text names other discs of the family |
| A title «255 mm» with a text «254 x …» stays unknown | 254 and 255 may be nominal and real size of one blade, but we have no source for it; we set no tolerance |
| Bar length is not a buyer slot | the same length has different link counts and no rule uses it |
| A bare gauge in the title («1,1») against a maker code of another gauge («91PX») is unknown | two values on one page |
| «6"37E» in a title is a link count and is compared with the count on the page | review round 2: the page said 28 |
