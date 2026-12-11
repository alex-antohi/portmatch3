# Market terms: garden irrigation and watering (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the standards and maker pages (ISO 228-1, ISO 7-1, ISO 4427-2, Gardena, Rain Bird, Kärcher, Metabo, Wikipedia:
see `evidence/irrigation.json`), the v1 packs `irigatii` and `gardening` and the way Romanian shops title irrigation products. No v3 shop
was crawled yet: the column «seen in» stays `unknown` until the first build counts each term in 2 or more shops.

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
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| furtun de grădină | role garden_hose | - | furtun, furtun grădină, furtun flexibil | unknown |
| 1/2" (furtun) | hose_in | inch | 1/2 inch, 1/2 țol, 12,5 mm, 13 mm | unknown |
| 5/8" (furtun) | hose_in | inch | 5/8 inch (15 or 16 mm: read as a bare 5/8"); 15 mm and 16 mm are read apart | unknown |
| 3/4" (furtun) | hose_in | inch | 3/4 inch, 3/4 țol, 19 mm | unknown |
| diametru interior | hose_in | mm | diametru furtun, dimensiune furtun | unknown |
| diametru exterior | pipe_od_mm (pipe) / never a hose class | mm | Ø, D, OD | unknown |
| conector furtun | role hose_connector | - | racord furtun, cuplă furtun, ștuț | unknown |
| cuplă rapidă | role hose_connector | - | conector rapid, click, sistem click | unknown |
| reparator furtun | role hose_connector | - | mufă furtun, îmbinare furtun | unknown |
| stop apă | role hose_connector | - | aqua stop, cu oprire apă | unknown |
| adaptor robinet | role tap_connector | - | racord robinet, conector robinet | unknown |
| pistol de stropit | role spray_gun | - | pistol udat, pistol apă | unknown |
| lance de stropit | role spray_gun | - | lance udat | unknown |
| tambur furtun | role hose_reel | - | cărucior furtun, derulator, suport furtun | unknown |
| țeavă PE | role pe_pipe / pipe_od_mm | mm | țeavă PEHD, PEID, polietilenă, LDPE, HDPE | unknown |
| PN6, PN10 | max_bar | bar | presiune nominală | unknown |
| layflat | role pe_pipe | - | lay flat, furtun plat | unknown |
| fiting compresiune | role pe_fitting | - | racord compresiune, cot compresiune, teu compresiune | unknown |
| colier de branșament | role pe_fitting | - | colier prindere | unknown |
| niplu | role threaded_fitting | - | nipel, niplu dublu | unknown |
| mufă | role threaded_fitting | - | mufă filetată | unknown |
| reducție | role threaded_fitting | - | reductie, reducție FE-FI | unknown |
| olandez | role threaded_fitting | - | racord olandez | unknown |
| filet exterior (FE) | thread_gender | - | FE, tată, male, exterior filetat | unknown |
| filet interior (FI) | thread_gender | - | FI, mamă, female, interior filetat | unknown |
| țol | thread_in / hose_in | inch | țoli, inch, inci, " | unknown |
| 5/4" | thread_in | inch | 1 1/4", 1¼ | unknown |
| 6/4" | thread_in | inch | 1 1/2", 1½ | unknown |
| G 3/4 | thread_in / thread_std | inch | G3/4, BSP 3/4 | unknown |
| BSP | thread_std | - | BSPP, BSPT, ISO 228 | unknown |
| NPT | thread_std | - | filet american, MPT, FPT | unknown |
| tub de picurare | role drip_line / pipe_od_mm | mm | tub picurare, furtun picurare, dripline | unknown |
| bandă de picurare | role drip_line | mm | bandă picurare, drip tape | unknown |
| distanță între picurătoare | drip_line (not read) | cm | pas, 20 cm, 30 cm | unknown |
| picurător | role dripper / flow_lph | l/h | picurători, dripper, autocompensant | unknown |
| microaspersor | role dripper | l/h | micro aspersor, micro sprinkler | unknown |
| minivană | role drip_fitting | - | minivană bandă, robinet tub picurare | unknown |
| start conector | role drip_fitting | - | start, conector start, gromet | unknown |
| teu picurare | role drip_fitting / pipe_od_mm | mm | teu 16 mm, teu tub picurare | unknown |
| dop picurare | role drip_fitting | - | dop final, capăt de linie | unknown |
| aspersor | role sprinkler | - | aspersor rotativ, aspersor pop-up, aripă de ploaie | unknown |
| debit | flow_lph | l/h | l/h, l/oră, l/min | unknown |
| presiune de lucru | work_bar | bar | presiune funcționare, presiune recomandată | unknown |
| presiune maximă | max_bar | bar | presiune max, Pmax | unknown |
| electrovană | role irrigation_valve | - | electrovalvă, valvă solenoid, solenoid | unknown |
| 24 V AC | valve_v | V | 24 VAC, 24 V AC, 24 V c.a., 24 V~ (a bare «24V» names no current: `24v`) | unknown |
| 24 V DC | valve_v | V | 24 VDC, 24 V DC, 24 V c.c. | unknown |
| 9 V latching | valve_v | V | 9V, bistabil, latching | unknown |
| programator irigații | role irrigation_controller | - | controler, controller, timer, temporizator | unknown |
| programator robinet | role irrigation_controller | - | timer robinet, programator cu baterii | unknown |
| filtru disc | role irrigation_filter | - | filtru cu discuri, filtru sită, hidrociclon | unknown |
| reductor de presiune | role pressure_reducer | - | regulator de presiune | unknown |
| pompă de suprafață | role garden_pump | - | pompă grădină, hidrofor, motopompă | unknown |
| pompă submersibilă | role garden_pump | - | pompă de puț, pompă de fântână | unknown |
| înălțime de aspirație | suction_m | m | adâncime aspirație, aspirație max | unknown |
| înălțime de refulare | head_m | m | Hmax, înălțime pompare | unknown |
| kit irigare | role irrigation_kit | - | kit picurare, sistem complet | unknown |

## Traps
- «16 mm» on a hose page is usually the OUTER diameter of a 1/2" hose (16,9 mm): never a 5/8" class. Only the inner diameter keys and
  the title are read for the hose class.
- «17 mm» fittings are sold for the 16 mm OD drip line (Rain Bird). 17 mm is unknown, never a block against 16.
- «1/2"» on a hose is the inner diameter (about 13 mm); «1/2"» on a fitting is a G thread with an outer diameter of about 21 mm.
- «FI» is also a Romanian verb («a fi»): the gender is read from the title and the spec only, never from the description.
- A pump's «Înălțime maximă» can be the suction or the head: only the keys that say which are read.
