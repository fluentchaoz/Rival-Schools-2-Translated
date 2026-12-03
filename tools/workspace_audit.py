"""Read-only audit of the project workspace (disc images, screenshots, QA folders).

It classifies large files and image captures as KEEP, SCRATCH or UNCLASSIFIED using the
conventions in docs/FILE_MANAGEMENT.md, flags duplicate disc images, and checks whether the
repo's docs and queue mention a folder. It never deletes or moves anything: deletion is a
separate step that needs the user's yes.

    python tools/workspace_audit.py --root C:/Users/Fluent/JG2-Project --root C:/Users/Fluent/Documents/Codex
    python tools/workspace_audit.py --root ... --hash      # also find byte-identical disc images (slow)
"""

import argparse
import hashlib
import os
from pathlib import Path

KEEP_NAMES = {'1-keep', 'keep'}
SCRATCH_NAMES = {'2-can-delete', 'scratch'}
SKIP_DIRS = {'.git', 'node_modules', '.pnpm-store', '__pycache__', 'venv', '.venv', 'resources'}  # resources = emulator's own files
DISC_EXTS = {'.bin', '.img', '.iso'}
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif'}
DOC_EXTS = {'.md', '.json', '.txt'}  # code mentions of output names do not make a file evidence


def read_keep_list(roots):
    """Paths named in a KEEP-LIST.txt at any workspace root (one per line, # comments)."""
    entries = []
    for root in roots:
        listing = Path(root) / 'KEEP-LIST.txt'
        if listing.is_file():
            for line in listing.read_text(encoding='utf-8').splitlines():
                line = line.split('#', 1)[0].strip()
                if line:
                    entries.append(os.path.normcase(os.path.normpath(
                        line if os.path.isabs(line) else str(Path(root) / line))))
    return entries


def classify(path, keep_entries=()):
    """Return 'KEEP', 'SCRATCH' or 'UNCLASSIFIED' for a path."""
    norm = os.path.normcase(os.path.normpath(str(path)))
    for entry in keep_entries:
        if norm == entry or norm.startswith(entry + os.sep):
            return 'KEEP'
    parts = {part.lower() for part in Path(path).parts}
    if parts & KEEP_NAMES:
        return 'KEEP'
    if parts & SCRATCH_NAMES:
        return 'SCRATCH'
    return 'UNCLASSIFIED'


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        while block := handle.read(8 << 20):
            digest.update(block)
    return digest.hexdigest()


def scan(roots, min_mb, repo):
    repo = os.path.normcase(os.path.abspath(repo)) if repo else None
    for root in roots:
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.lower().startswith('duckstation')]
            if repo and os.path.normcase(os.path.abspath(folder)).startswith(repo):
                dirs[:] = []
                continue
            for name in names:
                path = Path(folder) / name
                ext = path.suffix.lower()
                try:
                    size = path.stat().st_size
                except OSError:
                    continue
                if (ext in DISC_EXTS and size >= min_mb << 20) or ext in IMAGE_EXTS:
                    yield path, size


def doc_text(repo):
    chunks = []
    for folder, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != 'archive']
        for name in names:
            if Path(name).suffix.lower() in DOC_EXTS:
                try:
                    chunks.append(Path(folder, name).read_text(encoding='utf-8', errors='ignore'))
                except OSError:
                    pass
    return '\n'.join(chunks).replace('\\', '/').lower()


def referenced(path, docs):
    """True when the repo docs mention the file's folder name or file name."""
    path = Path(path)
    folder = path.parent.name
    tokens = [path.name] if path.suffix.lower() in IMAGE_EXTS else [folder, path.name]
    return any(len(t) >= 12 and t.lower() in docs for t in tokens)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', action='append', required=True, help='workspace folder to scan (repeatable)')
    parser.add_argument('--repo', default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument('--min-mb', type=int, default=50, help='smallest disc image to list')
    parser.add_argument('--hash', action='store_true', help='SHA-256 disc images to find duplicates')
    args = parser.parse_args(argv)

    keep_entries = read_keep_list(args.root)
    docs = doc_text(args.repo)
    items = [(p, s, classify(p, keep_entries)) for p, s in scan(args.root, args.min_mb, args.repo)]
    discs = [(p, s, c) for p, s, c in items if p.suffix.lower() in DISC_EXTS]
    shots = [(p, s, c) for p, s, c in items if p.suffix.lower() in IMAGE_EXTS]

    hashes = {}
    if args.hash:
        hashes = {p: sha256(p) for p, _, _ in discs}
    kept_hashes = {hashes[p] for p, _, c in discs if c == 'KEEP'} if args.hash else set()

    def gb(total):
        return f'{total / 2**30:.1f} GB'

    print('== Disc images ==')
    verdicts = {'safe': [], 'ask': [], 'protected': []}
    for path, size, cls in sorted(discs, key=lambda x: str(x[0]).lower()):
        used = referenced(path, docs)
        duplicate = args.hash and cls != 'KEEP' and hashes[path] in kept_hashes
        if cls == 'KEEP':
            verdict = 'protected'
        elif cls == 'SCRATCH' or (duplicate and not used):
            verdict = 'safe'
        elif used:
            verdict = 'protected'
        else:
            verdict = 'ask'
        verdicts[verdict].append(size)
        note = ' (identical to a KEEP image)' if duplicate else ''
        note += ' (named in repo docs)' if used and cls != 'KEEP' else ''
        print(f'{verdict:9} {cls:12} {size >> 20:6} MB  {path}{note}')
    print(f"\nprotected {gb(sum(verdicts['protected']))} | safe to delete {gb(sum(verdicts['safe']))} "
          f"| needs the user's OK {gb(sum(verdicts['ask']))}")

    print('\n== Screenshots and images ==')
    totals = {}
    for path, size, cls in shots:
        totals.setdefault(cls, [0, 0])
        totals[cls][0] += 1
        totals[cls][1] += size
    for cls, (count, size) in sorted(totals.items()):
        print(f'{cls:12} {count:6} files  {gb(size)}')
    loose = [(p, s) for p, s, c in shots if c == 'UNCLASSIFIED' and referenced(p, docs)]
    if loose:
        print('\nNamed in repo docs but not under a KEEP folder (move to screenshots/KEEP and fix the path):')
        for path, _ in sorted(loose, key=lambda x: str(x[0]).lower())[:25]:
            print(f'  {path}')
    print('\nNothing was deleted or moved. See docs/FILE_MANAGEMENT.md for the deletion protocol.')


if __name__ == '__main__':
    main()
