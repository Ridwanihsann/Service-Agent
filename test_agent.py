import os, tempfile
os.environ['KKN_DB'] = os.path.join(tempfile.mkdtemp(), 't.db')
os.environ["KKN_NO_LLM"] = "1"
import pytest, db
from agent import Agent
a = Agent()

@pytest.mark.parametrize('text,action', [
    ('min tanya', 'REQUEST_CLARIFICATION'),
    ('😂😂', 'REQUEST_CLARIFICATION'),
    ('kapan pendaftaran kkn reguler sisdamas?', 'ANSWER_FAQ'),
    ('dmn lokasi kkn sisdamas min', 'ANSWER_FAQ'),
    ('apa syarat ikut kkn', 'ANSWER_FAQ'),
    ('jenis kkn apa saja', 'ANSWER_FAQ'),
    ('min link daftar kkn error gak bisa dibuka', 'OFFER_TICKET'),
    ('apakah ibu menyusui boleh kkn pakai surat dokter', 'OFFER_TICKET'),
    ('apa itu kkn sisdamas?', 'ANSWER_FAQ'),
    ('halo min', 'GREETING'),
    ('resep nasi goreng enak', 'REJECT_OUT_OF_SCOPE'),
])
def test_action(text, action):
    assert a.decide(text)['action'] == action

def test_ticket_access():
    tid, token = db.create_ticket('tes', 'pengaduan_kkn', 'pengaduan')
    assert db.get_status(tid, token)['status'] == 'baru'
    assert db.get_status(tid, 'salah') is None
    db.update_ticket(tid, 'selesai', 'ok')
    assert db.get_status(tid, token)['status'] == 'selesai'

def test_password():
    h = db.hash_password('rahasia')
    assert db.check_password('rahasia', h) and not db.check_password('x', h)
