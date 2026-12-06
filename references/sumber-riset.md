# Sumber riset

> Catatan: pencarian web terpadu gagal (HTTP 402 - kredit habis), jadi riset
> dilakukan dengan mengambil langsung halaman sumber + Context7 untuk dokumen
> pustaka. Semua klaim matematika di `matematika.md` berasal dari daftar ini.

| # | Sumber | URL | Yang diambil |
|---|---|---|---|
| 1 | Wikipedia - 3D projection | en.wikipedia.org/wiki/3D_projection | Rumus ortografik `bx = sx·ax + cx`, proyeksi perspektif + pembagian homogen `bx = fx/fw`, klasifikasi isometrik/dimetri/trimetric, kabinet & kavalier, kelemahan proyeksi paralel |
| 2 | Wikipedia - Rotation matrix | en.wikipedia.org/wiki/Rotation_matrix | Matriks R2D & Rx/Ry/Rz, sifat `Rᵀ=R⁻¹`, `det=+1`, non-komutatif 3D, urutan perkalian kanan-ke-kiri, alias/alibi, hubungan dengan identitas sudut jumlah |
| 3 | Wikipedia (id) - Transformasi geometri | id.wikipedia.org/wiki/Transformasi_geometri | Definisi translasi/dilatasi/rotasi/refleksi, rumus rotasi pusat (a,b), refleksi terhadap sumbu & garis y=±x, konsep isometri vs kesebangunan |
| 4 | Wikipedia - Graphical projection (bagan) | en.wikipedia.org/wiki/Graphical_projection | Perbandingan ortografik/parallelografik/perspektif untuk pemilihan proyeksi |
| 5 | Context7 - matplotlib/mplot3d docs | /matplotlib/matplotlib | Temuan penting: `Poly3DCollection` memakai painter's algorithm berbasis `zsort`, dan FAQ resmi menyebut artefak kedalaman mplot3d **tidak bisa sepenuhnya diperbaiki** → alasan skill ini menulis rasterizer sendiri |
| 6 | Wikipedia - Homogeneous coordinates | en.wikipedia.org/wiki/Homogeneous_coordinates | Representasi titik `(x,y,w)` dan pembagian `w` |
| 7 | Wikipedia - Euler angles / Tait-Bryan | en.wikipedia.org/wiki/Euler_angles | Konvensi yaw-pitch-roll & urutan rotasi intrinsik |

Belum (belum sempat/akses gagal): halaman *Descriptive geometry*,
*Shading* (Gouraud/Phong), dan *Hidden-surface removal* - dipakai sebagai
pekerjaan rumah untuk versi berikutnya.
