# Market principles (racks, network cabling, rack power)

These are rules for the WHOLE market (every shop of `network`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-02 by the market agent. Nothing below is decided by Alex yet: the prudent verdict is used until he decides.

## Principles (the sources are in `evidence/network.json`; checked live 2026-12-11)
| id | principle | standard (name and number) | rules | basis |
|---|---|---|---|---|
| P1 | Height in rack units: a device needs as many free U as it takes; a cabinet must have the U of the equipment (1U = 44,45 mm) | EIA-310-E (EIA/ECA-310), IEC 60297-3-100 | `dev_u_fit`, `rack_u_fit`, `dev_u_unknown`, `rack_u_unknown` | physical |
| P2 | Width class: 19″ parts need a 19″ rack, 10″ parts a 10″ rack | IEC 60297-3-100 (482,6 mm series), EIA-310 | `dev_width`, `rack_width` | standard |
| P3 | Depth: a device deeper than the depth the rack page writes does not fit; no depth on the page = **Nu știm** | none (no standard for equipment depth; maker sheets: Vertiv, Tripp Lite) | `dev_depth`, `rack_depth`, `rack_usable_depth`, `dev_depth_unknown`, `rack_depth_unknown`, `dev_rack_depth_list` | physical (list for the page list) |
| P4 | Load: the rated load on the page is the limit | UL 2416 (cited on Rittal sheets); maker rating | `rack_load`, `rack_load_unknown` | safety (page quote) |
| P5 | Category: a channel performs to its lowest category. A lower part = **Atenție**; **Nu se potrivește** only when the buyer case DEMANDS a category | ANSI/TIA-568.2-D, ISO/IEC 11801, IEEE 802.3an (10GBASE-T), TIA TSB-155 | `cat_system` (warn), `cat_required` (block) | standard |
| P6 | Shield: an unshielded part in a shielded system breaks the shield = **Atenție** | TIA-568.2-D, ISO/IEC 11801 (screened classes) | `shield` | standard (warn only) |
| P7 | Conductor kind (solid / litat): blocks only with the product page quote; «solid sau litat» fits both | maker sheets (Leviton, Platinum Tools) | `conductor`, `conductor_cable` | list |
| P8 | AWG: a conductor thicker than the contact range = **Nu se potrivește**; thinner = **Atenție**; one AWG figure only = **Atenție** when different | ASTM B258 (AWG diameters) | `awg_range`, `cable_awg_thick`, `cable_awg_mm_thick`, `cable_awg_thin`, `cable_awg_mm_thin`, `awg_one` | physical (thin and one figure: practice) |
| P9 | Outer diameter: a jacket thicker than the maximum the plug or boot page writes = **Nu se potrivește**; no diameter on the page = **Nu știm** | maker sheets (Leviton 6,985 mm, Platinum Tools 6,98 mm) | `od_plug`, `od_cable`, `od_plug_unknown`, `od_cable_unknown` | physical |
| P10 | Couplers: C14 into C13, C20 into C19; CEE 7/4 into Schuko only, CEE 7/7 and CEE 7/16 into Schuko and French | IEC 60320-1 / IEC 60320-3, CEE 7 (IEC TR 60083) | `pdu_outlet`, `cord_device_end`, `cord_supply_end` | standard |
| P11 | Outlet count: one plug per outlet | maker sheets (Tripp Lite, Rittal) | `pdu_count` | physical |
| P12 | LSZH: only when the buyer case demands it; a PVC jacket on the page then = **Nu se potrivește**; no jacket on the page = **Nu știm** | IEC 60754-1/-2, IEC 61034-2 | `jacket_lszh` | safety |
| P13 | A wall or floor wish: practice, a warning; a floor cabinet for a wall need is a different product | maker sheets (Tripp Lite, Rittal) | `rack_mount` (warn), `rack_floor_for_wall` (block) | practice / identity |
| P14 | Unknown is never a fit: a main slot the buyer filled and the page does not state gives **Nu știm** (twin rules `*_unknown`) | lead decision 2026-12-11 | all `*_unknown` rules | physical |

## Rule table: round 1 pack (v1 of this market, 2026-12-02) against this version (2026-12-11)
No pack existed before 2026-12-02, so «v1» here is the round 1 pack the review read. Status: kept (same verdicts, new sources), changed (verdicts change), refuted, dropped.
| rule | status | why |
|---|---|---|
| dev_u_fit, rack_u_fit, dev_u_unknown, rack_u_unknown | kept | sources now Vertiv (maker) + Wikipedia (EIA-310) |
| dev_width, rack_width | kept | sources now IEC 60297-3-100 (IEC webstore) + Wikipedia + Vertiv |
| dev_depth | changed | a part with no depth gave «se potrivește» for any rack depth (false fit: 4 KVM consoles 585-689 mm deep in a 450 mm rack). New twin `dev_depth_unknown`; the depth is read from «Dimensiuni: A x B x C mm (adâncime x lățime x înălțime)» under the key «Date tehnice» (only the labelled order) |
| rack_depth, rack_usable_depth, rack_depth_unknown | kept | sources now Vertiv + Tripp Lite + Wikipedia; the 100 mm margin stays assumed (warn only) |
| rack_load, rack_load_unknown | kept | the shop page source (placeholder) replaced by Tripp Lite + Rittal sheets; still blocks only with the product page quote |
| rack_mount | kept | practice, warn; source Tripp Lite (a wall cabinet can stand on the floor) |
| rack_floor_for_wall | kept | the one-shop page source replaced by Rittal (floor base frame) + Tripp Lite (wall-mount cabinet) |
| cat_required | kept | sources now Leviton + Fluke Networks (TSB-155) + Wikipedia |
| cat_system | kept | warn; the placeholder blog replaced by Belden |
| shield | kept | warn; the placeholder study guide replaced by Belden |
| conductor, conductor_cable | kept | basis list; the placeholder blog replaced by Leviton and Platinum Tools plug sheets |
| awg_range, cable_awg_thick, cable_awg_mm_thick | kept | sources now ASTM B258 + Wikipedia + Leviton |
| awg_one, cable_awg_thin, cable_awg_mm_thin | kept | practice, warn; Wikipedia |
| od_plug | changed | a plug with no largest jacket gave «se potrivește» for a buyer cable diameter: new twin `od_plug_unknown`; sources Leviton + Platinum Tools |
| od_cable | changed | 82 cable and patch-cord fits with no diameter for the Ø 7 mm plug buyer: new twin `od_cable_unknown` |
| jacket_lszh | kept | sources now IEC 60754-1 + Wikipedia |
| pdu_outlet, cord_device_end | kept | sources now IEC 60320-1 + Wikipedia + Tripp Lite |
| cord_supply_end | kept | sources now Interpower (cord maker) + Wikipedia + Rittal |
| pdu_count | kept | the shop page source replaced by Tripp Lite + Rittal |
| dev_rack_depth_list | kept | basis list; source Rittal slide rail (+ Tripp Lite) instead of a placeholder shop page |
No rule was refuted or dropped: every block rule found a standard body or a maker sheet plus a second domain, so no block rule became a warning.

## Decided by the market agent, waiting for Alex (prudent; change only with his yes)
| id | principle | prudent verdict now | choices |
|---|---|---|---|
| N1 | The 100 mm between the device depth and the OUTSIDE depth of the cabinet (rails, door, cables). No source gives a number («Although there is no standard for the depth of equipment», Wikipedia «19-inch rack») | under 100 mm to spare = **Atenție**, never a block; more depth than the cabinet = **Nu se potrivește** | (a) keep 100 mm, (b) another margin, (c) always **Atenție** when only the outside depth is known |
| N2 | A plug page that LISTS categories («Categorie: Cat5e, Cat6, Cat6A, Cat7», «pentru cabluri cat6/6a/7») | **Nu știm** for the category (the list is never read as the plug's category) | (a) keep unknown, (b) read the highest listed value as the category, (c) a list port with a `list` rule (the buyer's category in the list = fits) |
| N3 | A cable conductor given only in mm: read as AWG only at the nominal table values (0,644 / 0,573 / 0,511 / 0,405 mm and their 2-decimal forms); «0,50 mm», «0,52 mm» stay unknown | unknown | (a) keep, (b) nearest AWG within ±0,01 mm |
| N4 | A «Schuko» plug written with no CEE number (most Romanian pages): the buyer slot `cord_plug` needs CEE 7/4 or CEE 7/7; a French-socket PDU is out of the enum, so it is **Nu știm**, never a block | unknown on French outlets | (a) keep, (b) treat «Schuko» as CEE 7/7 (most plugs sold today are hybrid) |
| N5 | A plug with no conductor kind on the page is **Nu știm** for a buyer who gave his conductor (a main slot), even when the category and the shield fit | unknown | (a) keep, (b) make `conductor` optional (a fitting category lifts it) |
| N6 | Which products a buyer of one kind sees. A PDU buyer (he gives the number of devices to power, `devices_count`) looks for a PDU. A device buyer «(caut un rack)» looks for a rack, but a shelf carries his device too | **Decided by the lead (2026-12-12): option (b).** PDU buyer: a rack part that is no PDU gets no verdict («Nu știm: nimic ... nu se leagă», as a rack or a cable); the rack-part checks (`dev_u_fit`, `dev_width`, `dev_depth`, `dev_u_unknown`, `dev_rack_depth_list`, `dev_depth_unknown`) no longer apply to him (gate `devices_count` empty); each has a PDU twin (`<id>_pdu`, roles `pdu` only) that judges a PDU for every buyer as before; rule `pdu_wanted` (a block resting on the role, not on a page value) is gone. Device buyer: shelves stay, judged by load (`rack_load`, safety); a shelf with no depth of its own on the page is **Nu știm** (`shelf_depth_unknown`); a shelf's list of rack depths is about the rack, not the device | (a) the old block (`pdu_wanted`), (b) chosen, (c) device buyer: racks only |

## Open principles (Alex decides)
N1-N5 above (N6 decided by the lead, 2026-12-12).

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

## Review round 2 fixes (twins round, 2026-12-11)
A rule that can block and acts only when the product has the value gives «Se potrivește» to a product with the value missing. Every such rule now has a companion that writes «Nu știm» when the buyer gave his value and the page gives none (checked for every pack by `tests/packs/test_unknown_twins.py`).
- `cat_unknown` (companion of `cat_required`): the buyer demands a category, the page gives none or two different ones («Tip cablare: CAT6A» and «Categorie: CAT 6»).
- `awg_unknown` (companion of `awg_range` and `awg_one`): the buyer gave the AWG of his cable, the plug, keystone or panel page gives no AWG.
- `cable_awg_unknown` (companion of `cable_awg_thick` and `cable_awg_mm_thick`): the buyer gave the AWG range of his plugs, the cable page gives no AWG and no conductor diameter of the ASTM table.
- `pdu_count_unknown` (companion of `pdu_count`): no outlet count on the page.
- `rack_load_unknown` now covers `rack_shelf` too (`rack_load` judges shelves).
- conductor: «cupru masiv» is solid; a conductor word followed by a pair count («LITAT 2 X 0.75», the power pair of a combined cable) is never the data conductor.
- roles: furniture, garden and pet items (feet, wheels, chairs, tables) are no rack accessories (uncertain); hubcaps go to `wheel_cover`, smart thermostats and locks to `smart_home_device`, gate rack-and-pinion parts to `gate_automation`; an alarm-panel cabinet (DSC, PowerSeries, EN 50131) goes to `alarm_device`; a bathroom, kitchen or wooden cabinet is no rack.
- Open (generic code, not a pack change): «compatibil cu fire de 23 până la 26 AWG» in a description is not read, because the usage-sentence scope (`portmatch/text/mention_scope.py`, «compatibil cu») gives the clause to another product. For an accepted-range port the clause is the product's own value. The page-read AI job asks only the port `awg` (a number), never the range entry. Such a keystone now gives «Nu știm» (`awg_unknown`).

## Review round 3 fixes (2026-12-12)
- `cat_sys_unknown` (companion of `cat_system`): the buyer gave the category of his system (no demanded category) and the page gives none, or two different ones: **Nu știm**, never «Se potrivește» («Patchcord UTP, material CCA» against a Cat6 UTP buyer). `cat_system` only warns, so before this the missing category was silent.
- `shield_unknown` (companion of `shield`): the buyer's system is shielded and the page names no shield: **Nu știm**. For a UTP buyer a missing shield gives no part on purpose: every shield value fits a UTP system (the shield table), so «Nu știm» would hide a true fit.
- `pdu_wanted` (decision N6): removed in review round 4 (N6 option b, see the table above).
- AWG range: «compatibil cu fire de 23 până la 26 AWG» is read as the part's own accepted range (attr_synonyms `awg_range`, last regex). The generic description scope gives a clause after «compatibil cu» to another product; here the wires are what the keystone takes, so a zero-width regex from the sentence start makes the sentence the product's own, and the first range regex reads the value and its quote. No engine or extract code changed. The keystone no longer gets the wrong «pagina nu scrie» message.
- Roles (vetoes, first match per role; catalogue roles `furniture`, `electric_wire`, `extension_lead` added to knowledge/roles.json):
  home shelves with no rack, 19″, U or tray word -> `furniture`; trailer socket -> `car_part`; car navigation frame -> `car_part`; milking-machine sleeve -> uncertain;
  building wire (MYF, FY, MYYUP, NYM, CYY) -> `electric_wire` (from network_cable and power_cord); household extension leads (no rack, PDU, UPS, IEC or C13/C14 word) -> `extension_lead`;
  Wi-Fi smart power strips -> `smart_home_device`; light-switch frames -> `smart_home_device`; intercom mounting frames -> `intercom`;
  a cabinet with three dimensions, the last under 100 mm, and no rack word («Cabinet metalic 288 x 298 x 78 mm») -> `enclosure` (no 19″ device fits under 100 mm);
  a network cable with a short length in the title (0,3-19 m, not a roll) -> `patch_cord`; a combined data + power cable («Cat5e+2×0.75») stays `network_cable` (it has a category, a shield and a conductor; the power pair is no IEC cord); a twin coax + power cable -> `coax_cable`.

## Review round 4 fixes (2026-12-12)
- N6 option (b): see the table. A PDU buyer no longer gets 848 role blocks; a switch, a shelf or a blank panel has no verdict for him, as a rack or a cable.
- `shelf_depth_unknown` (decision N6, device buyer): the buyer gave the depth of his device and the shelf page gives no depth of its own: **Nu știm**, never «Se potrivește» by load only. With a shelf depth on the page there is still no depth check (no source says how far a device may stand over a shelf).
- `cat5`: a category value of its own (plain «CAT5» cords); it ranks below Cat5e, so a Cat5 cord warns a Cat5e or Cat6 buyer (`cat_system`) and blocks a buyer who demands Cat5e+ (`cat_required`). Source in attr_synonyms `category` note.
- Roles (vetoes): a coax crimp sleeve («Manson sertizabil ... CAP SYSTEM», «coaxial») -> `connector_adapter` (it fitted a Cat6 UTP buyer as a plug boot: the one false fit of round 4); a coax F connector («Mufa F compresie RG6») -> `connector_adapter`; a PC fan («... 1400RPM», «Spacer») -> `pc_part`; a rail with no rack word (a lighting mounting rail, a 2 m DIN rail) -> uncertain; a frame for rack equipment («Rama ... Rack 1U») -> `rack_accessory`, no faceplate.
- `rounds.json` stays with 0 rounds: the held-out rounds are measured by `measure.check` per shop (n02, n05); no market round was run.

## Review round 5 fixes (2026-12-31)
| What | Why | Basis |
|---|---|---|
| A page sentence that names the product itself («XX este o mufă Keystone Cat6A») is read as its category (`category.list_cue`). A title with another category is a conflict: unknown. | A Cat6 title against a Cat6A page blocked a Cat6A buyer. | Never invent a value. |
| Shelf: «Adâncime utilă: N mm» is the shelf depth. Not read when the same text also gives «adâncime de gabarit:». | The page states the depth. | Page value. |
| Shelf: a device deeper than the shelf is «Nu știm» (`shelf_depth_unknown`). | Without this, a read shelf depth gave «Se potrivește» for a deeper device. | No source for the overhang. |
| Rack title «nU W×D», W 520-599, is read. «nU W×D×H» only for 15U+, D 300-699, H 700+. Else unknown. | Only there is the order certain. | Lead decision. |
| Switch depth = D of «L × H × D» (never of the package). Organizer depth from «N mm x standard 19" x standard nU (adâncime ...)». Cable diameter «OD4.0mm». AWG «23AWG, 24AWG» and «23 AWG până la 22 AWG» after «compatibil cu / potrivit pentru cabluri». | Values on the page were unread. | Page value. |
| A shelf rating below the weight of ALL the buyer's equipment is «Nu știm», not a block (`rack_load_shelf`; `rack_load` is for racks only). | One shelf does not carry all the equipment. | Lead decision. |
| A CCA cable warns a Cat5e / Cat6 / Cat6A buyer (`cca_cable`), never a block. «Cca» as a fire class is not read. | A CCA cable does not comply with the cabling standards. | Practice; Fluke Networks quote `fluke_cca`. |
