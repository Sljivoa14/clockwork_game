# 005: Sentences that are wrong or out of date

**Status:** applied 2026-12-24, not committed. **Flags:** none

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: US-003 and US-008, severity medium; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Problem

- Dortmund's group is called `THE UNITY`, and the texts add another "the": `YOUR GROUP: THE THE UNITY`, `THE THE UNITY ARE IN YOUR STREETS!`. Places: `menu.py:385`, `data/missions.py` 58, 67, 75, 103, `population.py` 272 and 358, `game.py` in `talk_capo`.
- `data/missions.py:70`: `lead a chant from our end (C)`. The C key is the dodge roll. You chant with E at the drum.
- `menu.py`, ABOUT, MONEY: `work shifts at an OFFICE or a WAREHOUSE`. Since version 0.8.0 you have one workplace and the others are locked.
- `data/controls.py`: `THE POLICE IS AFTER YOU` should be `THE POLICE ARE AFTER YOU`.

## Target

- New helper `the_group(club_id)` in `data/clubs.py`. It returns `the UNITY`, `the BAD GONES`. All sentences use it. The font writes everything in capitals, so a small "the" at the start of a sentence is fine.
- `lead a chant from our end (E at the drum).`
- `LEGAL: one shift a day at your job (W on the map), 07:00 to 16:00. Press the arrow keys the screen asks for.`

## Repo conventions

Helpers about clubs are small functions at the end of `data/clubs.py`, for example `is_derby`. Mission words are filled in by `Story.words` in `story.py`.

## Steps

Run from the project folder. The working tree must be clean for: data/clubs.py data/controls.py data/missions.py game.py menu.py population.py story.py.

1. Check: `git apply --check plans/patches/005-wrong-sentences.patch`. If it prints an error, stop and report it. Do not edit by hand.
2. Apply: `git apply plans/patches/005-wrong-sentences.patch`
3. Compile: `python -m py_compile data/clubs.py data/controls.py data/missions.py game.py menu.py population.py story.py`
4. Show `git diff` for review. Do not commit.

## Do not touch

The group names in `CLUBS`. Lists and the map show the name alone, so `THE UNITY` stays correct there.

## Verification

- `python -c "from data.clubs import the_group as t; print(t('dortmund'), '|', t('lyon'))"` prints `the UNITY | the BAD GONES`.
- `git grep -n "The {group}\|The {rival_group}\|THE {CLUBS"` prints nothing.
- New story with Dortmund: the intro says `YOUR GROUP: THE UNITY.`
