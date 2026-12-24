# 006: Hide values that are empty

**Status:** applied 2026-12-24, not committed. **Flags:** none

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: XP-33, severity low; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

`phone.py`:

- MISSION shows `REWARD: 10 RESPECT  €0` for missions without money (6 of 13).
- MATCHES shows the heading `LAST RESULTS` with nothing under it until the first match is played.

## Target

- `REWARD: 10 RESPECT` when there is no money.
- The heading appears together with the first result.

## Repo conventions

`story_event` in `game.py` already does this: `(f", +{ui.money(money)}" if money else "")`.

## Steps

Run from the project folder. The working tree must be clean for: phone.py.

1. Check: `git apply --check plans/patches/006-empty-values.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/006-empty-values.patch`
3. Compile: `python -m py_compile phone.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

The other phone pages. `NOTHING` in the bag is useful and stays.

## Verification

New story, press TAB: MISSION shows no `€0`, and MATCHES has no `LAST RESULTS` heading.
