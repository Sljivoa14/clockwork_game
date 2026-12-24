# 007: README shows an unfilled template

**Status:** applied 2026-12-24, not committed. The owner picked route A.

Evidence: judgement, not detector (the unslop detector does not read Python). Rule: XP-33, severity medium; canon public-2026.11.06-1 (index checksum 2ff9cedd3abd8868acb8ea7c4fffa3b32cd6ed6971788ad3aca4a1a8d19ab78f), read over MCP, checksum not verified by the helper.

## Decision first

The section was written by hand by the project's owners, so only they can say what is still planned.

- **Route A, remove it:** delete the whole section. The README then only says things that are true today. The ideas stay in the git history.
- **Route B, keep a short list:** replace it with the ideas that are not built yet. Friendlier for visitors, but the owner must confirm the list.

Do not start before the owner picks A or B.

## Problem

`README.md` lines 204 to 347 (`## What's next !` up to the `SPLEASE NOTE` line) are public on GitHub and contain:

- Empty template fields: `[Bug description]`, `[Problem]`, `Improve [system]`, `Make [feature] faster`.
- Old facts: `Current Version: v0.5.0` and `CLOCKWORK_ORANGE`. The title of the same file says `Pixel City Ultras (v0.8.0)`.
- Finished things marked as open: ranks, sound effects, save system.
- A pointer to a `Future.plan file` that is not in the project.

## Steps

1. In `README.md`, delete from the line `## What's next !` up to and including the line that starts with `<p size=`. Keep `## Notes on the art style` and everything after it.
2. Route B only: put this in the same place, after the owner has corrected the list:

   ```markdown
   ## What's next

   - An AI that plays the game while you watch
   - Music
   - Achievements
   - Controller support
   ```

3. Show `git diff README.md` for review. Do not commit.

## Repo conventions

Other README sections use `##` headings and short `-` lists, for example `## What there is to do`.

## Do not touch

Every other README section, and all code.

## Verification

- `git grep -n "Bug description\|CLOCKWORK_ORANGE\|SPLEASE" -- README.md` prints nothing.
- `## Notes on the art style` still follows, and the page looks right on GitHub.
