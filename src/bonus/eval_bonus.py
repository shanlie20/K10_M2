import argparse
import json
import sys
from pathlib import Path

_BONUS = Path(__file__).resolve().parent
for _p in (_BONUS, _BONUS.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import config
import ekspansi
import eval_retrieval
import graf
import korpus
import rag

PATH_KELUARAN = config.ROOT / "eval" / "bonus" / "hasil_retrieval_bonus.json"
VARIAN = (
    ("dasar", False, False),
    ("b02", True, False),
    ("b03", False, True),
    ("b02+b03", True, True),
)

def rata(nilai):
    return sum(nilai) / len(nilai) if nilai else float("nan")

def ambil_varian(q, chunks, g, ontologi, komponen, k, bobot, b02, b03, jatah):
    kunci = "b02" if b02 else "asli"
    terambil = rag.urutkan(chunks, komponen[kunci], bobot, k)
    if b03:
        terambil, _ = graf.tambah_tetangga(g, q["pertanyaan"], terambil, chunks, k, jatah, ontologi)
    return {c["id"] for c in terambil}

def hitung(soal, gold, chunks, k, bobot, jatah, pakai_embedding):
    ontologi = ekspansi.muat_ontologi()
    g = graf.bangun_graf(chunks, ontologi)
    hasil = {nama: [] for nama, _, _ in VARIAN}
    for q in soal:
        target = eval_retrieval.chunk_target(q, gold)
        if not target:
            continue
        kelompok = eval_retrieval.kelompok_target(q, gold)
        print(f"  {q['id']} ({q['jenis']})", file=sys.stderr)
        kueri, info = ekspansi.perluas_kueri(q["pertanyaan"], ontologi)
        komponen = {
            "asli": rag.hitung_komponen(q["pertanyaan"], chunks, pakai_embedding),
            "b02": rag.hitung_komponen(kueri, chunks, pakai_embedding),
        }
        for nama, b02, b03 in VARIAN:
            ambil = ambil_varian(q, chunks, g, ontologi, komponen, k, bobot, b02, b03, jatah)
            ada = target & ambil
            hasil[nama].append({
                "id": q["id"], "jenis": q["jenis"], "target": sorted(target),
                "recall": len(ada) / len(target),
                "hit": 1.0 if ada else 0.0,
                "aturan": sum(1 for x in kelompok if x & ambil) / len(kelompok),
                "hilang": sorted(target - ambil),
                "terambil": sorted(ambil),
                "konsep": info["konsep"], "kueri": kueri if b02 else q["pertanyaan"],
            })
    return hasil

def ringkas(baris):
    return {"n": len(baris), "recall": rata([b["recall"] for b in baris]),
            "hit": rata([b["hit"] for b in baris]), "recall_aturan": rata([b["aturan"] for b in baris])}

def main():
    parser = argparse.ArgumentParser(description="Recall retrieval dengan dan tanpa bonus")
    parser.add_argument("--k", type=int, default=config.JUMLAH_CHUNK)
    parser.add_argument("--bobot", type=float, default=config.BOBOT_EMBEDDING)
    parser.add_argument("--jatah", type=int, default=2, help="jumlah chunk graf yang menggantikan (B03)")
    parser.add_argument("--tanpa-embedding", action="store_true", help="hanya BM25, bobot embedding 0, tanpa Ollama")
    parser.add_argument("--keluaran", type=Path, default=PATH_KELUARAN)
    args = parser.parse_args()

    bobot = 0.0 if args.tanpa_embedding else args.bobot
    soal = json.loads(config.PATH_PERTANYAAN.read_text(encoding="utf-8"))
    gold = json.loads(eval_retrieval.PATH_GOLD.read_text(encoding="utf-8"))
    chunks = korpus.muat_chunk()

    print("Menghitung skor tiap pertanyaan...", file=sys.stderr)
    hasil = hitung(soal, gold, chunks, args.k, bobot, args.jatah, not args.tanpa_embedding)

    jenis_semua = ["cq", "parafrase", "twist", "multi_sumber"]
    print(f"\nk = {args.k}, bobot_embedding = {bobot}, jatah graf = {args.jatah}")
    print(f"{'varian':10} | {'n':>3} | {'recall':>6} | {'hit':>5} | {'aturan':>6} | multi_sumber (recall, aturan)")
    ringkasan = {}
    for nama, _, _ in VARIAN:
        semua = ringkas(hasil[nama])
        per_jenis = {j: ringkas([b for b in hasil[nama] if b["jenis"] == j]) for j in jenis_semua}
        ringkasan[nama] = {"semua": semua, "per_jenis": per_jenis}
        ms = per_jenis["multi_sumber"]
        print(f"{nama:10} | {semua['n']:>3} | {semua['recall']:.3f}  | {semua['hit']:.3f} | {semua['recall_aturan']:.3f}  | "
              f"{ms['recall']:.3f}, {ms['recall_aturan']:.3f}")

    perubahan = {}
    dasar = {b["id"]: b for b in hasil["dasar"]}
    for nama, _, _ in VARIAN[1:]:
        dipulihkan, memburuk = {}, {}
        for b in hasil[nama]:
            d = dasar[b["id"]]
            pulih = sorted(set(d["hilang"]) - set(b["hilang"]))
            buruk = sorted(set(b["hilang"]) - set(d["hilang"]))
            if pulih:
                dipulihkan[b["id"]] = pulih
            if buruk:
                memburuk[b["id"]] = buruk
        perubahan[nama] = {"dipulihkan": dipulihkan, "memburuk": memburuk}
        print(f"\n{nama} dibanding dasar")
        print(f"  chunk target dipulihkan : {dipulihkan or '-'}")
        print(f"  chunk target jadi hilang: {memburuk or '-'}")

    keluaran = {
        "k": args.k, "bobot_embedding": bobot, "jatah_graf": args.jatah,
        "catatan": "Hanya retrieval. Set pertanyaan sama dengan set evaluasi dan ALIAS ditulis tangan, bukan ukuran generalisasi.",
        "ringkasan": ringkasan, "perubahan_dibanding_dasar": perubahan, "per_pertanyaan": hasil,
    }
    args.keluaran.parent.mkdir(parents=True, exist_ok=True)
    args.keluaran.write_text(json.dumps(keluaran, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nHasil tersimpan di {args.keluaran}")

if __name__ == "__main__":
    main()