"""CSV-backed source tables and a signed, browser-scoped workflow journal."""
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import os
import sqlite3

from flask import abort, current_app, session
import pandas as pd
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
TABLES = (
    'application_features', 'application_split', 'raw_bureau', 'raw_bureau_balance',
    'raw_credit_card_balance', 'raw_installments_payments', 'raw_pos_cash_balance',
    'raw_previous_application',
)
JOURNAL_KEY = 'demo_operations'
MAX_COOKIE_LENGTH = 3700
ACCOUNTS = (
    ('admin', 'Quản trị hệ thống', 'HC_ADMIN_PASSWORD'),
    ('risk_manager', 'Trưởng bộ phận rủi ro', 'HC_MANAGER_PASSWORD'),
    ('analyst', 'Chuyên viên tín dụng', 'HC_DASHBOARD_PASSWORD'),
)


@lru_cache(maxsize=1)
def source_snapshot():
    from web import runtime
    from models.CreditRiskData import CreditRiskData

    with sqlite3.connect(':memory:') as db:
        db.executescript((ROOT / 'sql/file_demo_schema.sql').read_text(encoding='utf-8-sig'))
        for table in TABLES:
            dtype = {'STATUS': str} if table == 'raw_bureau_balance' else None
            if table == 'application_features':
                dtype = {column: str for column in runtime.model.categorical}
            path = ROOT / 'deploy_data' / f'{table}.csv'
            frame = pd.read_csv(path, float_precision='round_trip', keep_default_na=False,
                                na_values=[''], dtype=dtype)
            frame.to_sql(table, db, index=False)
            for column in ('SK_ID_CURR', 'SK_ID_BUREAU'):
                if column in frame.columns:
                    db.execute(f'CREATE INDEX ix_{table}_{column} ON {table} ({column})')
        cases = pd.read_csv(ROOT / 'deploy_data/demo_profiles.csv', usecols=['SK_ID_CURR', 'cohort'])
        starters = cases.loc[cases['cohort'].eq('starter'), 'SK_ID_CURR'].tolist()
        db.executemany('INSERT INTO demo_profiles (source_application_id,case_label,assignee,assigned_user_id) VALUES (?,?,?,?)',
                       [(source_id, f'HC-{source_id}', 'analyst' if position < 15 else '', 3 if position < 15 else None)
                        for position, source_id in enumerate(starters)])
        for username, title, variable in ACCOUNTS:
            password = os.environ.get(variable, '')
            if not 8 <= len(password) <= 256:
                raise RuntimeError(f'Set {variable} to a password of 8 to 256 characters')
            db.execute('INSERT INTO users (username,password_hash,full_name,role) VALUES (?,?,?,?)',
                       (username, generate_password_hash(password), title, username))
        db.execute('INSERT INTO model_versions (model_version,case_id,feature_n,threshold) VALUES (?,?,?,?)',
                   (runtime.model.version, runtime.model.metadata['case_id'],
                    len(runtime.model.feature_order), runtime.model.threshold))
        db.commit()
        connector = FileDemoConnector()
        connector.conn = db
        connector.record = False
        data = CreditRiskData(connector, runtime.model.version, runtime.model.feature_order)
        features = runtime.scoring_profiles().loc[starters, runtime.model.feature_order].copy()
        features.index = pd.Index(range(1, len(starters) + 1), name='profile_id')
        prepared = runtime.model.prepareInput(features)
        data.saveScores(prepared, runtime.model.predict(prepared), runtime.model.threshold)
        return db.serialize()


class FileDemoConnector:
    def __init__(self):
        self.conn = None
        self.record = True

    def connect(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.deserialize(source_snapshot())
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.execute('DELETE FROM user_audit')
        for sql, rows in session.get(JOURNAL_KEY, []):
            self.conn.executemany(sql, rows)
        self.conn.commit()
        return self.conn

    def disConnect(self):
        if self.conn is not None:
            self.conn.close()

    def queryDataset(self, sql, params=()):
        data = pd.read_sql_query(sql.replace('%s', '?'), self.conn, params=params)
        for column in ('scored_at', 'created_at', 'updated_at', 'registered_at'):
            if column in data:
                data[column] = pd.to_datetime(data[column], format='mixed')
        return data

    def execute(self, sql, params=()):
        cursor = self.write(sql, [params])
        return {'lastrowid': self.conn.execute('SELECT last_insert_rowid()').fetchone()[0],
                'rowcount': cursor.rowcount}

    def executeMany(self, sql, rows):
        return self.write(sql, list(rows)).rowcount

    def write(self, sql, rows):
        statement = ' '.join(sql.split()).replace('%s', '?')
        lower = statement.lower()
        if self.record and (lower.startswith('update users') or lower.startswith('insert into users')):
            abort(403, 'Tài khoản mẫu được cấu hình trên Vercel.')
        audit = lower.startswith('insert into user_audit')
        if self.record and not audit:
            operations = session.get(JOURNAL_KEY, [])
            if lower.startswith('insert into scoring_events'):
                stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S.%f')
                statement = statement.replace('input_snapshot)', 'input_snapshot,scored_at)')
                statement = statement[:-1] + ',?)'
                rows = [list(row[:-1]) + ['{}', stamp] for row in rows]
            operations = [*operations, [statement, rows]]
            serializer = current_app.session_interface.get_signing_serializer(current_app)
            if len(serializer.dumps({**session, JOURNAL_KEY: operations})) > MAX_COOKIE_LENGTH:
                abort(409, 'Phiên demo đã đầy. Xóa dữ liệu trang web trong trình duyệt để bắt đầu phiên mới.')
        with self.conn:
            cursor = self.conn.executemany(statement, rows)
        if self.record and not audit:
            session[JOURNAL_KEY] = operations
        return cursor
