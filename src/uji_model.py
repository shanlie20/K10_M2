import argparse
import json
import sys
from time import perf_counter

import requests

import config
import korpus
from ask import jalankan
from evaluasi import muat_pertanyaan
from llm import OllamaError


def model_aktif(nama):
    respons = requests.get(f"{config.OLLAMA_URL}/api/ps", timeout=10)
    respons.raise_for_status()
    return next((model for model in respons.json()["models"] if model["name"] == nama), None)


def uji_model(nama, ids):
    soal = {baris["id"]: baris for baris in muat_pertanyaan()}
    if len(ids) != 5 or len(set(ids)) != 5 or set(ids) - soal.keys():
        raise ValueError("Gunakan lima ID pertanyaan yang tersedia dan berbeda.")

    chunks = korpus.muat_chunk()
    sudah_aktif = model_aktif(nama) is not None
    model_awal = config.MODEL_LLM
    config.MODEL_LLM = nama
    hasil = []
    try:
        for id_soal in ids:
            print(f"Menjalankan {id_soal} pada {nama}", file=sys.stderr)
            mulai = perf_counter()
            jawaban, peringatan = jalankan(soal[id_soal]["pertanyaan"], chunks=chunks)
            durasi = perf_counter() - mulai
            model = model_aktif(nama)
            if model is None:
                raise ValueError(f"Ollama tidak melaporkan alokasi model {nama} untuk {id_soal}.")
            hasil.append({
                "id": id_soal,
                "detik": round(durasi, 3),
                "alokasi_byte": model["size"],
                "alokasi_gpu_byte": model["size_vram"],
                "konteks": model.get("context_length"),
                "jawaban": jawaban,
                "peringatan": peringatan,
            })
    finally:
        config.MODEL_LLM = model_awal

    return {
        "model": nama,
        "digest": model["digest"],
        "temperature": config.TEMPERATURE,
        "jumlah_chunk": config.JUMLAH_CHUNK,
        "bobot_embedding": config.BOBOT_EMBEDDING,
        "embedding": config.MODEL_EMBEDDING,
        "model_sudah_aktif": sudah_aktif,
        "hasil": hasil,
    }


def main():
    parser = argparse.ArgumentParser(description="Ukur waktu RAG dan alokasi model pada lima soal.")
    parser.add_argument("--model", choices=("qwen3:4b", "qwen3:8b"), default=config.MODEL_LLM)
    parser.add_argument("--id", nargs=5, metavar="ID", required=True)
    args = parser.parse_args()

    try:
        hasil = uji_model(args.model, args.id)
    except (OllamaError, requests.RequestException, OSError, ValueError) as error:
        parser.exit(1, f"[GAGAL] {error}\n")
    print(json.dumps(hasil, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
