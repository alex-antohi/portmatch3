# Market terms: aquarium equipment and supplies (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (JBL, EHEIM, AQUAEL, Seachem, Wikipedia: see `evidence/aquarium.json`), the v1 pack `aquarium` and
the way Romanian shops title aquarium products. No v3 shop was crawled yet: the column «seen in» stays `unknown` until the first
build counts each term in 2 or more shops.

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
| acvariu | role aquarium_tank | - | acvarii, bazin, nano cub | unknown |
| litri | tank_l / rated_tank_l | l | l, litre, capacitate, volum | unknown |
| lungime acvariu | tank_len_cm / light_tank_cm | cm | dimensiuni, L x l x h | unknown |
| pentru acvarii de până la | rated_tank_max_l | l | max., până la, up to | unknown |
| pentru acvarii între | rated_tank_l | l | de la ... la, 60-130 l | unknown |
| filtru extern | role canister_filter | - | canister, filtru exterior | unknown |
| filtru intern | role internal_filter | - | filtru submersibil, filtru de colț | unknown |
| filtru cu burete | role internal_filter | - | filtru burete, sponge filter | unknown |
| filtru cascadă | role internal_filter | - | filtru rucsac, hang-on | unknown |
| debit | flow_lph | l/h | l/oră, putere pompă, lph | unknown |
| material filtrant | role filter_media | - | media filtrantă, inele ceramice, bio bile | unknown |
| burete de schimb | role filter_media | - | burete rezervă, vată filtrantă | unknown |
| cartuș | role filter_media | - | cartuș filtrant, cartuș de schimb | unknown |
| rotor | role filter_media | - | rotor pompă, impeller | unknown |
| cărbune activ | role filter_media | - | carbon activ | unknown |
| zeolit | role filter_media | - | zeolite | unknown |
| furtun | role aquarium_hose / hose_mm | mm | furtune, tub, hose | unknown |
| 12/16 mm | hose_mm | mm | 12/16, 12.0/16.0 mm | unknown |
| 16/22 mm | hose_mm | mm | 16/22, 16.0/22.0 mm | unknown |
| 4/6 mm | hose_mm | mm | furtun aer, furtun CO2, airline | unknown |
| țeavă | role aquarium_hose | - | țevi, lily pipe, in / out | unknown |
| racord | role aquarium_hose | - | conector, cot, robinet dublu | unknown |
| încălzitor | role aquarium_heater | W | termostat, heater, încălzitor cu termostat | unknown |
| putere | heater_w | W | W, wați | unknown |
| lampă LED | role aquarium_light | - | led, iluminat, lampă | unknown |
| neon | role aquarium_light | - | tub T5, tub T8, tub fluorescent | unknown |
| mânere extensibile | light_tank_cm | cm | suporți extensibili, brackets | unknown |
| reductor CO2 | role co2_regulator | - | regulator de presiune, reductor de presiune | unknown |
| butelie CO2 | role co2_cylinder | g | cilindru CO2, rezervă CO2 | unknown |
| unică folosință | co2_thread (not read alone) | - | de unică folosință, disposable | unknown |
| reîncărcabilă | co2_thread (not read alone) | - | reutilizabilă, refillable | unknown |
| M10x1 | co2_thread | - | M 10x1, M10 x 1 | unknown |
| W21,8 | co2_thread | - | W 21,8 x 1/14, W21.8 | unknown |
| M10x1,25 | co2_thread | - | M 10x1.25 (Dennerle) | unknown |
| adaptor CO2 | role co2_accessory | - | adaptor M10x1 - W21,8 | unknown |
| numărător de bule | role co2_accessory | - | bubble counter | unknown |
| electrovalvă | role co2_accessory | - | valvă solenoid, electrovalvă de noapte | unknown |
| valvă antiretur | role co2_accessory | - | supapă de sens, check valve | unknown |
| difuzor CO2 | role co2_diffuser | - | reactor CO2, atomizor | unknown |
| pompă de aer | role air_pump | - | aerator, compresor | unknown |
| pompă de curent | role circulation_pump | - | pompă de valuri, wavemaker, powerhead | unknown |
| ventilator | role aquarium_cooler | - | răcire, chiller | unknown |
| termometru | role aquarium_thermometer | - | termometru digital | unknown |
| nisip | role aquarium_substrate | kg | pietriș, substrat | unknown |
| sol fertil | role aquarium_substrate | l | sol nutritiv, aquasoil | unknown |
| condiționer | role water_conditioner | ml | declorinator, anticlor, tratament apă | unknown |
| bacterii | role water_conditioner | ml | starter, bacterii nitrificatoare | unknown |
| îngrășământ | role plant_fertilizer | ml | fertilizant, NPK, carbon lichid | unknown |
| test de apă | role water_test | - | test pH, test NO2, test KH, set de teste | unknown |
| sare marină | role marine_salt | kg | sare pentru recif, sea salt | unknown |
| apă dulce | water_type fresh | - | freshwater | unknown |
| apă sărată | water_type marine | - | marin, recif, reef, saltwater | unknown |
| apă dulce și sărată | water_type both | - | fresh and marine | unknown |
| sifon | role aquarium_cleaning | - | aspirator, curățător de pietriș | unknown |
| magnet de curățat | role aquarium_cleaning | - | racletă, perie | unknown |
| osmoză inversă | role ro_unit | - | membrană RO, osmoză | unknown |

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
