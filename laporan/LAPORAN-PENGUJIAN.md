# Laporan pengujian skill `gambar2d3d`

Tanggal: 5 Des 2026 · Lokasi skill: `/home/.config/opencode/skills/gambar2d3d/`

## 1. Hasil ringkas

| Jenis pengujian | Hasil |
|---|---|
| Tes otomatis matematika + render (`scripts/uji.py`) | **36/36 lulus** (detail: `hasil-uji.txt`) |
| Galeri sampel (36 gambar + 4 lembar rangkum) | Tersimpan di `/sdcard/Documents/gambar-objek-2d-3d/` (2,5 MB) |
| Inspeksi visual oleh agent | Dilakukan pada 12 gambar; temuan dicatat di bagian 3 |

Isi `hasil-uji.txt`: 33 tes matriks/trigonometri/kamera/proyeksi/culling/
volume, + 3 tes render (semua bentuk 3D shaded & wireframe, semua proyeksi,
semua bangun datar + 5 demo, CLI).

## 2. Bug nyata yang ditemukan pengujian lalu diperbaiki

1. **Bola punya wajah degenerat** - kutub UV menghasilkan segitiga nol luas
   (normal = 0) sehingga orientasi gagal. Diperbaiki: kutub dipegang 1 titik.
2. **Rumus alas limas/prisma salah** (`0,5·n·s²·tan(π/n)` → benar
   `n·s²/(4·tan(π/n))`). Tertangkap tes volume vs rumus analitik.
3. **Sudut dalam salah** (menampilkan 413°/434°, seharusnya 53°/74°) -
   rumus `360 - ang` salah arah; diganti `(-ang) mod 360`.
4. **Garis putus-putus terlempar** - `garis_putus()` mengalikan offset dengan
   faktor supersampling tapi tidak asalnya; hasil: bentuk demo lenyap ke pojok.
5. **Panah sumbu 3D diskalakan dua kali** (digambar 9x di luar kanvas) -
   label sumbu tampak tanpa garis.
6. **Jendela demo refleksi meledak** - garis cermin dipakai `t ∈ [-60,60]`
   sehingga kotak jadi raksasa dan benda jadi sebesar kacang.
7. **matplotlib rusak** di mesin ini (modul `six` tidak ada, `pip` tidak
   ada) - seluruh renderer dipindah ke Pillow.
8. **Lambat 830 detik** pada tes pipeline - `fn()` (bola) dipanggil di dalam
   loop tiap wajah; kini dibangun sekali.

## 3. KEKURANGAN YANG MASIH ADA (mohon dikoreksi)

**Tingkat - berpengaruh pada hasil:**

1. **Shading datar per wajah** - bola/kerucut/tabung masih berbintik halus;
   belum ada Gouraud/Phong per piksel, jadi permukaan bulat tidak benar-benar
   halus. (Ini kekurangan paling terlihat di sampel `3d/bola.png`.)
2. **Hanya benda cembung** - untuk objek berlubang (mis. cincin/torus, limas
   berongga) urutan painter's algorithm bisa salah; belum ada z-buffer.
3. **Belum ada garis ukur otomatis** - ukuran sisi/tinggi belum digambar sebagai
   garis panah + angka di sisi bangun (baru di kotak keterangan). Untuk soal
   sekolah ini biasanya diharapkan.
4. **Belum ada jaring-jaring (net)** bangun ruang dan **tampak depan/sisi/atas
   dalam satu gambar** (multiview) - padahal sering diminta untuk pelajaran.
5. **Label bisa bertabrakan** pada sudut sempit: label sudut/panjang sisi saling
   tumpuk pada poligon kecil (terlihat di sampel `layang-layang`), dan label
   sumbu "z" bisa mendekati judul.

**Tingkat - tampilan:**

6. **Anti-alias hanya supersampling 3x** - tepi diagonal masih sedikit
   bergerigi bila diperbesar.
7. **Bayangan tanah hanya elips buram** - bukan bayangan geometris yang benar.
8. **Teks unicode** (⁴⁄₃, π, ·) bergantung dukungan font DejaVu.
9. **Warna & gaya** terbatas pada 7 palet + 1 warna kustom; belum ada gaya
   "gambar tangan", garis teknik ISO, atau mode cetak hitam-putih.
10. **Tidak ada ekspor SVG/PDF/animasi** - keluaran baru PNG.

**Cara memberi koreksi:** tulis langsung nomor kekurangan + perbaikan yang
diinginkan (mis. "perbaiki #1 dan #3"), atau ganti/motong gambar contoh di
folder ini lalu sebut filenya. Setiap perbaikan wajib diuji ulang dengan
`python3 scripts/uji.py` (harus tetap 36/36) dan dilihat hasilnya.

## 4. Riwayat koreksi dari pemilik

- **5 Des 2026 — nama skill** dipendekkan `gambar-objek-2d-3d` → `gambar2d3d`.
- **5 Des 2026 — tanda siku-siku**: sudut 90° kini ditandai **kotak siku-siku**
  (dua garis tegak lurus), bukan busur separuh lingkaran; sudut lain tetap
  busur. Contoh: `2d/bangun_persegi.png`, `2d/bangun_segitiga.png`.

## 5. Penambahan 6 Des 2026 (permintaan pemilik)

1. **Grafik fungsi** — `scripts/grafik.py`: y = f(x) dengan grid, sumbu
   berpanah, penanda akar otomatis, banyak kurva, titik penanda, judul
   teks/LaTeX. Contoh uji visual: `x²-4`, `sin(x)/x`, `x³-3x` + turunannya.
2. **Rumus LaTeX (KaTeX)** — `scripts/latex.py`: render rumus → PNG
   transparan via Chrome headless (vendored di `vendor/`, 4,5 MB, tanpa
   unduhan daring). Semua kotak keterangan bangun (2D & 3D) kini memakai
   `rumus_tex`/`catatan_tex` dari `geom.py` (23 rumus), otomatis jatuh ke
   teks biasa bila KaTeX/Chrome tidak ada.
3. **Tes bertambah 36 → 42** (2 LaTeX, 3 grafik, 1 CLI gabungan).

### Kekurangan baru yang ditemukan saat uji fitur ini

- Label "y" sumbu-y bisa bersebelahan dengan label tick nilai teratas
  (sudah digeser ke x_ax+24, masih rapat pada kasus rentang sempit).
- Judul LaTeX tanpa kotak latar (judul teks punya kotak putih) - bila
  sumbu-y tepat di tengah, panah sumbu dipotong di y=56 agar tidak
  menembus judul.
- `grafik.py` hanya untuk fungsi eksplisit y = f(x) - belum ada kurva
  parametrik, area di bawah kurva, atau aspek rasio sama (x dan y
  diregangkan terpisah sesuai rentang).
- Rumus yang gagal di-KaTeX-kan tidak memberi pesan di CLI (diam-diam
  jatuh ke teks biasa) - perlu penanda verbose.

### Bug yang ditemukan & diperbaiki saat uji fitur baru (6 Des)

1. **Penanda akar palsu di asimptot** - perubahan tanda pada lonjakan
   `tan`/`1/x` (yang bukan akar) sempat ditandai sebagai titik nol
   (±1,571 pada tan). Kini hasil pembisekan diverifikasi ulang
   `|f(r)| ≤ 10⁻⁶ × skala` sebelum diterima; 1/x kini nol akar, tan hanya
   akar 0 pada rentang (-2, 2). Ditambahkan tes regresi.
2. **Tes `assert ... and dekat(...)` selalu gagal** - `dekat()` sukses
   mengembalikan `None` (falsy) sehingga ekspresi `and` bikin assert gagal
   terus. Dipisah jadi dua pernyataan.
3. **Label grafik** - tick y teratas menembus kotak judul (kini di-skip
   bila Y < 58), label "O" menumpuk tick "0" (tick 0 di-skip), label tepi
   terpotong (kini di-clamp), akar `-1.42e-15` ditulis `0`.
4. **Panah sumbu-y menembus judul** - kini dipotong di y=56, label "y"
   diletakkan di (x_ax+24, 58).
5. **Koordinat PIL** - tuple yang dikalikan `S` jadi tuple berulang 3x
   (`ValueError: incorrect coordinate type`) dan `paste` dengan koordinat
   float - keduanya dipperbaiki.
6. **`--x -6,6` ditolak argparse** (dianggap opsi) - kini dinormalisasi
   jadi `--x=-6,6` otomatis.

Hasil akhir: **42/42 tes lulus** (lihat `hasil-uji.txt`).

## 6. Penambahan 6 Des 2026 (sesi 2): bola sepak hitam-putih

**Fitur baru** — `geom.bola_sepak(r, celah, susut)`:

- Geometri **truncated icosahedron** (ikosahedron dipotong 1/3 tepi):
  60 titik, 90 tepi, 32 wajah = **12 pentagon hitam + 20 heksagon putih**,
  Euler V-E+F = 2. Volume & luas persis dengan rumus analitik
  `V = (125+43√5)/4·a³` dan `L = (3√(25+10√5)+30√3)·a²` (selisih 5,6e-16).
- **Warna per wajah**: `solid["warna_wajah"]` (baru) -> renderer mengalikan
  warna panel dengan faktor Lambert + spekular, jadi panel putih jadi abu
  terang-gelap mengikuti arah cahaya (bukan putih rata).
- **Jahitan 3D**: `celah=0.045` (default) memperkecil tiap panel ke arah
  pusatnya lalu menggesernya keluar, plus lapis dasar gelap di posisi
  semula -> celah tampak sebagai jahitan gelap. `celah=0` = panel rapat.
- **`--cahaya X,Y,Z`** (baru): arah cahaya di ruang kamera, mis.
  `--cahaya 0.6,0.5,0.6`. `--no-bayangan` & `--no-sumbu` sudah ada.

**Contoh**: `/sdcard/Documents/gambar-objek-2d-3d/bola-sepak/` (5 varian +
lembar) dan `3d/bola_sepak.png` di galeri.

### Temuan saat pengujian sesi ini

1. **Tes tidak terdaftar** - 3 tes baru ter-append SETELAH blok
   `if __name__ == "__main__"` sehingga tidak pernah dijalankan (uji lama
   tercatat 42/42 padahal seharusnya 45). Dipindah sebelum `def main()`.
2. **`--cahaya -0.2,0.9,0.3` ditolak argparse** (nilai berawalan `-`) -
   kini `render3d.py` menormalisasi jadi `--cahaya=-0.2,...` (berlaku juga
   untuk `--rotasi/--dilatasi/--posisi/--yaw/--pitch/--jarak/--fov`).
3. **Ambang uji siluet salah** - panel putih (242) memang mirip latar
   gradien (240..253), jadi deteksi objek dengan ambang 25 menghitung
   panel putih sebagai "latar" (gagal: 134057 vs 238448). Diganti: hitung
   pulau panel hitam (ambang lum<42, di bawah garis tepi ~49) - hasil
   4..9 pulau = pola pentagon benar.
4. **Bug konstruksi ikosahedron**: `j, k = k, j` di dalam loop `for k`
   memutasi variabel loop sehingga triple segitiga duplikat (21 bidang
   alih-alih 20) -> panel jadi 33. Diperbaiki pakai variabel lokal.

### Kekurangan bola sepak yang masih ada (mohon dikoreksi)

1. **Panel tepi siluet menonjol tipis** - karena panel digeser keluar
   `celah × r` (0,18 satuan dunia pada R=4), sisi panel terlihat saat
   menyerong. Kurangi `--set celah=0.03` bila ingin lebih rapat.
2. **Wireframe ramai** - dengan `celah>0` garis panel jadi rangkap
   (outline panel + outline lapis dasar); pakai `--set celah=0` untuk
   wireframe yang bersih.
3. **Belum ada tekstur kain/pori, jahitan putus-putus, atau bola
   menggelembung** (bola asli sedikit bulat-tegang, poligon di sini datar).
4. **Panel putih vs latar terang kontrasnya rendah** (latar gradien
   240..253, panel 242) - pertimbangkan latar lebih gelap atau tepi
   panel lebih tegas bila dipakai di dokumen terang.

Hasil uji akhir sesi 2: **45/45 tes lulus** (`hasil-uji.txt`).

## 7. Penyempurnaan bola sepak (sesi 3): siluet BULAT SEMPURNA

**Koreksi pemilik**: bola sepak harus berbentuk **bola bulat sempurna**;
celah garis pertemuan hitam-putih boleh ada tapi **wajar seperti bola di
kehidupan nyata** — bukan panel menonjol/bersudut di tepi.

**Perubahan kode** — `geom.bola_sepak(r, celah, hitam, putih, subdiv)`
(parameter `susut` dihapus; pola datar kini tersedia terpisah lewat
`pola_bola_sepak(r)`):

1. **Semua titik di permukaan bola** — pola truncated icosahedron
   diproyeksikan ke jari-jari `r` (deviasi maks ~9e-16), lalu tiap panel
   disubdivisi menjadi segitiga halus (fan dari pusat panel + grid
   barycentris, default `subdiv=4` → 16 segmen/sisi → **46.080 segitiga**;
   watertight: tiap tepi dimiliki tepat 2 wajah, Euler V−E+F = 2).
   Hasil ukur: **deviasi dari lingkaran maks 1,3–1,5 px** (p99 < 1,2 px)
   pada render 600 & 900 px, diuji pada banyak sudut pandang → siluet
   lingkaran sempurna, panel tidak lagi menonjol di tepi.
2. **Jahitan wajar seperti bola asli** — panel digeser keluar + lapis dasar
   gelap (penyebab tonjolan) **dihapus**. `celah` kini = lebar *garis
   jahitan* sebagai fraksi jari-jari (0.045 ≈ 2 px pada render 600 px).
   Renderer menggambar `solid["tepi_jahit"]` (90 tepi pola × 16 segmen =
   1.440 segmen) sebagai garis tipis (74,76,84) yang mengikuti lengkung
   bola, hanya pada sisi depan. `celah=0` = pola rapat tanpa garis.
3. **Shading halus tanpa tekstur segitiga** — bola memakai pencahayaan
   **matte** (tanpa spekular, `solid["matte"]`) + subdivisi 16 segmen:
   langkah intensitas antar piksel di area putih rata-rata **0,07 level**,
   p99 = 1,3 (sebelumnya jaring segitiga samar terlihat).
4. **Performa** — `tanda_wajah`, `normal_face`, `centroid_wajah`, dan
   `cahaya_normal` divektorisasi (`normal_face_batch`,
   `cahaya_normal_batch`); `tepi_tersembunyi` hanya dihitung untuk mode
   wireframe/keduanya → render bola dari ±30 dtk menjadi **±1,2 dtk
   (subdiv 3) / ±3,7 dtk (subdiv 4)**.
5. **Bug judul bertumpuk tag** — tag "proyeksi … yaw/pitch" kini turun ke
   baris kedua bila tabrakan dengan judul tengah (terlihat pada render
   sempit atau ber-pitch/yaw).
6. **Tes 45 → 46** — tes baru *"semua titik pada permukaan bola, tertutup
   rapat, jahitan tipis"*; tes siluet kini **mengukur kebulatan lingkaran
   secara numerik** (pasangan lingkaran + deviasi p99/maks, bukan hanya
   pulau panel). **Hasil: 46/46 lulus** (`hasil-uji.txt`).

**Verifikasi visual subagent**: pola pentagon hitam + heksagon putih benar,
jahitan tipis dan wajar, shading lembut, kotak rumus LaTeX utuh & terbaca.
Laporan "tonjolan kecil di tepi kanan" terbukti **ilusi kontras** —
pengukuran piksel pada semua sudut maks 1,5 px dari lingkaran sempurna.

**Contoh**: `/sdcard/Documents/gambar-objek-2d-3d/bola-sepak/` (5 varian +
`lembar-bola-sepak.png`) dan `3d/bola_sepak.png` di galeri (diregenerasi
sesi ini).

### Kekurangan bola sepak yang masih ada (mohon dikoreksi)

1. **Kotak keterangan menimpa objek** pada render pendek (desain lama,
   berlaku untuk semua bangun) — belum ada opsi render tanpa kotak.
2. **Panel putih vs latar terang kontras rendah** (latar gradien 240..253,
   panel putih 242) — tetap, pertimbangkan latar lebih gelap.
3. **Belum ada tekstur kain/pori, jahitan putus-putus, atau detail
   pentagon** (logo/patch) — permukaan masih polos.
4. **Mode wireframe** menampilkan siluet + garis jahitan (jaring subdivisi
   dianggap halus oleh ambang dihedral); bila diinginkan, jaring penuh
   46 ribu segitiga perlu opsi khusus (saat ini ramai).
5. **Kosmetik minor** — pada render ber-`yaw`/`pitch`, tag baris kedua
   kadang menyinggung label sumbu-z (tag digambar sesudah label); marker
   label sumbu x/y tetap digambar di depan objek (desain lama, berlaku
   semua bangun). Banding 8-bit sangat halus di area gelap itu wajar.

## 8. Penambahan 6 Des 2026 (sesi 4): cangkir & gelas 3D (kopi/teh)

**Permintaan pemilik**: selain bola, bisa menggambar cangkir/gelas untuk
kopi/teh dengan 3D dan efek pencahayaan (gelap-terang)?

**Fitur baru** — `geom.cangkir(...)` & `geom.gelas(...)` (terdaftar di
`BANGUN_3D`, jadi otomatis bisa lewat CLI `render3d.py cangkir`):

- **Bangun berongga pertama** di skill ini: profil (r, z) diputar jadi
  dinding luar miring + bibir rata + dinding dalam + dasar (64 segmen).
  Parameter: `r_atas`, `r_bawah`, `t`, `tebal`, `isi`, `pegangan`, `r_peg`,
  `lebar_peg`, `segmen`, `keramik`, `warna_isi`.
- **Efek pencahayaan gelap-terang**: shading Lambert + spekular kecil
  (faktor 0,40..1,35) → kiri-atas layar terang, kanan-bawah gelap
  (vektor default `-0.45,0.7,0.55` di ruang kamera); `--cahaya X,Y,Z`
  mengubah arahnya. Dinding luar sisi kanan memang datar gelap (faktor
  ambient 0,34) bila tidak kena cahaya — bukan cacat mesh.
  `--cahaya X,Y,Z` mengubah arah; permukaan kopi/teh = cakram berwarna
  `warna_isi` (kopi coklat / teh kuning) pada `isi` 0..1 tinggi rongga.
- **Pegangan** = tabung melengkung di bidang XZ (elips dari 16%..84%
  tinggi), ujungnya berhenti setengah tebal dinding sehingga tutupnya
  tertanam rapi; `--set pegangan=0` = gelas polos.
- **Renderer diperbaiki untuk benda berongga**:
  1. tepi kini digambar **bertahap** (setelah semua wajah depan pemiliknya
     terisi) → wajah lebih dekat kelak ikut menutupi; tanpa ini, batas
     kopi/lantai di sisi jauh membocor sebagai garis horizontal melintang
     di dinding luar;
  2. tepi tutup pegangan ditandai `solid["tepian_bisus"]` (tertanam di
     dinding, jangan digambar);
  3. `_solid(..., orientasi=False)` — heuristic `orientasi_keluar`
     (normal menjauhi pusat vertex) salah untuk wajah dalam berongga.
- **Bug lama ikut ketemu & diperbaiki**: tag render `yaw ... pitch ...`
  crash (`NoneType`) bila pengguna hanya mengisi `--pitch` atau hanya
  `--yaw`; kini nilai default proyeksi dipakai untuk kolom yang kosong.

**Hasil uji**:

- **48/48 tes lulus** (`hasil-uji.txt`): +1 tes baru *"cangkir & gelas
  berongga valid"* — watertight (tiap tepi berarah muncul sekali +
  berlawanan sekali), volume vs analitik frustum luar−rongga (selisih
  0,16% = toleransi poligon 64 sisi), `isi` menambah volume & 64 wajah
  permukaan kopi berwarna, pegangan menambah volume + `tepian_bisus`;
  +1 tes *"fov memengaruhi jarak kamera perspektif"* (urutan jarak
  35>50>65, acuan fov 50 = 3,2 R, dan render 35 vs 65 terbukti berbeda).
- **Uji diferensial piksel**: render `isi=0.6` vs `isi=0` (sudut sama)
  hanya berbeda di mulut/interior (kopi terlihat, 7.300 px), kotak
  keterangan (V_isi), dan label sumbu (pusat vertex bergeser sedikit);
  **dinding depan y250–400: 0 px beda** → tidak ada garis kopi yang
  bocor ke dinding luar.
- Warna kopi terdeteksi 6.881 px pada render default.

**Perbaikan lanjutan (permintaan: "aku ingin metode perspektif")**:

- Varian **proyeksi perspektif** ditambahkan ke sampel: `cangkir_kopi_perspektif.png`,
  `gelas_teh_perspektif.png` (fov 50) dan `cangkir_perspektif_kuat.png`
  (fov 65 → dekat-besar jauh-kecil), plus `lembar-cangkir.png` (9 varian).
- **Bug `--fov` tidak berpengaruh**: kamera selalu auto-fit ke bingkai,
  sehingga skala proyeksi murni dari fov saling meniadakan (render fov 35
  vs 50 terbukti **identik byte** sebelum diperbaiki). Kini `buat_kamera`
  memakai fov untuk mengatur **jarak** kamera (acuan fov 50° = jarak 3,2 R;
  fov 35 → jarak ×1,48 telefoto, fov 65 → jarak ×0,67 perspektif kuat).
  Default fov 50 tidak mengubah hasil lama (hash lama tetap sama).

**Contoh**: `/sdcard/Documents/gambar-objek-2d-3d/cangkir/` (9 varian +
lembar) dan `3d/gelas.png`, `3d/cangkir.png` di galeri.

**Verifikasi visual (2 subagent, 8 gambar + crop)** — bentuk, keberogaan,
bibir, pegangan, posisi kopi, wireframe, dan arah distorsi fov (35 datar →
65 dramatis) **benar**; tidak ada garis nyasar horizontal, tidak ada bolong
atau tembus. Temuan yang ditindaklanjuti:

1. **Teks kotak keterangan terpotong** (`…pegangan tabung r = 0.`) pada
   render 600 px → string `catatan` cangkir dipendekkan (kini
   `isi 60% (tinggi 3.112), pegangan r = 0.3`); terukur teks terkanan
   x=536 < 590 ✓.
2. **Klaim arah cahaya salah di dokumen** — terukur dinding luar kiri
   terang / kanan gelap; vektor default `-0.45,0.7,0.55` memang dari
   **kiri-atas layar** → dokumen dikoreksi (katalog & laporan).
3. **`V = 22.399` vs `57.6772` bukan bug** — gambar depan memakai `isi=0`
   (hanya material), yang lain `isi=0.6` (material + kopi); kedua angka
   cocok dengan analitik.
4. **"Dua garis vertikal pendek di dinding gelas" bukan artefak** —
   diverifikasi pixel-level lewat crop 3×: yang terlihat hanya bagian
   tegak kurva outline elips bibir/siluet di titik ekstrem kiri-kanan
   (stroke normal, medan dinding polos bersih, nol piksel anomali).

Kekurangan yang sudah dirapikan (putaran ini):

1. **Kotak keterangan menutupi dasar objek** → kini renderer menyisihkan
   ruang bawah (`reserve` ≈ 62% tinggi kotak, maks 16% tinggi kanvas)
   sebelum bingkai objek; terukur dasar cangkir y=463 vs kotak y=478 ✓.
2. **Sumbu-z menembus judul** → judul kini berlatar putih rounded
   (seperti label sumbu), garis tidak lagi menembus huruf.
3. **Sisi kanan dinding datar gelap** → ambient dinaikkan 0,34 → **0,40**
   (diffuse 0,66 → 0,60, maks tetap 1,0 + spekular) di
   `cahaya_normal` & `cahaya_normal_batch` serentak.
4. **Warna teh oranye** → default `gelas` diganti kuning-emas
   `(216,156,64)` (katalog diperbarui).
5. **Facet vertikal halus pada dinding** → `segmen` default cangkir/gelas
   64 → **128** (langkah sudut 5,6° → 2,8°; render tetap 0,66 s,
   1336 wajah); terukur lonjakan lum≥3 per baris dinding 32 → 25.

Kekurangan yang masih ada (mohon dikoreksi):

1. **Label sumbu-x kadang menimpa pegangan** (proyeksi depan) — kosmetik,
   desain lama.
2. **Ujung bawah pegangan**: tabung menembus dinding membentuk kurva
   pertemuan yang terlihat (wajar); laporan subagent kedua menilainya
   "kurang rapi", subagent pertama menilai "melebur rapi" — perlu
   penilaian Anda pada gambar `cangkir_kopi.png`.

**Penyesuaian tes (putaran rapikan):** kenaikan ambient 0,34 → 0,40
mencerahkan panel hitam bola sepak (terukur 35.198 px < 70, ambang lama
40.000) → ambang dinaikkan-ke-bawah jadi 30.000 dengan komentar baru.
Tes **pola** (pulau panel hitam, ambang 42/55/65 semuanya = 6 pulau)
tetap ketat dan tidak disentuh.

**Verifikasi facet (subagent ke-3):** dinding luar kini "kehilangan karakter
facet" (gradasi kontinu), tanpa moiré/bibir bergigi/pegangan rusak. Dua
temuan lanjutan ditindaklanjuti:

1. **Pegangan masih ber-facet** → `_pegangan()` sebelumnya hardcode
   `seg_arc=28, seg_tab=24`; kini ikut parameter `segmen`
   (`max(28, segmen//3)` busur & penampang) → 42×42 pada default.
   Volume pegangan 1,5591 → 1,5726 (konvergen ke analitik πr²L, bukan
   regresi; angka lama 57,6772 di gambar = `gelas` tanpa pegangan).
2. **Tes "permukaan isi" hardcode 64 wajah** → kini mengikuti default
   `segmen=128` + tambahan tes konsistensi `segmen=64` → 64 wajah.
3. **Dinding dalam** masih menunjukkan strip tegak samar (bidang dalam
   menghadap cahaya → langkah sudut lebih menonjol) — tidak diperbaiki,
   naikkan `segmen` bila ingin lebih halus lagi.
