import argparse
import json
import sys
from pathlib import Path

import config
import korpus
from ask import jalankan
from llm import OllamaError

PATH_FAITHFULNESS = config.ROOT / "eval" / "hasil_faithfulness.json"
MINIMAL = 10


def muat_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def simpan(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def semua_sitasi(keluaran):
    daftar = list(keluaran.get("sitasi") or [])
    for langkah in keluaran.get("langkah_penalaran") or []:
        daftar += langkah.get("sitasi") or []
    return sorted(set(daftar))


def pilih(hasil):
    return [h for h in hasil
            if h.get("benar_rag") is True and not h["rag"].get("abstain") and semua_sitasi(h["rag"])]


def uji(terpilih, chunks, lama):
    daftar = []
    for h in terpilih:
        dikecualikan = semua_sitasi(h["rag"])
        sebelumnya = lama.get(h["id"])
        print(f"Menjalankan {h['id']} tanpa {', '.join(dikecualikan)}", file=sys.stderr)
        keluaran, peringatan = jalankan(h["pertanyaan"], kecualikan=dikecualikan, chunks=chunks)
        tetap = False if keluaran["abstain"] else None
        if (tetap is None and sebelumnya
                and sebelumnya["jawaban_awal"] == h["rag"]["jawaban"]
                and sebelumnya["dikecualikan"] == dikecualikan
                and sebelumnya["sesudah"]["jawaban"] == keluaran["jawaban"]):
            tetap = sebelumnya["tetap_sama_dan_benar"]
        daftar.append({
            "id": h["id"],
            "jenis": h["jenis"],
            "pertanyaan": h["pertanyaan"],
            "jawaban_benar": h["jawaban_benar"],
            "jawaban_awal": h["rag"]["jawaban"],
            "dikecualikan": dikecualikan,
            "sesudah": keluaran,
            "peringatan": peringatan,
            "tetap_sama_dan_benar": tetap,
        })
    return daftar


def ringkas(daftar):
    dinilai = [d for d in daftar if d["tetap_sama_dan_benar"] is not None]
    dipakai = [d for d in dinilai if d["tetap_sama_dan_benar"] is False]
    print("| ID | Chunk dikecualikan | Abstain | Jawaban awal | Jawaban sesudah | Sitasi terbukti dipakai |")
    print("|---|---|---|---|---|---|")
    for d in daftar:
        status = {None: "belum dinilai", False: "ya", True: "tidak"}[d["tetap_sama_dan_benar"]]
        print(f"| {d['id']} | {', '.join(d['dikecualikan'])} | {'ya' if d['sesudah']['abstain'] else 'tidak'} | "
              f"{d['jawaban_awal'][:60]} | {d['sesudah']['jawaban'][:60]} | {status} |")
    print(f"\nDiuji: {len(daftar)} | dinilai: {len(dinilai)} | belum dinilai: {len(daftar) - len(dinilai)}")
    if dinilai:
        print(f"Proporsi sitasi terbukti dipakai: {len(dipakai)}/{len(dinilai)} = {len(dipakai) / len(dinilai):.0%}")
    if len(daftar) < MINIMAL:
        print(f"[PERINGATAN] Baru {len(daftar)} jawaban benar bersitasi, minimal {MINIMAL}.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Uji faithfulness dengan --kecualikan")
    parser.add_argument("--hasil", type=Path, default=config.PATH_HASIL)
    parser.add_argument("--keluaran", type=Path, default=PATH_FAITHFULNESS)
    parser.add_argument("--ringkas", action="store_true",
                        help="hitung ulang proporsi dari berkas keluaran tanpa menjalankan model")
    args = parser.parse_args()

    try:
        if args.ringkas:
            ringkas(muat_json(args.keluaran))
            return
        terpilih = pilih(muat_json(args.hasil))
        if not terpilih:
            raise ValueError(f"Belum ada jawaban dengan benar_rag true dan bersitasi di {args.hasil}.")
        lama = {d["id"]: d for d in muat_json(args.keluaran)} if args.keluaran.exists() else {}
        daftar = uji(terpilih, korpus.muat_chunk(), lama)
        simpan(args.keluaran, daftar)
        ringkas(daftar)
        print(f"\nTersimpan di {args.keluaran}. Isi tetap_sama_dan_benar (true atau false) secara manual, "
              "lalu jalankan dengan --ringkas.")
    except (OllamaError, OSError, ValueError) as e:
        print(f"[GAGAL] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
