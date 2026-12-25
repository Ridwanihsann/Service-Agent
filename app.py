import pandas as pd
import streamlit as st
import db, llm, agent as core
from agent import Agent, FAQ, ROOT

st.set_page_config(page_title='KKN Service Agent', page_icon='🎓')
agent = st.cache_resource(Agent)()
s = st.session_state
s.setdefault('chat', [])
s.setdefault('pending', None)

st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&display=swap');
html, body, .stApp, button, input, textarea, p, h1, h2, h3 {font-family:'Plus Jakarta Sans',sans-serif}
.stApp {background:radial-gradient(1000px 500px at 75% -10%,#12343b 0%,#0b1117 60%);color:#e6edf3}
header[data-testid="stHeader"] {background:transparent}
[data-testid="stToolbar"] [data-testid="stToolbarActions"], .stAppDeployButton, #MainMenu, footer {display:none}
[data-testid="stSidebar"] {background:#0e161d;border-right:1px solid #1f2d38}
[data-testid="stSidebar"] * , .stApp p, .stApp label, .stApp h3 {color:#e6edf3}
[data-testid="stSidebar"] [role="radiogroup"] label {width:100%;padding:10px 14px;border-radius:10px;margin-bottom:4px}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#16232d}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:linear-gradient(90deg,#0f766e,#155e75)}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {display:none}
.stButton button, [data-testid="stPopover"] button {border-radius:999px;border:1px solid #24424a;background:#111c24;color:#e6edf3}
.stButton button:hover {border-color:#2dd4bf;color:#2dd4bf}
[data-testid="stChatMessage"] {background:#111c24;border:1px solid #1f2d38;border-radius:16px}
.hero {text-align:center;padding:18px 0 26px}
.hero h1 {font-size:2.3rem;font-weight:800;margin:0;background:linear-gradient(90deg,#5eead4,#60a5fa);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.hero p {opacity:.7}
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {background:#0b1117 !important}
[data-testid="stChatInput"] > div {background:#111c24 !important;border:1px solid #24424a;border-radius:999px}
[data-testid="stChatInput"] div, [data-testid="stChatInput"] textarea {background:transparent !important;color:#e6edf3}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {background:linear-gradient(90deg,#0f766e,#155e75);border-color:transparent;color:white}
</style>''', unsafe_allow_html=True)

st.sidebar.markdown('## 🎓 KKN Agent')
s.setdefault('page', 'Chat')
for name, label in [('Chat', '💬  Chat'), ('Cek tiket', '🎫  Cek tiket'), ('Evaluasi', '📊  Evaluasi'), ('Admin', '🔒  Admin')]:
    st.sidebar.button(label, key=f'nav_{name}', use_container_width=True,
                      type='primary' if s.page == name else 'secondary',
                      on_click=s.__setitem__, args=('page', name))
page = s.page
st.sidebar.divider()
if page == 'Chat' and st.sidebar.button('＋ Obrolan baru', use_container_width=True):
    s.chat, s.pending, s.last = [], None, None
with st.sidebar.popover('ⓘ Informasi', use_container_width=True):
    st.write('Prototipe akademik, data juknis KKN 2026.')
    st.write(f'Model intent: {agent.model_name}')
    st.write('Gemini: aktif' if llm.api_key() else 'Gemini: belum ada API key')
    if core.LOAD_ERROR:
        st.code(core.LOAD_ERROR)
st.markdown('''<div class="hero"><h1>KKN Service Agent</h1>
<p>Informasi dan pengaduan KKN UIN Sunan Gunung Djati Bandung</p></div>''', unsafe_allow_html=True)

if page == 'Chat':
    quick = None
    for col, q in zip(st.columns(2) * 2, ['Apa itu KKN Sisdamas?', 'Jenis KKN apa saja?', 'Syarat ikut KKN?', 'Jadwal KKN Sisdamas?']):
        if col.button(q, use_container_width=True):
            quick = q
    for who, msg in s.chat:
        st.chat_message(who).markdown(msg)
    text = st.chat_input('Tulis pertanyaan atau keluhan KKN') or quick
    if text:
        st.chat_message('user').markdown(text)
        ans = text.strip().lower()
        if s.pending and ans in ('ya', 'iya', 'y', 'boleh', 'mau'):
            tid, token = db.create_ticket(*s.pending)
            reply = f'Siap, tiket **#{tid}** sudah dibuat ✅ Kode akses: `{token}` (simpan untuk cek status).'
            s.pending = None
        elif s.pending and ans in ('tidak', 'gak', 'ga', 'batal', 'n'):
            reply, s.pending = 'Oke, tiket tidak jadi dibuat. Ada lagi yang bisa dibantu?', None
        else:
            with st.spinner('Sedang mencari di juknis...'):
                r = agent.decide(text, s.chat)
            reply = r['reply']
            s.pending = (text, r['intent'], r['type']) if r['action'] == 'OFFER_TICKET' else None
            s.last = r
        s.chat += [('user', text), ('assistant', reply)]
        st.rerun()
    if r := s.get('last'):
        with st.expander('Detail analisis NLP'):
            st.write({k: r[k] for k in ('intent', 'confidence', 'faq_score', 'action', 'llm_error') if k in r})
            for c in r.get('sources', [])[:3]:
                st.caption(f"hlm. PDF {c['page']}: {c['text'][:250]}...")

elif page == 'Evaluasi':
    m = pd.read_csv(ROOT / 'data/model_comparison.csv')
    st.subheader('Perbandingan model klasifikasi intent (data uji)')
    st.dataframe(m.round(3), hide_index=True)
    st.bar_chart(m.set_index('model')[['test_accuracy', 'test_macro_f1']], stack=False)
    st.caption('Data tidak seimbang, sehingga macro F1 lebih representatif daripada akurasi.')

elif page == 'Cek tiket':
    tid = st.number_input('Nomor tiket', min_value=1, step=1)
    token = st.text_input('Kode akses')
    if st.button('Cek'):
        r = db.get_status(int(tid), token)
        if r:
            st.write(f"Status: **{r['status']}**")
            st.write(r['admin_response'] or 'Belum ada tanggapan.')
        else:
            st.error('Nomor tiket atau kode akses salah.')

else:
    f = ROOT / 'admin.hash'
    if not f.exists():
        st.info('Buat password admin dulu: python db.py PASSWORD_ANDA')
    elif not s.get('admin'):
        pw = st.text_input('Password admin', type='password')
        if st.button('Masuk'):
            if db.check_password(pw, f.read_text()):
                s.admin = True
                st.rerun()
            st.error('Password salah.')
    else:
        if st.button('Keluar'):
            s.admin = False
            st.rerun()
        t1, t2 = st.tabs(['Tiket', 'FAQ'])
        with t1:
            rows = db.run('SELECT ticket_id,ticket_type,status,intent,original_message,admin_response,created_at FROM tickets ORDER BY ticket_id DESC')
            if rows:
                st.bar_chart(pd.DataFrame(rows).status.value_counts())
                st.dataframe(pd.DataFrame(rows), hide_index=True)
                tid = st.selectbox('Pilih tiket', [r['ticket_id'] for r in rows])
                cur = next(r for r in rows if r['ticket_id'] == tid)
                states = ['baru', 'diproses', 'selesai']
                status = st.selectbox('Status', states, index=states.index(cur['status']), key=f's{tid}')
                resp = st.text_area('Tanggapan', cur['admin_response'], key=f'r{tid}')
                if st.button('Simpan tiket'):
                    db.update_ticket(tid, status, resp)
                    st.rerun()
            else:
                st.write('Belum ada tiket.')
        with t2:
            edited = st.data_editor(pd.read_csv(FAQ, encoding='utf-8-sig'), num_rows='dynamic', hide_index=True)
            if st.button('Simpan FAQ dan perbarui indeks'):
                clean = edited.dropna(subset=['question', 'answer']).fillna({'is_active': 1, 'source': 'admin'})
                if (clean.is_active == 1).any():
                    clean.to_csv(FAQ, index=False, encoding='utf-8-sig')
                    agent.reload_faq()
                    st.success('FAQ tersimpan.')
                else:
                    st.error('Minimal satu FAQ harus aktif.')
