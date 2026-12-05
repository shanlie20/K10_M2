# Milestone 2 IF4070 Representasi Pengetahuan dan Penalaran
### RAG Hak Cipta Foto dengan Qwen dan Explanation Berlapis

Sistem tanya jawab untuk domain hak cipta foto dan ilustrasi. Sistem mengambil chunk dari tiga sumber, meminta Qwen yang berjalan lokal lewat Ollama menjawab dari chunk itu, lalu memeriksa sitasi dan ID aturan sebelum jawaban ditampilkan.

## Identitas Kelompok

| | |
| --- | --- |
| Nomor kelompok | K10 |
| Anggota | Shannon Aurellius Anastasya Lie (13523019), Muh. Rusmin Nurwadin (13523068), Jonathan Kenan Budianto (13523139) |
| Model Qwen | `qwen3:4b` lewat Ollama, `temperature` 0 |
| Model embedding | `nomic-embed-text` lewat Ollama |
| Tautan video | [Video penjelasan di Google Drive](https://drive.google.com/file/d/1w4fxuRFXJGYUU7WSTBhyZW_5Lvabawkp/view?usp=sharing) |
| Laporan | `doc/K10_M2_Laporan.pdf` |

## Ringkasan Sistem

Pertanyaan pengguna melewati lima tahap.
1. `ambil_chunk` memberi skor ke setiap chunk dengan campuran cosine embedding dan BM25, lalu mengambil 8 chunk teratas.
2. `generasi.py` menyusun konteks berlabel ID chunk dan meminta Qwen membalas dengan satu objek JSON. Bila JSON rusak, sistem mengulang satu kali.
3. `generasi.py` juga bisa menilai apakah konteks cukup. Bila tidak cukup, sistem memilih abstain.
4. `validator.py` memeriksa bahwa setiap sitasi termasuk chunk yang terambil dan bahwa setiap ID aturan sah (R1 sampai R18) serta tertulis di chunk yang disitasi klaimnya. Yang tidak valid diperbaiki atau dibuang.
5. `format_keluaran.py` menyusun keluaran JSON dan menampilkan peringatan bila formatnya menyimpang.

Explanation punya tiga lapis: kolom `sitasi` (sumber), kolom `langkah_penalaran` dengan ID aturan (rantai penalaran), dan uji faithfulness dengan `--kecualikan` (bukti sitasi dipakai). Hasil uji faithfulness tersimpan di `eval/hasil_evaluasi.json` pada kolom `faithfulness` dan dibahas di laporan.

## Sumber dan Korpus

| Kode | Isi | Berkas |
| --- | --- | --- |
| S1 | UU Nomor 28 Tahun 2014 tentang Hak Cipta | `data/sumber/S1_uu_28_2014_hak_cipta.pdf` |
| S2 | Kebijakan foto dan ilustrasi Warta IFN (dokumen fiktif kelompok) | `data/sumber/S2_kebijakan_media_kampus_fiktif.pdf` |
| S3 | Daftar aturan final R1 sampai R18 dari Milestone 1 | `data/sumber/S3_daftar_aturan.txt` |

Korpus `data/chunks.jsonl` berisi 193 chunk: 169 dari S1, 6 dari S2, dan 18 dari S3. Setiap baris memuat `id`, `sumber`, dan `teks`. ID berformat `S1_c003`, `S2_c02`, dan `S3_c01`.

Aturan pemecahan:

- S1: satu chunk per Pasal. Pasal yang lebih panjang dari 1000 karakter dipecah per ayat. Pasal 1 dipecah per angka. Setiap chunk diawali kepala berisi bab, bagian, paragraf, dan nomor pasal.
- S2: enam chunk (pembuka, Pasal K1, Pasal K2, Contoh penerapan 1, Contoh penerapan 2, Definisi).
- S3: satu chunk per aturan. `S3_cNN` selalu berisi aturan `RN`.

ID chunk beku sejak T06. `eval/gold_chunk.json` memetakan setiap Pasal, ayat, dan angka ke ID chunk, dan setiap aturan Rn ke chunk aturan dan chunk sumbernya. Berkas ini alat bantu kelompok untuk mengukur retrieval dan memisahkan kegagalan retrieval dari kegagalan generasi. Sistem tidak membacanya saat menjawab.

Korpus tidak memuat pertanyaan evaluasi beserta jawabannya. `src/cek_pertanyaan.py` memeriksa hal itu secara otomatis.

## Retrieval

- Skor = 0.2 × cosine (embedding) + 0.8 × BM25, keduanya dinormalisasi min-max, ditambah 1.0 bila pertanyaan menyebut "Pasal N" atau ID aturan yang termuat di chunk.
- k = 8 chunk (`JUMLAH_CHUNK` di `src/config.py`) dan bobot embedding 0.2 (`BOBOT_EMBEDDING`).
- Embedding chunk memakai awalan `search_document: ` dan pertanyaan memakai `search_query: `.
- Vektor chunk disimpan di `indeks/embedding.json`. Folder ini diabaikan Git. Indeks dibangun ulang otomatis untuk chunk yang teksnya berubah. Pembangunan pertama sekitar 36 detik.
- Korpus hanya 193 chunk, jadi pencarian dilakukan langsung dengan perhitungan cosine di Python tanpa vector database.
Hasil pada 27 pertanyaan yang punya chunk target (`python src/eval_retrieval.py`): recall 0.879, hit@8 1.000, dan recall aturan 0.944. Tabel lengkap untuk berbagai bobot dan k ada di `eval/hasil_retrieval.json` dan di laporan.

## Persiapan

1. Pasang Python 3.10 atau lebih baru dan Ollama (https://ollama.com/download).
2. Jalankan Ollama, lalu unduh model di terminal lain:

   ```bash
   ollama pull qwen3:4b
   ollama pull nomic-embed-text
   ```

3. Buat lingkungan virtual dan pasang dependensi:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. Uji koneksi:

   ```bash
   python src/llm.py
   python src/ask.py "Apa itu ontologi?" --tanpa-retrieval
   ```

5. Hanya untuk fitur bonus B02 dan B03, pasang dependensi tambahan:

   ```bash
   pip install -r src/bonus/requirements_bonus.txt
   ```

## Menjalankan

```bash
python src/korpus.py                                   # membangun data/chunks.jsonl dari data/sumber
python src/ask.py "Berapa lama lisensi internal foto berlaku?"
python src/ask.py "Berapa lama lisensi internal foto berlaku?" --tanpa-retrieval
python src/ask.py "Apa bunyi R9?" --kecualikan S3_c09
```

Eksekusi pertama membangun indeks embedding, jadi lebih lambat dari eksekusi berikutnya. Opsi `--kecualikan` membuang chunk yang disebut sebelum retrieval, sehingga chunk itu pasti tidak terambil.

Format keluaran:

```json
{
  "pertanyaan": "...",
  "jawaban": "...",
  "abstain": false,
  "sitasi": ["S2_c03"],
  "langkah_penalaran": [
    {"klaim": "...", "sitasi": ["S2_c03"], "aturan": "R18"}
  ],
  "chunk_terambil": ["S3_c18", "S2_c03"]
}
```
Fitur bonus antarmuka percakapan (sitasi yang bisa dibuka dan rantai penalaran): `python src/ui.py`, lalu buka http://127.0.0.1:8000 di browser. Antarmuka ini memakai fungsi `jalankan` dari `ask.py`, jadi keluarannya sama dengan command line. Fitur bonus lain dijelaskan pada bagian Bonus di bawah.

## Evaluasi

`eval/pertanyaan.json` berisi 31 pertanyaan: 15 cq (satu per competency question Milestone 1, ditulis ulang dalam bahasa alami), 4 parafrase, 4 twist, 4 tak_terjawab, dan 4 multi_sumber.

```bash
python src/cek_pertanyaan.py
python src/cek_retrieval.py
python src/eval_retrieval.py
python src/evaluasi.py
python src/uji_faithfulness.py
python src/eval_prolog.py
python src/analisis.py
```

Urutan wajib: jalankan `evaluasi.py` sampai selesai, lalu `uji_faithfulness.py`. Jangan menjalankan ulang `evaluasi.py` sesudahnya, karena kolom `faithfulness` akan hilang. Isi `faithfulness.tetap_sama_dan_benar` (true atau false) secara manual setelah `uji_faithfulness.py` selesai.

Alur penilaian:

1. `evaluasi.py` menyimpan keluaran sistem ke `eval/hasil_evaluasi.json`.
2. Anggota kelompok mengisi `benar_rag`, `benar_tanpa_retrieval`, `kategori_kesalahan`, dan `catatan` secara manual. Model bahasa tidak menilai jawaban.
3. `analisis.py` menghitung akurasi per jenis untuk tiga sistem (Prolog hanya untuk cq dan parafrase) dan jumlah kesalahan RAG per kategori. Kategori yang sah: `Retrieval gagal`, `Konteks diabaikan`, `Penalaran salah`, `Halusinasi`, dan `Gagal abstain`.
4. `src/eval_prolog.py` membuat `eval/hasil_prolog.json` untuk Q01 sampai Q19 dari `kb.pl`, `abox.pl`, `baseline.pl`, dan `kasus.json` di `src/prolog/`. Skrip ini memerlukan SWI-Prolog 9 atau lebih baru (`swipl`) di PATH. Anggota kelompok mengisi kolom `benar` secara manual. Hasil yang sama juga tersedia pada field `prolog` di baris CQ dan parafrase dalam `eval/hasil_evaluasi.json`, sedangkan `analisis.py` membaca nilai dari `eval/hasil_prolog.json`.

`evaluasi.py` membutuhkan waktu lama karena setiap pertanyaan memanggil Qwen dua kali sekitar 1 jam 1 menit pada mesin kelompok.

Hasil resmi: RAG menjawab benar 28 dari 31 pertanyaan dan Qwen tanpa retrieval 17 dari 31. Tiga jawaban RAG yang salah adalah Q18 dan Q21 (Penalaran salah) serta Q30 (Retrieval gagal). Q21 dinilai salah karena satu langkah penalaran memuat hitungan selang yang keliru, walaupun jawaban akhirnya sesuai kunci. Kriteria ini dijelaskan di laporan.

### Verifikasi neuro-simbolik

Jalankan pemeriksaan terpisah dengan SWI-Prolog untuk membandingkan keputusan RAG pada pertanyaan klasifikasi dengan hasil `classify/2`.

```bash
python src/verifikasi.py > eval/hasil_verifikasi.json
```

Skrip membaca keluaran RAG yang sudah tersimpan dan menggunakan fakta skenario serta kueri dari `src/prolog/kasus.json`. Pemetaan di `src/prolog/verifikasi.json` menunjukkan kueri yang membuktikan keputusan `ya` atau `tidak`. Gunakan `--swipl` jika program SWI-Prolog berada di luar PATH.

Pemeriksaan membandingkan awalan `Ya` atau `Tidak` yang eksplisit. Status `bertentangan` menandai dua keputusan yang berbeda. Jika Prolog tidak membuktikan satu keputusan tunggal, statusnya `prolog_tidak_konklusif`. Status verifikasi disimpan terpisah dari penilaian manual.

Pada keluaran resmi, 11 soal dapat dibandingkan. Sebanyak 10 keputusan selaras dan satu bertentangan (Q18). Delapan soal CQ dan parafrase lain berada di luar cakupan keputusan biner. Rincian kueri dan solusi tercatat di `eval/hasil_verifikasi.json`.

## Bonus Perluasan Kueri Ontologi dan Graf Pengetahuan

B02 dan B03 bersifat opsional dan mati secara bawaan. Kodenya berada di `src/bonus/` dan tidak mengubah `rag.py`, `generasi.py`, `validator.py`, maupun `ask.py`, sehingga hasil evaluasi resmi di atas tidak berubah.

- **B02, perluasan kueri dengan ontologi** (`src/bonus/ekspansi.py`). Ontologi Milestone 1 (`src/bonus/data/K10_M1P1_ontologi.owl`) dibaca dengan rdflib. Konsep dikenali dari nama kelas di pertanyaan dan dari tabel alias yang ditulis kelompok. Kueri retrieval ditambah kata dari kelas, superkelas, dan subkelas, serta paling banyak tiga ID aturan dari komentar kelas. Pertanyaan asli tetap dikirim ke Qwen.
- **B03, graf pengetahuan ringan** (`src/bonus/graf.py`). Graf networkx dibangun di memori dari korpus dan ontologi, tanpa Neo4j. Isinya 18 simpul aturan, 193 simpul chunk, 38 simpul konsep, dan 86 sisi. Graf menambah retrieval vektor dan tidak menggantikannya. Sampai dua chunk berperingkat terendah yang tidak terkait diganti chunk tetangga aturan, dan jumlah akhir tetap 8.

```bash
python src/bonus/ask_bonus.py "pertanyaan"                  # sama dengan src/ask.py
python src/bonus/ask_bonus.py "pertanyaan" --b02
python src/bonus/ask_bonus.py "pertanyaan" --b03
python src/bonus/ask_bonus.py "pertanyaan" --b02 --b03
python src/bonus/eval_bonus.py                              # tambahkan --tanpa-embedding bila Ollama tidak aktif
```

Keluaran JSON sama dengan `src/ask.py`. Rincian bonus dicetak ke stderr sebagai baris `[BONUS]`. `eval_bonus.py` hanya menulis `eval/bonus/hasil_retrieval_bonus.json`.

Hasil retrieval pada 27 pertanyaan yang punya chunk target, dengan k = 8 dan bobot embedding 0.2:

| Varian | Recall | Hit@8 | Recall aturan | Recall multi_sumber |
| --- | --- | --- | --- | --- |
| Dasar | 0.879 | 1.000 | 0.944 | 0.488 |
| B02 | 0.901 | 1.000 | 0.960 | 0.600 |
| B03 | 0.939 | 1.000 | 0.960 | 0.713 |
| B02 dan B03 | 0.963 | 1.000 | 0.960 | 0.875 |

Keterbatasan. Pengukuran hanya mencakup retrieval, dan akurasi jawaban dengan bonus belum diukur. Chunk target dan sisi graf berasal dari teks Sumber yang sama pada daftar aturan S3, sehingga pengukuran B03 menguntungkan. Tabel alias B02 ditulis tangan dan set pertanyaannya sama dengan set perancangan. Kombinasi B02 dan B03 membuat Q25 (tak_terjawab) tidak lagi abstain.

## Struktur Repositori

```
src/
  config.py            model, path, k, bobot embedding
  llm.py               koneksi ke Ollama: chat() dan embed()
  korpus.py            pembentukan dan pemuatan chunks.jsonl
  rag.py               ambil_chunk, buat_jawaban, jawab_tanpa_retrieval
  generasi.py          prompt, pembacaan JSON, pemeriksaan kecukupan konteks
  validator.py         validasi sitasi dan ID aturan
  format_keluaran.py   penyusunan dan validasi format keluaran
  ask.py               antarmuka command line
  ui.py, ui.html       antarmuka percakapan lokal
  evaluasi.py          menjalankan semua pertanyaan evaluasi
  gold_chunk.py        membangun eval/gold_chunk.json
  eval_retrieval.py    recall@k retrieval
  cek_retrieval.py     uji cepat retrieval
  cek_pertanyaan.py    pemeriksa pertanyaan.json
  analisis.py          tabel eksperimen dan analisis kesalahan
  uji_faithfulness.py  uji faithfulness dengan --kecualikan
  eval_prolog.py       menjalankan baseline Prolog
  verifikasi.py        membandingkan keputusan RAG dengan klasifikasi Prolog
  uji_model.py         mengukur waktu RAG dan alokasi qwen3:4b atau qwen3:8b pada lima soal
  statistik_validator.py  statistik perbaikan oleh validator
  prolog/              KB, fakta, skenario, dan pemetaan keputusan verifikasi
  bonus/               bonus B02 dan B03 (ekspansi.py, graf.py, ask_bonus.py, eval_bonus.py, requirements_bonus.txt, data/)
data/
  sumber/              S1, S2, S3
  chunks.jsonl         korpus hasil src/korpus.py
eval/
  pertanyaan.json      pertanyaan evaluasi
  gold_chunk.json      peta Pasal dan aturan ke ID chunk
  hasil_retrieval.json recall@k
  hasil_evaluasi.json  keluaran RAG, Qwen tanpa retrieval, Prolog, dan faithfulness beserta nilai
  hasil_prolog.json    hasil baseline Prolog
  hasil_verifikasi.json  hasil perbandingan keputusan RAG dan Prolog
  statistik_validator.json  statistik validator
  bonus/               keluaran bonus (hasil_retrieval_bonus.json)
contoh/                contoh format chunks.jsonl dari starter kit (tidak masuk korpus)
doc/                   laporan
```

## Catatan

- Daftar aturan R1 sampai R18 beku sejak Milestone 1. R6, R14, dan R15 sedikit berbeda dari redaksi S1 (Pasal 36, Pasal 12 ayat (2), dan Pasal 44 ayat (1) huruf a). `jawaban_benar` untuk jenis cq dan parafrase mengikuti redaksi aturan. Penjelasannya ada di laporan.
- Model dan indeks vektor tidak masuk repositori.
- Final release memakai tag `v1.0-final`.
