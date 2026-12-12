# Market principles (wheel fixing: bolts, nuts, studs, spacers, PCD adapters, centring rings, valves, TPMS)

These are rules for the WHOLE market (every shop of `wheels`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Ported on 2026-12-11 from the v1 pack `auto` (wheel part) and the v1 file `decisions_wheels.md`. Deep research done on 2026-12-11:
every engine rule names a quote of `evidence/wheels.json` (rule fields `evidence_id`, `evidence_url`, `evidence_quote`, and
`evidence_also` for the second source). No shop page is a source; the v1 shop quotes stay in the rule field `src` as history.

## Principles (with a basis; the quotes are in `evidence/wheels.json`)
| id | principle | standard (name and number) | rules | basis | quotes |
|---|---|---|---|---|---|
| W1 | Thread: a bolt, nut, stud or a spacer's own fastener must have the car thread (diameter AND pitch: M14x1.5 is not M14x1.25) | ISO 68-1 / ISO 261 / ISO 965 (ISO general-purpose metric screw threads) | `bolt_thread`, `spacer_thread`, `spacer_thread_list` (list: the page names the threads), `spacer_thread_unknown`, `adapter_thread_unknown` (practice, warn) | standard | `mcgard_thread`, `iso_thread_designation`, `hr_dra_threads`, `hr_drm_studs` |
| W2 | Inch and metric threads never screw together (1/2 in = 12,7 mm; M12, M14) | ASME B1.1 (Unified Inch Screw Threads) vs ISO 261 | `inch_thread_nut`, `inch_thread_spacer` | physical | `uts_inch`, `mcgard_thread`, `iso_thread_designation` |
| W3 | Seat: the bolt or nut seat must be the seat of the wheel (cone 60° / sphere / flat / shank: the flat seat with a guide and a washer of Japanese nuts, «ghidaj»); a sphere seat also by its radius (R12 / R13 / R14) | DIN 74361 (Scheibenräder für Kraftwagen und Anhängefahrzeuge; named on the reference page) | `bolt_seat`, `seat_radius` | physical | `mcgard_seat`, `wheel_sizing_seats`, `din_nut_fits_rim`, `mcgard_seat_styles`, `lug_nut_shank` |
| W4 | Fastener type: a hub has threaded holes (bolts) or fixed studs (nuts); a press-in stud needs a smooth bore. A double-mount spacer is fixed by bolts on a bolt hub, by nuts on a stud hub | none (physical fact of the hub; maker sheet H&R DRA / DRM) | `fastener_type`, `spacer_fixing` | physical | `lug_bolt_hub`, `hr_dra_threads`, `hr_drm_studs` |
| W5 | Centre bore: a hole smaller than the hub (or a collar bigger than the rim bore) does not go on. A centring ring must match the hub (inner side) and the rim bore (outer side). Values written with one decimal or as whole numbers are rounded: a short within the band (0,15 mm for one decimal, 0,99 mm for a whole number) is **Atenție**; more is **Nu se potrivește**. A ring too small (hole under the hub, outer side over the rim bore) is **Nu se potrivește**; a ring more than 0,2 mm too large (loose) is **Atenție** (O1, round 2) | none for passenger cars (ISO 4107 covers trucks); rounding = implied uncertainty of a written value | `spacer_hub`, `spacer_hub_dec1`, `spacer_hub_int`, `adapter_hub`, `adapter_hub_dec1`, `adapter_hub_int`, `spacer_rim`, `ring_inner`, `ring_outer`; `spacer_hub_unread`, `ring_inner_unread` (unknown); `ring_outer_unread`, `ring_outer_no_rim` (practice, warn) | physical | `wheel_sizing_bore`, `hr_hubcentric`, `hr_hub_adapter`, `ring_matches_hub`, `rounding_half_unit` |
| W6 | Bolt pattern: a spacer, or the car side of a PCD adapter, has the car pattern (number of bolts x bolt circle in mm) | none (bolt circle / PCD, reference) | `spacer_pattern`, `adapter_pcd` | standard | `wheel_sizing_pcd`, `hr_adapter_pattern` |
| W7 | Valve hole: a valve is made for one rim hole (passenger car snap-in 11,3 +0,4 mm = 0.453 in, pack value `11.5`; a page that writes 11,3 mm keeps the value `11.3`, which the rule reads as `11.5` (alias); truck clamp-in V3.20.x 9,7 mm; TR415 0.625 in, pack value `16`) | ISO 14960-2:2024 (clamp-in tubeless tyre valve, rim hole 11,3 mm); ETRTO V2.03.x / V3.20.x valve codes | `valve_hole` | physical | `iso14960_valve_hole`, `schrader_snap_in`, `wegmann_tr413`, `wegmann_v3_20_1` |
| W8 | TPMS: a TPMS valve is part of the sensor (a plain valve is **Atenție** on a car with TPMS); a sensor is chosen by car model, year and protocol (**Nu știm** without a model list) | ISO 24163-1:2024 (clamp-in tyre valves for TPMS) | `valve_tpms_note` (practice, warn), `tpms_fit` (list, unknown only) | practice / list | `iso24163_tpms_valve`, `tpms_vehicle_signals` |
| W9 | Vehicle kind: a part the page names for trucks, ATVs, tractors or motorcycles is not a passenger-car part (the page title is the quote) | ISO 4107:2023 (commercial vehicles, wheel-hub attachment dimensions) | `vehicle_kind_car` | identity | `iso4107_commercial`, `wegmann_v3_20_1` |
| W10 | Model-specific parts (a part for named car models) and tools: **Nu știm** unless the page names the buyer's car or head size | ISO 4107:2023 («do not imply that the wheel is interchangeable») | `vehicle_part`, `tool_fit` (list, unknown only) | list | `iso4107_not_interchangeable`, `din_wrench_size` |
| W11 | Length: a single-mount spacer needs bolts longer by its thickness; a bolt page that asks to check the length against the original bolt = **Atenție** | none (maker sheets H&R DR, McGard) | `spacer_bolt_length`, `bolt_length_check` | practice (warn only) | `hr_dr_longer`, `mcgard_length` |
| W12 | Wrench size of a bolt cover (17 / 19 / 21 mm) different from the car = **Atenție** | none (reference: DIN fastener heads) | `cover_wrench` | practice (warn only) | `din_wrench_size` |

### Decided by Alex in v1 (unchanged in v3)
| date | id | principle | decision | applied as |
|---|---|---|---|---|
| 2026-11-28 | A1 | A press-in wheel stud (BOLT ROATA, knurled) on a car with bolts in the hub | **Nu se potrivește** | W4, rule `fastener_type` |
| 2026-11-28 | A2 | A spacer or adapter centre hole up to 0,15 mm under the hub, values written with one decimal | **Atenție** (published values are rounded); more = block; two decimals = strict | W5, rules `*_hub_dec1`; v3 adds `*_hub_int` (whole numbers, 0,99 mm) |
| 2026-11-28 | A3 (C6) | A centring ring whose inner side fits, the buyer gives no rim bore | **Atenție** (never «Se potrivește») | rule `ring_outer_no_rim` |
| 2026-11-29 | A4 | Valves, valve accessories and TPMS sensors stay in the market | kept | W7, W8; roles `tyre_valve`, `tpms_sensor`, `valve_accessory` |
| 2026-11-29 | A5 | A part the page names for ATVs, trucks, tractors or motorcycles, asked for a passenger car | **Nu se potrivește**, the page title as the quote | W9 |
| 2026-11-29 | A6 | A spacer of 8 mm or more, mount and own thread not on the page | **Atenție** | W11, rule `spacer_bolt_length` |
| 2026-11-29 | A7 | A fitting bolt whose page asks to check the length against the original | **Atenție, only when the page asks** | W11, rule `bolt_length_check` |
| 2026-11-29 | A8 | The valve hole of the passenger-car reference hosts | 11.5 mm on the six passenger-car hosts | `hosts.json` |

### Round 2 (2026-12-11, from the AI answers of the built shops w01-w11)
| id | principle | decision | applied as |
|---|---|---|---|
| R2-1 | O1: a centring ring more than 0,2 mm too large (hole over the hub, outer side under the rim bore) | **Atenție**: it goes on but no source gives the play that still centres; a ring too small stays **Nu se potrivește** (physical) | `ring_inner`, `ring_outer` (`edge.hi` 0,2 mm, `edge_lvl` warn) |
| R2-2 | A valve page that writes the rim hole as 11,3 mm | value `11.3`, the 11,5 mm class (ISO 14960 and Wegmann write 11,3 +0,4 mm; Schrader 0.453 in) | `valve_hole` (alias 11.3 -> 11.5), `attr_synonyms/valve_hole.json` (refine) |
| R2-3 | A nut whose page writes «ghidaj» as its seat (Japanese nuts: flat seat with a guide and a washer) | value `shank`, its own seat style (McGard: «cone, radius, flat, shank»); «plat cu saiba» alone stays `flat` (also the flat washer nuts of other makes) | `bolt_seat`, `attr_synonyms/mounting_seat.json` |
| R2-4 | Exhaust and turbo flanges, cylinder-head studs, steering-wheel hubs and spacers, balancing-machine nuts, flanges and caps, blow-off valves | not wheel parts: role `uncertain` (vetoes in `role_rules.json`); suspension spacers and lift flanges: `car_part` | `role_rules.json` veto |
| R2-5 | Valves, valve caps, cores, extensions, plugs and valve tools in a «caps» or «valves» category | the title names the role (`tyre_valve`, `valve_accessory`, `tool`); never a bolt cover (no wrench-size question) | `role_rules.json` veto |
| R2-6 | Universal wheel covers and centre caps | role `wheel_cover` (catalogue, family `wheel_cover`), outside the scope: no ports, «Nu știm»; never `car_part` | `roles.json`, `role_rules.json`, `role_labels.json` |

### Twins round (2026-12-12, tests/packs/test_unknown_twins.py: a missing product value is never skipped)
| id | case | before | now |
|---|---|---|---|
| T1 | an adapter whose page gives no car-side centre hole, a buyer who gave the hub | silent: the pattern alone could say «fits» | `adapter_hub_unread`: **Nu știm** (twin of `spacer_hub_unread`) |
| T2 | an adapter, or a spacer whose mount is double or not read, whose page does not say how it is fixed on the car (bolts or nuts) | silent | `spacer_fixing_unread`: **Nu știm**; a slip-on (single) spacer has no fixing of its own: no part |
| T3 | a spacer whose page gives neither the mount nor its own thread | silent on the thread (only the length warning) | `spacer_thread_unknown` third case: **Atenție** (same level as the double-mount case) |
| T4 | a stud whose page does not say press-in or screw-in, a car with bolts | **Nu se potrivește** (a missing value blocked) | `fastener_type`: **Nu știm**; a press-in stud still blocks (A1), a screw-in stud is never blocked |
| T5 | `ring_outer`, `spacer_rim` (the buyer's rim bore) | no reference car gives a rim bore (a rim value, not a car value) | exempt in the generic test; their unread paths (`ring_outer_unread` warn, `spacer_hub_unread` unknown) are tested in `test_wheels_pack.py` with a rim bore added to the Golf |
| T6 | `fastener_type` for bolts and nuts | it reads the role and the buyer's fastener, no product value | exempt in the generic test (only the stud reads a product value: T4) |

### What the deep research changed (2026-12-11)
- No rule changed its verdict. The 35 rules of the v3 port were checked against the hard rules:
  - no block rule has basis `practice` or `premise`: the 8 practice rules (`bolt_length_check`, `spacer_bolt_length`, `spacer_thread_unknown`,
    `adapter_thread_unknown`, `ring_outer_unread`, `ring_outer_no_rim`, `valve_tpms_note`, `cover_wrench`) have only warn cases or are capped
    to warn by the engine (`cover_wrench` is an `enum_fit` whose mismatch message already says «Atenție»);
  - no tolerance is `assumed`: the warn bands of `spacer_hub_dec1`, `spacer_hub_int`, `adapter_hub_dec1`, `adapter_hub_int`, `ring_inner`,
    `ring_outer` now carry `tolerance.source: rounding_half_unit`. Each band is wider than the implied uncertainty of the written value
    (± 0,05 mm for one decimal, ± 0,5 mm for a whole number, 0,1 mm for the difference of two one-decimal values), so a block outside a
    band is certain; the extra width only moves cases from block to warn.
- Every rule that can block now has 2 independent sites, one of them a standard body (iso.org) or a maker sheet (McGard, H&R, Schrader-Pacific,
  Wegmann). The v1 sources that were shop pages (a Polish wheel shop, Romanian shops) are not sources in v3.
- v1 evidence not used again: the Tire Review article (HTTP 403 on 2026-12-11), the Rema Tip Top TR413 page (HTTP 404), and the two
  TR415 sources (a parts retailer and a shop). The TR415 value stays with one maker source (open question).

## Every v1 wheel rule
v1 had 45 engine rules in `auto.json` `engine.rules` (wheel and bike / moto / bulb parts of one pack) and 24 wheel-part graph rules
(`rules`, ids 176-180 and 466-484). The v3 port kept 28 engine rules (4 of them split, 7 new ids: 35 rules) and dropped 17.

### v1 engine rules
| v1 rule | v3 | why |
|---|---|---|
| `bolt_thread` | kept | W1; evidence moved from a shop quote to McGard + ISO thread designation |
| `bolt_seat` | kept | W3 |
| `seat_radius` | kept | W3; McGard «different seat size» |
| `fastener_type` | kept | W4, decision A1 |
| `inch_thread_nut` | kept | W2 |
| `inch_thread_spacer` | kept | W2 |
| `bolt_length_check` | kept | W11, practice (warn only) |
| `spacer_pattern` | kept | W6 |
| `spacer_fixing` | kept | W4 |
| `spacer_bolt_length` | kept | W11, practice (warn only) |
| `spacer_thread` | kept | W1 |
| `spacer_thread_list` | kept | W1, basis list (blocks only with the page quote) |
| `spacer_thread_unknown` | kept | W1, practice (warn) |
| `adapter_pcd` | kept | W6 |
| `adapter_thread_unknown` | kept | W1, practice (warn) |
| `ring_outer_unread` | kept | W5, practice (warn) |
| `valve_hole` | kept | W7; ISO 14960-2 added as the standard body |
| `valve_tpms_note` | kept | W8, practice (warn) |
| `tpms_fit` | kept | W8, unknown only |
| `cover_wrench` | kept | W12, practice (warn) |
| `tool_fit` | kept | W10, unknown only |
| `vehicle_part` | kept | W10, unknown only |
| `vehicle_kind_car` | kept | W9, decision A5 |
| `ring_inner` | changed | v1 kind `contain` (play_warn 0,2, loose = block) written as `range_fit` on the play; split off `ring_inner_unread` (unknown when the page gives no inner side). W5 |
| `ring_outer` | changed | as `ring_inner`; split off `ring_outer_no_rim` (decision A3: buyer gives no rim bore = warn). W5 |
| `spacer_rim` | changed | v1 `contain` written as `range_fit` (collar bigger than the rim bore = block; more than 0,2 mm smaller = warn) |
| `spacer_hub` | changed | v1 `contain` with `rounded_dec` split by the decimals the page writes: `spacer_hub` (2 decimals, strict), `spacer_hub_dec1` (0,15 mm band), `spacer_hub_int` (0,99 mm band), `spacer_hub_unread` (unknown). Decision A2 |
| `adapter_hub` | changed | as `spacer_hub`: `adapter_hub`, `adapter_hub_dec1`, `adapter_hub_int` |
| `rim_vehicle` | dropped | rim against a car model list: the v3 engine has no `model_list` kind; no rim role in the market (open question) |
| `rim_bolts` | dropped | rim role not in the market (v1 rounds sent rim pages to `car_part`) |
| `rim_pcd` | dropped | same |
| `rim_et` | dropped | same; also basis practice with an ET range no car gives |
| `rim_hub_bore` | dropped | same; the relation lives on in W5 for spacers and rings |
| `rim_oem_size` | dropped | same |
| `tyre_rim` | dropped | tyres are not in the market (no tyre case in the v1 rounds) |
| `tyre_oem` | dropped | same |
| `tube_etrto` | dropped | bike part: another market |
| `tube_valve` | dropped | bike part: another market |
| `cassette_freehub` | dropped | bike part: another market |
| `rotor_mount` | dropped | bike part: another market |
| `rotor_list` | dropped | bike part: another market |
| `pad_code` | dropped | bike part: another market |
| `chain_std` | dropped | bike part: another market |
| `moto_series` | dropped | motorcycle chain: another market |
| `bulb_base` | dropped | car bulbs: market `carbulbs` |

### v1 graph rules of the wheel part (`auto.json` `rules`)
| v1 rule | text | v3 | why |
|---|---|---|---|
| 176 | tyre.rim_diameter_in == rim.diameter_in | dropped | tyres not in the market |
| 177 | tyre width approved for the rim width | dropped | tyres not in the market |
| 178 | car in rim.compatible_vehicles | dropped | rims not in the market; no `model_list` kind (see `vehicle_part`) |
| 179 | rim ET within the car range | dropped | rims not in the market |
| 180 | tyre size in the car OEM sizes | dropped | tyres not in the market |
| 466 | rim bolt count and PCD == car | changed | lives on for spacers and adapters as W6 (`spacer_pattern`, `adapter_pcd`) |
| 467 | rim centre bore >= car hub | changed | lives on for spacers and adapters as W5 (`spacer_hub*`, `adapter_hub*`, `spacer_rim`) |
| 468 | rim bore > hub -> a centring ring | changed | the ring is its own product: W5 (`ring_inner`, `ring_outer`) |
| 469 | ring outer == rim bore | kept | `ring_outer` |
| 470 | ring inner == car hub | kept | `ring_inner` |
| 471 | bolt seat == rim seat | kept | `bolt_seat`, `seat_radius` (the rim seat is the car's reference seat in `hosts.json`) |
| 472 | bolt thread == car thread | kept | `bolt_thread` and the spacer thread rules |
| 473 | bolt thread length matched to the rim seat depth (+ spacer) | dropped | no port for the rim seat depth or the original length (known gap); warn rules W11 instead |
| 474 | engaged thread >= 12 mm after rim + spacer (safety) | dropped | same; McGard gives «at least the thread diameter», kept as a known gap |
| 475 | bolt length >= base length + spacer thickness | changed | warn only: `spacer_bolt_length` (the base length is not known) |
| 476 | some rim / car pairs need spacers and special bolts | dropped | a suggestion, not a fit rule |
| 477 | a rim set ships without bolts | dropped | a suggestion, not a fit rule |
| 478 | rim TPMS compatible | dropped | rims not in the market |
| 479 | car with active TPMS -> sensor | changed | `valve_tpms_note` (warn), `tpms_fit` (unknown) |
| 480 | TPMS with rims -> valves dropped | dropped | a suggestion, not a fit rule |
| 481 | rim diameter in the car sizes | dropped | rims not in the market |
| 482 | polished rim not for winter | dropped | practice advice about rims |
| 483 | 4 x rim load >= car mass | dropped | rims not in the market (safety rule to add with a rim role) |
| 484 | cover size == bolt wrench size | kept | `cover_wrench` (practice, warn) |

The v1 refuted rule of the `auto` pack (`INFIRMATE.md`, #190 sprocket pitch) is a motorcycle rule, not a wheel rule.

## Open principles (Alex decides; until then the prudent verdict stays)
| id | principle | prudent verdict now | choices |
|---|---|---|---|
| O1 | A centring ring more than 0,2 mm larger than the hub (or 0,2 mm smaller than the rim bore). The sources say the ring must match; no source gives the play that still centres | **Atenție** above 0,2 mm since round 2 (R2-1; no source for the play); up to 0,2 mm = **Se potrivește** | (a) keep the warn, (b) a block once a maker sheet gives the play |
| O2 | Rims and tyres in the market | not judged (rim pages go to `car_part`) | (a) keep out, (b) a rim role with W5 / W6 / W3 and a `model_list` kind in the engine |
| O3 | TR415 (16 mm) and V3.20.x (9,7 mm) valve codes with one maker source each | read from the code | (a) keep, (b) read the hole only when the page writes it |

`pack/open_questions.json` and `pack/known_gaps.json` list the same items for the tools.
