"""Re-encode every stream that contains a distance-0 match (see check_lz_v205.py), keeping the decoded bytes.

surgical_lz_v143 used to write zero runs as a distance-0 match, which the game turns into garbage. Each bad stream is
rebuilt from the pristine original stream with the fixed patcher (or, if that does not fit its slot, the page-aware
encoder). Decoded content is byte-identical to the input build. Runs on the exact v204 BIN.

Usage: python tools/repair_lz_v205.py <v204 BIN> <original BIN> <new output dir> --master-sha SHA
"""

import argparse
import json
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from check_lz_v205 import members, scan, zero_fills
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch


def reencode(pristine, data, slot):
    """A stream of exactly `slot` bytes that decodes to `data`, with no distance-0 match."""
    errors = []
    for method in ('surgical', 'encoder', 'encoder-previous-page'):
        try:
            if method == 'surgical':
                stream, _ = surgical_patch(pristine, data, equalize_size=True)
            else:
                stream, _ = compress(data, pristine, allow_previous_page=method != 'encoder')
                stream = stream.rstrip(b'\0') + bytes(8)
            stream = stream + bytes(max(0, slot - len(stream)))
            while len(stream) > slot and stream[-1] == 0:
                stream = stream[:-1]
            if len(stream) != slot or decode(stream)[0] != data or zero_fills(stream) != 0:
                raise ValueError('does not fit its slot cleanly')
            return stream, method
        except (ValueError, IndexError) as error:
            errors.append(f'{method}: {error}')
    raise ValueError('; '.join(errors))


def build(master, original, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source, pristine = Disc(master), Disc(original)
    bad, _ = scan(source, pristine)
    wanted = {}
    for name, label, _count in bad:
        wanted.setdefault(name, set()).add(label)
    replacements, methods, failed = {}, {}, []
    for name, labels in wanted.items():
        record = source.record(name)
        base = dict(members(pristine.record(name)))
        rebuilt = bytearray(record)
        offset = 0
        for label, stream in members(record):
            start = record.find(stream, offset) if label else 0
            offset = start + len(stream)
            if label not in labels:
                continue
            data = decode(stream)[0]
            try:
                new, method = reencode(base[label], data, len(stream))
            except ValueError as error:
                failed.append(f'{name}{label}: {error}')
                continue
            rebuilt[start:start + len(stream)] = new
            methods[method] = methods.get(method, 0) + 1
        replacements[name] = bytes(rebuilt)
        print(name, 'done', flush=True)
    print('methods:', methods)
    if failed:
        print('\n'.join(failed))
        raise ValueError(f'{len(failed)} stream(s) could not be rebuilt; no disc written')
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-lz-repair.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'files': sorted(wanted),
              'methods': methods, 'changed_sectors': changed}
    (output / 'lz-repair-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.original, args.output, args.master_sha)
