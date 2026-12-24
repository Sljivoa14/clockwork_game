# 001: Give the repeated menu colours a name

**Status:** applied 2026-12-24, not committed. **Flags:** `TOUCHES-DS` (colour list in `settings.py`)

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: US-004, severity medium; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

`settings.py` holds the colour list (`INK`, `NIGHT`, `GOLD`...), but the menus type the same numbers again:

| Number | Where |
|---|---|
| `(110, 58, 92)` selected row | `menu.py` 206, 298, 345, 490, 554 |
| `(96, 82, 112)` frame | `menu.py` 208, 299, 346, 555, 638, 682; `ui.py` 96, 209, 261 |
| `(36, 28, 50)`, which is already `NIGHT` | `menu.py` 298, 345, 554, 637 |
| `(196, 70, 74)` active button or tab | `menu.py` 637; `ui.py` 88; `phone.py` 52 |
| `(110, 100, 120)` disabled text | `menu.py` 491, 493 |
| `(92, 74, 112)` behind a face | `menu.py` 434; `ui.py` 149 |
| `(226, 140, 60)`, almost `ORANGE` | `menu.py` 247, 318 |

Changing the selected colour today means finding five copies.

## Target

Five new names in `settings.py`, after `ORANGE`:

```python
BORDER = (96, 82, 112)        # frame of a panel that is not selected
PICKED = (110, 58, 92)        # background of the selected row or card
ACTIVE = (196, 70, 74)        # background of the selected button or tab
DISABLED = (110, 100, 120)    # text of something you can't pick
PORTRAIT = (92, 74, 112)      # background behind a face
```

The `NIGHT` and `ORANGE` copies use the names that exist. Only the two orange bars change on screen, from `(226, 140, 60)` to `(240, 140, 64)`.

## Repo conventions

Colours are capital names in `settings.py`, imported at the top of each file. Example: `ui.py` imports `INK, NIGHT, CREAM, MUTED, GOLD`.

## Steps

Run from the project folder. The working tree must be clean for: settings.py menu.py ui.py phone.py.

1. Check: `git apply --check plans/patches/001-colour-names.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/001-colour-names.patch`
3. Compile: `python -m py_compile settings.py menu.py ui.py phone.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

Colours used once (logo, computer screen in `minigames.py`, phone case), lights and effects in `game.py`, `data/`.

## Verification

- `git grep -nE "\((110, 58, 92|96, 82, 112|196, 70, 74|36, 28, 50)\)" -- menu.py ui.py phone.py` prints nothing.
- Open the main menu, SETTINGS, ABOUT and the phone (TAB): they look the same as before.
