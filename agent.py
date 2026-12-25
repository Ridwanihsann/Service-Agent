import os, re, zipfile
import rag, llm
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from preprocessing import normalize

ROOT = Path(__file__).parent
FAQ = ROOT / 'data/faq_kkn.csv'
BERT = ROOT / 'models/hasil/indobert'
THRESHOLD = 0.45
LOAD_ERROR = ''
SAPA = r'^(halo|hai|hi|p|assalamualaikum|pagi|siang|sore|malam)( (admin|kak|semua))?$'
MAKASIH = r'^(ok |oke |baik )?(terima ?kasih|makasih|thanks|nuhun)'
DOMAIN = r'\b(kkn|sisdamas|lp2m|dpl|kelompok|posko|juknis)\b'
KELUHAN = r'kendala|error|tidak bisa|ngaret|kecewa|keluhan|komplain|belum (ada|diumumkan|keluar)'
GENERIK = {'admin', 'kak', 'mau', 'tanya', 'bertanya', 'info', 'halo', 'hai', 'dong', 'ya', 'p'}
# kata umum diabaikan saat mencari FAQ
STOP = ['kkn', 'admin', 'kak', 'ya', 'dong', 'saja', 'yang', 'di', 'ke']

def load_classifier():
    z = ROOT / 'hasil_training.zip'
    if z.exists() and not BERT.exists():
        zipfile.ZipFile(z).extractall(ROOT / 'models')
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        tok = AutoTokenizer.from_pretrained(BERT, local_files_only=True)
        m = AutoModelForSequenceClassification.from_pretrained(BERT, local_files_only=True).eval()
        def predict(text):
            with torch.no_grad():
                p = m(**tok(text, return_tensors='pt', truncation=True, max_length=64)).logits.softmax(1)[0]
            i = int(p.argmax())
            return m.config.id2label[i], float(p[i])
        return 'IndoBERT', predict
    except Exception as e:
        global LOAD_ERROR
        LOAD_ERROR = f'{type(e).__name__}: {e}'[:300]
        import joblib
        m = joblib.load(ROOT / 'models/svm_pipeline.joblib')
        def predict(text):
            p = m.predict_proba([text])[0]
            i = p.argmax()
            return m.classes_[i], float(p[i])
        return 'SVM (cadangan)', predict

class Agent:
    def __init__(self):
        self.model_name, self.predict = load_classifier()
        self.reload_faq()
        self.docs = rag.Retriever()

    def reload_faq(self):
        f = pd.read_csv(FAQ, encoding='utf-8-sig')
        self.faq = f[f.is_active == 1].reset_index(drop=True)
        self.vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
        self.index = self.vec.fit_transform(self.faq.question.map(self._key))

    @staticmethod
    def _key(t):
        return ' '.join(w for w in normalize(t).split() if w not in STOP)

    def search_faq(self, text):
        s = cosine_similarity(self.vec.transform([self._key(text)]), self.index)[0]
        i = s.argmax()
        return self.faq.iloc[i], float(s[i])

    def decide(self, text, history=()):
        t = normalize(text)
        if re.match(SAPA, t):
            return dict(action='GREETING', intent='sapaan', reply='Halo! 👋 Saya asisten layanan KKN. Mau tanya soal jadwal, syarat, lokasi, atau ada kendala?')
        if re.match(MAKASIH, t):
            return dict(action='GREETING', intent='sapaan', reply='Sama-sama! Semoga persiapan KKN-nya lancar. Kalau ada yang mau ditanyakan lagi, silakan.')
        if not t or set(t.split()) <= GENERIK:
            return dict(action='REQUEST_CLARIFICATION', intent='pesan_tidak_jelas',
                        reply='Boleh dijelaskan lebih lengkap? Misalnya soal jadwal, syarat, atau lokasi KKN.')
        intent, conf = self.predict(t)
        row, score = self.search_faq(t)
        dom = bool(re.search(DOMAIN, t))
        out = dict(intent=intent, confidence=round(conf, 2), faq_score=round(score, 2))
        if re.search(KELUHAN, t) or (intent == 'pengaduan_kkn' and conf >= .6 and score < THRESHOLD):
            return {**out, 'action': 'OFFER_TICKET', 'type': 'pengaduan',
                    'reply': 'Sepertinya ini kendala terkait KKN. Mau saya buatkan tiket pengaduan? (ya/tidak)'}
        if llm.api_key():
            prev = [m for who, m in history if who == 'user'][-1:]
            follow = len(t.split()) < 6 or re.search(r'\b(itu|tersebut|selain|tadi|nya)\b', t)
            query = ' '.join(prev + [t]) if follow else t
            chunks = self.docs.search(query)
            try:
                ans = llm.answer(text, history, chunks, row.answer if score >= .3 else '')
            except Exception as e:
                out['llm_error'] = str(e)[:200]
            else:
                if 'LUAR_KKN' in ans:
                    return {**out, 'action': 'REJECT_OUT_OF_SCOPE', 'reply': 'Hehe, itu di luar bidang saya. Saya bisa bantu soal KKN, misalnya jadwal, syarat, atau jenis KKN.'}
                if 'TIDAK_ADA' in ans:
                    return {**out, 'action': 'OFFER_TICKET', 'type': 'pertanyaan', 'reply': 'Maaf ya, saya belum menemukan jawabannya di juknis. Mau saya teruskan ke admin lewat tiket? (ya/tidak)'}
                return {**out, 'action': 'ANSWER_RAG', 'reply': ans, 'sources': chunks}
        if score >= THRESHOLD and (dom or intent != 'di_luar_konteks' or score >= .7):
            return {**out, 'action': 'ANSWER_FAQ', 'reply': f'{row.answer}\n\n*Sumber: {row.source}*'}
        if dom or (intent != 'di_luar_konteks' and conf >= .6):
            return {**out, 'action': 'OFFER_TICKET', 'type': 'pertanyaan',
                    'reply': 'Jawabannya belum ada di data saya. Mau diteruskan ke admin lewat tiket? (ya/tidak)'}
        if intent == 'di_luar_konteks' and conf >= .6:
            return {**out, 'action': 'REJECT_OUT_OF_SCOPE', 'reply': 'Maaf, saya hanya melayani informasi dan pengaduan KKN.'}
        return {**out, 'action': 'REQUEST_CLARIFICATION', 'reply': 'Apakah ini tentang KKN? Boleh diperjelas?'}
