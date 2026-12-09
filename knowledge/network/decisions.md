# Market principles (racks, network cabling, rack power)

These are rules for the WHOLE market (every shop of `network`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-02 by the market agent. Nothing below is decided by Alex yet: the prudent verdict is used until he decides.

## Applied as written (with a basis; the source is in `evidence/network.json`)
| id | principle | applied as |
|---|---|---|
| P1 | Height in rack units: a device needs as many free U as it takes; a cabinet must have the U of the equipment (EIA-310 / IEC 60297, 1U = 44,45 mm) | rules `dev_u_fit`, `rack_u_fit` (physical) |
| P2 | Width class: 19″ parts need a 19″ rack, 10″ parts a 10″ rack (IEC 60297 / EIA-310) | rules `dev_width`, `rack_width` (standard) |
| P3 | Depth: a device deeper than the depth the rack sheet writes does not fit | rules `dev_depth`, `rack_depth` (physical); `rack_usable_depth` when the page writes the usable depth |
| P4 | Load: the rated load on the page is the limit | rule `rack_load` (safety, with the page quote) |
| P5 | Category: a channel performs to its lowest category. A lower part = **Atenție**; **Nu se potrivește** only when the buyer case DEMANDS a category (`required_cat`) | rules `cat_system` (warn), `cat_required` (standard, block) |
| P6 | Shield: an unshielded part in a shielded system breaks the shield = **Atenție**; a shielded part in a UTP system = **Se potrivește** | rule `shield` |
| P7 | Conductor kind (solid / litat) of a plug, keystone or panel: blocks only with the product page quote that names it (basis list); «solid sau litat» fits both | rules `conductor`, `conductor_cable` |
| P8 | AWG: a conductor thicker (smaller AWG number) than the contact range = **Nu se potrivește** (physical); thinner = **Atenție** | rules `awg_range`, `cable_awg_thick`, `cable_awg_thin`, `cable_awg_mm_*` |
| P9 | One AWG figure only on the page: equal = fits, different = **Atenție** (one figure is not a range) | rule `awg_one` |
| P10 | Outer diameter: a jacket thicker than the maximum the plug or boot page writes = **Nu se potrivește** | rules `od_plug`, `od_cable` |
| P11 | IEC 60320 pairs: C14 into C13, C20 into C19; CEE 7: CEE 7/4 into Schuko only, CEE 7/7 and CEE 7/16 into Schuko and French | rules `pdu_outlet`, `cord_device_end`, `cord_supply_end` (standard) |
| P12 | LSZH: only when the buyer case demands it; a PVC jacket on the page then = **Nu se potrivește**; no jacket on the page = **Nu știm** | rule `jacket_lszh` (safety) |
| P13 | A wall or floor wish: practice, never a block | rule `rack_mount` |

## Decided by the market agent, waiting for Alex (prudent; change only with his yes)
| id | principle | prudent verdict now | choices |
|---|---|---|---|
| N1 | The 100 mm between the device depth and the OUTSIDE depth of the cabinet (rails, door, cables). No source gives a number («Although there is no standard for the depth of equipment», Wikipedia «19-inch rack») | under 100 mm to spare = **Atenție**, never a block; more depth than the cabinet = **Nu se potrivește** | (a) keep 100 mm, (b) another margin, (c) always **Atenție** when only the outside depth is known |
| N2 | A plug page that LISTS categories («Categorie: Cat5e, Cat6, Cat6A, Cat7», «pentru cabluri cat6/6a/7») | **Nu știm** for the category (the list is never read as the plug's category) | (a) keep unknown, (b) read the highest listed value as the category, (c) a list port with a `list` rule (the buyer's category in the list = fits) |
| N3 | A cable conductor given only in mm: read as AWG only at the nominal table values (0,644 / 0,573 / 0,511 / 0,405 mm and their 2-decimal forms); «0,50 mm», «0,52 mm» stay unknown | unknown | (a) keep, (b) nearest AWG within ±0,01 mm |
| N4 | A «Schuko» plug written with no CEE number (most Romanian pages): the buyer slot `cord_plug` needs CEE 7/4 or CEE 7/7; a French-socket PDU is out of the enum, so it is **Nu știm**, never a block | unknown on French outlets | (a) keep, (b) treat «Schuko» as CEE 7/7 (most plugs sold today are hybrid) |
| N5 | A plug with no conductor kind on the page is **Nu știm** for a buyer who gave his conductor (a main slot), even when the category and the shield fit | unknown | (a) keep, (b) make `conductor` optional (a fitting category lifts it) |

## Open principles (Alex decides)
N1-N5 above.

## Pack reading choices (2026-12-02, market-neutral fixes of the shared build)
- `other_nouns` (pack key; `portmatch/text/mention_scope.py`): a value in a description that sits next to one of these nouns belongs to ANOTHER
  product and goes to review, never to this product. The list holds only things a network shop does not sell as the product of the page:
  the equipment mounted or plugged in (switch, router, server, NAS, UPS, NVR/DVR, modem, access point, echipament, aparat, dispozitiv,
  calculator, laptop, PC, cameră, televizor, monitor, imprimantă, telefon) and the PLURAL rack words (rack-uri, dulapuri, cabinete: «pentru
  rack-uri cu adâncime de 600 mm» is the depth of other racks). NOT listed, on purpose: mufă, conector, cablu, priză, ștecher, keystone, patch
  panel, PDU, raft and the SINGULAR rack, dulap, cabinet. They are the products of this market: «Mufă RJ45 pentru cablu 23 AWG» gives the
  plug's own AWG, «PDU cu 8 prize Schuko» its own outlets, «Raft pentru rack 19″» the shelf's own width class. Listing them would send most
  real values of plugs, PDUs and shelves to review. Cost of the choice: a singular «pentru dulap de 600 mm» on a shelf page can still be read
  as the shelf's value; a test (`tests/text/test_mention_scope.py`) keeps the own nouns out of the list.
- `no_bare_number` on `rack_depth_mm`: a spec value with several numbers («600 × 2000 × 800», l × Î × a) that no regex reads gives no depth
  (its first bare number is the width). A value that is one number («Adâncime exterioară: 80 cm») is read by its own regex.
- Pair slots: since 2026-12-02 an enum value fills a pair slot when the slot is an enum port with listed values (`engine.labels.<slot>`,
  `portmatch/build/pair_fit.py`). No enum row is added yet: rows for the width class, category, shield and plug types need their basis first.

## 2026-12-02 (builder, n05 / n06)
- A rack TITLE «NU 600×D» or «NU 800×D» (a standard cabinet width, then the depth, no third number) is read as the outside depth. Other widths («Rack 4U, 530×400 mm») stay unknown.
- A device as deep as the rack's outside depth does not fit (rules dev_depth and rack_depth: range min 1 mm). The outside depth includes the walls and the door.
- «19&quot;», «19’’» and a panel width of 482,6 mm (IEC 60297) are the 19″ class.
- Shop categories of CCTV accessories, active network, wireless, alarm and power products get the no-rule role other_device. Title vetoes still move a rack, PDU, patch panel, RJ45 plug or patch cord out of them.
- Open for Alex: a keystone or patch panel (IDC) page that does not name the conductor stays unknown for a solid-wire buyer. The n05 checker expects «fits» (w37, w38).

## 2026-12-02 (builder, round 2)
- I deleted the twin rules 0040–0053 (*_ai). export_data now gives the shape to ai_read values. The scores did not change.
- New role `switch` (type network.switch). It has the device rack ports. The dev_* rules judge a switch against a rack host.
- New rule rack_floor_for_wall (identity, block): the buyer needs a wall rack and the page names a floor cabinet. Every other mount mismatch stays a warning.
- faceplate («Priză de rețea») now takes the category and shield rules.
- On the rack role, rack_depth_mm and rack_height_u read spec and title only. The shop n02 descriptions hold a general article and copied text from other cabinets.
- mount_width_in reads the description after a rack or mounting word (`list_cue`), without the usage-sentence scope.
- awg_range reads «AWG 26 - 22», where the unit comes first and the thin end comes first.
- Still open for Alex: an IDC keystone that does not name the conductor. It stays unknown.
