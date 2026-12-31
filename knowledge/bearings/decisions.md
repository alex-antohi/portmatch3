# Decisions: bearings pack, round 1 (2026-12-31)

Roles: bearing, v_belt, oil_seal, o_ring, timing_belt. Chains and circlips are not in the pack.

| rule | blocks on | warns on |
|---|---|---|
| `bearing_dims` | printed d or D differ; B differs (not tapered) | tapered width, seal, extra code letters, same sizes without the same number |
| `bearing_bore` | same series (4 or 5 digits), other two last digits | nothing |
| `vbelt_profile` | another datum width | same width (Z/SPZ, A/SPA, XP/SP, X/plain), AVX, width only |
| `vbelt_length` | nothing | other length of the same kind; same number with another or no kind |
| `seal_dims` | d or D differ | width, type, material |
| `oring_cs` | nothing (one maker only) | cross-section, material, Shore |
| `oring_id` | nothing | inner diameter |
| `tbelt_pitch` | pitch | tooth form, length, width (no quote for length or width) |

- The full base number is an identity: NU205 and 6205 are not the same number. A bearing code is read only after «rulment» or a known brand.
- A code never gives sizes.
- Li, Ld (= Lw = Lp) and La are never converted.
- `brg_code` is a number port (digits) plus a letter prefix port: the reader has no free-text code type for titles.
- Length and width of a timing belt are inside `tbelt_pitch`, because no quote exists for their own rule.
- The printed sizes of a bearing are optional ports: the full base number already fixes the boundary dimensions, so a page with the number and no sizes does not count as a page with missing sizes.
- 8 engine rules, not 9: timing-belt length and width have no quote for a rule of their own.
- Round 2: `bearing_bore` compares number ranges of one hundred (series list in the rule, bore codes 00-96). No helper ports: the engine derives no buyer slot without new code.
- Round 2: a seal with two widths keeps shaft and bore; equal diameters and unknown width = warn.
- Round 2: the line «Coduri echivalente» gives the V-belt profile only.
- Round 2: three O-ring numbers are inside x outside x section only when outside = inside + 2 x section (0.1 mm). The check of an AI answer reads the same way (`sum_re`, generic, in map_attrs).
- Round 2: clutch bearings, «fără rulment», seat rings and linear-metre belts have no role.

## Review 1 fixes
- The buyer has N, NR or other letters, C3 or C4, and the page does not state them: warn. No block, because we have no source.
- `brg_sfx` names the letters (N, NR, K, E, EC, M, J, TN9, W33). `brg_c4` is new. `brg_extra` and `brg_c3` keep their meaning.
- A code glued to 2RS is read only when the rest is a known code form (`62092RS` = 6209 and 2RS).
- KC and «fără arc» give the type `kc`. VB and VC keep their own code. Buyer type known and page type unknown: warn.
- V-belt: the cues 10/Z, 13/A, 17/B, 22/C, 32/D, 40/E give the profile (title or shop category). D and E block the other profiles, as each profile group does.
- Same base number and another printed size: unknown (one page size is wrong), not block.
- «Cămașă» and «bucșe» without a bearing number have no role.

## Review 2 fixes
- The letters after the base number are read as a set (`brg_sfx`, now a list). C2, C3 and C4 are read in glued text too. Letters or C2/C3/C4 on one side only: warn.
- `brg_extra` now means: some text of the suffix is not decoded. On the product it always gives warn.
- A code glued to 2RS is also read without «rulment» before it (`BK26419 62052RS`), when the title has one such token.
- O-ring: a different material = warn. No buyer section: the fits text says it. Labelled «diametru interior» in the page text is read. Two bare numbers whose second is too large for a section (10 or more after an inside size below 100; 6-9 after 10-19; 4-9 after 1-9) are perhaps outside x inside: unknown. «10x3» is read.
- No V-belt profile after «OEM» or «Cod» in a title, or inside a part number.
- A single «Z» is one shield and counts as a letter. «ZZ» and «2Z» give the seal only.
