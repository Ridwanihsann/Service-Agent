"""Pencarian hibrida pada isi juknis: makna (embedding) + kata (TF-IDF)."""
import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer

class Retriever:
    def __init__(self):
        self.chunks = json.loads((Path(__file__).parent / 'data/juknis.json').read_text(encoding='utf-8'))
        texts = [c['text'] for c in self.chunks]
        self.vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True)
        self.tfidf = self.vec.fit_transform(texts)
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer('intfloat/multilingual-e5-small')
            self.emb = self.model.encode(['passage: ' + t for t in texts], normalize_embeddings=True)
        except Exception:
            self.model = None

    def search(self, query, k=7):
        score = (self.tfidf @ self.vec.transform([query]).T).toarray().ravel()
        if self.model:
            q = self.model.encode('query: ' + query, normalize_embeddings=True)
            score = 0.4 * score + 0.6 * (self.emb @ q)
        return [self.chunks[i] for i in score.argsort()[::-1][:k]]
