"""Whole-disc residual audit: compare a patched BIN with the original disc, file by file.

Usage: python tools/audit_disc_v201.py <patched BIN> <original BIN> <out dir>

Writes to <out dir> (keep outside the repo; extracted art is never committed):
  files.csv      every file: size, raw status (same/changed), TIM counts (painted vs original)
  tims.csv       every indexed TIM found, with status painted/original
  sjis.csv       Shift-JIS text runs still present in raw (uncompressed) data of the patched disc
  sheets/*.png   contact sheets of the ORIGINAL (never painted) TIMs, one per file, for visual review
  summary.txt    counts and the files with the most untouched art
"""
import csv, re, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from practice_disc_v30 import Disc, decode
from build_practice_v30 import rgb_image
from inventory_sweep import find_tims

SKIP_EXT = ('.XA', '.STR', '.XDB')
# lead byte 0x81-0x9f / 0xe0-0xef followed by a valid trail byte; kana and kanji rows only
SJIS = re.compile(rb'(?:[\x82][\x9f-\xf1]|[\x83][\x40-\x96]|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}')


def tims_of(disc, name):
    """Return {(stream, offset): tim} for every indexed TIM in raw and LZ-decoded data."""
    rec = disc.record(name)
    found = {}
    blobs = [('raw', rec)]
    try:
        d = decode(rec)[0]
        if d:
            blobs.append(('lz', d))
    except Exception:
        pass
    for kind, data in blobs:
        for t in find_tims(data):
            found[(kind, t['at'])] = t
    return found


def main(new_path, old_path, out):
    out = Path(out); (out / 'sheets').mkdir(parents=True, exist_ok=True)
    new, old = Disc(new_path), Disc(old_path)
    frows, trows, srows = [], [], []
    for name in sorted(new.records):
        lba, size = new.records[name]
        olba, osize = old.records.get(name, (None, None))
        if osize is None:
            frows.append([name, size, 'new', 0, 0, 0]); continue
        if name.upper().endswith(SKIP_EXT):
            frows.append([name, size, 'media', 0, 0, 0]); continue
        a, b = old.record(name), new.record(name)
        raw_same = a == b
        painted = orig = 0
        if size >= 4096:
            try:
                ta, tb = tims_of(old, name), tims_of(new, name)
            except Exception as e:
                ta = tb = {}
            thumbs = []
            for key in sorted(tb, key=lambda k: (k[0], k[1])):
                t = tb[key]
                same = key in ta and ta[key]['pixels'].shape == t['pixels'].shape and (ta[key]['pixels'] == t['pixels']).all()
                status = 'original' if same else 'painted'
                painted += status == 'painted'; orig += status == 'original'
                trows.append([name, key[0], hex(key[1]), t['width'], t['height'], status])
                if same:
                    try:
                        thumbs.append((key, t, rgb_image(t).convert('RGB')))
                    except Exception:
                        pass
            if thumbs:
                W = 1100; x = y = rowh = 0; cells = []
                for key, t, im in thumbs:
                    s = min(1.0, 520 / im.width, 400 / im.height)
                    im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
                    if x + im2.width > W:
                        x = 0; y += rowh + 14; rowh = 0
                    cells.append((x, y + 12, im2, '%s %s %dx%d' % (key[0], hex(key[1]), t['width'], t['height'])))
                    x += im2.width + 8; rowh = max(rowh, im2.height + 12)
                sheet = Image.new('RGB', (W, y + rowh + 14), (40, 40, 40)); dr = ImageDraw.Draw(sheet)
                for cx, cy, im2, lab in cells:
                    sheet.paste(im2, (cx, cy)); dr.text((cx, cy - 11), lab, fill=(255, 255, 0))
                sheet.save(out / 'sheets' / (name.replace('/', '_') + '.png'))
        # Shift-JIS text still present in raw data (not LZ-packed text)
        if name.startswith('DAT1/') or name.startswith('SLPS') or name.upper().endswith(('.BIN', '.EXE')):
            for m in SJIS.finditer(b):
                try:
                    txt = m.group().decode('shift_jis')
                except Exception:
                    continue
                srows.append([name, hex(m.start()), len(txt), txt])
        frows.append([name, size, 'same' if raw_same else 'changed', painted, orig, len(srows)])
        print(name, frows[-1][2], painted, orig, flush=True)
    with (out / 'files.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['file', 'size', 'raw', 'tims_painted', 'tims_original', 'sjis_running_total']); w.writerows(frows)
    with (out / 'tims.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['file', 'stream', 'offset', 'w', 'h', 'status']); w.writerows(trows)
    with (out / 'sjis.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['file', 'offset', 'chars', 'text']); w.writerows(srows)
    n_same = sum(r[2] == 'same' for r in frows); n_ch = sum(r[2] == 'changed' for r in frows)
    top = sorted((r for r in frows if r[4]), key=lambda r: -r[4])[:40]
    with (out / 'summary.txt').open('w', encoding='utf-8') as f:
        f.write('files %d, raw-identical %d, changed %d\n' % (len(frows), n_same, n_ch))
        f.write('TIMs painted %d, original %d, SJIS runs %d\n' % (sum(r[3] for r in frows), sum(r[4] for r in frows), len(srows)))
        f.write('files with most untouched TIMs:\n')
        for r in top:
            f.write('  %-28s %3d original, %3d painted\n' % (r[0], r[4], r[3]))
    print(open(out / 'summary.txt', encoding='utf-8').read())


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
