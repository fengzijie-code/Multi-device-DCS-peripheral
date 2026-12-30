"""Batch-enable DCS mission failures by editing the .miz mission Lua table.

The mission file inside a .miz has a top-level ["failures"] table whose keys are
real failure IDs for the player aircraft, e.g.:

    ["failures"] =
    {
        ["ENGINE_FAILURE_COMBUSTOR"] =
        {
            ["hh"] = 0,
            ["prob"] = 100,
            ["enable"] = false,
            ["mmint"] = 1,
            ["id"] = "ENGINE_FAILURE_COMBUSTOR",
            ["mm"] = 0,
        }, -- end of ["ENGINE_FAILURE_COMBUSTOR"]
    }, -- end of ["failures"]

This script rewrites enable/hh/mm/mmint/prob for selected IDs and repacks the
.miz while leaving every other archive member byte-for-byte identical.

Note: DCS only applies these failures to Player (single-player) aircraft, not to
Client slots in multiplayer.
"""

import argparse
import os
import random
import re
import sys
import zipfile

DEFAULT_MIZ = r"C:\Users\lenovo\Saved Games\DCS\Missions\特情模拟.miz"

BLOCK_START = '["failures"] ='
BLOCK_END = '}, -- end of ["failures"]'
ENTRY_RE = re.compile(
    r'(\t\t\["([^"]+)"\] = \s*\n\t\t\{)(.*?)(\t\t\}, -- end of \["\2"\])',
    re.DOTALL,
)


def set_field(body, key, value):
    """Replace ["key"] = <scalar> inside one failure entry body."""
    pattern = r'(\["' + re.escape(key) + r'"\]\s*=\s*)([^,\n]+)'
    new_body, count = re.subn(pattern, lambda m: m.group(1) + value, body, count=1)
    if count != 1:
        raise ValueError('missing field: ' + key)
    return new_body


def read_mission(miz_path):
    with zipfile.ZipFile(miz_path, 'r') as zf:
        infos = zf.infolist()
        data = {info.filename: zf.read(info.filename) for info in infos}
    if 'mission' not in data:
        raise ValueError('not a DCS mission archive (no "mission" entry)')
    return infos, data


def find_block(text):
    start = text.find(BLOCK_START)
    if start < 0:
        raise ValueError('no failures table found')
    end = text.find(BLOCK_END, start)
    if end < 0:
        raise ValueError('unterminated failures table')
    end += len(BLOCK_END)
    return start, end


def extract_ids(text):
    start, end = find_block(text)
    return [m.group(2) for m in ENTRY_RE.finditer(text[start:end])]


def rewrite(text, selected, mode, clear_first):
    start, end = find_block(text)
    block = text[start:end]
    chosen = set(selected)
    hits = set()

    def patch(match):
        head, fid, body, tail = match.groups()
        hits.add(fid)
        enable = fid in chosen
        if not enable and not clear_first:
            return match.group(0)
        new_body = body
        if enable:
            new_body = set_field(new_body, 'enable', 'true')
            if mode == 'instant':
                new_body = set_field(new_body, 'hh', '0')
                new_body = set_field(new_body, 'mm', '0')
                new_body = set_field(new_body, 'mmint', '1')
                new_body = set_field(new_body, 'prob', '100')
        else:
            new_body = set_field(new_body, 'enable', 'false')
        return head + new_body + tail

    new_block = ENTRY_RE.sub(patch, block)
    missing = chosen - hits
    if missing:
        raise ValueError('unknown failure IDs: ' + ', '.join(sorted(missing)))
    return text[:start] + new_block + text[end:]


def write_mission(out_path, infos, data, new_mission_text):
    tmp_path = out_path + '.tmp'
    with zipfile.ZipFile(tmp_path, 'w') as zf:
        for info in infos:
            payload = new_mission_text.encode('utf-8') if info.filename == 'mission' else data[info.filename]
            new_info = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            zf.writestr(new_info, payload)
    os.replace(tmp_path, out_path)


def main():
    ap = argparse.ArgumentParser(description='Batch-add failures to a DCS .miz mission')
    ap.add_argument('--miz', default=DEFAULT_MIZ, help='source .miz path')
    ap.add_argument('--out', help='output .miz path (default: <source>_随机故障<N>项.miz)')
    ap.add_argument('-n', '--count', type=int, default=20, help='number of failures to pick randomly')
    ap.add_argument('--seed', default='20261231', help='RNG seed, or "random" for non-reproducible')
    ap.add_argument('--mode', choices=['instant', 'enable-only'], default='instant',
                    help='instant: hh=0 mm=0 mmint=1 prob=100; enable-only: keep existing timings')
    ap.add_argument('--prefix', help='comma-separated ID prefixes to restrict the pool, e.g. FCS,EMMC')
    ap.add_argument('--exclude', help='comma-separated substrings to exclude from the pool')
    ap.add_argument('--ids', help='comma-separated explicit failure IDs (overrides -n / random)')
    ap.add_argument('--clear-first', action='store_true', default=True,
                    help='disable all existing failures before applying selection')
    ap.add_argument('--list', action='store_true', help='list all failure IDs in the mission and exit')
    ap.add_argument('--dry-run', action='store_true', help='print selection without writing')
    args = ap.parse_args()

    infos, data = read_mission(args.miz)
    text = data['mission'].decode('utf-8')
    all_ids = extract_ids(text)

    if args.list:
        print('total failures: %d' % len(all_ids))
        for fid in all_ids:
            print('  ' + fid)
        return 0

    if args.ids:
        selected = [x.strip() for x in args.ids.split(',') if x.strip()]
        unknown = set(selected) - set(all_ids)
        if unknown:
            raise ValueError('unknown failure IDs: ' + ', '.join(sorted(unknown)))
    else:
        pool = all_ids
        if args.prefix:
            prefixes = tuple(p.strip().upper() for p in args.prefix.split(',') if p.strip())
            pool = [i for i in pool if i.upper().startswith(prefixes)]
        if args.exclude:
            excludes = [e.strip().upper() for e in args.exclude.split(',') if e.strip()]
            pool = [i for i in pool if not any(e in i.upper() for e in excludes)]
        if args.count < 0 or args.count > len(pool):
            raise ValueError('count must be between 0 and %d (pool size)' % len(pool))
        seed = None if args.seed.lower() == 'random' else args.seed
        rng = random.Random(seed)
        selected = rng.sample(pool, args.count)

    print('source: %s' % args.miz)
    print('total IDs: %d, selected: %d, mode: %s' % (len(all_ids), len(selected), args.mode))
    for fid in selected:
        print('  + ' + fid)

    if args.dry_run:
        return 0

    out = args.out
    if not out:
        base, ext = os.path.splitext(args.miz)
        out = '%s_随机故障%d项%s' % (base, len(selected), ext)
    if os.path.abspath(out) == os.path.abspath(args.miz):
        raise ValueError('refusing to overwrite source in place; pass --out explicitly')

    new_text = rewrite(text, selected, args.mode, args.clear_first)
    write_mission(out, infos, data, new_text)
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
