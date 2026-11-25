import sys
import time
import config
import korpus
import llm
import rag

def _ids(daftar):
    return [c["id"] for c in daftar]

def _cek(nama, lolos, detail=""):
    print(f"[{'OK' if lolos else 'GAGAL'}] {nama} {detail}")
    return lolos

def main():
    chunks = korpus.muat_chunk()
    hasil = []

    t0 = time.time()
    top = _ids(rag.ambil_chunk("Apa bunyi R9?", chunks))
    print("   R9 ->", top, f"({time.time() - t0:.1f} dtk, termasuk bangun indeks bila belum ada)")
    hasil.append(_cek("R9 terambil di 5 teratas", "S3_c09" in top))

    boleh = [c for c in chunks if c["id"] != "S3_c09"]
    top = _ids(rag.ambil_chunk("Apa bunyi R9?", boleh))
    hasil.append(_cek("S3_c09 tidak bocor saat dikecualikan", "S3_c09" not in top))

    banyak = []
    asli = llm.embed
    llm.embed = lambda x: (banyak.append(1 if isinstance(x, str) else len(x)) or asli(x))
    try:
        rag.ambil_chunk("Apa bunyi R9?", chunks)
    finally:
        llm.embed = asli
    hasil.append(_cek("File cache ada", rag.PATH_INDEKS.exists(), str(rag.PATH_INDEKS)))
    hasil.append(_cek("Pemanggilan ulang hanya meng-embed pertanyaan", banyak == [1], f"(panggilan embed: {banyak})"))

    top = _ids(rag.ambil_chunk("Berapa lama lisensi internal foto berlaku?", chunks))
    print("   Lisensi ->", top)
    hasil.append(_cek("S3_c18 dan S2_c03 terambil", {"S3_c18", "S2_c03"} <= set(top)))

    print(f"{sum(hasil)}/{len(hasil)} cek lolos. k = {config.JUMLAH_CHUNK}, bobot embedding = {config.BOBOT_EMBEDDING}")
    sys.exit(0 if all(hasil) else 1)

if __name__ == "__main__":
    main()