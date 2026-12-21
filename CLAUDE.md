# PropHunting

- Keep `PHSlot` at 27 synced fields or fewer. A 28th once stopped all slot sync in the real client with no error, and ClientSim doesn't show it. Pack a new value into an existing field.
- Work on `main`, or make a new branch in place from the current commit. Ask Cor before switching to an existing branch whose files differ, because the open editor hangs on it.
- `Assets/Scenes/Main.unity` is the source of the world. Edit it in place. The old generators sit behind "PropHunt > Rebuild" and would replace hand edits.
- Unity rewrites the font SDF assets, some generated materials and the Udon program assets by itself. Leave those out of commits unless your change is about them.
- Never commit Bakery. It is a paid asset.
- Check a change with `python Tools/check/check.py`, then follow the `verify` skill. In a new clone, run it once with `--install-hook`.
