# Market principles (aquarium equipment and supplies)

These are rules for the WHOLE market (every shop of `aquarium`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 pack `aquarium` (levers/pachete/aquarium.json) and new research. Nothing below
is decided by Alex yet: the prudent verdict is used until he decides. Sources are in `evidence/aquarium.json` (quote ids in the last column).
The v1 pack named one shop in its `seen_on`, `readable_sites` and rule evidence; none of that is carried over (no shop name or domain in git).

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A CO2 pressure reducer screws only on the cylinder thread it is made for: M10x1 (disposable), M10x1,25 (Dennerle disposable), W21,8 x 1/14 (refillable, DIN 477 connection 6). Between two threads an adapter is needed. A page that names two threads (an adapter) is a conflict = unknown | DIN 477 (valve outlets, via de.wikipedia «Gasflasche»), JBL adapter pages | `co2_thread` | standard (block) | jbl_adapt_w218, jbl_adapt_m10x1, jbl_adapt_m10x125, wiki_din477_w2180 |
| P2 | A hose seals only on the connector of its own pair (inside / outside mm: 12/16, 16/22 ...). Another pair does not fit | maker sheets (EHEIM classic 250 «12.0/16.0 mm», JBL e902 «12/16 hoses») | `hose_size` | physical (block) | eheim_c250_hose, jbl_e902_hoses |
| P3 | A filter, heater or pump page that states the largest tank (range «90-300 l» or «până la 250 l»): a bigger tank is past the maker limit | the page (maker sheet), EHEIM and JBL data | `rated_volume_max`, `rated_volume_upto` | list (block only with the page quote) | jbl_e902_range, eheim_c250_upto, eheim_tc300_upto |
| P4 | A tank below the lower bound of the page range: the device still works (strong current, too much heat): a warning | JBL e902, JBL ProTemp S 51 | `rated_volume_min` | practice (warn) | jbl_e902_range, jbl_s51_range |
| P5 | A heater with no tank range on the page: under 0,3 W per litre it may not heat enough: a warning. 0,3 W/l is the smallest maker rating read (EHEIM 300 W up to 1000 l) | EHEIM thermocontrol e 300, JBL ProTemp S 51 | `heater_power` | practice (warn; tolerance source eheim_tc300_upto) | eheim_tc300_upto, jbl_s51_range |
| P6 | A lamp page that states the tank lengths it is for («20 to 127 cm»): another length is a warning (the handles may not reach, zones stay dark) | AQUAEL Leddy pages | `light_tank_length` | practice (warn) | aquael_handles, aquael_plant_range, aquael_marine |
| P7 | Salt, water care, tests, fertilizers, substrate and filter media made for one water type (fresh or marine): the other type does not fit. A page that says both fits both | Seachem FAQ, EHEIM heater page | `water_type` | list (block only with the page quote) | seachem_salt_plants, eheim_tc300_both |
| P8 | Equipment (lamps, pumps, filters, heaters) made for the other water type still works: a warning | AQUAEL sea lamp, AQUAEL plant lamp, EHEIM heater | `water_type_gear` | practice (warn) | aquael_marine, aquael_plant_range, eheim_tc300_both |
| P9 | A filter medium or spare part is made for the filter models its page lists: unknown, read the page list | EHEIM spare parts per model | `filter_part_model` | list (unknown, never a block) | eheim_c250_spares |

Block rules: `co2_thread` (standard: two domains, JBL and DIN 477 via de.wikipedia) and `hose_size` (physical: two maker domains, EHEIM
and JBL). `rated_volume_max`, `rated_volume_upto` and `water_type` are list rules: they block only with the quote of the product page
(the engine turns a list block without a quote into unknown). No block rule rests on practice, premise or an assumed tolerance.

Main slots (an unknown there is never lifted by a fitting optional part): `co2`, `hose`, `water`, `volume`, `model`. The heat, light and
lower-volume slots are optional warnings.

## The v1 rules (pack `aquarium`, 14 engine rules; 13 graph rules, only the CO2 one with a standard basis)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `cyl` (enum_fit, list) | cylinder class (disposable / refillable) from the shop words vs the buyer's cylinder | **changed** to `co2_thread` (enum_fit, standard) | the thread itself is compared (M10x1, M10x1,25, W21,8); two domains (JBL maker pages, DIN 477). The class words alone are not read: Dennerle disposable cylinders use M10x1,25, not M10x1 (open question) |
| `cyl_both` (table, list) | a title that names both threads (an adapter) = unknown | **kept** inside `co2_thread` | map_attrs reads two threads in one title as a conflict = unknown; no separate rule needed |
| `hose` (derived pair, physical, tol 0,5 mm) | hose inside / outside vs the buyer's hose or the filter table | **changed** to `hose_size` (enum_fit on the maker pairs) | no `derived` kind and no filter table in v3; the ±0,5 mm tolerance had no source (the maker pairs are exact): an equal pair or nothing |
| `vol` (range_fit, practice) | buyer's litres inside the title range | **changed**: split into `rated_volume_max` (list, block with the page quote), `rated_volume_upto` (list, «până la») and `rated_volume_min` (practice, warn) | the upper bound is the maker limit (EHEIM, JBL state it); below the lower bound the device still works |
| `flow` (range_fit, practice, 3-10 times per hour) | filter flow / tank volume | **refuted**, dropped | maker sheets: EHEIM classic 250 gives 440 l/h for up to 250 l (1,8 times), JBL e902 900 l/h for up to 300 l (3 times). The 3× floor would warn on maker-rated filters. The page range (P3) is used instead; `flow_lph` stays a value |
| `heat` (range_fit, practice, 0,5-2 W/l) | heater power per litre | **changed** to `heater_power` (min 0,3 W/l, warn, only without a page range) | refuted in v1 INFIRMATE.md (EHEIM 300 W for 600-1000 l = 0,3-0,5 W/l); the upper bound 2 W/l is wrong too (JBL 25 W from 10 l = 2,5 W/l) and has no source: dropped |
| `len_range` (range_fit, practice) | tank length inside the lamp's title range | **kept** as `light_tank_length` (practice, warn) | AQUAEL states the tank lengths per lamp |
| `len_one` (range_fit, practice, 0,5-1 of the tank) | one lamp length vs the tank length | **dropped** | the half-length bound had no source; a lamp length alone is often the length with adapters (JBL retrofit) |
| `water` (enum_fit, list) | «marin» in the title vs a freshwater tank | **kept** as `water_type` (consumables, list) and `water_type_gear` (equipment, practice) | a salt or water care product for the other water is wrong (page quote, Seachem); a lamp or pump still works: warn |
| `water_cat` (table, practice, block case) | the shop category «apă sărată» | **changed** to a warning case of `water_type_gear`; the category is not read | a block on practice is not allowed; a category is not the page's own words |
| `spare` (enum_fit, list, model tokens) | exact filter model in the title list | **changed** to `filter_part_model` (table, unknown) | no model list kind in v3 (RULE_KINDS.md P2c) and no host table; unknown with the title quote, never a block |
| `spare_family` (table, list) | only the series in the title | **dropped** into `filter_part_model` | same reason |
| `filter_model` (enum_fit, list) | a whole filter of another model of the series | **dropped** | needs the buyer's filter model (host table); no host table in v3 (known gap) |
| `hose_len` (calc) | hose metres in whole packs | **dropped** | no `calc` kind in v3; known gap |

Graph rules of v1 (outside the engine): 1 filter_ext flow (refuted, as `flow`), 2 filter_int range (as `vol`), 3 heater W/l (refuted, as
`heat`), 4 lamp length (as `len_range`), 5 hose (as `hose`), 6 CO2 reducer thread (standard, verified in v1: now P1 with two domains),
7 CO2 accessories thread (premise in v1: covered by `co2_thread`, the accessory role reads the same thread), 8 spare list (as `spare`),
9 same-model filter (dropped), 10 water type (as `water`), 11 tank range (as `vol`), 12 CO2 kit and 13 thermometer next to a heater
(kit suggestions: no kit kind in v3, known gap). The v1 evidence quoted shop pages; v3 cites only maker pages, a standard and Wikipedia.

## Left out (no v3 kind or no source)
- Filter turnover times per hour: refuted by maker sheets (see `flow`).
- Exact filter model lists for spare parts and the same-model filter rule (`model_list`), hose packs (`calc`), CO2 kit lists (kit suggestions): no v3 kind (RULE_KINDS.md P2c). Do not change the engine for them without Alex.
- The ±0,5 mm hose tolerance and the 0,5-2 W/l heater band of v1: no source.

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | a tank above the maker maximum on the page | block with the page quote (list) | (a) keep, (b) warn only |
| N2 | «unică folosință» without a thread | not read (Dennerle uses M10x1,25) | (a) keep, (b) read as M10x1 |
| N3 | heater under 0,3 W/l | warn | (a) keep, (b) another bound with a maker source |
| N4 | a bare «60-80 cm» in a lamp title | read as the tank length range (warn only) | (a) keep, (b) read only with «acvarii» before it |

## Round 2 (2026-12-11, from the AI answers of 13 shops; 0 false allows stays the hard rule)
| id | what | decision | where |
|---|---|---|---|
| R2-1 | `water_type` «both» lost in about 118 answers | the «both» patterns take a fresh word and a sea word joined by «și», «sau», «,», «/», «cât și», «dar și», «atât ... cât și», in either order, plural «marine»/«marin», «de mare», with or without diacritics; «marine» and «fresh» never fire on a text that says both (a guard on the whole text), so a reader's «marine» on «dulce și marin...» is dropped | `attr_synonyms.json` |
| R2-2 | the page reader's quote check missed diacritics | `verify()` folds diacritics (ș/ş, ț/ţ, ă, â, î) on both sides before the quote match and the enum patterns; a number the pack's own pattern reads from the quote (with its unit) must be the reader's number (generic code, no market words) | `portmatch/ai/claude_read.py` |
| R2-3 | hose pairs seen in shops (2/4 ... 20/26) | read only with «mm» or as a whole spec value, shown on the product; outside the `hose_size` rule enum and the buyer's list (unknown, never judged); single diameter and pond pairs not read | `attr_synonyms.json`, `known_gaps.json` |
| R2-4 | «1 kW» heaters | read as 1000 W (`unit_in` kw = 1000, the same unit system as the other packs) | `attr_synonyms.json` |
| R2-5 | lamp for a tank range «30-45 cm» | the page patterns already read it as a range; `light_tank_length` (practice) fits inside and warns outside. A reader's single number gets no part (unknown): gap | tests, `known_gaps.json` |
| R2-6 | products that fell into wrong roles | new catalogue roles outside the scope (no fit rule, no ports, «nu știm»): `protein_skimmer`, `uv_sterilizer`, `dosing_pump`, `auto_top_off`, `auto_feeder`, `air_stone`, `pond_pump`, `pond_filter`, `aquarium_stand`, `aquarium_decor` (id with the market prefix: «decor» alone is a craft word). Title cues placed before the rules they used to fall into; vetoes move a filter, pump, light or fertilizer category role when the title says UV lamp, pond, or dosing | `roles.json`, `role_rules.json`, `role_labels.json` |
| R2-7 | a wave pump kit («WAV Starter Kit») became water care | «starter» needs a water word (acvariu, apă, filtru, iaz); `unless` keeps pet food and «starter kit» out; «wave pump» / «wave maker» are circulation pumps | `role_rules.json` |
| R2-8 | «până la X l» vs `rated_tank_l` | not changed; recorded for Alex | `open_questions.json` |

## Review round 1 fixes (2026-12-11; the review found false fits, 0 false allows is the hard rule)
| id | what | decision | where |
|---|---|---|---|
| F1 | a filter, pump, heater or lamp with no size value got «Se potrivește» from `water_type_gear` alone | the size check of a gear role is never skipped: `rated_volume_missing` (filters, pumps, diffusers, coolers) and `heater_volume_missing` (a heater with no volume and no power) write «nu știm» in the MAIN slot `volume` when the page gives no volume or two different ones; `light_tank_missing` does the same for a lamp with no tank length, and `light` is now a main slot (a lamp range with no buyer length is «nu știm», never lifted by the water type). A heater with a power and no volume is decided by `heater_power` | `engine.json` |
| F2 | «până la maximum 250 L» not read | `rated_tank_max_l` reads «până la maxim / maximum / max.» and «maximum» | `attr_synonyms.json` |
| F3 | pet food, litter, pheromone diffusers, brushes, terrarium lamps, substrates and decor, turtle food and platforms, dishwashers and washing-machine hoses had aquarium roles | the `drop` rule takes a title that names another animal, a terrarium or reptile brand, UVB or a washing machine and no aquarium or fish word; vetoes move «Light» pet food, a pet bowl or car cooler, cat litter, drainage / pool / air-cooler pumps and pond heaters to uncertain; `water_test` no longer takes «țestoase», `uv_sterilizer` no longer takes «sterilizate» pet food, `co2_diffuser` no longer takes pheromone diffusers | `role_rules.json` |
| F4 | `rated_volume_upto` cited one maker domain | it cites `jbl_e902_range` too (jbl.de, another maker): the page-stated upper volume is the same maker limit as the upper end of a «from-to» range | `engine.json`, `evidence/aquarium.json` |
| F5 | 99 reader answers «both» were dropped: the patterns read only one water from «mediile marine și mediile de apă dulce», «apele dulci și sisteme marine», «cât și la cele marine», «dulce și recif», «apă dulce \| apă sărată», «și pe acvariile marine», «din apă dulce sau din apă sărată», «dulce, salmastră și sărată», «apă dule și apă marină», «dulce (plantat ...) și de apă sărată» | «both» takes «\|» as a connector, «din», «la», «pe», «medii…», «sistem…» and «salmastră (și)» between the two words, a short bracket after the first word, «recif» as the sea word and the typo «dule»; «apele dulci» is fresh. The stored answers were checked again by the same code check: 98 of 99 kept; «marin 500l \| ... apă dulce 1000l» (two separate lines) stays unknown | `attr_synonyms.json`; tests `test_fix3_water_both_in_every_order`, `test_fix3_ai_both_answer_is_kept` |

## Twins round (2026-12-11; a rule that can block stays silent when the product value is missing = a false fit)
| id | what | decision | where |
|---|---|---|---|
| T1 | a salt, water care, test, fertilizer, substrate or filter medium with no water type on the page got «Se potrivește» for a fresh or marine buyer (`water_type` applies only when the page says the water) | `water_type_missing` (companion of `water_type`): the buyer gave his water type and the page gives none = «nu știm» in the main slot `water`. Checked for every pack by `tests/packs/test_unknown_twins.py` | `engine.json` |
| T2 | a heater with a power and no rated volume fitted from `heater_power` alone (practice, at least 0,3 W/l, no upper end): a 600-2000 W pond heater fitted a 60 l tank | `heater_volume_missing` now writes «nu știm» whenever the page gives no rated volume, with or without a power; `heater_power` only warns below 0,3 W/l and never decides a fit | `engine.json` |
| T3 | pond de-icers («Copca anti inghet», «Senzor anti inghet», «Disc Anti ICE»), pond heaters («HTR-2000», «Incalzitoare iaz» with a pond word), heater guards («Protecție ... Pentru Încălzitoare») were heaters; a dog harness («Ham Julius-K9 ... Neon») and pond or garden lights were aquarium lights; pressurised pond filters («sub presiune», up to 8000-10000 l) were internal filters; Pontec «Pondo...» and fountain pumps were circulation pumps; a koi quarantine basin was a pump; a pond aeration set was a CO2 diffuser; shrimp guards were canister filters | vetoes: pond and de-icer words, heater guards -> uncertain; harness and pet words, pond lights -> uncertain; fountains with LEDs -> pond_pump; «sub presiune» -> pond_filter; «Pondo», «arteziana», «fântână» without an aquarium word -> pond_pump; «bazin» -> uncertain; aeration -> air_pump; «protecție» on a filter -> filter_media | `role_rules.json` |
| T4 | «Debit maxim: 3000 litri» (pump flow) was read as a 3000 l tank volume | `rated_tank_max_l` never reads after «debit» / «flow», nor «litri pe minut / pe oră» | `attr_synonyms.json` |

## Review round 2 fixes (2026-12-12; 6 false fits on 3 products, pond gear in the scope)
| id | what | decision | where |
|---|---|---|---|
| V1 | a canister filter page (the smaller of two models) has the spec row «Volum acvariu recomandat: până la 80 l» and the text «până la cam 80 l»; a sentence about the larger model («Pentru acvarii mai mari, de până la 120 l, alege ...») gave 120 l and a fit for a 112 l tank | `rated_tank_max_l` reads the spec keys «volum acvariu», «volum recomandat», «capacitate acvariu» (a range value there is not read: the pattern needs «până la» / «max»); «până la cam N l» stays unread (the larger model's page names the smaller one with «Pentru acvarii de până la cam 80 l ajunge ...»); «mai mari, de până la N l» (a larger model) is never read. The value came from the page patterns, not from an AI answer: no stored answer changed | `attr_synonyms.json` |
| V2 | a cascade filter with «80 - 140l» in the title and «max 45L» on the page fitted a 112 l tank on the range | `rated_volume_conflict` (table, list, unknown only): a range and a different «până la» volume on one page = «nu știm» in the main slot `volume`; `rated_volume_max` is skipped then (it applies only when there is no «până la» value or it equals the upper bound of the range) | `engine.json` |
| V3 | a lamp page with the typo «pentru acvarii intre 35-450cm» fitted 60-150 cm tanks | `light_tank_cm` bounds are at most 249 cm (the longest lamp range seen is 145-180 cm): the typo gives no value, the lamp is «nu știm» (`light_tank_missing`) | `attr_synonyms.json` |
| V4 | 178 pond pumps and pond filters (and pond aerators, UV lamps, vacuums, garden hose parts) counted in the market scope | the `drop` rule takes a title with a pond or garden word (iaz, pond, heleșteu, koi, grădină, garden, piscină, arteziană, fântână, deversor) and no aquarium or fish word; the vetoes that gave `pond_pump` / `pond_filter` now give `drop`, and both roles are vetoed to `drop` (category or AI category map). A product that names an aquarium and a pond keeps its aquarium role | `role_rules.json` |

## Review round 3 fixes (2026-12-24; 0 false fits in the review, these are its «fixes needed» 2-4)
| id | what | decision | where |
|---|---|---|---|
| W1 | items of a general DIY shop (pumps, fertilizers, soil, sanitary parts, tools) had aquarium roles | the shop's other departments and the DIY title words give `drop`; a title with an aquarium word keeps its role | `role_rules.json` |
| W2 | «Volum acvariu recomandat: 60–120 l» with the ranges of other models in the text gave only the maximum, so a 25 l tank got «Se potrivește» | `rated_tank_min_l` keeps the lower end of the spec row; `rated_volume_min_spec` (practice) warns below it when `rated_tank_l` is empty | `attr_synonyms.json`, `engine.json` |
| W3 | a page with «maxim 300L» and «max. 150 L» gave 300 l: the sentence splitter cut «max.» from its number, so the second maximum was not read | «max.» before a number never ends a sentence (generic code): two maxima are a conflict, so `rated_volume_missing` writes «nu știm» | `portmatch/text/mention_scope.py` |
| W4 | a lily pipe titled «M - 13mm» with «16/22 mm» on the page blocked the 12/16 buyer | `hose_title_mm` reads the title size (13 mm = 12/16, 17 mm = 16/22); `hose_title_conflict` writes «nu știm» when the page pair is another size, and `hose_size` is skipped then | `attr_synonyms.json`, `engine.json` |

## Review round 4 fixes (2026-12-31; 6 false fits from two maxima, 14 false blocks)
| id | what | decision | where |
|---|---|---|---|
| X1 | «Recomandare: până la 240 de litri» and «conceput pentru acvariile de până la 250 de litri» were not read as maxima (the word «de») | «N de litri» is read; a «conceput / proiectat pentru» sentence is the product's own; two different maxima are a conflict = «nu știm» (basis list: the page's own text) | `attr_synonyms.json` `rated_tank_max_l` |
| X2 | an AI read of the maximum filled the conflict, so the volume still fitted | `rated_tank_rec_l` (optional) keeps the recommendation line; `rated_volume_two_maxima` (table, list, unknown only) writes «nu știm» when it differs from the maximum, and `rated_volume_upto` is skipped | `engine.json`, `ports.json` |
| X3 | «Marin» / «Reef» in a brand or product line name (Tropic Marin, Fauna Marin, Sera Marin, EcoTech Marine, Blue Marine, Reef Factory, Marina filters) was read as the water type | masked in title and spec values (identity: a name is no statement); a marine salt that says «sea salt» stays marine | `attr_synonyms.json` `water_type` |
| X4 | review: «filtru … cascadă» taken for pond gear | checked: it is a filter already; the missing row was a barcode duplicate. A test keeps it | tests |

## Review round 6 (2026-12-31; independent test)
| id | what | decision | why / basis |
|---|---|---|---|
| X1 | a lamp far outside its page range of tank length only warned | no change: `light_tank_length` stays a warning. A block needs a limit from a maker; a 20 cm margin was tried and removed the same day, because an assumed margin never blocks (goal file) | practice |
| X2 | «Tip apă: dulce» on a filter or pump only warned against a sea tank | no change: it stays a warning (`water_type_gear`). A block was tried and removed the same day: most pages recommend fresh water («ideal pentru», «recomandat»), they do not limit the filter to it | practice |
| X3 | taps, pipes, couplings, prefilters, inlet guards of canister filters asked for the tank volume | with a hose pair in the title they are `aquarium_hose` (`hose_size`); a part named for a brand or model stays unknown (`hose_part_model`); without a pair a filter part | P2, P9 |
| X4 | UV sterilizers had no rule (changes R2-6) | in scope: the volume rules as for filters; `hose_size_device` when the page gives a hose pair (also inline heaters and diffusers). Bulbs and glass tubes are filter parts | P2; page volume (list) |
| X5 | circulation pumps with no volume on the page | unchanged: «nu știm» | the flow alone does not say the tank; `rated_volume_missing` |

