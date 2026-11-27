import argparse
import json
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

import config
from evaluasi import muat_pertanyaan

PROLOG = Path(__file__).resolve().with_name("prolog")
HASIL = config.ROOT / "eval" / "hasil_prolog.json"
JENIS = {"cq", "parafrase"}


def baca_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def muat_kasus(path, pertanyaan):
    pemetaan = baca_json(path)
    if not isinstance(pemetaan, dict):
        raise ValueError("Pemetaan Prolog harus berupa objek dengan ID pertanyaan sebagai kunci.")

    id_wajib = {soal["id"] for soal in pertanyaan}
    if id_wajib != pemetaan.keys():
        hilang = ", ".join(sorted(id_wajib - pemetaan.keys())) or "-"
        tambahan = ", ".join(sorted(pemetaan.keys() - id_wajib)) or "-"
        raise ValueError(f"ID pemetaan Prolog tidak cocok. Kurang {hilang}. Tambahan {tambahan}.")

    for id_soal, kasus in pemetaan.items():
        if not isinstance(kasus, dict):
            raise ValueError(f"{id_soal} memerlukan objek kasus.")
        kueri = kasus.get("kueri")
        if not isinstance(kueri, list) or not kueri or not all(
            isinstance(teks, str) and teks.strip() for teks in kueri
        ):
            raise ValueError(f"{id_soal} memerlukan daftar kueri classify/2.")
        fakta = kasus.get("fakta", [])
        if not isinstance(fakta, list) or not all(
            isinstance(triple, list)
            and len(triple) == 3
            and all(isinstance(atom, str) and atom.strip() for atom in triple[:2])
            and (type(triple[2]) is int or isinstance(triple[2], str) and triple[2].strip())
            for triple in fakta
        ):
            raise ValueError(f"{id_soal} memuat triple skenario yang tidak valid.")
        pemetaan[id_soal] = kueri, fakta
    return pemetaan


def jalankan_kasus(swipl, berkas, id_soal, kueri, fakta):
    kb, abox = berkas
    perintah = [
        swipl, "-q", "-f", "none", "--on-error=status", "-s", str(PROLOG / "baseline.pl"),
        "-g", "main", "-t", "halt", "--",
        str(kb), str(abox), json.dumps(fakta, ensure_ascii=False), *kueri,
    ]
    try:
        proses = subprocess.run(
            perintah, capture_output=True, encoding="utf-8", timeout=30, check=True
        )
        return json.loads(proses.stdout)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{id_soal} melebihi batas waktu 30 detik.") from error
    except subprocess.CalledProcessError as error:
        pesan = error.stderr.strip() or f"Kode keluar {error.returncode}"
        raise ValueError(f"SWI-Prolog gagal untuk {id_soal}. {pesan}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON dari SWI-Prolog tidak valid untuk {id_soal}.") from error


def jaga_penilaian(path, hasil):
    if not path.exists():
        return

    hasil_baru = {baris["id"]: baris for baris in hasil}
    for lama in baca_json(path):
        if lama.get("benar") is None and not lama.get("catatan"):
            continue
        baru = hasil_baru.get(lama["id"])
        if baru is None or any(
            lama.get(kolom) != data for kolom, data in baru.items() if kolom != "benar"
        ):
            raise ValueError(
                f"Data {lama['id']} sudah dinilai dan berbeda dari hasil baru. "
                "Gunakan --keluaran dengan path lain."
            )
        baru.update(lama)


def simpan_hasil(path, hasil):
    jaga_penilaian(path, hasil)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as sementara:
        nama = Path(sementara.name)
        try:
            json.dump(hasil, sementara, ensure_ascii=False, indent=2)
            sementara.write("\n")
            sementara.close()
            nama.replace(path)
        finally:
            nama.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Jalankan baseline Prolog untuk CQ dan parafrase.")
    parser.add_argument("--swipl", default="swipl")
    parser.add_argument("--kb", type=Path, default=PROLOG / "kb.pl")
    parser.add_argument("--abox", type=Path, default=PROLOG / "abox.pl")
    parser.add_argument("--kasus", type=Path, default=PROLOG / "kasus.json")
    parser.add_argument("--pertanyaan", type=Path, default=config.PATH_PERTANYAAN)
    parser.add_argument("--keluaran", type=Path, default=HASIL)
    args = parser.parse_args()

    try:
        berkas = [args.kb.resolve(), args.abox.resolve()]
        hilang = [str(path) for path in (*berkas, args.kasus) if not path.is_file()]
        if hilang:
            raise ValueError(f"Berkas yang diperlukan belum tersedia: {', '.join(hilang)}")

        pertanyaan = [q for q in muat_pertanyaan(args.pertanyaan) if q["jenis"] in JENIS]
        kasus = muat_kasus(args.kasus, pertanyaan)
        hasil = []
        for soal in pertanyaan:
            id_soal = soal["id"]
            kueri, fakta = kasus[id_soal]
            hasil.append({
                **soal,
                "fakta": fakta,
                "hasil": jalankan_kasus(args.swipl, berkas, id_soal, kueri, fakta),
                "benar": None,
            })
        simpan_hasil(args.keluaran, hasil)
    except (OSError, ValueError) as error:
        parser.exit(1, f"[GAGAL] {error}\n")

    print(f"{len(hasil)} hasil tersimpan di {args.keluaran}. Periksa kolom benar secara manual.")


if __name__ == "__main__":
    main()
