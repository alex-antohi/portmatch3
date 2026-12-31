# Decisions of the pets pack (round 1, 2026-12-31)

Scope: collars, harnesses, leashes, clothes, carriers, crates, muzzles, litter boxes, pet doors. Out of scope (no role): antiparasitic, repellent and calming collars, pipettes, GPS and training collars, name tags, litter, litter spares and deodorants, bird and rodent cages, spare tapes, toys, beds, food, car seat covers and belts, clothes for people, dog houses, shoes.

A tagged range names the body part («gât», «piept»). A range without the word is a second value (`girth_cm`): it can only warn on a harness, and it never blocks. Untagged ranges are read from the shop table and the title only. Two or more sizes on one page give no value.

## Rules

- `collar_neck` (physical): tagged neck range: blocks outside, warns in an assumed 2 cm band.
- `collar_neck_untagged` (practice): untagged range on a collar: warns outside, fits inside (a collar has one girth). Also the unknown twin of `collar_neck`.
- `collar_single_len` (practice): one number (strap length or size label): warns when the neck is as long or longer, else unknown; never a fit.
- `harness_chest` (physical): tagged chest range: blocks outside, warns in an assumed 2 cm band.
- `harness_chest_untagged` (practice): untagged range on a harness: at most a warning, because the page does not name the body part (prudent choice, not decided by Alex yet). Also the unknown twin of `harness_chest`.
- `harness_neck` (practice): optional: warns outside the tagged neck range; never a fit.
- `leash_kg` (safety): retractable lead: blocks above the maker load limit.
- `harness_kg` (practice): weight hint: warns outside; the girth stays unknown.
- `clothes_chest` (practice): tagged chest range only; an untagged range is unknown.
- `clothes_back` (practice): one back length: warns when it differs by more than 3 cm; never a fit alone, because the chest rule always writes a part.
- `carrier_kg` (practice): warns above the written maximum; no fit part.
- `carrier_dims` (practice): written sizes are outer sizes: always unknown.
- `species` (practice): warns when a cat product meets a dog buyer, or the reverse.
- `size_word` (practice): a size letter with no measure is unknown: makers use different sizes.
