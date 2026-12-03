# 005 Loading card between narration and fight: "イラスト 大野純二"

**Needs:** none for the Junji Ohno credits
**Claimed by:** -
**Seen in:** v151, loading screen after the Solo Play narration (illustration of Daigo, a girl in armour and others); credit text top-right
**Source:** `DAT2/ALOAD32.BIZ`. Each member has one illustration and a separate loading-caption texture.

## Problem
Credit text in Japanese on the loading illustration. Other loading cards in the same series probably carry the same credit.

## Notes
Find which record holds the image (VRAM dump with `tools/vram_from_state.py`, or DuckStation Debug > Dump CPU to VRAM Copies), then re-letter the small caption. Do not redraw the artwork.

## Result

The Solo Play loading card in v155 savestate slot 5 is member 45 (zero-based). Three 128-byte pixel runs from the upper part of its illustration matched the savestate VRAM exactly. The timed caption is a separate texture. In the Exam 6 tests, the couch illustration with the Japanese credit at top right was member 35. Both members use the same Japanese loading caption.

On v186, the 50 members share six byte-identical caption groups. Five groups already display English. The Japanese group is used by members 2, 6, 12, 16, 25, 35, 42 and 45. Its 4-bit TIM starts at decoded offset `0x3c800`, with six 16-color palettes. The TIM advertises a full 256 × 256 page, while the stream stores only its upper portion. The Japanese ink is within the rectangle at x=3, y=4, width=232, height=27.

`python tools/loading_card_captions.py "<v186 BIN>"` lists the shared captions. Add `--check-mask "<232x27 mask PNG>" --accelerator "<practice_lz_v36.dll>"` to verify a supplied replacement. The mask uses white ink on black. The v186-based loading-caption build uses the newly typeset label LOADING... on all eight members. To build it, run `python tools/loading_card_captions.py "<v186 BIN>" --label "LOADING..." --accelerator "<practice_lz_v36.dll>" --output "<new folder>"`. The outline uses a dark palette entry and the fill follows the game’s existing palette cycle. The builder preserved the artwork, palettes, original member sizes, and all 42 other members.

The loading-credit build reletters Junji Ohno’s byline in members 35, 36 and 37. Member 36 is the Daigo and armored figure card reported on v151. It also receives an English Illustration heading. The other two cards retain their existing English headings. [English publisher credit](https://www.penguinrandomhouse.com/books/769614/mobile-suit-gundam-the-origin-msd-cucuruz-doans-island-1-by-junji-ohno/hardcover/)

Run `python tools/loading_card_credits.py "<verified loading-caption BIN>" "<new folder>" --accelerator "<practice_lz.dll>"` to add the credits. Readback confirmed that each edit stays inside the credit boxes. DuckStation displayed all three with an isolated selector that points to the candidate’s exact compressed members. The candidate keeps the original archive directory.
