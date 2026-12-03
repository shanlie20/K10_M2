import argparse
import json
import re
from collections import Counter
from pathlib import Path

import config
from eval_prolog import JENIS, PROLOG, baca_json, jalankan_kasus, muat_kasus
from evaluasi import muat_pertanyaan

BINER = re.compile(r"(ya|tidak)(?=$|[.,!?;:](?:\s|$))", re.IGNORECASE)
KLASIFIKASI = re.compile(r"classify\(\s*[a-z][a-z0-9_]*\s*,\s*[a-z][a-z0-9_]*\s*\)")


def muat_rag(path, pertanyaan):
    data = baca_json(path)
    if not isinstance(data, list):
        raise ValueError("Berkas evaluasi harus berisi daftar hasil.")

    hasil = {}
    for baris in data:
        if not isinstance(baris, dict) or not isinstance(baris.get("id"), str):
            raise ValueError("Setiap hasil evaluasi harus memiliki ID pertanyaan.")
        id_soal = baris["id"]
        soal = pertanyaan.get(id_soal)
        if soal is None or id_soal in hasil:
            raise ValueError(f"ID hasil evaluasi tidak dikenal atau berulang: {id_soal}.")
        if any(baris.get(kolom) != soal[kolom] for kolom in ("jenis", "pertanyaan")):
            raise ValueError(f"Pertanyaan atau jenis {id_soal} berbeda dari dataset.")

        rag = baris.get("rag")
        if (
            not isinstance(rag, dict)
            or rag.get("pertanyaan") != soal["pertanyaan"]
            or not isinstance(rag.get("jawaban"), str)
            or type(rag.get("abstain")) is not bool
        ):
            raise ValueError(f"Keluaran RAG untuk {id_soal} tidak valid.")
        hasil[id_soal] = rag

    if hasil.keys() != pertanyaan.keys():
        raise ValueError("Berkas evaluasi harus mencakup seluruh ID dataset.")
    return hasil


def muat_peta(path, kasus):
    data = baca_json(path)
    if not isinstance(data, dict) or not data or data.keys() - kasus.keys():
        raise ValueError("Pemetaan verifikasi harus berisi ID skenario Prolog yang tersedia.")

    peta = {}
    for id_soal, pilihan in data.items():
        if not isinstance(pilihan, dict) or pilihan.keys() - {"ya", "tidak"}:
            raise ValueError(f"Pemetaan putusan Prolog untuk {id_soal} tidak valid.")
        ya, tidak = pilihan.get("ya"), pilihan.get("tidak", [])
        if not isinstance(ya, list) or not ya or not isinstance(tidak, list):
            raise ValueError(f"Putusan Prolog untuk {id_soal} memerlukan daftar kueri yang valid.")

        kueri = ya + tidak
        if (
            any(not isinstance(teks, str) or not KLASIFIKASI.fullmatch(teks) for teks in kueri)
            or len(set(kueri)) != len(kueri)
            or set(kueri) - set(kasus[id_soal][0])
        ):
            raise ValueError(f"Kueri verifikasi {id_soal} harus unik dan cocok dengan skenario Prolog.")
        peta[id_soal] = {"ya": ya, "tidak": tidak}
    return peta


def pilih_prolog(bukti, pilihan):
    terbukti = {baris["kueri"] for baris in bukti if baris["solusi"]}
    putusan = [nama for nama, kueri in pilihan.items() if kueri and terbukti.issuperset(kueri)]
    return putusan[0] if len(putusan) == 1 else None


def bandingkan(soal, rag, pilihan, kasus, swipl):
    id_soal = soal["id"]
    hasil = {
        "id": id_soal,
        "jenis": soal["jenis"],
        "jawaban_rag": rag["jawaban"],
        "putusan_rag": None,
        "putusan_prolog": None,
        "hasil_prolog": [],
        "status": "di_luar_cakupan",
    }
    if pilihan is None:
        return hasil
    if rag["abstain"]:
        hasil["status"] = "rag_abstain"
        return hasil
    kecocokan = BINER.match(rag["jawaban"].strip())
    if not kecocokan:
        hasil["status"] = "bukan_biner"
        return hasil

    kueri, fakta = kasus
    kueri = [teks for teks in kueri if teks in pilihan["ya"] or teks in pilihan["tidak"]]
    bukti = jalankan_kasus(swipl, (PROLOG / "kb.pl", PROLOG / "abox.pl"), id_soal, kueri, fakta)
    putusan_rag = kecocokan[1].lower()
    putusan_prolog = pilih_prolog(bukti, pilihan)
    hasil.update(putusan_rag=putusan_rag, putusan_prolog=putusan_prolog, hasil_prolog=bukti)
    if putusan_prolog is None:
        hasil["status"] = "prolog_tidak_konklusif"
    else:
        hasil["status"] = "selaras" if putusan_rag == putusan_prolog else "bertentangan"
    return hasil


def main():
    parser = argparse.ArgumentParser(description="Bandingkan keputusan RAG dengan klasifikasi Prolog.")
    parser.add_argument("--hasil", type=Path, default=config.PATH_HASIL, help="Berkas evaluasi berisi keluaran RAG.")
    parser.add_argument("--swipl", default="swipl", help="Lokasi program SWI-Prolog.")
    args = parser.parse_args()

    try:
        pertanyaan = {soal["id"]: soal for soal in muat_pertanyaan()}
        cakupan = [soal for soal in pertanyaan.values() if soal["jenis"] in JENIS]
        kasus = muat_kasus(PROLOG / "kasus.json", cakupan)
        peta = muat_peta(PROLOG / "verifikasi.json", kasus)
        rag = muat_rag(args.hasil, pertanyaan)
        hasil = [
            bandingkan(soal, rag[soal["id"]], peta.get(soal["id"]), kasus[soal["id"]], args.swipl)
            for soal in cakupan
        ]
    except (OSError, ValueError) as error:
        parser.exit(1, f"[GAGAL] {error}\n")

    ringkasan = dict(Counter(baris["status"] for baris in hasil))
    print(json.dumps({"ringkasan": ringkasan, "hasil": hasil}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
