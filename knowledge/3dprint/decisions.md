# Market principles (FDM 3D printing)

These are rules for the WHOLE market (every shop of `3dprint`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 pack `3dprint` (levers/pachete/3dprint.json) and new research. Nothing below
is decided by Alex yet: the prudent verdict is used until he decides. Sources are in `evidence/3dprint.json` (quote ids in the last column).

The market id starts with a digit (`3dprint`). Nothing breaks: the market name is only a folder name, a pack `domain` value and a type id
prefix (`3dprint.filament`); role ids (`filament`, `print_nozzle` ...) start with a letter as `schema/roles.schema.json` asks, and
`schema/public_index.schema.json` allows `^[a-z0-9_]+$`. The id `print3d` was not needed.

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A printer is built for ONE filament diameter (1,75 mm or 2,85 mm); a filament or hotend of the other diameter does not fit. A page that names both is a conflict = unknown | maker sheets (Prusa 1,75 mm, UltiMaker 2,85 mm) | `filament_diameter` | standard (block) | prusa_diameters, prusa_configured, ultimaker_diameter |
| P2 | An FDM printer melts a filament; a resin printer cures a liquid with light. Filament, nozzles and hotends do not fit a resin printer; a resin does not fit an FDM printer | FFF and stereolithography (Wikipedia), Prusa resin page | `print_technology` | physical (block) | wiki_fff_filament, wiki_sla_resin, prusa_resin_405 |
| P3 | A resin is made for one wavelength (405 nm, 385 nm); another wavelength cures badly. A page with «385-405 nm» fits both | Prusa resin page | `resin_wavelength` | practice (warn) | prusa_resin_check, prusa_resin_405 |
| P4 | A nozzle belongs to one family (E3D V6, MK8, Volcano, Nextruder, Revo, Bambu Lab, UltiMaker print core); another family has another mount or length | Prusa nozzle pages (one maker domain) | `nozzle_family` | practice (warn only: one maker domain) | prusa_v6_fit, prusa_nextruder_adapter |
| P5 | A filament page that states a print temperature: the hotend must reach the lower bound | the page (filament maker sheet), Prusa material guide | `nozzle_temperature` | list (block only with the page quote) | prusa_abs_nozzle, ultimaker_nozzle_temp |
| P6 | A filament page that states a bed temperature: the bed must reach the lower bound | the page, Prusa material guide | `bed_temperature` | list (block only with the page quote) | prusa_abs_bed |
| P7 | A filament page that states a smallest nozzle (fibres, wood): the buyer's nozzle must not be smaller | the page, Prusa composites page | `min_nozzle_diameter` | list (block only with the page quote) | prusa_composite_nozzle_d |
| P8 | ABS, ASA, PC, PA, PEEK warp or crack without an enclosure: a warning | Prusa ABS guide, Wikipedia FFF | `enclosure_material` | practice (warn) | prusa_abs_enclosure, wiki_fff_chamber |
| P9 | An abrasive filament (carbon or glass fibre, glow) wears a brass nozzle: a warning; the print still runs | Prusa composites page, Wikipedia FFF | `abrasive_nozzle` | practice (warn) | prusa_composite_hardened, wiki_fff_hardened |
| P10 | A page that SAYS the hardened nozzle is required («obligatorie», «necesită»): a brass nozzle does not fit | the page quote | `hardened_required` | list (block with the page quote) | prusa_composite_hardened, wiki_fff_hardened |
| P11 | A nozzle with no family on the page, a hotend, a plate, a part or an enclosure is made for some printer models: unknown, read the page list | maker lists (Prusa sheets, V6 page) | `model_part` | list (unknown, never a block) | prusa_sheet_interchange, prusa_v6_fit |
| P12 | Revo and Nextruder nozzles are made for 1,75 mm only: the mount answers when the page gives no diameter. V6, MK8, Volcano and Bambu Lab exist for 2,85 mm too | E3D Revo page, Prusa 1,75 mm page | `filament_by_mount` | practice (never a block) | e3d_revo_175, prusa_configured |
| P13 | A smallest nozzle the page STATES («minim», «≥», a minimum key): a smaller nozzle does not fit; a recommendation only warns | the page quote | `min_nozzle_stated` | list (block with the page quote) | prusa_composite_nozzle_d |
| P14 | A page that DEMANDS an enclosure («Obligatorie», «necesită incintă»): an open printer does not fit; «recomandată» only warns | the page quote | `enclosure_required` | list (block with the page quote) | prusa_abs_enclosure |

Block rules: `filament_diameter` (standard) and `print_technology` (physical) cite two independent domains, at least one a printer or
filament maker (Prusa Research, UltiMaker). `nozzle_temperature`, `bed_temperature`, `min_nozzle_diameter` and `hardened_required` are list
rules: they block only with the quote of the product page (the engine turns a list block without a quote into unknown). No block rule
rests on practice, premise or an assumed tolerance.

Main slots (an unknown there is never lifted by a fitting optional part): `filament`, `tech`, `nozzle`, `nozzle_wear`, `model`. The
temperature slots are optional: a buyer who did not type his maximum temperatures still sees the other verdicts (see open_questions).

## The v1 rules (pack `3dprint`, 17 engine rules)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `tech` (table, physical) | resin printer vs filament products and back | **kept** as `print_technology` | the host is the typed slot `h.print_tech` (no host table in v3); two domains (Wikipedia, Prusa) |
| `fil` (table, standard) | filament diameter vs the printer's | **kept** as `filament_diameter` (enum_fit) | two maker sources (Prusa, UltiMaker); hotends added (a hotend is made for one diameter) |
| `thr` (thread_family, standard) | nozzle family vs the printer's family | **changed** to `nozzle_family` (enum_fit, practice = warn) | no `thread_family` kind in v3; only one maker domain read (the E3D site answered HTTP 429, the Bambu Lab wiki HTTP 402); the v1 source was a shop blog, not usable. Warn until a second maker source |
| `model` (model_list, list) | exact printer model token in the page list | **changed** to `model_part` (table, unknown) | no `model_list` kind in v3 (RULE_KINDS.md P2c); unknown with the title quote, never a block |
| `kit_model` (model_list, list) | a filament kit with hardware for some printers | **dropped** | no `model_list` kind; the role rules mark such kits as `suspect` for review |
| `excl_page` (excludes, list) | «nu este compatibil cu X» on a filament or resin page | **dropped** | no `excludes` kind in v3; open question for a future kind |
| `nozd_excl` (excludes num, list) | «duza de 0,2 mm NU este compatibilă» | **dropped** | no `excludes` kind in v3 |
| `nozmat` (table, practice + list case) | abrasive filament vs a brass nozzle | **changed**: split into `abrasive_nozzle` (requires, practice = warn) and `hardened_required` (table, list = block with the page quote) | the same verdicts as v1: brass wears (warn); a page that says «obligatoriu» blocks with its quote |
| `nozd` (table, list) | the smallest nozzle the page states | **kept** as `min_nozzle_diameter` (range_fit, list) | the page quote is the rule's quote |
| `encl` (table, practice) | ABS / ASA / PC / PA / PEEK without an enclosure | **kept** as `enclosure_material` (requires, practice = warn) | the material set of v1 (`enc_materials`); the v1 cases with the page words «necesită incintă» are covered by the same warning |
| `mstd_nozzle` (host_requirement, premise) | a typical print temperature per material, from the medians of ONE shop's pages | **dropped** | a premise from one shop (tuned to one shop) and no `host_requirement` kind; known gap |
| `req_nozzle` (host_requirement, list) | the page's print temperature vs the hotend maximum | **kept** as `nozzle_temperature` (range_fit, list) | same basis; the lower bound of the page range is the minimum |
| `req_bed` (host_requirement, list) | the page's bed temperature vs the bed maximum | **kept** as `bed_temperature` (range_fit, list) | same basis |
| `req_chamber` (host_requirement feature, list) | a heated chamber the page asks for | **dropped** | no feature kind in v3; known gap |
| `encl_parts` (host_requirement feature, practice) | a part for an enclosure vs a printer without one | **dropped** | practice only and no feature kind; the part gets `model_part` (unknown) |
| `size_plate` (contain, physical, play 3 mm) | the plate size vs the bed size | **dropped** | no `contain` kind in v3, and the play (v1 ±2 / 3 mm) was assumed: an assumed tolerance never blocks. The plate gets `model_part` (unknown); known gap |
| `size_volume` (contain, physical) | the object vs the printer's build volume | **dropped** | no `contain` kind in v3; the object size is not a product port of a shop |

Also in v1, outside the engine: the graph rules 1001-1013 (the same relations; 1006 resin vs FDM had no source, now P2 with two),
`host_checks.obj_bed` (dropped with `contain`), `engine.technology` print_tech (covered by `print_technology`), the model alias groups
and series tables (no `model_list` kind: not ported). Nothing was refuted: `INFIRMATE.md` of v1 holds no 3dprint rule.

## Left out (no v3 kind or no source)
- Exact printer model lists (`model_list`), page exclusions (`excludes`), plate and volume containment (`contain`), heated chamber (`host_requirement` feature): no v3 kind (RULE_KINDS.md P2c). Do not change the engine for them without Alex.
- AMS / MMU spool size and cardboard spools: the maker page (Bambu Lab wiki) refused automated reading (HTTP 402); `spool_g` is a value only.

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | `nozzle_family`: block or warn? | warn (one maker domain) | (a) keep warn, (b) block after a second maker source (E3D, Bambu Lab, a standard) |
| N2 | «3 mm» alone in a title | not read (only «3.00 mm» is 2,85 mm) | (a) keep, (b) read «3 mm» as 2,85 mm |
| N3 | temperature slots optional or main | optional (a buyer rarely knows his maximum) | (a) keep, (b) main: a page temperature with no buyer maximum = unknown |
| N4 | «glow» filament abrasive | yes (warn only) | (a) keep, (b) only fibres |

## Round 2 (2026-12-11, from the AI answers of 10 real shops; task agent, prudent, waiting for Alex)
| id | what | decision | why / safety |
|---|---|---|---|
| R1 | material | new values PCTG, PET, PPS, PPA, PPSU, PVB, PEI (ULTEM), LDPE, PCL, PC-ABS, TPE and `flexible` (a flexible word or a Shore grade «Flex 98A» without TPU / TPE). `refine`: TPU or TPE with «flexibil» gives TPU / TPE. A fibre grade (PET-CF, PPA-GF) is the base polymer, the fibre is `abrasive` (as PLA-CF -> PLA since round 1) | the only rule that reads `material` is `enclosure_material` (practice, warn). PET never reads PETG («PET-G», «PETG-CF» stay PETG), PC-ABS never reads PC or ABS, and PC-ABS joins the enclosure set (a blend of PC and ABS, both in the set): no material lost its warning. A title that names two materials («Support for PLA/PETG») stays a conflict = unknown. TPE was read as TPU before; neither is in the enclosure set, so no verdict moves |
| R2 | resin_nm | a page RANGE is read as the wavelengths it holds: low end 355-385 nm and high end 405-420 nm = `both`; low end 386-404 nm and high end 405-420 nm = `405`; high end 385-404 nm = `385`; «X și 405 nm» is a range. A range above 420 nm is not read. A bare 385 or 405 that is the end of a range is never read alone (it would make a conflict) | the page says the resin cures over the whole range; a value outside the range is never given. `resin_wavelength` is practice (warn), so a 395-405 nm resin on a 385 nm printer warns, never blocks |
| R3 | abrasive, hardened_required | an explicit «no» is a value («Nu este abraziv», «neabraziv», «Abraziv: Nu»; «nu necesită / nu are nevoie de duză călită»); the «yes» patterns skip a «nu» before them | both rules act only on `yes` (`abrasive_nozzle` applies on yes; every `hardened_required` case needs yes): a «no» changes no verdict, it only stops a page from counting as unread and lets an AI «no» pass the pattern check. A title with fibres and a sheet «Abraziv: Nu» is a conflict = unknown. The description is still not read for `abrasive` (`sources`) |
| R4 | hardened_required wording | the requirement verbs now also take «are nevoie de» and «esențial»; the hardened words also take «durificat» and «rezistent la uzură»; «Nozzle ...: oțel întărit (obligatoriu)» is read | a «yes» blocks a brass nozzle with the page quote (list basis). A recommendation («recomandăm», «folosiți», «compatibil cu duze întărite») is NOT read: it stays a warning through `abrasive`. A wear-resistant nozzle is not brass, so the block is right; a hardened nozzle fits it |
| R5 | temperatures | the degree signs «⁰C», «℃», «º C» and «° C» are read; «între X și Y» and «se imprimă» are read as a range | only a range with a nozzle or bed word is read (unchanged); one temperature («80 °C», «210 ± 10 °C») is not a range: known_gaps |
| R6 | nozzle_family | `creality_k2_plus` (tokens «K2 Plus», «K2P») from the Creality store page (evidence `creality_k2_unicorn`). No family for MK10, MK7, Flashforge Creator 3, UltiMaker 2+, Creality CR-10S Pro and the Unicorn kit for K1C / Ender-3 V3: no maker page could be read (known_gaps). «Ultimaker» alone is never a family | the store page lists the kit for K2 / K2 Plus / Hi, but a Creality wiki snippet says the K2 Plus nozzle is only for the K2 Plus: the family holds only the K2 Plus tokens, so a K2 or Hi buyer never gets a fit from it. The rule stays practice = warn (N1) |
| R7 | 3D pens, 3D scanners | catalogue roles `pen_3d` and `scanner_3d` (family print_3d), out of scope: no ports, no rules, the engine says «nu știm». Title cues «stilou / pix / creion 3D», «3D pen», «scaner / scanner 3D»; a printer category with a pen or scanner title moves by veto. A «Filament ... pentru stilou 3D» stays filament | a pen takes 1,75 mm filament, but a pen is no printer: no rule of this market is about it |
| R8 | an AI reading of a range port | read the engine (no change): `claude_read` asks a range port as a «number»; `export_data.ai_value` keeps the one number (no `lo`); the rules read `sp.print_temp_c.lo`, which is undefined on a number, so `range_fit` adds no part. Safe (no false allow), but the read never reaches a verdict and counts as filled in the coverage: an engine gap, written in known_gaps for the lead | a single recommended temperature is not a minimum: if the engine one day turns it into a bound, it may only give a fit (x >= n), never a block |

## Review round 1 fixes (2026-12-11; the review found false fits and false blocks, 0 false allows is the hard rule)
| id | what | decision | why / safety |
|---|---|---|---|
| F1 | a nozzle with a family fitted every FDM buyer who gave no family | `nozzle_family` writes «nu știm» when the buyer gave no family (`missing_host`), in the main slot `nozzle` | the rule was skipped, so `print_technology` alone said «Se potrivește» |
| F2 | a «filament 1.75mm» nozzle fitted a 2,85 mm printer | `filament_diameter` and the port `filament_dia_mm` cover `print_nozzle`; a nozzle with no filament size is «nu știm» | V6 and Volcano nozzles exist for both diameters; the page decides |
| F3 | solder flux, two-part silicone, resin cleaners, resin filters, pigments and category pages were `print_resin` | vetoes: those words give uncertain; FEP film, vat and resin tank give `printer_part`; a resin printer gives `printer_3d` | `print_technology` said «rășina este pentru imprimante cu rășină» for them |
| F4 | `min_nozzle_mm` read 1.75 from a bare filament-diameter line; `bed_temp_c` read print temperatures from a bare «230-250 °C» line | the bare patterns are `spec_re` (generic map_attrs field): read only in the value of a min-nozzle or bed key, never in the description or the title | the description and title patterns still need «minim» / «≥» or a bed word |
| F5 | `bed_temperature` and `min_nozzle_diameter` cited one maker domain | basis `practice`: they warn. No second independent source was read (UltiMaker S5 and ABS pages give no bed temperature or nozzle minimum; Polymaker refused with HTTP 429) | a lower bed or a smaller nozzle may still print; the page quote stays in the warning |
| F6 | the abrasive «yes» pattern matched «abraziv» after «non-» or «ne-» («non-abraziv», «ne-abrazivă»): a no page read as yes or as a conflict | the yes pattern skips «non», «non », «non-» and «ne-» before the word; the no patterns take «ne(-)abraziv…» and «non(-/ )abraziv…» with or without diacritics | `attr_synonyms.json`; test `test_fix3_negated_abrasive_is_no` |

## Twins round (2026-12-11; a rule that can block stays silent when a value is missing = a false fit)
| id | what | decision | where |
|---|---|---|---|
| T1 | `abrasive_nozzle` wrote nothing when the buyer gave no nozzle material, so a CF filament fitted every such buyer | `abrasive_nozzle` has `msgs.unknown`: an abrasive filament and no nozzle material = «nu știm» (slot `nozzle_wear`, main) | `engine.json` |
| T2 | `nozzle_temperature` (list) applies only when the page gives a print temperature: a filament with none fitted a buyer who gave his nozzle maximum | `nozzle_temperature_missing` (companion): the buyer gave the nozzle maximum and the page gives no print temperature = «nu știm» | `engine.json` |
| T3 | `hardened_required` is silent when the page does not demand a hardened nozzle | kept silent on purpose: it is the page's own demand; a page that says nothing demands nothing. Abrasive fibres are covered by `abrasive_nozzle` (T1). Exempt in `tests/packs/test_unknown_twins.py` | test |

## Review round 2 fixes (2026-12-12; the review found 49 false fit verdicts, 0 false allows is the hard rule)
| id | what | decision | why / safety |
|---|---|---|---|
| H1 | PEI, PEEK / PEKK, PPSU, PPS and PPA with no print temperature on the page fitted the V6 brass and the Nextruder buyers (43 verdicts) | `high_temp_material` (table, slot `hotend_temp`): the material is in the high-temperature set, the page gives no print temperature and the buyer gave no nozzle maximum = «nu știm». With a nozzle maximum, `nozzle_temperature_missing` already says «nu știm»; with a page temperature, `nozzle_temperature` decides | never a block (no page value); sources: Prusa material guides (PEI 370-420 °C, PPSU 370-410 °C, PPS 330-370 °C), Wikipedia (PEEK melts around 343 °C), Siraya Tech (PPA-CF 300-320 °C), UltiMaker S5 (a hotend states its maximum, 280 °C) |
| H2 | a bare «210–230 °C» cell (a shop whose pages drop the spec labels) was read as the print temperature | the bare range pattern of `print_temp_c` is `spec_re`: read only in the value of a print-temperature key; the description needs a nozzle or print word (as F4 for the bed) | a label-less number may be any temperature (drying, softening, bed) |
| H3 | «duze de 0.5 mm minim» was not read | `min_nozzle_mm` also reads «duză (de) N mm minim / sau mai mare / or larger» | `min_nozzle_diameter` stays practice (warn) |
| H4 | «armat cu fibră de carbon», «insertie de fibra de carbon» in the description were not read | `abrasive` reads the description too (`sources` spec, title, desc); «fibră din carbon» is read | a «yes» only warns or says «nu știm»; a fibre word in a clause about another product is dropped by mention_scope; this replaces «the description is still not read» of R3 |
| H5 | «Temperatura suportului: 70 – 90 ° C» was not read | `bed_temp_c` keys and pattern take «temperatura suportului»; `print_temp_c` does not read a line with «suport» | the support (plate) is the bed |
| H6 | about 470 general electronics (resistors, sensors, relays, Dupont wires, jacks, modules, DC motors) of electronics shops were `printer_part`; filaments, nozzles and parts in a printer category were `printer_3d` | the category «Componente ...» gives `printer_part` only with a 3D word; a veto moves general electronics (with sensor, motor and cable types such as colour, light, pressure, DC gear motors, Ethernet cables) without a 3D printer word or printer brand to uncertain; it stays narrow, because a title veto inside a mapped category lowers title agreement and the code then rejects the whole category answer; an LED filament (COB) is not a filament; vetoes move a title that starts with filament, nozzle, hotend, plate or part words out of `printer_3d`; a resin «pentru imprimante 3D» stays a resin | `printer_part` has only the `model_part` rule («nu știm»), so this changes no verdict; it makes the market scope right |
| H7 | a print or bed temperature inferred from a sibling product (rule family) was shown as «pagina scrie ...» | the texts of `nozzle_temperature`, `bed_temperature` and `min_nozzle_diameter` cite the value («filamentul se printează la ...»), never «pagina» | the engine gets the value without its source (build/views.engine_set), so the pack cannot word an inferred value apart |
| H8 | the enclosure set left out PEI, PPSU and PPS | added: the Prusa PPSU and PPS guides say «requires an enclosed and heated chamber», the PEI guide a chamber of 85 - 90 °C | `enclosure_material` is practice (warn) |

## Review round 3 fixes (2026-12-31)
| id | what | decision | why / basis |
|---|---|---|---|
| B1 | «Temperatura patului 80 °C» (one value) was not read | `bed_temp_c` also reads one temperature after a bed-temperature label (lo = hi); ranges, «±», upper limits and a plain «pat ... la N °C» are not read this way (a part-removal sentence «încălzirea patului la 110 °C» is no print temperature) | the page's own words; `bed_temperature` stays practice (warn) |
| B2 | sanding text («hârtie abrazivă», «burete abraziv») read as abrasive = yes | those phrases are no filament property | a finishing tool is not the filament |
| B3 | sensors, toy motors, engine kits and audio cables were `printer_part` | a narrow veto moves them to uncertain | identity |
| B4 | should PA, PC, PAHT with no print temperature say «nu știm» like the other high-temperature materials? | no change to `high_temp_material` | Prusa asks 275 °C for PC (help.prusa3d.com/article/pc-and-pc-cf_165812) and 285 °C for polyamide (help.prusa3d.com/article/polyamide-nylon_167188); Prusament PC Blend at 275 ± 10 °C: «No special hot-end required» (prusament.com/materials/prusament-pc-blend/). No maker page found that asks for more than a standard hotend. Not checked: maker pages for PAHT, and PTFE-lined hotends; a buyer who gives a nozzle maximum already gets «nu știm» (T2) |

## Review round 4 (2026-12-31; independent test)
| id | what | decision | why / basis |
|---|---|---|---|
| C1 | nozzle temperatures written «± 370 – 420° C», «Extruder: 210-240°C», «210-220 grade», «˚C» were not read | read; a label-less cell only with «±» and a lower bound of 170 °C or more. This changes H2 for that one form; a bare range without the sign stays unread | a bed or drying temperature is below 170 °C |
| C2 | label-less bed cells («± 100 – 130°C», «90–110 °C») | not read | a label-less low range may be drying or heat resistance; the cell before it is out of reach of a sentence pattern (generic code) |
| C3 | a stated minimum nozzle and a demanded enclosure only warned | P13, P14: block with the page quote; soft wording still warns | a page limit (list) |
| C4 | Revo / Nextruder nozzles asked for the filament diameter; hotends had no mount | P12; `nozzle_family` also covers hotends (warn) | maker pages |
| C5 | V6 ↔ Revo and Bambu hotend on Nextruder: block asked by the review | not done: stays warn (N1). E3D says Revo nozzles do not fit V6 heater blocks, but that is one maker domain; no maker page was found about a Bambu hotend on a Nextruder | a physical block needs two independent domains |
| C6 | `nozzle_family` = Bambu Lab on both sides: fit? | «nu știm» (`match_lvl`), 2026-12-31 | the series (A1, X1 / P1, H2) have other hotends and the pack has one value for all of them |
| C6 | «reactivă la lumina UV de 405 nm», «destinată imprimantelor ... 405 nm» were not compared | the description is read after a light / wavelength / printer word | the sentence scope reader called them «ambiguous»; a range that covers 405 wins beside it (refine) |
| C7 | filament in variants 1,75 / 2,85: «depinde de variantă» | not changed (generic engine) | engine, not the pack |

