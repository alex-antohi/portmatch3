# Market terms: power tool accessories and consumables (give them to EVERY checker and tester UP FRONT)

A term that means something else in this market makes the checker judge the wrong object. Read these before writing any case.
Written on 2026-12-11 from the maker pages (Bosch, Makita, Milwaukee, Metabo, FEIN, RUKO, BAER, Weiler, SafeWork NSW: see
`evidence/powertools.json`), the v1 pack `diy` and the way Romanian shops title power tool products. No v3 shop was crawled yet: the
column «seen in» stays `unknown` until the first build counts each term in 2 or more shops.

## What the buyer fits together (the ports)
| port | what it is | where shops write it |
|---|---|---|
| shank | the shank of a bit or chisel | «Burghiu SDS-plus», «coadă hexagonală 1/4"» |
| tool_holder | the holder of the buyer's tool (buyer only) | «ciocan rotopercutor SDS-plus», «mandrină 13 mm» |
| shank_mm | the diameter of a round shank | spec «Diametru coadă: 10 mm» |
| chuck_max_mm | the largest shank the chuck clamps (buyer only) | «mandrină 1,5-13 mm» |
| disc_mm | the disc diameter | «Disc debitare 125x1 mm» |
| disc_max_rpm | the maximum speed of a disc | «max. 12250 rot/min» |
| grinder_mount | the disc mount: 22,23 mm bore or X-LOCK | «125x1x22,23 mm», «X-LOCK» |
| blade_mm | the circular saw blade diameter | «Pânză 190x30 mm» |
| blade_bore | the blade bore and its reducing rings | «190x30 mm», «inel de reducție 20 mm» |
| blade_max_rpm | the maximum speed of a blade | spec «Turație maximă: 8000 rpm» |
| battery_platform | the battery system | «18V LXT», «M18», «AMPShare», «CAS» |
| osc_interface | the oscillating tool mount | «Starlock», «StarlockPlus», «OIS» |

## Terms
| term | port | unit | variants | seen in |
|---|---|---|---|---|
| burghiu | role drill_bit | - | burghie, burghiu beton, burghiu metal, burghiu lemn | unknown |
| SDS-plus | shank / tool_holder | - | SDS plus, SDS+, sds-plus | unknown |
| SDS-max | shank / tool_holder | - | SDS max, sds-max | unknown |
| SDS (simplu) | not read | - | burghiu SDS 8x160 | unknown |
| coadă | shank | - | tijă, prindere, tip coadă | unknown |
| coadă cilindrică | shank = round | - | coadă rotundă, tijă cilindrică | unknown |
| coadă hexagonală 1/4" | shank = hex_1_4 | - | hex 1/4", prindere 1/4", 6,35 mm | unknown |
| mandrină | role drill_chuck / chuck_max_mm | mm | mandrină rapidă, mandrină cu cheie, autoblocantă | unknown |
| capacitate mandrină | chuck_max_mm | mm | prindere 1,5-13 mm, 1/2" | unknown |
| daltă | role sds_chisel | - | daltă plată, daltă lată, spiț | unknown |
| spiț | role sds_chisel | - | spiț SDS-max, daltă ascuțită | unknown |
| bit | role screwdriver_bit | - | biți, set biți, vârf de înșurubare | unknown |
| PH2 / PZ2 / T25 | not read (screw drive) | - | Phillips, Pozidriv, Torx | unknown |
| ciocan rotopercutor | role rotary_hammer | - | rotopercutor, ciocan demolator | unknown |
| mașină de găurit | role drill_driver | - | bormașină, autofiletantă, mașină de înșurubat | unknown |
| mașină de înșurubat cu impact | role impact_driver | - | șurubelniță cu impact, impact driver | unknown |
| polizor unghiular | role angle_grinder | - | flex, polizor | unknown |
| disc de debitare | role abrasive_disc | - | disc tăiere, disc metal, disc inox | unknown |
| disc de polizare | role abrasive_disc | - | disc șlefuire metal, disc degroșare | unknown |
| disc lamelar | role abrasive_disc | - | disc flap, disc evantai | unknown |
| disc diamantat | role diamond_disc | - | disc diamant, disc gresie, disc beton | unknown |
| disc cu arici | role sanding_disc | - | disc velcro, disc scai, foaie abrazivă | unknown |
| granulație | not read | - | P40, P80, P120 | unknown |
| diametru disc | disc_mm | mm | Ø125, 125 mm, 125x1 | unknown |
| alezaj | grinder_mount / blade_bore | mm | orificiu, gaură centrală, diametru interior | unknown |
| 22,23 mm | grinder_mount = b22 | mm | 22,2, 22.23, 7/8" | unknown |
| X-LOCK | grinder_mount = x_lock | - | X-Lock, xlock | unknown |
| turație maximă | disc_max_rpm / blade_max_rpm | rot/min | rpm, rot/min, min-1, viteză maximă | unknown |
| m/s | not read | m/s | 80 m/s, viteză periferică | unknown |
| fierăstrău circular | role circular_saw | - | circular de mână, fierăstrău circular cu acumulator | unknown |
| pânză circular | role circular_saw_blade | - | disc fierăstrău circular, pânză lemn | unknown |
| diametru pânză | blade_mm | mm | 190x30, Ø190 | unknown |
| inel de reducție | blade_bore | mm | inel 30/20, bucșă de reducție | unknown |
| dinți | not read | - | Z48, 48 dinți, număr dinți | unknown |
| fierăstrău pendular | role jigsaw | - | pendular, traforaj electric | unknown |
| pânză pendular | role jigsaw_blade | - | lamă pendular, T101B, coadă T, coadă U | unknown |
| multitool | role multitool | - | unealtă multifuncțională, unealtă oscilantă, multi-cutter | unknown |
| Starlock | osc_interface = starlock | - | StarLock | unknown |
| StarlockPlus | osc_interface = starlock_plus | - | Starlock Plus | unknown |
| StarlockMax | osc_interface = starlock_max | - | Starlock Max | unknown |
| OIS | osc_interface = ois | - | prindere OIS, universal | unknown |
| acumulator | role tool_battery | - | baterie, acumulator Li-Ion | unknown |
| încărcător | role tool_charger | - | încărcător rapid, stație de încărcare | unknown |
| fără acumulator | tool sold bare (no value) | - | solo, body only, fără baterie și încărcător | unknown |
| LXT | battery_platform = makita_lxt | - | 18V LXT, BL1850B, DC18RC | unknown |
| M18 / M12 | battery_platform = milwaukee_m18 / milwaukee_m12 | - | M18 B5, REDLITHIUM, FUEL | unknown |
| AMPShare | battery_platform = bosch_pro_18v | - | Professional 18V, GBA 18V, ProCORE18V | unknown |
| CAS | battery_platform = metabo_cas_18v | - | Cordless Alliance System, LiHD 18V | unknown |
| Power for ALL | not read (Bosch green) | - | PBA 18V | unknown |
| tensiune | voltage_v (value only) | V | 18 V, 12 V, 20V MAX | unknown |
| capacitate acumulator | battery_ah | Ah | 2.0Ah, 5,0 Ah | unknown |
| stea (Star Protection) | lxt_star | - | conector cu stea | unknown |
