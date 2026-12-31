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
