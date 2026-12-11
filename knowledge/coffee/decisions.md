# Market principles (espresso and capsule machine accessories, parts and consumables)

These are rules for the WHOLE market (every shop of `coffee`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.
Market created on 2026-12-11 by a task agent from the v1 pack `coffee` (levers/pachete/coffee.json, make_engine/coffee.py,
converted/coffee.engine.json, evidence/coffee.json, INFIRMATE.md) and new research. Nothing below is decided by Alex yet: the prudent
verdict is used until he decides. Sources are in `evidence/coffee.json` (quote ids in the last column).
The v1 pack named shops in its rule evidence, `readable_sites` and its notes (shop blogs as sources); none of that is carried over
(no shop name or domain in git, no retailer page as a source).
The v1 pack was mostly pour-over (V60, AeroPress, French press, kettles, scales). v3 keeps the V60 and AeroPress paper filter rules and
the moka pot rule, and adds what an espresso and capsule shop sells: capsules per system, water filter cartridges, grinder burrs.

## Principles
| id | principle | standard / source | rule ids | basis | quotes |
|---|---|---|---|---|---|
| P1 | A tamper, a distributor or a puck screen is made for one portafilter size. 1 mm or more over the buyer's size does not enter the basket (block). A little over the size is unknown (too close). Smaller is a warning (a ring of loose coffee). A tamper base of 58,0-58,35 mm fits a 58 mm basket | Breville and De'Longhi tamper pages (one size each), Decent Espresso basket page | `pf_tool_size` | physical (block) | breville_tamper_54, delonghi_tamper_51, decent_58_35, decent_no_58_5, decent_smaller |
| P2 | A machine has ONE portafilter size. A portafilter, a basket, a blind basket or a dosing funnel of another class does not fit (block). The same class: a basket is a warning (fits most portafilters of the class, not all), a portafilter is unknown (the lugs differ between machines), a funnel fits | Breville Barista Express sheet, De'Longhi tamper page, Decent Espresso basket page | `pf_class` | physical (block) | breville_pf_54, delonghi_tamper_51, decent_baskets_most |
| P3 | A range the page writes («57-58,4 mm») holds the buyer's portafilter size; outside it is a block that cites the page | the page itself; De'Longhi (a part names the portafilter sizes it fits) | `pf_range` | list (block only with the page quote) | delonghi_tamper_51 |
| P4 | A capsule fits the machines of its own system. Nespresso Original and Vertuo never mix. A T DISC works only in TASSIMO. A page with a bare «Nespresso», Dolce Gusto vs NEO, Nespresso Professional, Lavazza Blue vs Espresso Point: unknown | Nespresso FAQ and shop pages, Which?, TASSIMO, NESCAFÉ Dolce Gusto FAQ, Lavazza | `capsule_system` | physical (block) | nespresso_lines, nespresso_interact, nespresso_vertuo_only, which_two_systems, tassimo_only, tassimo_own_design, nescafe_designed, lavazza_for_nespresso |
| P5 | A same-system capsule that the sources say does not fit every machine: a Vertuo capsule (sizes), an A Modo Mio capsule (Espria, Magia, Fantasia), a third-party capsule «compatibil» with Original (most machines): a warning | Which?, Lavazza UK | `capsule_line_note` | practice (warn) | which_vertuo_sizes, which_third_party, lavazza_amm_exceptions |
| P6 | A water filter cartridge fits the machines of its maker system (Philips / Saeco AquaClean, Bosch / Siemens BRITA Intenza, De'Longhi DLSC002, JURA CLARIS, Krups F088, Melitta Pro Aqua). Two types of one maker are unknown | Philips AquaClean page, Bosch TCZ7003 page | `water_filter_system` | identity (block) | philips_aquaclean_only, bosch_filter_bosch |
| P7 | A burr set of another diameter than the grinder does not fit. The same diameter is NOT proof: burrs are model-specific (unknown, never fits) | Baratza ring burr page, Mahlkönig X54 burr page | `burr_size` | physical (block) | baratza_only_models, mahlkoenig_original_spec |
| P8 | V60 paper is sold per dripper size (01, 02, 03); another size is a warning | Hario UK (one domain) | `v60_filter_size` | practice (warn) | hario_v60_sizes |
| P9 | Standard AeroPress filters fit Original, Clear, Premium, Go and Go Plus; the XL takes XL filters; a mismatch is a warning | AeroPress filter guide (one domain) | `aeropress_filter_size` | practice (warn) | aeropress_standard, aeropress_xl |
| P10 | A moka pot that the page says does not work on induction does not work on an induction hob (it needs an adapter plate) | Bosch induction pages (hob maker), Bialetti induction plate | `moka_induction` | physical (block) | bosch_ferromagnetic, bosch_aluminium, bialetti_plate |

Block rules and their two independent domains: `pf_tool_size` (breville.com, delonghi.com, decentespresso.com), `pf_class` (breville.com,
delonghi.com, decentespresso.com), `capsule_system` (contact.nespresso.com, nespresso.com, which.co.uk, tassimo.com, nescafe.com, lavazza.com),
`water_filter_system` (usa.philips.com, bosch-home.com), `burr_size` (baratza.com, mahlkoenig.com), `moka_induction` (bosch-home.co.uk,
bosch-home.com, bialetti.co.nz). `pf_range` has basis list: it blocks only with the page quote. No block rule rests on practice, premise or an
assumed tolerance: there is no tolerance in this pack (the class steps 49, 51, 53, 54, 57, 58 mm are the maker sizes; the 58,35 mm band is the
Decent quote).

Main slots (an unknown there is never lifted by a fitting optional part): `pf`, `capsule`, `water_filter`, `burr`, `paper_filter`, `hob`.
The page-range slot `pf_range` and the capsule note `capsule_note` are optional.

What is read and what is not (0 false allows): a list of sizes («51/53/58 mm»), a range read as one size, «compatibil Nespresso» without
the line, «Lavazza» without «A Modo Mio», a bare «BRITA Intenza» or «Claris» (two makers use the name), and «aluminiu» alone on a moka pot
are NOT read: they stay unknown. A page that names two capsule systems or two filter types is a conflict = unknown.

## The v1 rules (pack `coffee`: 7 engine rules, 27 graph rules)
| v1 rule | what it did | v3 | why |
|---|---|---|---|
| `pf_dia` (enum_fit num, standard, tol 0,6 mm web_claim) | tamper, base, leveler, puck screen, blind basket, portafilter diameter = the buyer's portafilter | **changed** to `pf_tool_size` (tools) and `pf_class` (parts) | the +-0,6 mm band came from a shop blog (web_claim): dropped. Maker sources now (Breville, De'Longhi, Decent); a larger tool blocks from 1 mm over, a little over is unknown, smaller warns |
| `pf_range` (range_fit, standard, tol 0,6 mm web_claim) | range written on the page | **changed** to `pf_range` (basis list, no tolerance) | the range is the page's claim: a block cites the page; the 0,6 mm band dropped |
| `handle_thread` (thread_family, standard) | tamper handle thread M8 / M6 | **dropped** | the thread_family kind is not in v3; no page named a thread (v1 open question) |
| `filter_size` (enum_fit, standard) | V60 paper size vs dripper size | **changed** to `v60_filter_size` (practice, warn) | one maker domain only (Hario): a mismatch warns |
| `filter_family` (enum_fit, standard) | paper family (V60, Kalita, Chemex, Moccamaster) vs dripper | **dropped** | no second source; the multi-family pages were unknown anyway (known gap) |
| `aero_filter` (enum_fit, standard, XL half assumed) | AeroPress standard vs XL | **changed** to `aeropress_filter_size` (practice) | the XL half now has its quote; one domain only: warn |
| `moka_induction` (table, physical) | aluminium moka pot on induction | **kept** as `moka_induction` | the hob maker (Bosch) and Bialetti; only the page's yes / no is read, never the material |
| `r310` blind basket vs portafilter (block, premise) | basket diameter class | **changed** into `pf_class` | maker sources replace the premise |
| `r311` tamper vs portafilter (warn, page rule) | tamper size class | **changed** into `pf_tool_size` | maker sources |
| `r312` tamper base vs tamper (block, premise) | base diameter = tamper | **dropped** | a base is judged against the portafilter (`pf_tool_size` when the role is a tamper); no source for base vs handle |
| `r313` tamper handle vs base thread (M8) | thread | **dropped** | no page (see `handle_thread`) |
| `r314` tamper handle head 53 / 58 | head size | **dropped** | no page |
| `r315` distributor vs portafilter (block, premise) | distributor size | **changed** into `pf_tool_size` | maker sources |
| `r316` puck screen vs portafilter (block, premise) | puck screen size | **changed** into `pf_tool_size` | maker sources; a puck screen a little over the size is unknown |
| `r317` dosing funnel 57-58,4 mm | funnel range | **changed** into `pf_range` | basis list |
| `r318` dosing funnel 57-60 mm | funnel range | **changed** into `pf_range` | basis list |
| `r319` V60 paper vs dripper size | size | **changed** to `v60_filter_size` | see `filter_size` |
| `r320` AeroPress filter by model (Go -> Go) | model equality | **refuted** (INFIRMATE), replaced by `aeropress_filter_size` | AeroPress: standard filters fit Original, Clear, Premium, Go and Go Plus |
| `r321` tamper vs machine (53 mm brands) | tamper = machine portafilter | **changed** into `pf_tool_size` | the buyer types the portafilter size, not the machine |
| `r322` tamper base vs machine 54 mm (warn) | base size | **dropped** | the quoted claim was not found in v1 |
| `r323` portafilter 54 mm (Breville) | portafilter = machine size | **changed** into `pf_class` | Breville sheet; the same size is unknown (lugs) |
| `r324` portafilter 58 mm (Expobar, Wega; premise) | same | **changed** into `pf_class` | the brands were not on the page; same class unknown |
| `r325` portafilter 51 mm (De'Longhi EC680/685; not found) | same | **changed** into `pf_class` | De'Longhi tamper page names 51 mm |
| `r326` scale with V60 (suggestion) | kit | **dropped** | no kit kind in v3 (known gap) |
| `r403` coffee machine replaces espresso machine (suggestion) | replacement | **dropped** | no kit kind |
| `r407` descaler vs machine system (premise, not searched) | descaler per maker | **dropped** | a maker asks for its own descaler for the warranty, not for a fit (known gap) |
| `r408` cleaning capsule vs machine (premise, not searched) | cleaning capsule per system | **dropped** | not searched in v1; a cleaning capsule with a system name is read by `capsule_system` only when its role is a capsule |
| `r409` blind basket + descaler (suggestion) | kit | **dropped** | no kit kind |
| `r410` water filter cartridge with machine (suggestion) | kit | **changed** to `water_filter_system` | a fit rule with maker sources |
| `r449` dripper + teaware (gift) | kit | **dropped** | no kit kind; other market |
| `r450` hand grinder + backpack (gift) | kit | **dropped** | no kit kind; other market |
| `r9301` moka pot vs induction hob | induction | **kept** as `moka_induction` | see above |
| `r9302` V60 paper family | family | **dropped** | see `filter_family` |
| `r9303` tamper vs portafilter (shop quote) | size | **changed** into `pf_tool_size` | maker sources replace the shop quote |

New in v3 (no v1 rule): `capsule_system`, `capsule_line_note`, `water_filter_system`, `burr_size`.

## Left out (no v3 kind or no source)
- Group gaskets and shower screens per group head (E61 and others): the size triple is not a buyer value; roles without a rule (known gap).
- Descaler and cleaning tablets per maker: no fit basis (known gap). Milk jugs: `milk_ml` is an information port only.
- Kits and suggestions (v1 326, 403, 409, 449, 450): no kit kind in v3. Do not change the engine for them without Alex.
- The v1 tolerances (+-0,6 mm web_claim, 0 mm assumed): not kept.
- Dolce Gusto NEO: the maker pages refused automated reading (HTTP 403); NEO vs classic stays unknown.

## Decided by the task agent, waiting for Alex (prudent; change only with his yes)
| id | question | prudent verdict now | choices |
|---|---|---|---|
| N1 | «compatibil Nespresso» without Original or Vertuo | unknown | (a) keep, (b) read as Original with a maker quote |
| N2 | a tamper base of 58,5 mm on a 58 mm basket | unknown | (a) keep, (b) warn, (c) fits with a maker quote |
| N3 | a basket of the same class | warn (most, not all) | (a) keep, (b) fits |
| N4 | a portafilter of the same diameter | unknown (the lugs differ) | (a) keep, (b) a list rule on the machine models the page names |
| N5 | V60 and AeroPress size mismatch | warn (one domain each) | (a) keep, (b) block with a second source |
| N6 | a tool smaller than the portafilter | warn | (a) keep, (b) block when 1 mm or more smaller |
