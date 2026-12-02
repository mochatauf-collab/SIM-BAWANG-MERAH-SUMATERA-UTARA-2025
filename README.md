# Bawang Merah Sumut 2025

Dashboard independen untuk akses informasi publik dan perencanaan hortikultura. Fokus khusus bawang merah 2025, bukan seluruh sayuran. Data berasal dari BPS dan salinan statistik sektoral. Bukan situs pemerintah resmi.

## Isi paket
- `app.py`: dashboard Streamlit, enam tab, filter, KPI, analisis dinamis, unduhan CSV.
- `schema.sql`: dua tabel PostgreSQL terpisah untuk menghindari penghitungan ganda.
- `load_neon.py`: validasi CSV dan upsert ke Neon.
- `01_ETL_Bawang_Merah_Sumut_2025.ipynb`: notebook Google Colab.
- `data/kabupaten_2025.csv`: 33 kabupaten/kota, produksi (ton) dan luas panen (ha).
- `data/kecamatan_2025.csv`: Karo 17 kecamatan (produksi dan luas panen); Simalungun 32 kecamatan (produksi saja).
- `.streamlit/config.toml`: tema; `.streamlit/secrets.example.toml`: contoh konfigurasi, bukan kredensial asli.

## 1 — Neon
1. Buka https://console.neon.tech/ dan login.
2. Buat project `bawang-merah-sumut` dan database `neondb` (atau nama pilihan Anda). Pilih region terdekat yang tersedia.
3. Klik Connect, pilih database serta role yang benar, salin connection string PostgreSQL dengan SSL. Jangan bagikan string ini.
4. Opsional: di SQL Editor jalankan seluruh `schema.sql`; notebook juga membuat tabel otomatis.

## 2 — Google Colab
1. Buka https://colab.research.google.com/ lalu File > Upload notebook. Pilih `01_ETL_Bawang_Merah_Sumut_2025.ipynb` dari ZIP yang sudah diekstrak.
2. Jalankan setiap cell dari atas. Pada cell unggah, pilih ZIP asli `bawang-merah-sumut-2025.zip`.
3. Periksa hasil validasi: 33 kabupaten/kota, 49 kecamatan, 52095.306 ton, 3447.16 ha. Angka resmi provinsi 52095.305 ton; selisih 0.001 ton akibat pembulatan beberapa sumber.
4. Pada cell terakhir yang meminta connection string, tempel string Neon; input disembunyikan. Skrip membuat tabel, memasukkan data dan melakukan commit. Rerun memperbarui baris dengan kunci sama, bukan menggandakannya.
5. Cek SQL Editor Neon dengan query berikut:

```sql
SELECT COUNT(*) AS jumlah, SUM(produksi_ton) AS ton,
       SUM(luas_panen_ha) AS ha,
       SUM(produksi_ton) / NULLIF(SUM(luas_panen_ha),0) AS ton_ha
FROM bawang_merah_kabupaten WHERE tahun=2025;

SELECT kabupaten, COUNT(*) AS jumlah_kecamatan,
       SUM(produksi_ton) AS ton, SUM(luas_panen_ha) AS ha
FROM bawang_merah_kecamatan WHERE tahun=2025 GROUP BY kabupaten;
```

## 3 — GitHub
Buka https://github.com/new, buat repository `bawang-merah-sumut` (public bila tugas mengharuskan), lalu unggah isi folder proyek yang diekstrak, **bukan ZIP**. Pastikan `app.py` dan `requirements.txt` di root repo. Folder `.streamlit` mungkin tersembunyi di Windows; gunakan File Explorer > View > Show > Hidden items atau buat file `.streamlit/config.toml` melalui GitHub Add file > Create new file. Jangan unggah `secrets.toml` berisi password. Commit ke branch `main`.

Alternatif terminal Git (dari folder proyek):
```bash
git init
git add .
git commit -m "Dashboard Bawang Merah Sumut 2025"
git branch -M main
git remote add origin https://github.com/USERNAME/bawang-merah-sumut.git
git push -u origin main
```

## 4 — Streamlit Community Cloud
1. Buka https://share.streamlit.io/ dan login dengan GitHub.
2. Create app → pilih repository, branch `main`, main file `app.py`.
3. Advanced settings → Python 3.12 → Secrets. Tempel:
```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require"
```
Ganti seluruh nilai dalam tanda kutip dengan connection string asli. Gunakan role read-only untuk aplikasi publik jika memungkinkan; role pemilik digunakan hanya untuk ETL.
4. Save → Deploy. URL yang muncul dapat dibagikan. Jika tidak memasukkan secret, aplikasi menggunakan CSV lokal dan menampilkan status pratinjau; bila secret ada namun koneksi gagal, aplikasi menampilkan error, bukan berpura-pura membaca Neon.
5. Klik Muat ulang data untuk membersihkan cache 10 menit setelah perubahan database.

## 5 — Uji lokal opsional
Python 3.12 dan terminal di folder proyek:
```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Tanpa secret, aplikasi menggunakan data CSV asli di paket. Untuk Neon lokal, salin `.streamlit/secrets.example.toml` menjadi `.streamlit/secrets.toml`, kemudian isi string sebenarnya.

## Metodologi dan sumber
- BPS Sumut produksi dan luas panen menurut kabupaten/kota, tabel statistik 2025, diperbarui 25 Mei 2026. URL per baris tersedia di CSV.
- Salinan Buku Statistik Sektoral Provinsi Sumatera Utara Tahun 2025, tabel 5.1.33–5.1.36, sumber Dinas Pertanian dan Ketahanan Pangan Sumut: https://fliphtml5.com/tmvrg/BAB-5---2025_TRIAL/. Salinan ini bukan halaman pemerintah; angka yang terlihat dicocokkan dengan BPS bila tersedia. Tabel luas panen di salinan memiliki kesalahan baris akhir/total; angka terdampak menggunakan BPS langsung (Binjai 4,50; Tebing Tinggi 1,20; Padangsidimpuan 41; Gunungsitoli 0), dengan Sibolga/Tanjungbalai nol sesuai produksi dan rekonsiliasi. Luas panen Pematangsiantar 0,50 dari tabel sektoral.
- BPS Karo dan Simalungun: tabel kecamatan tahun 2025, URL pada CSV. Karo lengkap dan total produksi/luas cocok; Simalungun seluruh 32 kecamatan cocok untuk produksi, luas panen belum dihimpun. Belum mencakup kecamatan 31 kabupaten/kota lainnya.
- BPS menggunakan kuintal; 1 kuintal = 0,1 ton. Produktivitas dihitung sebagai total produksi / total luas panen, bukan rerata sederhana produktivitas antarwilayah.
- Tanda BPS `–` berarti tidak ada atau nol; `...` berarti data tidak tersedia. Untuk indikator yang belum dihimpun, biarkan kolom kosong. Jangan gunakan tahun lain.
- Angka kabupaten/kota berasal dari kombinasi BPS dan salinan sektoral; tidak seluruh baris telah diperiksa satu per satu terhadap BPS. Rekonsiliasi agregat tidak menggantikan verifikasi setiap baris. Jangan menyebut data ini sebagai dataset resmi tersertifikasi.

## 6 — Tambah data kecamatan
Buka situs BPS masing-masing kabupaten/kota, Produk > Tabel Statistik. Cari `Produksi Tanaman Sayuran dan Buah-Buahan Semusim Menurut Kecamatan dan Jenis Tanaman` serta `Luas Panen ...`. Pilih tahun **2025** pada tabel (tahun di slug URL bisa berbeda). Unduh XLSX jika tersedia; ambil hanya kolom Bawang Merah. Jangan masukkan baris total kabupaten. Konversi kuintal ke ton, gabungkan dengan nama kecamatan, cek total kabupaten. Tambahkan baris ke CSV dengan header yang sama. Simpan desimal bertitik tanpa pemisah ribuan, sumber URL per indikator, dan kosong untuk nilai belum ditemukan. Gunakan notebook/loader kembali. Bila ada penghapusan baris, lakukan secara eksplisit setelah meninjau database (upsert tidak menghapus baris lama).

## Troubleshooting
- `relation does not exist`: jalankan ETL terlebih dahulu; pastikan database dan role benar.
- `password authentication failed`: salin connection string baru; jangan menaruh password di GitHub.
- `ModuleNotFoundError`: pastikan requirements.txt ada di root repo.
- `No data`: cek tahun 2025 dan filter.
- Data kecamatan tidak muncul: cek kolom kabupaten cocok persis dengan CSV kabupaten.

Status pengujian: sintaks Python dan validasi numerik CSV diperiksa lokal; koneksi Neon, rendering Streamlit dengan dependensi lengkap, dan deployment akun pengguna belum diuji di lingkungan ini.
