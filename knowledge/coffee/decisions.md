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
| P3 | A range the page writes («57-58,4 mm») holds the buyer's portafilter size; outside it is a block that cites the page. A distributor or puck screen whose page range is under the buyer's size warns (a smaller tool, as P1, round 5). A bare table cell («58,4 sau 58,5 mm» with no label) is no range | the page itself; De'Longhi (a part names the portafilter sizes it fits); Decent (a smaller tool leaves a ring) | `pf_range` | list (block only with the page quote) | delonghi_tamper_51, decent_smaller |
| P4 | A capsule fits the machines of its own system. Nespresso Original and Vertuo never mix. A T DISC works only in TASSIMO. A page with a bare «Nespresso», Dolce Gusto vs NEO, Nespresso Professional, Lavazza Blue vs Espresso Point: unknown | Nespresso FAQ and shop pages, Which?, TASSIMO, NESCAFÉ Dolce Gusto FAQ, Lavazza | `capsule_system` | physical (block) | nespresso_lines, nespresso_interact, nespresso_vertuo_only, which_two_systems, tassimo_only, tassimo_own_design, nescafe_designed, lavazza_for_nespresso |
| P5 | A same-system capsule that the sources say does not fit every machine: a Vertuo capsule (sizes), an A Modo Mio capsule (Espria, Magia, Fantasia), a third-party capsule «compatibil» with Original (most machines; «compatib...» in the title, the spec or the description, round 4), and (round 5) a reusable Original capsule and a third-party or reusable Dolce Gusto capsule (the maker designs machines and capsules together): a warning. A third-party or reusable TASSIMO capsule: unknown (TASSIMO: only official T DISCs), never a fit | Which?, Lavazza UK, NESCAFÉ Dolce Gusto FAQ, TASSIMO | `capsule_line_note`, `capsule_system` | practice (warn); physical (the TASSIMO unknown) | which_vertuo_sizes, which_third_party, lavazza_amm_exceptions, nescafe_designed, tassimo_only |
| P6 | A water filter cartridge fits the machines of its maker system (Philips / Saeco AquaClean, Bosch / Siemens BRITA Intenza, De'Longhi DLSC002, JURA CLARIS, Krups F088, Melitta Pro Aqua). Two types of one maker are unknown. A third-party cartridge («compatibil AquaClean», Eurofilter, Wessper) is NOT the maker's cartridge: unknown on the buyer of that system, never a fit (round 4) | Philips AquaClean page, Bosch TCZ7003 page | `water_filter_system` | identity (block) | philips_aquaclean_only, bosch_filter_bosch |
| P7 | A burr set of another diameter than the grinder does not fit. The same diameter is NOT proof: burrs are model-specific (unknown, never fits) | Baratza ring burr page, Mahlkönig X54 burr page | `burr_size` | physical (block) | baratza_only_models, mahlkoenig_original_spec |
| P8 | V60 paper is sold per dripper size (01, 02, 03); another size is a warning | Hario UK (one domain) | `v60_filter_size` | practice (warn) | hario_v60_sizes |
| P9 | Standard AeroPress filters fit Original, Clear, Premium, Go and Go Plus; the XL takes XL filters; a mismatch is a warning | AeroPress filter guide (one domain) | `aeropress_filter_size` | practice (warn) | aeropress_standard, aeropress_xl |
| P10 | A moka pot that the page says does not work on induction does not work on an induction hob (it needs an adapter plate) | Bosch induction pages (hob maker), Bialetti induction plate | `moka_induction` | physical (block) | bosch_ferromagnetic, bosch_aluminium, bialetti_plate |
| P11 | (round 3, host port) A grinder carries its burr diameter (the maker sheet states it). Round 6: the buyer names the burrs of his own grinder, and a whole grinder is no part of it: the rule gives only «Nu știm», never a block (the block stays on burr sets, `burr_size`); it never fits | Eureka grinder sheet, Baratza ring burr page, Mahlkönig X54 burr page | `grinder_burr_size` | physical (unknown only) | eureka_burr_diameter, baratza_only_models, mahlkoenig_original_spec |
| P12 | (round 3, host port) A bean-to-cup machine takes the water filter cartridge of its maker system, as its page names it (AquaClean, CLARIS, DLSC002, ...). Another system does not fit (block); two types of one maker are unknown. A portafilter, capsule or other machine is not judged | JURA cartridge page, Philips AquaClean page, Bosch TCZ7003 page | `machine_water_filter` | identity (block) | jura_cartridge_machines, philips_aquaclean_only, bosch_filter_bosch |

Block rules and their two independent domains: `pf_tool_size` (breville.com, delonghi.com, decentespresso.com), `pf_class` (breville.com,
delonghi.com, decentespresso.com), `capsule_system` (contact.nespresso.com, nespresso.com, which.co.uk, tassimo.com, nescafe.com, lavazza.com),
`water_filter_system` (usa.philips.com, bosch-home.com), `burr_size` (baratza.com, mahlkoenig.com), `grinder_burr_size` (eureka.co.it,
baratza.com, mahlkoenig.com), `machine_water_filter` (us.jura.com, usa.philips.com, bosch-home.com), `moka_induction` (bosch-home.co.uk,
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

New in v3 (no v1 rule): `capsule_system`, `capsule_line_note`, `water_filter_system`, `burr_size`, and in round 3 the host rules
`grinder_burr_size` and `machine_water_filter`.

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
| N7 | (round 3) a bean-to-cup machine whose page names the buyer's filter system | fits | (a) keep, (b) warn (older machines of one maker take another cartridge) |
| N8 | (round 3) a grinder with the burr diameter the buyer names | unknown (burrs are model-specific) | (a) keep, (b) a list rule on the burr models the page names |
| N9 | (round 5) a third-party or reusable capsule of the buyer's system | Original and Dolce Gusto: warn (most machines); TASSIMO: unknown (the maker says only official T DISCs) | (a) keep, (b) unknown for all, (c) fits for Original and Dolce Gusto |

## Round 2 (2026-12-11): roles and values from the built shops
Measured on the 13 first builds: the pack missed many real titles, and some roles were wrong. Changed (each with a test in
`tests/packs/test_coffee_pack.py`, rows 38-75):
- Baskets: «Sita 58 mm IMS ...», «Sita single 58mm», «Set site»; «Sita grup» / «Sită cap preparare» is the shower screen; a moka pot plate,
  a matcha sieve or a boiler sieve is not a basket.
- Moka pots: ground coffee «pentru moka» / «Moka Classico», an electric moka, a handle, gaskets and funnels of a moka pot, and a Turkish
  cezve are not moka pots; Bialetti stovetop models written without «moka» (Venus, Brikka, Rainbow, Fiammetta, Dama, ...) are.
  «Inductie» next to a pot word, with no negation in the sentence, reads `induction = yes`; «nu este compatibil cu plita pe inductie»,
  «nu se poate folosi pe inductie» read `no`. The material alone stays unknown (unchanged).
- Water filters: watercoolers, under-sink, ionizer and drinking-water filters, and plumbed-in HoReCa filters (BWT best*, BRITA Purity,
  CUNO, Everpure, microfiltration) are not a machine cartridge: no role. «BRITA Intenza» with Saeco / Philips / Gaggia reads
  `philips_intenza`, with Bosch / Siemens / Neff `bsh_intenza` (the maker word decides; a bare «BRITA Intenza» stays unknown).
- Distributors: a WDT needle tool with no base size, and the coffee spout of a bean-to-cup machine («Distribuitor cafea Jura / Saeco ...»),
  are not portafilter distributors. Dosing funnels: a moka funnel and a grinder hopper funnel are not. Group gaskets: only a gasket of the
  group / portafilter / brew head (or with its size triple), never a boiler, valve, hose or tank gasket. Burrs: «set cuțite râșniță»,
  «cuțite de măcinare 65mm».
- `pf_mm`: «aparat cu grup de 58 mm» and «potrivit pentru sitele cu diametru 58 mm» are the machine, not the tool (pack `other_nouns`);
  «57 sau 57 mm» is never one size. `pf_range_mm` also reads «57 / 58 mm» and «57 sau 58 mm», and is the same port as `pf_mm`.
- Paper filters: new information attr `paper_filter_for` (v60, aeropress, kalita, chemex, espresso, cone, other; title or spec only).
  `v60_size` applies only to V60 papers and `aeropress_size` only to AeroPress filters (`port_applies`); the two size rules also apply
  to a V60 / AeroPress paper with no size, which gives «Nu știm» (never a fit). `paper_filter_for` is optional (never counted as missing).
- A size only in the URL slug is never read (the build reads the title, the spec and the description only).
- Round 2 also: «Sită oarbă» is a blind basket; «naked portafilter» is a portafilter; a station, attachment or «set barista» is not a
  tamper; grinder burrs also as «pietre de măcinare»; fridge, vacuum, iron and vending water filters, iron descaler cartridges and hob
  cleaners are not coffee products; vending funnels, vending motors and instant «Moka» drink powders are not funnels, distributors or
  moka pots; «Lavazza EP» / «Lavazza Point» reads `lavazza_ep` (not «Lavazza Firma»); a size after a dash that follows a number
  («51 – 58 mm») is a range, not one size; «filtre de hârtie ... 58 mm» is an espresso paper.
- Round 2 shops (2026-12-11): 10 more niche shops (espresso parts, barista tools, capsule and vending suppliers). Result: the market
  still lists only 2 ports (pf_mm, capsule_system). Water filters (31 products in 11 shops), moka on induction (48 in 4 shops) and the
  paper sizes (under 10) are too rare in Romanian shop catalogues to reach 100 products. `burr_mm` is read on burr sets only; grinders
  carry their burr size but no rule asks for it (an open design question for the lead, not changed here).

## Round 3 (2026-12-11): host ports (the machine or grinder carries the value)
The market listed 2 ports with 5+ shops and 100+ products (pf_mm 178, capsule_system 1,326); the accessory ports were too thin
(water_filter 31 cartridges, burr_mm 2 burr sets, induction 48 moka pots). Measured on the newest builds of the 23 shops: grinders 276
products in 14 shops (about 111 write the burr diameter with «mm»), espresso machines 213 in 11 shops (about 30 name the filter
system, about 11 the portafilter size), moka pots 48 in 4 shops, no kettle role. Chosen (each with a test):
- `grinder_burr_size` (P11): `burr_mm` on `coffee_grinder`. Read: «cuțite plate de 65 mm», «cuțite conice ø 38 mm», «Diametru cutite: 58 mm»,
  «discuri de măcinare ... 83 mm», «burr-uri ... 64 mm». Not read: a model number without «mm» («ATOM 65»), a blade grinder, two sizes on
  one page (64 and 84 mm: a conflict). The same diameter never fits (N8). Grinder roles cleaned: a title that starts with «Espressor» or
  says «Espressor ... cu râșniță» is an espresso machine; «Cuțite ...», «Set discuri de măcinare» and «Cuțite râșniță» are burr sets;
  grinder parts and accessories (support, motor, gear, bearing, screw, scale, case, cleaner, spice jars «cu râșniță», part codes of 8+
  digits) have no role.
- `machine_water_filter` (P12): `water_filter` on `espresso_machine`, only where the machine kind is bean-to-cup or not known. New
  information attr `machine_kind` (title and spec only, optional, never counted): bean_to_cup («automat», «super-automat», «cafea boabe»,
  «LatteGo»), portafilter («manual», «semi-automat», «portafiltru», «grup», «2GR», «E61», «dual boiler»; a group beats «automat»),
  capsule («capsule», «monodoze», «cialde», «Iperespresso», «Espresso Point», «Cafissimo», «Lavazza Blue», ...), other (electric moka,
  portable). `port_applies`: a machine of a known other kind has no water_filter port. Read: «Compatibil cu filtrul AquaClean»,
  «AquaClean: Da», «filtru de apă CLARIS Smart». A bare «Intenza+» or «CLARIS sistem de filtrare» is not read.
- CLARIS Pro (professional JURA machines) is its own value `jura_claris_pro` (a JURA page names CLARIS Pro Smart for professional machines
  only, WE8); CLARIS Pro vs home CLARIS is unknown, never a fit, in both water filter rules. A page that names both is a conflict.
- Not chosen: the portafilter size on the machine (about 11 of 213 pages; it would only add to the existing pf_mm row; open in
  known_gaps), induction on kettles (no kettle role; 48 moka pots stay under the 100-product floor).
- AI page reads (session mode): 38 values given on 8 shops (burr sizes, AquaClean), 0 dropped by the code; model numbers in titles were
  read only with «mm» («Dalla Corte DC TWO 65mm»).

## Round 4 (2026-12-12): review round 1 fixes (3 false fits, the unknown twins, the row counts)
The review of round 3 (docs/GOAL_STATUS.md «Review coffee (2026-12-11, round 1)») read all 379 fit verdicts and found 3 false fits.
Changed (each with a test in `tests/packs/test_coffee_pack.py`, rows 124-174, and the generic `tests/packs/test_unknown_twins.py`):
- Third-party water filter cartridges (P6): new flag `filter_compat` (yes when the title or spec says «compatibil <filter system>», when the
  description says it after «compatib...», or when the title carries a third-party filter brand: Eurofilter, Wessper, Scanpart, Aquafilter).
  `water_filter_system` gives «Nu știm» when such a cartridge is of the buyer's system (Philips: «use only Philips AquaClean water filter»);
  another system still blocks. A JURA page «Claris Smart/compatibil Claris Blue» is read as a claim too (unknown, safe). The flag is
  optional (`port_optional`): never counted as missing. «Se folosește în espressoarele ... cu AquaClean» is no claim (the maker's own text).
- Third-party capsules (P5): new flag `capsule_compat`, read in the title, the spec and the description (the words after «compatib...» must
  name a system or a machine). `capsule_line_note` warns when it or the title says «compatib». Optional, never counted. Many shop
  descriptions of maker capsules also say «compatibile cu aparatele ...»: those warn on an Original buyer too (safe, it never blocks).
- Capsule roles: stands, holders, cubes, «Recipient pentru capsule» machine parts, lids («Capace de schimb»), laundry pods, WC and
  septic-tank «capsule», and the non-capsule products of a shop whose brand word contains «capsul» (coffee beans, sugar, syrups, cups,
  paper cups, stirrers, kits) are not capsules (vetoes, also over a category role).
- Two diameters in one title («D53 mm -58.3 mm», «53 mm, 58 mm») are no size (`pf_mm` reads neither). «pentru portafiltrele de 58 mm»
  (plural: the machines it is for) is not the product's own diameter, so «Diametru baza 58.5 mm» is read and `pf_tool_size` runs
  (58,5 on a 58 mm buyer = unknown, N2) even when the page range fits.
- A page that names Cafissimo, Caffitaly and Beanz is three systems: `capsule_system` reads «Cafissimo» as its own value
  (`cafissimo`), so the three names are a conflict (no value). One Cafissimo capsule gives «Nu știm» (a system the rule does not compare).
- The unknown twins (0 false allows): a product with the value missing, on a buyer who gave the value, gets an explicit «Nu știm» part on
  the main slot, never a silent fit: `pf_size_unread` (slot pf: a tamper, distributor, puck screen, portafilter, basket or funnel with no
  diameter AND no page range; it covers `pf_tool_size`, `pf_class` and `pf_range`), `capsule_unread` (slot capsule), `water_filter_unread`
  (slot water_filter: a cartridge with no system, or a bean-to-cup machine or a machine of unknown kind that names no filter),
  `burr_unread` (slot burr: a burr set or a grinder with no diameter), `moka_induction_unread` (slot hob: an induction buyer and a page
  that does not say yes or no). `pf_range` is exempt in the generic test: with a diameter and no range the size rules decide; a twin on
  the range would hold back every right size fit.
- Host rows (P12, P11): `machine_kind` reads more title words: portafilter (Linea Micra / Mini / Classic, La Marzocco, Lelit, Gaggia Classic,
  HEM pump machines, «groupuri», HX), capsule (Francis Francis, Lavazza LB, EP Mini, Dually, Esperto, Bialetti CF), other (travel,
  Staresso); «automat» next to «Espresso Point», «capsule», «Iperespresso», «Dually» or «Esperto» is not bean-to-cup. So `water_filter`
  is counted on fewer machines that cannot take a cartridge. «Pachet (Home) Barista» bundles (machine + grinder), grinder parts of a
  bean-to-cup («Rasnita cafea espressor Siemens EQ9», «Rasnita cafea Jura P.A.G.») have no role; «Espressor automat ... cu rasnita
  integrata» is a machine: `burr_mm` is counted on grinders only.
- Roles outside coffee: household descalers and cleaners (bath, WC, shower, window, floor, laundry, dishwasher, silver, furniture,
  bleach; household brands Chanteclair, Viakal, Calgon, Quasar, Cif, Smac, Felce Azzurra, Wpro, Rowenta), a fridge or side-by-side water
  filter, 3M plumbed-in cartridges, a dishwasher salt funnel, fridge door and dishwasher gaskets, a plate warmer heater: no role. Not a
  portafilter: tamping stands and holders, cleaning heads and brushes, an automatic portafilter cleaner, a boiler heater, a spring, a WDT
  tool (no role); an automatic tamper is a tamper; a «coșuleț» is a basket; «Espressor pentru acasa» is a machine. A portable espresso
  kit (Flair + tamper) is no tamper; a milk frother is no capsule machine. One general shop adds household products; they now have no
  role, so they leave the market numbers.

## Round 5 (2026-12-12): review round 2 fixes (1 false block, 3 doubtful fit groups, the open AI questions, the row counts)
The review of round 4 (docs/GOAL_STATUS.md «Review coffee (2026-12-12, round 2)») found 0 false fits, 1 false block and 36 + 3 AI questions
that a cold build asks and no stored answer covers. Changed (each with a test in `tests/packs/test_coffee_pack.py`, rows 175-206):
- A bare table cell is no page claim (P3): a description cell that holds only a size or two («| 58,9 mm |», «| 58,4 sau 58,5 mm |») is
  read neither as `pf_mm` nor as `pf_range_mm`; a bare value is read only under its own spec key (`spec_re`). «Sita 58mm ... E61» with
  such cells now reads 58 mm from the title: a warning on the 58 mm buyer (P2, a basket), no block. 7 page ranges of baskets from bare
  cells («58 / 58.5 mm») and 2 portafilter sizes from bare cells are no longer read (unknown, safe).
- `pf_range` is a table rule now (basis list, every block cites the page quote): inside the range fits; a distributor or puck screen whose
  range is under the buyer's size warns, as `pf_tool_size` does for a smaller tool (N6); a larger tool, a funnel or a basket outside the
  range still blocks. The 57 mm and 51 mm distributors on a 58 mm buyer now warn in both rules.
- Third-party and reusable capsules (P5, N9): a TASSIMO capsule whose title says «compatib...», whose page carries the `capsule_compat`
  claim, or whose role is a reusable capsule gives «Nu știm» on a TASSIMO buyer (`capsule_system`, quote tassimo_only), never a fit; the
  official T DISCs still fit. A third-party or reusable Dolce Gusto capsule warns (`capsule_line_note`, quote nescafe_designed), the same
  as a third-party Original capsule; a reusable Original capsule warns too. A steel capsule («din oțel inoxidabil», SEALPOD) is a
  reusable capsule, and a third-party Dolce Gusto brand next to «Dolce Gusto» (Gimoka, Dolce Vita, Ristora, Lavazza, Borbone, Bonini)
  carries the `capsule_compat` claim without the word «compatib...» (read from the fit verdicts after the first rebuild).
- Capsule systems the rule does not compare are values now, not «missing» (like `cafissimo`): `iperespresso`, `bialetti` («compatibil(e)
  cu Bialetti», «Capsule Bialetti ...» with no other system and no «compatib...»), `senseo`, `uno_system`, `lavazza_firma`. The rule gives
  «Nu știm» for them on every buyer (no maker quote read for these systems), and a page that names one of them with another system is
  a conflict (no value). They count as stated in the market row.
- Machine kinds (the water filter row counts only bean-to-cup machines and machines of unknown kind): «9 gr» is grams, not 9 groups
  (only 1-4 groups are read), so «Espressor Profesional Automat Saeco Iperautomatica» is bean-to-cup; «cafea boabe» after «manual» is
  not bean-to-cup. Portafilter: Barista Signature / Express / Pro / Touch, La Specialista, Baristina, Graef Salita, illy X1 Anniversary.
  Capsule: Andy Multix. Bean-to-cup: Iperautomatica, Magnifica, Xelsis, GranAroma, Gaggia Brera, JURA, Schaerer.
- Roles: a tamper keychain («Breloc»), a rubber tamping mat («Bază tamper cauciuc»), an AeroPress tamper, a WDT tool in a tamper category
  and a puck screen magnet are not portafilter tools (vetoes, also over a category role); a tamper with a WDT tool stays a tamper.
- The general shop that adds household products: the public method text comes from the code (no pack field), so the note is in
  `known_gaps.json` (kind note); those products have no role and do not count.
- AI questions (line 8): every c* shop was rebuilt with `next <id> --restart`; every exported job (category map, key map, value map, page
  reads) was answered and collected, and the three AI files were copied to shops/<id>/ai/ right after the collect (a later build copies
  shops/<id>/ai/ over the build, so an answer that was collected but not saved is lost: that is how the 36 + 3 questions stayed open).

## Round 6 (2026-12-12): review round 3 fixes (line 9 stays open; 0 false fits)
The review of round 5 (docs/GOAL_STATUS.md «Review coffee (2026-12-12, round 3)») passed with 0 false fits and 0 false blocks. Fix list 2-5
(each with a test in `tests/packs/test_coffee_pack.py`, rows 207-221):
- `grinder_burr_size` (P11): a whole grinder gives «Nu știm» to the «Râșniță cu freze de 54 mm» buyer, never «Nu se potrivește» (110
  wrong blocks gone; 12 blocks of burr sets stay).
- Third-party Dolce Gusto (P5): Dallmayr and the Mars brands (Snickers, Bounty, Twix, Milky Way, Mars) next to «Dolce Gusto» carry the
  `capsule_compat` claim, also when a shop's title template adds «Nescafe» (2 c04 capsules warn now, they fitted).
- The maker's own capsule: a title that names the system maker's brand (NESCAFÉ for Dolce Gusto; Jacobs, L'OR, Milka, Café HAG, Kenco,
  Carte Noire, Gevalia, Grand'Mère, Suchard, Oreo, Twinings, Costa, Cadbury for TASSIMO) with no «compatib...», no third-party brand and no
  reusable word reads `capsule_compat` = «no». A description that then writes «compatibil(e) cu sistemul ...» is a conflict: no claim. 9
  official NESCAFÉ Dolce Gusto pages (warned) and 4 Jacobs TASSIMO pages («Nu știm») fit now.
- Machine kinds (the water filter row): Mahlkönig XENIA, Meraki and Carimali Nimble are portafilter machines; groups with «monodoze» /
  «cialde» are an ESE pod machine (capsule kind). «BRITA Intenza Plus / +» is the Philips Saeco cartridge (Philips names CA6702 «BRITA
  INTENZA+»; Bosch names TCZ7003 «BRITA Intenza»): `philips_intenza`, quote philips_intenza_plus. The row: 145 should-have, 99 missing.
- Roles: a capsule machine whose title has a typo («Esprssor», «Expressor») is a capsule machine; a used-capsule drawer («Caseta
  reziduuri», «capsule uzate») and a gasket kit are out of the capsule role.
- Checked and kept: «Sita 53mm ... (compatibil Breville / Sage)» blocks the 54 mm buyer on the page's own size (53 mm in the title).
- Numbers (23 shops, cold rebuild): fits 147 -> 158, warn 428 -> 421, block 3,324 -> 3,210; headline 18.8% of 1,770 -> 18.4% of 1,760
  pairs; `ai.ai uncovered --market coffee --fresh`: 0. Every fit verdict was read: no false fit.

## Fix round 2026-12-31 (independent test)

- `pf_tool_size` / `pf_range`: a tamper or leveler below the basket class warns at any gap. The test wanted a block for a far too small
  tool, but no source gives a limit, and an assumed limit never blocks. Open: a maker page that states the smallest usable size.
- A 58.4-58.55 mm tamper on a 58 mm class machine warns: a precision size, tight in some baskets (Decent does not recommend 58.5).
  54.3 on a 54 mm machine stays «nu știm»: it is made for 54.3 mm baskets.
- Read from the page: burr sets by a «cuțite plate/conice» title; more «not for induction» wordings; a Timemore paper filter
  with «V60» in the title is V60 paper.
