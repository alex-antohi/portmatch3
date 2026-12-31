# Decisions of the pets pack (round 1, 2026-12-31)

Scope: collars, harnesses, leashes, clothes, carriers, crates, muzzles, litter boxes, pet doors. Out of scope (no role): antiparasitic, repellent and calming collars, pipettes, GPS and training collars, name tags, litter, litter spares and deodorants, bird and rodent cages, spare tapes, toys, beds, food, car seat covers and belts, clothes for people, dog houses, shoes.

A tagged range names the body part («gât», «piept»). A range without the word is a second value (`girth_cm`): it can only warn on a harness, and it never blocks. Untagged ranges are read from the shop table and the title only. Two or more sizes on one page give no value.

## Rules

- `collar_neck` (physical): tagged neck range: blocks outside, warns in an assumed 2 cm band.
- `collar_neck_untagged` (practice; the block case is physical): untagged range on a collar. A neck above the maximum blocks: a strap cannot close round a longer neck. Below the minimum warns. A neck in the last 2 cm of the range warns. Else fits. Also the unknown twin of `collar_neck`.
- `collar_single_len` (practice; the block case is physical): one number (strap length or size label). A neck longer than it blocks, with no tolerance: neither a strap of that length nor a neck size closes round a longer neck. When the page also reaches a higher length (a range or a second length), the block moves to that higher value, and a neck between the two is unknown. An equal neck warns; else unknown; never a fit. Several lengths as variants are judged one by one.
- `harness_chest` (physical): tagged chest range: blocks outside, warns in an assumed 2 cm band.
- `harness_chest_untagged` (practice; the block case is physical): untagged range on a harness. It blocks only when the neck AND the chest of the dog are both above the maximum. Else at most a warning, because the page does not name the body part. Also the unknown twin of `harness_chest`.
- `harness_neck` (practice): optional: warns outside the tagged neck range; never a fit.
- `leash_kg` (safety): retractable lead: blocks above the maker load limit.
- `leash_fixed_kg` (safety): a fixed lead with a written maximum dog weight: blocks above it. With no written weight the rule says nothing.
- `harness_kg` (practice): weight hint: warns outside; the girth stays unknown.
- `clothes_chest` (practice): tagged chest range only; an untagged range is unknown. Above the maximum stays a warning: we found no two domains, with one maker, that say the piece cannot be worn (prudent choice).
- `clothes_back` (practice): one back length: warns when it differs by more than 3 cm; never a fit alone, because the chest rule always writes a part.
- `carrier_kg` (safety): blocks above the written maximum (two sources, one maker says do not exceed). No fit claim for the size.
- `carrier_dims` (practice; the block case is physical): a rigid carrier (cage, box; never a soft bag, backpack or sling) whose largest written dimension is shorter than the animal's back blocks (two makers: the carrier is longer than the animal). Else written sizes are outer sizes: unknown. Crates are not blocked.
- `species` (practice): warns when a cat product meets a dog buyer, or the reverse. One maker manual says its dog harness is for dogs only (`thule_dogs_only`); the reverse direction is our own prudent choice. It only warns.
- `size_word` (practice): a size letter with no measure is unknown: makers use different sizes.

## Reading (round 2, 2026-12-31)

- One product with several sizes, several strap lengths, or two ranges that disagree: no neck, chest or girth value. This veto also holds for the AI reading (`final`).
- A page that sells one size keeps its value.
- A title range joins the size-table row that names the body part, only when exactly one row has that range.
- A page neck recommendation and the strap range in the title: the part where they overlap is used.
- `neck_cm`, `chest_cm` and `girth_cm` are one port (`circ_cm`): a product with any of them is not missing.
- A title with both «câine» and «pisică» gives the species value `both`.
- Bowls and litter bags have no role. A car belt harness is out of scope. A harness + leash set has the role harness.
- A width glued before the length range («2cmx35-55cm», «1.6x25-35 cm») does not hide the range.
- «de la», «minim», «peste» before a single number: it is no single length.

## Reading (round 3, 2026-12-31)

- Species: title first, then the page field, then the shop category or the page address (whole words «câine», «pisică», dog, cat; never the domain). Both animals there give no value. A carrier never takes it from the category or the address: most carriers suit both animals.
- `len_max_cm` is the longest length the page writes for the strap. Rows of an all-size table («lungime maximă», «45 cm / 20 mm») are not counted: the title picks the size.
- `girth_max_cm` is the largest circumference in the page table. An untagged title range blocks only above it too; between the two the buyer gets a warning that the page contradicts itself.
- A size-table row with the same dog weight as the title joins the title, only when exactly one row matches.
- A value equal to the page maximum is never a block.
- A maker quote on a site we could not confirm as the maker is marked `"maker": false`.
