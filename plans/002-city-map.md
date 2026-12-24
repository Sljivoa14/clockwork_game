# 002: City map: text runs off the screen, letters can't be read, places are missing

**Status:** applied 2026-12-24, not committed. **Flags:** none

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: XP-33 and US-003, severity high; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

The territory map (M), `citymap.py`, `_legend` and `draw_map`. Measured for all 20 clubs:

- The row `draw_text(canvas, CLUBS[club]["short"] + " " + rel, ...)` has 76 px of room. `REAL MADRID HOSTILE` needs 105 px and leaves the screen. It also happens with Frankfurt, Atletico, Marseille, Sporting and Benfica. `YOUR TAGS 10/10` leaves the panel.
- The list stops when it is full (`if y > panel.bottom - 9: break`). In Rome, HOSPITAL and GARAGE are on the map but not in the list.
- The letters in the list are 7 px high on a 7 px box, so they look like blobs.
- Zone names have the club's colour on a zone of the same colour: contrast 1.2:1 to 2.9:1 (`ROMA` is dark red on red). A place marker can cover them, and `LYON`, `LILLE` and `PORTO` are cut at the left.
- A club with two pubs in its city is listed twice (Dortmund).

## Target

- List panel 204 px high instead of 156, so all 14 kinds of places fit. The info box below becomes 216 px wide and wraps to two lines.
- Per club one entry: the name, then `YOURS` or `HOSTILE` with the tag count under the heading `TAGS`.
- List letters in the place's own colour, no box.
- Zone names in `CREAM` on an `INK` box, kept inside the map, moved below the pub if a marker is in the way.

## Repo conventions

Text on the map is drawn with `draw_text` from `pixelfont.py`, long text with `wrap`. Example: `_mission` in `phone.py`.

## Steps

Run from the project folder. The working tree must be clean for: citymap.py.

1. Check: `git apply --check plans/patches/002-city-map.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/002-city-map.patch`
3. Compile: `python -m py_compile citymap.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

`data/territory.py` (letters, colours), the zone tint, the keys, the phone's MAP page code (it uses the same `draw_map` and improves too).

## Verification

- Play Real Madrid or Atletico, press M: both club names and `HOSTILE` are fully visible.
- Play Roma, press M: the list includes HOSPITAL and GARAGE.
- Go through all places with the arrow keys: no line leaves the info box. ENTER shows `WAYPOINT SET`.
- Not measured: the X marker of a clash on a match day. Look at it once.
