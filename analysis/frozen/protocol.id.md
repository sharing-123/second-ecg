# Protokol Topik 4 (v1)
Status: tidak didaftarkan di OSF. Data internal SUDAH dilihat saat pilot; bagian internal bersifat eksploratif-terencana. PTB-XL dan MIMIC-IV-ECG belum dibuka (hanya halaman deskripsi dibaca; arsip PTB-XL diunduh tanpa dibuka).

## Definisi
- Gap = usia EKG (model Lima 2021) - usia kronologis. Label "lebih tua" = gap > 8 tahun (ambang Lima).
- Gap terkoreksi = residu regresi linear usia EKG terhadap usia (satu EKG acak per pasien CODE >=18 th).
- SEMw = akar(rerata d^2 / 2); RC (koefisien keterulangan) = 1,96 x akar2 x SEMw. ICC(1,1) satu arah. Satu pasangan per pasien.
- Duplikat: dua EKG pasien yang sama dengan usia EKG identik dianggap rekaman sama; hanya satu disimpan.

## Koreksi terhadap pilot (diputuskan sebelum analisis utama)
Pilot memuat duplikat, dan memakai selisih usia 0-1 th pada landmark 1 th (jarak nyata bisa hampir 2 th -> bias waktu abadi). Analisis utama: usia sama (jarak <1 th) + landmark 1 th. Selisih usia 0-1 th hanya untuk landmark 2 th.

## Hipotesis dan kriteria
Dua ukuran utama:
- **U1 keterulangan eksternal**: RC gap. Berhasil bila batas bawah IK95 RC > 8 th di PTB-XL (pasangan <=30 hari) DAN MIMIC-IV-ECG (<=24 jam).
- **U2 mortalitas (internal)**: Cox, landmark 1 th, usia >=18, disesuaikan usia (linear+kuadrat) dan jenis kelamin; HR "lebih tua di kedua EKG" vs "di tepat satu EKG". Berhasil bila IK95 di atas 1.
Sekunder:
- S1 persistensi label pada EKG kedua; IK95 bootstrap pasien.
- S2 di antara yang berlabel lebih tua pada EKG pertama: HR label kedua, disesuaikan juga gap pertama (kontinu). Menjawab apakah EKG kedua menambah informasi.
- S3 model zona abu-abu: logistik P(label EKG kedua | gap pertama), dilatih di CODE, dibekukan, diuji di PTB-XL (<=30 hari): intersep & slope kalibrasi, Brier, AUC, dan persistensi per kelompok gap. Zona abu-abu = gap dengan P antara 0,2 dan 0,8.
- S4 C-index: usia+sex; +gap1; +rerata 2; selisih dengan bootstrap 500.
- S5 kalibrasi regresi: lambda = keandalan gap bersyarat usia+sex; HR terkoreksi = exp(beta/lambda), bootstrap seluruh proses 500. Pemeriksaan: HR rerata-dua yang diramalkan vs teramati.
- S6 Spearman-Brown: jumlah EKG untuk keandalan 0,8 dan 0,9; diperiksa pada orang dengan >=4 EKG usia sama.
- S7 galat dalam-rekaman: jendela 7 detik awal vs akhir dari rekaman 10 detik (diberi nol seperti CODE). Tumpang tindih 4 detik -> batas bawah.
- S8 SEMw menurut jarak waktu: PTB-XL dan MIMIC (<=1 jam, 1-24 jam, 1-7 hari, 8-30 hari, 31-365 hari).
- S9 seleksi: orang dengan satu vs beberapa EKG.
- S10 aturan EKG konfirmasi: satu EKG; ulangi semua yang positif; ulangi hanya zona abu-abu; rerata dua. Lapor beban EKG, jumlah positif, HR.
Sensitivitas: duplikat dimasukkan; ambang 5, 10, dan 1 SD gap terkoreksi; gap terkoreksi; tanpa AF/BBB/AVB1; dua-duanya normal; penyesuaian diagnosis EKG; landmark 2 th; kelompok usia dan jenis kelamin; pilihan pasangan acak ulang.

## Eksternal
- PTB-XL 1.0.3, 500 Hz. Per pasien, pasangan berjarak terpendek (seri: acak, seed 0). Utama <=30 hari; bila n<100, <=90 hari. Usia 300 (>89) dan <18 dikeluarkan. Rekaman identik dikeluarkan.
- MIMIC-IV-ECG 1.0: usia tidak terbuka; hanya selisih usia EKG (jarak <1 th sehingga usia praktis saling hapus). Dari record_list.csv: per strata jarak, 800 pasien acak (seed 0), pasien tidak dipakai di dua strata, satu pasangan berurutan per pasien. Utama: gabungan strata <=1 jam dan 1-24 jam. Tidak ada mortalitas.
- Praproses: urutan sadapan CODE; 500->400 Hz resample_poly(4,5); 4000 sampel diberi nol 48 di tiap sisi; satuan disamakan dengan CODE (ditetapkan dari amplitudo CODE saja). Tidak ada penyaringan sinyal. Rekaman dengan sadapan datar atau >1% nilai hilang dikeluarkan; nilai hilang lain = 0.
- Syarat sebelum eksternal: skrip mereproduksi `nn_predicted_age` di CODE part17 dengan selisih absolut maksimum <0,01 th.
- Dibuka satu kali. IK95 semua: bootstrap pasien persentil (2.000 untuk keterulangan).
Pelaporan: GRRAS dan STROBE. Tidak ada validasi eksternal untuk mortalitas.
