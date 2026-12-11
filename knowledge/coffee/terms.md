# Market terms: espresso and capsule machine accessories, parts and consumables (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (Nespresso, TASSIMO, NESCAFÉ Dolce Gusto, Lavazza, Breville, De'Longhi, Decent Espresso,
Philips, Bosch, Baratza, Mahlkönig, Hario, AeroPress, Bialetti: see `evidence/coffee.json`), the v1 pack `coffee` and the way Romanian
shops title coffee products. No v3 shop was crawled yet: the column «seen in» stays `unknown` until the first build counts each term in
2 or more shops.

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
| portafiltru | role espresso_portafilter / pf_mm | mm | port-filtru, portafilter, suport filtru | unknown |
| portafiltru bottomless | role espresso_portafilter | mm | portafiltru fără fund, naked portafilter | unknown |
| mărimea portafiltrului | pf_class | mm | 51 mm, 53 mm, 54 mm, 58 mm | unknown |
| tamper | role tamper / pf_mm | mm | presor, tasator, tamper calibrat | unknown |
| bază tamper | pf_mm | mm | bază plată, bază convexă, bază 58,35 mm | unknown |
| tamper reglabil | not read (a list of sizes) | mm | tamper 51/53/58 mm | unknown |
| distribuitor | role coffee_distributor / pf_mm | mm | nivelator, leveler, distribuitor OCD | unknown |
| WDT | role coffee_distributor | - | ac WDT, unealtă WDT | unknown |
| pâlnie de dozare | role dosing_funnel / pf_range_mm | mm | inel de dozare, dosing ring, pâlnie magnetică | unknown |
| puck screen | role puck_screen / pf_mm | mm | sită de contact, sită superioară | unknown |
| sită | role filter_basket / pf_mm | mm | coș, coș filtru, filtru portafiltru | unknown |
| sită simplă / dublă | role filter_basket | g | 1 ceașcă, 2 cești, 7 g, 14 g, 18 g | unknown |
| sită presurizată | role filter_basket | - | dublu perete, double wall | unknown |
| sită oarbă | role blind_basket | mm | filtru orb, sită backflush, blind filter | unknown |
| backflush | role blind_basket | - | curățare grup, contraspălare | unknown |
| garnitură grup | role group_gasket | mm | garnitură portafiltru, garnitură cap grup, 73x57x8,5 | unknown |
| sită duș | role shower_screen | mm | duș grup, sită grup | unknown |
| E61 | not read (group head) | - | grup E61 | unknown |
| capsule | role coffee_capsule / capsule_system | - | capsulă, capsule cafea | unknown |
| Nespresso Original | capsule_system = nespresso_original | - | OriginalLine, Nespresso* Original | unknown |
| Vertuo | capsule_system = nespresso_vertuo | - | Nespresso Vertuo, VertuoLine | unknown |
| compatibil Nespresso | capsule_system = nespresso (line not written: unknown) | - | compatibile cu Nespresso | unknown |
| Nespresso Professional | capsule_system = nespresso_pro | - | Nespresso Pro | unknown |
| Dolce Gusto | capsule_system = dolce_gusto | - | NESCAFÉ Dolce Gusto, DG | unknown |
| Dolce Gusto NEO | capsule_system = dolce_gusto_neo | - | NEO | unknown |
| T DISC | capsule_system = tassimo | - | T-Disc, TASSIMO | unknown |
| A Modo Mio | capsule_system = lavazza_amm | - | Lavazza A Modo Mio | unknown |
| Lavazza (brand alone) | not a system | - | Lavazza compatibile Nespresso | unknown |
| Lavazza Blue / Espresso Point | capsule_system = lavazza_blue / lavazza_ep | - | LB, EP | unknown |
| Caffitaly / K-fee | capsule_system | - | Caffitaly System, K-fee | unknown |
| paduri ESE | capsule_system = ese | mm | pod ESE 44 mm | unknown |
| capsule reutilizabile | role reusable_capsule | - | reîncărcabile, refolosibile | unknown |
| aparat cu capsule | role capsule_machine | - | espressor cu capsule | unknown |
| filtru de apă | role coffee_water_filter / water_filter | - | cartuș filtrant, filtru anticalcar | unknown |
| AquaClean | water_filter = philips_aquaclean | - | CA6903/10, CA6903/22 | unknown |
| BRITA Intenza (Bosch, Siemens) | water_filter = bsh_intenza | - | TCZ7003, TZ70003 | unknown |
| BRITA Intenza+ (Philips, Saeco) | water_filter = philips_intenza | - | CA6702 | unknown |
| DLSC002 | water_filter = delonghi | - | SER3017 | unknown |
| CLARIS | water_filter = jura_claris | - | CLARIS Smart, Smart+, Blue, White, Pro | unknown |
| Krups Claris | water_filter = krups_claris | - | F088 | unknown |
| Pro Aqua | water_filter = melitta_pro_aqua | - | Melitta Pro Aqua | unknown |
| decalcifiant | role coffee_descaler | ml | soluție de decalcifiere, detartrant, anticalcar | unknown |
| tablete de curățare | role coffee_cleaner | - | pastile curățare, soluție curățare | unknown |
| râșniță | role coffee_grinder / burr_mm | mm | râșniță electrică, râșniță manuală, grinder | unknown |
| freze | role grinder_burr / burr_mm | mm | set freze, freze conice, freze plate, burr | unknown |
| pietre de măcinare | burr_mm | mm | mecanism de măcinare | unknown |
| filtre de hârtie | role coffee_paper_filter | buc | filtre cafea, filtre V60 | unknown |
| V60 01 / 02 / 03 | v60_size | - | VCF-01, VCF-02, mărimea 02 | unknown |
| AeroPress XL | aeropress_size = xl | - | filtre XL | unknown |
| dripper | role coffee_dripper | - | V60, Chemex, Kalita Wave | unknown |
| ibric moka | role moka_pot / induction | cești | espressor de aragaz, cafetieră italiană | unknown |
| inducție | induction / hob | - | plită cu inducție, compatibil inducție | unknown |
| aluminiu | not read (material, not induction) | - | ibric din aluminiu | unknown |
| cană de spumare | role milk_jug / milk_ml | ml | cană lapte, pitcher, cană latte art | unknown |
| espressor | role espresso_machine | - | espressor cu portafiltru, espressor automat, expresor | unknown |
