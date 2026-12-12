# Market terms: espresso and capsule machine accessories, parts and consumables (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (Nespresso, TASSIMO, NESCAFÉ Dolce Gusto, Lavazza, Breville, De'Longhi, Decent Espresso,
Philips, Bosch, Baratza, Mahlkönig, Hario, AeroPress, Bialetti: see `evidence/coffee.json`), the v1 pack `coffee` and the way Romanian
shops title coffee products. The column «seen in» counts the built coffee shops (23 shops) that write the term or
one of its long variants in a product title (diacritics and case ignored). 0 or 1 shop means the term is from the maker pages only.
Recounted on 2026-12-12 (round 4) from the titles of the 23 builds, with one regex per row (term and variants).

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| pf_mm | the diameter of a tamper base, distributor, puck screen, portafilter, basket or funnel | «Tamper 58 mm», «Ø58,35» |
| pf_range_mm | a range of portafilter sizes a part accepts | «Pâlnie dozare 57-58,4 mm» |
| pf_class | the buyer's portafilter size (buyer only) | «portafiltru de 54 mm» |
| capsule_system | the capsule system | «Nespresso Original», «Vertuo», «Dolce Gusto», «T DISC» |
| water_filter | the water filter cartridge type | «AquaClean CA6903», «TCZ7003», «DLSC002», «CLARIS Smart» |
| burr_mm / grinder_burr | the burr diameter | «freze plate 64 mm», «freze conice 40 mm» |
| v60_size | the V60 paper size | «V60 02», «VCF-02» |
| aeropress_size | the AeroPress filter size | «AeroPress», «AeroPress XL» |
| induction / hob | a moka pot on induction | «compatibil cu inducția», «nu merge pe inducție» |
| milk_ml | the milk jug capacity (information only) | «600 ml» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| portafiltru | role espresso_portafilter / pf_mm | mm | port-filtru, portafilter, suport filtru | 14 of 23 shops |
| portafiltru bottomless | role espresso_portafilter | mm | portafiltru fără fund, naked portafilter | 3 of 23 shops |
| mărimea portafiltrului | pf_class | mm | 51 mm, 53 mm, 54 mm, 58 mm | 10 of 23 shops |
| tamper | role tamper / pf_mm | mm | presor, tasator, tamper calibrat | 9 of 23 shops |
| bază tamper | pf_mm | mm | bază plată, bază convexă, bază 58,35 mm | 2 of 23 shops |
| tamper reglabil | not read (a list of sizes) | mm | tamper 51/53/58 mm | 1 of 23 shops |
| distribuitor | role coffee_distributor / pf_mm | mm | nivelator, leveler, distribuitor OCD | 11 of 23 shops |
| WDT | role coffee_distributor | - | ac WDT, unealtă WDT | 5 of 23 shops |
| pâlnie de dozare | role dosing_funnel / pf_range_mm | mm | inel de dozare, dosing ring, pâlnie magnetică | 3 of 23 shops |
| puck screen | role puck_screen / pf_mm | mm | sită de contact, sită superioară | 3 of 23 shops |
| sită | role filter_basket / pf_mm | mm | coș, coș filtru, filtru portafiltru | 13 of 23 shops |
| sită simplă / dublă | role filter_basket | g | 1 ceașcă, 2 cești, 7 g, 14 g, 18 g | 3 of 23 shops |
| sită presurizată | role filter_basket | - | dublu perete, double wall | 2 of 23 shops |
| sită oarbă | role blind_basket | mm | filtru orb, sită backflush, blind filter | 1 of 23 shops |
| backflush | role blind_basket | - | curățare grup, contraspălare | 1 of 23 shops |
| garnitură grup | role group_gasket | mm | garnitură portafiltru, garnitură cap grup, 73x57x8,5 | 6 of 23 shops |
| sită duș | role shower_screen | mm | duș grup, sită grup | 1 of 23 shops |
| E61 | machine_kind = portafilter (round 3); never a pf_mm | - | grup E61 | 3 of 23 shops |
| capsule | role coffee_capsule / capsule_system | - | capsulă, capsule cafea | 17 of 23 shops |
| Nespresso Original | capsule_system = nespresso_original | - | OriginalLine, Nespresso* Original | 0 of 23 shops |
| Vertuo | capsule_system = nespresso_vertuo | - | Nespresso Vertuo, VertuoLine | 2 of 23 shops |
| compatibil Nespresso | capsule_system = nespresso (line not written: unknown) | - | compatibile cu Nespresso | 10 of 23 shops |
| Nespresso Professional | capsule_system = nespresso_pro | - | Nespresso Pro | 2 of 23 shops |
| Dolce Gusto | capsule_system = dolce_gusto | - | NESCAFÉ Dolce Gusto, DG | 11 of 23 shops |
| Dolce Gusto NEO | capsule_system = dolce_gusto_neo | - | NEO | 0 of 23 shops |
| T DISC | capsule_system = tassimo | - | T-Disc, TASSIMO | 7 of 23 shops |
| A Modo Mio | capsule_system = lavazza_amm | - | Lavazza A Modo Mio | 7 of 23 shops |
| Lavazza (brand alone) | not a system | - | Lavazza compatibile Nespresso | 11 of 23 shops |
| Lavazza Blue / Espresso Point | capsule_system = lavazza_blue / lavazza_ep | - | LB, EP | 10 of 23 shops |
| Caffitaly / K-fee | capsule_system | - | Caffitaly System, K-fee | 7 of 23 shops |
| paduri ESE | capsule_system = ese | mm | pod ESE 44 mm | 9 of 23 shops |
| capsule reutilizabile | role reusable_capsule | - | reîncărcabile, refolosibile | 6 of 23 shops |
| aparat cu capsule | role capsule_machine | - | espressor cu capsule | 5 of 23 shops |
| filtru de apă | role coffee_water_filter / water_filter | - | cartuș filtrant, filtru anticalcar | 13 of 23 shops |
| AquaClean | water_filter = philips_aquaclean (cartridge and, round 3, machine) | - | CA6903/10, CA6903/22, «compatibil cu filtrul AquaClean», «AquaClean: Da» | 5 of 23 shops |
| BRITA Intenza (Bosch, Siemens) | water_filter = bsh_intenza | - | TCZ7003, TZ70003 | 1 of 23 shops |
| BRITA Intenza+ (Philips, Saeco) | water_filter = philips_intenza | - | CA6702 | 2 of 23 shops |
| DLSC002 | water_filter = delonghi | - | SER3017 | 3 of 23 shops |
| CLARIS | water_filter = jura_claris (Smart, Blue, White); «CLARIS Pro» = jura_claris_pro (round 3); a bare «CLARIS» is not read | - | CLARIS Smart, Smart+, Blue, White, Pro Smart | 5 of 23 shops |
| Krups Claris | water_filter = krups_claris | - | F088 | 0 of 23 shops |
| Pro Aqua | water_filter = melitta_pro_aqua | - | Melitta Pro Aqua | 1 of 23 shops |
| decalcifiant | role coffee_descaler | ml | soluție de decalcifiere, detartrant, anticalcar | 16 of 23 shops |
| tablete de curățare | role coffee_cleaner | - | pastile curățare, soluție curățare | 10 of 23 shops |
| râșniță | role coffee_grinder; carries burr_mm (round 3); a «Pachet Barista» bundle or a grinder part of a bean-to-cup is no grinder (round 4) | mm | rasnita, râșniță electrică, râșniță manuală, grinder | 14 of 23 shops |
| freze | role grinder_burr / burr_mm | mm | set freze, freze conice, freze plate, burr | 1 of 23 shops |
| pietre de măcinare | burr_mm | mm | mecanism de măcinare | 1 of 23 shops |
| filtre de hârtie | role coffee_paper_filter | buc | filtre cafea, filtre V60 | 7 of 23 shops |
| V60 01 / 02 / 03 | v60_size | - | VCF-01, VCF-02, mărimea 02 | 4 of 23 shops |
| AeroPress XL | aeropress_size = xl | - | filtre XL | 0 of 23 shops |
| dripper | role coffee_dripper | - | V60, Chemex, Kalita Wave | 6 of 23 shops |
| ibric moka | role moka_pot / induction | cești | espressor de aragaz, cafetieră italiană | 3 of 23 shops |
| inducție | induction / hob | - | plită cu inducție, compatibil inducție | 4 of 23 shops |
| aluminiu | not read (material, not induction) | - | ibric din aluminiu | 11 of 23 shops |
| cană de spumare | role milk_jug / milk_ml | ml | cană lapte, pitcher, cană latte art | 10 of 23 shops |
| espressor | role espresso_machine | - | espressor cu portafiltru, espressor automat, expresor | 17 of 23 shops |
| cuțite plate | burr_mm on a grinder or a burr set (round 3) | mm | «cuțite plate de 65 mm», «cuțite plate 55 mm», freze plate | 2 of 23 shops |
| cuțite conice | burr_mm on a grinder or a burr set (round 3) | mm | «cuțite conice ø 38 mm», mori conice, freze conice | 1 of 23 shops |
| diametru cuțite | burr_mm (spec key, round 3) | mm | «Diametru cuțite: 58 mm», diametru freze | 0 of 23 shops |
| espressor automat | machine_kind = bean_to_cup (round 3) | - | espressor super-automat, expresor automat, complet automat | 11 of 23 shops |
| cafea boabe | machine_kind = bean_to_cup (round 3) | - | «aparat cafea boabe», «espressor automat cafea boabe» | 14 of 23 shops |
| LatteGo | machine_kind = bean_to_cup (round 3) | - | Philips LatteGo seria 2200, 3200, 5400 | 4 of 23 shops |
| espressor manual | machine_kind = portafilter (round 3) | - | espressor manual compact, «Espressor Manual cu Râșniță Încorporată» | 9 of 23 shops |
| semi-automat | machine_kind = portafilter (round 3); never bean_to_cup | - | semiautomat, semi-automatic | 2 of 23 shops |
| grupuri (2GR) | machine_kind = portafilter (round 3) | - | 1 grup, 2 grupuri, 2GR, «Automat ... 2GR» (automatic dosing, still a portafilter machine) | 10 of 23 shops |
| monodoze | machine_kind = capsule (round 3); pods and capsules have no cartridge question | - | espressor monodoze, cialde, ESE | 10 of 23 shops |
| compatibil (cartuș) | filter_compat = yes (round 4): a third-party cartridge, never the maker's; unknown on that system | - | «compatibil AquaClean», «compatibil Claris Blue», Eurofilter, Wessper | 3 of 23 shops |
| Cafissimo | capsule_system = cafissimo (round 4); with Caffitaly / Beanz on one page: no system | - | Tchibo Cafissimo, «compatibile Cafissimo, Caffitaly, Beanz» | 7 of 23 shops |
| Francis Francis / iperEspresso | machine_kind = capsule (round 4) | - | illy X1, X7.1, Y3.3 | 5 of 23 shops |
| Pachet Barista | no role (round 4): a machine and a grinder in one bundle | - | Pachet Home Barista | 2 of 23 shops |
| suport capsule | no role (round 4): a stand, holder, container or lid is not a capsule | - | suport cub capsule, recipient pentru capsule, capace de schimb | 8 of 23 shops |
| iperEspresso | capsule_system = iperespresso (round 5): a system the rule does not compare (unknown on every buyer), never «missing» | - | illy Iperespresso, capsule Iper | 5 of 23 shops |
| compatibil Bialetti | capsule_system = bialetti (round 5): «compatibile cu Bialetti», «Capsule Bialetti ...» with no other system; a Bialetti-brand Nespresso capsule is Nespresso | - | sistem Bialetti, Mokespresso | 4 of 23 shops |
| Senseo | capsule_system = senseo (round 5): pads, unknown on every buyer | - | paduri Senseo, compatibile cu Senseo | 5 of 23 shops |
| Uno System | capsule_system = uno_system (round 5): unknown on every buyer | - | compatibile cu Uno System | 3 of 23 shops |
| Lavazza Firma | capsule_system = lavazza_firma (round 5): not Espresso Point, not Blue; unknown on every buyer | - | compatibile Lavazza Firma | 5 of 23 shops |
| compatibil Dolce Gusto | capsule_compat = yes; a warning on a Dolce Gusto buyer (round 5, P5); also a third-party brand next to «Dolce Gusto» (Gimoka, Dolce Vita, Ristora) | - | compatibile cu NESCAFÉ Dolce Gusto | 7 of 23 shops |
| capsulă reîncărcabilă Tassimo | role reusable_capsule; «Nu știm» on a TASSIMO buyer (round 5: only official T DISCs) | - | capsule reutilizabile pentru Tassimo, compatibile Tassimo | 1 of 23 shops |
| breloc tamper | no role (round 5): a keychain, not a tamper; also a rubber tamping mat, an AeroPress tamper, a puck screen magnet | - | breloc, bază tamper cauciuc | 1 of 23 shops |
| bare table cell | not read (round 5): a description cell that is only «58,9 mm» or «58,4 sau 58,5 mm», with no label, is no page claim (pf_mm, pf_range_mm) | mm | 58 / 58.5 mm | 1 of 23 shops |
