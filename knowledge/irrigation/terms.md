# Market terms: garden irrigation and watering (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the standards and maker pages (ISO 228-1, ISO 7-1, ISO 4427-2, Gardena, Rain Bird, Kärcher, Metabo, Wikipedia:
see `evidence/irrigation.json`), the v1 packs `irigatii` and `gardening` and the way Romanian shops title irrigation products. «seen in» = in how
many of the 12 built irrigation shops (i06, i08, i10, i11, i12, i14, i16, i17, i18, i19, i22, i23; newest build in store/shops, recounted
2026-12-11 after pack round 2) the term or one of its variants is written (title, categories, spec «key: value» lines and description of the
crawled rows, diacritics folded). **†** = seen in fewer than 2 shops: NOT COUNTED as a shop term; it stays a pattern of the pack. Terms
seen in 2+ shops: 58 of 64.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| pipe_od_mm | the OUTSIDE diameter of a PE pipe or a drip line (16, 20, 25, 32, 40, 50, 63 mm); a fitting is made for one | title «Teu 16 mm», «Cot compresiune 32 mm x 1"», spec «Diametru: 25 mm» |
| thread_in | the pipe thread size (G / BSP): 1/2", 3/4", 1", 1 1/4" (5/4"), 1 1/2" (6/4"), 2" | title «Niplu 3/4"», spec «Racord: 1"» |
| thread_gender | male (FE, filet exterior) or female (FI, filet interior) | title «FE», «FI», «filet interior» |
| thread_std | BSP / G (European, ISO 228 / ISO 7) or NPT (American) | «BSP», «G 3/4», «NPT» |
| hose_in | the garden hose class by its INNER diameter: 1/2" (12,5-13 mm), 15 mm, 16 mm, a bare 5/8" (15 or 16 mm), 3/4" (19 mm), 1" (25 mm) | «Furtun 1/2"», «Conector 13-15 mm» |
| valve_v | the solenoid voltage: 24 V AC (mains controller), 24 V DC, 24 V with no current written, or 9 V DC latching (battery controller) | «Electrovană 24V», «9V latching» |
| max_bar | the maximum pressure the page states | «Presiune maximă: 4 bar», «PN6» |
| work_bar | the working pressure range | «Presiune de lucru: 1-4 bar» |
| flow_lph | the flow of one dripper or sprinkler | «2 l/h», «600 l/h» |
| suction_m, head_m | a pump's suction height and maximum delivery head | «Înălțime aspirație: 8 m», «Înălțime refulare: 45 m» |

## Terms
| term | port | unit | variants | seen in shops |
|---|---|---|---|---|
| furtun de grădină | role garden_hose | - | furtun, furtun grădină, furtun flexibil | 11 |
| 1/2" (furtun) | hose_in | inch | 1/2 inch, 1/2 țol, 12,5 mm, 13 mm | 7 |
| 5/8" (furtun) | hose_in | inch | 5/8 inch (15 or 16 mm: read as a bare 5/8"); 15 mm and 16 mm are read apart | 4 |
| 3/4" (furtun) | hose_in | inch | 3/4 inch, 3/4 țol, 19 mm | 6 |
| diametru interior | hose_in | mm | diametru furtun, dimensiune furtun | 10 |
| diametru exterior | pipe_od_mm (pipe) / never a hose class | mm | Ø, D, OD | 11 |
| conector furtun | role hose_connector | - | racord furtun, cuplă furtun, ștuț | 6 |
| cuplă rapidă | role hose_connector | - | conector rapid, click, sistem click | 6 |
| reparator furtun | role hose_connector | - | mufă furtun, îmbinare furtun | 3 |
| stop apă † | role hose_connector | - | aqua stop, cu oprire apă | 0 |
| adaptor robinet | role tap_connector | - | racord robinet, conector robinet | 6 |
| pistol de stropit | role spray_gun | - | pistol udat, pistol apă | 6 |
| lance de stropit | role spray_gun | - | lance udat | 2 |
| tambur furtun | role hose_reel | - | cărucior furtun, derulator, suport furtun | 4 |
| țeavă PE | role pe_pipe / pipe_od_mm | mm | țeavă PEHD, PEID, polietilenă, LDPE, HDPE | 6 |
| PN6, PN10 | max_bar | bar | presiune nominală | 7 |
| layflat | role pe_pipe | - | lay flat, furtun plat | 5 |
| fiting compresiune | role pe_fitting | - | racord compresiune, cot compresiune, teu compresiune | 8 |
| colier de branșament | role pe_fitting | - | colier prindere, colier (de) branșare (the shops write «branșare») | 3 |
| niplu | role threaded_fitting | - | nipel, niplu dublu | 4 |
| mufă | role threaded_fitting | - | mufă filetată | 9 |
| reducție | role threaded_fitting | - | reductie, reducție FE-FI | 5 |
| olandez | role threaded_fitting | - | racord olandez | 6 |
| filet exterior (FE) | thread_gender | - | FE, tată, male, exterior filetat | 12 |
| filet interior (FI) | thread_gender | - | FI, mamă, female, interior filetat | 10 |
| țol | thread_in / hose_in | inch | țoli, inch, inci, " | 8 |
| 5/4" | thread_in | inch | 1 1/4", 1¼ | 5 |
| 6/4" | thread_in | inch | 1 1/2", 1½ | 8 |
| G 3/4 | thread_in / thread_std | inch | G3/4, BSP 3/4 | 2 |
| BSP | thread_std | - | BSPP, BSPT, ISO 228 | 4 |
| NPT † | thread_std | - | filet american, MPT, FPT | 0 |
| tub de picurare | role drip_line / pipe_od_mm | mm | tub picurare, furtun picurare, dripline | 9 |
| bandă de picurare | role drip_line | mm | bandă picurare, drip tape | 8 |
| distanță între picurătoare | drip_line (not read) | cm | pas, 20 cm, 30 cm | 9 |
| picurător | role dripper / flow_lph | l/h | picurători, dripper, autocompensant | 8 |
| microaspersor | role dripper | l/h | micro aspersor, micro sprinkler | 2 |
| minivană † | role drip_fitting | - | minivană bandă, robinet tub picurare | 1 |
| start conector | role drip_fitting | - | start, conector start, gromet | 4 |
| teu picurare | role drip_fitting / pipe_od_mm | mm | teu 16 mm, teu tub picurare | 6 |
| dop picurare | role drip_fitting | - | dop final, capăt de linie | 6 |
| aspersor | role sprinkler | - | aspersor rotativ, aspersor pop-up, aripă de ploaie | 11 |
| debit | flow_lph | l/h | l/h, l/oră, l/min | 11 |
| presiune de lucru | work_bar | bar | presiune funcționare, presiune recomandată | 11 |
| presiune maximă | max_bar | bar | presiune max, Pmax | 11 |
| electrovană | role irrigation_valve | - | electrovalvă, valvă solenoid, solenoid | 6 |
| 24 V AC | valve_v | V | 24 VAC, 24 V AC, 24 V c.a., 24 V~ (a bare «24V» names no current: `24v`) | 4 |
| 24 V DC † | valve_v | V | 24 VDC, 24 V DC, 24 V c.c. | 1 |
| 9 V latching | valve_v | V | 9V, bistabil, latching | 6 |
| programator irigații | role irrigation_controller | - | controler, controller, timer, temporizator | 8 |
| programator robinet | role irrigation_controller | - | timer robinet, programator cu baterii | 6 |
| filtru disc | role irrigation_filter | - | filtru cu discuri, filtru sită, hidrociclon | 2 |
| reductor de presiune | role pressure_reducer | - | regulator de presiune | 8 |
| pompă de suprafață | role garden_pump | - | pompă grădină, hidrofor, motopompă | 6 |
| pompă submersibilă | role garden_pump | - | pompă de puț, pompă de fântână | 5 |
| înălțime de aspirație † | suction_m | m | adâncime aspirație, aspirație max | 1 |
| înălțime de refulare | head_m | m | Hmax, înălțime pompare | 6 |
| kit irigare | role irrigation_kit | - | kit picurare, sistem complet | 6 |
| ½, ¾ (semne) | thread_in | inch | ½″, ¾”, 1½ inch, 1,5″ (= 1 1/2"), ’’ and ″ as inch marks | 4 |
| femelă / mascul | thread_gender | - | femelă, mascul, (F) / (M) after a size («G1/2(F)»), filet extern = male, filet intern = female | 5 |
| presiune de operare | work_bar | bar | presiune optimă, interval de operare, presiune lucru = 3-5 bari, 0,7 bar la 10,3 bar, între 2 și 4 bar | 6 |
| înălțime de descărcare | head_m | m | cap de evacuare max., înălțimea max de descărcare, (H-max) | 5 |
| absorbție | suction_m | m | cap de absorbție max., adâncime max de absorbție, adâncime aspirație: până la 9 m | 6 |
| adâncime de imersie † | never a port (trap) | m | adâncime maximă de imersie, scufundare: how deep a submersible pump may sit, never suction or head | 0 |
| D17 (17 mm) | pipe_od_mm: unknown | mm | D17, 17 mm: no maker source for a 17 mm class; stays unknown, never 16 | 8 |

## Traps
- «16 mm» on a hose page is usually the OUTER diameter of a 1/2" hose (16,9 mm): never a 5/8" class. Only the inner diameter keys and
  the title are read for the hose class.
- «17 mm» fittings are sold for the 16 mm OD drip line (Rain Bird). 17 mm is unknown, never a block against 16.
- «1/2"» on a hose is the inner diameter (about 13 mm); «1/2"» on a fitting is a G thread with an outer diameter of about 21 mm.
- «FI» is also a Romanian verb («a fi»): the gender is read from the title and the spec only, never from the description.
- A pump's «Înălțime maximă» can be the suction or the head: only the keys that say which are read.
- «Adâncime de imersie» (how deep a submersible pump may sit) is never the suction height or the head (round 2: `not_keys` and the pattern gap).
- «D17» / «17 mm» on a drip line or fitting: unknown, never a block and never 16 (no maker source for a 17 mm class).
