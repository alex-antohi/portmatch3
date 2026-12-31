# Decisions: bearings pack, round 1 (2026-12-31)

Roles: bearing, v_belt, oil_seal, o_ring, timing_belt. Chains and circlips are not in the pack.

| rule | blocks on | warns on |
|---|---|---|
| `bearing_dims` | printed d or D differ; B differs (not tapered) | tapered width, seal, extra code letters, same sizes without the same number |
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
- 7 engine rules, not 8: timing-belt length and width have no quote for a rule of their own.
