import hashlib
import json
import math
import re
from collections import Counter
import config
import generasi
import llm
import validator

PATH_INDEKS = config.ROOT / "indeks" / "embedding.json"
AWALAN_DOKUMEN = "search_document: "
AWALAN_QUERY = "search_query: "
UKURAN_BATCH = 16
K1_BM25 = 1.5
B_BM25 = 0.75
BOBOT_PASAL = 1.0

_STOPWORD = {
    "yang", "dan", "di", "ke", "dari", "untuk", "atau", "dengan", "apa", "apakah",
    "boleh", "tidak", "ini", "itu", "pada", "adalah", "sebagai", "oleh", "dalam",
    "bisa", "dapat", "saya", "kami", "kita", "ada", "jika", "bila", "ketika",
}

def _token(teks):
    return [t for t in re.findall(r"[a-z0-9]+", teks.lower()) if t not in _STOPWORD]

def _sidik(teks):
    return hashlib.sha1(f"{config.MODEL_EMBEDDING}|{teks}".encode("utf-8")).hexdigest()

def _muat_cache():
    try:
        return json.loads(PATH_INDEKS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

def _embed_batch(daftar):
    hasil = []
    for i in range(0, len(daftar), UKURAN_BATCH):
        hasil.extend(llm.embed(daftar[i:i + UKURAN_BATCH]))
    return hasil

def _vektor_chunk(chunks):
    cache = _muat_cache()
    kunci = [_sidik(AWALAN_DOKUMEN + c["teks"]) for c in chunks]
    belum = [i for i, k in enumerate(kunci) if k not in cache]
    if belum:
        vektor = _embed_batch([AWALAN_DOKUMEN + chunks[i]["teks"] for i in belum])
        for i, v in zip(belum, vektor):
            cache[kunci[i]] = v
        PATH_INDEKS.parent.mkdir(parents=True, exist_ok=True)
        PATH_INDEKS.write_text(json.dumps(cache), encoding="utf-8")
    return [cache[k] for k in kunci]

def _cosine(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)

def _skor_embedding(pertanyaan, chunks):
    vektor_q = llm.embed(AWALAN_QUERY + pertanyaan)[0]
    return [_cosine(vektor_q, v) for v in _vektor_chunk(chunks)]

def _skor_bm25(pertanyaan, chunks):
    dokumen = [_token(c["teks"]) for c in chunks]
    n = len(dokumen)
    rata = (sum(len(d) for d in dokumen) / n) if n else 0
    df = Counter(t for d in dokumen for t in set(d))
    skor = []
    for d in dokumen:
        tf = Counter(d)
        total = 0.0
        for t in set(_token(pertanyaan)):
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            total += idf * tf[t] * (K1_BM25 + 1) / (tf[t] + K1_BM25 * (1 - B_BM25 + B_BM25 * len(d) / rata))
        skor.append(total)
    return skor

def _skor_rujukan(pertanyaan, chunks):
    pasal = set(re.findall(r"\bpasal\s+(\d+[a-z]?)\b", pertanyaan.lower()))
    aturan = {f"R{n}" for n in re.findall(r"\bR(\d+)\b", pertanyaan, flags=re.IGNORECASE)}
    skor = []
    for c in chunks:
        kepala = c["teks"][:160]
        cocok = any(re.search(rf"\bPasal {p}\b", kepala, flags=re.IGNORECASE) for p in pasal)
        cocok = cocok or (c["sumber"] == "S3" and re.match(r"R\d+", c["teks"]) and c["teks"].split(".")[0] in aturan)
        skor.append(1.0 if cocok else 0.0)
    return skor

def _normalisasi(skor):
    if not skor:
        return skor
    lo, hi = min(skor), max(skor)
    if hi - lo < 1e-12:
        return [0.0] * len(skor)
    return [(x - lo) / (hi - lo) for x in skor]


def hitung_komponen(pertanyaan, chunks, pakai_embedding=True):
    leksikal = _normalisasi(_skor_bm25(pertanyaan, chunks))
    padat = _normalisasi(_skor_embedding(pertanyaan, chunks)) if pakai_embedding else [0.0] * len(chunks)
    return padat, leksikal, _skor_rujukan(pertanyaan, chunks)


def urutkan(chunks, komponen, bobot_embedding=config.BOBOT_EMBEDDING, k=config.JUMLAH_CHUNK):
    padat, leksikal, rujukan = komponen
    total = [
        bobot_embedding * p + (1 - bobot_embedding) * l + BOBOT_PASAL * r
        for p, l, r in zip(padat, leksikal, rujukan)
    ]
    urutan = sorted(range(len(chunks)), key=lambda i: (-total[i], chunks[i]["id"]))
    return [chunks[i] for i in urutan[:k]]


def ambil_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK, bobot_embedding=config.BOBOT_EMBEDDING):
    if not chunks:
        return []
    komponen = hitung_komponen(pertanyaan, chunks, pakai_embedding=bobot_embedding > 0)
    return urutkan(chunks, komponen, bobot_embedding, k)


def buat_jawaban(pertanyaan, chunk_terambil):
    hasil = generasi.buat_jawaban_llm(pertanyaan, chunk_terambil)
    return validator.validasi_dan_perbaiki(hasil, chunk_terambil)

def jawab_tanpa_retrieval(pertanyaan):
    return llm.chat(
        "Jawab pertanyaan berikut dengan singkat dan jelas dalam bahasa Indonesia.",
        pertanyaan,
    )