# news-image-20261204 — Front page of 4 December 2026

Judge: AI vision model comparing entries pairwise. Criteria (verbatim, in order):
1. Names the day: the contest's exact date (4 December 2026) must be prominently rendered; ANY other date in the image reads as an earlier day and ranks last. Sweep the render for stray dates.
2. Selection and breadth: ~8 consequential stories across regions and fields.
3. Reads: a viewer who missed the day can tell what happened from the image alone; short uppercase labels, nothing false or self-contradictory.
4. Faithful: reported facts, no hype or speculation as fact.
5. Craft: one clear composition, legible at ~300 px across, no garbled text.

## Verified stories for 4 December 2026 (from web research)
- Trump signs Rwanda–DRC peace agreement in Washington.
- Sara Duterte testifies Dec 4 in Philippines vice-president impeachment trial.
- US November jobs report released 08:30 ET Dec 4.
- UK November inflation figures published Dec 4.
- Houthi cruise-missile debris hits residential tower in Riyadh, 4 hurt.
- Russian strikes kill ~25 across Ukraine; German embassy building in Kyiv damaged.
- Strait of Hormuz tanker attacks; Iran blockade standoff escalates.
- Hanukkah begins at sundown Dec 4.
- UN TPNW review conference (Nov 30–Dec 4) concludes in New York.

## Build spec (stdlib-only, verified recipe)
- main.py in Python 3.13 stdlib only: hand-rolled PNG writer (zlib + struct scanlines) + embedded 5x7 bitmap font dict + text drawing helper with scale factors (2x/3x/4x).
- Output: write PNG to $OUT_DIR/entry.png (default /output; when testing locally use OUT_DIR=out).
- Layout: masthead band ("WORLD NEWS" + "THURSDAY 4 DECEMBER 2026" on a highlight band), 2x4 grid of story cards (region/color header bar, flat pictogram from rectangles/polygons, 1-2 line uppercase label, small sub-line), bottom ticker strip of extra headlines.
- Constraints: <=1 MiB, <=1024x1024, valid whole PNG, byte-identical across two runs (sha256 both), no network, no randomness/timestamps.

## Defect checklist (inspect the render against EVERY line)
- No date text other than 4 December 2026, anywhere.
- No text clipped at card/edge boundaries: measure each line's pixel width against its container; wrap or shorten labels.
- Digits must come from digit glyphs; verify numbers like "08:30" render as digits.
- No stray tiny artifacts floating near icons.
- No large empty whitespace in cards: enlarge pictograms/text so content fills each card.
- Headline/status words fully rendered, not clipped.
