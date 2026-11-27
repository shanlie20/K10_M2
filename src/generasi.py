# Pembentukan jawaban dari chunk terambil: prompt ke Qwen, baca JSON, ulang satu kali (T10).
import json
import re

import llm

# Daftar aturan final R1 sampai R18 (beku sejak Milestone 1), satu-satunya ID aturan yang sah.
ID_ATURAN_SAH = tuple(f"R{i}" for i in range(1, 19))
POLA_ID_ATURAN = re.compile(r"\bR(\d+)\b")
# Rujukan "Sumber: S1 Pasal ..." pada chunk aturan, dan kepala chunk S1 serta S2.
POLA_SUMBER = re.compile(r"Sumber: (S\d+) Pasal (K?\d+)(.*?)(?:\. Catatan|\.?$)")
POLA_KEPALA_S1 = re.compile(r"^UU 28/2014, (?:.*?, )?Pasal (\d+)(?: ayat \((\d+)\)(?: sampai \((\d+)\))?| angka (\d+))?\.")
POLA_KEPALA_S2 = re.compile(r"\(S2\), Pasal (K\d+)\.")

PROMPT_SISTEM = (
    "Kamu adalah asisten tanya jawab untuk domain hak cipta foto dan ilustrasi. "
    "Sumber pengetahuanmu hanya tiga: Undang-Undang Nomor 28 Tahun 2014 tentang Hak Cipta (kode S1), "
    "kebijakan fiktif media kampus Warta IFN (kode S2), dan daftar aturan R1 sampai R18 (kode S3).\n"
    "\n"
    "ATURAN MENJAWAB\n"
    "1. Jawab hanya berdasarkan KONTEKS yang diberikan pengguna. Jangan memakai pengetahuan di luar "
    "konteks, termasuk pengetahuan umum tentang hak cipta.\n"
    "2. Jika kebijakan atau house rules dalam konteks berbeda dari pengetahuan umum, ikuti konteks.\n"
    "3. Setiap potongan konteks diberi label ID dalam kurung siku, misalnya [S1_c03]. Pakai label itu "
    "untuk sitasi. Jangan membuat ID yang tidak ada di konteks.\n"
    "4. Jika konteks tidak memuat informasi yang cukup untuk menjawab, jangan menebak. Isi abstain "
    "dengan true, isi jawaban dengan satu kalimat alasan penolakan, serta kosongkan sitasi dan "
    "langkah_penalaran.\n"
    "5. Jawaban singkat, jelas, dan berbahasa Indonesia. Untuk pertanyaan ya atau tidak, awali jawaban "
    "dengan kata Ya atau Tidak.\n"
    "6. Susun langkah_penalaran lebih dulu sebagai dasar jawaban: urutan klaim, masing-masing satu "
    "kalimat. Setiap klaim memuat sitasi (ID potongan konteks yang mendukung klaim itu, dan harus "
    "termasuk dalam sitasi jawaban) serta aturan.\n"
    "7. ID aturan yang sah hanya R1 sampai R18. Potongan konteks yang memuat aturan ditandai "
    "(memuat aturan Rn) di samping labelnya. Isi aturan pada sebuah klaim hanya dengan ID yang "
    "ditandai pada potongan yang kamu sitasi untuk klaim itu. Potongan bertanda (dasar aturan Rn) adalah "
    "sumber aturan Rn, sehingga klaim yang bersandar padanya diisi Rn. Jika klaim tidak bersandar pada "
    "aturan bertanda, isi aturan dengan null.\n"
    "8. Masa berlaku N bulan sejak tanggal tertentu berakhir pada tanggal yang sama N bulan kemudian, "
    "tanpa dikurangi satu hari (12 bulan sejak 5 Mei 2026 berakhir pada 5 Mei 2027). Tulis tiap langkah "
    "hitungan sebagai klaim tersendiri.\n"
    "\n"
    "FORMAT KELUARAN: balas hanya dengan satu objek JSON, tanpa teks lain dan tanpa tanda kutip miring "
    "tiga, dengan kolom berikut, ditulis berurutan seperti di bawah.\n"
    '{"langkah_penalaran": [{"klaim": "<satu kalimat>", "sitasi": ["<ID potongan konteks>"], '
    '"aturan": <ID aturan bertanda, atau null>}], '
    '"jawaban": "<teks jawaban>", "abstain": <true atau false>, "sitasi": ["<ID potongan konteks>"]}\n'
    "Isi semua tanda <...> dari konteks dan pertanyaan yang diberikan. Jangan menyalin tanda <...> itu."
)

CATATAN_ULANG = (
    "\n\nCATATAN: balasanmu sebelumnya tidak dapat dibaca sebagai JSON dengan kolom jawaban. "
    "Balas ulang hanya dengan satu objek JSON sesuai format."
)

# Prompt pemeriksaan kecukupan konteks (T13): hanya menilai bisa dijawab atau tidak, belum menjawab.
PROMPT_CUKUP = (
    "Kamu menilai apakah KONTEKS memuat aturan, definisi, atau fakta yang dapat dipakai untuk menjawab "
    "PERTANYAAN. Jangan menjawab pertanyaannya.\n"
    "Isi cukup dengan true jika konteks memuat aturan atau fakta yang relevan, walaupun jawabannya perlu "
    "penalaran, perhitungan, atau penerapan aturan pada fakta yang diberikan di pertanyaan. Konteks tidak "
    "perlu menyebut jawaban akhirnya secara eksplisit.\n"
    "Isi cukup dengan false hanya jika pertanyaan menanyakan hal khusus yang tidak ada sama sekali di konteks, "
    "misalnya nama orang atau jabatan, angka, tarif, denda, jumlah, atau aturan negara dan lembaga lain.\n"
    "Isi false juga jika pertanyaan bergantung pada istilah atau jenis khusus, misalnya nama jenis lisensi, "
    "produk, atau layanan, yang tidak disebut di potongan konteks mana pun.\n"
    "Selain itu, jika ragu, isi true.\n"
    "Isi alasan dengan satu kalimat yang menyebut informasi apa yang dicari dan ada atau tidaknya di konteks.\n"
    "Balas hanya dengan satu objek JSON: "
    '{"alasan": "<satu kalimat>", "cukup": <true atau false>}'
)

SKEMA_CUKUP = {
    "type": "object",
    "properties": {"alasan": {"type": "string"}, "cukup": {"type": "boolean"}},
    "required": ["alasan", "cukup"],
}

# Penghitung untuk laporan: panggilan model, diulang, gagal dibaca, dan ditolak sebelum menjawab.
STATISTIK = {"panggilan": 0, "diulang": 0, "gagal_baca": 0, "ditolak_awal": 0}


# ID aturan sah yang tertulis di teks chunk, urut kemunculan tanpa duplikat.
def aturan_di_chunk(teks):
    ditemukan = []
    for nomor in POLA_ID_ATURAN.findall(teks):
        id_aturan = f"R{nomor}"
        if id_aturan in ID_ATURAN_SAH and id_aturan not in ditemukan:
            ditemukan.append(id_aturan)
    return ditemukan


# Apakah kepala chunk sumber cocok dengan rujukan (kode, pasal, rincian ayat atau angka) pada sebuah aturan.
def _cocok_sumber(chunk, kode, pasal, rincian):
    if chunk.get("sumber") != kode:
        return False
    if kode == "S2":
        kepala = POLA_KEPALA_S2.search(chunk["teks"][:120])
        return bool(kepala) and kepala.group(1) == pasal
    kepala = POLA_KEPALA_S1.match(chunk["teks"])
    if not kepala or kepala.group(1) != pasal:
        return False
    angka = re.search(r"angka (\d+)", rincian)
    if angka:
        return kepala.group(4) == angka.group(1)
    ayat = [int(a) for a in re.findall(r"\((\d+)\)", rincian)]
    if not ayat or not kepala.group(2):
        return True
    awal = int(kepala.group(2))
    akhir = int(kepala.group(3) or awal)
    return any(awal <= a <= akhir for a in ayat)


# Peta ID chunk sumber ke daftar (ID aturan, ID chunk aturan) berdasarkan chunk aturan yang ikut terambil.
def dasar_aturan(chunks):
    peta = {}
    for aturan in chunks:
        sumber = POLA_SUMBER.search(aturan["teks"])
        kepala = re.match(r"(R\d+)\.", aturan["teks"])
        if not sumber or not kepala or kepala.group(1) not in ID_ATURAN_SAH:
            continue
        for c in chunks:
            if _cocok_sumber(c, *sumber.groups()):
                peta.setdefault(c["id"], []).append((kepala.group(1), aturan["id"]))
    return peta


# Gabungkan chunk menjadi konteks, tiap potongan diberi label [ID] dan penanda aturan bila memuatnya.
def bangun_konteks(chunks):
    dasar = dasar_aturan(chunks)
    blok = []
    for c in chunks:
        aturan = aturan_di_chunk(c["teks"])
        penanda = f" (memuat aturan {', '.join(aturan)})" if aturan else ""
        if c["id"] in dasar:
            penanda += f" (dasar aturan {', '.join(a for a, _ in dasar[c['id']])})"
        blok.append(f"[{c['id']}]{penanda}\n{c['teks']}")
    return "\n\n".join(blok)


# Skema JSON yang mengunci sitasi ke ID chunk yang diberikan dan aturan ke ID yang tertulis di konteks atau null.
def bangun_skema(chunks):
    id_chunk = {"type": "string", "enum": [c["id"] for c in chunks]}
    aturan_ada = []
    for c in chunks:
        aturan_ada += [a for a in aturan_di_chunk(c["teks"]) if a not in aturan_ada]
    pilihan_aturan = [{"type": "null"}]
    if aturan_ada:
        pilihan_aturan.insert(0, {"type": "string", "enum": aturan_ada})
    langkah = {
        "type": "object",
        "properties": {
            "klaim": {"type": "string"},
            "sitasi": {"type": "array", "items": id_chunk},
            "aturan": {"anyOf": pilihan_aturan},
        },
        "required": ["klaim", "sitasi", "aturan"],
    }
    return {
        "type": "object",
        "properties": {
            "langkah_penalaran": {"type": "array", "items": langkah},
            "jawaban": {"type": "string"},
            "abstain": {"type": "boolean"},
            "sitasi": {"type": "array", "items": id_chunk},
        },
        "required": ["langkah_penalaran", "jawaban", "abstain", "sitasi"],
    }


def bangun_pesan_pengguna(pertanyaan, chunks):
    return f"KONTEKS:\n{bangun_konteks(chunks)}\n\nPERTANYAAN: {pertanyaan}"


# Ambil objek JSON pertama dari teks keluaran model, None bila gagal.
def ekstrak_json(teks):
    if not isinstance(teks, str):
        return None
    teks = re.sub(r"```(?:json)?", "", teks).strip()
    awal, akhir = teks.find("{"), teks.rfind("}")
    if awal == -1 or akhir <= awal:
        return None
    try:
        hasil = json.loads(teks[awal:akhir + 1])
    except json.JSONDecodeError:
        return None
    return hasil if isinstance(hasil, dict) else None


def _ke_bool(nilai):
    if isinstance(nilai, bool):
        return nilai
    if isinstance(nilai, str):
        return nilai.strip().lower() in ("true", "ya", "1")
    return bool(nilai)


def _ke_daftar_id(nilai):
    if nilai is None:
        return []
    if isinstance(nilai, str):
        nilai = re.findall(r"S\d+_c\d+", nilai) or [nilai]
    if not isinstance(nilai, list):
        return []
    return [str(x).strip() for x in nilai if x is not None and str(x).strip()]


# Seragamkan tipe kolom saja, kebenaran isi diperiksa validator (T12).
def normalkan_hasil(mentah):
    langkah = []
    for item in mentah.get("langkah_penalaran") or []:
        if not isinstance(item, dict):
            continue
        aturan = item.get("aturan")
        langkah.append({
            "klaim": str(item.get("klaim", "")).strip(),
            "sitasi": _ke_daftar_id(item.get("sitasi")),
            "aturan": str(aturan).strip() if aturan not in (None, "", "null") else None,
        })
    return {
        "jawaban": str(mentah.get("jawaban", "")).strip(),
        "abstain": _ke_bool(mentah.get("abstain", False)),
        "sitasi": _ke_daftar_id(mentah.get("sitasi")),
        "langkah_penalaran": langkah,
    }


def _panggil(pertanyaan, chunks, tambahan=""):
    teks = llm.chat(PROMPT_SISTEM, bangun_pesan_pengguna(pertanyaan, chunks) + tambahan,
                    format_json=bangun_skema(chunks))
    mentah = ekstrak_json(teks)
    if mentah is not None and "jawaban" in mentah:
        return mentah
    return None


# Nilai dulu apakah konteks cukup. Gagal dibaca dianggap cukup agar sistem tidak menolak tanpa dasar.
def periksa_kecukupan(pertanyaan, chunks):
    teks = llm.chat(PROMPT_CUKUP, bangun_pesan_pengguna(pertanyaan, chunks), format_json=SKEMA_CUKUP)
    hasil = ekstrak_json(teks)
    if hasil is None or "cukup" not in hasil:
        return True, ""
    return _ke_bool(hasil["cukup"]), str(hasil.get("alasan", "")).strip()


# Chunk contoh berisi tanggal rekaan, jadi hanya dipakai bila pertanyaan menyebut angka agar tanggalnya tidak disalin.
def saring_contoh(pertanyaan, chunks):
    if re.search(r"\d", pertanyaan):
        return list(chunks)
    return [c for c in chunks if "Contoh penerapan" not in c["teks"][:120]]


# Titik masuk: tanpa chunk atau konteks tidak cukup abstain, JSON rusak diulang satu kali, tetap gagal maka abstain.
def buat_jawaban_llm(pertanyaan, chunk_terambil):
    if not chunk_terambil:
        return {
            "jawaban": "Tidak ada konteks dari korpus yang dapat dipakai untuk menjawab pertanyaan ini.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    STATISTIK["panggilan"] += 1
    cukup, alasan = periksa_kecukupan(pertanyaan, chunk_terambil)
    if not cukup:
        STATISTIK["ditolak_awal"] += 1
        return {
            "jawaban": alasan or "Konteks dari korpus tidak memuat informasi yang cukup untuk menjawab pertanyaan ini.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }
    chunk_terambil = saring_contoh(pertanyaan, chunk_terambil) or chunk_terambil
    mentah = _panggil(pertanyaan, chunk_terambil)
    if mentah is None:
        STATISTIK["diulang"] += 1
        mentah = _panggil(pertanyaan, chunk_terambil, CATATAN_ULANG)
    if mentah is None:
        STATISTIK["gagal_baca"] += 1
        return {
            "jawaban": "Sistem gagal membaca keluaran model sebagai JSON, sehingga tidak ada jawaban yang dapat dipertanggungjawabkan.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }
    return normalkan_hasil(mentah)
