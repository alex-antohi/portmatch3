# Market principles (PC parts)

These are rules for the WHOLE market (every shop of `electronics`). Market created on 2026-12-31 from the round-1 design and public
maker pages. Nothing below is decided by Alex yet: the prudent verdict is used until he decides. Sources are in
`evidence/electronics.json` (quote ids in the last column). A missing value is unknown, never «nu se potrivește».

## Principles
| id | principle | rule ids | basis | quotes |
|---|---|---|---|---|
| P1 | DDR generations have different notches and do not fit each other | `ram_type`, `board_ram_type` | standard (block) | corsair_ddr_notch, corsair_ddr5_board, wiki_ddr4_compat |
| P2 | Desktop (DIMM) and laptop (SO-DIMM) modules have different sizes | `ram_form` | standard (block) | corsair_sodimm_size, compcompat_sodimm |
| P3 | Registered memory is for server boards: a warning, never a fit. Server or ECC memory with no more words is unknown | `ram_buffer` | standard | wiki_rdimm_mech |
| P4 | Another socket does not fit. The SAME socket is only a warning (chipset and BIOS) | `cpu_socket`, `board_socket` | physical (block / warn) | intel_sockets, msi_sockets, msi_socket_not_enough, intel_bios, intel_chipset |
| P5 | A cooler fits a listed socket. A socket that is not listed is unknown (mounting kits exist): never a block | `cooler_socket` | standard | noctua_kits, intel_1700_1851 |
| P6 | An M.2 module longer than the slot does not fit | `m2_length` | physical (block) | asus_m2_size, techoverwrite_m2_long, corsair_m2_2280 |
| P7 | A 2.5 inch drive and an M.2 slot are different connectors. A 2.5 inch drive fits only when the page says SATA | `ssd_form` | physical (block) | corsair_m2_slot, pcworld_25_cables |
| P8 | M.2 SATA in an NVMe-only slot (and the other way) is a warning | `ssd_interface` | practice (warn) | asus_m2_sata_port, corsair_sata_only |
| P9 | A case list of boards: a fit needs the board in the list; a block only when the list holds only smaller boards. A list with a larger board but not yours is unknown | `case_board_form` | list (block with the page quote) | msi_case_board, nzxt_case_board |
| P10 | A cooler taller than the case maximum does not fit, by any amount | `cooler_height`, `case_cooler_height` | physical (block) | noctua_clearance, nzxt_cooler |
| P11 | A graphics card longer than the case maximum does not fit, by any amount | `gpu_length`, `case_gpu_length` | physical (block) | nzxt_gpu, howtogeek_gpu |
| P12 | An ATX supply does not fit an SFX bay; an SFX supply in an ATX bay needs a bracket (warning) | `psu_form` | physical (block / warn) | nzxt_h1_no_atx, fractal_terra_sfx, corsair_sfx_bracket |

## Read decisions
- Two different values on one page (spec and title) are a conflict: the value is unknown.
- A case maximum with two limits («with front fan», «with radiator») takes the smaller value or stays unknown.
- Video memory words (GDDR6, GDDR7, LPDDR5) are never `ram_type`.
- Whole machines, laptops, mini PCs, servers, bundles, laptop parts, HDD, external SSD, coolers for laptops and chargers get no role.

## Differences from the design
- `case_board_form` blocks less than the design: a list with a larger board only gives unknown, not a block.
- No rule reads `case_psu_form`: the design has no buyer slot for it.

## Round 2 reading
- A cooler socket list is read from every place on the page that names a socket; a refused socket («nu», «optional») ends that text.
- A triple of cooler dimensions gives a height only when the page shows which number is the height and it can be the largest.
- A GPU length under 130 mm or over 400 mm, and the dimensions of the box, are not read.
- «ATX» said of the power supply is not a board size.

## Fixes after review round 1 (2026-12-31)
- `ram_buffer_server` (its own rule, only for server sockets, so the block has an unknown twin; `ram_buffer` keeps the warnings for all buyers): an unstated module is unknown. An unbuffered module is a block on sTR5, SP5, SP6, SP3 and LGA4677 (two sources, one a maker), a warning on LGA3647, LGA4189 (one maker page) and LGA4710 (the maker page lists RDIMM only). TR4, sTRX4 and sWRX8 take unbuffered memory. LGA2011, LGA2011-3, LGA2066 and LGA1366 serve desktop and server boards and were not checked.
- An external brick or adapter is not a `psu`.
- `psu_form`: a size on the page is read as a form too (150 x 86 face = ATX, 125 x 63.5 = SFX); a size against the form word gives unknown.
- `case_board_form`: E-ATX with a width under 330 mm is a warning; E-ATX in the title but not in the list is unknown.
- `case_gpu_length`: two limits («230 mm cu HDD / 330 mm fără HDD»): fits up to the small one, warning between, block above the large one.
- `cpu_socket`: «Xeon 6» with a four-digit P or E model and a socket other than LGA4710 or LGA7529 is unknown (a family rule for reading, not a fit rule).
- `ssd_form`: no maker or standard sentence says that a 2.5-inch drive does not go into an M.2 slot (or the reverse). The two quotes only show that the connectors and cables differ.

## Fixes after review round 2 (2026-12-31)

- Two GPU limits: `case_gpu_limits_mm` reads pairs in both orders, also over the cells «Lungime video GPU» + «Detalii Lungime GPU». `case_gpu_cond_mm` holds one limit with a condition («300 (with water pump)», «cu radiator») from any cell of a GPU length key or from the text; a longer card gets a warning.
- Two cooler maxima: `case_cooler_limits_mm`, the same verdicts as for the GPU.
- Not held: a pair written larger first in the page text is read only when the text reader calls the sentence the product's own. When it does not, the maximum is vetoed (unknown, never a plain fit).
- «UDIMM 262 PIN»: the two words disagree, so `ram_form` is unknown (already so; a test now holds it).
