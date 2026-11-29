"""v162: English Options/Records strings (DAT1/NEWOPT.BIN string table), built on exact v161 (queue 014)."""
import argparse, json, shutil, os
from pathlib import Path
from practice_disc_v30 import Disc, decode, compress, file_sha, sha, regenerate
from native_resource_catalog import audit_catalog, require_catalog
from build_practice_v30 import tim, replace_pixels
import json
import options_v162 as O

MASTER = os.environ.get('JG2_MASTER', '')  # SHA-256 of the exact v151 play BIN
VERSION = os.environ.get('JG2_VERSION', '162')


def run(a):
    if a.master.stat().st_size != 663216960 or file_sha(a.master) != MASTER:
        raise ValueError('Expected exact v151 BIN (set JG2_MASTER to its SHA-256)')
    if a.output.exists():
        raise ValueError('Choose new output folder')
    source = Disc(a.master)
    require_catalog(source)
    a.output.mkdir(parents=True)
    replacements = {}
    reports = []
    orig = Disc(a.original)
    name = 'DAT1/NEWOPT.BIN'
    stored = source.record(name)
    # earlier builds already changed 31 bytes of this record (NO FILE etc.), so it is patched on top of the master as is
    tr = json.load(open(Path(__file__).parent.parent / 'translations' / 'options_en.json', encoding='utf-8'))
    new, info = O.patch(stored, tr)
    if len(new) != len(stored) or new[:4] != stored[:4]:
        raise ValueError('size/signature changed')
    replacements[name] = new
    exe_src = source.record('SLPS_021.20')
    win = exe_src[O.EXE_OFF:O.EXE_OFF + O.EXE_LEN]
    if win[0x36c:0xb90] != stored[0x36c:0xb90]:
        raise ValueError('exe copy of the option strings differs from NEWOPT.BIN')
    new_win, info_exe = O.patch(win, tr, O.EXE_BASE)
    exe_new = bytearray(exe_src)
    exe_new[O.EXE_OFF:O.EXE_OFF + O.EXE_LEN] = new_win
    replacements['SLPS_021.20'] = bytes(exe_new)
    reports.append(dict(path='SLPS_021.20', patch=info_exe, input_sha256=sha(exe_src), output_sha256=sha(bytes(exe_new))))
    print('SLPS_021.20', info_exe, flush=True)
    reports.append(dict(path=name, patch=info, input_sha256=sha(stored), output_sha256=sha(new)))
    print(name, info, flush=True)
    bindings = audit_catalog(source, replacements)['mismatches']
    exe = bytearray(replacements['SLPS_021.20'])
    for row in bindings:
        if row['path'] not in replacements:
            raise ValueError('unexpected loader mismatch')
        p = row['signature_offset']
        exe[p:p + 4] = replacements[row['path']][:4]
    if bindings:
        replacements['SLPS_021.20'] = bytes(exe)
    require_catalog(source, replacements)
    target = a.output / f'justice-gakuen2-v{VERSION}.bin'
    shutil.copyfile(a.master, target)
    changed = {}
    with target.open('r+b') as f:
        for rec, new in replacements.items():
            lba, size = source.records[rec]
            if len(new) != size:
                raise ValueError('ISO extent changed')
            for off in range(0, size, 2048):
                sector = lba + off // 2048
                f.seek(sector * 2352)
                raw = f.read(2352)
                s = bytearray(raw)
                part = new[off:off + 2048]
                s[24:24 + len(part)] = part
                if s != raw:
                    if regenerate(raw) != raw:
                        raise ValueError('source sector checksum')
                    s = regenerate(s)
                    f.seek(sector * 2352)
                    f.write(s)
                    changed[sector] = s
    verify = Disc(target)
    for rec in source.records:
        if verify.record(rec) != replacements.get(rec, source.record(rec)):
            raise ValueError('record readback ' + rec)
    actual = []
    with a.master.open('rb') as left, target.open('rb') as right:
        lba = 0
        while True:
            x = left.read(2352 * 1024)
            y = right.read(2352 * 1024)
            if len(x) != len(y):
                raise ValueError('disc size changed')
            if not x:
                break
            for i in range(0, len(x), 2352):
                if x[i:i + 2352] != y[i:i + 2352]:
                    n = lba + i // 2352
                    actual.append(n)
                    if n not in changed or regenerate(y[i:i + 2352]) != y[i:i + 2352]:
                        raise ValueError('sector ownership/checksum')
            lba += len(x) // 2352
    if actual != sorted(changed):
        raise ValueError('sector accounting')
    cat = require_catalog(verify)
    if file_sha(a.master) != MASTER:
        raise ValueError('input modified')
    target.with_suffix('.cue').write_bytes(f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode())
    report = dict(kind=f'Fight HUD announcer art v{VERSION}', master_sha256=MASTER, output_sha256=file_sha(target),
                  disc_bytes=target.stat().st_size, records=reports, catalog_rebindings=bindings, catalog_audit=cat,
                  changed_sector_count=len(changed), untargeted_records_preserved=len(source.records) - len(replacements),
                  checksums_and_sector_ownership_passed=True, native_gameplay='pending')
    (a.output / f'hud-v{VERSION}-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'V{VERSION} COMPLETE', report['output_sha256'], 'changed sectors', len(changed), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('master', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--accelerator', required=False)
    p.add_argument('--original', type=Path, required=True, help='original disc BIN: styles are learnt from its unedited sprites')
    run(p.parse_args())
