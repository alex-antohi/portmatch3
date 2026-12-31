# Lighting pack: decisions (round 1, 2026-12-31)

Quotes are in `evidence/lighting.json`. A rule may block only with quotes from two independent domains, one of them a maker or a standards body.

## Principles

| id | standard or basis | rule ids | basis | level |
|---|---|---|---|---|
| P1 cap and holder must be the same type | IEC 60061 (lamp caps and holders) | `base` | standard | block; one exception: a GU lamp in a GZ holder fits, the reverse does not |
| P2 lamp voltage must be the voltage of the holder | maker fitting advice (one domain) | `lamp_volt` | safety | warn |
| P3 a lamp must not exceed the marked watts per holder | IEC 60598-1 marking | `lamp_max_w` | safety | block; the real power only |
| P4 supply voltage must be the strip voltage | maker and data sheets | `volt` | safety | block |
| P5 the supply must cover the strip load | maker installation text | `driver_power`, `driver_w_known` | physical | block under the need; warn under 1.2 x need |
| P6 the hole must match the stated cut-out | maker help pages | `cutout` | physical | warn only |
| P7 a track adapter works on its own track system only | maker product pages | `track` | physical | 1-phase against 3-phase block; magnetic 48 V warn |
| P8 a strip wider than the channel does not go in | maker profile data | `profile_width` | physical | block |

`driver_w_known` is a helper of `driver_power`: a range rule writes nothing when the product value is missing, and missing must show as unknown.

## Draft rules of the design

| draft rule | result | reason |
|---|---|---|
| `base` | changed | GU lamp in GZ holder added as a fit (maker table) |
| `lamp_volt` | changed | block in the design, warn here: the quotes come from one domain |
| `lamp_max_w` | kept | |
| `volt` | changed | 24 V strip on 12 V says it does not work, never damage |
| `driver_power` | kept | the 20 % reserve only warns |
| `driver_ma` | dropped | constant current drivers have no role in round 1 |
| `cutout` | changed | no block at any size difference. The design draft tolerance of 5 mm is assumed, so no number is in a message |
| `track` | changed | never a clean fit; a magnetic 48 V mismatch only warns (no two sources) |
| `profile_width` | kept | airam.fi is a real maker (Finnish lighting maker); the second quote is a maker data sheet on a shop platform host |

Refuted: none. One reading was rejected: "AC halogen transformer on a DC strip" is not a block; those transformers have no role.

Weak quotes left out: one retailer quote for `base` and one for `volt`, because better quotes cover both rules.

## Choices without a source

- The 1.2 reserve factor of `driver_power` is the lead choice.
- `lamp_max_w` is read only from the forms «N x base max W», «max N x W» and «max W per holder». A bare «5x60W» is unknown.
- One base value has one pattern. R7s, G13 and G5 need a length.
- A roll total in watts is never divided into watts per metre.
- The outer size of a spot is never the hole.

## No role

Constant current drivers, AC halogen transformers, controllers, dimmers, amplifiers, sensors, switches, strip connectors, caps, diffusers, cables,
bare holders, LED modules, strip kits, complete track kits, sign modules, milling bits, garlands, solar lamps, torches, car lamps, plant lamps,
emergency lamps, neon flex, and luminaires with a fixed LED module.

## Round 2 (classes of misses)

- `lamp_max_w` is read also after a base name («E27 (max 40W)», «G9 230V max 40W») and as «max W each». A total, an equivalent power or an integrated LED is not read.
- The mounting hole is read also from «gaura montaj», «diametru de taiere» and «dimensiune de montare». A range fits a hole inside it.
- A spot with a mounting hole line is a recessed spot, unless it is surface, track, garden or stair.
- «Bec inclus: da» removes a holder luminaire only when the page names no base.
- `magnetic42` is a new track value (42 V systems). It only warns. It never gives a fit.
- A «Voltaj: 48V» line on a track part or track spot reads as `magnetic48`. The rule only warns for this value, so a wrong reading gives no fit and no block.
- A Eurostandard title without a phase word has no track value (the page can carry the text of another product).
- A supply with two output voltages is unknown. 5 V and 42 V are values, so they block a 12/24 V strip. An auxiliary 5 V output is not read.
- E12 is a new base (at least 3 products).

## Review round 1

- An AC output («12V AC», «AC 24V») and a constant power supply give no DC voltage (unknown). The AC input is not an output.
- `base`: a 12 V or 24 V bulb with a mains base (E27, E14, E12, E40, B22, GU10) warns when the buyer gives no voltage.
- `driver_volt_ask` is a helper of `driver_power`: a buyer who gives only a power never gets a clean fit. The supply voltage is named (warn) or unknown.
- `channel_w_mm`: two different maximum widths on one page are unknown. A value for two or three strips side by side is not read.
- `strip_volt` reads 5 V. A 230 V mention near a transformer or a 12/24 V value is not the strip voltage.
- Open (engine): a sentence «compatibil cu benzi LED de pana la N mm» is dropped as a sentence about another product.
