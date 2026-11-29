"""v162: English Options/Records strings (DAT1/NEWOPT.BIN). The overlay holds a pointer table (file 0xb90..0xcb4 and
repeats) to counted u16 glyph-code strings at 0x36c..0x808. Code = block*256 + row*16 + col over the 12-column MOJI2/MENU
atlas (block 0: digits, Latin, kana; 1: kana/kanji; 2: kanji). 4095 = blank cell. Strings are repacked at the same
start, every u32 equal to an old string address is rewritten, and the result must fit the original string area."""
import json, struct
from pathlib import Path

BASE = 0x800a2000
EXE_BASE = 0x8008f9f0      # the same image embedded in SLPS_021.20 at file offset EXE_OFF
EXE_OFF = 0x801f0
EXE_LEN = 0x1200
START = 0x36c
LATIN = {}
for i, ch in enumerate('1234567890ABCDEFGHIJKLMN'): LATIN[ch] = (i // 12) * 16 + i % 12
for i, ch in enumerate('OPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'):
    j = i + 24; LATIN[ch] = (j // 12) * 16 + j % 12
for i, ch in enumerate('@#%?&()/+*'): LATIN[ch] = 0x52 + i
LATIN.update({'>': 0x60, '<': 0x61, '$': 0x62, '!': 0x63, '_': 0x64, '^': 0x65, '~': 4095, ':': 0x73, '=': 0x72, ',': 0x70})


def encode(s):
    return [LATIN[c] for c in s]


def pointer_addrs(x, base=BASE):
    return sorted({struct.unpack_from('<I', x, o)[0] - base for o in range(0xb90, 0xddc, 4)})


def patch(x, tr, base=BASE):
    """x: bytes whose offset 0 is the overlay image start (NEWOPT.BIN, or the copy at SLPS_021.20 0x801f0, base 0x8008f9f0)."""
    x = bytearray(x)
    offs = pointer_addrs(x, base)
    old = {}
    for off in offs:
        n = struct.unpack_from('<H', x, off)[0]
        old[off] = list(struct.unpack_from('<%dH' % n, x, off + 2))
    end = 0xb90   # the pointer table starts here; strings fill 0x36c..0xb90
    new_pos, blob, pos = {}, bytearray(), START
    for off in offs:
        key = '%x' % off
        codes = encode(tr[key]) if key in tr else old[off]
        rec = struct.pack('<H', len(codes)) + struct.pack('<%dH' % len(codes), *codes)
        rec += b'\0' * (-len(rec) % 4)
        new_pos[off] = pos
        blob += rec; pos += len(rec)
    if START + len(blob) > end:
        raise ValueError('string area overflow: need %d have %d' % (len(blob), end - START))
    x[START:end] = bytes(blob) + b'\0' * (end - START - len(blob))
    remap = {base + o: base + n for o, n in new_pos.items()}
    changed = 0
    for p in range(0, len(x) - 3, 4):
        if p >= START and p < end: continue
        v = struct.unpack_from('<I', x, p)[0]
        if v in remap and remap[v] != v:
            struct.pack_into('<I', x, p, remap[v]); changed += 1
    return bytes(x), dict(strings=len(offs), used=len(blob), capacity=end - START, pointers_rewritten=changed)


if __name__ == '__main__':
    import sys
    x = open(sys.argv[1], 'rb').read()
    tr = json.load(open(Path(__file__).parent.parent / 'translations' / 'options_en.json', encoding='utf-8'))
    y, info = patch(x, tr)
    print(info, len(x) == len(y))
