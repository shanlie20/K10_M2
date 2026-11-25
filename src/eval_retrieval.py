import argparse
import json
import sys
import config
import korpus
import rag

PATH_GOLD = config.ROOT / "eval" / "gold_chunk.json"
PATH_KELUARAN = config.ROOT / "eval" / "hasil_retrieval.json"
DAFTAR_K = [1, 3, 5, 8, 10]
DAFTAR_BOBOT = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
EXTRA_TARGET = {
    "Q09": ["S1_c020"],
    "Q28": ["S2_c06"],
}

def kelompok_target(q, gold):
    kelompok = [{c} for c in EXTRA_TARGET.get(q["id"], [])]
    for r in q["aturan_terkait"]:
        info = gold["aturan"][r]
        kelompok.append({info["chunk_aturan"], *info["chunk_rujukan"]})
    return kelompok

def chunk_target(q, gold):
    return set().union(*kelompok_target(q, gold)) if q["aturan_terkait"] or q["id"] in EXTRA_TARGET else set()

def rata(nilai):
    return sum(nilai) / len(nilai) if nilai else float("nan")

def hitung_semua(soal, gold, chunks, pakai_embedding=True):
    hasil = []
    for q in soal:
        target = chunk_target(q, gold)
        if not target:
            continue
        print(f"  {q['id']} ({q['jenis']})", file=sys.stderr)
        hasil.append((q, (target, kelompok_target(q, gold)), rag.hitung_komponen(q["pertanyaan"], chunks, pakai_embedding)))
    return hasil

def recall_dan_hit(hasil, chunks, bobot, k):
    recall, hit, rinci, per_aturan = [], [], {}, []
    for q, (target, kelompok), komponen in hasil:
        ambil = {c["id"] for c in rag.urutkan(chunks, komponen, bobot, k)}
        ada = target & ambil
        recall.append(len(ada) / len(target))
        hit.append(1.0 if ada else 0.0)
        per_aturan.append(sum(1 for g in kelompok if g & ambil) / len(kelompok))
        rinci[q["id"]] = {"jenis": q["jenis"], "target": sorted(target), "hilang": sorted(target - ambil),
                          "kelompok_belum": [sorted(g) for g in kelompok if not g & ambil]}
    return recall, hit, rinci, per_aturan

def cetak_tabel(judul, hasil, chunks, jenis=None):
    sub = [h for h in hasil if jenis is None or h[0]["jenis"] == jenis]
    print(f"\n{judul} (n = {len(sub)})")
    print("bobot_emb | " + " | ".join(f"R@{k}" for k in DAFTAR_K) + "   || recall aturan: " + " | ".join(f"A@{k}" for k in DAFTAR_K))
    for b in DAFTAR_BOBOT:
        hit = [recall_dan_hit(sub, chunks, b, k) for k in DAFTAR_K]
        kiri = " | ".join(f"{rata(h[0]):.2f}" for h in hit)
        kanan = " | ".join(f"{rata(h[3]):.2f}" for h in hit)
        print(f"   {b:.1f}    | {kiri}   ||                  {kanan}")

def main():
    parser = argparse.ArgumentParser(description="Recall@k retrieval")
    parser.add_argument("--bandingkan-awalan", action="store_true",
                        help="bandingkan dengan dan tanpa awalan search_query/search_document (bangun indeks kedua)")
    args = parser.parse_args()

    soal = json.loads(config.PATH_PERTANYAAN.read_text(encoding="utf-8"))
    gold = json.loads(PATH_GOLD.read_text(encoding="utf-8"))
    chunks = korpus.muat_chunk()

    print("Menghitung skor tiap pertanyaan...", file=sys.stderr)
    hasil = hitung_semua(soal, gold, chunks)

    cetak_tabel("Recall@k rata-rata, semua jenis bertarget", hasil, chunks)
    for jenis in ("cq", "parafrase", "twist", "multi_sumber"):
        cetak_tabel(f"Recall@k jenis {jenis}", hasil, chunks, jenis)

    k, b = config.JUMLAH_CHUNK, config.BOBOT_EMBEDDING
    recall, hit, rinci, per_aturan = recall_dan_hit(hasil, chunks, b, k)
    print(f"\nKonfigurasi saat ini: k = {k}, bobot_embedding = {b}")
    print(f"recall@{k} = {rata(recall):.3f}, hit@{k} = {rata(hit):.3f}, recall aturan@{k} = {rata(per_aturan):.3f}")
    print("(recall aturan: sebuah aturan terpenuhi bila chunk aturannya ATAU chunk sumbernya terambil)")
    gagal = {i: v for i, v in rinci.items() if v["hilang"]}
    print(f"\nPertanyaan dengan chunk target yang belum terambil ({len(gagal)} dari {len(rinci)}):")
    for i, v in gagal.items():
        print(f"  {i} [{v['jenis']}] hilang: {', '.join(v['hilang'])}")

    keluaran = {
        "k": k,
        "bobot_embedding": b,
        "recall_rata": rata(recall),
        "hit_rata": rata(hit),
        "recall_aturan_rata": rata(per_aturan),
        "tabel": {
            str(bb): {str(kk): {"recall": rata(recall_dan_hit(hasil, chunks, bb, kk)[0]),
                                "recall_aturan": rata(recall_dan_hit(hasil, chunks, bb, kk)[3])} for kk in DAFTAR_K}
            for bb in DAFTAR_BOBOT
        },
        "per_pertanyaan": rinci,
    }

    if args.bandingkan_awalan:
        asli = (rag.AWALAN_DOKUMEN, rag.AWALAN_QUERY)
        rag.AWALAN_DOKUMEN = rag.AWALAN_QUERY = ""
        print("\nMenghitung ulang tanpa awalan (indeks kedua dibangun)...", file=sys.stderr)
        try:
            tanpa = hitung_semua(soal, gold, chunks)
        finally:
            rag.AWALAN_DOKUMEN, rag.AWALAN_QUERY = asli
        cetak_tabel("TANPA awalan, semua jenis bertarget", tanpa, chunks)
        keluaran["recall_rata_tanpa_awalan"] = rata(recall_dan_hit(tanpa, chunks, b, k)[0])
        keluaran["recall_aturan_tanpa_awalan"] = rata(recall_dan_hit(tanpa, chunks, b, k)[3])

    PATH_KELUARAN.write_text(json.dumps(keluaran, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nHasil tersimpan di {PATH_KELUARAN}")

if __name__ == "__main__":
    main()