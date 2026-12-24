# 003: The mission arrow hides behind the minimap and its label is cut off

**Status:** applied 2026-12-24, not committed. **Flags:** none

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: US-003, severity high; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

`ui.py`, `draw_arrow`. The arrow is kept on the screen, but its label is not, and the minimap is drawn later, on top of it:

```python
    edge_y = max(62, edge_y)            # stay below the stars and the mission name
...
        draw_text(surface, label, edge_x, edge_y + 7, color, align="center", shadow=INK)
```

- For targets to the lower right (45 to 56 degrees) more than half of the arrow is behind the minimap.
- `YOUR JOB` was cut by the screen edge for 7 of 20 clubs right at the start of the FIRST SHIFT mission (for example x 281 to 326 on a 320 px screen).

## Target

- Near the right edge the arrow stays at least 24 px above the minimap.
- The label stays inside the screen. In the lower half it is drawn above the arrow, not below.

## Repo conventions

Limits are simple `min`/`max` lines in `draw_arrow`, as in the existing `edge_y = max(62, edge_y)`. The minimap's place is the constant `MINIMAP`.

## Steps

Run from the project folder. The working tree must be clean for: ui.py.

1. Check: `git apply --check plans/patches/003-edge-arrows.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/003-edge-arrows.patch`
3. Compile: `python -m py_compile ui.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

The marker above a target that is on the screen, the colours, the drawing order in `game.py`.

## Verification

- Start a new story and leave home: `YOUR JOB` is fully readable.
- Walk until the arrow points to the lower right: it stays above the minimap.
