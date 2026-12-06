# skill-gambar2d3d

Backup GitHub dari skill OpenCode **`gambar2d3d`**: membuat gambar **2D (bangun
datar, transformasi matriks, grafik fungsi)** dan **3D (bangun ruang, proyeksi
isometrik/ortografik/perspektif, shading)** **dari nol memakai matematika** —
matriks transformasi, trigonometri, koordinat homogen, back-face culling,
painter's algorithm, shading Lambert — memakai hanya **Pillow + numpy**
(KaTeX di-*vendor* untuk render rumus LaTeX).

## Isi

| Path | Isi |
|---|---|
| `SKILL.md` | Instruksi utama skill untuk agen |
| `scripts/geom.py` | Geometri & matriks (2D & 3D), pembangun bangun, kamera/proyeksi, cahaya |
| `scripts/render2d.py` / `render3d.py` | Renderer & CLI |
| `scripts/grafik.py` / `latex.py` | Grafik fungsi + rumus LaTeX/KaTeX |
| `scripts/uji.py` | 48 tes otomatis (matriks, volume analitik, watertight, fov, bola sepak, …) |
| `scripts/galeri.py` | Generator galeri sampel |
| `references/katalog-bangun.md` | Katalog bangun + parameter + rumus |
| `vendor/` | KaTeX + font (untuk render offline) |
| `laporan/` | `LAPORAN-PENGUJIAN.md`, `hasil-uji.txt` (48/48), `daftar-file.txt` |

## Menjalankan uji

```bash
cd scripts && python3 uji.py
```

## Contoh cepat

```bash
python3 scripts/render3d.py cangkir --proyeksi perspektif --fov 50 \
  --set isi=0.6 --out cangkir.png --resolusi 600x600
```

Status: **48/48 tes lulus** (lihat `laporan/hasil-uji.txt`).
