# KKN Service Agent
Prototipe layanan informasi dan pengaduan KKN. Data FAQ: Juknis KKN 2026.

## Menjalankan (Python 3.10-3.12)
1. Taruh `hasil_training.zip` di folder ini (dipakai untuk IndoBERT; tanpa itu aplikasi memakai SVM).
2. `pip install -r requirements.txt`
3. `python db.py PasswordAdminAnda`
4. `streamlit run app.py`

Pengujian: `pytest`

## Alur agent
Pesan > normalisasi > klasifikasi intent > pencarian FAQ (TF-IDF cosine) > aturan keputusan:
jawab FAQ, minta klarifikasi, tawarkan tiket, atau tolak.

## Hasil model (data uji, 89 komentar)
| Model | Akurasi | Macro F1 |
|---|---|---|
| IndoBERT | 0,888 | 0,564 |
| SVM | 0,854 | 0,503 |
| BiLSTM | 0,843 | 0,497 |

## Keterbatasan
- Kelas info_kelompok_lokasi: F1 0 pada data uji (hanya 3 contoh).
- Label dibuat dengan bantuan AI.
- Ambang FAQ (0,45) ditetapkan manual, belum divalidasi pada data terpisah.
- Tiket hanya tersimpan lokal, tidak terkirim ke LP2M.

## Versi 2: Gemini + pencarian juknis
Buat API key di https://aistudio.google.com/apikey, lalu simpan di file `gemini.key` (satu baris) pada folder ini.
Jangan bagikan atau unggah file tersebut. Pertanyaan dikirim ke Google (tier gratis dapat memakainya untuk pengembangan produk).
