# Market terms: racks, network cabling and rack power (give them to EVERY checker and tester UP FRONT; class A6, L135)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written from shop-a.example.test product pages (LanKATT; read 2026-12-02, GET only) and public reference pages (Wikipedia «19-inch rack»,
«Category 6 cable», «American wire gauge», «IEC 60320», «Schuko», «Low smoke zero halogen»). More Romanian shops follow.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| lățimea de montare (19″ / 10″) | the panel width class of a rack and of what goes in it (EIA-310 / IEC 60297: 19″ = 482,6 mm) | title «Dulap rack 19″», «Patch Panel 19″»; spec «Flanșe de montaj: 19″» |
| unități (U) | the height in rack units; 1U = 44,45 mm. A cabinet has N units, a device takes N units | «42U», «Număr unități: 9U», «Ocupă 1U» |
| adâncime | the depth in mm. For a CABINET the page gives the outside depth; the usable depth between the rails is smaller and rarely written | shop-a «Dimensiuni exterioare (l × a): 600 × 800 mm» (lățime × adâncime: 800 is the depth), «adâncime de 80 cm» |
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
| «600×800», «600 × 450» in a cabinet title | width × depth in mm on shop-a (its spec row says «(l × a)») | not the height; other shops may write other orders: the title figure is never read as a depth, only the spec row and «adâncime» |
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

## Roles the pack gives (so a checker names the same thing)
Racks and rack devices: `rack`, `rack_shelf`, `patch_panel`, `pdu`, `cable_manager`, `rack_accessory`.
Cabling: `network_cable` (bulk), `patch_cord`, `rj45_plug`, `plug_boot`, `keystone`, `coupler`, `faceplate`.
Power: `power_cord`. No fit rule: `tool`, `telephone_part`, `faceplate`.

Market principles: `knowledge/network/decisions.md`.
