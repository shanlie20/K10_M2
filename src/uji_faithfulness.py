import argparse
import json
import sys
from pathlib import Path

import config
import korpus
from ask import jalankan
from llm import OllamaError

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


def uji(h, chunks):
    dikecualikan = semua_sitasi(h["rag"])
    sebelumnya = h.get("faithfulness")
    print(f"Menjalankan {h['id']} tanpa {', '.join(dikecualikan)}", file=sys.stderr)
    keluaran, peringatan = jalankan(h["pertanyaan"], kecualikan=dikecualikan, chunks=chunks)
    tetap = False if keluaran["abstain"] else None
    if (tetap is None and sebelumnya
            and sebelumnya["jawaban_awal"] == h["rag"]["jawaban"]
            and sebelumnya["dikecualikan"] == dikecualikan
            and sebelumnya["sesudah"]["jawaban"] == keluaran["jawaban"]):
        tetap = sebelumnya["tetap_sama_dan_benar"]
    return {
        "jawaban_awal": h["rag"]["jawaban"],
        "dikecualikan": dikecualikan,
        "sesudah": keluaran,
        "peringatan": peringatan,
        "tetap_sama_dan_benar": tetap,
    }


def ringkas(terpilih):
    diuji = [h for h in terpilih if "faithfulness" in h]
    dinilai = [h for h in diuji if h["faithfulness"]["tetap_sama_dan_benar"] is not None]
    dipakai = [h for h in dinilai if h["faithfulness"]["tetap_sama_dan_benar"] is False]
    print("| ID | Chunk dikecualikan | Abstain | Jawaban awal | Jawaban sesudah | Sitasi terbukti dipakai |")
    print("|---|---|---|---|---|---|")
    for h in diuji:
        f = h["faithfulness"]
        status = {None: "belum dinilai", False: "ya", True: "tidak"}[f["tetap_sama_dan_benar"]]
        print(f"| {h['id']} | {', '.join(f['dikecualikan'])} | {'ya' if f['sesudah']['abstain'] else 'tidak'} | "
              f"{f['jawaban_awal'][:60]} | {f['sesudah']['jawaban'][:60]} | {status} |")
    print(f"\nDiuji: {len(diuji)} | dinilai: {len(dinilai)} | belum dinilai: {len(diuji) - len(dinilai)}")
    if dinilai:
        print(f"Proporsi sitasi terbukti dipakai: {len(dipakai)}/{len(dinilai)} = {len(dipakai) / len(dinilai):.0%}")
    if len(diuji) < len(terpilih):
        print(f"[PERINGATAN] {len(terpilih) - len(diuji)} jawaban benar bersitasi belum diuji.", file=sys.stderr)
    if len(diuji) < MINIMAL:
        print(f"[PERINGATAN] Baru {len(diuji)} jawaban benar bersitasi yang diuji, minimal {MINIMAL}.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Uji faithfulness dengan --kecualikan")
    parser.add_argument("--hasil", type=Path, default=config.PATH_HASIL)
    parser.add_argument("--ringkas", action="store_true",
                        help="hitung ulang proporsi tanpa menjalankan model")
    args = parser.parse_args()

    try:
        hasil = muat_json(args.hasil)
        terpilih = pilih(hasil)
        if args.ringkas:
            ringkas(terpilih)
            return
        if not terpilih:
            raise ValueError(f"Belum ada jawaban dengan benar_rag true dan bersitasi di {args.hasil}.")
        chunks = korpus.muat_chunk()
        baru = {h["id"]: uji(h, chunks) for h in terpilih}
        for h in hasil:
            h.pop("faithfulness", None)
            if h["id"] in baru:
                h["faithfulness"] = baru[h["id"]]
        simpan(args.hasil, hasil)
        ringkas(terpilih)
        print(f"\nTersimpan di {args.hasil}. Isi faithfulness.tetap_sama_dan_benar (true atau false) secara manual, "
              "lalu jalankan dengan --ringkas.")
    except (OllamaError, OSError, ValueError) as e:
        print(f"[GAGAL] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
