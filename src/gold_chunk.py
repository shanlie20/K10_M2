import json
import re
import sys
import config
import korpus

PATH_GOLD = config.ROOT / "eval" / "gold_chunk.json"

POLA_AWALAN_S1 = re.compile(
    r"^UU 28/2014, .*?Pasal (\d+)(?: (angka|ayat) (\d+|\([^)]*\)(?: sampai \(\d+\))?))?\. "
)
POLA_AYAT = re.compile(r"(?:^|(?<=[.:;]\s))\((\d+)\)\s(?=[A-Z0-9])")


def _ayat_dalam_chunk(isi):
    hasil = []
    for m in POLA_AYAT.finditer(isi):
        nomor = int(m.group(1))
        if not hasil or nomor == hasil[-1] + 1:
            hasil.append(nomor)
    return hasil

def _tambah(peta, kunci, id_chunk):
    daftar = peta.setdefault(kunci, [])
    if id_chunk not in daftar:
        daftar.append(id_chunk)

def _peta_s1(chunks):
    peta = {}
    for c in chunks:
        m = POLA_AWALAN_S1.match(c["teks"])
        if not m:
            raise ValueError(f"Awalan S1 tidak dikenali di {c['id']}")
        pasal, jenis, label = m.group(1), m.group(2), m.group(3)
        isi = c["teks"][m.end():]
        _tambah(peta, f"S1 Pasal {pasal}", c["id"])
        if jenis == "angka":
            _tambah(peta, f"S1 Pasal {pasal} angka {label}", c["id"])
        else:
            for nomor in _ayat_dalam_chunk(isi):
                _tambah(peta, f"S1 Pasal {pasal} ayat ({nomor})", c["id"])
            if jenis == "ayat":
                angka = [int(x) for x in re.findall(r"\d+", label)]
                terbaca = _ayat_dalam_chunk(isi)
                if terbaca[:1] != angka[:1] or terbaca[-1:] != angka[-1:]:
                    raise ValueError(f"Label ayat {label} tidak cocok dengan isi {c['id']}: {terbaca}")
    return peta

def _peta_s2(chunks):
    peta = {}
    for c in chunks:
        m = re.match(r"^Kebijakan foto dan ilustrasi Warta IFN \(S2\)(?:, (Pasal K\d+|Contoh penerapan \d+|Definisi))?\. ", c["teks"])
        if not m:
            raise ValueError(f"Awalan S2 tidak dikenali di {c['id']}")
        _tambah(peta, f"S2 {m.group(1) or 'Pembuka'}", c["id"])
        if "Ruang lingkup:" in c["teks"]:
            _tambah(peta, "S2 Ruang lingkup", c["id"])
    return peta

def _peta_s3(chunks):
    peta = {}
    for c in chunks:
        m = re.match(r"^(R\d+)\. ", c["teks"])
        if not m:
            raise ValueError(f"Awalan S3 tidak dikenali di {c['id']}")
        _tambah(peta, f"S3 {m.group(1)}", c["id"])
    return peta

def _rujukan_aturan(teks_aturan, peta):
    m = re.search(r"Sumber: (S\d) (Pasal K\d+|Pasal \d+)(.*?)\.(?: Catatan:|$)", teks_aturan)
    if not m:
        raise ValueError(f"Kolom Sumber tidak terbaca: {teks_aturan[:60]}")
    sumber, pasal, sisa = m.group(1), m.group(2), m.group(3)
    if sumber == "S2":
        return f"{sumber} {pasal}", list(peta[f"S2 {pasal}"])
    nomor = pasal.split()[1]
    rujukan = f"{sumber} {pasal}{sisa}"
    angka = re.search(r"angka (\d+)", sisa)
    if angka:
        return rujukan, list(peta[f"S1 Pasal {nomor} angka {angka.group(1)}"])
    ayat = sorted({int(x) for x in re.findall(r"\((\d+)\)", sisa)})
    if ayat:
        hasil = []
        for a in ayat:
            for id_chunk in peta[f"S1 Pasal {nomor} ayat ({a})"]:
                if id_chunk not in hasil:
                    hasil.append(id_chunk)
        return rujukan, hasil
    return rujukan, list(peta[f"S1 Pasal {nomor}"])

def bangun_gold(chunks):
    per_sumber = {}
    for c in chunks:
        per_sumber.setdefault(c["sumber"], []).append(c)
    peta = {}
    for kode, fungsi in (("S1", _peta_s1), ("S2", _peta_s2), ("S3", _peta_s3)):
        peta.update(fungsi(per_sumber.get(kode, [])))

    aturan = {}
    for c in per_sumber.get("S3", []):
        nomor = re.match(r"^(R\d+)\. ", c["teks"]).group(1)
        rujukan, chunk_rujukan = _rujukan_aturan(c["teks"], peta)
        aturan[nomor] = {"chunk_aturan": c["id"], "rujukan": rujukan, "chunk_rujukan": chunk_rujukan}

    id_ada = {c["id"] for c in chunks}
    for kunci, daftar in peta.items():
        for id_chunk in daftar:
            assert id_chunk in id_ada, (kunci, id_chunk)
    return {
        "catatan": (
            "Dibangun otomatis oleh src/gold_chunk.py dari data/chunks.jsonl. 'peta' memetakan Pasal, ayat, angka, "
            "bagian S2, dan aturan S3 ke ID chunk. 'aturan' memetakan tiap aturan Rn ke chunk aturannya dan ke chunk "
            "sumber yang dirujuk kolom Sumber. Jalankan ulang bila korpus berubah."
        ),
        "jumlah_chunk": len(chunks),
        "aturan": aturan,
        "peta": peta,
    }

def main():
    chunks = korpus.muat_chunk()
    gold = bangun_gold(chunks)
    PATH_GOLD.parent.mkdir(parents=True, exist_ok=True)
    with open(PATH_GOLD, "w", encoding="utf-8") as f:
        json.dump(gold, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{len(gold['peta'])} kunci peta, {len(gold['aturan'])} aturan ke {PATH_GOLD}", file=sys.stderr)

if __name__ == "__main__":
    main()