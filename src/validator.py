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

STATISTIK = {"diperiksa": 0, "diubah": 0, "aturan_diisi": 0, "chunk_aturan_ditambah": 0, **{j: 0 for j in JENIS_PELANGGARAN}}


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
    if aturan not in tertulis:
        sitasi_langkah.append(turunan[aturan])
        STATISTIK["chunk_aturan_ditambah"] += 1
    return aturan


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
        for id_chunk in sitasi_langkah:
            _tambah_unik(sitasi, id_chunk)
        langkah_bersih.append({"klaim": langkah["klaim"], "sitasi": sitasi_langkah, "aturan": aturan})

    if not sitasi:
        pelanggaran.append("jawaban_tanpa_sitasi")
        return _catat({"jawaban": ALASAN_TANPA_SITASI, "abstain": True, "sitasi": [], "langkah_penalaran": []}, pelanggaran)

    return _catat({"jawaban": hasil["jawaban"], "abstain": False, "sitasi": sitasi, "langkah_penalaran": langkah_bersih}, pelanggaran)
