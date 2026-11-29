# TestRoom: hallway crossing light (2026-11-28)

The same Play-mode walk (room 1 -> hallway -> room 2 -> hallway, the area 0 -> 1 world slide at frame 378 -> room 3),
logged per frame by `_crossing_check` (`*/_crossing_check_result.txt`, last column = the 3 TV area lights' positions).

| | frames with the TV lights 2 km away after the slide |
|---|---|
| before | 9 (frames 380-388): they followed the TV copies that slid away with the old area copy, until the next 0.2 s re-deal |
| after  | 0: the lights stay on the TVs around the player |

Ambient, fog, sun and the hallway light level are continuous across the slide in both runs (level 0.976 -> 0.976).

`crossing_compare.png`: the last frame before the slide and 5 frames after it, before and after the fix. In the
white rooms the TV spill is faint, so the logs are the clearer evidence; the dip is easier to see in the dark rooms.

## Follow-up (2026-11-29): hallway colours, TV screen edges

`same-spot/`: at the slide, the same camera spot is rendered in four directions (ahead / right / behind / left) the
frame before and the frame after, with chance repaints off; columns before | after | difference x8. White forward
crossing (area 0 -> 1) and dark backward crossing (area 25 -> 24): only the walls' slow line animation and the
editor's ClientSim panel differ (the slide frame is a long one in the editor, so the lines creep a little). Every
nearby surface's tone, tint, paint and wall effect also logged identical in both copies.
`dark_backward_tv_lights_off_4dir.png`: the same spot with the TV lights gone, as they were for 9 frames before the
fix in bbc1ac4.

`tv/`: Cor saw the TV mesh clip into the CRT screen at its edges. The old screen was a simple dome wider than the
bezel's opening that sank up to 2.5 mm behind the TV's own curved glass near its edges, so the glass and bezel
poked through. The screen now follows the glass's front surface 1.5 mm in front of it, 1 mm inside the opening.
`tv_edges_before_after.png`, grazing close-ups `after_edge_closeup_room1.png` / `room48`, and the glass map.

## Room colours and the paint rule (2026-11-29, crt-tv a143077)

`room-colours/room_colours_strip.png`: the 100 room colours before (in order round the hue wheel, so neighbours
were a shade apart) and after (room r takes colour 1 + (r-1)*33 mod 100: neighbours at least 73 degrees of hue
apart, rooms two apart at least 76). `rooms_1_2_3_painted.png` / `all_rooms_painted.png`: each room fully painted
in its own colour. `mixed_room*.png`: rooms as a player leaves them under the new rule (a flip takes the colour of
the room you stand in and keeps it), so part is the previous room's paint, part its own, part still unpainted.
`play_check_result.txt`: the editor play check, all PASS.
