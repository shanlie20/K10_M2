import argparse
import json
import sys
from pathlib import Path

_BONUS = Path(__file__).resolve().parent
for _p in (_BONUS, _BONUS.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ask
import config
import ekspansi
import graf
import korpus
import rag
from format_keluaran import susun_keluaran, validasi_keluaran  # noqa: E402
from llm import OllamaError

def ambil_chunk_bonus(pertanyaan, chunks, k=config.JUMLAH_CHUNK, bobot=config.BOBOT_EMBEDDING,
                      b02=False, b03=False, jatah=2):
    info = {}
    kueri = pertanyaan
    if b02:
        kueri, info["b02"] = ekspansi.perluas_kueri(pertanyaan)
    terambil = rag.ambil_chunk(kueri, chunks, k, bobot)
    if b03:
        g = graf.bangun_graf(chunks)
        terambil, info["b03"] = graf.tambah_tetangga(g, pertanyaan, terambil, chunks, k, jatah)
    info["kueri"] = kueri
    return terambil, info

def jalankan(pertanyaan, b02=False, b03=False, kecualikan=None, chunks=None, jatah=2):
    if chunks is None:
        chunks = korpus.muat_chunk()
    kecualikan = set(kecualikan or [])
    chunks_boleh = [c for c in chunks if c["id"] not in kecualikan]

    terambil, info = ambil_chunk_bonus(pertanyaan, chunks_boleh, b02=b02, b03=b03, jatah=jatah)
    bocor = [c["id"] for c in terambil if c["id"] in kecualikan]
    if bocor:
        raise RuntimeError(f"Chunk yang dikecualikan ikut terambil: {bocor}")

    hasil = rag.buat_jawaban(pertanyaan, terambil)
    keluaran = susun_keluaran(pertanyaan, hasil, terambil)
    return keluaran, validasi_keluaran(keluaran, terambil), info

def main():
    parser = argparse.ArgumentParser(description="Sistem RAG IF4070 dengan bonus B02 dan B03")
    parser.add_argument("pertanyaan")
    parser.add_argument("--tanpa-retrieval", action="store_true")
    parser.add_argument("--kecualikan", nargs="*", default=[], metavar="ID_CHUNK")
    parser.add_argument("--b02", action="store_true", help="perluas kueri dengan ontologi")
    parser.add_argument("--b03", action="store_true", help="tambah chunk tetangga dari graf")
    parser.add_argument("--jatah", type=int, default=2, help="jumlah chunk graf yang boleh menggantikan (B03)")
    args = parser.parse_args()

    try:
        if args.tanpa_retrieval or not (args.b02 or args.b03):
            keluaran, peringatan = ask.jalankan(args.pertanyaan, args.tanpa_retrieval, args.kecualikan)
            info = {}
        else:
            keluaran, peringatan, info = jalankan(args.pertanyaan, args.b02, args.b03, args.kecualikan, jatah=args.jatah)
    except (OllamaError, FileNotFoundError, NotImplementedError, ValueError, RuntimeError) as e:
        print(f"[GAGAL] {e}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(keluaran, ensure_ascii=False, indent=2))
    for p in peringatan:
        print(f"[PERINGATAN] {p}", file=sys.stderr)
    if info:
        print(f"[BONUS] {json.dumps(info, ensure_ascii=False)}", file=sys.stderr)

if __name__ == "__main__":
    main()