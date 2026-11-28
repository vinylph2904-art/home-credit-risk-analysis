"""Truy vấn tài khoản và khởi tạo phân quyền, không sửa dữ liệu mô hình."""
import re


ROLES = {'admin': 'Quản trị hệ thống', 'risk_manager': 'Trưởng bộ phận rủi ro',
         'analyst': 'Chuyên viên tín dụng'}
USER_FIELDS = 'id,username,full_name,role,is_active,session_version,created_at'


def find_user(db, user_id=None, username=None, include_password=False):
    fields = USER_FIELDS + (',password_hash' if include_password else '')
    key, value = ('id', user_id) if user_id is not None else ('username', username)
    rows = db.queryDataset(f'SELECT {fields} FROM users WHERE {key}=%s', (value,))
    return None if rows.empty else rows.iloc[0].to_dict()


def analyst_accounts(db):
    return db.queryDataset("SELECT id,username,full_name FROM users WHERE role='analyst' AND is_active=1 ORDER BY full_name,id").to_dict('records')


def validate_username(value):
    value = str(value or '').strip().lower()
    if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,79}', value):
        raise ValueError('Tên đăng nhập gồm 3–80 ký tự: chữ không dấu, số, dấu chấm, gạch ngang hoặc gạch dưới.')
    return value


def validate_password(value):
    value = str(value or '')
    if not 8 <= len(value) <= 256:
        raise ValueError('Mật khẩu cần có từ 8 đến 256 ký tự.')
    return value


def audit(db, actor_id, action, target_id=None, detail=''):
    db.execute('INSERT INTO user_audit (actor_user_id,action,target_user_id,detail) VALUES (%s,%s,%s,%s)',
               (actor_id, action, target_id, detail[:255]))
