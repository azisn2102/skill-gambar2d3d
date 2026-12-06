# Matematika gambar 2D & 3D

Sumber: Wikipedia *Rotation matrix*, *3D projection*, *Transformasi geometri*
(id), dan Context7/matplotlib. Daftar lengkap: `sumber-riset.md`.

## 1. Koordinat homogen

Titik `(x, y)` ditulis `(x, y, 1)`; matriks 3x3 translasi jadi linear:

```
Translasi(a,b) = [1 0 a]   Rotasi(theta) = [cos -sin 0]   Dilatasi(s) = [s 0 0]
                 [0 1 b]                   [sin  cos 0]                 [0 s 0]
                 [0 0 1]                   [0    0   1]                 [0 0 1]
```

Keuntungan: translasi, rotasi, dilatasi, refleksi, geser semuanya jadi
perkalian matriks, dan komposisi = perkalian matriks (urutan penting).

## 2. Rumus kunci (2D)

- Rotasi searah jarum jam **jarum** + (matematika = berlawanan jarum jam):
  `x' = x·cos - y·sin`, `y' = x·sin + y·cos`.
  Rotasi berpusat `(cx, cy)`: `T(c)·R·T(-c)`.
- Dilatasi faktor `s` berpusat `(cx,cy)`: `x' = s(x-cx)+cx` (begitu juga y).
  Luas kali `s²`, keliling kali `s` (kesebangunan, bukan kongruen).
- Refleksi: sumbu-x `(x,-y)`, sumbu-y `(-x,y)`, garis `y=x` `(y,x)`,
  `y=-x` `(-y,-x)`. Sifat: `M² = I`, `det M = -1`.
- Translasi mempertahankan jarak (isometri) - bersama rotasi & refleksi.
- Sudut dalam poligon CCW: `(-atan2(cross(a,b), dot(a,b))) mod 360`,
  dengan `a` = vektor ke simpul sebelumnya, `b` = ke simpul sesudahnya.
- Luas shoelace: `A = ½|Σ (xᵢ·yᵢ₊₁ - xᵢ₊₁·yᵢ)|`.

## 3. Matriks rotasi 3D (sumbu x, y, z)

```
Rx = [1 0 0]   Ry = [ c 0 s]   Rz = [ c -s 0]
     [0 c -s]        [ 0 1 0]        [ s  c 0]
     [0 s  c]        [-s 0 c]        [ 0  0 1]
```

Sifat: `Rᵀ = R⁻¹`, `det = +1`, dan **tidak komutatif** untuk 3D
(`Rx·Rz ≠ Rz·Rx`) - urutan rotasi menentukan hasil.
Rotasi umum = perkalian ketiga matriks (yaw-pitch-roll).

## 4. Posisi & orientasi kamera

- Posisi kamera mengelilingi target (dunia Z ke atas):
  `eye = target + d·(cos e·cos a, cos e·sin a, sin e)` dengan `a` = yaw
  (azimut) dan `e` = pitch (elevasi, dibatasi ±89° agar tidak kointer).
- `look_at(eye, target, up)`: baris matriks = basis kanan `s`, atas `u`,
  belakang `-f` (f = arah pandang), kolom translasi `-R·eye`.
  Hasilnya: kamera di origin, pandangan ke arah **-Z** (konvensi OpenGL).

## 5. Proyeksi (3D -> 2D)

- **Ortografik** (paralel): `x_ndc = 2x/(r-l) - (r+l)/(r-l)`, sama untuk y.
  Ukuran tidak bergantung jarak - tepat untuk gambar kerja.
- **Perspektif**: koordinat homogen dibagi `w` (jarak), sehingga
  `x_ndc = f·x/z`, `f = 1/tan(fov/2)`. Benda jauh tampak kecil,
  garis sejajar bertemu di titik hilang. Hubungan sudut pandang:
  `α = 2·arctan(1/e_z)`.
- **Isometrik** = ortografik dengan `yaw = 45°`, `pitch = arctan(1/√2) ≈ 35,26°`
  → ketiga sumbu tampak sama pendek (foreshortening seragam).
- **Dimetri/kabinet**: yaw 54,7°/26,6° atau yaw 45° pitch 0.

## 6. Menyembunyikan bagian belakang

- **Back-face culling**: luas terarah di NDC; tanda `> 0` = menghadap kamera
  (asal winding wajah berjarak luar). Kubus isometrik menyisakan 3 wajah.
- **Painter's algorithm**: urutkan wajah dari yang paling jauh ke dekat,
  lalu gambar berurutan.
- **Tepi tersembunyi**: tepi disembunyikan bila kedua wajah pemiliknya
  menghadap jauh. Untuk permukaan halus, tepi dengan sudut dihedral < 18°
  tidak digambar (mencegah kesan jaring pada bola/kerucut/tabung).
- **Shading Lambert**: `I = 0,34 + 0,66·max(0, n̂·L)` (+ spekular kecil),
  dengan `L` arah cahaya tetap di ruang kamera.

## 7. Trigonometri yang dipakai

`sin`, `cos`, `tan`, `atan2(y,x)` (sudut berarah), identitas
`cos²+sin² = 1` (memastikan rotasi tidak mengubah panjang sisi),
sudut antara dua vektor `atan2(|a×b|, a·b)`, jarak Pythagoras
`d = √(Δx²+Δy²+Δz²)`, dan jari-jari lingkaran luar poligon beraturan
`R = s / (2·sin(π/n))`.

## 8. Grafik fungsi (dipakai `grafik.py`)

- **Ekspresi -> fungsi**: `sympy.parse_expr` dengan transformasi `convert_xor`
  (`^` = pangkat, bukan XOR) + perkalian implisit (`2x` = 2·x), lalu
  `lambdify(..., modules=['numpy'])`. Label memakai `sympy.latex(expr)`.
- **Rentang y otomatis**: persentil 1-99 dari 1600 sampel (tahan asimptot),
  ditambah 12% padding, dan selalu memuat 0 bila kurva melewati sumbu.
- **Pemisah diskontinuitas**: potong kurva bila lonjakan antar-sampel
  > 55% tinggi jendela atau ada NaN/Inf (contoh: `tan`, `1/x`).
- **Titik nol**: deteksi perubahan tanda lalu **pembisekan 40 iterasi**
  (~presisi 10⁻¹²); hasil diverifikasi `|f(r)| ≤ 10⁻⁶ × skala` agar
  lonjakan asimptot tidak dianggap akar.
- **Grid**: langkah cantik `langkah_grid` (1, 2, 5 × 10^k) di kedua sumbu;
  skala x dan y independen (rentang bisa berbeda bentuk).

## 9. Pipeline LaTeX (dipakai `latex.py`)

`rumus -> HTML (KaTeX lokal) -> Chrome headless screenshot -> potong tepi
-> PIL RGBA`. Dua teknik penting:

- **Batch**: banyak rumus disusun sebagai sel tetap (1600 px × (4u+60)) dalam
  satu halaman, satu rilis Chrome untuk ≤12 rumus; tiap sel dipotong berdasarkan
  tinggi sel × faktor skala.
- **Deteksi gagal**: sel yang KaTeX-nya error diberi latar magenta
  (`data-ok="0"`) sehingga Python mengembalikan `None` - bukan teks merah
  (`throwOnError:false`) yang bisa bocor ke gambar.
