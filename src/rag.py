import config
import generasi
import llm
import validator


def ambil_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK):
    """
    Pilih chunk yang paling relevan dengan pertanyaan.

    Masukan
        pertanyaan  teks pertanyaan pengguna
        chunks      list chunk yang boleh diambil. Chunk yang dikecualikan
                    dengan opsi --kecualikan sudah dibuang sebelum fungsi ini dipanggil
        k           jumlah chunk yang diambil

    Keluaran berupa list chunk terurut dari yang paling relevan.
    Metode retrieval ditentukan oleh kelompok.
    """
    raise NotImplementedError("ambil_chunk belum diimplementasikan")


def buat_jawaban(pertanyaan, chunk_terambil):
    """
    Hasilkan jawaban dan explanation dari chunk yang terambil.

    Keluaran berupa dict dengan kolom berikut.
        jawaban             teks jawaban, atau alasan penolakan jika abstain
        abstain             True jika bukti di chunk tidak cukup
        sitasi              list ID chunk yang mendukung jawaban
        langkah_penalaran   list dict berisi "klaim", "sitasi", dan "aturan"

    Prompt dan cara memastikan sitasi serta ID aturan valid ditentukan oleh kelompok.
    """
    # Prompt dan pembacaan keluaran Qwen ada di generasi.py, pemeriksaan sitasi dan aturan di validator.py.
    hasil = generasi.buat_jawaban_llm(pertanyaan, chunk_terambil)
    return validator.validasi_dan_perbaiki(hasil, chunk_terambil)


def jawab_tanpa_retrieval(pertanyaan):
    return llm.chat(
        "Jawab pertanyaan berikut dengan singkat dan jelas dalam bahasa Indonesia.",
        pertanyaan,
    )
