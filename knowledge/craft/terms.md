# Market terms: beads and jewelry findings (give them to EVERY checker and tester UP FRONT; class A6, L135)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Rewritten on 2026-12-11 (review craft round 1). Sources: the maker pages in `evidence/craft.json` (MIYUKI, Soft Flex Company, Craft Yarn
Council) and the built data of the 36 built craft shops. The column «seen in» counts the shops (newest build of each, via
`portmatch.build.cache`) whose titles, categories, spec lines or descriptions name the term or one of its variants (diacritics folded,
whole words; counted 2026-12-11). A term seen in fewer than 2 shops would still be a guess.

## What the buyer fits together (the ports)
- `hole_mm` (gaură, orificiu): the diameter of the hole of a bead, pendant, connector or bead cap, in mm. In the title «gaură 2 mm», «g: 1 mm»,
  in a spec line «Orificii: 0.8 mm». Many shops do not write it at all: then «nu știm».
- `hole_range`: a written range of holes («gaură 0,8-1 mm», «Orificii: 1.2~1.5mm»): principle M2.
- `hole_slot`: an oval or slot hole «AxB mm» under a hole key («Orificii: 10.5x4mm»): the smaller side is the hole a round cord passes (S1).
- `thickness_mm`, `diameter_mm`, `headpin_d`, `ring_wire_mm` (grosime, diametru): the diameter of what goes THROUGH a hole, in mm
  («grosime 0.8mm», «0,38 mm», «Ø0,45 mm», «2 mm x 10 m» = thickness x roll length).
- `inner_diameter_mm` (diametru interior): the inside of a crimp tube, a cord end or a jump ring.
- `attach_id_mm` (ochi, «dimensiune ochiuri»): the eye of a clasp.
- `rec_needle`, `rec_hook` (andrele, croșetă): the needle or hook sizes a yarn label recommends (Craft Yarn Council: guidelines only).

The one physical rule: a thing thicker than the hole does not pass. Everything else (how much clearance is comfortable) is practice.

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| mărgele | role bead | - | mărgea, mărgeluțe, margele | 32 |
| gaură | hole_mm | mm | gaura, găuri, g: 1 mm | 26 |
| orificiu | hole_mm | mm | orificii, orif., Orificii (spec) | 18 |
| orificiu «AxB mm» | hole_slot | mm | Orificii: 6x3mm, 10.5x4mm (oval / slot) | 4 |
| gaură «A-B mm» / «A~B mm» | hole_range | mm | gaura 0,8-1 mm, orificiu 1~2,5 mm | 6 |
| diametru interior | inner_diameter_mm | mm | interior, diametrul interior | 31 |
| grosime | thickness_mm / diameter_mm / ring_wire_mm | mm | gros, groasă, grosimea | 34 |
| diametru | thickness_mm / diameter_mm | mm | diam., Ø, diametrul | 34 |
| șnur | role cord / thickness_mm | mm | șnururi, snur | 32 |
| șnur cerat | role cord | mm | snur cerat, ață cerată | 7 |
| ață | role cord | mm | ata, ațe, fir de ață | 23 |
| gută | role cord (nylon, not elastic) | mm | guta, fir de gută | 9 |
| piele | role cord | mm | șnur de piele, piele ecologică | 28 |
| șnur plat | role flat_cord (no diameter) | mm | plat, lățime, bandă | 32 |
| elastic | role elastic_cord / diameter_mm | mm | elastică, fir elastic, gută elastică | 32 |
| siliconic | role elastic_cord or beading_wire | mm | șnur siliconic, sârmă siliconată | 26 |
| sârmă | role beading_wire / diameter_mm | mm | sarma, sârmă de bijuterii | 25 |
| cablu | role beading_wire | mm | cablu de oțel, fir cablu | 9 |
| sârmă cu memorie | role beading_wire (coil, not thickness) | mm | memory wire, «115 x 0,6 mm» | 13 |
| ac cu cap | role headpin / headpin_d | mm | ace cu cap plat, ac cu bilă, headpin | 7 |
| ac cu buclă | role headpin (eye pin) | mm | ace cu ochi, ace cu anou, eyepin | 7 |
| zale | role jump_ring / ring_wire_mm | mm | za, zală, anouri | 15 |
| inel de legătură | role jump_ring | mm | inele deschise, inel dublu | 3 |
| crimp | role crimp_end / inner_diameter_mm | mm | crimpuri, crimp tub, mărgele crimp | 10 |
| capăt de șnur | role cord_end / inner_diameter_mm | mm | capete snur, terminații, capăt de lipit | 10 |
| închizătoare | role jewelry_clasp / attach_id_mm | mm | inchizatori, închizătoare magnetică | 19 |
| carabină | role jewelry_clasp | mm | carabine, lobster | 17 |
| ochi | attach_id_mm (the eye of a clasp) | mm | ochiuri, ochiul | 25 |
| tortițe | role earring_hook | - | tortite cercei, cârlige de cercei | 12 |
| agățătoare | role finding (bail) | - | agatatori, agățătoare pandantiv | 21 |
| pandantiv | role pendant | - | pandantive, pandant | 14 |
| charm | role pendant | - | charmuri, talisman | 15 |
| conector | role connector | - | link, element de legătură | 14 |
| distanțier | role bead (spacer) | - | distanțiere, mărgele distanțiere | 13 |
| capace de mărgele | role bead_cap | - | capacele, calote | 26 |
| rocaille | role seed_bead | - | rocaille, mărgele de nisip, seed beads | 11 |
| Miyuki / Toho | role seed_bead (maker name) | - | Miyuki Delica, Toho round | 7 |
| 11/0 | seed bead size (not mm, not the hole) | - | 8/0, 15/0, 6/0 | 10 |
| perle | role bead | - | perlă, perle de sticlă, perle de cultură | 28 |
| cristale | role bead | - | cristal, biconice | 22 |
| rondele | role bead | - | rondelă, rondele fațetate | 12 |
| șirag | role bead (a strand sold together) | - | sir, șiraguri | 19 |
| pietre semiprețioase | role gemstone_bead | - | semipretioase, pietre naturale | 11 |
| semigăurite | veto of hole_mm (half-drilled: no through hole) | - | semigaurit, găurite pe jumătate | 4 |
| fără gaură | no_through_hole | - | nu are gaură, fără orificiu | 13 |
| cabochon | role jewelry_blank (no hole) | - | cabochoane, caboșon | 14 |
| bază | role jewelry_blank | - | bază inel, bază cercei, bază broșă | 14 |
| lanț | role chain | - | lanț la metru, lănțișor | 28 |
| andrele | rec_needle / needle_mm | mm | andrea, andrele recomandate | 11 |
| croșetă | rec_hook / hook_mm | mm | croseta, croșete | 20 |
| ghem | role knitting_yarn | g, m | gheme, fir de tricotat | 18 |
| aprox. | a qualifier, kept with the value | - | aproximativ, cca., ~ | 33 |
| buc | pack count (never a size) | pcs | bucăți, buc. | 33 |
| oțel inoxidabil | material (no fit value) | - | inox, 304, 316L | 19 |
| argint 925 | material (no fit value) | - | argint, 925 | 10 |
| placat | plating (no fit value) | - | placat cu aur, placat IP | 14 |
| opritor | role finding (earring stopper) | - | opritori, dop cercei | 5 |
| ac de înșirat | role beading_needle (a tool) | - | ace de însirat, ac flexibil | 6 |

## What the words mean here (and what they are not)
- **MĂRGELE (mărgea, bile, șirag, perle, cristale, biconice, rondele, pietre semiprețioase)**: a bead: it has a HOLE through it and is strung on a cord or wire. «Șirag» = a strand of beads sold together. Not: «perle» are glass or imitation pearls unless the page says «de cultură»
- **PERLE CU UN ORIFICIU (prevăzute cu un orificiu; Swarovski / Ideal / Preciosa 5816, 5818)**: a HALF-DRILLED pearl: one blind hole, glued on a pin or a cup; no cord or wire passes through it (a cord = «Nu se potrivește»). «Perle cu orificiu mare» and «fără orificiu» are other types. Not: maker type 5818 «round half-drilled pearl»: shop-o.example.test and shop-r.example.test product pages (searched 2026-11-30); added by the market agent in round 3 (21m, class N23m)
- **The size of a bead: «8 mm», «8x6 mm», «19,5x8,5x4,5 mm»**: the OUTSIDE of the bead. Not: never the hole. The hole is only the number next to «gaură / orificiu»
- **MĂRGELE DE NISIP, rocaille, seed beads; «Toho rotunde 11/0», «Miyuki delica 11/0», «15/0», «8/0», «6/0»**: small glass beads. «11/0» is a NOMINAL size (aught): a bigger number = a smaller bead. Makers differ (retailers give Miyuki round 11/0 about 2 mm with a 0,8 mm hole, Toho 11/0 about 2,2 mm with 0,7 mm). Not: «11/0» is not millimetres and does not state the hole. Without a hole on the page the answer is «nu știm» (open principle M1)
- **«Mărime: 1~3 mm», «4~5 mm», «10~13 mm» (a spec row on shop-d.example.test)**: a FILTER BUCKET of the shop (the size class of the product). Not: not the hole, not the thickness, not the exact size. Never read it as a port value
- **PANDANTIV, CHARM, talisman, clopoțel, bănuț**: a part that HANGS: it has a loop or a hole at the top. «orificiu 2 mm» on a pendant is that hanging hole; a cord or a ring goes through it. Not: not a bead (no hole through the middle)
- **LINK, CONECTOR, «element de legătură», «element conector»**: a part with a loop or hole at BOTH ends, placed between two parts. Not: not a pendant; not a clasp
- **DISTANȚIER, «mărgele distanțiere», șaibă, rondele**: a spacer BEAD (small, with a hole), strung between beads. Not: not a wheel spacer; it is a bead
- **CAPAC / CAPACEL / CALOTĂ de mărgele**: a bead cap: a small cup with a hole that sits on the end of a bead. Not: «capete de șnur / terminații» are cord ends, another part
- **ȘNUR, AȚĂ, GUTĂ, SFOARĂ, cordon, «fir de mătase», «șnur cerat», «șnur cu nylon»**: a cord or thread the beads are strung on. «Gută» = nylon monofilament (not elastic unless the page says «elastică»). Not: «fire de tricotat» (yarn) is another market
- **ȘNUR PLAT, «elastic plat», «lățime 3mm», «4x1 mm», suede, bandă, panglică**: a FLAT cord: it has a width and a thickness. One number is not a diameter (open principle M3: «nu știm» against a round hole). Not: not a round cord
- **ELASTIC, «șnur elastic», «șnur siliconic», «gută elastică»**: an elastic cord for bracelets with no clasp. A «șnur siliconic 2 mm, orificiu 0,5 mm» is a hollow tube: 2 mm outside, 0,5 mm its own hole
- **SÂRMĂ (de bijuterii, siliconată, «cablu de oțel», «fir cablu»)**: wire: beading wire (flexible, coated steel cable) or craft wire (copper, aluminium). «Sârmă cu memorie 115 x 0,6 mm» = memory wire: 115 mm is the COIL diameter, 0,6 mm is the wire. Not: the coil diameter is not the thickness
- **«French wire», «protecție sârmă», «acoperitor de crimp»**: small parts that hide or protect the wire end or a crimp. Not: not a wire to string beads on; not a crimp
- **AC CU CAP, «ac cu bilă», «ac cu buclă / ochi / anou», «ace conector», headpin, eyepin**: a short pin a bead is threaded on to make a drop. «0,6 x 50 mm» = 0,6 mm thick, 50 mm long. Not: not a sewing needle
- **AC DE ÎNȘIRAT, «ac răsucit», «ac flexibil»**: a beading NEEDLE (a tool), very thin, for seed beads. Not: not a headpin
- **INEL / ZA de legătură, «inel deschis», «inel dublu», anou**: a jump ring: a small wire ring that joins two parts. Not: «Inel» in a bead category (shop-b.example.test: «Inel metalic mărgele 9x2 mm gaură 3 mm», «Inele din lemn 50 mm») is a ring-shaped BEAD or a macramé ring; «bază de inel», «inel reglabil» is a finger ring or its blank
- **CRIMP, «mărgele de gripare / de strivit», «tub de gripare»**: a soft metal bead or tube pressed on the wire to hold it. Chart rule (Fire Mountain Gems): inside diameter at least 2x / 4x / 6x the wire for 1 / 2 / 3 strands (practice, a warning). Not: «acoperitor de crimp» is a cover, not a crimp
- **CAPĂT DE ȘNUR, terminație, clemă de panglică**: a cord end: the cord goes INSIDE it (glued or pressed); its inside diameter must take the cord. Not: not a bead cap
- **ÎNCHIZĂTOARE, carabină, toggle, «închizătoare magnetică»**: a clasp
- **TORTIȚE (de cercei), «cârlige de cercei», leverback; TIJĂ / șurub de cercei; OPRITOR (dop)**: earring findings: hook, post, and the stopper that goes on the post. Not: «cercei» alone at the start of a title = finished earrings
- **BAZĂ (de inel, de broșă, de cercei, cabochon), montură, CABOCHON, rivoli, chaton**: a blank and the flat-backed stone glued on it. A cabochon has NO hole; «platou 12 mm» = the pad the stone sits on. Not: a cabochon is not a bead
- **LANȚ (la metru, «cu zale sudate»), prelungitor**: chain sold by length; «12x4x1mm» = the size of one link. Not: «colier», «lănțișor» at the start of a title = a finished necklace
- **AGĂȚĂTOARE (de pandantiv), «șurub pandantiv»**: a bail or screw eye that turns a bead or stone into a pendant. Not: not a pendant
- **«(5g)», «(10buc)», «(șirag)», «50 g (~200 buc.)», «(78m)»**: how much is in one pack. Not: never a size
- **«Cod culoare: DB0851», «TR-11-939F»**: the maker's colour code (Miyuki Delica DB, Toho TR-size-colour). Not: not a fit value
- **CCB, «placat IP», «oțel inoxidabil 304 / 316», «argint 925»**: material and plating words (CCB = metal-plated plastic). Not: not a fit value

## Roles the pack gives (so a checker names the same thing)
Beads: `bead`, `seed_bead`. Parts with a hole: `pendant`, `connector`, `bead_cap`. What goes through: `cord`, `flat_cord`, `elastic_cord`,
`beading_wire`, `headpin`. Findings: `jump_ring`, `crimp_end`, `cord_end`, `jewelry_clasp`, `earring_hook`, `stud_earring_post`, `chain`,
`finding` (stoppers, bails, covers), `jewelry_blank` (bases, cabochons). General roles with no fit rule: `tool`, `beading_needle`, `packaging`,
`finished_jewelry`, `trim` (ribbon, felt), `craft_shape` (shapes with no hole), `knitting_yarn`, `button`.

Market principles: `knowledge/craft/decisions.md` (M1-M5 decided by Alex on 2026-11-29; M6 closed on 2026-12-11; S1 for the oval hole).
