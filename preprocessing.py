import re
SLANG={'kpn':'kapan','kapn':'kapan','blm':'belum','blum':'belum','gmn':'bagaimana','gimana':'bagaimana','dmn':'di mana','dimana':'di mana','gak':'tidak','ga':'tidak','gk':'tidak','nggak':'tidak','engga':'tidak','min':'admin','minn':'admin','mimin':'admin','yg':'yang','klo':'kalau','kalo':'kalau','udah':'sudah','udh':'sudah','bgt':'banget','klp':'kelompok','klmpk':'kelompok','kel':'kelompok','dftr':'daftar','sm':'sama','tdk':'tidak','bbrp':'beberapa','pgn':'ingin','knp':'kenapa','brp':'berapa'}
def normalize(t):
    t=str(t).lower()
    t=re.sub(r'https?://\S+|@[\w.]+',' ',t)
    t=re.sub(r'\d{9,}',' ',t)              # nomor HP/NIM
    t=re.sub(r'[^a-z0-9\s]',' ',t)
    t=re.sub(r'(.)\1{2,}',r'\1',t)
    return ' '.join(SLANG.get(w,w) for w in t.split())
