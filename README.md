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

## Cara memasang

**Prasyarat:** Python 3 dengan paket `numpy`, `Pillow`, `sympy`.
KaTeX sudah di-vendor (`vendor/`), tetapi render rumus LaTeX memakai
**Chrome/Chromium headless** — bila tidak ada, skill otomatis jatuh ke
teks biasa (tidak fatal).

**1. Pasang global** (tersedia di semua sesi OpenCode — cara ini yang
dipakai di mesin asal):

```bash
git clone https://github.com/azisn2102/skill-gambar2d3d.git \
  ~/.config/opencode/skills/gambar2d3d
```

**2. Atau pasang per-proyek** (hanya di dalam satu proyek):

```bash
cd /path/proyek
git clone https://github.com/azisn2102/skill-gambar2d3d.git \
  .opencode/skills/gambar2d3d
```

Lokasi kompatibel lain yang juga dikenali OpenCode:
`~/.claude/skills/gambar2d3d`, `~/.agents/skills/gambar2d3d`.

**3. Verifikasi pemasangan:**

```bash
cd ~/.config/opencode/skills/gambar2d3d/scripts
python3 uji.py        # harus: 48/48 lulus
```

**4. Pakai:** skill terdaftar dengan ID **`gambar2d3d`** (ID mengikuti
nama folder — jangan ganti nama folder). OpenCode akan menawarkannya
otomatis bila relevan; sebut `@gambar2d3d` untuk memanggil eksplisit.
Contoh perintah ke agen: *"gambar kubus isometrik dengan label sisi"*.

Jika sudah terpasang dan repo diperbarui, cukup:

```bash
cd ~/.config/opencode/skills/gambar2d3d && git pull
```

## Dua varian

| Varian | Isi | Untuk |
|---|---|---|
| **Repo ini (lengkap)** | + `vendor/` (KaTeX), `laporan/`, `.gitignore`, `README.md` | **OpenCode** — rumus LaTeX penuh via Chrome headless |
| **ZIP ringan `gambar2d3d-claude.zip`** | hanya `SKILL.md`, `scripts/`, `references/` (puluhan KB) | **Claude** — folder skill read-only, output ke `/mnt/user-data/outputs/`; tanpa Chrome rumus jatuh ke teks biasa (2 tes LaTeX otomatis SKIP) |

ZIP ringan dibuat dari repo ini dengan membuang `vendor/`, `laporan/`,
`.gitignore`, dan `README.md` — strukturnya `gambar2d3d/SKILL.md` langsung
di dalam folder.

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
