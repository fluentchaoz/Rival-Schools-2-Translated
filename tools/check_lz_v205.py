"""Find LZ streams the game would misread: a match with distance 0 ("zero fill").

surgical_lz_v143 emits it and practice_disc_v30.decode accepts it, but no original stream uses it and the game writes
garbage instead of zeros (seen in VRAM on the first v204 build). Scans every file that differs from the original disc,
both single streams and `u32 offset, u32 size` archives.

Usage: python tools/check_lz_v205.py <patched BIN> <original BIN>
"""

import struct
import sys
from pathlib import Path

from practice_disc_v30 import Disc, decode
from surgical_lz_v143 import parse

LZ_SUFFIXES = ('.BIZ', '.TZZ', '.BZZ', '.TIZ')


def members(data):
    """[(label, stream)] for an offset/size table archive, else the whole file as one stream."""
    out, i, last = [], 0, 0x800
    while i < 0x800 // 8 and len(data) > 0x800:
        start, size = struct.unpack_from('<II', data, i * 8)
        if not size:
            break
        if start < last or start % 0x800 or start + size > len(data):
            return [('', data)]
        out.append((f'[{i}]', data[start:start + size]))
        last, i = start + size, i + 1
    return out or [('', data)]


def zero_fills(stream):
    """Number of distance-0 matches, or None if `stream` is not a readable LZ stream."""
    try:
        decode(stream)
        tokens, _ = parse(stream)
    except (ValueError, struct.error, IndexError):
        return None
    return sum(1 for t in tokens if t[0] == 'M' and t[1] == 0)


def scan(new, old):
    bad, unread = [], []
    for name in new.records:
        if not name.upper().endswith(LZ_SUFFIXES) or name not in old.records:
            continue
        data, original = new.record(name), old.record(name)
        if data == original:
            continue
        before = dict(members(original))
        for label, stream in members(data):
            if stream == before.get(label):
                continue
            count = zero_fills(stream)
            if count is None:
                unread.append(name + label)
            elif count:
                bad.append((name, label, count))
    return bad, unread


if __name__ == '__main__':
    bad, unread = scan(Disc(Path(sys.argv[1])), Disc(Path(sys.argv[2])))
    files = {}
    for name, label, count in bad:
        files.setdefault(name, []).append((label, count))
    for name, items in files.items():
        print(f'{name}: {len(items)} stream(s), {sum(c for _, c in items)} distance-0 matches',
              ' '.join(label for label, _ in items[:40]))
    print(f'{len(bad)} bad streams in {len(files)} files; unreadable: {len(unread)} {unread[:12]}')
