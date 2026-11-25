import json
import re
import sys
from collections import Counter
import config
import korpus

JENIS = ["cq", "parafrase", "twist", "tak_terjawab", "multi_sumber"]
MINIMAL = {"parafrase": 3, "twist": 3, "tak_terjawab": 3, "multi_sumber": 3}
KOLOM = ["id", "jenis", "pertanyaan", "jawaban_benar", "aturan_terkait", "sumber_terkait"]

def _normal(teks):
    return re.sub(r"\s+", " ", teks.lower()).strip()

def main():
    soal = json.loads(config.PATH_PERTANYAAN.read_text(encoding="utf-8"))
    chunks = korpus.muat_chunk()
    sumber_ada = {c["sumber"] for c in chunks}
    masalah = []

    ids = [q.get("id") for q in soal]
    for i, n in Counter(ids).items():
        if n > 1:
            masalah.append(f"ID ganda: {i}")

    for q in soal:
        for k in KOLOM:
            if k not in q:
                masalah.append(f"{q.get('id')}: kolom {k} hilang")
        if q.get("jenis") not in JENIS:
            masalah.append(f"{q.get('id')}: jenis tidak dikenal: {q.get('jenis')}")
        for r in q.get("aturan_terkait", []):
            if not re.fullmatch(r"R(1[0-8]|[1-9])", r):
                masalah.append(f"{q['id']}: ID aturan di luar R1..R18: {r}")
        for s in q.get("sumber_terkait", []):
            if s not in sumber_ada:
                masalah.append(f"{q['id']}: sumber tidak ada di korpus: {s}")
        if q.get("jenis") == "tak_terjawab" and q.get("jawaban_benar") != "abstain":
            masalah.append(f"{q['id']}: tak_terjawab harus berjawaban 'abstain'")
        if q.get("jenis") == "multi_sumber" and len(q.get("sumber_terkait", [])) < 2:
            masalah.append(f"{q['id']}: multi_sumber butuh minimal 2 sumber_terkait")
        for kolom, batas in (("pertanyaan", 20), ("jawaban_benar", 80)):
            teks = _normal(q.get(kolom, ""))
            if len(teks) > batas and any(teks in _normal(c["teks"]) for c in chunks):
                masalah.append(f"{q['id']}: {kolom} muncul utuh di korpus")

    hitung = Counter(q.get("jenis") for q in soal)
    print("Jumlah per jenis:", {j: hitung.get(j, 0) for j in JENIS})
    for j, m in MINIMAL.items():
        if hitung.get(j, 0) < m:
            masalah.append(f"jenis {j}: {hitung.get(j, 0)} dari minimal {m}")

    for m in masalah:
        print("[MASALAH]", m)
    print("Selesai." if not masalah else f"{len(masalah)} masalah.")
    sys.exit(1 if masalah else 0)

if __name__ == "__main__":
    main()