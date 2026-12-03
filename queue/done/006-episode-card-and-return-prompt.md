# 006 第一話 episode card and "Return to Mode Select?" prompt

**Needs:** emulator
**Claimed by:** -
**Seen in:** Solo Play route (episode card), pause/return flow (prompt)
**Source:** Solo Play chapter headings are in the eight compressed TIMs in `DAT2/TITLE.BIN`. The School Life 2 confirmation uses counted glyph strings in `DAT1/MGTIT.BIN` and `DAT1/MGTIT.BIZ`.

## Problem
Localize the white-on-black Solo Play episode heading and the School Life 2 return confirmation.

## Notes
The captured chapter draw packet maps screen (196,220)–(316,260) to UV (0,0)–(120,40) at VRAM (512,0). The first decoded title TIM matched the asset in saved RAM.

The confirmation is under School Life 2. From Mode Select, enter School Life 2 and press Cross on PLAY/LOAD. A capture showed the active compressed title overlay in RAM. Native glyph matching identified the question at decoded offset `0x30`, with a 16-cell question and a seven-cell strip for both choices.

## Result

The School Life 2 confirmation now reads “Return to menu?” with Yes and No. DuckStation verified both paths after loading the patched title overlay from the disc. The builder preserves both string counts, the question terminator, and the choice split. It repacks the compressed record within its decoder bounds and updates its executable catalog signature. Retained disc SHA-256 `69f38cfed9461c589375430a7503bfb903479157f1fce2bc747396e74c1ed7c2`.

The Solo Play build installs “Chapter 1” through “Chapter 7” and “Final Chapter” in the eight title strips. Chapter 1 was verified in DuckStation. The other headings passed offline checks. The builder preserves the archive table, each member extent, the palette and pixels outside the title strips. Scene subtitles and location captions still need translation and are listed in the inventory. Build SHA-256 `51950d30d54d9d2cb3e20b1a856d976cefb41a5495e3bef09da1c7973bbadde9`.
