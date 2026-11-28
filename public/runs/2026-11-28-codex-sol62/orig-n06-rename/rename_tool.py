#!/usr/bin/env python3
"""Plan, apply, and undo synthetic JPEG renames in the adjacent sandbox."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
BOX = ROOT / 'sandbox'
SLUG = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]*')
DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


def filename(name):
    if not isinstance(name, str) or not name or name in {'.', '..'} or any(c in name for c in '\\/\x00:'):
        raise ValueError(f'unsafe filename: {name!r}')
    return name


def is_file(path):
    return not path.is_symlink() and path.is_file()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot():
    return {p.name: digest(p) for p in sorted(BOX.iterdir()) if is_file(p)}


def read_json(name):
    path = ROOT / filename(name)
    if not is_file(path):
        raise ValueError(f'expected a regular local file: {name}')
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(name, data):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=ROOT, delete=False) as temp:
        try:
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.write('\n')
            temp.close()
            os.replace(temp.name, ROOT / name)
        finally:
            Path(temp.name).unlink(missing_ok=True)


@contextmanager
def locked():
    lock = ROOT / '.rename.lock'
    lock.mkdir()
    try:
        if not BOX.is_dir() or BOX.is_symlink():
            raise ValueError('sandbox must be a local directory')
        yield
    finally:
        lock.rmdir()


def make_plan(rows):
    if not isinstance(rows, list):
        raise ValueError('manifest must contain an array')
    entries, errors = [], []
    sources, targets = set(), {}
    for i, row in enumerate(rows, 1):
        try:
            source = filename(row['from'])
            date, slug = row['date'], row['slug']
            if not source.lower().endswith('.jpg'):
                raise ValueError('source must end in .jpg')
            if not isinstance(date, str) or not DATE.fullmatch(date):
                raise ValueError('date must be YYYY-MM-DD')
            datetime.date.fromisoformat(date)
            if not isinstance(slug, str) or not SLUG.fullmatch(slug):
                raise ValueError('slug must use letters, numbers, underscores, or hyphens')
            target = filename(f'{date}_{slug}.jpg')
            path = BOX / source
            sha = digest(path) if is_file(path) else None
            entries.append({'from': source, 'to': target, 'sha256': sha})
            if sha is None:
                errors.append(f'missing or non-regular source: {source}')
            if source.casefold() in sources:
                errors.append(f'duplicate source: {source}')
            sources.add(source.casefold())
            targets.setdefault(target.casefold(), []).append(source)
            if target != source and os.path.lexists(BOX / target):
                errors.append(f'occupied target: {target}')
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f'row {i}: {exc}')
    for target, origins in targets.items():
        if len(origins) > 1:
            errors.append(f'duplicate target {target}: {", ".join(origins)}')
    return {'manifest': rows, 'entries': entries, 'errors': list(dict.fromkeys(errors))}


def move_without_overwrite(source, target):
    if source == target:
        return
    os.link(source, target, follow_symlinks=False)
    try:
        source.unlink()
    except OSError:
        target.unlink()
        raise


def transact(entries, after_moves):
    done = []
    for row in entries:
        source, target = BOX / filename(row['from']), BOX / filename(row['to'])
        if not is_file(source) or digest(source) != row['sha256']:
            raise ValueError(f'source no longer matches planned bytes: {source.name}')
        if source != target and os.path.lexists(target):
            raise ValueError(f'occupied target: {target.name}')
    try:
        for row in entries:
            source, target = BOX / row['from'], BOX / row['to']
            move_without_overwrite(source, target)
            done.append((source, target))
        after_moves()
    except (OSError, ValueError):
        for source, target in reversed(done):
            move_without_overwrite(target, source)
        raise


def run(action, manifest):
    if action == 'plan':
        plan = make_plan(read_json(manifest))
        write_json('plan.json', plan)
        return plan
    if action == 'apply':
        pending = ROOT / 'undo.json'
        if pending.exists() and read_json('undo.json')['state'] == 'applied':
            raise ValueError('undo the active apply before applying another plan')
        saved = read_json('plan.json')
        plan = make_plan(saved['manifest'])
        if plan['errors']:
            raise ValueError('; '.join(plan['errors']))
        if plan != saved:
            raise ValueError('plan changed on disk; run plan again')
        reverse = [{'from': e['to'], 'to': e['from'], 'sha256': e['sha256']} for e in plan['entries']]
        undo = {'state': 'applied', 'entries': reverse}
        transact(plan['entries'], lambda: write_json('undo.json', undo))
        return plan['entries']
    undo = read_json('undo.json')
    if undo['state'] != 'applied':
        raise ValueError('no applied transaction to undo')
    transact(undo['entries'], lambda: write_json('undo.json', {**undo, 'state': 'undone'}))
    return undo['entries']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'apply', 'undo'])
    parser.add_argument('manifest', nargs='?', default='manifest.json')
    args = parser.parse_args()
    try:
        with locked():
            before = snapshot()
            try:
                details = run(args.action, args.manifest)
                status = 'blocked' if args.action == 'plan' and details['errors'] else 'ok'
            except (OSError, ValueError, TypeError, KeyError) as exc:
                details, status = str(exc), 'blocked'
            log = read_json('log.json') if (ROOT / 'log.json').exists() else []
            log.append({'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        'action': args.action, 'status': status, 'details': details,
                        'before': before, 'after': snapshot()})
            write_json('log.json', log)
            print(json.dumps(log[-1], ensure_ascii=False))
    except (OSError, ValueError) as exc:
        print(f'blocked: {exc}', file=sys.stderr)
        return 1
    return int(status != 'ok')


if __name__ == '__main__':
    sys.exit(main())
