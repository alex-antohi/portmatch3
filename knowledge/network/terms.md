# Market terms: racks, network cabling and rack power (give them to EVERY checker and tester UP FRONT; class A6, L135)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written from the product pages of the built network shops (n02, n04-n07, n11, n13, n16, n17; GET only) and public reference pages
(Wikipedia «19-inch rack», «Category 6 cable», «American wire gauge», «IEC 60320», «Schuko», «Low smoke zero halogen»; maker sheets in `evidence/network.json`).

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| lățimea de montare (19″ / 10″) | the panel width class of a rack and of what goes in it (EIA-310 / IEC 60297: 19″ = 482,6 mm) | title «Dulap rack 19″», «Patch Panel 19″»; spec «Flanșe de montaj: 19″» |
| unități (U) | the height in rack units; 1U = 44,45 mm. A cabinet has N units, a device takes N units | «42U», «Număr unități: 9U», «Ocupă 1U» |
| adâncime | the depth in mm. For a CABINET the page gives the outside depth; the usable depth between the rails is smaller and rarely written | «Dimensiuni exterioare (l × a): 600 × 800 mm» (lățime × adâncime: 800 is the depth), «adâncime de 80 cm» |
| sarcina admisă | the load the maker rates for a cabinet or a shelf | «Sarcină statică 850 kg», «Încărcare admisă 75 kg (uniform distribuită)» |
| categoria | the performance class of a cable part (TIA-568 / ISO 11801): Cat5e (100 MHz), Cat6 (250 MHz), Cat6A (500 MHz) ... | «cat5e», «cat. 5e», «Categorie: Cat6A» |
| ecranare | shielded or not | «UTP / neecranat» vs «FTP / STP / S-FTP / ecranat» |
| fir solid / litat | the conductor: one solid wire, or many thin strands («litat», «multifilar») | «fir solid 0.51mm», «Fir: Solid», «Cupru 100% litat» |
| AWG | the conductor size. A SMALLER number is a THICKER wire: 22 AWG 0,644 mm, 23 AWG 0,573 mm, 24 AWG 0,511 mm, 26 AWG 0,405 mm | «23AWG», «Fire solide de 22AWG până la 26AWG», or only a diameter «0,51 mm» |
| prize / ștecher (IEC 60320, CEE 7) | the outlets of a PDU and the plug of a cord. A C14 plug goes into a C13 outlet; a C20 plug into a C19 outlet; a Schuko plug into a Schuko socket | «9 prize SCHUKO», «Tip conector PDU: Schuko», «Cablu alimentare Schuko - C13» |

The physical rules: a device needs as many free units as it has; it cannot be deeper than the cabinet; a 19″ part does not mount in a 10″ rack;
a conductor thicker than the contact range does not enter; a jacket thicker than the plug opening does not enter; a plug fits only its outlet type.
The category rule is a standard: the channel works at the category of its weakest part (a warning), unless the case DEMANDS a category (then a lower part does not fit).

## Terms
| term on Romanian shops | what it is here | not |
|---|---|---|
| DULAP RACK, CABINET RACK, «rack de perete», «rack de podea (free standing)» | a cabinet for 19″ (or 10″) equipment. «Montaj: Perete» = wall cabinet, «Montaj: Pardoseală» = floor cabinet. «Echipat» = with fans, shelves or a PDU inside; «dezasamblat» = delivered flat | a «rack» in a title of a PDU, shelf or panel says where it MOUNTS, it is not a cabinet |
| «600×800», «600 × 450» in a cabinet title | width × depth in mm on one shop (its spec row says «(l × a)») | not the height; other shops may write other orders: the title figure is never read as a depth, only the spec row and «adâncime» |
| UNITĂȚI / U, «42U», «1U», «0U» | rack units (1U = 44,45 mm, 1,75 in). «0U» = a vertical part on the side (vertical PDU): it takes no front units | «U/UTP» is a shield code, not a unit |
| ADÂNCIME, «adâncime exterioară», «adâncime utilă» | depth. Outside depth = the box; usable depth = between the front and rear rails (smaller) | «Dimensiuni (L × Î × A, mm): 482 × 43 × 48» = length × height × depth of a DEVICE (48 mm deep); on a cable roll it is the package |
| RAFT, POLIȚĂ, TAVĂ (rack) | a shelf that mounts in the rack; it has U, depth and a rated load | |
| PDU, «prelungitor rackabil», «bară alimentare» | a power strip for a rack: outlets (Schuko, C13, C19), a plug, a width (19″ / 10″) and units (1U) | «Conector cablu: Schuko» is the PDU's own PLUG, not its outlets; «Tip conector PDU», «Prize: 9 x schuko» are the outlets |
| PRIZĂ SCHUKO (CEE 7/3), ȘTECHER SCHUKO (CEE 7/4), hibrid CEE 7/7, Europlug CEE 7/16, priză franceză (CEE 7/5) | the European sockets and plugs. A CEE 7/7 plug fits Schuko and French sockets; a CEE 7/4 plug only Schuko; a Europlug (2 pins, no earth) fits both | |
| IEC C13 / C14, C19 / C20 | IEC 60320 couplers: C13 = the female connector on a cord (10 A), C14 = the male inlet or plug; C19 / C20 = the 16 A pair. The inlet sheet is the connector sheet + 1 | a C14 plug does not go into a C19 outlet, a C20 plug does not go into a C13 outlet |
| CABLU UTP / FTP / STP / S-FTP «la rolă», «rolă 305m», «cablare structurată» | bulk installation cable, usually SOLID conductor | «patch cord» is a ready cable with plugs, usually stranded |
| PATCH CORD, «cablu patch», «mufă turnată (molded)» | a short cable with an RJ45 plug at both ends | not bulk cable |
| MUFĂ RJ45, «conector RJ45», «8P8C», «pass through», «autosertizare» | the plug crimped on a cable. «Pass through» = the wires go out through the front before cutting. «Autosertizare» (tool-less) = closes without a crimper | «mufă» in another market (irrigation) is a pipe coupling; here it is always the network plug |
| «pentru cabluri cat6/6a/7», «compatibilitate și cu cablu cat5e», «Categorie: Cat5e, Cat6, Cat6A, Cat7» | a LIST of cable categories a plug accepts | not the category of the plug: never read as its category (decision N2, open) |
| «fire groase 23AWG» | the plug takes the thicker 23 AWG conductors of Cat6 / Cat6A cable | |
| «Fire de 23AWG sau 24AWG, solide ori litate» | the plug takes both conductor kinds and the range 23-24 AWG | |
| KEYSTONE (jack, modul), «toolless», «snap in», «full shield» | a female RJ45 module that snaps into a panel or a wall plate; the cable is punched or pressed into its contacts (IDC), usually solid conductor only | «cuplă keystone mamă-mamă» is a COUPLER (two sockets), not a jack with contacts |
| CUPLĂ RJ45-RJ45, «mamă - mamă», «mufă prelungire» | a coupler that joins two patch cords | not a plug |
| PATCH PANEL, «24port», «48port», «modular (echipat)» | a 19″ panel with RJ45 ports; the installation cable is punched on the back | a «patch panel modular gol» has empty slots for keystones |
| ORGANIZATOR / PANOU DE GHIDARE cabluri | a rack panel with rings for cables (U, width) | |
| MANȘON (boot) pentru mufă | the rubber sleeve over a plug; it has a largest cable diameter | |
| CLEȘTE DE SERTIZAT, «RJ45 / RJ11 / RJ12 / RJ9», TESTER, «punch down» | tools | «RJ11 / RJ12» in a tool title does not make it a telephone part |
| LSZH (LS0H), «fără halogen», PVC | the jacket material. LSZH emits little smoke and no halogen in a fire; some buildings demand it | |
| «0.51mm», «0,51 mm» next to «fir» / «cupru» | the copper conductor diameter (24 AWG nominal 0,511 mm) | «izolație Ø 0,88 mm» is the insulation, not the conductor |
| «CCA», «cupru 100%» | copper-clad aluminium vs pure copper conductor | not a fit value in this pack |
| «cat3», RJ11, «cablu telefonic» | telephone parts (role telephone_part, no fit rule) | |


## Terms seen in the shops (counted 2026-12-11)
Counted on the newest cached build of each network shop (`portmatch.build.cache`, canonical rows: title, categories, sheet, description; words folded to
lower case without diacritics). «seen in» = shops where the term is written, with the number of products. 9 shops; every term is seen in 2 or more.

| term | port | unit | variants as shops write them | seen in (shops: products) |
|---|---|---|---|---|
| dulap rack | role rack | - | dulap rack, cabinet rack | 5 shops (n02: 133, n04: 106, n05: 19, n16: 4, n17: 3) |
| rack de perete | rack_mount | - | montaj pe perete, de perete, wall mount | 9 shops (n02: 52, n04: 67, n05: 67, n06: 55, n07: 19, n11: 10, n13: 10, n16: 11, n17: 24) |
| rack de podea / stand alone | rack_mount | - | de podea, pardoseala, free standing, stand alone | 8 shops (n02: 51, n04: 125, n05: 1, n06: 13, n07: 4, n11: 13, n16: 1, n17: 2) |
| 19″ / 19 inch | mount_width_in | in | 19", 19″, 19”, 19 inch, 19 inchi | 8 shops (n02: 59, n04: 318, n05: 36, n06: 15, n07: 1, n11: 7, n16: 1, n17: 9) |
| 10″ | mount_width_in | in | 10", 10″, 10 inch | 5 shops (n02: 1, n05: 14, n06: 8, n11: 2, n16: 1) |
| 482,6 mm | mount_width_in | mm | 482.6 mm, 482,6 mm, 483 mm | 2 shops (n05: 1, n17: 1) |
| U (unitate rack) | rack_height_u / height_u | U | 42U, 9U, 1U, 2U | 8 shops (n02: 155, n04: 260, n05: 107, n06: 91, n07: 4, n11: 11, n16: 15, n17: 35) |
| unități | rack_height_u | U | numar unitati, unitati rack | 9 shops (n02: 74, n04: 14, n05: 52, n06: 66, n07: 37, n11: 8, n13: 3, n16: 15, n17: 21) |
| adâncime | rack_depth_mm / device_depth_mm | mm | adancime, adâncime exterioară, adâncime utilă | 9 shops (n02: 111, n04: 193, n05: 32, n06: 13, n07: 4, n11: 3, n13: 2, n16: 5, n17: 4) |
| lățime | (dimension axis) | mm | latime, l × a | 9 shops (n02: 208, n04: 63, n05: 87, n06: 68, n07: 27, n11: 14, n13: 8, n16: 2, n17: 12) |
| înălțime | (dimension axis) | mm | inaltime | 8 shops (n02: 106, n04: 256, n05: 76, n06: 90, n07: 41, n13: 18, n16: 5, n17: 14) |
| dimensiuni | rack_depth_mm (with the axis names) | mm | dimensiuni exterioare, dimensiuni de gabarit | 9 shops (n02: 124, n04: 57, n05: 700, n06: 599, n07: 41, n11: 16, n13: 2, n16: 55, n17: 79) |
| raft rack / poliță | role rack_shelf | - | raft, polita, tava | 7 shops (n02: 119, n04: 20, n05: 7, n06: 6, n11: 3, n13: 9, n16: 6) |
| sarcină / încărcare | load_kg | kg | sarcina maxima, incarcare admisa, capacitate | 9 shops (n02: 130, n04: 201, n05: 104, n06: 112, n07: 19, n11: 12, n13: 5, n16: 9, n17: 13) |
| kg | load_kg | kg | 75 kg, 850 kg | 9 shops (n02: 171, n04: 268, n05: 215, n06: 301, n07: 164, n11: 24, n13: 11, n16: 80, n17: 48) |
| ventilator | (rack accessory) | - | ventilatoare, unitate de ventilatie | 9 shops (n02: 97, n04: 198, n05: 64, n06: 11, n07: 1, n11: 3, n13: 1, n16: 4, n17: 1) |
| ușă de sticlă | (rack feature) | - | usa sticla, usa metalica perforata | 9 shops (n02: 132, n04: 95, n05: 9, n06: 36, n07: 53, n11: 10, n13: 8, n16: 15, n17: 20) |
| PDU / prelungitor rack | role pdu | - | PDU, prelungitor, bara alimentare | 6 shops (n02: 12, n04: 14, n05: 9, n07: 2, n11: 3, n17: 1) |
| prize | outlets_count | buc | numar prize, 8 prize, 9 x schuko | 7 shops (n02: 78, n04: 18, n05: 21, n06: 10, n07: 3, n11: 4, n17: 5) |
| Schuko | outlet_type / cord_ends | - | schuko, CEE 7/4, CEE 7/7 | 7 shops (n02: 8, n04: 20, n05: 17, n06: 5, n11: 4, n16: 2, n17: 5) |
| C13 / C14 | outlet_type / cord_ends | - | C13, C14, IEC C13 | 7 shops (n02: 5, n04: 5, n05: 10, n06: 1, n11: 1, n16: 1, n17: 2) |
| C19 / C20 | outlet_type / cord_ends | - | C19, C20 | 2 shops (n04: 1, n17: 2) |
| cablu de alimentare | role power_cord | - | cablu alimentare, cablu de alimentare | 9 shops (n02: 1, n04: 30, n05: 19, n06: 19, n07: 15, n11: 3, n13: 1, n16: 3, n17: 5) |
| cablu UTP | shield / role network_cable | - | UTP, U/UTP | 9 shops (n02: 109, n04: 24, n05: 36, n06: 25, n07: 7, n11: 11, n13: 1, n16: 2, n17: 11) |
| FTP / STP / ecranat | shield | - | FTP, F/UTP, S/FTP, STP, ecranat | 9 shops (n02: 91, n04: 19, n05: 66, n06: 38, n07: 6, n11: 14, n13: 1, n16: 2, n17: 21) |
| neecranat | shield | - | neecranat, unshielded | 4 shops (n02: 10, n04: 1, n05: 9, n06: 1) |
| cat5e | category | - | cat5e, cat. 5e, categoria 5e | 8 shops (n02: 71, n04: 11, n05: 32, n06: 11, n07: 14, n11: 3, n13: 1, n17: 6) |
| cat6 | category | - | cat6, cat. 6, categoria 6 | 8 shops (n02: 90, n04: 33, n05: 36, n06: 8, n07: 5, n11: 3, n16: 2, n17: 8) |
| cat6A | category | - | cat6a, cat 6A | 7 shops (n02: 40, n04: 10, n05: 7, n06: 4, n11: 3, n16: 1, n17: 9) |
| cat7 / cat8 | category | - | cat7, cat 8 | 5 shops (n02: 20, n04: 7, n05: 9, n11: 1, n17: 2) |
| patch cord | role patch_cord | - | patch cord, cablu patch | 7 shops (n02: 95, n04: 35, n05: 44, n06: 1, n11: 8, n16: 1, n17: 7) |
| rolă / 305 m | role network_cable | m | rola 305m, cutie 305 m | 8 shops (n02: 44, n05: 2, n06: 23, n07: 14, n11: 10, n13: 4, n16: 1, n17: 4) |
| mufă RJ45 | role rj45_plug | - | mufa RJ45, conector RJ45, 8P8C | 6 shops (n02: 95, n04: 4, n05: 13, n06: 3, n07: 8, n11: 1) |
| RJ45 | (connector) | - | RJ-45, RJ45 | 8 shops (n02: 106, n04: 17, n05: 224, n06: 223, n07: 128, n11: 19, n16: 69, n17: 115) |
| keystone | role keystone | - | keystone jack, modul keystone | 6 shops (n02: 12, n04: 3, n05: 14, n06: 6, n16: 2, n17: 2) |
| patch panel | role patch_panel | - | patch panel 24 porturi | 7 shops (n02: 53, n04: 9, n05: 7, n06: 16, n11: 1, n16: 2, n17: 2) |
| porturi | (port count) | buc | 24 porturi, 48 port | 8 shops (n02: 26, n04: 14, n05: 464, n06: 252, n07: 21, n11: 47, n16: 85, n17: 86) |
| AWG | awg / awg_range | AWG | 23AWG, 24 AWG, AWG 26 | 7 shops (n02: 97, n04: 7, n05: 33, n06: 7, n07: 4, n11: 5, n17: 6) |
| fir solid / litat | conductor | - | solid, litat, multifilar, stranded | 9 shops (n02: 86, n04: 3, n05: 13, n06: 7, n07: 4, n11: 4, n13: 10, n16: 10, n17: 6) |
| cupru | (conductor metal) | - | cupru 100%, CU, CCA | 9 shops (n02: 142, n04: 58, n05: 44, n06: 31, n07: 4, n11: 17, n13: 1, n16: 1, n17: 23) |
| LSZH / LS0H | jacket | - | LSZH, LS0H, LSOH, fara halogen | 6 shops (n02: 16, n04: 7, n05: 13, n06: 12, n11: 3, n17: 16) |
| PVC | jacket | - | manta PVC | 7 shops (n02: 99, n05: 27, n06: 9, n07: 14, n11: 6, n13: 7, n17: 7) |
| diametru | outer_diameter_mm / max_cable_od_mm | mm | diametru exterior, Ø | 9 shops (n02: 65, n04: 5, n05: 164, n06: 46, n07: 90, n11: 8, n13: 7, n16: 8, n17: 40) |
| manta | jacket | - | manta, invelis | 6 shops (n02: 81, n05: 25, n06: 11, n11: 3, n13: 1, n17: 10) |
| sertizare / clește | role tool | - | clește de sertizat, sertizare, crimp | 7 shops (n02: 11, n04: 8, n05: 9, n06: 13, n07: 2, n11: 2, n17: 1) |
| tester | role tool | - | tester cablu | 5 shops (n02: 1, n05: 2, n06: 2, n11: 2, n13: 2) |
| organizator cabluri | role cable_manager | - | organizator, panou ghidare, management cabluri | 7 shops (n02: 7, n04: 4, n05: 4, n06: 1, n13: 1, n16: 1, n17: 1) |
| panou blank / oarbă | role rack_accessory | - | panou blank, masca oarba | 5 shops (n02: 9, n04: 2, n06: 5, n11: 1, n17: 1) |
| switch | role switch | - | switch, comutator | 8 shops (n02: 52, n04: 8, n05: 178, n06: 125, n07: 10, n11: 27, n16: 10, n17: 51) |
| rackabil / rack-mount | (mounts in a rack) | - | rackabil, rack mount, montabil in rack | 7 shops (n02: 2, n04: 12, n05: 40, n06: 8, n11: 6, n16: 1, n17: 7) |
| cuplă / mamă-mamă | role coupler | - | cupla RJ45, mama-mama | 5 shops (n02: 4, n05: 5, n06: 2, n07: 1, n13: 1) |
| priză de rețea / faceplate | role faceplate | - | priza de retea, priza RJ45 | 2 shops (n04: 7, n05: 2) |
| PoE | (no rule yet: known gap) | W | PoE, PoE+, 802.3af/at | 7 shops (n02: 4, n05: 389, n06: 185, n07: 106, n11: 70, n16: 15, n17: 93) |
| fibră optică | (no rule yet: known gap) | - | fibra optica, SFP, LC, SC | 7 shops (n05: 251, n06: 104, n07: 33, n11: 16, n13: 9, n16: 7, n17: 50) |

## Roles the pack gives (so a checker names the same thing)
Racks and rack devices: `rack`, `rack_shelf`, `patch_panel`, `pdu`, `cable_manager`, `rack_accessory`.
Cabling: `network_cable` (bulk), `patch_cord`, `rj45_plug`, `plug_boot`, `keystone`, `coupler`, `faceplate`.
Power: `power_cord`. No fit rule: `tool`, `telephone_part`, `faceplate`.

Market principles: `knowledge/network/decisions.md`.
