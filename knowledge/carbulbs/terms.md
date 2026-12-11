# Market terms: car light bulbs (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the ECE categories (HELLA, OSRAM, Wikipedia: see `evidence/carbulbs.json`) and the way Romanian shops
title car bulbs. No shop was crawled yet: the column «seen in» stays `unknown` until the first build counts each term in 2 or more shops.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| bulb_category | the ECE category of the bulb (R37 filament, R99 xenon). It fixes the cap: H7 = PX26d, H4 = P43t, P21W = BA15s, PY21W = BAU15s, W5W = W2.1x9.5d | title «Bec H7», spec «Soclu: H7» or «Tip bec: H7» |
| voltage_v | the rated voltage: 12 V (cars), 24 V (trucks, buses); LED pages often «12/24 V» or «9-32 V» | title «12V», spec «Tensiune: 12 V» |
| power_w | the nominal power; two figures for two filaments (H4 60/55 W: high / low beam) | title «55W», «60/55W» |
| canbus | an LED bulb made for cars that check their bulbs | «CANBUS», «CAN-BUS», «fără erori», «error free» |
| road_use | the page says the bulb is not approved for the road | «off-road», «neomologat», «nu este omologat» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| bec auto | role car_bulb | - | becuri auto, bec mașină | unknown |
| bec far | role car_bulb | - | bec faza scurtă, bec faza lungă | unknown |
| bec halogen | role car_bulb | - | halogen, lampă halogen | unknown |
| bec semnalizare | role car_bulb | - | becuri semnalizare, bec semnalizator | unknown |
| bec poziție | role car_bulb | - | lumini de poziție, bec pozitie | unknown |
| bec stop | role car_bulb | - | bec frână, stop/poziție | unknown |
| bec ceață | role car_bulb | - | proiector ceață, bec proiector | unknown |
| bec plafonieră | role car_bulb | - | bec interior, sofit | unknown |
| bec LED | role led_car_bulb | - | becuri LED, LED auto, led far | unknown |
| bec xenon | role xenon_bulb (with a D code only) | - | becuri xenon, HID | unknown |
| kit xenon | role hid_kit | - | kit HID, kit conversie xenon | unknown |
| decodor CAN-bus | role canbus_decoder | - | rezistență CAN-bus, anulator eroare, load resistor | unknown |
| adaptor bec LED | role car_part | - | suport bec, adaptor H7, soclu adaptor | unknown |
| balast xenon | role car_part | - | droser, igniter | unknown |
| H1 | bulb_category | - | H1 12V 55W, P14.5s | unknown |
| H3 | bulb_category | - | H3 PK22s | unknown |
| H4 | bulb_category | - | H4 60/55W, P43t | unknown |
| H7 | bulb_category | - | H7 55W, PX26d, h-7 | unknown |
| H8 | bulb_category | - | H8 35W, PGJ19-1 | unknown |
| H9 | bulb_category | - | H9 65W | unknown |
| H11 | bulb_category | - | H11 55W, PGJ19-2 | unknown |
| H15 | bulb_category | - | H15 55/15W | unknown |
| H16 | bulb_category | - | H16 19W | unknown |
| HB3 | bulb_category | - | 9005, HB3 60W | unknown |
| HB4 | bulb_category | - | 9006, HB4 51W | unknown |
| HIR2 | bulb_category | - | 9012 | unknown |
| H27W/1 | bulb_category | - | H27W/1, 880 | unknown |
| D1S | bulb_category | - | D1S 35W, xenon D1S | unknown |
| D2S | bulb_category | - | D2S 35W, D2R (reflector) | unknown |
| D3S | bulb_category | - | D3S, fără mercur | unknown |
| D4S | bulb_category | - | D4S, D4R | unknown |
| W5W | bulb_category | - | W5W, T10 (shape, not read), 501 | unknown |
| WY5W | bulb_category | - | WY5W portocaliu | unknown |
| P21W | bulb_category | - | P21W, 1156, BA15s | unknown |
| PY21W | bulb_category | - | PY21W, BAU15s, portocaliu | unknown |
| P21/5W | bulb_category | - | P21/5W, P21W/5W (round 2), 1157, BAY15d | unknown |
| W21W | bulb_category | - | W21W, 7440 | unknown |
| W21/5W | bulb_category | - | W21/5W, W21W/5W (round 2), 7443 | unknown |
| W16W | bulb_category | - | W16W, T15 | unknown |
| WY16W | bulb_category | - | WY16W portocaliu, W2.1x9.5d (round 2) | unknown |
| PW24W | bulb_category | - | PW24W, WP3.3x14.5-3 (round 2) | unknown |
| PWY24W | bulb_category | - | PWY24W portocaliu, WP3.3x14.5-4 (round 2) | unknown |
| H10W | none (two caps: ECE H10W/1 BAU9s, maker H10W BA9s; decisions N5) | - | H10W, BA9s, BAU9s | unknown |
| R5W | bulb_category | - | R5W, BA15s 5W | unknown |
| C5W | bulb_category | - | C5W, sofit 36 mm | unknown |
| T4W | bulb_category | - | T4W, BA9s | unknown |
| 12V | voltage_v | V | 12 V, 12 volți | unknown |
| 24V | voltage_v | V | 24 V, camion | unknown |
| 12/24V | voltage_v (both) | V | 12-24V, 9-32V, 10-30V, 12V și 24V | unknown |
| 12V - 32V | voltage_v (both) | V | 8-48V, 9-36V, 9-60V, 12-28V, 12-38 V, DC 9-36V (a range that holds 12 and 24; round 2) | unknown |
| 9-16V | voltage_v (12) | V | 9-18V, 9-22 V, 12-18V (a range below 24 V; round 2) | unknown |
| 12V DC | voltage_v (12) | V | DC 12V, 12VDC, 12 Vdc (round 2) | unknown |
| 55W | power_w | W | 55 W, putere 55W | unknown |
| 60/55W | power_w | W | 60/55 W, 60W/55W (first figure read) | unknown |
| 55W/bec | power_w | W | 55W/bec, 10W / 24V (watts, then the voltage; round 2) | unknown |
| 100W/set | none (a set total, not read) | W | 80W / pereche, 72W total, putere totală 90W (round 2) | unknown |
| CANBUS | canbus | - | CAN-BUS, can bus, fără erori, error free, fără eroare de bec ars, fără eroare în bord, «fare eroare» (round 2) | unknown |
| fără CAN-bus | canbus (no) | - | non canbus, non-canbus | unknown |
| off-road | road_use | - | neomologat, nu este omologat, doar pentru competiții | unknown |
| soclu | bulb_category (spec key) | - | tip soclu, tip bec, categorie bec | unknown |
| 6000K | none (colour temperature, no rule) | K | 4300K, 5000K, «xenon look», «efect xenon» (a halogen bulb) | unknown |
| lm | none (luminous flux, no rule) | lm | lumeni, 1500 lm | unknown |

## Traps
- «xenon» in the title of a halogen bulb («efect xenon», «Xenon Vision», «xenon look») is a tint, not a gas discharge bulb: only a D code makes a xenon bulb.
- «T10» and «sofit 36 mm» are shapes: they are never read as a category. Next to a code they do not hide it: «W5W/T10/501» and «C5W/Sofit» read W5W and C5W (round 2).
- «P21W/5W» and «W21W/5W» are the two-filament P21/5W and W21/5W: a slash followed by «5W» never leaves P21W or W21W.
- «12V - 32V» is a range (both), not «12V»: a 24 V truck must not get a block.
- «Sursa lumina» / «Tehnologie: Halogen» on an LED page names the headlamp it replaces: not read (decisions R2-6).
- «LED» in a title of a halogen bulb page («lumină albă ca LED») is rare; a title veto still moves it to `led_car_bulb`: check it at the first build.
- «P21W» contains «21W» and «W5W» contains «5W»: the power reader never reads a number glued to a letter.
