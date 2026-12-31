# Plumbing pack, round 1: decisions

## Roles

| role | what |
|---|---|
| threaded_fitting | screwed fittings (nipple, sleeve, elbow, tee, reducer, plug, union) |
| pipe_fitting | press, weld, solder, compression and euroconus fittings on a pipe |
| pipe | PEX, PE-RT, multilayer, PPR, copper pipe |
| ball_valve | water ball valves |
| flex_hose | flexible water hoses |
| radiator_valve | radiator flow and return valves, also complete valve + head sets |
| thermo_head | thermostatic heads; smart heads too |
| circ_pump | heating and hot water circulation pumps |
| drain_part | HT, PP, KG and PVC sewer parts |

No role: tap cartridge, aerator, pressure reducer, siphon, manifold, angle valve with a 10 mm tube, gas parts, PE mains and electrofusion,
compressed air, hydraulic, car, pressure washer, irrigation, tools, seals, clips, insulation, screws, gutters, solar vessel, pump controller.
Reserve, not built: expansion vessel.

## Levels

| rule | block | warn | unknown | reason |
|---|---|---|---|---|
| thread_size | no end of the buyer size, all ends read | - | ends unread | ISO 228 |
| thread_gender | two equal written genders | - | gender not written or not bound to a size | ISO 228; R male in Rp/G female is never blocked |
| pipe_system | never | other system, PEX against multilayer | not read | no maker source says it cannot fit |
| pipe_od | other outside diameter | - | not read; open reducer | physical |
| pipe_wall | never | other wall (PEX, multilayer) | not read | maker table differs by series |
| head_mount | M30x1.5 against Danfoss RA | every other pair | M28x1.5, brand only | the text names the adapter |
| pump_len | never | shorter or longer | not read | extension piece; no source for a longer pump |
| pump_thread | written thread differs | - | thread not written; DN only | a DN is never turned into a thread |
| drain_mm | other diameter | - | not read; open reducer | the text says that a reducer is needed |

## Readers

- A thread value is the buyer end that the product end mates. The gender of the product word is never used.
- `th_mates`: size and gender written together. `th_halves`: size read, gender not read or not bound. `th_done`: every end read.
- `5/4` = 1 1/4 and `6/4` = 1 1/2 are assumed spellings: read only when the page has no other size; such a value never blocks.
- A list test in a table case uses `includes`; the engine reads arrays. A test keeps this.
- The pump thread is read from title and description only. The spec field often names the pipe side of the unions.
- A head adapter in the title gives no head value.

## Deviations from the design

- The thread rule is two rules (size, gender), so that each has its own evidence.
- The flexible hose tap end (M10) is handled in the thread rules: unknown only. There is no evidence for an own rule.
- Helper values `th_na`, `od_na`, `exp_od`, `th_alias` are in `port_optional.json`; no port is published for them.

## Known limits

- Gender codes of one shop (II, IE, EE) are not read.
- A diameter written only after an angle («45 grade 32») is not read.
- Pump codes without a length («25/1-8») give no length.

## Lead decisions after round 1 (2026-12-31)
| choice | why |
|---|---|
| The thread ports are never asked of an AI reader (`no_ai`) | the port holds the thread that the buyer must have, the opposite of the word on the page; a reader would turn it around and make false fits |
| A fitting without a thread, and a valve without a pipe end, do not count as missing that port | the piece does not have it |
| `head_mount` is a port of thermostatic heads only | 1 of 178 radiator valves writes it, and most of them are manual: a missing value there says nothing |
| A menu category with the word gas does not drop a product; gas in the title or the page text does | the category dropped 630 products of one shop |
