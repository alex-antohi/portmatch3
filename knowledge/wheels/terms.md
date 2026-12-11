# Market terms: wheel fixing (give them to EVERY checker and tester UP FRONT; class A6, L135)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the v1 file `terms_wheels.md`, the v1 valve note, and the words the v1 wheel rounds found on Romanian shop
pages (now the patterns of `pack/attr_synonyms/`, `pack/role_rules.json`, `pack/fact_cues.json`). Reference meanings: `decisions.md`
and `evidence/wheels.json`. Shops write with and without diacritics («piuliță» / «piulita»); the build reads both.

«seen in shops» = in how many of the 18 built shops of `wheels` (2026-12-11) the term or one of its variants is found in the title or a
spec line of a product with a wheels role (in scope, or `wheel_cover`); the «not a wheel part» row counts every product. Counted by a
script outside the repo over the saved builds. **†** = seen in fewer than 2 shops: the term stays as a pattern of the pack, but it is
not a measured shop term (most of them are written in descriptions, or by shops not built yet).

## What the buyer fits together (the ports)
| port | what it is | buyer slot |
|---|---|---|
| `thread_size` | the thread of a bolt, nut or stud: diameter x pitch in mm (M12x1.5, M14x1.25) or inch (1/2" UNF) | `thread_size` |
| `mounting_seat` | the shape of the head that sits on the wheel: cone 60°, sphere R12 / R13 / R14, flat | `mounting_seat` |
| `bolt_pattern` | number of bolts x bolt circle (PCD) in mm: 5x112 | `bolt_pattern` |
| `center_bore_mm` | the centre hole of a spacer or adapter (its car side), in mm | `hub_bore` (the car hub) |
| `inner_diameter_mm`, `outer_diameter_mm` | the two sides of a centring ring: inner = car hub, outer = rim bore | `hub_bore`, `center_bore_mm` (the rim) |
| `valve_hole` | the rim hole a valve is made for: 11.5 (passenger car), 16 (TR415), 9.7 (truck V3.20.x) | `valve_hole` |
| `fastener` (buyer) | the car hub has threaded holes (bolts) or studs (nuts) | `fastener` |

## Terms
| term on Romanian shops | port (role) | unit | variants as shops write them | seen in shops |
|---|---|---|---|---|
| PREZON, prezoane | role `wheel_bolt` (a bolt that screws into the hub; it has a seat and a thread) | buc | «prezon roată», «prezoane roți», «șurub de roată», «surub roata», «set 20 prezoane» | 10 |
| BOLȚ ROATĂ, bolțuri | role `wheel_stud` (a stud pressed into the hub; no seat; the wheel is held by nuts) | buc | «bolt roata», «bolturi butuc», «știft», «prezon cu caneluri» | 2 |
| PIULIȚĂ, piulițe | role `wheel_nut` (a nut on a stud; it has a seat and a thread) | buc | «piulita roata», «piulite janta», «piulițe aliaj» | 8 |
| DISTANȚIER, distanțiere | role `wheel_spacer` | buc | «distantiere roti», «set 2 distantiere 20mm», «spacer», «distanțier hubcentric» | 9 |
| FLANȘĂ, flanșe | role `wheel_spacer` (a spacer, not a pipe flange) | buc | «flanse distantiere», «flanșă roată» | 4 |
| ADAPTOR PCD † | role `wheel_adapter` (two sides: car pattern and wheel pattern) | buc | «adaptor pcd», «flanse adaptoare», «adaptoare prindere», «adaptor cerc» | 0 |
| «de la 5x100 la 5x112», «5x100-5x112», «5x112/5x130» † | `car_side_pattern` (the FIRST pattern is the car side) | enum | «de la 4x100 la 4x108», «4x98/4x100», «conversie 5x112-5x120» | 1 |
| DISTANȚIERE CONVERSIE with ONE pattern † | role `wheel_spacer` (a bolt-on spacer that turns bolts into studs) | buc | «distantiere conversie M14x1.5 5x112» | 0 |
| INEL DE CENTRARE, inele de centrare | role `wheel_centering_ring` | buc | «inele de ghidaj», «inel centrare», «set 4 inele centrare» | 7 |
| «72,6-57,1» on a ring | `outer_diameter_mm` - `inner_diameter_mm` (rim side first, hub side second) | mm | «72.6-57.1», «72,6/57,1», «73.1 - 60.1 mm» | 3 |
| DIAMETRU EXTERIOR † | `outer_diameter_mm` (ring, the rim side) | mm | «Diametru exterior: 72.6 mm» | 1 |
| DIAMETRU INTERIOR † | `inner_diameter_mm` (ring, the hub side); on a spacer it is the centre bore | mm | «Diametru interior: 57.1 mm», «interior 57,1» | 1 |
| VALVĂ, valve | role `tyre_valve` | buc | «valva auto», «valve tubeless», «valva cauciuc», «supapă» | 7 |
| TR413, TR414, TR412 | `valve_hole` = 11.5 (snap-in, passenger car, hole 0.453 in) | code | «TR 413», «TR-414», «valva TR413 (pentru gaura de 11.5 mm)» | 3 |
| ORIFICIU DE 11,3 MM † | `valve_hole` = 11.3 (the same passenger-car hole, 11,3 +0,4 mm; read as the 11.5 class) | mm | «orificiu pentru valva de 11,3 mm», «orificiului de montare de 11,3 mm» | 0 |
| TR415 | `valve_hole` = 16 (snap-in, hole 0.625 in) | code | «TR 415» | 2 |
| V3.20.1, V3-20-4 | `valve_hole` = 9.7 (truck clamp-in) | code | «V3.20.1 clamp-in», «valva camion V3-20» | 2 |
| SNAP-IN / CLAMP-IN † | kind of valve (rubber pressed in / metal with a nut) | enum | «snap in», «clamp-in», «valvă metalică cu piuliță» | 0 |
| DIAMETRU ORIFICIU JANTĂ † | `valve_hole` | mm | «orificiu janta: 11.5 mm», «gaura de supapă ∅ 9,7 mm», «DESCHIDERE IN JANTA: ø15,7 mm», «gaura valva» | 0 |
| SENZOR PRESIUNE, TPMS | role `tpms_sensor` (chosen by car model, year, protocol) | buc | «senzor presiune roti», «senzori TPMS», «valva senzor presiune», «433 MHz» | 4 |
| CAPACELE VALVĂ, căpăcele | role `valve_accessory` | buc | «capace valva», «capacele ventil» | 2 |
| PRELUNGITOR VALVĂ | role `valve_accessory` | buc | «extensie valva», «prelungitoare valve», «adaptor valva» | 2 |
| ORNAMENTE PREZOANE, capace prezoane | role `wheel_bolt_cover`; `wrench_size` | mm | «capace prezoane 17 mm», «ornamente piulite 19», «capac/ornament prezon» | 3 |
| CHEIE ROȚI, cheie în cruce | role `tool` | mm | «cheie roti in cruce 17-19-21-23», «cheie tubulara 17» | 2 |
| CAP CHEIE, cheie 17 / 19 † | `wrench_size` (the head size of a bolt or nut) | mm | «cheie 17», «Cap cheie: 19 mm», «SW17» | 0 |
| FILET | `thread_size` | enum | «M14x1.5», «M14 x 1,5», «M12x1.25», «14x1.5 (pas filet)», «Filet: M12x1,5» | 10 |
| PAS FILET | the pitch part of `thread_size` (1.25 / 1.5) | mm | «metric 14 pas 1.5», «M12 pas 1,25», «pas filet 1.5» | 2 |
| 1/2" UNF, 7/16", 9/16" | `thread_size` (inch thread; never M12 / M14) | inch | «1/2-20 UNF», «1/2"», «7/16 inch» | 5 |
| CONIC, cap conic | `mounting_seat` = cone (60°) | enum | «con 60°», «cap con», «con drept», «prindere conică», «conic 60 grade» | 6 |
| SFERIC, cap sferic | `mounting_seat` = sphere (R12 / R13 / R14 by the number) | enum | «sferic R13», «con rotund R14», «R12 con rotund», «cap bombat» | 2 |
| CAP PLAT, cu șaibă | `mounting_seat` = flat | enum | «plat cu saiba», «cap plat», «șaibă mobilă», «saiba plata» | 3 |
| GHIDAJ (tip scaun) † | `mounting_seat` = shank (flat seat with a guide and a washer, Japanese nuts; on a RING «ghidaj» is the ring itself) | enum | «Tip scaun: ghidaj», «diametru ghidaj 18.5mm» | 1 |
| TIP CAP, tip scaun, așezare | the key of `mounting_seat` in a spec table | — | «Tip cap: conic», «Asezare: sferica», «Tip scaun piulita» | 2 |
| PRINDERE | `bolt_pattern` (in a spec row; in a title «prindere» may be the mount type) | enum | «Prindere: 5x112», «prinderi disponibile», «5 x 112» | 7 |
| PCD, PDC, distanța între prezoane | `pcd` (the bolt circle in mm) | mm | «(PDC) distanta intre prezoane: 5x112», «PCD 112» | 2 |
| NUMĂR PREZOANE | `bolt_count` | buc | «5 prezoane», the first number of «5x112» | 5 |
| CB | `center_bore_mm` | mm | «CB 57.1», «CB57,1», «cb: 66.6» | 3 |
| NLB † | `center_bore_mm` (German «Nabenlochbohrung») | mm | «NLB 57,1», «(NLB) diametru guler ghidare» | 0 |
| ALEZAJ, alezaj central † | `center_bore_mm` | mm | «alezaj 72.6», «Alezaj butuc: 57.1/57.1» (an adapter: car side / wheel side) | 1 |
| GAURA CENTRALĂ † | `center_bore_mm` | mm | «gaura centrala 66.5», «gaura de centrare», «gaura centrare» | 1 |
| DIAMETRU CENTRARE BUTUC † | `center_bore_mm` | mm | «diametru de centrare 57.1», «diametru central interior», «diametru centrare - 63.4» | 0 |
| BUTUC | the car hub (buyer slot `hub_bore`) | mm | «butuc 57,1», «diametru butuc» | 2 |
| GROSIME | `thickness_mm` (spacer or adapter) | mm | «grosime 20 mm», «20mm», «1,5 cm» | 4 |
| PRINDERE SIMPLĂ † | `mount` = single (the car bolts go through the spacer: longer bolts needed) | enum | «prindere simpla», «slip on», «prezon lung», «distantier + prezoane» | 1 |
| PRINDERE DUBLĂ † | `mount` = double (bolted to the hub, own studs or threads for the wheel) | enum | «prindere dubla», «dubla prindere», «bolt-on», «cu prezoane proprii» | 1 |
| TIP MONTAJ, sistem fixare † | key of `mount` / `car_thread_size` in a spec table | — | «Tip montaj: prindere dubla», «Tip distantier», «Sistem fixare» | 0 |
| ȘURUBURI COMPATIBILE † | `accepted_thread` (a LIST: the car thread must be one of them) | enum | «Suruburi compatibile: M14 x 1.50 si M12 x 1.25», «prezoane compatibile», «filete compatibile», «accepta doua tipuri de suruburi» | 0 |
| PREZOANE / PIULIȚE DE FIXARE DISTANȚIER † | `car_fixing` (how the spacer is fixed to the car: bolts or nuts) | enum | «(prezoane fixare distantier pe masina)», «(piulite de fixare distantier)» | 0 |
| RANDALINĂ, caneluri, presat | `stud_kind` = press_in (knurled stud pressed into a smooth hub bore) | enum | «bolt cu randalina», «prezon cu caneluri», «bolt presat» | 2 |
| CONVERSIE, înfiletat † | `stud_kind` = screw_in (a stud that screws into a bolt hub) | enum | «bolt conversie», «bolt infiletat» | 1 |
| «Verificați prezonul original» † | `length_check` = yes (the page asks to check the length) | enum | «verificati lungimea», «verificarea prezonului original», «lungimea trebuie verificata» | 0 |
| LUNGIME FILET, lungime tijă † | the thread length of a bolt (no port: the car's original length is unknown) | mm | «lungime filet 28 mm», «tija 35mm», «L=40» | 1 |
| DESTINAT PENTRU, ATV, quad | `vehicle_kind` = atv | enum | «Destinat pentru: ATV», «piulite ATV», «quad» | 2 |
| CAMIOANE, autoutilitare grele | `vehicle_kind` = truck | enum | «Destinate pentru: camioane, autoutilitare grele, vehicule comerciale», «truck» | 3 |
| TRACTOR, utilaje | `vehicle_kind` = agri | enum | «prezon tractor», «utilaje agricole» | 3 |
| MOTO, motocicletă, scuter | `vehicle_kind` = moto | enum | «valva moto», «scuter», «trotinetă» | 2 |
| JANTE | role `car_part` (rims are not judged in this market) | — | «jante aliaj 16"», «janta», «șuruburi jante modulare» | 14 |
| CAPACE ROȚI, capace centrale | role `wheel_cover` (outside the scope: universal covers by rim size, centre caps by diameter) | — | «capace roti 15», «capace jante», «capace centrale», «ornament central janta» | 4 |
| FLANȘĂ EVACUARE, prezoane chiulasă, butuc volan | not a wheel part (role `uncertain`): an exhaust or turbo flange, a cylinder-head stud, a steering-wheel hub | — | «flansa evacuare», «prezoane chiulasa», «butuc volan», «piulita rapida» (balancing machine) | 4 |

## Words that mislead
- «prindere» is a bolt pattern in a spec row («Prindere: 5x112») but the mount type in «prindere simplă / dublă».
- «distanțier» is always a wheel spacer here (a bead spacer belongs to the `craft` market).
- «diametru interior» is the hub side of a RING but the centre bore of a SPACER.
- «57.1/57.1» after «alezaj butuc» on an adapter is car side / wheel side, not a range.
- A model list on a bolt page («pentru VW, Audi, Skoda») is not exclusive (decision A7): the bolt is judged by thread and seat.
