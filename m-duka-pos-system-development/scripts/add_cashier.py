import sys
import datetime
sys.path.insert(0, r'c:\Users\user\Downloads\m-duka-pos-system-development\mduka_pos')
from managers.auth_manager import AuthManager
from database.db_manager import DatabaseManager

def add_cashier(username='cashier1', password='cashier123', full_name='Cashier One'):
    db = DatabaseManager()
    auth = AuthManager()
    pw_hash = auth.hash_password(password)
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        db.insert('users', {
            'username': username,
            'password_hash': pw_hash,
            'role': 'cashier',
            'full_name': full_name,
            'created_at': now,
        })
        print('created', username)
    except Exception as e:
        print('error', e)

if __name__ == '__main__':
    add_cashier()
