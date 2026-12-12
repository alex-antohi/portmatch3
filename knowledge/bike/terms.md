# Market terms: bicycle parts (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker and reference pages (Park Tool, Schwalbe, SRAM, ENVE, White Industries, Sheldon Brown: see
`evidence/bike.json`), the v1 pack `bike` and the way Romanian shops title bicycle parts. Round 2 (2026-12-11): the column «seen in»
counts the built shops (12 bike shops, ids b01-b16 in the data folder) whose titles, spec tables or descriptions use the term (a
regex over the folded text; a scratch count, not a test). «0 / 1 shops» = rare: keep the term, but do not build a case on it alone.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| bsd | the ISO / ETRTO bead seat diameter of a tyre, tube or rim | «47-622», «28/47-622», «700x35C» |
| tyre_width_mm | the tyre width (first ETRTO number) | «37-622», «700x25C» |
| tube_width_mm | the tyre widths a tube is for | «Cameră 28/47-622» |
| valve / rim_valve | the tube valve and the rim valve hole | «valvă Presta», «AV 40 mm», «DV» |
| speeds | the number of rear cogs (chain, cassette) | «11 viteze», «6/7/8v» |
| freehub | the freehub body a cassette needs | «Micro Spline», «XD», «corp HG» |
| rotor_mount, rotor_mm | the brake rotor mount and diameter | «Center Lock 160 mm», «6 șuruburi» |
| bb_shell, bb_width | the bottom bracket shell standard and width | «BSA 68/73 mm», «BB92», «PF30» |
| spindle | the crank spindle the bottom bracket takes | «Hollowtech II», «DUB», «ax pătrat» |
| seatpost_mm / seat_tube_mm | the seatpost diameter | «Tijă de șa 27,2 mm» |
| bar_clamp_mm | the bar diameter at the stem clamp | «Ghidon 31,8 mm», «Pipă 31.8» |
| steerer_mm | the fork steerer the stem clamps | «1 1/8"», «28,6 mm» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| cameră | role bike_tube | - | camera, camere, cameră de aer, camera bicicleta | 12 shops |
| anvelopă | role bike_tyre | - | anvelopa, anvelope, cauciuc | 12 shops |
| ETRTO | bsd | mm | etrto, marime ETRTO, ISO | 8 shops |
| 47-622 | bsd / tyre_width_mm | mm | 47-622, 47 - 622, (47-622) | 12 shops |
| 28/47-622 | tube_width_mm / bsd | mm | 28/47-622, 40/47-622, 47/57-559 | 11 shops |
| 700C | bsd (= 622) | mm | 700x25C, 700 x 35c, 700c | 11 shops |
| 28" / 28 inch | not read (622 or 635) | - | 28x1.75, 28 x 1 3/8, 28 toli | 11 shops |
| 26" | not read (559, 571, 584, 590, 597) | - | 26x1.95, 26 inch | 12 shops |
| 29" / 29er | not read now (open question) | - | 29x2.25, 29 inch | 12 shops |
| 27,5" / 650B | not read now (open question) | - | 27.5x2.2, 650B | 11 shops |
| valvă Presta | valve presta | - | presta, FV, SV, valvă franceză, Sclaverand | 11 shops |
| valvă auto | valve schrader | - | AV, Schrader, valvă auto, valvă de mașină | 11 shops |
| valvă Dunlop | valve dunlop | - | DV, Dunlop, Woods | 10 shops |
| lungime valvă | not a fit port | mm | valvă 40 mm, 60 mm, 80 mm | 7 shops |
| lanț | role bike_chain | - | lant, lanțuri, lant bicicleta | 11 shops |
| zale | not a fit port (chain length) | - | 116 zale, 118 zale, 126 zale | 9 shops |
| zală rapidă | no role (master link) | - | zala rapida, missing link, quick link | 7 shops |
| viteze | speeds | - | 11 viteze, 11v, 11 vit., 11s, 11-speed | 12 shops |
| 6/7/8 viteze | speeds c678 | - | 6/7/8v, 7/8 viteze, 8 viteze | 12 shops |
| Flattop | speeds flattop (12 viteze SRAM) | - | Flat Top | 1 shop (rare) |
| T-Type | speeds t_type (12 viteze SRAM) | - | T Type, Transmission | 4 shops |
| casetă | role bike_cassette | - | caseta, casete, pinioane, pinioane spate | 12 shops |
| pinion filetat | role bike_freewheel | - | pinioane filetate, liberă, freewheel | 8 shops |
| corp liber | freehub | - | freehub, corp pinioane, nucă | 4 shops |
| HG | freehub hg | - | Hyperglide, corp HG, Shimano HG | 6 shops |
| Micro Spline | freehub microspline | - | MicroSpline, micro-spline | 3 shops |
| XD / XDR | freehub xd / xdr | - | XD driver, XD-R | 3 shops |
| Hyperglide+ | not read (12-speed Shimano, body not named) | - | HG+ | 0 shops (rare) |
| disc frână | role bike_brake_rotor | - | disc de frână, rotor, disc frana | 11 shops |
| Center Lock | rotor_mount centerlock | - | CenterLock, Centre Lock, CL | 10 shops |
| 6 șuruburi | rotor_mount six_bolt | - | 6 bolt, 6 găuri, IS 6 | 10 shops |
| plăcuțe frână | role bike_brake_pad | - | placute, saboți, placute frana disc | 12 shops |
| monobloc | role bike_bottom_bracket | - | butuc pedalier, bottom bracket, BB-MT501 | 12 shops |
| BSA | bb_shell bsa | - | filet englezesc, BSA 68/73, 1.37x24 | 11 shops |
| ITA | bb_shell ita | - | filet italian, 36x24 | 3 shops |
| BB92 / BB86 | bb_shell pf41, bb_width | mm | Press Fit 92, PF92, BB86 | 3 shops |
| PF30 | bb_shell pf46 | - | Press Fit 30, BB386EVO, BBright | 2 shops |
| BB30 | bb_shell bb30 | - | BB30A | 4 shops |
| T47 | bb_shell t47 | - | T 47 | 1 shop (rare) |
| lățime carcasă | bb_width | mm | 68 mm, 73 mm, 68/73 | 11 shops |
| angrenaj | role bike_crankset | - | pedalier, angrenaje, FC-M6100 | 12 shops |
| Hollowtech II | spindle 24 | mm | ax 24 mm, Hollowtech 2 | 8 shops |
| DUB | spindle dub | mm | 28,99 mm | 4 shops |
| ax pătrat | spindle square | - | square taper, JIS, patrat | 12 shops |
| tijă de șa | role bike_seatpost | - | tija sa, tija de sa, tijă telescopică | 11 shops |
| 27,2 mm | seatpost_mm | mm | 27.2, Ø27,2 | 9 shops |
| 31,6 mm | seatpost_mm | mm | 31.6, Ø31,6 | 8 shops |
| ghidon | role bike_handlebar | - | ghidon MTB, ghidon cursiera, ghidon oraș | 12 shops |
| 31,8 mm | bar_clamp_mm | mm | 31.8, oversize | 12 shops |
| 25,4 mm | bar_clamp_mm | mm | 25.4 | 9 shops |
| pipă | role bike_stem | - | pipa ghidon, pipă de ghidon | 10 shops |
| 1 1/8" | steerer_mm 28.6 | mm | 1-1/8, 1 1/8 inch, 28,6 mm | 12 shops |
| 1,5" | steerer_mm 38.1 | mm | 1.5", 1 1/2" | 7 shops |
| shim | not a port (adapter sleeve) | - | adaptor, reducție, bucșă | 5 shops |
| colier șa | no role (seat clamp) | mm | colier tija sa 31.8, clemă | 11 shops |
| mansoane | no role (grips) | - | mânere, grips | 12 shops |

## Round 2 terms (2026-12-11, from the built shops)
| term | port | unit | variants | seen in | note |
|---|---|---|---|---|---|
| 650C | bsd (= 571) | mm | 650x18/25C, 650x23C, 650C | 1 shop (rare) | round 2: read as ISO 571 (Park Tool, Sheldon Brown); never 584 |
| S60 / A40 / D26 | valve presta / schrader / dunlop | - | S42, S60, S80, A34, A40, D26, D40 | 8 shops | Continental valve codes (maker catalogue) |
| AV13 / SV15 | valve (Schwalbe item codes) | - | AV13F, SV16, SV19 | 9 shops | AV = Schrader, SV = Presta only next to «Schwalbe»; a bare SV is not read |
| Octalink | spindle octalink | - | Octalink, BB-ES25 | 6 shops | axle length not read: unknown on a Hollowtech II frame |
| MegaExo | not read (no maker page read) | - | MegaExo 24 | 2 shops | stays unknown |
| Press Fit | bb_shell only with a width (89,5 / 92) | mm | Press Fit 92, Shimano Press-Fit, Press Fit 86.5 | 8 shops | «86,5» alone is PF41 or PF46: not read |
| 68x113 | bb_width 68 (shell x axle) | mm | 68x113, 68x122.5, 73x118 | 4 shops | the second number is the axle length |
| ISIS | spindle isis | - | ISIS Drive | 5 shops | axle length not read |
| baieu / tubular | role bike_tubular (no fit rule) | - | baieu, anvelopa tubulara, tubular | 6 shops | needs a tubular rim: always unknown |
| Balon [mm] | tyre_width_mm (spec key) | mm | Balon [mm]: 28 | 4 shops | a clean number in that spec key only |
| pinion pe casetă | role bike_cassette | - | pinion casetat, pinion de 9V pe caseta | 2 shops | cassette (not freewheel) |
| bloc pinioane | role bike_cassette | - | bloc de pinioane pe caseta | 5 shops |  |
| anvelopă moto / scuter | out of scope (uncertain) | - | moto, scuter, trotinetă, ATV, roabă, cărucior | 10 shops | not a bicycle part |
| 120/90-17 | out of scope (motorcycle size) | - | 3.00-10, 120/90-17, TR4 | 3 shops | not an ETRTO bicycle size |
| cheie / extractor | out of scope (tools) | - | cheie monobloc, extractor pinioane, sculă | 12 shops | a tool is not the part it removes |
| foaie angrenaj | out of scope (chainrings) | - | foaie, coroană, chainring | 9 shops | no fit port read; review queue |
| braț pedalier | out of scope (crank arms) | - | braț, brațe pedalier | 7 shops | review queue |
| pipă cu pană (quill) | out of scope (threaded quill stems) | - | pipă filetată, cu pană, quill, 22,2 mm | 1 shop (rare) | a quill stem never fits a threadless steerer |
| A-head | role bike_stem (threadless) | - | A-head, Ahead | 9 shops |  |
| tijă telescopică / dropper | role bike_seatpost | - | dropper, tijă reglabilă | 5 shops | a dropper cartridge alone is out of scope |
| tubeless | not a fit port | - | tubeless, TLE, TLR, TL | 12 shops |  |
| pliabil / sârmă | not a fit port (bead) | - | pliabilă, foldabil, sârmă | 12 shops |  |
| TPI | not a fit port | - | 60 TPI, 120 TPI | 11 shops |  |
| antipană | not a fit port | - | antipană, Puncture Protection, ShieldWall | 11 shops |  |
| bandă jantă | out of scope (rim tape) | - | bandă de jantă, fond de jantă | 6 shops | not a tube |
| pedale SPD / cleat | out of scope (pedals, cleats) | - | SPD, cleat, KEO | 9 shops | never a brake pad |
| lanternă / lanțișor | out of scope | - | lanternă, lanțișor | 2 shops | not a chain |
| ax 24 mm | spindle 24 | mm | ax 24 mm, Hollowtech (24 mm), spindle diameter 24 mm | 3 shops (recount 2026-12-12; one of them is a SRAM GXP «24 mm» side, not a 24 mm spindle) | the same port as the Hollowtech II row; most shops write «Hollowtech II», not the axle diameter |
| centerlock (scris greșit) | rotor_mount centerlock | - | centerlook, center-lock | 1 shop (rare) | a misspelling read by the pattern |
