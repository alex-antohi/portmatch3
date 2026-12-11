# Market principles (car light bulbs)

These are rules for the WHOLE market (every shop of `carbulbs`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the bulb part of the v1 pack `auto` and new research. Nothing below is decided by
Alex yet: the prudent verdict is used until he decides. Sources are in `evidence/carbulbs.json` (quote ids in the last column).

## Principles
| id | principle | standard | rule ids | basis | quotes |
|---|---|---|---|---|---|
| B1 | A bulb fits only a holder of the same category (H7 into H7). The category fixes the cap; other caps do not enter. Xenon generations D1/D2 and D3/D4 are not interchangeable | ECE R37 (filament), ECE R99 (gas discharge), IEC 60061 (caps) | `bulb_category` | standard (block) | hella_category, wiki_cap, hella_xenon_gen |
| B2 | A bulb is made for one rated voltage (12 V car, 24 V truck); a page that writes «12/24 V» or «9-32 V» fits both | ECE R37 (rated voltage marking) | `bulb_voltage` | standard (block) | hella_voltage, osram_24v |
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
