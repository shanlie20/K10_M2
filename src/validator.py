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

STATISTIK = {"diperiksa": 0, "diubah": 0, "aturan_diisi": 0, **{j: 0 for j in JENIS_PELANGGARAN}}


def _tambah_unik(daftar, nilai):
    if nilai not in daftar:
        daftar.append(nilai)


def _catat(hasil, pelanggaran):
    STATISTIK["diperiksa"] += 1
    if pelanggaran:
        STATISTIK["diubah"] += 1
    for jenis in pelanggaran:
        STATISTIK[jenis] += 1
    return hasil


def _perbaiki_aturan(aturan, sitasi_langkah, teks_chunk, dasar, pelanggaran):
    kandidat_sah = []
    for id_chunk in sitasi_langkah:
        for kandidat in generasi.aturan_di_chunk(teks_chunk[id_chunk]):
            _tambah_unik(kandidat_sah, kandidat)
        for kandidat, _ in dasar.get(id_chunk, []):
            _tambah_unik(kandidat_sah, kandidat)
    if aturan in kandidat_sah:
        return aturan
    if aturan is not None:
        pelanggaran.append("aturan_tak_tertulis")
    if len(kandidat_sah) != 1:
        return None
    if aturan is None:
        STATISTIK["aturan_diisi"] += 1
    return kandidat_sah[0]


def validasi_dan_perbaiki(hasil, chunk_terambil):
    teks_chunk = {c["id"]: c["teks"] for c in chunk_terambil}
    dasar = generasi.dasar_aturan(chunk_terambil)
    pelanggaran = []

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
        if not langkah["klaim"] or not sitasi_langkah:
            pelanggaran.append("langkah_tanpa_sitasi")
            continue
        for id_chunk in sitasi_langkah:
            if id_chunk not in sitasi:
                sitasi.append(id_chunk)
                pelanggaran.append("sitasi_langkah_tak_di_kolom")
        aturan = _perbaiki_aturan(langkah["aturan"], sitasi_langkah, teks_chunk, dasar, pelanggaran)
        langkah_bersih.append({"klaim": langkah["klaim"], "sitasi": sitasi_langkah, "aturan": aturan})

    if not sitasi:
        pelanggaran.append("jawaban_tanpa_sitasi")
        return _catat({"jawaban": ALASAN_TANPA_SITASI, "abstain": True, "sitasi": [], "langkah_penalaran": []}, pelanggaran)

    return _catat({"jawaban": hasil["jawaban"], "abstain": False, "sitasi": sitasi, "langkah_penalaran": langkah_bersih}, pelanggaran)
