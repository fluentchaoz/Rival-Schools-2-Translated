"""Rebuild the ending text atlases for the native panel scripts."""

import argparse
import json
import os
from pathlib import Path
import struct

from build_endings_v158 import PAGE_CEILING
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from ending_layout_v167 import (
    BASE, ending_entries, paint_panels, read_panels, save_preview, set_contiguous_pitch,
)
from endings_v156 import ED_TIM, TEXT_TIM
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha
from surgical_lz_v143 import surgical_patch


MASTERS = {
    'v167': '18d2e085e13e47755e2bd8b3a9e1ad1979b3814755fc20bc64acb3a4f1c35a31',
    'v168': 'c20b89ca22c987fcb61e0b98fe116e3ea4d368c05403f17894ee666224e2ef14',
}
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'ending_panels_en.json'
ALIASES = {
    'EDB17': 'EDB11', 'EDB20': 'EDB01', 'EDB21': 'EDB04', 'EDB22': 'EDB07',
    'EDB23': 'EDB10', 'EDB24': 'EDB10', 'EDB25': 'EDB13',
}
PILOT = ('ED02', 'EDB02')


def build(master, output, original, full=False):
    version, master_version = ('v168', 'v167') if full else ('v167', 'v166')
    expected_sha = MASTERS[version]
    if os.environ.get('JG2_MASTER', expected_sha).lower() != expected_sha:
        raise ValueError(f'JG2_MASTER must identify {master_version}')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != expected_sha:
        raise ValueError(f'Expected the exact {master_version} BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    reference = Disc(original)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    dialogue = {f'ED{n:02}' for n in [*range(1, 17), *range(18, 25)]}
    epilogues = {f'EDB{n:02}' for n in [*range(1, 15), 18]}
    if full and set(copy) != dialogue | epilogues:
        raise ValueError('English copy does not match the complete native ending set')
    assets = sorted(set(copy) | set(ALIASES)) if full else PILOT
    replacements = {}
    profiles = {}
    overlays = {}
    script_edits = {}
    previews = {}
    for name in assets:
        primary = ALIASES.get(name, name)
        panels = copy[primary]
        path = f'DAT2/{name}.BIZ'
        epilogue = name.startswith('EDB')
        overlay_path = 'DAT1/END00.BIN' if epilogue else f'DAT1/END{name[2:]}.BIN'
        overlay = reference.record(overlay_path)
        if epilogue:
            slot = int(name[3:]) if name == 'EDB17' else int(primary[3:])
            address, = struct.unpack_from('<I', overlay, 0x54 + slot * 4)
            primary_address, = struct.unpack_from('<I', overlay, 0x54 + int(primary[3:]) * 4)
            if address != primary_address:
                raise ValueError(f'Epilogue alias uses a different native script for {name}')
            entries = [address - BASE]
        else:
            entries = ending_entries(overlay)
        stored = reference.record(path)
        current = source.record(path)
        if len(stored) != len(current) or stored[:4] != current[:4]:
            raise ValueError(f'Original record does not match the master extent for {path}')
        decoded, profile = decode(stored)
        try:
            patched, patched_overlay, preview, palette, font_size = paint_panels(
                decoded, TEXT_TIM if epilogue else ED_TIM, overlay, entries, panels,
            )
            stream, _ = surgical_patch(stored, patched, equalize_size=True)
        except ValueError as error:
            raise ValueError(f'{name}: {error}') from error
        if len(stream) != profile['stream_bytes'] or stream[:4] != stored[:4]:
            raise ValueError(f'Ending stream extent or signature changed for {path}')
        encoded = stream + stored[len(stream):]
        readback, rebuilt = decode(encoded)
        limits = {key: profile[key] for key in ('max_match', 'max_block')}
        limits['max_page'] = max(profile['max_page'], PAGE_CEILING)
        exceeded = {key: (limit, rebuilt[key]) for key, limit in limits.items()
                    if rebuilt[key] > limit}
        if readback != patched or exceeded:
            raise ValueError(f'Ending stream readback or decoder limits failed for {path}: {exceeded}')
        merged = overlays.setdefault(overlay_path, bytearray(overlay))
        for start in entries:
            _, end = read_panels(overlay, start)
            edited = bytes(patched_overlay[start:end])
            key = overlay_path, start, end
            if script_edits.setdefault(key, edited) != edited:
                raise ValueError(f'Conflicting edit to shared ending script for {name}')
            if full and name in PILOT and source.record(overlay_path)[start:end] != edited:
                raise ValueError(f'Pilot script changed for {name}')
            merged[start:end] = edited
        if full and name in PILOT and encoded != current:
            raise ValueError(f'Pilot texture changed for {name}')
        replacements[path] = encoded
        profiles[name] = {'font_size': font_size, 'panels': len(panels), 'compression': rebuilt}
        if primary != name:
            profiles[name]['shares_copy_with'] = primary
        previews[name] = (preview, palette)
        print(f'{name} verified offline, {len(panels)} panels at {font_size}px', flush=True)

    for path, overlay in overlays.items():
        set_contiguous_pitch(overlay)
        replacements[path] = bytes(overlay)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    for name, (preview, palette) in previews.items():
        save_preview(preview, palette, output / f'{name}-preview.png')
    target = output / f'justice-gakuen2-{version}.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != expected_sha:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {'master_sha256': expected_sha, 'output_sha256': file_sha(target), 'pages': profiles,
              'catalog_entries': catalog['bound_entries'], 'changed_sectors': changed,
              'native_gameplay': 'pending'}
    (output / 'ending-layout-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{version} {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--all', dest='full', action='store_true', help='Build v168 with every ending')
    args = parser.parse_args()
    build(args.master, args.output, args.original, args.full)
