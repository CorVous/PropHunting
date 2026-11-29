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
