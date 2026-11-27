:- multifile triple/3.

triple(foto_01, berobjek, orang_01).
triple(foto_01, rdf_type, karya_fotografi).

triple(foto_02, rdf_type, karya_fotografi).

triple(foto_1970, rdf_type, karya_fotografi).
triple(foto_1970, tahun_pengumuman, 1970).

triple(foto_2020, rdf_type, karya_fotografi).
triple(foto_2020, tahun_pengumuman, 2020).

triple(foto_kelompok, berobjek, orang_02).
triple(foto_kelompok, berobjek, orang_03).
triple(foto_kelompok, rdf_type, karya_fotografi).

triple(foto_pemandangan, rdf_type, karya_fotografi).

triple(foto_tunggal, berobjek, orang_02).
triple(foto_tunggal, rdf_type, karya_fotografi).

triple(fotografer_01, rdf_type, fotografer).

triple(hak_nama_01, rdf_type, hak_mencantumkan_nama).

triple(ide_01, rdf_type, ide_konsep_metode_data).

triple(ilustrasi_01, rdf_type, gambar).

triple(info_pemegang, dimiliki_oleh, pemegang_01).
triple(info_pemegang, rdf_type, informasi_elektronik_hak_cipta).

triple(info_pencipta, dimiliki_oleh, pencipta_01).
triple(info_pencipta, rdf_type, informasi_elektronik_hak_cipta).

triple(karya_asli_01, rdf_type, ciptaan).

triple(lisensi_01, masa_lisensi_bulan, 12).
triple(lisensi_01, rdf_type, lisensi).

triple(lisensi_02, berlaku_untuk_ciptaan, foto_2020).
triple(lisensi_02, diberikan_kepada, pengguna_01).
triple(lisensi_02, diberikan_oleh, pemegang_01).
triple(lisensi_02, rdf_type, lisensi).

triple(lisensi_03, rdf_type, lisensi).

triple(orang_01, rdf_type, orang_perseorangan).

triple(orang_02, rdf_type, orang_perseorangan).

triple(orang_03, rdf_type, orang_perseorangan).

triple(pemegang_01, rdf_type, pemegang_hak_cipta).

triple(pencipta_01, memiliki_hak_moral, hak_nama_01).
triple(pencipta_01, rdf_type, pencipta).

triple(pengguna_01, rdf_type, pihak_pengguna).
triple(pengguna_01, rdfs_label, 'Warta IFN').

triple(penggunaan_belum_izin, dilakukan_oleh, pengguna_01).
triple(penggunaan_belum_izin, menggunakan, foto_2020).
triple(penggunaan_belum_izin, rdf_type, penggandaan).

triple(penggunaan_hilang, dilakukan_oleh, pengguna_01).
triple(penggunaan_hilang, menggunakan, foto_2020).
triple(penggunaan_hilang, menghilangkan_informasi, info_pencipta).
triple(penggunaan_hilang, rdf_type, pengumuman).

triple(penggunaan_iklan_kelompok, bertujuan, tujuan_iklan).
triple(penggunaan_iklan_kelompok, bertujuan_komersial, true).
triple(penggunaan_iklan_kelompok, didukung_persetujuan, persetujuan_01).
triple(penggunaan_iklan_kelompok, menggunakan, foto_kelompok).
triple(penggunaan_iklan_kelompok, rdf_type, publikasi_digital).

triple(penggunaan_iklan_lengkap, bertujuan, tujuan_iklan).
triple(penggunaan_iklan_lengkap, bertujuan_komersial, true).
triple(penggunaan_iklan_lengkap, didukung_persetujuan, persetujuan_01).
triple(penggunaan_iklan_lengkap, didukung_persetujuan, persetujuan_02).
triple(penggunaan_iklan_lengkap, menggunakan, foto_kelompok).
triple(penggunaan_iklan_lengkap, rdf_type, publikasi_digital).

triple(penggunaan_iklan_tunggal, bertujuan, tujuan_iklan).
triple(penggunaan_iklan_tunggal, bertujuan_komersial, true).
triple(penggunaan_iklan_tunggal, didukung_persetujuan, persetujuan_01).
triple(penggunaan_iklan_tunggal, menggunakan, foto_tunggal).
triple(penggunaan_iklan_tunggal, rdf_type, penggunaan_ciptaan).

triple(penggunaan_komersial_01, bertujuan_komersial, true).
triple(penggunaan_komersial_01, menggunakan, foto_pemandangan).
triple(penggunaan_komersial_01, rdf_type, penggunaan_ciptaan).

triple(penggunaan_langsung, diizinkan_oleh, pencipta_01).
triple(penggunaan_langsung, dilakukan_oleh, pengguna_01).
triple(penggunaan_langsung, menggunakan, foto_2020).
triple(penggunaan_langsung, rdf_type, komunikasi).

triple(penggunaan_lisensi, dilakukan_oleh, pengguna_01).
triple(penggunaan_lisensi, menggunakan, foto_2020).
triple(penggunaan_lisensi, menggunakan_lisensi, lisensi_02).
triple(penggunaan_lisensi, rdf_type, pengumuman).

triple(penggunaan_nonkomersial_01, bertujuan_komersial, false).
triple(penggunaan_nonkomersial_01, menggunakan, foto_pemandangan).
triple(penggunaan_nonkomersial_01, rdf_type, penggunaan_non_komersial).

triple(penggunaan_pemegang, dilakukan_oleh, pengguna_01).
triple(penggunaan_pemegang, menggunakan, foto_2020).
triple(penggunaan_pemegang, mengubah_informasi, info_pemegang).
triple(penggunaan_pemegang, rdf_type, komunikasi).

triple(penggunaan_pendidikan_ok, bertujuan, tujuan_didik).
triple(penggunaan_pendidikan_ok, bertujuan_komersial, false).
triple(penggunaan_pendidikan_ok, menggunakan, foto_pemandangan).
triple(penggunaan_pendidikan_ok, rdf_type, penggunaan_ciptaan).
triple(penggunaan_pendidikan_ok, sumber_dicantumkan, true).

triple(penggunaan_pendidikan_tanpa_sumber, bertujuan, tujuan_didik).
triple(penggunaan_pendidikan_tanpa_sumber, bertujuan_komersial, false).
triple(penggunaan_pendidikan_tanpa_sumber, menggunakan, foto_pemandangan).
triple(penggunaan_pendidikan_tanpa_sumber, rdf_type, penggunaan_ciptaan).
triple(penggunaan_pendidikan_tanpa_sumber, sumber_dicantumkan, false).

triple(penggunaan_rusak, dilakukan_oleh, pengguna_01).
triple(penggunaan_rusak, menggunakan, foto_2020).
triple(penggunaan_rusak, merusak_informasi, info_pencipta).
triple(penggunaan_rusak, rdf_type, pengadaptasian).

triple(penggunaan_ubah, dilakukan_oleh, pengguna_01).
triple(penggunaan_ubah, menggunakan, foto_2020).
triple(penggunaan_ubah, mengubah_informasi, info_pencipta).
triple(penggunaan_ubah, rdf_type, komunikasi).

triple(persetujuan_01, disetujui_oleh, orang_02).
triple(persetujuan_01, rdf_type, persetujuan_tertulis).

triple(persetujuan_02, disetujui_oleh, orang_03).
triple(persetujuan_02, rdf_type, persetujuan_tertulis).

triple(publikasi_01, mencantumkan_nama, fotografer_01).
triple(publikasi_01, rdf_type, publikasi_media_kampus).

triple(tujuan_didik, rdf_type, pendidikan).

triple(tujuan_iklan, rdf_type, periklanan).

triple(turunan_01, turunan_dari, karya_asli_01).

triple(turunan_02, turunan_dari, turunan_01).

triple(orang_02, berbeda_dari, orang_03).
