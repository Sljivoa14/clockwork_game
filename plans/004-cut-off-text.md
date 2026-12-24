# 004: Text is cut off on the character and controls pages

**Status:** applied 2026-12-24, not committed. **Flags:** none (needs 001 first)

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: XP-33, severity medium; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

- `menu.py:229` keeps only two lines: `lines = wrap(char["bio"], 136)[:2]`. Vic's text ends with `KNOWS EVERY`; the word `SONG.` is missing.
- `draw_controls` in `menu.py` wraps for a text column at `panel.x + 112`, but wide keys push the first line to the right. `SPACE / LEFT CLICK` and `MATCHDAY MISSIONS` run under the scroll bar.

## Target

- All lines of the character text are shown. Three lines fit.
- The text column starts right after the widest key: `text_x = panel.x + 22 + max(text_width(key) ...)`, and text wraps for the room that is left.

## Repo conventions

Widths come from `text_width`, line breaks from `wrap` (`pixelfont.py`).

## Steps

Run from the project folder. The working tree must be clean for: menu.py.

1. Plan 001 must be applied already. Check: `git apply --check plans/patches/004-cut-off-text.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/004-cut-off-text.patch`
3. Compile: `python -m py_compile menu.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

The texts in `characters.py` and `data/controls.py`, the key style.

## Verification

- PLAY, choose VIC: the text ends with `KNOWS EVERY SONG.`
- ABOUT, CONTROLS, scroll to the end: no text touches the scroll bar. Same for CONTROLS in the pause menu.
