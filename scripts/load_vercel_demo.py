"""Load the demo export into an empty MySQL database and score the starting cohort."""
import argparse
import gzip
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from web.app import app, initialize_database
from web import runtime


def load_demo(export):
    required = ('MYSQL_HOST', 'MYSQL_DATABASE', 'MYSQL_USER', 'MYSQL_PASSWORD',
                'HC_ADMIN_PASSWORD', 'HC_MANAGER_PASSWORD', 'HC_DASHBOARD_PASSWORD')
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise ValueError('Set ' + ', '.join(missing))
    manifest = json.loads((export / 'manifest.json').read_text(encoding='utf-8'))
    with app.app_context():
        db = runtime.get_db()
        if not db.queryDataset('SHOW TABLES').empty:
            raise ValueError('The destination database must be empty')
        with gzip.open(export / 'demo_seed.sql.gz', 'rt', encoding='utf-8') as source:
            lines = []
            for line in source:
                lines.append(line)
                if line.endswith(';\n'):
                    db.execute(''.join(lines))
                    lines.clear()
            if lines:
                raise ValueError('Incomplete SQL statement in the seed export')
        initialize_database(0)
        db.executeMany(
            'INSERT INTO demo_profiles (source_application_id,case_label) VALUES (%s,%s)',
            [(source_id, f'HC-{source_id}') for source_id in manifest['demo']['seed']])
        profiles = runtime.get_profiles()
        runtime.score_profiles(profiles['profile_id'].tolist())
        print(f'Loaded and scored {len(profiles)} starter profiles')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    load_demo(parser.parse_args().export)
