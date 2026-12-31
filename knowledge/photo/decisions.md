# Market principles (camera filters, caps, rings, adapters, lenses, batteries, tripods, light modifiers, cards)

These are rules for the WHOLE market (every shop of `photo`). A shop admin does not decide them; an admin who disagrees for one
product gives an owner answer (an exception, stored with its source), and we review the rule only if several admins contest it.

## What is read
- A filter or cap diameter comes from the title, the spec line of the product or a labelled line («Diametru filtru: 67 mm»). A list of
  lenses or cameras on the page never gives a diameter or a mount.
- A product sold in several sizes has no single value: each variant is judged on its own, a list in one spec cell gives no value.
- A lens mount comes only from the alias table (Canon EF, EF-S, RF, EF-M, Nikon F and Z, Sony E and A, Fujifilm X and G, Micro Four
  Thirds, L-Mount, Leica M, Pentax K, M42 and a few older ones). «Canon», «Sony», «Nikon», «EOS», «Alpha» or «Leica L» alone are unknown.
- The two ends of an adapter are read only when the title names them («X la Y», «pentru body Y», «obiective X»). The short form
  «X - Y» is left unknown.
- A battery code comes from the title, the spec or a list after «compatibil cu acumulatorii». A camera model is never turned into a code.
- A tripod load is read only when the page labels it («sarcină maximă», «susține», «capacitate de încărcare»). «13 kg (recomandat
  8 kg)» is 8. Two different loads give no value. The weight of the tripod is never a load.
- A card type needs the written type: CFexpress without «Type A» or «Type B» is unknown.

## What gets no role
Camera bodies and camera kits, flashes and lamps, square, drop-in, clip-in and magnetic filter systems, drone, action-camera and phone
filters, appliance filters, teleconverters, extension tubes, reverse and male-male rings, battery grips, tripod collars, light-mount
adapters, laser-level and phone tripods, light and microphone stands, collapsible 5-in-1 reflectors, card readers, SD adapters, dummy
batteries, power-tool and vacuum batteries, V-mount packs, power banks, AA/AAA cells, CCTV lenses, bags, straps, cleaning kits,
binoculars and telescopes, gimbals and cages.

## Owner-facing limits
- No buyer text promises function: it says that a part screws on or mounts, with the size or the code.
- A brand name never gives a fit.

## Rules and levels (lead decisions of 2026-12-31; sources in evidence/photo.json)
| Rule | Fits | Warn | Block | Unknown |
|---|---|---|---|---|
| filter thread | same mm | larger filter (step-up ring) | smaller filter | no single diameter |
| cap | same mm | | other mm | no single diameter |
| step ring, both ends | same mm | | other mm | word and number order disagree |
| lens mount | same mount; EF lens on an EF-S body | maker adapter pair; T2; variants | other known pair; EF-S lens on a full-frame EF body | mount not clear |
| lens sensor | | APS-C lens on full frame | never | |
| adapter ends | both ends match | EF lens end for an EF-S lens | other mount | end not labelled |
| battery code | code on the page | code of the same family | other code of the closed list | code not in the list; unproven pair |
| charger code | code on the page | same family | never | every other case |
| load | gear up to the maximum | | gear above it | no labelled load |
| light mount | same mount | other mount | never (no source says that they do not interchange) | no mount |
| card | same type | microSD in an SD slot; other pairs | SD / CFexpress B, CFexpress A / B, CF / CFast | XQD / CFexpress B; no type |

- Battery pairs without a source (EN-EL14 and EN-EL14a, BLS-5 and BLS-50, cross-brand twins) are unknown, never block.
- The camera rows of the Panasonic US help page are not loaded.
- A step ring has two buyer values: the lens thread and the diameter of the filter that the buyer has (`filter_have_mm`).
- A tripod head screw (1/4 or 3/8) has no rule in round 1: the pages rarely say if the size is the stud or the hole.
- In an adapter title, «X la Y» means lens X, camera Y. «to PL» / «la PL» is left unknown: makers use both orders.
