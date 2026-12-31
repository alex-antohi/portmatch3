# RULE_KINDS: the pack `engine.rules[]` schema (additions marked `v16`)

Audience: the data-automation agent and anyone writing a domain pack. Rules live ONLY in `knowledge/<market>/pack/engine/rules/` (the `engine.rules[]` of the pack); `portmatch/engine/engine.js` interprets the kinds below and calls the levers (it never re-implements them). A new kind = an engine change plus a test in `tests/engine/test_rule_kinds.py`; a domain that fits an existing kind needs no engine change.

Verified by `tests/engine/test_rule_kinds.py` (good + near-miss cases per kind, historic false allows). Keep this file in step with the code: a kind or field not listed here is not supported.

**P2c (2026-12-02): v2 is beads only. The engine interprets four kinds: `table`, `range_fit`, `requires`, `enum_fit`. The kinds `model_list`, `contain`, `thread_family`, `thread_pair`, `quantity`, `adapter_bridge`, `excludes`, `derived`, `calc` and `host_requirement` (and their levers) were removed; v1 (`../portmatch`, commit `ba242c7`) keeps them. Sections below that still talk about them are history. A new market brings back only what it needs.**

## 1. Shared model

Evaluation context for every rule (`ctx`; all paths below are dotted paths into it, `*` maps over an array: `sp.tube.e.*.mm`):

| root | meaning |
|---|---|
| `p` | the product row (`p.r` role, `p.t` title, `p.p` price, `p.u` url) |
| `sp` | `p.sp`, the structured spec the data builder extracted (every value that rests on a page text SHOULD carry its quote next to it) |
| `h` | the buyer's host slots after `prepHost` (typed slots, plus attributes derived from a known host identity) |
| `H` | the chosen host identity `{k, v, label, tok, brand, raw}` or null (hostless domains never have it) |
| `vars` | values computed by `rule.vars` |

Common rule fields (all kinds):

| field | meaning |
|---|---|
| `id` | unique id of the rule |
| `kind` | one of the kinds in section 3 |
| `slot` | name of the verdict part this rule writes (the gate and the UI use it; kinds with several parts use `slots`) |
| `roles` | product roles the rule applies to (absent = all) |
| `applies` | predicate on `ctx`; the rule is skipped when false |
| `requires` | predicate on `ctx` (typically `{"p":"H","truthy":true}`); the rule is skipped when false |
| `vars` | `{name: {when, then, else}}` text variables, available as `{vars.name}` |
| `basis` | `physical`, `standard`, `safety`, `identity`, `list`, `practice`, `premise` (section 2) |
| `msgs` | Romanian message templates (section 4); each kind lists its keys |

Verdict levels: `fits`, `warn`, `unknown`, `block`. Labels (`Se potrivește`, `Atenție`, `Nu știm încă`, `Nu se potrivește`), aggregation over the parts (`SiteUX.aggregateVerdict`: block beats unknown beats warn beats fits; an explicit `unknown` part of ANY rule, main slot or not, is never lifted to `fits` or `warn` (lead decision 2026-12-11, 0 false allows: a rule that must not hold back a fit writes no part); an independent warning survives an `unknown` label) and explanation lint (`SiteUX.lintExplanation`) come from `extract/site_ux.js`. `engine.main_slots` lists the MAIN slots; every other slot is optional.

Value spec (`V`) accepted wherever a kind says "value": a number/boolean literal; a path string (`"h.pres"`); `{"const": "bar"}`; `{"path": "sp.thr.bsp", "map": {"true": "bsp"}}` (map after reading, key = String(value)); `{"path": "sp.flow.lph", "agg": "min"|"max"|"sum"|"first"|"count"}`; add `"num": true` to force `Number()`. v16: `{"lookup": "sp.feed", "by": "h.body_weight_kg", "lo": "lo", "hi": "hi", "val": "g"}` reads a value from a TABLE of the product (rows `{lo, hi, g}`; the first row with `lo <= by <= hi`; no row or no `by` = missing). A data value written as `{v, q}` (value + its page quote) is read through `.v` by `range_fit`, `enum_fit` num mode and the cart checks.

Predicates (`test`): `{"p": "<path>", "eq|ne|in|nin|truthy|falsy|empty|lt|lte|gt|gte|includes|in_set|re": arg}` (`arg`: a literal or `{"path": "sp.x"}`; `{"path": "sp.x", "add": -2}` = that number plus -2, missing stays missing), combined with `{"all": [...]}`, `{"any": [...]}`, `{"not": X}`; `{"qtype": {"text": "{sp.pres.q}", "unit": "bar", "is": "pressure"}}` calls `QuantityType.classify`.

## 2. Severity comes from the basis, never from the rule author

| basis | a would-be `block` becomes |
|---|---|
| `physical`, `standard`, `safety`, `identity` | `block` |
| `list` | `block` only when the rule has a page quote, otherwise `unknown` |
| `practice` | `warn` |
| `premise` | `warn` |
| any basis | an unknown input is `unknown`, never `block` |

`engine.basis_policy` may tighten a basis (not needed normally). Rules never write `block` directly except as the "would-be" level that the basis then caps.

## 3. Kinds

### 3.1 `table` (existing)
Ordered cases over predicates; the first matching case wins (`mode: "all"` runs every matching case). Use it for facts a predicate can express and no other kind covers.

| field | meaning |
|---|---|
| `cases[]` | `{when, lvl, msg, quote?, basis?, slot?}`; `quote` is a path, `msg` a template |
```json
{"id": "tech", "slot": "tech", "kind": "table", "roles": ["filament"], "basis": "physical", "requires": {"p": "H", "truthy": true},
 "cases": [{"when": {"p": "H.raw.tech", "eq": "resin"}, "lvl": "block", "msg": "Nu se potrivește: {H.label} printează cu rășină."}]}
```

### 3.6 `range_fit` (NEW: value inside a range, with tolerance and edge caveat)
A computed or typed value must lie in a range; the range is fixed in the pack (`range`) or comes from the page (`range_from`, e.g. "60-130 l" in a title).

| field | meaning |
|---|---|
| `x` | value spec of the tested value, or `{"expr": "w / vol", "vars": {"w": "sp.w", "vol": "h.vol"}}` (evaluated by `RecipeCalc.evalExpr`) |
| `range` / `range_from` | `{min, max}` numbers or paths; either side may be absent (open) |
| `edge` | `{lo, hi}`: inside the range but beyond these = fits "at the limit" (caveat text) |
| `edge_lvl` | level of the edge case: `fits` (default) or `warn` |
| `tol` | absolute band outside the range that is only a `warn` (marginal), whatever the basis |
| `out_lvl` | would-be level beyond the tolerance (default `block`; the basis caps it: practice -> warn) |
| `unit`, `quote` | text variable `{unit}`, quote path |
| `msgs` | `ok`, `edge_lo`, `edge_hi`, `tol_lo`, `tol_hi`, `below`, `above`, `missing_host` (host input absent -> unknown; product input absent -> the rule writes nothing) |
v16: the tested value and the bounds may be `{v, q}` objects (value + quote, as `portmatch/build/map_attrs.py` writes numeric attributes): `.v` is read, `{v: null}` is a missing value, and when the rule has no `quote` the `q` of the tested value is the quote of the part.
Variables in msgs: `{x}`, `{min}`, `{max}`, `{unit}`, `{range}` ("60-130 l", "până la 130 l"), `{q}` (the quote), `{edge_lo}`, `{edge_hi}` and, for `x.expr`, the named inputs as `{v.name}`. An unknown (missing buyer) value is `unknown`, never `block`.
```json
{"id": "heat", "slot": "heat", "kind": "range_fit", "roles": ["heater"], "applies": {"p": "sp.w", "truthy": true}, "basis": "practice",
 "x": {"expr": "w / vol", "vars": {"w": "sp.w", "vol": "h.vol"}}, "range": {"min": 0.5, "max": 2}, "edge": {"lo": 0.7, "hi": 1.8}, "unit": "W/l",
 "msgs": {"ok": "{x} W/l: potrivit (0,5-2 W/l).", "edge_lo": "{x} W/l: se potrivește, dar la limită (puțin; la cameră rece poate fi prea puțin).",
  "edge_hi": "{x} W/l: se potrivește, dar la limită (mult).", "below": "Atenție: {x} W/l, sub {min} W/l.", "above": "Atenție: {x} W/l, peste {max} W/l.",
  "missing_host": "Nu știm: spune volumul acvariului."}}
```

### 3.9 `requires` (NEW: conditional requirement, X needs Y)
When the product has property X (`applies`), the buyer's setup must satisfy Y (`need`). Y unknown = `unknown`; met = `fits`; unmet = would-be `block`, capped by the basis (practice -> `warn`, e.g. "ABS needs an enclosure"; physical/safety -> `block`, e.g. "abrasive fibre needs a hardened nozzle").

| field | meaning |
|---|---|
| `applies` | predicate = X (the product condition) |
| `need` | predicate over `ctx` = Y |
| `known` | predicate telling that the buyer's answer exists (default: not applicable = always known); false -> `unknown` |
| `quote` | path of the page quote that establishes X |
| `msgs` | `met` (optional), `unmet`, `unknown` |
```json
{"id": "abrasive", "slot": "nozmat", "kind": "requires", "roles": ["filament"], "basis": "physical",
 "applies": {"p": "sp.mat", "in_set": "abrasive_materials"}, "known": {"p": "h.nozmat", "empty": false}, "need": {"p": "h.nozmat", "eq": "hardened"},
 "msgs": {"met": "Duza din oțel călit rezistă la {sp.mat}.", "unmet": "Atenție: {sp.mat} uzează duza de alamă; ai nevoie de duză din oțel călit.", "unknown": "Nu știm din ce material e duza ta; {sp.mat} cere oțel călit."}}
```

### 3.11 `enum_fit` (NEW: standard enums)
A standard-defined value of the host against the product's: BSP/NPT, USB-C/Lightning, 405 nm/385 nm, M10x1/W21.8, hose "12/16". Equal -> `fits`; different -> would-be `block` (basis `standard`); the product's value missing -> `unknown`; value outside `enum` -> `unknown`.

| field | meaning |
|---|---|
| `host`, `prod` | value specs; `prod` may be an array (the host value must be one of them) |
| `enum` | allowed values (after `aliases`); anything else is `unknown` |
| `aliases` | `{"type-c": "usbc"}` applied after lower-casing |
| `wildcard` | product values that fit every host value (`both`, `universal`) |
| `mode` | `eq` (default), `num` (numeric, with `tol`), `pair` ("a/b", each number within `tol`, e.g. hose 12/16 mm) |
| `norm` | `fold` (default) or `key` (`CompatList.keyOf`, for model tokens) |
| `host_list` | v16: the buyer's value may be a LIST (OEM tyre sizes of a vehicle, rotors a caliper takes, `XT60 + XT30`, the cuts a pipe takes): fits when ANY product value is in the list, block (basis caps it; `list` needs the page `quote`) when none is, an empty list = `missing_host`; every list entry must be in `enum` when `enum` is given. `{host}` / `{host_lab}` print the entries joined. A typed slot becomes a list with `parse: "list"` in the site config (comma, semicolon or plus), or the list comes from the host table (`derive.copy_from_host`) |
| `labels` | key in `engine.labels` for `{host_lab}` / `{prod_lab}` |
| `match_lvl` | the same value is not enough for a fit: `{value: "warn" or "unknown"}`, `"*"` = every value (a CPU socket: the board also needs a CPU list; one maker name for several mounts). The text is `msgs.match_warn` / `msgs.match_unknown`. A different value still blocks |
| `quote` | path of the page quote |
| `msgs` | `fits`, `block`, `missing_prod`, `missing_host` (optional: unknown), `out_of_enum`, `fits_wild`, `fits_nohost` / `block_nohost` (used when no host identity `H` is chosen) |
```json
{"id": "conn", "slot": "conn", "kind": "enum_fit", "roles": ["cable"], "basis": "standard", "host": "h.conn", "prod": "sp.conn", "enum": ["usbc", "lightning", "micro"],
 "aliases": {"type-c": "usbc", "type c": "usbc"}, "labels": "conn", "quote": "sp.conn_q",
 "msgs": {"fits": "Conector {prod_lab}, ca al telefonului tău.", "block": "Nu se potrivește: cablul are {prod_lab}, iar tu ai {host_lab}.", "missing_prod": "Nu știm: pagina nu scrie conectorul."}}
```

## 4. Message templates
`{path}`, `{path|filter}`; filters: `fmt`, `cut:N`, `join`, `joinand`, `up`, `dims`, `lab:<key>` (from `engine.labels`), `first:N`, `or:text`, `plural:sg/pl`. Texts follow the lever vocabulary so lint and labels agree: `Nu se potrivește:` for block, `Atenție:` for warn, `Nu știm:` for unknown; a `fits` text never contains `nu știm` / `nu se potrivește`.

## 5. Output of `evalFit(p, host)`
`{lvl, msg, all, parts, notes, conflicts, conflict, label, bridge}`; `parts[]` = `{slot, rule, lvl, msg, quote, basis, main}`; `bridge: true` when an `adapter_bridge` rule applied (the UI keeps such a row visible even when blocked).

## 6. What the data builder must provide per kind
`thread_pair`: gender from the product's OWN text only (`MentionScope.threadGender`); `bsp`/`npt` only with the quote. `range_fit`: numbers plus the title quote. `quantity`: the page label text next to the number (so the type guard can classify it). `adapter_bridge`: `ends` pairs read from a title like "Reducție 3/4 x 1/2". `enum_fit`/`derived`: the value written on the page, with its quote. `requires`: the product property (material, class) in `sp`. `calc`: pack size(s) in `sp`.

## 7. Engine-level sections beside `rules[]` (all in the pack `engine`, still no domain word in `engine.js`)

| key | meaning |
|---|---|
| `main_slots` | slots that are never skipped when they have no level (aggregation, `SiteUX.aggregateVerdict`); an explicit `unknown` part holds back a fit on every slot |
| `labels` | `{key: {value: text}}` used by `{x\|lab:key}` and by `enum_fit.labels` |
| `calc.rules[]` | recipe rules (RecipeCalc format) for the calculator box; the first rule whose required inputs are given runs. Output ids are `{out.<id>}` in `SITE.calc_ui.result` |
| `calc.sizes` | `{output_key: {path, noun, roles}}`: where the pack sizes of the products for an output live (`sp.roll.m`); falls back to `calc.sizes_path` / `calc.noun` |
| `derive.lever`, `derive.from_host`, `derive.rule_of_slot` | pack-wide derived attributes (see the `derived` kind for the per-rule form) |
| `no_dependency` | `{roles, msg_fits}`: roles that never depend on the host |
| `gift` | `{roles, finished_when}`: gift products are finished AND host-independent by their data |
| `cart_checks` | v16: sums over the chosen items against a host limit (section 7.1) |

### 7.1 `cart_checks` (v16): sums over the items the buyer put on his list
`engine.cart_checks[]` = `{id, slot, roles, item, limit, unit, basis, quote?, msgs}`. The page shows a button «Adaugă în listă» on the cards of the listed `roles` and a box with the chosen items (in the page only, never the shop's cart) and one line per check (`SiteUX.LABELS` badge + text). `item` = value spec of ONE item (`sp.weight_kg`, read through `{v, q}`), `limit` = value spec of the host limit (`h.bar_max_kg`). Result per check (`cartEval(items, host)`, `items = [{pi|p, qty}]`, qty default 1; roles not listed are ignored; no item of the roles = no result):
| situation | level |
|---|---|
| host limit missing | `unknown` (`msgs.missing_host`), even when the sum is known |
| the sum of the items that HAVE the value is already over the limit | would-be `block`, capped by the basis (`safety` -> block, `practice` -> warn): certain whatever the missing items add (`msgs.over`) |
| some item has no value | `unknown` (`msgs.missing_item`, `{n_missing}`), never block |
| otherwise | `fits` (`msgs.ok`) |
Text variables: `{sum}`, `{limit}`, `{n}`, `{n_missing}`, `{unit}`. Texts follow the same `Nu se potrivește:` / `Atenție:` / `Nu știm:` convention. Example (sports): `{"id": "plates_load", "slot": "load", "roles": ["weight_plate"], "basis": "safety", "item": "sp.weight_kg", "limit": "h.bar_max_kg", "unit": "kg", "msgs": {...}}`. Test cases: `cart_cases` in `gen/fixtures/<domain>/cases.json` (written by `CART_CASES` of the make_engine module) run by `gen/test_packs.py`.

### 7.2 Currency, host slot, host lists (site config, v16)
- `shop.currency`: `"USD"` or `{"code": "USD", "symbol": "$", "after": false}` (default `lei`). The product keeps `p` in the shop currency; a product in another currency has `cur` (`"EUR"`). Cards show `47,55 USD`; the «Preț min / max» fields and a budget typed in the search box (`sub 50 usd`) work in the shop currency.
- `shop.rates` (optional): `{"date": "2026-11-20", "to_ron": {"USD": 4.5, "EUR": 5}}` (RON per 1 unit). Only a DATED table is used (the build refuses an undated or non-numeric one): cards then add `(≈ 45,00 lei, curs din 2026-11-20)` and a product in another currency is converted for the budget. Without a rate a product in another currency is NEVER hidden by the budget: it is listed with the note `texts.price_other_currency`.
- `hosts.slot`: the name of the host identity slot (any name, `joc`, `vehicul`); the models of a product are read from the `models` path of the first `model_list` rule (`sp.game_identity`). (v1: the gate read the slot name from a spec key; the v1 gate is gone.)
- `slots.<id>.parse: "list"` on a text slot: the typed value becomes an array (see `host_list`).

Site config (`site_config.json`, NOT the pack) keys that interact with rules: `slots.<id>.type` `number` with `parse: "number"` on a select (numeric option values), `to_class` on a number slot (`{slot, table, tol, error}`: a measured mm value is mapped to the class of another select slot; the target slot must come BEFORE the number slot in `say_order`), `search.intent_rules` (`[{match, with_size, intent, not_intent, unless}]`: a typed word + a size opens an intent and not another), `hosts` (`{source, slot, value_field, label_field, brand_field, group_field, say}`), `calc_ui`.

## 8. Worked examples in this repository
- The v2 pack `knowledge/craft/pack/engine/rules/` uses `table`, `range_fit`, `requires`, `enum_fit`.
- v1 history (not in v2): the irrigation, aquarium and 3D-print packs used `thread_pair`, `adapter_bridge`, `contain`, `quantity`, `calc`, `derived`, `model_list`, `thread_family`.

## Engine sections added in iter 10b (generic; the values live in the pack)
- `no_dependency`: `{roles, identity: true, msg_fits}`. With `identity: true` a title that names a printer brand/family or a vehicle part is never "nu depinde" (`GiftSafety.hostDependence`, `hostVerdict`: another brand = block, otherwise unknown).
- `host_checks`: list of `contain` rules between two typed host slots (`container: h.x`, `content: h.y`, `msgs.block|fits`); shown in `#hostchk`, never on a product card. Missing data = unknown (no row).
- `calc.material`: `{field: sp.path, roles, label, none_label, hint}`; the calculator offers pack sizes of the chosen material only (`catSizes(key, mat)`).
- pack keys `intent_synonyms` (`{intent: [phrases]}`) and `gloss` (extra jargon -> plain words).
- the search never changes the host silently: `st.autoHost` is shown with `T.query_host_set` / `T.query_host_kept`.

## 7. Pack `gift_hints` read by the engine guards (v18, L114)
Not a rule kind: the generic brand / device guards of `engine.js` (`GiftSafety.brandGuard`, `hostDependence`) read these keys of the pack `gift_hints`; the vocabulary of brands is `host_brands` plus the brands of the host table.
| key | meaning |
|---|---|
| `host_brands` | brands / families of the host devices (folded, whole word) |
| `brand_title_roles` | roles where a bare brand word in the TITLE is the target device (nozzle, case, software ...); a manufacturer brand on any other role (filament, cable) is not a target. «pentru / compatibil cu / către imprimantele dumneavoastră <brand>» counts for every role |
| `identity_title_roles` | roles where ANY brand word in the title means «only for that brand» (printed parts): block |
| `brand_groups` | `[[alias, alias], ...]` brand names of one family (samsung / galaxy) |
| `target_nouns` | nouns allowed between «pentru» and the brand (imprimanta, telefon) |
| `device_specific` | `{words, oem_numbers, oem_roles}` car / moto / engine part words (plus the lever default) and OEM numbers on the listed roles: never a safe gift, never «nu depinde» |
Verdict: a product that names a brand other than the host's is never `fits` / «nu depinde»: `block` (identity) when the page says it is only for that brand and the role is device-bound, else `unknown` with the reason. The search never sets the host (v1 guard `HOST_never_from_search`).


## 9. v19 (L119, 10b round 3): host_requirement, technology, product_state, search sets
### 9.1 kind `host_requirement` (see 3.14)
An unknown host value for something the page demands is `unknown` with a plain reason, NEVER a silent skip (= `fits`). Parts of this kind are always MAIN, so a fitting optional slot never lifts them.
Details in 3.14 above.
### 9.2 `engine.technology[]` (a net after the rules)
`{id, slot, host, prod?, role_map?, patterns?, roles?, enum?, wildcard?, labels, msgs{block, independent}, basis, quote?}`. A product whose technology (first title pattern on the FOLDED title, then `role_map`, then the data path `prod`) differs from the host value is `block` (basis `physical` by default), whatever the other rules say; unknown on either side = no block. `msgs.independent` replaces «nu depinde de imprimanta» by the technology the product still needs. Declared for 3dprint (FDM / resin), aquarium (fresh / marine), phones (cable connector).
### 9.3 `engine.product_state.states[]` and gift
`{state, roles?, title_re, not_re?, note}`: a kit / semi-assembled / refurbished / parts-only product gets `note` on its card and is never in the gift list unless `giftList({accept_states})` (the gift intent) accepts the state. Same-title gift items are ONE card (`dups`, `pmax`: «de la X (n variante, până la Y)»). `gift_hints.consumable_specific` `{roles, patterns, why}` (+ build-time flag `p.cs`): works only with one consumable line = never a gift, never «nu depinde» (`GiftSafety.consumableSpecific`).
### 9.4 search (never sets the host)
`queryModelSet(q)`: «a-b», «a sau b», «a, b», alias groups of `model_aliases` («x1 carbon»), pack `search_model_forms` («mk3+»). `SITE.search.number_filters` (`{re, field, roles, title, label, none}`): a query that is only a number («2.85», «405 nm») lists the products that state exactly it. `SITE.filters.extra2` = second facet (resin wavelength). A recognised model with no product gives `T.query_model_none` («Nu avem produse care să numească ...»).
Gate v6 sweeps: TECH_no_cross_technology, REQ_host_value_unknown_or_below, STATE_gift_ready_only, GIFT_no_duplicates, GIFT_consumable_specific (v1 gate sweeps, not in v2).

## 10. v20 (L120, 10b round 4): page claims, numeric exclusions, title variants, product classes, premises
All generic (no domain word in `engine.js`); the domain words live in the pack.
- `excludes` **`mode: "num"`** (+ `tol`): the items are `{v, q}` NUMBERS the page excludes for a typed host value (`host: "h.nozd"`, items `sp.neg_nozd` from «Duza de 0,2 mm NU este compatibilă»); «0,2» and «0.2» are the same number. Without the quote: unknown (list basis).
- `model_list`: entries with **`var: true`** (written by `page_claims.title_variant` from «(for MK3S+)», «(pentru MK4S)», «(for MK3.9/4)») narrow the list: only the variant entries and the other entries for the SAME models stay. A model only the shared page text names gives `block_t` with the title quote.
- **`engine.classify[]`** `{id, roles?, on: [paths], rows: [{re, v}]}`: per product, the `v` of the first row whose pattern matches the FOLDED text of an `on` path (in order: the title before a data field), plus `src`. Read in rules as `cls.<id>.<field>` (new ctx root `cls`); `window.__test.clsOf(p)`.
- `host_requirement` **`ok_note: true`**: a met requirement writes a NOTE, never a fits part (use it with basis `premise`: a premise is never the reason of a fit). **`msgs.no_need`**: the buyer typed a number but the product gives nothing to compare it with = a note («nu a putut fi verificată»), never a silent drop.
- Pack key **`page_reading`** (outside `engine`, read by data builders and by the gate): `requirements[]` `{id, field, roles, object, labels?, keep_no?, slot, unmet}`, `properties[]` `{id, field, yes, src_field, roles, word, about, not_about, slot, unmet}`, `values[]` `{id, slot, roles, neg_field, min_field, noun, unit, min, max}`, `host_tables` `{roles, header}`, `host_negations` `{roles}`, `bundles` `{roles, title, hardware, target}`, `title_variants` `{roles}`, `temperatures`. Patterns run on the folded text. `series_models.<label>.aliases` = the names a page uses for a series («Seria A»).
- v1 gate v7 (history): the page texts (desc_kept.json next to the spec) are re-read with `page_claims` and every claim must show in the built verdicts (READ_host_exclusions, READ_negated_values, READ_requirements, KIT_bundle_hardware, VARIANT_title_narrows); TYPED_value_never_ignored needs no text. A pack without `page_reading` still gets the generic host exclusions.

## 11. v20.3 (L122-L123, 11b shop-g.example.test): containment levels, search hints, gift text, attribute options
All generic (no domain word in `engine.js`); the domain words live in the pack.
- `contain` **`loose_lvl`** (`'block'` or `'warn'`): the level when the content is SMALLER than the container by more than `play_warn` (the part sits loose). Use `'block'` when the play makes the part useless (a centring ring with a hole bigger than the hub does not centre). With `loose_lvl`, the message key is **`msgs.loose`** (falls back to `msgs.warn`).
- Pack **`search_hints[]`** `{re, msg}` -> `SITE.search.word_hints`: a query that matches `re` (folded text) is never «nu vindem»; the engine adds `msg` (what to type instead, e.g. a car name -> «scrie prinderea, ex. 5x112»).
- Pack **`gift_hints.none_ro`** -> `texts.gift_none_all`: shown by the gift box when NO product is finished (every product depends on the receiver's device). `make_data` always writes a gift intent.
- Pack **`role_labels`** / **`slot_labels`**: Romanian names for role ids and slot ids; the text sweep fails on any English role / slot / intent name the buyer can see.
- `map_attrs` entry options (SEED / pack `attr_synonyms`): **`multi`** (an enum list: every value the page names; title and page with DISJOINT lists = conflict), **`compose`** (`[[key1, key2]]`: two spec rows read as one value, e.g. «Metric 14» + «Pas filet 1,5» = M14x1.5), **`refine`** (a more precise page value wins over the general title value, e.g. «cap sferic (R14)» over «sferic»).
- Rule rule: when a pack adds a buyer slot, every role that the slot concerns gets a rule (or an explicit note why not); a sweep or a tester will find the role that ignores it.
- `contain` **`rounded_int`** (v20.6, L126): a container written as a whole number («57 mm») is rounded; when the content is bigger by less than 1 the verdict is `warn` with `msgs.rounded`, never block. A value with decimals keeps the strict check.
- `contain` **`missing_lvl`**: the level when the container is empty (default `unknown`); a ring with no rim bore given is `warn` (the hub side has its own rule).
- `contain` **`rounded_dec`** (v20.14, L134, Alex): a container written with ONE decimal is rounded to 0,1; when the content is bigger by at most `rounded_dec` (mm) the verdict is `warn` with `msgs.rounded`. Two decimals written = strict check. Used by spacer and adapter centre holes, not by centring rings.
