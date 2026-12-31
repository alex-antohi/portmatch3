# Market principles (door and furniture hardware)

These are rules for the WHOLE market (every shop of `locks`). A shop admin does not decide them; an admin who disagrees for one product gives
an owner answer (an exception, stored with its source). Market created on 2026-12-31. Sources are in `evidence/locks.json` (quote ids in the
last column). No EN or DIN standard text was opened. The buyer measures the old part or the door; a brand or a series never gives a fit.

## Principles
| id | principle | rule ids | basis | level | quotes |
|---|---|---|---|---|---|
| P1 | Each cylinder side is measured from the middle screw. Another split warns (stands out or stays deep). A total alone or an open side order is unknown | `cyl_size` | physical | warn | abus-measure, abus-protrude, wink-protrude, yale-protrude, yale-order |
| P2 | A key-knob cylinder or a protected side has a fixed direction: symmetric, or the page names the knob side | `cyl_size`, `cyl_kind` | physical | unknown / warn | canton-knob, canton-dir, tonitec-k |
| P3 | A gear cam and a standard cam are different parts | `cyl_cam` | physical | warn | dk-cog, lh-stdfail, lh-like |
| P4 | The distance between handle and cylinder (interax) is the same as the old one | `interax` | physical | block | yale-centres, hh-pz, aw-plate |
| P5 | Another backset moves the handle and the key; a matching lock case still needs a look at the face plate and the case | `backset` | physical | warn (also when equal) | yale-backset, lw-backset |
| P6 | A plate or lock for a warded key or without a hole takes no cylinder | `key_hole` | physical | block for BB or blind against a cylinder; else warn | abus-bb, abus-pz, em-lochung |
| P7 | The spindle equals the old one; another size needs a sleeve or a look | `spindle` | physical | warn | abus-sleeve, hoppe-sleeve-7 |
| P8 | A furniture handle goes on without new holes only with the same screw distance | `pull_cc` | physical | block | liberty-fit, wayfair-replace |
| P9 | A slide of another length warns; the cabinet must be deeper than the slide; an undermount slide is unknown | `slide_len` | physical | warn | blum-depth, grass-depth |

## Choices where no source fixes the case (ours, prudent)
- A matching spindle on a rosette handle only warns: the key hole of a rosette set is not judged.
- A WC plate against a cylinder buyer warns, not blocks.
- A page with several sizes or distances for one article gives no single value.
- Cylinder sides are read from the title and the spec table only, never from the description (pages list other sizes there).
- A cylinder kind is read only when the page writes it; «5 chei» does not say that both sides take a key.

## No role
Door closer, padlock, window handle, hinge, rim lock, furniture lock and cylinder, letterbox lock, multipoint strip, smart lock, electric
strike, key blank, furniture knob, car lock, hydraulic or compactor cylinder, oval or round cylinder, rosette or key cover alone, handle
spindle alone, cam lock, tools, wood glue, gate opener.

## Round 2

- Half cylinder: the word in the title or the sheet (semicilindru, jumătate de cilindru, half cylinder) gives `cyl_kind = half`. The 10 side is the blind side, so 30/10 and 10x30 are the same part.
- `cyl_kind` blocks in one case only: the buyer has a full cylinder (key_key or key_knob) and the page is a half cylinder. A half cylinder works from one side only (`aa-half` maker, `wiki-half`, `lw-half`). The other direction (half buyer, full page) stays `warn`: the quotes do not say that a full one cannot be used.
- Pack rule: a page with both sides of 26 mm or more and no half word is treated as a full cylinder, only to word the `warn` for a half-cylinder buyer. It never blocks.
- Keyhole: the word «yală» gives nothing (it names the lock). The sheet keys `Funcție`, `Tipul de cheie` and `Keyhole` read it. A butterfly key («cheie fluture») gives no keyhole.
- A surface lock that the sheet names (`Tip broască: Aplicată`) gets no role.
- Recessed pull (title «îngropat», «încastrat»): never better than `warn`; another hole distance still blocks.
- Handle title «N/30»: N is the interax and 30 is the plate width. A title that disagrees with the sheet gives unknown.
