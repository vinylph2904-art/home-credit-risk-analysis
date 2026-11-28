"""Export the research CSV and a clean, portable MySQL demo seed."""
import argparse
import gzip
import json
from pathlib import Path
import sys

import pandas as pd
from mysql.connector.conversion import MySQLConverter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from connectors.Connector import Connector
from models.CreditRiskData import CreditRiskData
from web.financial import DIMENSIONS, financial_groups, financial_summary

HISTORY = (
    'raw_bureau', 'raw_previous_application', 'raw_pos_cash_balance',
    'raw_credit_card_balance', 'raw_installments_payments',
)


def export_research(db, output):
    data = CreditRiskData(db, '', []).getFinancialPortfolio('research')
    rows = [dict(dimension='overall', **financial_summary(data))]
    for dimension in DIMENSIONS:
        rows.extend(dict(dimension=dimension, **row)
                    for row in financial_groups(data, dimension))
    pd.DataFrame(rows).to_csv(output, index=False, encoding='utf-8')
    return {'train_rows': len(data), 'csv_bytes': output.stat().st_size}


def write_rows(db, output, table, query, params):
    converter = MySQLConverter()
    cursor = db.conn.cursor()
    count = 0
    try:
        cursor.execute(query, params)
        columns = ','.join(f'`{column}`' for column in cursor.column_names)
        prefix = f'INSERT INTO `{table}` ({columns}) VALUES\n'.encode()
        while batch := cursor.fetchmany(100):
            values = []
            for row in batch:
                escaped = [converter.quote(converter.escape(converter.to_mysql(value)))
                           for value in row]
                values.append(b'(' + b','.join(escaped) + b')')
            output.write(prefix + b',\n'.join(values) + b';\n')
            count += len(batch)
    finally:
        cursor.close()
    return count


def export_demo(db, output):
    seed = db.queryDataset(
        'SELECT p.source_application_id FROM demo_profiles p JOIN application_split s '
        'ON s.SK_ID_CURR=p.source_application_id '
        "WHERE p.is_archived=0 AND s.dataset_role='application_test' ORDER BY p.source_application_id"
    )['source_application_id'].tolist()
    if len(seed) != 200:
        raise ValueError(f'Expected 200 active application_test profiles, found {len(seed)}')
    placeholders = ','.join(['%s'] * len(seed))
    reserve = db.queryDataset(
        "SELECT SK_ID_CURR FROM application_split WHERE dataset_role='application_test' "
        f'AND SK_ID_CURR NOT IN ({placeholders}) ORDER BY SK_ID_CURR LIMIT 300', tuple(seed)
    )['SK_ID_CURR'].tolist()
    if len(reserve) != 300:
        raise ValueError(f'Expected 300 reserve profiles, found {len(reserve)}')
    ids = tuple(int(value) for value in seed + reserve)
    marks = ','.join(['%s'] * len(ids))
    tables = {
        'dataset_metadata': ('SELECT * FROM dataset_metadata', ()),
        **{table: (f'SELECT * FROM `{table}` WHERE SK_ID_CURR IN ({marks})', ids)
           for table in ('application_split', 'application_features', *HISTORY)},
        'raw_bureau_balance': (
            'SELECT m.* FROM raw_bureau_balance m JOIN '
            f'(SELECT DISTINCT SK_ID_BUREAU FROM raw_bureau WHERE SK_ID_CURR IN ({marks})) b '
            'USING (SK_ID_BUREAU)', ids),
    }
    counts = {}
    with gzip.open(output, 'wb') as sql:
        sql.write(b"SET NAMES utf8mb4;\nSET SESSION sql_mode='STRICT_TRANS_TABLES';\n")
        for table, (query, params) in tables.items():
            definition = db.queryDataset(f'SHOW CREATE TABLE `{table}`').iloc[0, 1]
            sql.write((definition + ';\n').encode('utf-8'))
            counts[table] = write_rows(db, sql, table, query, params)
    if counts['application_features'] != len(ids):
        raise ValueError('Some demo profiles are missing their feature row')
    return {'seed': [int(value) for value in seed], 'reserve': [int(value) for value in reserve],
            'rows': counts, 'sql_gzip_bytes': output.stat().st_size}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    db = Connector()
    try:
        db.connect()
        report = export_research(db, args.output / 'research_summary.csv')
        demo = export_demo(db, args.output / 'demo_seed.sql.gz')
        (args.output / 'manifest.json').write_text(
            json.dumps({'research': report, 'demo': demo}, indent=2), encoding='utf-8')
        print(json.dumps({'research': report, 'demo_rows': demo['rows'],
                          'sql_gzip_bytes': demo['sql_gzip_bytes']}, indent=2))
    finally:
        db.disConnect()


if __name__ == '__main__':
    main()
