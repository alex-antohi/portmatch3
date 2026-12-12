# Market terms: aquarium equipment and supplies (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (JBL, EHEIM, AQUAEL, Seachem, Wikipedia: see `evidence/aquarium.json`), the v1 pack `aquarium` and
the way Romanian shops title aquarium products. The column «seen in» counts the shops (of the 13 built, newest build of each) whose titles, categories, spec lines or
descriptions name the term or one of its variants (diacritics folded); counted 2026-12-11.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| tank_l | the tank volume in litres | title «Acvariu 60 l», spec «Volum: 54 l» |
| tank_len_cm | the tank length | title «60x30x35 cm», spec «Lungime: 60 cm» |
| rated_tank_l | the tank range a filter, heater or pump is for | «pentru acvarii 90-300 l» |
| rated_tank_max_l | the largest tank on the page | «pentru acvarii de până la 100 l» |
| heater_w | the heater power | «Încălzitor 50 W» |
| light_tank_cm | the tank lengths a lamp is for | «Lampă LED 60-80 cm» |
| hose_mm | the hose pair inside / outside | «Furtun 12/16 mm» |
| co2_thread | the CO2 cylinder thread | «M10x1», «W21,8 x 1/14» |
| water_type | fresh or salt water | «apă dulce», «marin», «apă dulce și sărată» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| acvariu | role aquarium_tank | - | acvarii, bazin, nano cub | 12 shops |
| litri | tank_l / rated_tank_l | l | l, litre, capacitate, volum | 13 shops |
| lungime acvariu | tank_len_cm / light_tank_cm | cm | dimensiuni, L x l x h | 13 shops |
| pentru acvarii de până la | rated_tank_max_l | l | max., până la, up to | 12 shops |
| pentru acvarii între | rated_tank_l | l | de la ... la, 60-130 l | 4 shops |
| filtru extern | role canister_filter | - | canister, filtru exterior | 9 shops |
| filtru intern | role internal_filter | - | filtru submersibil, filtru de colț | 10 shops |
| filtru cu burete | role internal_filter | - | filtru burete, sponge filter | 4 shops |
| filtru cascadă | role internal_filter | - | filtru rucsac, hang-on | 6 shops |
| debit | flow_lph | l/h | l/oră, putere pompă, lph | 10 shops |
| material filtrant | role filter_media | - | media filtrantă, inele ceramice, bio bile | 8 shops |
| burete de schimb | role filter_media | - | burete rezervă, vată filtrantă | 4 shops |
| cartuș | role filter_media | - | cartuș filtrant, cartuș de schimb | 6 shops |
| rotor | role filter_media | - | rotor pompă, impeller | 5 shops |
| cărbune activ | role filter_media | - | carbon activ | 8 shops |
| zeolit | role filter_media | - | zeolite | 5 shops |
| furtun | role aquarium_hose / hose_mm | mm | furtune, tub, hose | 12 shops |
| 12/16 mm | hose_mm | mm | 12/16, 12.0/16.0 mm | 6 shops |
| 16/22 mm | hose_mm | mm | 16/22, 16.0/22.0 mm | 5 shops |
| 4/6 mm | hose_mm | mm | furtun aer, furtun CO2, airline | 8 shops |
| țeavă | role aquarium_hose | - | țevi, lily pipe, in / out | 9 shops |
| racord | role aquarium_hose | - | conector, cot, robinet dublu | 9 shops |
| încălzitor | role aquarium_heater | W | termostat, heater, încălzitor cu termostat | 11 shops |
| putere | heater_w | W | W, wați | 11 shops |
| lampă LED | role aquarium_light | - | led, iluminat, lampă | 13 shops |
| neon | role aquarium_light | - | tub T5, tub T8, tub fluorescent | 5 shops |
| mânere extensibile | light_tank_cm | cm | suporți extensibili, brackets | 1 shop (one-shop term) |
| reductor CO2 | role co2_regulator | - | regulator de presiune, reductor de presiune | 4 shops |
| butelie CO2 | role co2_cylinder | g | cilindru CO2, rezervă CO2 | 5 shops |
| unică folosință | co2_thread (not read alone) | - | de unică folosință, disposable | 4 shops |
| reîncărcabilă | co2_thread (not read alone) | - | reutilizabilă, refillable | 2 shops |
| M10x1 | co2_thread | - | M 10x1, M10 x 1 | 2 shops |
| W21,8 | co2_thread | - | W 21,8 x 1/14, W21.8 | 3 shops |
| M10x1,25 | co2_thread | - | M 10x1.25 (Dennerle) | 1 shop (recounted 2026-12-12: «m10 x 1,25» in one description) |
| adaptor CO2 | role co2_accessory | - | adaptor M10x1 - W21,8 | 0 shops (recounted 2026-12-12: no title, spec or description names a CO2 thread adaptor; «adaptor» alone is seen in 8 shops for other parts) |
| numărător de bule | role co2_accessory | - | bubble counter | 3 shops |
| electrovalvă | role co2_accessory | - | valvă solenoid, electrovalvă de noapte | 3 shops |
| valvă antiretur | role co2_accessory | - | supapă de sens, check valve | 1 shop (one-shop term) |
| difuzor CO2 | role co2_diffuser | - | reactor CO2, atomizor | 3 shops |
| pompă de aer | role air_pump | - | aerator, compresor | 9 shops |
| pompă de curent | role circulation_pump | - | pompă de valuri, wavemaker, powerhead | 5 shops |
| ventilator | role aquarium_cooler | - | răcire, chiller | 9 shops |
| termometru | role aquarium_thermometer | - | termometru digital | 9 shops |
| nisip | role aquarium_substrate | kg | pietriș, substrat | 11 shops |
| sol fertil | role aquarium_substrate | l | sol nutritiv, aquasoil | 3 shops |
| condiționer | role water_conditioner | ml | declorinator, anticlor, tratament apă | 6 shops |
| bacterii | role water_conditioner | ml | starter, bacterii nitrificatoare | 12 shops |
| îngrășământ | role plant_fertilizer | ml | fertilizant, NPK, carbon lichid | 7 shops |
| test de apă | role water_test | - | test pH, test NO2, test KH, set de teste | 2 shops |
| sare marină | role marine_salt | kg | sare pentru recif, sea salt | 3 shops |
| apă dulce | water_type fresh | - | freshwater | 11 shops |
| apă sărată | water_type marine | - | marin, recif, reef, saltwater | 10 shops |
| apă dulce și sărată | water_type both | - | fresh and marine | 8 shops |
| sifon | role aquarium_cleaning | - | aspirator, curățător de pietriș | 8 shops |
| magnet de curățat | role aquarium_cleaning | - | racletă, perie | 13 shops |
| osmoză inversă | role ro_unit | - | membrană RO, osmoză | 5 shops |

## Round 2 terms (2026-12-11; «seen in» = shops of the 13 read whose titles or specs the round-2 patterns match)
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| apă dulce și marină | water_type both | - | dulce sau sărată, dulce și de mare, atât ... cât și, dar și, marine sau de apă dulce | 13 (AI answers, about 118 lost before) |
| kW | heater_w | W | 1 kW = 1000 W, 1,5 kW | 2 |
| furtun 16/20, 8/12, 20/26 ... | hose_mm (read, not judged) | mm | 4/5,6, 6/9, 8/11, 15/20, 18/26 | 1 each |
| skimmer de proteine | role protein_skimmer (outside the scope) | - | protein skimmer, spumator | 2 |
| sterilizator UV | role uv_sterilizer (outside the scope) | - | lampă UV-C, tub lampă UV, clarificator UV | 10 |
| pompă de dozare | role dosing_pump (outside the scope) | - | dozator lichide, dozator automat fertilizant, dosing pump | 5 |
| ATO | role auto_top_off (outside the scope) | - | reumplere automată, top off, osmolator | 2 |
| hrănitor automat | role auto_feeder (outside the scope) | - | autofeeder, dozator mâncare pești, food timer | 8 |
| piatră de aer | role air_stone (outside the scope) | - | perdea de aer, difuzor aer, air stone | 5 |
| pompă iaz | role pond_pump (outside the scope) | - | pompă fântână arteziană, pompă cascadă | 5 |
| filtru iaz | role pond_filter (outside the scope) | - | set filtrare iaz, PondClear, filtru sub presiune iaz | 4 |
| stand acvariu | role aquarium_stand (outside the scope) | - | dulap acvariu, mobilier acvariu | 2 |
| decor acvariu | role aquarium_decor (outside the scope) | - | ornament acvariu, fundal acvariu | 9 |
| pompă de valuri | role circulation_pump | - | wave pump, wave maker (never water care) | 6 |
