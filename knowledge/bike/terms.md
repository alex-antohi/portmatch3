# Market terms: bicycle parts (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker and reference pages (Park Tool, Schwalbe, SRAM, ENVE, White Industries, Sheldon Brown: see
`evidence/bike.json`), the v1 pack `bike` and the way Romanian shops title bicycle parts. No v3 shop was crawled yet: the column
«seen in» stays `unknown` until the first build counts each term in 2 or more shops.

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
| cameră | role bike_tube | - | camera, camere, cameră de aer, camera bicicleta | unknown |
| anvelopă | role bike_tyre | - | anvelopa, anvelope, cauciuc | unknown |
| ETRTO | bsd | mm | etrto, marime ETRTO, ISO | unknown |
| 47-622 | bsd / tyre_width_mm | mm | 47-622, 47 - 622, (47-622) | unknown |
| 28/47-622 | tube_width_mm / bsd | mm | 28/47-622, 40/47-622, 47/57-559 | unknown |
| 700C | bsd (= 622) | mm | 700x25C, 700 x 35c, 700c | unknown |
| 28" / 28 inch | not read (622 or 635) | - | 28x1.75, 28 x 1 3/8, 28 toli | unknown |
| 26" | not read (559, 571, 584, 590, 597) | - | 26x1.95, 26 inch | unknown |
| 29" / 29er | not read now (open question) | - | 29x2.25, 29 inch | unknown |
| 27,5" / 650B | not read now (open question) | - | 27.5x2.2, 650B | unknown |
| valvă Presta | valve presta | - | presta, FV, SV, valvă franceză, Sclaverand | unknown |
| valvă auto | valve schrader | - | AV, Schrader, valvă auto, valvă de mașină | unknown |
| valvă Dunlop | valve dunlop | - | DV, Dunlop, Woods | unknown |
| lungime valvă | not a fit port | mm | valvă 40 mm, 60 mm, 80 mm | unknown |
| lanț | role bike_chain | - | lant, lanțuri, lant bicicleta | unknown |
| zale | not a fit port (chain length) | - | 116 zale, 118 zale, 126 zale | unknown |
| zală rapidă | no role (master link) | - | zala rapida, missing link, quick link | unknown |
| viteze | speeds | - | 11 viteze, 11v, 11 vit., 11s, 11-speed | unknown |
| 6/7/8 viteze | speeds c678 | - | 6/7/8v, 7/8 viteze, 8 viteze | unknown |
| Flattop | speeds flattop (12 viteze SRAM) | - | Flat Top | unknown |
| T-Type | speeds t_type (12 viteze SRAM) | - | T Type, Transmission | unknown |
| casetă | role bike_cassette | - | caseta, casete, pinioane, pinioane spate | unknown |
| pinion filetat | role bike_freewheel | - | pinioane filetate, liberă, freewheel | unknown |
| corp liber | freehub | - | freehub, corp pinioane, nucă | unknown |
| HG | freehub hg | - | Hyperglide, corp HG, Shimano HG | unknown |
| Micro Spline | freehub microspline | - | MicroSpline, micro-spline | unknown |
| XD / XDR | freehub xd / xdr | - | XD driver, XD-R | unknown |
| Hyperglide+ | not read (12-speed Shimano, body not named) | - | HG+ | unknown |
| disc frână | role bike_brake_rotor | - | disc de frână, rotor, disc frana | unknown |
| Center Lock | rotor_mount centerlock | - | CenterLock, Centre Lock, CL | unknown |
| 6 șuruburi | rotor_mount six_bolt | - | 6 bolt, 6 găuri, IS 6 | unknown |
| plăcuțe frână | role bike_brake_pad | - | placute, saboți, placute frana disc | unknown |
| monobloc | role bike_bottom_bracket | - | butuc pedalier, bottom bracket, BB-MT501 | unknown |
| BSA | bb_shell bsa | - | filet englezesc, BSA 68/73, 1.37x24 | unknown |
| ITA | bb_shell ita | - | filet italian, 36x24 | unknown |
| BB92 / BB86 | bb_shell pf41, bb_width | mm | Press Fit 92, PF92, BB86 | unknown |
| PF30 | bb_shell pf46 | - | Press Fit 30, BB386EVO, BBright | unknown |
| BB30 | bb_shell bb30 | - | BB30A | unknown |
| T47 | bb_shell t47 | - | T 47 | unknown |
| lățime carcasă | bb_width | mm | 68 mm, 73 mm, 68/73 | unknown |
| angrenaj | role bike_crankset | - | pedalier, angrenaje, FC-M6100 | unknown |
| Hollowtech II | spindle 24 | mm | ax 24 mm, Hollowtech 2 | unknown |
| DUB | spindle dub | mm | 28,99 mm | unknown |
| ax pătrat | spindle square | - | square taper, JIS, patrat | unknown |
| tijă de șa | role bike_seatpost | - | tija sa, tija de sa, tijă telescopică | unknown |
| 27,2 mm | seatpost_mm | mm | 27.2, Ø27,2 | unknown |
| 31,6 mm | seatpost_mm | mm | 31.6, Ø31,6 | unknown |
| ghidon | role bike_handlebar | - | ghidon MTB, ghidon cursiera, ghidon oraș | unknown |
| 31,8 mm | bar_clamp_mm | mm | 31.8, oversize | unknown |
| 25,4 mm | bar_clamp_mm | mm | 25.4 | unknown |
| pipă | role bike_stem | - | pipa ghidon, pipă de ghidon | unknown |
| 1 1/8" | steerer_mm 28.6 | mm | 1-1/8, 1 1/8 inch, 28,6 mm | unknown |
| 1,5" | steerer_mm 38.1 | mm | 1.5", 1 1/2" | unknown |
| shim | not a port (adapter sleeve) | - | adaptor, reducție, bucșă | unknown |
| colier șa | no role (seat clamp) | mm | colier tija sa 31.8, clemă | unknown |
| mansoane | no role (grips) | - | mânere, grips | unknown |
