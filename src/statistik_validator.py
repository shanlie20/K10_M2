import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import config
import generasi
import korpus
import validator
from ask import jalankan
from evaluasi import muat_pertanyaan
from llm import OllamaError

PATH_STATISTIK = config.ROOT / "eval" / "statistik_validator.json"


def selisih(sesudah, sebelum):
    return {k: v - sebelum[k] for k, v in sesudah.items() if v - sebelum[k]}


def kumpulkan(soal, chunks):
    rinci = []
    for q in soal:
        print(f"Menjalankan {q['id']}", file=sys.stderr)
        awal_generasi, awal_validator = dict(generasi.STATISTIK), dict(validator.STATISTIK)
        keluaran, peringatan = jalankan(q["pertanyaan"], chunks=chunks)
        rinci.append({
            "id": q["id"],
            "jenis": q["jenis"],
            "abstain": keluaran["abstain"],
            "generasi": selisih(generasi.STATISTIK, awal_generasi),
            "validator": selisih(validator.STATISTIK, awal_validator),
            "peringatan": peringatan,
        })
    return rinci


def ringkas(rinci):
    per_jenis = {}
    for r in rinci:
        data = per_jenis.setdefault(r["jenis"], Counter())
        data["jumlah"] += 1
        data["abstain"] += r["abstain"]
        data.update(r["generasi"])
        data.update(r["validator"])
    return {jenis: dict(data) for jenis, data in per_jenis.items()}


def main():
    parser = argparse.ArgumentParser(description="Hitung seberapa sering validator terpicu")
    parser.add_argument("--keluaran", type=Path, default=PATH_STATISTIK)
    args = parser.parse_args()

    try:
        rinci = kumpulkan(muat_pertanyaan(), korpus.muat_chunk())
    except (OllamaError, OSError, ValueError) as e:
        print(f"[GAGAL] {e}", file=sys.stderr)
        sys.exit(1)

    hasil = {
        "model": config.MODEL_LLM,
        "jumlah_chunk": config.JUMLAH_CHUNK,
        "bobot_embedding": config.BOBOT_EMBEDDING,
        "generasi": generasi.STATISTIK,
        "validator": validator.STATISTIK,
        "per_jenis": ringkas(rinci),
        "per_pertanyaan": rinci,
    }
    args.keluaran.write_text(json.dumps(hasil, ensure_ascii=False, indent=2), encoding="utf-8")

    print("| Ukuran | Jumlah |")
    print("|---|---|")
    print(f"| pertanyaan | {len(rinci)} |")
    for nama, nilai in {**generasi.STATISTIK, **validator.STATISTIK}.items():
        print(f"| {nama} | {nilai} |")
    print(f"\nTersimpan di {args.keluaran}")


if __name__ == "__main__":
    main()
