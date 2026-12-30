# Market principles (power tool accessories and consumables)

These are rules for the WHOLE market (every shop of `powertools`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 pack `diy` (levers/pachete/diy.json) and new research. Nothing below
is decided by Alex yet: the prudent verdict is used until he decides. Sources are in `evidence/powertools.json` (quote ids in the last column).
The v1 pack named shops in its `seen_on`, `readable_sites`, `blocked_sites` and rule evidence; none of that is carried over (no shop name or domain in git).
The v1 pack covered wall plugs, anchors and TV mounts too; those are another market (fixings) and are left out here.

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | The tool holder decides the shank. SDS-plus (10 mm) and SDS-max (18 mm) do not fit each other. A round or a hex shank needs a chuck, not the SDS holder. A hex 1/4" holder takes only hex. An SDS bit in a jaw chuck is a warning; a hex bit in a jaw chuck is unknown | Bosch rotary hammer help (Bosch made the SDS system), BAER, RUKO; SDS shank sizes (ISO 5468 test bits refer to them; the text is not open) | `bit_shank` | physical (block) | bosch_sds_plus, bosch_sds_chuck, baer_sds_max, baer_sds_plus, ruko_round, ruko_hex, ruko_not_universal |
| P2 | A round shank thicker than the largest chuck size does not enter | maker sheets (Bosch «1.5 / 13 mm», Makita «1/2"»), RUKO | `chuck_capacity` | physical (block) | bosch_gsb_chuck, makita_chuck, ruko_round |
| P3 | A disc larger than the grinder size cannot be guarded | EN 62841-2-3 warning text in the Bosch manual, Weiler | `disc_diameter` | safety (block) | bosch_outside_diameter, weiler_guard |
| P4 | A disc smaller than the grinder size: a warning (guard and flanges are for another size) | Bosch manual, Weiler | `disc_diameter_small` | practice (warn) | bosch_worn_wheels, weiler_match |
| P5 | The maximum speed marked on a disc is at least the grinder speed; else the disc can burst | EN 12413 / EN 13236 marking; EN 62841-2-3 warning in the Bosch manual; SafeWork NSW; Weiler | `disc_speed` | safety (block) | bosch_rated_speed, nsw_speed, weiler_rpm |
| P6 | An X-LOCK grinder takes only X-LOCK accessories. A 115/125 mm X-LOCK disc also fits a classic grinder (22,23 mm, flange and nut). A bigger X-LOCK disc on a classic grinder is unknown | Bosch X-LOCK FAQ, Makita USA and Makita NZ X-LOCK pages, SafeWork NSW (a disc sits on its spindle without play) | `grinder_mount` | physical (block) | bosch_xlock_no_conv, bosch_xlock_back, makita_xlock_only, makita_nz_xlock, nsw_fit |
| P7 | A saw blade bore matches the saw arbor; a reducing ring the page lists is one more accepted bore | EN 62841-2-5 warning text in the Bosch manual, SafeWork NSW | `blade_bore` | physical (block) | bosch_saw_arbour, nsw_fit |
| P8 | A blade larger than the saw takes does not fit under the guard | Bosch manual (accessory within the tool capacity), Weiler | `blade_diameter` | safety (block) | bosch_outside_diameter, weiler_guard |
| P9 | A blade smaller than the saw size: a warning (less cutting depth) | Weiler | `blade_diameter_small` | practice (warn) | weiler_match |
| P10 | The maximum speed of a saw blade (EN 847-1 marking) is higher than the saw no-load speed | Bosch manual «Fitting», Weiler | `blade_speed` | safety (block) | bosch_saw_speed, weiler_rpm |
| P11 | A battery, a charger or a bare cordless tool fits only its own platform (maker system or alliance: Makita LXT, Makita XGT 40V, Milwaukee M18 / M12, Bosch Professional 18V = AMPShare, CAS 18V, Einhell Power X-Change). The voltage alone never proves a fit | Milwaukee FAQ and M18 system page, AMPShare, Metabo CAS, Makita LXT and XGT pages, Einhell battery page | `battery_platform`, `tool_platform` | standard (block) | milwaukee_m18, milwaukee_m18_mark, ampshare_bosch, metabo_cas, makita_lxt, makita_xgt, einhell_pxc |
| P12 | A Makita LXT battery of 4 Ah or more works only on LXT tools with the star: a warning | Makita NZ LXT page | `lxt_star` | practice (warn) | makita_lxt_star |
| P13 | A Starlock accessory fits Starlock, StarlockPlus, StarlockMax and OIS tools; an accessory fits a tool of its own class; StarlockPlus fits StarlockMax. Every other pair is unknown (sources disagree) | Bosch USA Starlock page, FEIN FAQ | `osc_interface` | standard (never blocks) | bosch_starlock_any, fein_three_fittings, fein_fits_all |

Block rules and their two independent domains: `bit_shank` (bosch-pt.com, baer.tools, ruko.de), `chuck_capacity` (bosch-professional.com,
makitatools.com, ruko.de), `disc_diameter` and `blade_diameter` (bosch-pt.co.in, weilerabrasives.com), `disc_speed` (bosch-pt.co.in,
safework.nsw.gov.au, weilerabrasives.com), `grinder_mount` (bosch-professional.com, makitatools.com, makita.co.nz, safework.nsw.gov.au),
`blade_bore` (bosch-pt.com.au, safework.nsw.gov.au), `blade_speed` (bosch-pt.com.au, weilerabrasives.com), `battery_platform` and
`tool_platform` (milwaukeetool.com, ampshare.com, metabo.com, makitatools.com). No block rule rests on practice, premise or an assumed tolerance:
there is no tolerance in this pack. The EN standards (EN 12413, EN 13236, EN 847-1, EN 62841) are not open texts; the maker manuals quote
the EN 62841 warning texts, and they are cited instead.

Main slots (an unknown there is never lifted by a fitting optional part): `shank`, `disc`, `mount`, `bore`, `blade`, `platform`, `osc`.
The chuck, speed, smaller-size and LXT-star slots are optional.

What is read and what is not (0 false allows): a bare «SDS», «Bosch 18V» without the line, a speed with a thousands separator («12.250»)
or in m/s, a 10 mm mini-grinder bore and a jigsaw shank are NOT read: they stay unknown. An adapter page that names two shanks or two
platforms is a conflict = unknown.

## The v1 rules (pack `diy`, 15 engine rules; 35 graph rules)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `bit_drive` (enum_fit, standard, not verified) | screwdriver bit drive (PH2, PZ2, T25) vs the screw | **dropped** | screws are not in this market; no source read (known gap) |
| `charger_sys` (enum_fit, standard) | charger system vs battery system | **changed** to `battery_platform` | one platform enum for batteries and chargers; the v1 evidence was a shop page: now maker pages (Milwaukee, AMPShare, Metabo, Makita) |
| `battery_sys` (enum_fit, standard) | battery system vs tool system | **changed** to `battery_platform` and `tool_platform` | a bare tool («fără acumulator») is a product too; the rule applies only when the page names the platform |
| `adapter_from` (enum_fit, standard, not verified) | adapter input system | **dropped** | no adapter kind in v3 (adapter_bridge removed, RULE_KINDS.md P2c); an adapter page names two platforms = conflict = unknown |
| `adapter_to` (enum_fit, standard, not verified) | adapter output system | **dropped** | same reason |
| `saw_outer` (enum_fit num, tol 0 assumed) | blade diameter equal to the saw | **changed** to `blade_diameter` (safety, block when larger) and `blade_diameter_small` (practice, warn) | the equality was an assumed tolerance; a larger blade is a safety block (Bosch, Weiler), a smaller one still mounts |
| `saw_arbor` (enum_fit num, tol 0 assumed) | blade bore equal to the arbor | **changed** to `blade_bore` (enum_fit on a list, physical) | the bore and the reducing rings the page lists are a list; two domains (Bosch manual, SafeWork NSW) |
| `pendulum_shank` (enum_fit, standard, not verified) | jigsaw blade T or U shank | **dropped** | no maker quote says a T blade cannot go into a U holder; dual-shank blades exist (known gap) |
| `sander_attach` (enum_fit, standard, not verified) | hook-and-loop disc vs sander pad | **dropped** | the pad side is never on a page; sanding discs are a role without a rule |
| `cutoff_collet` (enum_fit num, tol 0,05 assumed) | rotary tool collet vs cut-off disc shank | **dropped** | rotary tools are not in scope; the tolerance was assumed |
| `bit_shank` (enum_fit, practice, warn) | SDS-plus shank vs hammer | **changed** to `bit_shank` (table, physical) | the holder/shank matrix with maker sources: SDS-plus vs SDS-max block, SDS in a jaw chuck warn, hex in a jaw chuck unknown |
| `bit_diameter` (enum_fit num, physical) | bit diameter vs wall plug | **dropped** | wall plugs are another market (fixings) |
| `anchor_metal_load` (range_fit, safety, /2 factor) | anchor load vs TV weight | **refuted**, dropped | the /2 factor (4 fixings) had no source (v1 evidence: premise only); fixings are another market |
| `anchor_plastic_load` (range_fit, safety, /2 factor) | same for plastic plugs | **refuted**, dropped | same reason |
| `hammer_mode` (requires, practice) | concrete plugs need a hammer drill | **dropped** | not verified in v1; fixings market |

New in v3 (no v1 rule): `chuck_capacity`, `disc_diameter`, `disc_diameter_small`, `disc_speed`, `grinder_mount`, `blade_speed`, `lxt_star`, `osc_interface`.

Graph rules of v1 (outside the engine): 207 and 535 (bit vs plug or anchor, fixings), 208 and 510 (bit shank vs chuck: now `bit_shank`),
209 (T25 drive, dropped), 210, 211, 221, 415 (platform: now `battery_platform` / `tool_platform`), 212, 213 (adapters, dropped), 214 and 454
(blade diameter and bore with the ring: now `blade_diameter`, `blade_bore` with the ring as a list), 215 (T/U shank, dropped), 216, 217
(sanding discs, dropped), 218 (collet, dropped), 219, 220, 416, 422-429, 500, 513 (suggestions and kits: no kit kind in v3), 501, 509,
511, 512, 533, 534 (anchors and TV mounts: other market; 511, 533, 534 had no source for the load factor).

## Left out (no v3 kind or no source)
- Battery adapters (`adapter_bridge`), kit suggestions (no kit kind), jigsaw T/U shank, sander pad attachment, rotary tool collets, screw drives: see known_gaps.json. Do not change the engine for them without Alex.
- The v1 tolerances (0 mm on blade diameter and bore, 0,05 mm on collets) were `assumed`: not kept.
- DeWalt XR / FlexVolt, Ryobi ONE+, Parkside, Makita CXT, HiKOKI MultiVolt and Bosch green (Power for ALL) platforms: no maker page read for their pairs;
  out of the enum (unknown). Makita XGT and Einhell Power X-Change are in the enum since round 2 (P11, a maker page each).

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | an SDS-plus bit in a three-jaw chuck | warn | (a) keep, (b) block |
| N2 | a bare «SDS» on a page | not read (unknown) | (a) keep, (b) read as SDS-plus |
| N3 | a StarlockPlus / StarlockMax accessory on a weaker tool | unknown | (a) keep, (b) block with a maker quote, (c) fits with a maker quote |
| N4 | a disc or blade smaller than the tool size | warn | (a) keep, (b) unknown |
| N5 | Bosch green 18V (Power for ALL) | not read | (a) keep, (b) same platform as Bosch Professional 18V with a maker quote |

## Round 2 (2026-12-11, from the AI answers of 15 real shops; task agent, prudent)
- Roles. Out-of-scope roles with no rule (the engine answers «nu știm»), so these products stop falling into a judged role: `reciprocating_saw`,
  `reciprocating_saw_blade`, `band_saw_blade`, `core_bit`, `hole_saw`, `straight_grinder`, `wire_brush`, `demolition_hammer`, `impact_wrench`.
  A «ciocan demolator» / «picamer» is no longer a rotary hammer. A hollow punch («preducea») is dropped (not a power tool product).
- Vetoes: a charger is a title that STARTS with «încărcător» (or a charger code); a tool, lamp, vacuum, jacket or kit «fără acumulator și
  încărcător» is never a charger; a car or phone charger is not a tool charger. «Flex» is a brand: only «flex unghiular» is a grinder. A hand chisel
  (wood, metal) is not an SDS chisel: the chisel role needs SDS, hex, a hammer or a demolition word. A diamond disc in a saw-blade category is a
  diamond disc; a «...×22,2» disc, a reducing ring, an HSS / DIN 1837-1838 slitting saw and a «dinți/tol» band blade are not circular-saw blades
  (uncertain). A wall-sander disc (225 mm, holes, velcro, «pereți») is a sanding disc, not a grinder disc.
- Titles: «ferăstrău / fierestrău vertical» is the jigsaw (Bosch writes «Ferăstrău vertical GST»); «foi abrazive» / «hârtie abrazivă» are
  sanding sheets; «Disc fibră vulcanică», «Disc cu diamant», «SDS - MAX» are read.
- Values. Shank `round` also from «CYL» (the Bosch CYL-3 / CYL-9 bits are named by their cylindrical shank) and «prindere cilindrică».
  Disc and blade speed with a dot thousands separator («8.500 rot/min», «13.300 rpm») ONLY when a speed unit follows; «rp/min»; a bare
  4-5 digit value only under its own key («Nr max de rotații: 5400»). blade_bore 32/40/50 and a grinder_mount «M14» thread: no value (no maker
  source read; they stay unknown). SDS-Quick, a hex 17 / 28 mm or a Morse taper shank: no value (the shank rule has no case for them).
- Platforms. Milwaukee: «if it's M18™ it fits» (Milwaukee M18 system page) - the M18™ mark or an M18 model code («M18BLH-502X») is
  `milwaukee_m18`. Makita XGT (40V, «its own tools, batteries and chargers») and Einhell Power X-Change («any Power X-Change device») added with a
  maker page each. A title that says «40V LXT» contradicts itself: LXT is not read when 40V / XGT is in the same text. Metabo CAS also from
  «LiHD ... CAS». Bosch blue model codes («GSR 18V-55», «GWS 18V-10») are NOT read: the Bosch pages read say only that the number in the
  name is the voltage (bosch-professional.com, 10.8V to 12V page) and no Bosch page states that a G... 18V code is the Professional 18V
  system (a product page that writes «Professional 18V» is still read). DeWalt XR / FlexVolt, HiKOKI MultiVolt and Bosch green
  Power for ALL stay unknown: their batteries cross platforms (FlexVolt in XR tools, MultiVolt in 18V tools), and a pair is a block or a fit
  only with a maker statement for that pair.


### Fit review after the round-2 rebuild (2026-12-11)
All 208 `fits` verdicts of the 15 t* shops were read. One was a false fit: a cutting disc page that names two sizes
(125 and 230 mm) got «Se potrivește» on a 125 mm grinder from the bore alone, because a range rule writes no part
when the product value is missing. Several more fits stood on one part only (a disc with no bore, a blade with no speed).
Fixes (0 false allows):
- `disc_size_unknown`: an abrasive or diamond disc with no single diameter on the page gives an explicit `unknown` part.
- `grinder_mount`: now also runs when the disc mount is missing, and then gives `unknown` (it held no `applies` gate after this change).
- `blade_size_unknown`: a circular saw blade with no diameter gives an explicit `unknown` part.
- `disc_speed_missing`, `blade_speed_missing`: no maximum speed on the page gives a `warn` part («check the speed printed on the disc»),
  not `unknown`: most discs and blades print the speed on the product, and a warning keeps the answer honest without hiding it.
  This is a lead decision point: make it `unknown` if a fit with a warning still counts as an allow.

## Round 3 (2026-12-11, review powertools round 1 fixes; task agent)
- Lead decision (Alex, 2026-12-11): `disc_speed_missing` and `blade_speed_missing` now give an explicit `unknown` part, not `warn`
  (hard rule: missing = unknown; the maximum speed is a safety value). A disc or blade with no maximum speed on the page never fits.
- Speed values: an «ideal» or recommended working speed is not the maximum speed. A figure after a range dash («6.000 – 7.000 rpm»,
  «8000-10000 rpm») is not read, and a page that writes «viteza ideală / recomandată / optimă» or «de lucru recomandată» gives no
  speed value (veto `working_speed` in attr_synonyms). It blocked a 125 mm flap disc for both grinder buyers (a false block).
- port_applies (the public «missing» numbers): `battery_platform` is a port of a tool only when the tool is cordless; a page read as
  corded (new optional port `power_source`: a watt rating, 220-400 V, «pneumatic», «cablu de alimentare», «cu fir») is `not_applicable`.
  Batteries and chargers keep the port. `shank_mm` is a port of round-shank bits only: an SDS or hex shank is `not_applicable`.
  `power_source` is in port_optional (never published, never asked); both a cordless and a corded word on one page = unknown.
  `tool_platform` does not run on a page read as corded.
- Roles (vetoes; the AI category map gave most of them): a laser level, a rangefinder cell, a tiller, a pump, a sprayer, a hedge-shear
  kit, a heated-clothing pack, a chainsaw battery, a concrete vibrator and loose 3,6-3,7 V / AA / 18650 cells are no `tool_battery`
  (uncertain); an impact wrench sold with batteries is `impact_wrench`. A multi-tool (scula / unealta multifuncționala) is no
  `oscillating_blade` (it is `multitool`); a dust-extraction part or a garden trimmer attachment is uncertain. A hand multitool
  («16 in 1»), a set of sanding sheets or blades and a heat-gun kit are no `multitool`. A core-bit extension («prelungitor») is no
  `drill_bit`.
- Unknown twins (lead, test_unknown_twins): `bit_shank_unknown` gives «Nu știm» for a bit, chisel or screwdriver bit with no
  shank on the page (it also covers `chuck_capacity`: a round shank with no diameter in a jaw chuck is already unknown in `bit_shank`).
  `tool_platform` now runs on every tool page not read as corded: no platform on the page gives its `missing_prod` «Nu știm».
- Not done here (other owners): the t14 parse of category pages and related-product titles (extract code), the powertools held-out set.

## 2026-12-31: error classes from an independent test
- `chisel_action` (new, block, physical): a chisel needs hammer action and the hammer lock, so a jaw chuck blocks it. A drill bit with
  an SDS shank stays a warning (it still drills in a jaw chuck). Basis: Bosch hammer manual, RUKO shank guide.
- `bit_shank`: shank values `hex` (size not stated: unknown in a jaw chuck or 1/4" holder) and `hex_large` (17-30 mm: block there). Both
  block in SDS. «DIN 338» = round shank; the shank diameter is never taken from the drill diameter.
- `core_mount`, `core_speed`, `core_speed_missing` (new): core bits are judged. M14 on an X-LOCK grinder blocks (Bosch, Makita X-LOCK
  pages; Metabo M14 core bit page). A core bit with no mount on the page is unknown.
- `blade_ring` (new): reducing rings listed in the text are accepted bores; rings named without sizes make a bore mismatch unknown, never
  a block. «Not included» / «sold separately» rings do not count.
- `grinder_mount`: a disc with a 25,4 mm bore blocks on a 22,23 mm or X-LOCK grinder; with a ring named on the page it is unknown.
- Platforms: «M14 și M18» / «M1418» chargers read M18; «Bosch Professional G.. 18V» in a title reads the Professional 18V system.
  «18 V» alone stays unknown. Bosch «Power for ALL» stays not read (open question).
- Not done: loose reducing rings have no role (1 product in all shops; its verdict needs the blade's bore, which the buyer does not give).
