# Katalog bangun: parameter & rumus

Jalankan `render2d.py --daftar` / `render3d.py --daftar` untuk daftar resmi.

## Bangun datar (`--bangun X --set k=v`)

| nama | parameter | rumus yang ditampilkan |
|---|---|---|
| persegi | `s` | L = s², K = 4s |
| persegi_panjang | `p`, `l` | L = p·l, K = 2(p+l) |
| segitiga | `a`, `b`, `c` (3 sisi) | L = ½·c·t, K = a+b+c |
| jajar_genjang | `a`, `b`, `sudut` | L = a·t, K = 2(a+b) |
| trapesium | `a`, `b`, `t` (sama kaki) | L = ½(a+b)·t |
| belah_ketupat | `d1`, `d2` | L = ½·d1·d2, K = 4·sisi |
| layang_layang | `atas`, `bawah`, `lebar` | L = ½(atas+bawah)·lebar |
| lingkaran | `r` | L = πr², K = 2πr |
| elips | `a`, `b` | L ≈ πab, K ≈ Ramanujan |
| poligon | `n`, `R` (jari-jari luar) | L = ½nR²·sin(360°/n) |

Demo: `--demo rotasi|dilatasi|translasi|refleksi|komposisi`
opsi `--sudut`, `--faktor`, `--geser dx,dy`, `--refleksi x|y|y=x|y=-x`, `--pusat x,y`.

## Bangun ruang (`python3 render3d.py NAMA --set k=v`)

| nama | parameter | rumus |
|---|---|---|
| kubus | `s` | V = s³, L = 6s² |
| balok | `px`, `py`, `pz` | V = p·l·t, L = 2(pl+pt+lt) |
| limas | `n`, `s`, `t` | V = ⅓·L_alas·t, L_alas = n·s²/(4·tan(π/n)) |
| prisma | `n`, `s`, `t` | V = L_alas·t |
| kerucut | `r`, `t` (segmen 64) | V = ⅓πr²t, L_selimut = πr√(r²+t²) |
| tabung | `r`, `t` (segmen 64) | V = πr²t, L = 2πr(r+t) |
| bola | `r`, `lat`, `lon` | V = ⁴⁄₃πr³, L = 4πr² |
| bola_sepak | `r`, `celah`, `subdiv` | V = (125+43√5)/4·a³, L = (3√(25+10√5)+30√3)·a² |
| gelas | `r_atas`, `r_bawah`, `t`, `tebal`, `isi`, `segmen` | V = πh/3·(R²+Rr+r²) (frustum luar − rongga) |
| cangkir | `r_atas`, `r_bawah`, `t`, `tebal`, `isi`, `pegangan`, `r_peg`, `lebar_peg`, `segmen` | sama seperti gelas + volume pegangan |

Alias: `limas_segim` = limas n=3, `prisma_segim` = prisma n=3.

## Opsi renderer 3D

`--proyeksi isometrik|perspektif|depan|sisi|atas|ortografik|dimetri|kabinet`,
`--yaw`, `--pitch`, `--jarak`, `--fov`, `--rotasi rx,ry,rz`,
`--dilatasi s|sx,sy,sz`, `--posisi x,y,z`, `--mode shaded|wireframe|keduanya`,
`--judul`, `--info`, `--warna #rrggbb`, `--palet ...`, `--no-sumbu`,
`--no-bayangan`, `--resolusi WxH`, `--out file.png`.

**Proyeksi perspektif & fov**: kamera auto-fit ke bingkai, jadi skala
proyeksi murni dari fov saling meniadakan — karena itu `buat_kamera`
memakai fov untuk mengatur **jarak** (acuan fov 50° = jarak 3,2 R):
`fov 35` → kamera jauh (telefoto, datar), `fov 65` → kamera dekat
(perspektif kuat, dekat-besar jauh-kecil). `--jarak` memaksa jarak
langsung. Default fov 50 tidak mengubah hasil proyeksi lama.

## Grafik fungsi (`scripts/grafik.py`)

| opsi | arti |
|---|---|
| `--f EKSPRESI` | fungsi y = f(x), ulangi untuk banyak kurva |
| `--x X0,X1` | rentang x (tulis `--x=-6,6` bila argumen diawali minus) |
| `--y Y0,Y1` | rentang y (otomatis dari sampel bila kosong) |
| `--judul T` / `--judul-tex LATEX` | judul teks / judul rumus |
| `--titik X,Y` | penanda titik (ulangi) |
| `--tanpa-grid`, `--tanpa-akar` | matikan grid / penanda akar |
| `--resolusi WxH`, `--out FILE` | ukuran & file keluaran |

Contoh:

```bash
python3 scripts/grafik.py --f "x^2 - 4" --x -6,6 --judul "Kuadrat" --out g.png
python3 scripts/grafik.py --f "sin(x)/x" --x -12,12 --judul-tex "\frac{\sin x}{x}" --out s.png
python3 scripts/grafik.py --f "x^3-3x" --f "3x^2-3" --x -2.5,2.5 --titik 1,-2 --out k.png
```

Catatan matematika: sampel 1600 titik; rentang y memakai persentil 1-99
(anti-ledakan pada asimptot) dan selalu memuat 0 bila kurva melewati sumbu;
titik nol dicari dari perubahan tanda + pembisekan 40 iterasi (presisi ~1e-12);
lonjakan > 55% tinggi jendela dipotong (pemisah asimptot tan, 1/x).

## Rumus LaTeX (`scripts/latex.py`)

- `python3 scripts/latex.py "x^2+\frac{1}{2}" --ukuran 40 --out m.png`
  (boleh lebih dari satu rumus → `rumus-1.png`, `rumus-2.png`, ...).
- Dari kode: `latex.gambar(tex, ukuran, warna)` → PIL RGBA (cache),
  `latex.tempel(kanvas, (x, y), tex, anchor="lt")`.
- Rumus salah sengaja mengembalikan `None` (deteksi sel merah muda di Chrome),
  supaya pemanggil bisa jatuh ke teks biasa - jangan pernah pakai
  `throwOnError:false` (muncul teks merah di gambar).


## Bola sepak (`bola_sepak`) — pola hitam-putih khas, siluet bulat sempurna

Geometri: **truncated icosahedron** = ikosahedron yang tiap sudutnya
dipotong 1/3 tepi -> 60 titik, 90 tepi, 32 wajah = **12 pentagon (hitam) +
20 heksagon (putih)** (Euler V-E+F = 2). Sisi panel `a = (sisi ikosahedron)/3`.

**Permukaan bola**: pola diproyeksikan ke permukaan bola (semua titik
berjarak tepat `r` dari pusat) lalu tiap panel disubdivisi menjadi
segitiga halus -> siluet lingkaran sempurna, panel mengikuti lengkung
bola (bukan panel datar yang menonjol di tepi).

| parameter | default | arti |
|---|---|---|
| `r` | 4 | jari-jari bola |
| `celah` | 0.045 | lebar garis jahitan sebagai fraksi jari-jari (0.045 ≈ 2 px pada render 600 px). `0` = pola rapat tanpa garis jahitan |
| `subdiv` | 4 | tingkat halus panel: tiap sisi panel dibagi `2**subdiv` segmen (4 → 16 segmen, 46.080 segitiga) |
| `hitam` / `putih` | (26,26,30) / (242,242,244) | warna panel |

- Wajah disimpan di `solid["warna_wajah"]` (sejajar dengan `solid["faces"]`);
  renderer mengalikannya dengan faktor Lambert sehingga panel putih jadi abu
  terang-gelap mengikuti arah cahaya. Bola memakai pencahayaan **matte**
  (tanpa spekular) supaya permukaan halus tanpa bercak faceted.
- **Jahitan**: `solid["tepi_jahit"]` (90 tepi pola × `2**subdiv` segmen)
  digambar renderer sebagai garis tipis (74,76,84) pada sisi depan bola;
  lebar garis dari `solid["lebar_jahit"]` (× jari-jari bola di layar).
- Opsi tampilan: `--cahaya X,Y,Z` (mis. `--cahaya 0.6,0.5,0.6`), `--no-bayangan`,
  `--mode shaded|wireframe|keduanya`. Mode wireframe menampilkan siluet +
  jahitan (semua tepi subdivisi dianggap halus).
- Konstruksi: ikosahedron dibangun brute-force (semua bidang 3 titik yang
  menyentuh semua titik di satu sisi), lalu tiap segi tiga jadi heksagon dan
  tiap sudut jadi pentagon (urutkan 5 titik potong sudut seputar sumbu sudut);
  pola datar tersedia terpisah lewat `pola_bola_sepak(r)`.

## Cangkir & gelas (`cangkir`, `gelas`) — berongga dengan isi kopi/teh

Dua pembangun bangun ruang **berongga** pertama di skill ini (sisanya
cembung): dinding luar miring + bibir rata + dinding dalam + dasar, dengan
opsi permukaan cairan dan pegangan. `gelas` = `cangkir(pegangan=False)`
(tanpa pegangan, warna default lebih ke kaca).

| parameter | default (cangkir) | arti |
|---|---|---|
| `r_atas` / `r_bawah` | 2.6 / 2.1 | jari-jari bibir & alas (dinding miring) |
| `t` | 5 | tinggi cangkir (z = 0..t, berdiri di z=0) |
| `tebal` | 0.28 | tebal dinding & dasar |
| `isi` | 0.6 | tinggi cairan 0..1 dari rongga (`0` = kosong; permukaan jadi lantai) |
| `pegangan` | True | tabung melengkung di bidang XZ (False = gelas polos) |
| `r_peg` / `lebar_peg` | 0.3 / 1.6 | jari-jari tabung pegangan / tonjolan ke luar |
| `segmen` | 128 | sisi lingkaran profil yang diputar (naikkan lagi = facet makin halus) |
| `keramik` | (243,242,238) | warna badan (tuple RGB, API Python) |
| `warna_isi` | (146,88,46) kopi / (216,156,64) teh | warna permukaan cairan |

Cara kerja:

- **Profil diputar** (`_putar`): daftar titik (r, z) menutup diputar di
  sekitar sumbu z; titik r = 0 jadi kutub (tanpa wajah degenerat).
  Profil cangkir: alas → dinding luar → bibir → dinding dalam →
  permukaan isi (atau lantai) → sumbu. Winding dikoreksi otomatis lewat
  tanda volume (`_arahkan_luar`), lalu `_solid(..., orientasi=False)` —
  heuristic `orientasi_keluar` TIDAK dipakai karena wajah dalam berongga
  memang menghadap ke pusat vertex.
- **Cairan**: bila `isi > 0`, rongga hanya sampai `z_isi` dan segmen
  terakhir profil jadi cakram permukaan berwarna `warna_isi`
  (`solid["warna_wajah"]`, sejajar `faces`).
- **Pegangan** (`_pegangan`): elips di bidang XZ dari `z0=0.16t` ke
  `z1=0.84t`, ditabungi `r_peg` (24 sisi melintang → dihedral 15° dianggap
  halus). Ujungnya berhenti **setengah tebal dinding** dari permukaan luar
  sehingga tutupnya tertanam rapi; tepi tutup masuk `solid["tepian_bisus"]`
  agar renderer tidak menggambar garis di dalam dinding.
- **Renderer**: tepi digambar **bertahap** — hanya setelah semua wajah
  depan pemiliknya terisi — sehingga wajah yang lebih dekat kelak menutupi
  tepi sisi jauh (batas kopi/lantai tidak bocor ke dinding luar). Pada
  benda cembung hasilnya identik dengan perilaku lama.
- **Cahaya**: default Lambert + spekular kecil (0.40..1,35) → kiri-atas
  layar terang, kanan-bawah gelap (vektor default `-0.45,0.7,0.55` di ruang
  kamera); ambient 0,40 supaya sisi bayangan tidak mati datar;
  `--cahaya X,Y,Z` mengubah arahnya.
- **CLI**: hanya parameter angka (`--set isi=0.5`, `--set pegangan=0`);
  warna tuple lewat API Python, seperti `bola_sepak`.

Contoh: `/sdcard/Documents/gambar-objek-2d-3d/cangkir/`.
