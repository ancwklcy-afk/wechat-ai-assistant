"""Export/restore the configuration preset without account credentials."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wechat_panel.config_bundle import export_bundle, restore_bundle, validate, write_bundle


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['export', 'check', 'restore'])
    p.add_argument('--bundle', type=Path, default=ROOT / 'presets/workspace')
    p.add_argument('--data-dir', type=Path, default=ROOT / '.panel-data')
    p.add_argument('--offline', action='store_true', help='Confirm the target panel has been stopped before restore')
    args = p.parse_args()
    if args.action == 'export':
        counts = write_bundle(export_bundle(args.data_dir / 'panel.sqlite3'), args.bundle)
    else:
        bundle = validate(json.loads((args.bundle / 'config.json').read_text(encoding='utf-8')))
        counts = {k: len(v) for k, v in bundle['resources'].items()}
        if args.action == 'restore':
            if not args.offline:
                p.error('Stop the target panel first, then use --offline to restore.')
            backup = restore_bundle(bundle, args.data_dir / 'panel.sqlite3')
            print('Previous database backup: ' + (str(backup) if backup else 'fresh installation'))
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == '__main__':
    main()
