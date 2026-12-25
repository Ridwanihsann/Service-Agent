import hashlib, hmac, os, secrets, sqlite3, sys
from contextlib import closing
from pathlib import Path

DB = os.getenv('KKN_DB', str(Path(__file__).parent / 'data/tickets.db'))

def run(sql, args=()):
    with closing(sqlite3.connect(DB)) as c, c:
        c.row_factory = sqlite3.Row
        c.execute('''CREATE TABLE IF NOT EXISTS tickets(ticket_id INTEGER PRIMARY KEY, token TEXT, original_message TEXT,
            intent TEXT, ticket_type TEXT, status TEXT DEFAULT 'baru', admin_response TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        cur = c.execute(sql, args)
        return [dict(r) for r in cur.fetchall()] if cur.description else cur.lastrowid

def create_ticket(message, intent, kind):
    token = secrets.token_urlsafe(8)
    return run('INSERT INTO tickets(token,original_message,intent,ticket_type) VALUES(?,?,?,?)',
               (token, message[:1000], intent, kind)), token

def get_status(ticket_id, token):
    r = run('SELECT status,admin_response,updated_at FROM tickets WHERE ticket_id=? AND token=?', (ticket_id, token.strip()))
    return r[0] if r else None

def update_ticket(ticket_id, status, response):
    run('UPDATE tickets SET status=?,admin_response=?,updated_at=CURRENT_TIMESTAMP WHERE ticket_id=?', (status, response, ticket_id))

def hash_password(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + '$' + hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), 200_000).hex()

def check_password(pw, stored):
    return '$' in stored and hmac.compare_digest(hash_password(pw, stored.split('$')[0]), stored)

if __name__ == '__main__':
    Path(__file__).with_name('admin.hash').write_text(hash_password(sys.argv[1]))
    print('Password admin tersimpan.')
