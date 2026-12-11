# Market terms: car light bulbs (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the ECE categories (HELLA, OSRAM, Wikipedia: see `evidence/carbulbs.json`) and the way Romanian shops
title car bulbs. «Seen in» (2026-12-11) = how many of the 12 built shops (l01-l04, l07, l09, l12-l14, l16-l18) show the term: a role term when
the word is in a page of a shop that has products of that role; a category, voltage, power, CAN-bus or road value when a product of the shop
carries it after the build (page or AI read); a written form (ranges, «/bec», set totals, K, lm, H10W, the spec key «soclu») when the text
of a page matches it. «fewer than 2» = a term kept from the maker sources, not yet seen in 2 shops.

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
| bec auto | role car_bulb | - | becuri auto, bec mașină | 6 |
| bec far | role car_bulb | - | bec faza scurtă, bec faza lungă | 5 |
| bec halogen | role car_bulb | - | halogen, lampă halogen | 8 |
| bec semnalizare | role car_bulb | - | becuri semnalizare, bec semnalizator | 7 |
| bec poziție | role car_bulb | - | lumini de poziție, bec pozitie | 5 |
| bec stop | role car_bulb | - | bec frână, stop/poziție | 6 |
| bec ceață | role car_bulb | - | proiector ceață, bec proiector | 3 |
| bec plafonieră | role car_bulb | - | bec interior, sofit | 7 |
| bec LED | role led_car_bulb | - | becuri LED, LED auto, led far | 9 |
| bec xenon | role xenon_bulb (with a D code only) | - | becuri xenon, HID | 9 |
| kit xenon | role hid_kit | - | kit HID, kit conversie xenon | 5 |
| decodor CAN-bus | role canbus_decoder | - | rezistență CAN-bus, anulator eroare, load resistor | 4 |
| adaptor bec LED | role car_part | - | suport bec, adaptor H7, soclu adaptor | 9 |
| balast xenon | role car_part | - | droser, igniter | 7 |
| H1 | bulb_category | - | H1 12V 55W, P14.5s | 8 |
| H3 | bulb_category | - | H3 PK22s | 4 |
| H4 | bulb_category | - | H4 60/55W, P43t | 6 |
| H7 | bulb_category | - | H7 55W, PX26d, h-7 | 8 |
| H8 | bulb_category | - | H8 35W, PGJ19-1 | 4 |
| H9 | bulb_category | - | H9 65W | 2 |
| H11 | bulb_category | - | H11 55W, PGJ19-2 | 6 |
| H15 | bulb_category | - | H15 55/15W | 4 |
| H16 | bulb_category | - | H16 19W | 2 (page text, review round 1) |
| HB3 | bulb_category | - | 9005, HB3 60W | 5 |
| HB4 | bulb_category | - | 9006, HB4 51W | 4 |
| HIR2 | bulb_category | - | 9012 | 4 |
| H27W/1 | bulb_category | - | H27W/1, 880 | 0 (fewer than 2) |
| D1S | bulb_category | - | D1S 35W, xenon D1S | 2 |
| D2S | bulb_category | - | D2S 35W, D2R (reflector) | 7 |
| D3S | bulb_category | - | D3S, fără mercur | 5 |
| D4S | bulb_category | - | D4S, D4R | 2 |
| W5W | bulb_category | - | W5W, T10 (shape, not read), 501 | 6 |
| WY5W | bulb_category | - | WY5W portocaliu | 0 (fewer than 2) |
| P21W | bulb_category | - | P21W, 1156, BA15s | 7 |
| PY21W | bulb_category | - | PY21W, BAU15s, portocaliu | 3 |
| P21/5W | bulb_category | - | P21/5W, P21W/5W (round 2), 1157, BAY15d | 5 |
| W21W | bulb_category | - | W21W, 7440 | 4 |
| W21/5W | bulb_category | - | W21/5W, W21W/5W (round 2), 7443 | 4 |
| W16W | bulb_category | - | W16W, T15 | 3 |
| WY16W | bulb_category | - | WY16W portocaliu, W2.1x9.5d (round 2) | 1 (fewer than 2) |
| PW24W | bulb_category | - | PW24W, WP3.3x14.5-3 (round 2) | 1 (fewer than 2) |
| PWY24W | bulb_category | - | PWY24W portocaliu, WP3.3x14.5-4 (round 2) | 1 (fewer than 2) |
| H10W | none (two caps: ECE H10W/1 BAU9s, maker H10W BA9s; decisions N5) | - | H10W, BA9s, BAU9s | 2 |
| R5W | bulb_category | - | R5W, BA15s 5W | 2 (page text, review round 1) |
| C5W | bulb_category | - | C5W, sofit 36 mm | 5 |
| T4W | bulb_category | - | T4W, BA9s | 0 (fewer than 2) |
| 12V | voltage_v | V | 12 V, 12 volți | 9 |
| 24V | voltage_v | V | 24 V, camion | 4 |
| 12/24V | voltage_v (both) | V | 12-24V, 9-32V, 10-30V, 12V și 24V | 6 |
| 12V - 32V | voltage_v (both) | V | 8-48V, 9-36V, 9-60V, 12-28V, 12-38 V, DC 9-36V (a range that holds 12 and 24; round 2) | 8 |
| 9-16V | voltage_v (12) | V | 9-18V, 9-22 V, 12-18V (a range below 24 V; round 2) | 2 |
| 12V DC | voltage_v (12) | V | DC 12V, 12VDC, 12 Vdc (round 2) | 2 |
| 55W | power_w | W | 55 W, putere 55W | 7 |
| 60/55W | power_w | W | 60/55 W, 60W/55W (first figure read) | 2 (page text, review round 1) |
| 55W/bec | power_w | W | 55W/bec, 10W / 24V (watts, then the voltage; round 2) | 3 |
| 100W/set | none (a set total, not read) | W | 80W / pereche, 72W total, putere totală 90W (round 2) | 3 |
| CANBUS | canbus | - | CAN-BUS, can bus, fără erori, error free, fără eroare de bec ars, fără eroare în bord, «fare eroare» (round 2) | 8 |
| fără CAN-bus | canbus (no) | - | non canbus, non-canbus | 2 (page text, review round 1) |
| off-road | road_use | - | neomologat, nu este omologat, doar pentru competiții | 5 |
| soclu | bulb_category (spec key) | - | tip soclu, tip bec, categorie bec | 5 |
| 6000K | none (colour temperature, no rule) | K | 4300K, 5000K, «xenon look», «efect xenon» (a halogen bulb) | 11 |
| lm | none (luminous flux, no rule) | lm | lumeni, 1500 lm | 6 |

## Traps
- «xenon» in the title of a halogen bulb («efect xenon», «Xenon Vision», «xenon look») is a tint, not a gas discharge bulb: only a D code makes a xenon bulb.
- «T10» and «sofit 36 mm» are shapes: they are never read as a category. Next to a code they do not hide it: «W5W/T10/501» and «C5W/Sofit» read W5W and C5W (round 2).
- «P21W/5W» and «W21W/5W» are the two-filament P21/5W and W21/5W: a slash followed by «5W» never leaves P21W or W21W.
- «12V - 32V» is a range (both), not «12V»: a 24 V truck must not get a block.
- «Sursa lumina» / «Tehnologie: Halogen» on an LED page names the headlamp it replaces: not read (decisions R2-6).
- «LED» in a title of a halogen bulb page («lumină albă ca LED») is rare; a title veto still moves it to `led_car_bulb`: check it at the first build.
- «P21W» contains «21W» and «W5W» contains «5W»: the power reader never reads a number glued to a letter.
