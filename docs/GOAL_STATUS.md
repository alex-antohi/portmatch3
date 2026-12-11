# Goal status (see GOAL_10_MARKETS.md)

| market | step | review | open |
|---|---|---|---|
| craft | published (36 shops) | not reviewed | deep-research files to check |
| network | published (9 shops) | not reviewed | deep-research files to check |
| wheels | pack + research done; crawling 18 shops | not reviewed | O1: ring >0.2 mm too large blocks with no source for the play (lead: make it warn); terms «seen in» after builds |
| carbulbs | pack + research done; shop scan running | not reviewed | ECE R37 text not reachable (maker sheets cite it); hid_kit_legal 1 source |
| 3dprint | pack port running | | |
| aquarium | not started | | |
| irrigation | not started | | |
| powertools | not started | | |
| coffee | not started | | |
| bike | not started | | |

## Wheels pack round 2 (from the AI answers of w01-w11, 2026-12-11)
- Role false positives: exhaust/turbo flanges, cylinder-head studs, steering-wheel spacers, balancing-machine nuts and flanges get wheel roles; valves get wrench_size questions.
- Missing values: valve_hole 11.3 mm; mounting_seat «ghidaj» (flat seat with guide, Japanese nuts); bolt patterns of steering-wheel hubs (out of scope).
- Universal wheel covers have no role (car_part is for model parts); no rim, centre cap or tyre role (O2).
- Role labels in English (tyre valve, wheel bolt, wheel nut, wheel centering ring): need Romanian.
- O1 centring ring >0.2 mm too large: make warn.
