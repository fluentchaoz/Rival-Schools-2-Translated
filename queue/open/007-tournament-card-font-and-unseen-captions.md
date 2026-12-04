# 007 TOURNAMENT label crushed font; unseen name captions

**Needs:** emulator
**Claimed by:** -
**Seen in:** Mode Select, Solo Play character selection, and Tournament setup
**Source:** `DAT2/MENU.BIZ` TIM 0x22800; `DAT2/SELPn.BIZ` TIM 0x17800

## Problem
Determine whether a playable selection uses the AKIRA 2 atlas cell. Tournament setup has a Japanese title, an extra Japanese glyph in PLAYER SELECT and mixed-language Back text.

## Result

The Mode Select row and cyan card tab now use the larger TOURNAMENT label. DuckStation checked both row states, the tab, and entry into Tournament setup. The build repacks one menu record with two changed decoded rectangles and preserves its loader signature. DAIGO and HAYATO rendered in English in Solo Play. After purchasing the four Bonus Store costumes on an isolated save, pressing Start in Solo Play displayed HINATA 2, NATSU 2, TIFFANY 2 and KYOKO 2 without clipping. Start on masked Akira kept the portrait and AKIRA caption.

The follow-on roster build places RAN and NAGARE in the second name page at (928,96) and (880,96). DuckStation verified both in Solo Play. AKIRA 2 is at (608,64) and passed offline readback in all five atlases. Each change occupies one 48×16 cell.

v191 (2026-12-04): Tournament and League headers are English and the PLAYER SELECT gap is clean (seen in game). Still Japanese on these screens: `SELECTボタン = BACK`, League `何組参加しますか`, the League table 勝/敗. They are glyph-pair strings in `DAT1/PLSEL3.BIN` / `PLSEL4.BIN` (see the handoff).
