:- encoding(utf8).
:- use_module(library(time), [call_with_time_limit/2]).
:- use_module(library(ordsets), [ord_subset/2]).
:- dynamic triple/3.
:- multifile triple/3.
:- discontiguous aturan/3.

classify(Individu, Kelas) :-
    individu_kueri(Individu),
    kelas_kueri(Kelas),
    batas_waktu(once(buktikan(classify(Individu, Kelas)))).

relasi(Subjek, Predikat, Objek) :-
    buktikan(relasi(Subjek, Predikat, Objek)).

batas_waktu(Tujuan) :-
    catch(call_with_time_limit(4.5, Tujuan), time_limit_exceeded, fail).

buktikan(Tujuan) :- selesaikan(Tujuan, []).

selesaikan(true, _) :- !.
selesaikan((Kiri, Kanan), Jejak) :- !,
    selesaikan(Kiri, Jejak),
    selesaikan(Kanan, Jejak).
selesaikan(\+ Tujuan, Jejak) :- !,
    \+ selesaikan(Tujuan, Jejak).
selesaikan(findall(Pola, Tujuan, Daftar), Jejak) :- !,
    findall(Pola, selesaikan(Tujuan, Jejak), Daftar).
selesaikan(Tujuan, _) :- predikat_bawaan(Tujuan), !, call(Tujuan).
selesaikan(Tujuan, Jejak) :-
    \+ sudah_dikunjungi(Tujuan, Jejak),
    copy_term(Tujuan, Salinan),
    buktikan_tujuan(Tujuan, [Salinan|Jejak]).

buktikan_tujuan(triple(S, P, O), _) :- triple(S, P, O).
buktikan_tujuan(classify(I, K), _) :- triple(I, rdf_type, K).
buktikan_tujuan(relasi(S, P, O), _) :- triple(S, P, O).
buktikan_tujuan(tahun_acuan_bawaan(Tahun), _) :- tahun_acuan_bawaan(Tahun).
buktikan_tujuan(Tujuan, Jejak) :-
    aturan(_, Tujuan, Badan),
    selesaikan(Badan, Jejak).

sudah_dikunjungi(Tujuan, [Sebelumnya|_]) :- Tujuan =@= Sebelumnya, !.
sudah_dikunjungi(Tujuan, [_|Sisa]) :- sudah_dikunjungi(Tujuan, Sisa).

susun_bukti(Tujuan, Bukti) :-
    bukti_selesaikan(Tujuan, [], Bukti).

bukti_selesaikan(\+ Tujuan, Jejak, tidak(Tujuan)) :- !,
    \+ selesaikan(Tujuan, Jejak).
bukti_selesaikan(findall(Pola, Tujuan, Daftar), Jejak,
                 fakta(findall(Pola, Tujuan, Daftar))) :- !,
    findall(Pola, selesaikan(Tujuan, Jejak), Daftar).
bukti_selesaikan(Tujuan, _, fakta(Tujuan)) :-
    predikat_bawaan(Tujuan), !,
    call(Tujuan).
bukti_selesaikan(Tujuan, Jejak, Bukti) :-
    \+ sudah_dikunjungi(Tujuan, Jejak),
    copy_term(Tujuan, Salinan),
    bukti_tujuan(Tujuan, [Salinan|Jejak], Bukti).

bukti_tujuan(triple(S, P, O), _, fakta(triple(S, P, O))) :-
    triple(S, P, O).
bukti_tujuan(classify(I, K), _, fakta(classify(I, K))) :-
    triple(I, rdf_type, K).
bukti_tujuan(relasi(S, P, O), _, fakta(relasi(S, P, O))) :-
    triple(S, P, O).
bukti_tujuan(tahun_acuan_bawaan(Tahun), _, fakta(tahun_acuan_bawaan(Tahun))) :-
    tahun_acuan_bawaan(Tahun).
bukti_tujuan(Tujuan, Jejak, bukti(Id, Tujuan, Subbukti)) :-
    aturan(Id, Tujuan, Badan),
    bukti_badan(Badan, Jejak, Subbukti).

bukti_badan(true, _, []) :- !.
bukti_badan((Kiri, Kanan), Jejak, Daftar) :- !,
    bukti_badan(Kiri, Jejak, DaftarKiri),
    bukti_badan(Kanan, Jejak, DaftarKanan),
    append(DaftarKiri, DaftarKanan, Daftar).
bukti_badan(Tujuan, Jejak, [Bukti]) :-
    bukti_selesaikan(Tujuan, Jejak, Bukti).

explain(classify(Individu, Kelas), Bukti) :-
    individu_kueri(Individu),
    kelas_kueri(Kelas),
    batas_waktu(once(susun_bukti(classify(Individu, Kelas), Bukti))).

why_not(classify(Individu, Kelas), Alasan) :-
    individu_kueri(Individu),
    kelas_kueri(Kelas),
    batas_waktu(alasan_gagal(classify(Individu, Kelas), Alasan)).

alasan_gagal(Tujuan, Alasan) :-
    \+ selesaikan(Tujuan, []),
    copy_term(Tujuan, Salinan),
    findall(gagal(Id, Gagal),
            ( aturan(Id, Tujuan, Badan),
              badan_daftar(Badan, Daftar),
              gagal_pertama(Daftar, [Salinan], Gagal) ),
            Semua),
    list_to_set(Semua, Alasan).

badan_daftar(true, []) :- !.
badan_daftar((Kiri, Kanan), Daftar) :- !,
    badan_daftar(Kiri, DaftarKiri),
    badan_daftar(Kanan, DaftarKanan),
    append(DaftarKiri, DaftarKanan, Daftar).
badan_daftar(Tujuan, [Tujuan]).

gagal_pertama(Daftar, Jejak, Gagal) :-
    append(Awal, [Tujuan|_], Daftar),
    daftar_konjungsi(Awal, KonjAwal),
    append(Awal, [Tujuan], Sampai),
    daftar_konjungsi(Sampai, KonjSampai),
    \+ selesaikan(KonjSampai, Jejak),
    !,
    once(selesaikan(KonjAwal, Jejak)),
    Gagal = Tujuan.

daftar_konjungsi([], true) :- !.
daftar_konjungsi([Tujuan], Tujuan) :- !.
daftar_konjungsi([Tujuan|Sisa], (Tujuan, Konj)) :- daftar_konjungsi(Sisa, Konj).

predikat_bawaan(Tujuan) :-
    nonvar(Tujuan), functor(Tujuan, Nama, Arity),
    memberchk(Nama/Arity,
        [integer/1, atom/1, number/1, ground/1, dif/2, (=)/2,
         (is)/2, (>=)/2, (>)/2, (=<)/2, (<)/2, (=:=)/2,
         memberchk/2, sort/2, length/2, ord_subset/2]).

individu_kueri(I) :- nonvar(I), !, atom(I).
individu_kueri(I) :-
    setof(X, individu_tersedia(X), Individu), member(I, Individu).
individu_tersedia(I) :- triple(I, _, _), atom(I).
individu_tersedia(I) :-
    triple(_, P, I), properti_objek(P), atom(I).
kelas_kueri(K) :- nonvar(K), !, atom(K).
kelas_kueri(K) :-
    setof(C, (kelas(C); triple(_, rdf_type, C)), Kelas), member(K, Kelas).

tahun_acuan_bawaan(2026).

aturan(r1, classify(X, ciptaan), classify(X, ciptaan_dilindungi)).
aturan(r1, classify(X, ciptaan), classify(X, karya_fotografi)).
aturan(r1, classify(X, ciptaan_dilindungi), classify(X, karya_fotografi)).
aturan(r2, classify(X, ciptaan_dilindungi), classify(X, karya_seni_rupa)).
aturan(r2, classify(X, karya_seni_rupa), classify(X, gambar)).
aturan(r3, classify(O, orang_perseorangan), relasi(_, berobjek, O)).
aturan(r3, classify(S, karya_fotografi), relasi(S, berobjek, _)).
aturan(r3, classify(X, karya_fotografi), classify(X, potret)).
aturan(r3, classify(X, pihak), classify(X, orang_perseorangan)).
aturan(r4, classify(X, hasil_karya_tidak_dilindungi), classify(X, hasil_karya_belum_berwujud)).
aturan(r4, classify(X, hasil_karya_tidak_dilindungi), classify(X, ide_konsep_metode_data)).
aturan(r5, classify(O, ciptaan), relasi(_, turunan_dari, O)).
aturan(r5, classify(S, ciptaan), relasi(S, turunan_dari, _)).
aturan(r5, classify(X, ciptaan), classify(X, karya_turunan)).
aturan(r5, classify(X, ciptaan_dilindungi), classify(X, karya_turunan)).
aturan(r6, classify(O, pencipta), relasi(_, dihasilkan_oleh, O)).
aturan(r6, classify(S, ciptaan), relasi(S, dihasilkan_oleh, _)).
aturan(r6, classify(X, pencipta), classify(X, fotografer)).
aturan(r6, classify(X, pencipta), classify(X, ilustrator)).
aturan(r6, classify(X, pihak), classify(X, badan_hukum)).
aturan(r6, classify(X, pihak), classify(X, pencipta)).
aturan(r7, classify(O, hak_moral), relasi(_, memiliki_hak_moral, O)).
aturan(r7, classify(S, pencipta), relasi(S, memiliki_hak_moral, _)).
aturan(r7, classify(X, hak), classify(X, hak_moral)).
aturan(r7, classify(X, hak_moral), classify(X, hak_mencantumkan_nama)).
aturan(r8, classify(X, penggunaan_ciptaan), classify(X, perbuatan_hak_ekonomi)).
aturan(r8, classify(X, perbuatan_hak_ekonomi), classify(X, komunikasi)).
aturan(r8, classify(X, perbuatan_hak_ekonomi), classify(X, pengadaptasian)).
aturan(r8, classify(X, perbuatan_hak_ekonomi), classify(X, penggandaan)).
aturan(r8, classify(X, perbuatan_hak_ekonomi), classify(X, pengumuman)).
aturan(r9, classify(S, ciptaan), relasi(S, tahun_pengumuman, _)).
aturan(r9, classify(S, karya_fotografi), relasi(S, masa_pelindungan_tahun, _)).
aturan(r10, classify(S, penggunaan_ciptaan), relasi(S, bertujuan_komersial, _)).
aturan(r10, classify(X, penggunaan_ciptaan), classify(X, penggunaan_komersial)).
aturan(r10, classify(X, penggunaan_ciptaan), classify(X, penggunaan_non_komersial)).
aturan(r11, classify(O, pihak), relasi(_, diizinkan_oleh, O)).
aturan(r11, classify(O, pihak_pengguna), relasi(_, dilakukan_oleh, O)).
aturan(r11, classify(S, penggunaan_ciptaan), relasi(S, diizinkan_oleh, _)).
aturan(r11, classify(S, penggunaan_ciptaan), relasi(S, dilakukan_oleh, _)).
aturan(r11, classify(X, penggunaan_ciptaan), classify(X, penggunaan_berizin)).
aturan(r11, classify(X, pihak), classify(X, pemegang_hak_cipta)).
aturan(r11, classify(X, pihak), classify(X, pihak_pengguna)).
aturan(r12, classify(O, ciptaan), relasi(_, berlaku_untuk_ciptaan, O)).
aturan(r12, classify(O, lisensi), relasi(_, menerima_lisensi, O)).
aturan(r12, classify(O, lisensi), relasi(_, menggunakan_lisensi, O)).
aturan(r12, classify(O, pemegang_hak_cipta), relasi(_, diberikan_oleh, O)).
aturan(r12, classify(O, penerima_lisensi), relasi(_, diberikan_kepada, O)).
aturan(r12, classify(S, lisensi), relasi(S, berlaku_untuk_ciptaan, _)).
aturan(r12, classify(S, lisensi), relasi(S, diberikan_kepada, _)).
aturan(r12, classify(S, lisensi), relasi(S, diberikan_oleh, _)).
aturan(r12, classify(S, penerima_lisensi), relasi(S, menerima_lisensi, _)).
aturan(r12, classify(S, penggunaan_ciptaan), relasi(S, menggunakan_lisensi, _)).
aturan(r12, classify(X, pihak_pengguna), classify(X, penerima_lisensi)).
aturan(r13, classify(O, ciptaan), relasi(_, menggunakan, O)).
aturan(r13, classify(O, orang_perseorangan), relasi(_, orang_dalam_penggunaan, O)).
aturan(r13, classify(O, tujuan_penggunaan), relasi(_, bertujuan, O)).
aturan(r13, classify(S, penggunaan_ciptaan), relasi(S, bertujuan, _)).
aturan(r13, classify(S, penggunaan_ciptaan), relasi(S, menggunakan, _)).
aturan(r13, classify(S, penggunaan_ciptaan), relasi(S, orang_dalam_penggunaan, _)).
aturan(r13, classify(X, orang_perseorangan), classify(X, orang_yang_dipotret)).
aturan(r13, classify(X, penggunaan_ciptaan), classify(X, penggunaan_potret_periklanan)).
aturan(r13, classify(X, penggunaan_ciptaan), classify(X, publikasi_digital)).
aturan(r13, classify(X, penggunaan_komersial), classify(X, penggunaan_potret_periklanan)).
aturan(r13, classify(X, tujuan_penggunaan), classify(X, periklanan)).
aturan(r14, classify(O, orang_perseorangan), relasi(_, disetujui_oleh, O)).
aturan(r14, classify(O, persetujuan_tertulis), relasi(_, didukung_persetujuan, O)).
aturan(r14, classify(S, penggunaan_ciptaan), relasi(S, didukung_persetujuan, _)).
aturan(r14, classify(S, persetujuan_tertulis), relasi(S, disetujui_oleh, _)).
aturan(r14, classify(X, potret), classify(X, potret_kelompok)).
aturan(r15, classify(S, penggunaan_ciptaan), relasi(S, sumber_dicantumkan, _)).
aturan(r15, classify(X, penggunaan_ciptaan), classify(X, penggunaan_dikecualikan)).
aturan(r15, classify(X, penggunaan_ciptaan), classify(X, penggunaan_pendidikan_bersumber)).
aturan(r15, classify(X, penggunaan_dikecualikan), classify(X, penggunaan_pendidikan_bersumber)).
aturan(r15, classify(X, tujuan_penggunaan), classify(X, pendidikan)).
aturan(r16, classify(O, informasi_elektronik_hak_cipta), relasi(_, menghilangkan_informasi, O)).
aturan(r16, classify(O, informasi_elektronik_hak_cipta), relasi(_, mengubah_informasi, O)).
aturan(r16, classify(O, informasi_elektronik_hak_cipta), relasi(_, merusak_informasi, O)).
aturan(r16, classify(O, pihak), relasi(_, dimiliki_oleh, O)).
aturan(r16, classify(S, informasi_elektronik_hak_cipta), relasi(S, dimiliki_oleh, _)).
aturan(r16, classify(S, penggunaan_ciptaan), relasi(S, menghilangkan_informasi, _)).
aturan(r16, classify(S, penggunaan_ciptaan), relasi(S, mengubah_informasi, _)).
aturan(r16, classify(S, penggunaan_ciptaan), relasi(S, merusak_informasi, _)).
aturan(r16, classify(X, penggunaan_ciptaan), classify(X, pelanggaran_hak_cipta)).
aturan(r17, classify(O, pencipta), relasi(_, mencantumkan_nama, O)).
aturan(r17, classify(S, publikasi_media_kampus), relasi(S, mencantumkan_nama, _)).
aturan(r17, classify(X, publikasi_media_kampus), classify(X, publikasi_berkredit)).
aturan(r18, classify(S, lisensi), relasi(S, masa_lisensi_bulan, _)).

kelas(badan_hukum).
kelas(berhak_mencantumkan_nama).
kelas(bukan_pelanggaran_hak_cipta).
kelas(ciptaan).
kelas(ciptaan_dilindungi).
kelas(dalam_masa_pelindungan).
kelas(data_inkonsisten).
kelas(fotografer).
kelas(gambar).
kelas(hak).
kelas(hak_mencantumkan_nama).
kelas(hak_moral).
kelas(hasil_karya_belum_berwujud).
kelas(hasil_karya_tidak_dilindungi).
kelas(ide_konsep_metode_data).
kelas(ilustrator).
kelas(informasi_elektronik_hak_cipta).
kelas(karya_fotografi).
kelas(karya_seni_rupa).
kelas(karya_turunan).
kelas(komunikasi).
kelas(lisensi).
kelas(lisensi_internal).
kelas(masa_pelindungan_berakhir).
kelas(memerlukan_persetujuan_tertulis).
kelas(orang_perseorangan).
kelas(orang_yang_dipotret).
kelas(pelanggaran_hak_cipta).
kelas(pemegang_hak_cipta).
kelas(pencipta).
kelas(pencipta_karya).
kelas(pendidikan).
kelas(penerima_lisensi).
kelas(pengadaptasian).
kelas(penggandaan).
kelas(penggunaan_berizin).
kelas(penggunaan_ciptaan).
kelas(penggunaan_dikecualikan).
kelas(penggunaan_komersial).
kelas(penggunaan_non_komersial).
kelas(penggunaan_pendidikan_bersumber).
kelas(penggunaan_potret_periklanan).
kelas(pengumuman).
kelas(perbuatan_hak_ekonomi).
kelas(periklanan).
kelas(persetujuan_lengkap).
kelas(persetujuan_tertulis).
kelas(persetujuan_tidak_lengkap).
kelas(pihak).
kelas(pihak_pengguna).
kelas(potret).
kelas(potret_kelompok).
kelas(publikasi_berkredit).
kelas(publikasi_digital).
kelas(publikasi_media_kampus).
kelas(tujuan_penggunaan).

properti_objek(berlaku_untuk_ciptaan).
properti_objek(berobjek).
properti_objek(bertujuan).
properti_objek(diberikan_kepada).
properti_objek(diberikan_oleh).
properti_objek(dibuat_oleh).
properti_objek(didukung_persetujuan).
properti_objek(dihasilkan_oleh).
properti_objek(diizinkan_oleh).
properti_objek(dilakukan_oleh).
properti_objek(dimiliki_oleh).
properti_objek(dipotret_dalam).
properti_objek(disetujui_oleh).
properti_objek(memiliki_hak_moral).
properti_objek(mencantumkan_nama).
properti_objek(menerima_lisensi).
properti_objek(menggunakan).
properti_objek(menggunakan_lisensi).
properti_objek(menghasilkan).
properti_objek(menghilangkan_informasi).
properti_objek(mengubah_informasi).
properti_objek(merusak_informasi).
properti_objek(orang_dalam_penggunaan).
properti_objek(pencipta_dalam_perjanjian).
properti_objek(punya_turunan).
properti_objek(turunan_dari).

aturan(r3, classify(F, potret),
    (classify(F, karya_fotografi), relasi(F, berobjek, O),
     classify(O, orang_perseorangan))).
aturan(r3, relasi(F, berobjek, O), relasi(O, dipotret_dalam, F)).
aturan(r3, relasi(O, dipotret_dalam, F), relasi(F, berobjek, O)).

aturan(r4, classify(I, data_inkonsisten),
    (classify(I, ciptaan_dilindungi), classify(I, hasil_karya_tidak_dilindungi))).
aturan(r10, classify(I, data_inkonsisten),
    (classify(I, penggunaan_komersial), classify(I, penggunaan_non_komersial))).

aturan(r5, relasi(C, turunan_dari, A), relasi(A, punya_turunan, C)).
aturan(r5, relasi(A, punya_turunan, C), relasi(C, turunan_dari, A)).
aturan(r5, relasi(C, turunan_dari, A),
    (triple(C, turunan_dari, B), relasi(B, turunan_dari, A))).
aturan(r5, relasi(C, turunan_dari, A),
    (triple(B, punya_turunan, C), relasi(B, turunan_dari, A))).
aturan(r5, classify(C, karya_turunan),
    (relasi(C, turunan_dari, A), classify(C, ciptaan), classify(A, ciptaan))).

aturan(r6, hubungan_kerja_atau_pesanan(C),
    (triple(C, konteks_pembuatan, K), memberchk(K, [pesanan, hubungan_kerja]))).
aturan(r6, ada_perjanjian_lain(C), triple(C, perjanjian_lain, true)).
aturan(r6, ada_perjanjian_lain(C), triple(C, pencipta_dalam_perjanjian, _)).
aturan(r6, pencipta_karya(C, P),
    (classify(C, ciptaan), hubungan_kerja_atau_pesanan(C), triple(C, dibuat_oleh, P),
     \+ ada_perjanjian_lain(C))).
aturan(r6, pencipta_karya(C, P),
    (classify(C, ciptaan), hubungan_kerja_atau_pesanan(C), triple(C, pencipta_dalam_perjanjian, P))).
aturan(r6, classify(P, pencipta_karya), pencipta_karya(_, P)).
aturan(r6, relasi(C, dihasilkan_oleh, P), pencipta_karya(C, P)).
aturan(r6, relasi(C, dihasilkan_oleh, P), relasi(P, menghasilkan, C)).
aturan(r6, relasi(P, menghasilkan, C), relasi(C, dihasilkan_oleh, P)).

aturan(r7, classify(P, berhak_mencantumkan_nama), classify(P, pencipta)).
aturan(r7, classify(P, berhak_mencantumkan_nama),
    (relasi(P, memiliki_hak_moral, H), classify(H, hak_mencantumkan_nama))).

aturan(r8, classify(U, perbuatan_hak_ekonomi), classify(U, publikasi_digital)).

aturan(r9, relasi(F, masa_pelindungan_tahun, 50), classify(F, karya_fotografi)).
aturan(r9, ada_tahun_acuan(F), triple(F, tahun_acuan, _)).
aturan(r9, tahun_acuan(F, T), triple(F, tahun_acuan, T)).
aturan(r9, tahun_acuan(F, T),
    (\+ ada_tahun_acuan(F), tahun_acuan_bawaan(T))).
aturan(r9, tahun_akhir_pelindungan(F, Akhir),
    (classify(F, karya_fotografi), relasi(F, tahun_pengumuman, Awal),
     integer(Awal), Awal >= 0, relasi(F, masa_pelindungan_tahun, Lama),
     integer(Lama), Lama > 0, Akhir is Awal + Lama)).
aturan(r9, classify(F, dalam_masa_pelindungan),
    (tahun_akhir_pelindungan(F, Akhir), tahun_acuan(F, T), integer(T),
     relasi(F, tahun_pengumuman, Awal), T >= Awal, T < Akhir)).
aturan(r9, classify(F, masa_pelindungan_berakhir),
    (tahun_akhir_pelindungan(F, Akhir), tahun_acuan(F, T), integer(T), T >= Akhir)).

aturan(r10, classify(U, penggunaan_komersial),
    (classify(U, penggunaan_ciptaan), relasi(U, bertujuan_komersial, true))).
aturan(r10, relasi(U, bertujuan_komersial, true), classify(U, penggunaan_komersial)).

aturan(r11, classify(U, penggunaan_berizin),
    (classify(U, penggunaan_ciptaan), relasi(U, diizinkan_oleh, P), classify(P, pencipta))).
aturan(r11, classify(U, penggunaan_berizin),
    (classify(U, penggunaan_ciptaan), relasi(U, diizinkan_oleh, P), classify(P, pemegang_hak_cipta))).
aturan(r12, relasi(P, menerima_lisensi, L), relasi(L, diberikan_kepada, P)).
aturan(r12, relasi(L, diberikan_kepada, P), relasi(P, menerima_lisensi, L)).
aturan(r12, relasi(U, diizinkan_oleh, P),
    (relasi(U, menggunakan_lisensi, L), relasi(L, diberikan_oleh, P))).

aturan(r13, classify(U, penggunaan_potret_periklanan),
    (classify(U, penggunaan_komersial), relasi(U, menggunakan, F),
     classify(F, potret), relasi(U, bertujuan, T), classify(T, periklanan))).
aturan(r13, classify(O, orang_yang_dipotret),
    (classify(O, orang_perseorangan), relasi(O, dipotret_dalam, F), classify(F, potret))).
aturan(r13, relasi(U, orang_dalam_penggunaan, O),
    (relasi(U, menggunakan, F), relasi(F, berobjek, O))).
aturan(r13, classify(U, memerlukan_persetujuan_tertulis),
    classify(U, penggunaan_potret_periklanan)).
aturan(r13, persetujuan_untuk(U, O),
    (relasi(U, didukung_persetujuan, S), classify(S, persetujuan_tertulis),
     relasi(S, disetujui_oleh, O))).

aturan(r14, classify(F, potret_kelompok),
    (classify(F, potret), relasi(F, berobjek, O1), classify(O1, orang_perseorangan),
     relasi(F, berobjek, O2), classify(O2, orang_perseorangan), dif(O1, O2))).
aturan(r14, orang_belum_menyetujui(U, O),
    (relasi(U, orang_dalam_penggunaan, O), \+ persetujuan_untuk(U, O))).
aturan(r14, classify(U, persetujuan_lengkap),
    (classify(U, penggunaan_potret_periklanan),
     findall(O, relasi(U, orang_dalam_penggunaan, O), Orang0),
     sort(Orang0, Orang), Orang = [_|_],
     findall(P, persetujuan_untuk(U, P), Setuju0), sort(Setuju0, Setuju),
     ord_subset(Orang, Setuju))).
aturan(r14, classify(U, persetujuan_tidak_lengkap),
    (classify(U, penggunaan_potret_periklanan), orang_belum_menyetujui(U, _))).

aturan(r15, classify(U, penggunaan_pendidikan_bersumber),
    (classify(U, penggunaan_ciptaan), relasi(U, bertujuan, T),
     classify(T, pendidikan), relasi(U, sumber_dicantumkan, true))).
aturan(r15, relasi(U, sumber_dicantumkan, true),
    classify(U, penggunaan_pendidikan_bersumber)).
aturan(r15, classify(U, bukan_pelanggaran_hak_cipta),
    (classify(U, penggunaan_pendidikan_bersumber),
     \+ classify(U, pelanggaran_hak_cipta))).

aturan(r16, relasi(U, mengubah_informasi, I), relasi(U, menghilangkan_informasi, I)).
aturan(r16, relasi(U, mengubah_informasi, I), relasi(U, merusak_informasi, I)).
aturan(r16, classify(U, pelanggaran_hak_cipta),
    (classify(U, penggunaan_ciptaan), relasi(U, mengubah_informasi, I),
     classify(I, informasi_elektronik_hak_cipta), relasi(I, dimiliki_oleh, P),
     classify(P, pencipta))).

aturan(r17, classify(P, publikasi_berkredit),
    (classify(P, publikasi_media_kampus), relasi(P, mencantumkan_nama, C),
     classify(C, pencipta))).
aturan(r18, relasi(L, masa_lisensi_bulan, 12), classify(L, lisensi)).
aturan(r18, classify(L, lisensi_internal),
    (classify(L, lisensi), relasi(L, masa_lisensi_bulan, 12))).

aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, tahun_pengumuman, V), \+ integer(V))).
aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, tahun_pengumuman, V), integer(V), V < 0)).
aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, masa_pelindungan_tahun, V), \+ integer(V))).
aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, masa_pelindungan_tahun, V), integer(V), V < 1)).
aturan(r10, classify(X, data_inkonsisten),
    (relasi(X, bertujuan_komersial, V), \+ memberchk(V, [true, false]))).
aturan(r15, classify(X, data_inkonsisten),
    (relasi(X, sumber_dicantumkan, V), \+ memberchk(V, [true, false]))).
aturan(r18, classify(X, data_inkonsisten),
    (relasi(X, masa_lisensi_bulan, V), \+ integer(V))).

aturan(r10, classify(X, data_inkonsisten),
    (relasi(X, bertujuan_komersial, A), relasi(X, bertujuan_komersial, B), dif(A, B))).
aturan(r15, classify(X, data_inkonsisten),
    (relasi(X, sumber_dicantumkan, A), relasi(X, sumber_dicantumkan, B), dif(A, B))).
aturan(r18, classify(X, data_inkonsisten),
    (relasi(X, masa_lisensi_bulan, A), relasi(X, masa_lisensi_bulan, B), dif(A, B))).
aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, masa_pelindungan_tahun, A), relasi(X, masa_pelindungan_tahun, B), dif(A, B))).
aturan(r9, classify(X, data_inkonsisten),
    (relasi(X, tahun_pengumuman, A), relasi(X, tahun_pengumuman, B), dif(A, B))).