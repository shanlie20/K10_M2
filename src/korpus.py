import json
import re
import sys
from pathlib import Path
from pypdf import PdfReader

import config

POLA_ID_CHUNK = re.compile(r"^S\d+_c\d+$")

MAKS_KARAKTER = 1000

LABEL_S1 = "UU 28/2014"
LABEL_S2 = "Kebijakan foto dan ilustrasi Warta IFN (S2)"

POLA_DERAU = re.compile(
    r"(?m)^[ \t]*(?:www\.djpp\.kemenkumham\.go\.id"
    r"|\d+[ \t]+2014, No\.266|2014, No\.266[ \t]+\d+)[ \t]*$"
)
POLA_PASAL = re.compile(r"^\s*Pasal (\d+)\s*$")
POLA_BAB = re.compile(r"^\s*BAB ([IVXL]+)\s*$")
POLA_BAGIAN = re.compile(r"^\s*(Bagian \w+)\s*$")
POLA_PARAGRAF = re.compile(r"^\s*(Paragraf \d+)\s*$")
POLA_AYAT = re.compile(r"^\s*\((\d+)\)\s+(?=[A-Z0-9])")
POLA_ANGKA = re.compile(r"^\s*(\d+)\.\s")
PENUTUP_UU = "Agar setiap orang mengetahuinya"

POLA_ATURAN_S3 = re.compile(r"^R(\d+)\.\s")
POLA_JUDUL_S2 = re.compile(r"^(\d+)\. ([A-Z][^.]*)$")
POLA_PENANDA_S2 = re.compile(r"^(Pasal K\d+|Contoh \d+)\.\s*(.*)$")

def _baca_pdf(path):
    return "\n".join((halaman.extract_text() or "") for halaman in PdfReader(path).pages)

def _rapikan(teks):
    teks = re.sub(r"\s+", " ", teks).strip()
    return re.sub(r"(?<=[A-Za-z])-\s+(?=[A-Za-z])", "-", teks)

def _gabung(baris):
    return _rapikan(" ".join(baris))

def _kode_sumber(nama_berkas):
    cocok = re.match(r"^(S\d+)_", nama_berkas)
    return cocok.group(1) if cocok else None

def _urai_pasal_uu(teks):
    hasil = []
    bab = bagian = paragraf = ""
    judul = []
    mode = None # "bab", "bagian", "paragraf" saat membaca judul
    aktif = None # [nomor, konteks, baris] untuk Pasal yang sedang dibaca

    def tutup_judul():
        nonlocal bab, bagian, paragraf
        isi = _gabung(judul)
        if mode == "bab":
            bab = f"{bab_kode} {isi}".strip()
        elif mode == "bagian":
            bagian = f"{bagian_kode} {isi}".strip()
        elif mode == "paragraf":
            paragraf = f"{paragraf_kode} {isi}".strip()

    for baris in teks.split("\n"):
        if PENUTUP_UU in baris:
            break
        cocok = POLA_PASAL.match(baris)
        if cocok:
            if mode:
                tutup_judul()
                mode = None
            konteks = ", ".join(x for x in (f"BAB {bab}" if bab else "", bagian, paragraf) if x)
            aktif = [int(cocok.group(1)), konteks, []]
            hasil.append(aktif)
            continue
        for pola, nama in ((POLA_BAB, "bab"), (POLA_BAGIAN, "bagian"), (POLA_PARAGRAF, "paragraf")):
            cocok = pola.match(baris)
            if cocok:
                if mode:
                    tutup_judul()
                mode, judul = nama, []
                if nama == "bab":
                    bab_kode, bagian, paragraf = cocok.group(1), "", ""
                elif nama == "bagian":
                    bagian_kode, paragraf = cocok.group(1), ""
                else:
                    paragraf_kode = cocok.group(1)
                aktif = None
                break
        else:
            if mode:
                if baris.strip():
                    judul.append(baris)
            elif aktif is not None:
                aktif[2].append(baris)
    return [tuple(x) for x in hasil]

def _pecah_unit(baris, pola):
    sebelum, unit, terakhir = [], [], 0
    for b in baris:
        cocok = pola.match(b)
        if cocok and int(cocok.group(1)) == terakhir + 1:
            terakhir += 1
            unit.append((cocok.group(1), [b]))
        elif unit:
            unit[-1][1].append(b)
        else:
            sebelum.append(b)
    return sebelum, unit

def _chunk_pasal(nomor, konteks, baris):
    awalan = f"{LABEL_S1}, {konteks}, Pasal {nomor}" if konteks else f"{LABEL_S1}, Pasal {nomor}"
    utuh = _gabung(baris)

    if nomor == 1:
        sebelum, unit = _pecah_unit(baris, POLA_ANGKA)
        if unit:
            return [f"{awalan} angka {n}. " + re.sub(r"^\d+\.\s*", "", _gabung(b)) for n, b in unit]
        return [f"{awalan}. {utuh}"]

    if len(utuh) <= MAKS_KARAKTER:
        return [f"{awalan}. {utuh}"]

    sebelum, unit = _pecah_unit(baris, POLA_AYAT)
    if not unit:
        return [f"{awalan}. {utuh}"]
    satuan = [(None, _gabung(sebelum))] if _gabung(sebelum) else []
    satuan += [(n, _gabung(b)) for n, b in unit]

    kelompok, saat_ini, panjang = [], [], 0
    for n, teks in satuan:
        if saat_ini and panjang + len(teks) > MAKS_KARAKTER:
            kelompok.append(saat_ini)
            saat_ini, panjang = [], 0
        saat_ini.append((n, teks))
        panjang += len(teks)
    kelompok.append(saat_ini)

    hasil = []
    for k in kelompok:
        nomor_ayat = [n for n, _ in k if n]
        if not nomor_ayat:
            label = ""
        elif len(nomor_ayat) == 1:
            label = f" ayat ({nomor_ayat[0]})"
        else:
            label = f" ayat ({nomor_ayat[0]}) sampai ({nomor_ayat[-1]})"
        hasil.append(f"{awalan}{label}. " + " ".join(t for _, t in k))
    return hasil

def _pecah_uu(path):
    teks = POLA_DERAU.sub("", _baca_pdf(path))
    hasil = []
    for nomor, konteks, baris in _urai_pasal_uu(teks):
        hasil += _chunk_pasal(nomor, konteks, baris)
    return hasil

def _pecah_kebijakan(path):
    segmen = [["judul", "", []]]   # [jenis, label, baris]
    for baris in _baca_pdf(path).split("\n"):
        baris = baris.strip()
        if not baris:
            continue
        judul = POLA_JUDUL_S2.match(baris)
        penanda = POLA_PENANDA_S2.match(baris)
        if judul:
            segmen.append(["seksi", judul.group(2), []])
        elif penanda:
            jenis = "pasal" if penanda.group(1).startswith("Pasal") else "contoh"
            segmen.append([jenis, penanda.group(1), [penanda.group(2)]])
        else:
            segmen[-1][2].append(baris)

    lingkup = next((_gabung(b) for j, l, b in segmen if j == "seksi" and l.lower().startswith("ruang lingkup")), "")
    hasil = []
    for jenis, label, baris in segmen:
        isi = _gabung(baris)
        if not isi:
            continue
        if jenis == "judul":
            hasil.append(f"{LABEL_S2}. {isi}" + (f" Ruang lingkup: {lingkup}" if lingkup else ""))
        elif jenis == "seksi" and label.lower().startswith("ruang lingkup"):
            continue
        elif jenis == "seksi":
            hasil.append(f"{LABEL_S2}, {label}. {isi}")
        elif jenis == "pasal":
            hasil.append(f"{LABEL_S2}, {label}. " + (f"Ruang lingkup: {lingkup} " if lingkup else "") + isi)
        else:
            hasil.append(f"{LABEL_S2}, Contoh penerapan {label.split()[-1]}. {isi}")
    return hasil

def _pecah_aturan(path):
    aturan = {}
    with open(path, encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            cocok = POLA_ATURAN_S3.match(baris)
            if not cocok:
                continue
            nomor = int(cocok.group(1))
            if nomor in aturan:
                raise ValueError(f"Aturan R{nomor} muncul lebih dari sekali di {path.name}")
            aturan[nomor] = baris
    urut = sorted(aturan)
    if urut != list(range(1, len(urut) + 1)):
        raise ValueError(f"Nomor aturan di {path.name} harus berurutan dari R1 tanpa lubang: {urut}")
    return [aturan[n] for n in urut]

def _pecah_umum(path):
    if path.suffix.lower() == ".pdf":
        teks = _baca_pdf(path)
    else:
        teks = path.read_text(encoding="utf-8")
    paragraf = [_rapikan(p) for p in re.split(r"\n\s*\n", teks) if p.strip()]
    if len(paragraf) <= 1:
        paragraf = re.split(r"(?<=[.!?])\s+", _rapikan(teks))
    hasil, saat_ini = [], ""
    for p in paragraf:
        if saat_ini and len(saat_ini) + len(p) + 1 > MAKS_KARAKTER:
            hasil.append(saat_ini)
            saat_ini = ""
        saat_ini = f"{saat_ini} {p}".strip()
    if saat_ini:
        hasil.append(saat_ini)
    return hasil


PEMECAH = {"S1": _pecah_uu, "S2": _pecah_kebijakan, "S3": _pecah_aturan}


def bangun_chunk(path_sumber):
    berkas_per_sumber = {}
    for path in sorted(Path(path_sumber).iterdir()):
        kode = _kode_sumber(path.name) if path.is_file() else None
        if kode is None:
            continue
        berkas_per_sumber.setdefault(kode, []).append(path)

    if not berkas_per_sumber:
        raise FileNotFoundError(f"Tidak ada berkas berawalan kode sumber (S1_, S2_, ...) di {path_sumber}")

    chunks = []
    for kode in sorted(berkas_per_sumber, key=lambda k: int(k[1:])):
        pemecah = PEMECAH.get(kode, _pecah_umum)
        daftar = []
        for path in berkas_per_sumber[kode]:
            daftar += pemecah(path)
        lebar = max(2, len(str(len(daftar))))
        for nomor, teks in enumerate(daftar, start=1):
            chunks.append({"id": f"{kode}_c{nomor:0{lebar}d}", "sumber": kode, "teks": teks})
    return chunks


def simpan_chunk(chunks, path=config.PATH_CHUNKS):
    validasi_chunk(chunks)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def muat_chunk(path=config.PATH_CHUNKS):
    if not path.exists():
        raise FileNotFoundError(f"{path} belum ada. Jalankan 'python src/korpus.py' terlebih dahulu.")
    with open(path, encoding="utf-8") as f:
        chunks = [json.loads(baris) for baris in f if baris.strip()]
    validasi_chunk(chunks)
    return chunks


def validasi_chunk(chunks):
    ids = set()
    for i, chunk in enumerate(chunks):
        for kolom in ("id", "sumber", "teks"):
            if kolom not in chunk:
                raise ValueError(f"Chunk ke-{i} tidak memiliki kolom '{kolom}'")
        if not POLA_ID_CHUNK.match(chunk["id"]):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai format, contoh yang benar S1_c03")
        if not chunk["id"].startswith(chunk["sumber"] + "_"):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai dengan sumber '{chunk['sumber']}'")
        if chunk["id"] in ids:
            raise ValueError(f"ID chunk '{chunk['id']}' muncul lebih dari sekali")
        ids.add(chunk["id"])


if __name__ == "__main__":
    chunks = bangun_chunk(config.PATH_SUMBER)
    simpan_chunk(chunks)
    print(f"{len(chunks)} chunk disimpan ke {config.PATH_CHUNKS}", file=sys.stderr)