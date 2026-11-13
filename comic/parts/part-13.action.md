# Part 13: action plan (2026-11-12)

Every fight location now has a battle map in `bible.yaml` (`great_hall`, the forecourt shared by
`manor_front` and `manor_gate`, `millbeck_bridge`). Every panel there has `positions` and `camera`, so the
checker writes left/right, depth and what's out of frame into the prompt, and shots from the same spot
agree. `check_script.py comic 13 --map pNN` draws any panel's plan into `maps/`.

Coordinates are metres, x east, y north. Seven new beats (marked **new**) took the part from 89 to 96.

## The geography

- **The hall** runs north from its doors. The doors at the south end lead out to the entrance and the front
  door. The kitchen passage is in the west wall at the north end, beside the dais. The fireplace and the long
  table are on the west wall; the tall windows (the garden side) are on the east wall. The family walks north
  toward the passage, the drake comes through the east windows ahead of them, and Wren draws it the other way:
  south, past the table, out of the doors and the front door.
- **The forecourt.** The house front is the north side, with the steps and front door in the middle. The gates
  are at the south end and the drive runs south beyond them. The kitchen wing and the cellar steps are on the
  west side (so the cellar is near the kitchen passage), the stable wing and archway on the east. The fire is
  in the east, above the stable roofs.
- **The Millbeck bridge** crosses the Corran north to south; the river flows west to east. The near end is
  south, toward Ashgrove. Carts come south over the bridge and turn down the road. The barricade of two
  overturned wagons guards the east side of the south bridgehead, against drakes coming along the bank out of
  the smoke. The old drake rises from the water under the near arch on its east side and comes over the east
  parapet, where Gage stands with his back to the river.

## Beat sheets

### The hall (p25–p36)
| Panel | Beat | Who is where | Camera |
|---|---|---|---|
| p25 | the walk | the group in a line up the middle of the hall, Rusk in front (north), Wren and the kitchen girls at the back | west wall by the table, looking east: they walk to the left |
| p26 | impact | the drake through the east windows, ahead of the group | mid-hall, low, at the windows |
| p27 | the stand-off | the drake between the group and the passage end | behind its shoulder at the north end, looking south at the group |
| p28–p31 | quiet beats | Isolde puts Maribel behind her; the lamp down; the sword; Wren to the fireplace for the poker | close-ups |
| p32 | windup | Wren by the fireplace, the drake's head swinging toward her | low behind her shoulder |
| p33 | impact | the drake in the middle; Wren on its fireplace (west) side with the poker, Rusk on its window (east) side at its eye | high, from the south |
| p34 | aftermath | Wren backing south toward the doors, the drake alongside the table after her, Rusk behind it | high from the doors, looking up the hall |
| p35 **new** | impact | the drake's tail sweeps the long table as it twists after her; Rusk ducks under it | from the window side, looking across at the table |
| p36 | the call | Maribel in the passage doorway reaching back, Isolde steering the girls through | across the hall at the passage door |

### The forecourt fight (p37–p44)
| Panel | Beat | Who is where | Camera |
|---|---|---|---|
| p37 | impact | the drake bursting out of the front door; Wren leaping down the steps toward us | worm's-eye from the cobbles below the steps |
| p38 **new** | reaction | the forecourt in uproar: horses rearing in the traces, the loose cow, people scattering; Wren small in front of the drake at the foot of the steps | high and wide from the south-east of the forecourt |
| p39 | windup | the mouth opening, the throat glow | close-up |
| p40 | impact | Wren rams the poker into its mouth; the drake at the foot of the steps facing south | low, from the west side |
| p41 | windup | Rusk on the blind (east) side, sword back | medium close-up |
| p42 | impact | the sword in behind the shoulder | low from the east flank, Rusk above |
| p43 **new** | aftermath | "It took a long time to stop moving": it thrashes; Rusk hangs on the hilt, Wren holds the poker in its jaws; the tail cracks the mounting block | wide from the west side of the forecourt |
| p44 | aftermath | the dead drake at the foot of the steps; Rusk bent over, Wren beside him | from mid-forecourt looking north |

Then the forecourt talk (p45–p59) carries the same plan: the cellar steps west, the gates south, the drake's
body lying at the foot of the steps behind Rusk for the salute (p54, shot from the west with the stable roofs
and the fire behind).

### The gate cross-cut (p64–p65, p76–p77, p81, p84, p86)
Wordless. The camera is always inside the forecourt or over the gates, so the drive stays south and the breach
reads the same in every shot. p81 looks down the drive from above the gates (the charge); p84 from the forecourt
(the gates burst); p86 low behind Rusk in the breach (the windup, and the cut). The impact stays unseen until
ch 14's splash.

### The bridge (p70–p96)
| Panel | Beat | Who is where | Camera |
|---|---|---|---|
| p70 | establish | the carts on the bridge, the barricade at the near end, drakes in the smoke | high from the top of the south bank |
| p71 **new** | windup | a drake out of the smoke at the wagons; the company braced behind them | over the shoulders, from behind the barricade, looking east |
| p72 **new** | impact | it slams into the wagons; spears, axes and bolts drive it back | low, out in the smoke, looking back west at the barricade |
| p73 | aftermath | Dagny's axe into the smoke, braids flying (she looks away) | from behind the barricade |
| p74 **new** | the approach | Wren down the bank at a run, past the waiting carts; nobody looks round | low, up the bank |
| p75 | set-up | Gage with his back to the east parapet; Wren on the parapet behind him; the stuck cart | from the west parapet, across the roadway |
| p78–p79 | quiet before the hit | the water bulging under the near arch; her eyes | close-ups |
| p80 | windup | the old drake out of the water under the near arch, over Gage | worm's-eye from the water's edge east of the arch |
| p82 | impact | the red arc through its neck as it comes over the parapet | from the south-west end of the roadway |
| p83 **new** | aftermath | the head spinning away; the falling shoulder slams Gage flat; his cap flies | across the roadway from the west parapet |
| p85 | aftermath | the body falls back into the river | high from out on the bridge |
| p87–p96 | the quiet | Gage on his back, "Ash", dawn, the parapet, the bay at the top of the bank | as planned |

## Production notes

- The `manor_gate` and `millbeck_bridge` location sheets were requeued so they're drawn with these plans
  attached. `great_hall` and `manor_front` keep their approved sheets; their layouts already agree with the maps.
- The A/B lesson (part 5) still applies: the generator follows `foreground`, reactions and placement words
  well, and ignores exotic camera positions. The maps buy consistent left/right and what's in frame; the named
  angle stays plain.
