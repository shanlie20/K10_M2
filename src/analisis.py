import argparse
import json
import sys
from collections import Counter
import config
import eval_retrieval

PATH_PROLOG = config.ROOT / "eval" / "hasil_prolog.json"
PATH_RINGKASAN = config.ROOT / "eval" / "ringkasan_eksperimen.json"
JENIS = ["cq", "parafrase", "twist", "tak_terjawab", "multi_sumber"]
JENIS_PROLOG = {"cq", "parafrase"}
KATEGORI = [
    "Retrieval gagal",
    "Konteks diabaikan",
    "Penalaran salah",
    "Halusinasi",
    "Gagal abstain",
]

def _muat(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

def _sel(nilai):
    dinilai = [v for v in nilai if v is not None]
    teks = f"{sum(1 for v in dinilai if v)}/{len(dinilai)}"
    belum = len(nilai) - len(dinilai)
    return teks + (f" ({belum} belum dinilai)" if belum else "")

def tabel_akurasi(hasil, prolog):
    prolog_per_id = {p["id"]: p.get("benar") for p in (prolog or [])}
    baris = []
    for jenis in JENIS:
        sub = [h for h in hasil if h["jenis"] == jenis]
        if not sub:
            continue
        if jenis in JENIS_PROLOG:
            kolom_prolog = _sel([prolog_per_id.get(h["id"]) for h in sub]) if prolog else "belum ada"
        else:
            kolom_prolog = "Tidak diuji"
        baris.append({
            "jenis": jenis,
            "jumlah": len(sub),
            "prolog": kolom_prolog,
            "qwen_tanpa_retrieval": _sel([h.get("benar_tanpa_retrieval") for h in sub]),
            "rag": _sel([h.get("benar_rag") for h in sub]),
        })
    return baris

def analisis_kesalahan(hasil, gold, chunks_kosong=False):
    salah = [h for h in hasil if h.get("benar_rag") is False]
    hitung = Counter()
    belum_kategori, kategori_asing, petunjuk = [], [], []
    for h in salah:
        kategori = h.get("kategori_kesalahan")
        if not kategori:
            belum_kategori.append(h["id"])
        elif kategori not in KATEGORI:
            kategori_asing.append((h["id"], kategori))
        else:
            hitung[kategori] += 1
        kelompok = eval_retrieval.kelompok_target(h, gold) if gold else []
        if kelompok:
            terambil = set(h["rag"].get("chunk_terambil", []))
            petunjuk.append((h["id"], [sorted(g) for g in kelompok if not g & terambil]))
        else:
            petunjuk.append((h["id"], None))
    return salah, hitung, belum_kategori, kategori_asing, petunjuk

def main():
    parser = argparse.ArgumentParser(description="Ringkasan eksperimen")
    parser.add_argument("--hasil", default=str(config.PATH_HASIL))
    parser.add_argument("--prolog", default=str(PATH_PROLOG))
    parser.add_argument("--keluaran", default=str(PATH_RINGKASAN))
    args = parser.parse_args()

    from pathlib import Path
    hasil = _muat(Path(args.hasil))
    if hasil is None:
        print(f"[GAGAL] {args.hasil} belum ada. Jalankan python src/evaluasi.py dulu.", file=sys.stderr)
        sys.exit(1)
    prolog = _muat(Path(args.prolog))
    gold = _muat(eval_retrieval.PATH_GOLD)

    baris = tabel_akurasi(hasil, prolog)
    print("| Jenis | Jumlah | Prolog | Qwen tanpa retrieval | RAG |")
    print("|---|---|---|---|---|")
    for b in baris:
        print(f"| {b['jenis']} | {b['jumlah']} | {b['prolog']} | {b['qwen_tanpa_retrieval']} | {b['rag']} |")

    salah, hitung, belum, asing, petunjuk = analisis_kesalahan(hasil, gold)
    print(f"\nJawaban RAG yang dinilai salah: {len(salah)}")
    print("| Kategori | Jumlah | Contoh |")
    print("|---|---|---|")
    for k in KATEGORI:
        contoh = ", ".join(h["id"] for h in salah if h.get("kategori_kesalahan") == k)
        print(f"| {k} | {hitung.get(k, 0)} | {contoh or '-'} |")

    peringatan = []
    tak_dinilai = [h["id"] for h in hasil if h.get("benar_rag") is None]
    if tak_dinilai:
        peringatan.append(f"benar_rag belum diisi: {', '.join(tak_dinilai)}")
    if belum:
        peringatan.append(f"jawaban salah tanpa kategori: {', '.join(belum)}")
    for i, k in asing:
        peringatan.append(f"{i}: kategori '{k}' tidak ada di daftar {KATEGORI}")
    for h in hasil:
        if h.get("benar_rag") is True and h.get("kategori_kesalahan"):
            peringatan.append(f"{h['id']}: benar_rag true tetapi kategori_kesalahan terisi")
        if h.get("peringatan_rag"):
            peringatan.append(f"{h['id']}: ada peringatan format dari starter kit")
    if prolog is None:
        peringatan.append(f"{args.prolog} belum ada, kolom Prolog kosong")

    if petunjuk:
        print("\nPetunjuk untuk memilih kategori (bukan keputusan):")
        for i, hilang in petunjuk:
            if hilang is None:
                print(f"  {i}: tidak punya chunk target (misalnya tak_terjawab)")
            elif hilang:
                belum_terpenuhi = "; ".join(" atau ".join(g) for g in hilang)
                print(f"  {i}: aturan belum terpenuhi (chunk aturan atau sumbernya tidak terambil): {belum_terpenuhi}")
            else:
                print(f"  {i}: semua aturan target terpenuhi, kesalahan kemungkinan bukan dari retrieval")

    for p in peringatan:
        print(f"[PERINGATAN] {p}", file=sys.stderr)

    Path(args.keluaran).write_text(
        json.dumps({"akurasi": baris, "kesalahan_rag": dict(hitung), "peringatan": peringatan},
                   ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"\nTersimpan di {args.keluaran}")

if __name__ == "__main__":
    main()