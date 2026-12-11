# Market terms: FDM 3D printing (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (Prusa Research, UltiMaker, Wikipedia: see `evidence/3dprint.json`), the v1 pack `3dprint` and
the way Romanian shops title 3D printing products. No v3 shop was crawled yet: the column «seen in» stays `unknown` until the first
build counts each term in 2 or more shops.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| filament_dia_mm | the filament diameter: 1,75 mm (most printers) or 2,85 mm (often called 3 mm) | title «1.75mm», spec «Diametru: 1,75 mm» |
| material | the plastic: PLA, PETG, ABS, ASA, PC, PA (nylon), TPU, PVA, HIPS, PP, PEEK | title «Filament PETG», spec «Material: PETG» |
| abrasive | fibres or pigments that wear a brass nozzle: CF, GF, kevlar, glow | title «PLA-CF», «PETG GF», «Glow» |
| hardened_required | the page says a hardened steel nozzle is required | «Duza din oțel călit este obligatorie» |
| print_temp_c | the print (nozzle) temperature range the filament maker gives | «Temperatura duzei: 190-220 °C» |
| bed_temp_c | the bed temperature range | «Temperatura patului: 50-60 °C» |
| min_nozzle_mm | the smallest nozzle the page allows | «duză de minim 0,6 mm» |
| nozzle_family | the nozzle mount family | «Duză E3D V6», «MK8», «Nextruder», «Revo» |
| resin_nm | the wavelength of a resin | «405 nm» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| filament | role filament | - | filamente, filament 3D, bobină filament | unknown |
| bobină | role filament / spool_g | g | bobina, rolă, spool | unknown |
| rezervă (refill) | role filament | g | refill, fără bobină | unknown |
| 1,75 mm | filament_dia_mm | mm | 1.75mm, 1,75mm, Ø1.75 | unknown |
| 2,85 mm | filament_dia_mm | mm | 2.85mm, 3.00 mm, «3 mm» | unknown |
| diametru filament | filament_dia_mm | mm | diametru, diametrul filamentului | unknown |
| PLA | material | - | PLA+, PLA Basic, PLA Matte, PLA Silk | unknown |
| PETG | material | - | PET-G, PET | unknown |
| ABS | material | - | ABS+, ABS-X | unknown |
| ASA | material | - | ASA-CF | unknown |
| PC | material | - | policarbonat, polycarbonate, PC Blend | unknown |
| nylon | material PA | - | PA, PA6, PA12, PAHT, poliamidă | unknown |
| TPU | material | - | flexibil, TPE, TPU 95A | unknown |
| PVA | material | - | BVOH, suport solubil | unknown |
| fibră de carbon | abrasive | - | CF, carbon fiber, PLA-CF, PETG-CF | unknown |
| fibră de sticlă | abrasive | - | GF, glass fiber, PA-GF | unknown |
| glow | abrasive | - | fosforescent, glow in the dark | unknown |
| abraziv | abrasive | - | filament abraziv | unknown |
| oțel călit | hardened_required / nozzle_material | - | oțel întărit, hardened steel | unknown |
| alamă | nozzle_material | - | brass | unknown |
| temperatura duzei | print_temp_c | °C | temperatura de printare, temperatura de imprimare, temperatura de extrudare | unknown |
| temperatura patului | bed_temp_c | °C | temperatura pat, temperatura mesei, bed temperature | unknown |
| duză | role print_nozzle | - | duze, nozzle, vârf | unknown |
| diametru duză | nozzle_mm | mm | 0.4mm, 0,4 mm, orificiu | unknown |
| E3D V6 | nozzle_family | - | V6, filet M6 | unknown |
| MK8 | nozzle_family | - | duză MK8 | unknown |
| Volcano | nozzle_family | - | duză Volcano | unknown |
| Nextruder | nozzle_family | - | duză Nextruder, MK4 | unknown |
| Revo | nozzle_family | - | E3D Revo, Revo Six | unknown |
| print core | nozzle_family ultimaker_core | - | AA 0.4, BB 0.4, CC 0.6 | unknown |
| hotend | role hotend | - | hot end, cap de printare | unknown |
| placă PEI | role build_plate | - | placă de printare, foaie PEI, pat de printare, build plate | unknown |
| texturată | role build_plate | - | textured PEI, satin, smooth | unknown |
| placă magnetică | role build_plate | - | foaie magnetică, flexibilă | unknown |
| ventilator | role printer_part | - | fan, cooler | unknown |
| termistor | role printer_part | - | thermistor, senzor temperatură | unknown |
| încălzitor | role printer_part | - | heater, cartuș încălzire | unknown |
| tub PTFE | role printer_part | - | bowden, tub teflon | unknown |
| extruder | role printer_part | - | roți extruder, kit extruder | unknown |
| incintă | role printer_enclosure / enclosed | - | carcasă, enclosure, cameră închisă | unknown |
| uscător filament | role filament_dryer | - | dryer, dry box, cutie uscare | unknown |
| rășină | role print_resin | - | rășină UV, resin, rășină standard | unknown |
| 405 nm | resin_nm | nm | 405nm, lungime de undă | unknown |
| imprimantă 3D | role printer_3d | - | imprimantă FDM, printer 3D | unknown |
| MSLA | print_tech resin | - | LCD, SLA, DLP | unknown |
| FDM | print_tech fdm | - | FFF | unknown |
