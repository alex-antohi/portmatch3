# Market principles (car light bulbs)

These are rules for the WHOLE market (every shop of `carbulbs`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the bulb part of the v1 pack `auto` and new research. Nothing below is decided by
Alex yet: the prudent verdict is used until he decides. Sources are in `evidence/carbulbs.json` (quote ids in the last column).

## Principles
| id | principle | standard | rule ids | basis | quotes |
|---|---|---|---|---|---|
| B1 | A bulb fits only a holder of the same category (H7 into H7). The category fixes the cap; other caps do not enter. Xenon generations D1/D2 and D3/D4 are not interchangeable | ECE R37 (filament), ECE R99 (gas discharge), IEC 60061 (caps) | `bulb_category` | standard (block) | hella_category, wiki_cap, hella_xenon_gen |
| B2 | A bulb is made for one rated voltage (12 V car, 24 V truck); a page that writes «12/24 V» or a range that holds both («9-32 V», «12V - 32V», «8-48 V») fits both; a range up to 23 V («9-16 V») is a 12 V bulb | ECE R37 (rated voltage marking) | `bulb_voltage` | standard (block) | hella_voltage, osram_24v |
| B3 | A 24 V bulb when the buyer gave no voltage: a warning, never a block | none (practice) | `voltage_24_note` | practice (warn) | osram_24v |
| B4 | More watts than the original bulb: a warning (heat on the headlamp and the wiring); fewer watts (LED) fits | ECE R37 category sheets (nominal power) | `bulb_power` | practice (warn) | wiki_power |
| B5 | An LED replacement for a halogen headlamp bulb is legal only for the car models of the maker list | ECE R37 / maker approval per vehicle | `led_road_approval` | standard (warn only: no model list kind in v3) | osram_led_approval |
| B6 | An LED bulb in a car that checks its bulbs (CAN-bus): CAN-bus on the page = fits; «fără CAN-bus» = warning; not written = unknown | none (practice) | `led_canbus` | practice (warn) | osram_canbus |
| B7 | A xenon conversion kit in a halogen headlamp: the headlamp loses its approval | ECE R48 / R98 (not read yet) | `hid_kit_legal` | standard (warn only: one source) | wiki_hid_retrofit |
| B8 | A page that writes «off-road», «neomologat», «nu este omologat»: a warning for road use | ECE R37 / R112 approval | `offroad_only` | standard (warn) | osram_offroad |
| B9 | A xenon bulb needs a ballast and a xenon headlamp; a halogen headlamp does not run it | physics of gas discharge lamps | `xenon_ballast` | physical (block) | hella_ballast, wiki_hid_ballast |
| B10 | A CAN-bus decoder is needed only on a car that checks its bulbs | none (practice) | `decoder_need` | practice (warn / unknown) | osram_resistors |
| B11 | An adapter, holder, ballast or cable made for some car models: unknown, read the list of the page | maker lists | `model_part` | list (unknown, never a block) | osram_accessories |

Block rules: `bulb_category`, `bulb_voltage` (standard) and `xenon_ballast` (physical). Each cites two independent domains, at least one a
lamp maker (HELLA, OSRAM). No block rule rests on practice, premise or an assumed tolerance: `bulb_power` has no tolerance and only warns.

## The v1 bulb rules (pack `auto`, levers/pachete/auto.json)
The v1 pack had ONE bulb engine rule and one graph rule; the voltage and power ports had no engine rule.

| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `bulb_base` (enum_fit, basis list, quote p.t, 4 values H7/H4/H11/HB3) | the bulb base against the car's base | **changed** to `bulb_category` (basis standard, 47 ECE categories) | the source was «unverified» (graph rule r183, pattern P17 model list). The category is a standard (ECE R37 / R99, caps IEC 60061, quotes hella_category and wiki_cap), not a page list, so it is a standard rule; the enum grew from 4 to 47 values (headlamp, signal, interior, xenon) |
| r183 (graph, «enum match car_bulb.base == car_vehicle socket base», severity warn) | same relation in the v1 graph | **kept** as `bulb_category` | severity now comes from the basis (standard = block) |
| port `voltage_v` (fit eq_nominal, tolerance assumed, severity «suggest») and the v1 tester issue «Un bec de 24 V într-o mașină de 12 V nu trebuie să treacă» | no engine rule | **changed** into `bulb_voltage` (block) and `voltage_24_note` (warn) | two maker sources (hella_voltage, osram_24v); the assumed tolerance is gone (an enum, no tolerance) |
| port `power_w` (fit eq_nominal, tolerance assumed) | no engine rule | **changed** into `bulb_power` (warn) | equal power is not required (an LED draws less); the margin above has no source, so it warns |
| port `socket_base` vocabulary E27, E14, GU10, G9, GU5.3, B22, G4, R7s, «LED incorporat» | home lamp caps shared with the `home` domain | **dropped** | not car bulbs; they belong to a home lighting market |
| intent `auto.wipers_and_bulbs` | wipers and bulbs for one car | **changed** to `carbulbs.replace_bulb` (bulbs and the CAN-bus decoder) | wipers are another market |
| v1 known gap «bulb.socket_base == car.bulb_base -> [car.bulb_base]» | the car table had no bulb base | **kept** as a known gap | the buyer types the category (no car table in v3) |

Nothing of the v1 bulb part was refuted. The v1 evidence notes (`evidence/auto.json`, `INFIRMATE.md`) hold no bulb source.

## Left out (no v3 kind or no source)
- A car model list for LED retrofits and adapters (v1 kind `model_list`): no v3 kind (RULE_KINDS.md P2c). `led_road_approval` warns and `model_part` stays unknown.
- Colour temperature (K) of headlamp bulbs: no source yet (known gap).
- Xenon ballast generations (85 V for D1/D2, 42 V for D3/D4) for a ballast product: ballasts are `car_part`, no rule.

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | `hid_kit_legal`: block or warn? | warn (one source) | (a) keep warn, (b) block after a second source (ECE R48 text or a maker statement) |
| N2 | «T10» alone on an LED page | unknown (T10 is a shape: W5W or W3W) | (a) keep, (b) read «T10» as W5W |
| N3 | An LED page that writes no CAN-bus, for a car with CAN-bus | unknown | (a) keep, (b) warn |
| N4 | A page that names two categories («H4 / H7», a universal kit) | unknown (a conflict) | (a) keep, (b) a list port with a `host_list` rule |
| N5 | «H10W» alone on a page | unknown (ECE H10W/1 has cap BAU9s; the HELLA catalogue sells «H10W» with cap BA9s) | (a) keep, (b) add H10W/1 read from «H10W/1» or «H10W» + «BAU9s» after a live ECE or maker page |

## Round 2 (the AI answers of 11 real shops, 2026-12-11)
| id | item | decision | why |
|---|---|---|---|
| R2-1 | category codes next to a slash («W5W/T10/501», «PY21W/BAU15S», «C5W/Sofit», «T10/W5W») | read: a slash before or after a code is fine; a slash followed by «5W» (or 1-5 W) makes another category, so «P21W/5W» = P21/5W and «W21W/5W» = W21/5W, never P21W / W21W; «P21W/4W» (P21/4W, not in the enum) stays unknown | two codes in one text («H4/H7», «D2S/D2R», «R5W/R10W») are a conflict = unknown, as before (N4) |
| R2-2 | new categories WY16W, PW24W, PWY24W | added to `bulb_category` (enum, labels, regexes) | each has an OSRAM page with the field «ECE category» (evidence `osram_wy16w`, `osram_pw24w`); WY16W has the W16W cap but amber light, PWY24W another cap than PW24W: separate values. H10W: not added (N5) |
| R2-3 | voltage ranges and DC/AC | a range from 6-12 V up to 24-60 V = `both` («12V - 32V», 8-48, 9-36, 9-60, 12-28, 12-38 V); up to 13-23 V = `12` (9-16, 9-18, 9-22, 12-18 V); «DC 12V», «12V DC», «12VDC» = 12. «12V» followed by «- 32V» is no longer read as 12 (that gave a false block for a 24 V truck) | B2: a page range that holds both rated voltages fits both. A range that holds 24 but not 12 («18-32V») or goes past 60 V is not read (unknown, never a block). Checked on `bulb_voltage` and `voltage_24_note`: `both` is the wildcard, so a 12 V car and a 24 V truck both fit; a 12-only range blocks a 24 V truck (standard, correct) |
| R2-4 | power «55W/bec», «10W / 24V», set totals | read: a slash after the watts blocks only another watt figure («60W/55W» = 60, H4 style); «100W/set», «80W / pereche», «72W total», «putere totala 90W» are not read (a set total is never the power per bulb) | B4 (warn only). A spec line «Putere totala: 50W» is still read: known gap (engine) |
| R2-5 | CAN-bus words «fără eroare de bec ars», «fără erori», «fără eroare în bord», «fare eroare» | read as `canbus = yes` | the words name the bulb-out warning a CAN-bus car shows (B6, practice, warn only); open question for a negated sentence |
| R2-6 | `light_source` carried by the shop keys «Sursa lumina», «Tehnologie» | left out: not read on a product, not in `port_optional` | `light_source` is a buyer port (the headlamp: halogen or xenon) for `xenon_ballast`; the product side is already the role (car_bulb, led_car_bulb, xenon_bulb). On an LED page «Tehnologie: Halogen» often names the headlamp it replaces, so a product value would mix the bulb and the car; a value-only port would add nothing the role does not give |

## Before the review (2026-12-11; the false-fit pattern of other markets and wrong roles on the real builds)
| id | item | decision | why |
|---|---|---|---|
| B-1 | household 230 V bulbs («Bec LED ... E27», E14, G9, R7s, GU10, GU5.3, MR16, B22, GX53, «230V», «220-240V») had car roles from the title rules (`^bec ... led`) or a «Becuri» category | a veto moves car_bulb, led_car_bulb and xenon_bulb to uncertain when the title names a household cap or mains voltage | not car bulbs (decisions: the home caps were dropped from v1); «G13» and «T8.4» are not in the list (a car LED model name and a car wedge size) |
| B-2 | lamp assemblies and accessories in «Becuri LED» categories (plate lamps, dynamic indicators, door logo lamps, interior lamps, projector lenses «lupe», strobes and beacons, ambient bars and strips, starry-sky kits, headlamp modules and whole headlamps, lens diffusers, thermal paste, repair kits; a ballast or a bulb flange is car_part) had bulb roles; some got «Se potrivește» from a category code in the text | a veto moves a car-bulb role to uncertain when the title STARTS with the assembly noun (after «set / kit N»); a bulb «cu lupă» or «pentru plafonieră» keeps its role | they are not bulbs and have no bulb category; a model-specific part is never decided by the category |
| B-3 | «Anulatoare eroare Led T10», «Sistem anulare avertizare bec ars», «Smart CANBUS ... Resistor» had bulb roles | canbus_decoder (a title that starts with anulator / decodor / rezistență, «sistem anulare», or a resistor word with CAN-bus) | they are the decoder, not a bulb |
| B-4 | «Kit Instalatie Xenon H7», «Kit 2 Becuri Xenon H7 ... si 2 Balasturi», «Kit Xenon H7 ... HID ... balast» were car_bulb and fit a halogen H7 headlamp | car_bulb with a xenon/HID kit or a ballast word (no halogen, no LED word) is hid_kit (warns) | a HID conversion kit is not a halogen bulb |
| B-5 | car_bulb with «leduri», «SMD», «COB», «CSP» or «CAN-bus» (no «halogen»), xenon_bulb with an LED word | led_car_bulb | the LED approval warning applies; an LED D2S is no gas-discharge bulb |
| B-6 | the order of the vetoes | non-bulb and decoder vetoes first, then adaptors (car_part), then HID, LED, xenon | a veto is first-match; an adaptor in a «Xenon auto» category stays car_part |
| B-7 | a halogen «W1.2W T5 W2x4.6d» bulb fit the W5W buyer: W5W was read from the description | `category_title_other`: a title that names a code outside the compared list (W1.2W, W2.3W, a cap like W2x4.6d) writes «nu știm» in the main slot `category` | the category read from the text is about another bulb; unknown, never a fit |
| B-8 | an LED D1S-D8S replacement fit the xenon buyer with no warning | `led_road_approval` also warns for the D categories | same source: an LED retrofit is legal only per car model |
| B-9 | the false-fit pattern of other markets (a fit while the key check had no value) | measured on the 12 built shops: 0 fit verdicts with no bulb_category on the product or no category of the buyer, before and after. `bulb_category` is in the main slot `category`, it writes «nu știm» for a missing product value (`missing_prod`) and a missing buyer value (`missing_host`), so voltage, power or CAN-bus never make a fit alone | tests: `test_no_fit_without_the_category` |

## Review round 1 fixes (2026-12-11)
| id | item | decision | why |
|---|---|---|---|
| F-1 | `led_canbus` wrote «nu știm» for an LED bulb with no CAN-bus word, but the slot is not a main slot, so the verdict was «Se potrivește» (10 false fits) | engine change (generic): an explicit «nu știm» part of any rule keeps the verdict from fits and warn; `led_canbus` is unchanged | lead decision after the review: 0 false allows; a rule that must not hold back a fit writes no part (B6, N3) |
| F-2 | `car_part` held phone holders, USB / HDMI / network / PC / trailer cables, engine mounts, chargers, a towel holder | two vetoes on `car_part`: a title with a non-light word (telefon, USB, HDMI, navigație, remorcă, încărcător, motor, ...) is uncertain; a title with no light word (bec, LED, xenon, HID, balast, far, DRL, lumină, lampă, soclu, CAN-bus, stop, semnalizare or a bulb code) is uncertain | they are not light parts; the funnel counted them in scope |
| F-3 | «12V și 24V (camioane)» next to «2000mA (12V)» was read 12; a title «12v» won over a spec «Volti: 12-24V» | «12V» right after a current («mA (12V)») is not read; the spec key «Volti» is read; title 12 + page 12-24 V = `both` (`refine`); «12V / 24V» and «12V și 24V» stay `both` | a false block for the 24 V truck; the page range is the bulb's own range |
| F-4 | colour and LED approval of signal bulbs | two warn rules with a source, no method line: `signal_colour` (a W5W, W3W, T4W, C5W, C10W, W16W or H6W bulb whose title names a colour: front position lights must be white) and `led_signal_approval` (an LED replacement for a signal, position, stop or plate lamp has no ECE approval for outside lamps) | Wikipedia «Automotive lighting» (`wiki_position_white`); OSRAM FAQ on LEDriving replacement lamps (`osram_led_signal`). Warn only: the engine does not know the lamp (a red W5W is right in a red rear lamp; an LED is fine inside the car) |
| F-5 | HID retrofit bulbs with ballasts and H-code xenon bulbs were `xenon_bulb` (a halogen buyer got a block); xenon cables were `hid_kit` | `xenon_bulb` with a ballast word, or with an H/HB/HIR code and no D code, is `hid_kit` (warns); a `hid_kit` whose title starts with cablu / conector / mufă / adaptor is `car_part` | a D-code bulb needs the car's own ballast; an H-code xenon bulb comes from a conversion kit |
| F-6 | 3 of the 12 built shops sell no car bulb (two car-parts shops, one home-lighting shop) | not a pack rule: the public files already count only the shops that add to a port row (`shops_counted` 9). A method line in the public files needs a change in `portmatch/market` (another owner): proposed to the lead | the public text is written by the market code, not the pack |

## Lost answers (2026-12-31, independent test: 0 false fits, many «valori diferite»)
| id | item | decision | why |
|---|---|---|---|
| L-1 | the description names other bulbs (related products, links, compatibility prose) and beat the title | `bulb_category` is read from a spec key and the title; in the description only after a label («Tip soclu:», «Categorie:», «Model bec:») | the title names the product; free prose also gave wrong categories (W5W on a W1.2W or HY21W page). A labelled line that disagrees with the title stays «nu știm» |
| L-2 | «PY21W / BAU15S / 1156» was a conflict | «1156» alone is not read; «1156» next to «BA15S» = P21W | the number is sold for P21W and PY21W (other pins): it decides nothing |
| L-3 | «H8 / H11» on an LED bulb was a conflict | LED only: value «H8/H11», rule `bulb_category` compares it as the list H8, H11 (also in `led_road_approval`) | the page sells one LED bulb for both holders. A halogen «H8/H11» and any third code stay «nu știm» |
| L-4 | short forms «D2S/R», «HB3/4», «H8/9/11», «H9/11» were read as the first code only | read as two codes = «nu știm» | without L-1 the first code alone would block the second |
| L-5 | «12V 24V», «12v sau 24v», «12V, 24V» were a conflict; «curent la 24v» was read as a voltage | read `both`; a current line is not a voltage | B2 |
