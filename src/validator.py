# Validator explanation berbasis kode (T12): sitasi dan ID aturan diperiksa terhadap chunk terambil, yang salah diperbaiki atau dibuang.
import generasi

ALASAN_TANPA_SITASI = "Tidak ada sitasi yang valid untuk mendukung jawaban, sehingga sistem menolak menjawab."

JENIS_PELANGGARAN = (
    "abstain_dibersihkan",
    "sitasi_bukan_terambil",
    "langkah_tanpa_sitasi",
    "sitasi_langkah_tak_di_kolom",
    "aturan_tak_tertulis",
    "jawaban_tanpa_sitasi",
)

# Penghitung untuk laporan: jawaban diperiksa, jawaban diubah, jumlah per jenis pelanggaran, dan aturan yang diisi.
STATISTIK = {"diperiksa": 0, "diubah": 0, "aturan_diisi": 0, "chunk_aturan_ditambah": 0, **{j: 0 for j in JENIS_PELANGGARAN}}


def _tambah_unik(daftar, nilai):
    if nilai not in daftar:
        daftar.append(nilai)


# Catat pelanggaran ke penghitung lalu kembalikan hasil yang sudah bersih.
def _catat(hasil, pelanggaran):
    STATISTIK["diperiksa"] += 1
    if pelanggaran:
        STATISTIK["diubah"] += 1
    for jenis in pelanggaran:
        STATISTIK[jenis] += 1
    return hasil


# Aturan klaim harus tertulis di chunk tersitasi atau bersumber dari chunk itu, kalau tidak diganti atau dikosongkan.
def _perbaiki_aturan(aturan, sitasi_langkah, teks_chunk, dasar, pelanggaran):
    tertulis, turunan = [], {}
    for id_chunk in sitasi_langkah:
        for kandidat in generasi.aturan_di_chunk(teks_chunk[id_chunk]):
            _tambah_unik(tertulis, kandidat)
        for kandidat, chunk_aturan in dasar.get(id_chunk, []):
            turunan.setdefault(kandidat, chunk_aturan)
    kandidat_sah = tertulis + [a for a in turunan if a not in tertulis]
    if aturan not in kandidat_sah:
        if aturan is not None:
            pelanggaran.append("aturan_tak_tertulis")
        if len(kandidat_sah) != 1:
            return None
        if aturan is None:
            STATISTIK["aturan_diisi"] += 1
        aturan = kandidat_sah[0]
    # Chunk aturan ikut disitasi agar ID aturan selalu tertulis di salah satu chunk yang disitasi klaim.
    if aturan not in tertulis:
        sitasi_langkah.append(turunan[aturan])
        STATISTIK["chunk_aturan_ditambah"] += 1
    return aturan


# Titik masuk: periksa hasil generasi terhadap chunk terambil dan kembalikan hasil yang valid.
def validasi_dan_perbaiki(hasil, chunk_terambil):
    teks_chunk = {c["id"]: c["teks"] for c in chunk_terambil}
    dasar = generasi.dasar_aturan(chunk_terambil)
    pelanggaran = []

    # Saat abstain, sitasi dan langkah penalaran harus kosong.
    if hasil["abstain"]:
        if hasil["sitasi"] or hasil["langkah_penalaran"]:
            pelanggaran.append("abstain_dibersihkan")
        return _catat({"jawaban": hasil["jawaban"], "abstain": True, "sitasi": [], "langkah_penalaran": []}, pelanggaran)

    sitasi = []
    for id_chunk in hasil["sitasi"]:
        if id_chunk in teks_chunk:
            _tambah_unik(sitasi, id_chunk)
        else:
            pelanggaran.append("sitasi_bukan_terambil")

    langkah_bersih = []
    for langkah in hasil["langkah_penalaran"]:
        sitasi_langkah = []
        for id_chunk in langkah["sitasi"]:
            if id_chunk in teks_chunk:
                _tambah_unik(sitasi_langkah, id_chunk)
            else:
                pelanggaran.append("sitasi_bukan_terambil")
        # Klaim tanpa teks atau tanpa sitasi valid dibuang.
        if not langkah["klaim"] or not sitasi_langkah:
            pelanggaran.append("langkah_tanpa_sitasi")
            continue
        # Sitasi klaim yang belum ada di kolom sitasi jawaban ditambahkan ke kolom itu.
        for id_chunk in sitasi_langkah:
            if id_chunk not in sitasi:
                sitasi.append(id_chunk)
                pelanggaran.append("sitasi_langkah_tak_di_kolom")
        aturan = _perbaiki_aturan(langkah["aturan"], sitasi_langkah, teks_chunk, dasar, pelanggaran)
        for id_chunk in sitasi_langkah:
            _tambah_unik(sitasi, id_chunk)
        langkah_bersih.append({"klaim": langkah["klaim"], "sitasi": sitasi_langkah, "aturan": aturan})

    # Jawaban tanpa satu pun sitasi valid tidak boleh disajikan sebagai jawaban.
    if not sitasi:
        pelanggaran.append("jawaban_tanpa_sitasi")
        return _catat({"jawaban": ALASAN_TANPA_SITASI, "abstain": True, "sitasi": [], "langkah_penalaran": []}, pelanggaran)

    return _catat({"jawaban": hasil["jawaban"], "abstain": False, "sitasi": sitasi, "langkah_penalaran": langkah_bersih}, pelanggaran)
