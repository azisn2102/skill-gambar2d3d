---
name: gambar2d3d
description: Membuat gambar 2D (bangun datar) dan 3D (bangun ruang) dari nol memakai matematika - matriks transformasi, trigonometri, koordinat homogen, proyeksi isometrik/ortografik/perspektif, culling, painter's algorithm, shading Lambert - plus grafik fungsi dan rumus LaTeX rapi. Gunakan saat diminta menggambar/mengerender ilustrasi bangun datar & ruang (termasuk bola sepak, cangkir/gelas), grafik/plot fungsi matematika, diagram proyeksi 3D, demonstrasi transformasi geometri, jaring-jaring/denah, atau rumus LaTeX.
---

# Gambar Objek 2D & 3D

Semua gambar dihasilkan dari matematika (matriks + trigonometri), bukan dari
pustaka gambar jadi. Tidak butuh matplotlib/GPU - hanya `python3`, `numpy`,
`Pillow` (plus `sympy` untuk `grafik.py`).

## Folder output (penting)

- **Di Claude**: folder skill bersifat **read-only**. Selalu simpan hasil
  `--out` ke **`/mnt/user-data/outputs/`** (buat foldernya bila belum ada),
  lalu tampilkan hasilnya ke pengguna. **Jangan pernah** menulis ke dalam
  folder skill.
- **Di OpenCode / lingkungan lain**: pakai folder kerja yang diizinkan
  (folder proyek atau `/tmp`).

Contoh perintah yang benar untuk Claude:

```bash
python3 scripts/render3d.py kubus --set s=4 --proyeksi isometrik \
  --out /mnt/user-data/outputs/kubus.png --resolusi 600x600
python3 scripts/grafik.py --f "x^2 - 4" --x -6,6 \
  --judul "Kuadrat" --out /mnt/user-data/outputs/kuadrat.png
python3 scripts/render3d.py bola_sepak --out /mnt/user-data/outputs/bola.png
```

## Alur kerja

1. **Daftar bentuk & proyeksi**: `python3 scripts/render2d.py --daftar` dan
   `python3 scripts/render3d.py --daftar`.
2. **Render satu gambar**:
   - 2D: `python3 scripts/render2d.py --bangun segitiga --set a=3 --set b=4 --set c=6 --out g.png`
   - 2D demo transformasi: `python3 scripts/render2d.py --demo rotasi --bangun persegi --sudut 45`
   - 3D: `python3 scripts/render3d.py kubus --set s=4 --proyeksi isometrik --out g.png`
   - 3D mode: `--mode shaded|wireframe|keduanya`, `--rotasi rx,ry,rz`,
     `--dilatasi s`, `--posisi x,y,z`, `--yaw`, `--pitch`, `--fov`,
     `--resolusi WxH`, `--palet biru|hijau|jingga|merah|abu|ungu|kuning`,
     `--cahaya X,Y,Z` (arah cahaya di ruang kamera), `--no-bayangan`,
     `--no-sumbu`.
   - **Proyeksi perspektif**: `--proyeksi perspektif` (dekat besar, jauh
     kecil); `--fov` kini benar-benar mengubah hasil — fov sempit (mis. 35)
     = telefoto/datarkan sudut, fov lebar (mis. 65) = perspektif kuat
     (jarak kamera disesuaikan agar bingkai tetap sama). `--jarak`
     mengatur langsung jarak kamera (makin dekat makin kuat distorsinya).
   - **Bola sepak** (pola hitam-putih khas, siluet bulat sempurna):
     `render3d.py bola_sepak` (`--set celah=0.045` lebar garis jahitan,
     `--set celah=0` tanpa garis); warna per wajah lewat
     `solid["warna_wajah"]`. Semua titik geometri berada tepat di
     permukaan bola -> panel mengikuti lengkung bola, jahitan digambar
     sebagai garis tipis seperti bola asli.
   - **Cangkir / gelas** (berongga, untuk kopi/teh):
     `render3d.py cangkir` atau `render3d.py gelas`
     (`--set isi=0..1` tinggi cairan, `--set pegangan=0` tanpa pegangan,
     `--set tebal=..`, `--set segmen=..`). Profil (r,z) diputar jadi
     dinding luar + bibir + dinding dalam + dasar; permukaan kopi/teh
     jadi cakram berwarna (`warna_isi`); pegangan = tabung melengkung
     yang ujungnya tertanam di dinding. Shading Lambert+spekular memberi
     efek gelap-terang; warna keramik/isi lewat API Python
     (`keramik=`, `warna_isi=`, tuple RGB).
3. **Grafik fungsi** (y = f(x)):
   - `python3 scripts/grafik.py --f "x^2 - 4" --x -6,6 --judul "Kuadrat" --out g.png`
   - banyak fungsi: ulangi `--f` (mis. `--f "x^3-3x" --f "3x^2-3"` = kubik + turunannya)
   - judul rumus: `--judul-tex "\frac{\sin x}{x}"`; titik penanda: `--titik 1,-2`
   - rentang y otomatis; akar kurva pertama ditandai otomatis (`--tanpa-akar`
     untuk mematikan), `--tanpa-grid`, `--resolusi WxH`.
   - Notasi diterima: `^`, `2x` (perkalian implisit), `sin cos tan asin acos
     atan sinh cosh tanh exp log ln sqrt abs floor`, `pi`, `e`, pecahan.
4. **Rumus LaTeX (KaTeX)**: `python3 scripts/latex.py "x^2+\frac{1}{2}" --out m.png`
   (bisa lebih dari satu rumus sekaligus → satu rilis Chrome). Dari kode:
   `latex.gambar(tex, ukuran)` → PIL RGBA; `latex.tempel(kanvas, xy, tex)`.
   Kotak keterangan semua bangun (2D & 3D) otomatis memakai LaTeX
   (`rumus_tex`/`catatan_tex` di `geom.py`) dan jatuh ke teks biasa bila
   KaTeX/Chrome tidak ada. **Lingkungan tanpa Chrome (mis. paket ringan):
   keterangan rumus tampil sebagai teks biasa — itu normal, bukan kesalahan;
   jangan berusaha "memperbaikinya".**
5. **Uji**: `python3 scripts/uji.py` (48 tes: matriks, trigonometri, volume,
   kamera, proyeksi, culling, render, LaTeX, grafik, bola sepak, cangkir/gelas, fov). `--cepat` = lewati uji render.
   `--keluar FILE` menyimpan ringkasan ke file. Tanpa Chrome, 2 tes LaTeX
   otomatis **SKIP** (46 lulus + 2 dilewati, bukan gagal).
6. **Galeri sampel**: `python3 scripts/galeri.py --keluar <folder>` membuat
   39 gambar + 4 lembar rangkum (2d/, 3d/, lembar-*.png). Sampel varian
   khusus ada di `bola-sepak/` (6) dan `cangkir/` (10: 6 isometrik,
   3 perspektif, 1 lembar).
7. **Wajib inspeksi visual**: buka hasilnya (tool `read` bisa membaca PNG),
   lalu perbaiki parameter/ kode. Jangan mengklaim gambar benar tanpa melihatnya.

## Peta file

| File | Isi |
|---|---|
| `scripts/geom.py` | inti matematika: matriks 2D/3D, kamera, proyeksi, pembangun bangun datar & ruang, volume, culling |
| `scripts/alat.py` | alat gambar bersama (font, garis putus, panah, pemeta dunia->piksel) |
| `scripts/render2d.py` | renderer bangun datar + demo transformasi (PIL) |
| `scripts/render3d.py` | renderer bangun ruang: pipeline penuh + shading (PIL) |
| `scripts/grafik.py` | grafik fungsi y = f(x): grid, sumbu, akar, legenda LaTeX (sympy + PIL) |
| `geom.py::bola_sepak` | bola sepak: pola truncated icosahedron (12 pentagon hitam + 20 heksagon putih) diproyeksikan ke permukaan bola -> siluet bulat sempurna, subdivisi halus, garis jahitan tipis |
| `geom.py::cangkir` / `geom.py::gelas` | cangkir/gelas berongga: profil (r,z) diputar jadi dinding+bibir+dasar, permukaan isi (kopi/teh) berwarna, pegangan tabung melengkung tertanam di dinding |
| `scripts/latex.py` | render rumus LaTeX -> PNG transparan (KaTeX + Chrome headless, cache & batch) |
| `scripts/uji.py` | 48 tes otomatis |
| `scripts/galeri.py` | generator galeri sampel + lembar rangkum |
| `vendor/node_modules/katex/` | pustaka KaTeX (CSS+JS+font) dipakai `latex.py`, tanpa unduhan daring — **hanya di paket lengkap**; paket ringan tanpa Chrome tidak memerlukannya |
| `references/matematika.md` | rumus & penjelasan (matriks, trigonometri, proyeksi) |
| `references/katalog-bangun.md` | parameter + rumus tiap bangun |
| `references/sumber-riset.md` | daftar sumber internet yang diriset |

## Konvensi (jangan dilanggar)

- Vektor kolom: `p' = M @ p`; komposisi `gabung(A, B)` = `B @ A` (A dulu).
- Sudut **derajat** di antarmuka, radian di dalam.
- Dunia kanan-tangan, **Z ke atas** (z = tinggi); kamera lihat arah **-Z**.
- 2D pakai koordinat homogen 3x3, 3D homogen 4x4.
- Order rotasi 3D: `rotasi_euler(rx, ry, rz)` = Rz lalu Ry lalu Rx.
- Gambar digambar 3x (supersampling) lalu diperkecil; **teks selalu sesudah
  diperkecil** supaya tajam.

## Batasan yang sudah diketahui (jujur)

1. **Painter's algorithm** tetap berbasis kedalaman titik berat wajah.
   Bangun cembung (kubus, balok, limas, prisma, kerucut, tabung, bola,
   bola sepak) selalu benar. Bangun **berongga** (cangkir, gelas) sudah
   didukung: tepi digambar bertahap (setelah kedua wajah pemiliknya
   terisi) sehingga tepi sisi jauh tidak bocor ke dinding luar, dan tepi
   tutup pegangan ditandai `tepian_bisus`. Namun tumpang-tumpih wajah
   yang sangat tidak biasa bisa tetap salah urut.
2. **Shading datar (flat)** per wajah - kerucut/tabung masih terlihat
   sedikit berbintik; belum ada Gouraud/Phong per piksel. Bola sepak
   menyiasatinya dengan subdivisi halus (±46 ribu segitiga pada default)
   sehingga gradasinya halus.
3. **Belum ada garis ukur/dimensi otomatis** (panah "4 cm" di sisi); dimensi
   baru ditulis di kotak keterangan.
4. **Belum ada jaring-jaring (net) bangun ruang** dan belum ada mode tampak
   depan/sisi/atas otomatis dalam satu gambar (multiview).
5. **Tekstur, warna per material, cahaya berbayang (shadow map), dan
   anti-alias tepi** belum ada (anti-alias hanya dari supersampling 3x).
6. **Font** mengikuti DejaVu/Liberation yang terpasang; simbol Unicode
   tertentu (mis. ⁴⁄₃) bergantung dukungan font.
7. Mesin ini **tanpa `pip`** dan **matplotlib rusak** (modul `six` hilang) -
   karena itu semua renderer memakai Pillow. Jangan menambah dependensi baru
   tanpa memastikan bisa dipasang. (`sympy` dipakai `grafik.py` untuk
   mengurai ekspresi — pastikan terpasang di lingkungan tujuan.)
8. **LaTeX butuh Chrome headless** (cache Playwright) + KaTeX di `vendor/`;
   tanpa keduanya semua rumus otomatis jatuh ke teks biasa - bukan galat.
   Render pertama ±1,3 dtk (rilis Chrome), sesudahnya `latex.py` mem-batch
   banyak rumus dalam satu rilis dan menyimpan cache per proses.
9. **Grafik** baru mendukung fungsi y = f(x) eksplisit (bukan kurva parametrik
   atau daerah area); diskontinuitas (tan, 1/x) dipotong otomatis.
