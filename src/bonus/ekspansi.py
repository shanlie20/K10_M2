import re
import sys
from pathlib import Path

try:
    import rdflib
    from rdflib import OWL, RDF, RDFS
except ImportError:
    rdflib = None

PATH_ONTOLOGI = Path(__file__).resolve().parent / "data" / "K10_M1P1_ontologi.owl"

MAKS_KATA_TAMBAHAN = 12
MAKS_ATURAN_PER_KONSEP = 3
MAKS_ATURAN_TOTAL = 3
KONSEP_UMUM = {"Ciptaan", "Pihak", "Hak", "PenggunaanCiptaan", "TujuanPenggunaan"}
ALIAS = {
    "ilustrasi": "Gambar",
    "gambar": "Gambar",
    "adaptasi": "KaryaTurunan",
    "saduran": "KaryaTurunan",
    "terjemahan": "KaryaTurunan",
    "modifikasi": "KaryaTurunan",
    "iklan": "Periklanan",
    "reklame": "Periklanan",
    "promosi": "Periklanan",
    "dipotret": "OrangYangDipotret",
    "kampus": "PublikasiMediaKampus",
    "komersial": "PenggunaanKomersial",
    "izin": "PenggunaanBerizin",
}

POLA_KATA_NAMA = re.compile(r"[A-Z][a-z]+|[A-Z]+(?![a-z])|\d+")
POLA_ID_AWAL = re.compile(r"\s*(R\d+(?:\s*,\s*R\d+)*)")
POLA_TOKEN = re.compile(r"[a-z0-9]+")

_CACHE = {}

def _kata_nama(nama):
    return [k.lower() for k in POLA_KATA_NAMA.findall(nama)]

def _nama_lokal(uri):
    return str(uri).rsplit("#", 1)[-1].rsplit("/", 1)[-1]

def muat_ontologi(path=PATH_ONTOLOGI):
    kunci = str(path)
    if kunci in _CACHE:
        return _CACHE[kunci]
    if rdflib is None:
        raise RuntimeError(
            "Pustaka rdflib belum terpasang. Jalankan: pip install -r src/bonus/requirements_bonus.txt"
        )
    if not Path(path).exists():
        raise FileNotFoundError(f"Berkas ontologi tidak ditemukan di {path}")

    g = rdflib.Graph()
    g.parse(str(path))
    konsep = {}
    for s in g.subjects(RDF.type, OWL.Class):
        if not isinstance(s, rdflib.URIRef):
            continue
        nama = _nama_lokal(s)
        komentar = " ".join(str(x) for x in g.objects(s, RDFS.comment))
        cocok = POLA_ID_AWAL.match(komentar)
        aturan = re.findall(r"R\d+", cocok.group(1)) if cocok else []
        induk = [_nama_lokal(x) for x in g.objects(s, RDFS.subClassOf) if isinstance(x, rdflib.URIRef)]
        konsep[nama] = {"nama": nama, "kata": _kata_nama(nama), "aturan": aturan, "induk": induk, "anak": []}
    for nama, info in konsep.items():
        for induk in info["induk"]:
            if induk in konsep:
                konsep[induk]["anak"].append(nama)
    for info in konsep.values():
        info["anak"].sort()
    _CACHE[kunci] = konsep
    return konsep

def _berurutan(kata, token):
    n = len(kata)
    return n > 0 and any(token[i:i + n] == kata for i in range(len(token) - n + 1))

def deteksi_konsep(pertanyaan, ontologi=None):
    ontologi = ontologi or muat_ontologi()
    token = POLA_TOKEN.findall(pertanyaan.lower())
    posisi = {}
    for i, t in enumerate(token):
        nama = ALIAS.get(t)
        if nama in ontologi and nama not in KONSEP_UMUM:
            posisi.setdefault(nama, i)
    for nama, info in ontologi.items():
        if nama in KONSEP_UMUM or nama in posisi:
            continue
        kata = info["kata"]
        n = len(kata)
        for i in range(len(token) - n + 1):
            if token[i:i + n] == kata:
                posisi[nama] = i
                break
    return sorted(posisi, key=lambda x: (posisi[x], x))

def perluas_kueri(pertanyaan, ontologi=None, pakai_kata=True, pakai_id_aturan=True):
    ontologi = ontologi or muat_ontologi()
    konsep = deteksi_konsep(pertanyaan, ontologi)
    token_asli = set(POLA_TOKEN.findall(pertanyaan.lower()))

    kata_tambahan, aturan_tambahan = [], []
    for nama in konsep:
        info = ontologi[nama]
        if pakai_kata:
            sumber = [nama] + [n for n in info["induk"] + info["anak"] if n in ontologi and n not in KONSEP_UMUM]
            for n in sumber:
                for k in ontologi[n]["kata"]:
                    if k not in token_asli and k not in kata_tambahan:
                        kata_tambahan.append(k)
        if pakai_id_aturan and 0 < len(info["aturan"]) <= MAKS_ATURAN_PER_KONSEP:
            for r in info["aturan"]:
                if r not in aturan_tambahan:
                    aturan_tambahan.append(r)

    kata_tambahan = kata_tambahan[:MAKS_KATA_TAMBAHAN]
    aturan_tambahan = aturan_tambahan[:MAKS_ATURAN_TOTAL]
    tambahan = kata_tambahan + aturan_tambahan
    kueri = f"{pertanyaan} {' '.join(tambahan)}" if tambahan else pertanyaan
    return kueri, {"konsep": konsep, "kata": kata_tambahan, "aturan": aturan_tambahan}

if __name__ == "__main__":
    teks = " ".join(sys.argv[1:]) or "Apakah ilustrasi digital dilindungi Hak Cipta?"
    kueri, info = perluas_kueri(teks)
    print("Kueri asli :", teks)
    print("Kueri baru :", kueri)
    print("Info       :", info)