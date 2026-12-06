# skill-gambar2d3d

**Satu skill, banyak agen.** Membuat gambar **2D (bangun datar, transformasi
matriks, grafik fungsi)** dan **3D (bangun ruang, proyeksi isometrik/ortografik/
perspektif, shading)** **dari nol memakai matematika** — matriks transformasi,
trigonometri, koordinat homogen, back-face culling, painter's algorithm,
shading Lambert — memakai **Pillow + numpy** (KaTeX di-*vendor* untuk rumus
LaTeX).

Memakai format terbuka **Agent Skills** (`SKILL.md` + `name`/`description`),
jadi proyek yang sama dipasang di **OpenCode, Claude, ChatGPT/Codex, dan
Manus** — satu sumber, tanpa codebase kedua.

## Isi

| Path | Isi |
|---|---|
| `SKILL.md` | Instruksi utama skill untuk agen |
| `scripts/geom.py` | Geometri & matriks (2D & 3D), pembangun bangun, kamera/proyeksi, cahaya |
| `scripts/render2d.py` / `render3d.py` | Renderer & CLI |
| `scripts/grafik.py` / `latex.py` | Grafik fungsi + rumus LaTeX/KaTeX |
| `scripts/uji.py` | 48 tes otomatis (matriks, volume analitik, watertight, fov, bola sepak, …) |
| `scripts/galeri.py` | Generator galeri sampel |
| `install.sh` | Pasang sekali untuk OpenCode + Claude Code + ChatGPT/Codex (symlink) |
| `references/katalog-bangun.md` | Katalog bangun + parameter + rumus |
| `vendor/` | KaTeX + font (untuk render offline) |
| `laporan/` | `LAPORAN-PENGUJIAN.md`, `hasil-uji.txt` (48/48), `daftar-file.txt` |

## Cara memasang (semua agen)

**Prasyarat:** Python 3 + `numpy`, `Pillow`, `sympy`. KaTeX sudah di-vendor;
render rumus LaTeX memakai **Chrome/Chromium headless** — bila tidak ada,
rumus jatuh ke teks biasa (tidak fatal).

### Sekali jalan — OpenCode + Claude Code + ChatGPT/Codex

```bash
git clone https://github.com/azisn2102/skill-gambar2d3d.git /tmp/skill-gambar2d3d
bash /tmp/skill-gambar2d3d/install.sh
```

`install.sh` menyalin skill ke lokasi kanonik `~/.agents/skills/gambar2d3d`
lalu menautkannya (symlink) ke `~/.claude/skills/` dan
`~/.config/opencode/skills/` — ketiganya terbaca oleh alat masing-masing
(OpenCode membaca ketiga lokasi). Idempoten: aman dijalankan ulang.

### Pemasangan manual per alat

| Alat | Lokasi / cara | Panggil |
|---|---|---|
| **OpenCode** | clone ke `~/.config/opencode/skills/gambar2d3d` (global) atau `.opencode/skills/` (proyek) | `@gambar2d3d` |
| **Claude Code** | unzip ke `~/.claude/skills/` (personal) atau `.claude/skills/` (proyek) | `/gambar2d3d` |
| **ChatGPT & Codex** | folder di `~/.agents/skills/` (user) atau `.agents/skills/` (repo); ChatGPT desktop: menu Skills | `@` / `$gambar2d3d`, `/skills` |
| **Manus** (manus.im) | **Skills → + Add → Import from GitHub** → tempel URL repo ini (syarat Manus: `SKILL.md` di root ✓); atau unggah ZIP di dialog yang sama | `/gambar2d3d` |
| **Claude web / Cowork** | unggah `gambar2d3d-claude.zip` di claude.ai → Customize → Skills; output otomatis ke `/mnt/user-data/outputs/` (sudah diatur `SKILL.md`) | otomatis / `@gambar2d3d` |

Per proyek: taruh folder `gambar2d3d/` di lokasi proyek masing-masing alat
(`.opencode/skills/`, `.claude/skills/`, `.agents/skills/` — OpenCode
membaca ketiganya).

### Verifikasi

```bash
python3 ~/.agents/skills/gambar2d3d/scripts/uji.py   # 48/48 (46 + 2 SKIP tanpa Chrome)
```

Uji pakai: minta *"gambar bola sepak"* atau ketik `/gambar2d3d` — bila gambar
muncul, skill aktif. Update: `git pull` di folder sumber.

## Unduhan ZIP ringan (opsional)

ZIP **ekspor cepat dari sumber yang sama** — bukan codebase kedua. Isi:
hanya `SKILL.md`, `scripts/`, `references/` (tanpa `vendor/`, `laporan/`,
`.git*`) — struktur `gambar2d3d/SKILL.md` langsung di dalam folder.

**Unduh (publik):**
https://github.com/azisn2102/skill-gambar2d3d/releases/download/v1.0/gambar2d3d-claude.zip
(juga di halaman [Releases](https://github.com/azisn2102/skill-gambar2d3d/releases)).

ZIP ini untuk unggah lewat UI (**claude.ai → Customize → Skills**,
dialog **Upload a skill** Manus) atau ekstrak cepat ke
`~/.claude/skills/`. Repo lengkap (dengan `vendor/` KaTeX) tetap yang
dipakai untuk clone/`git pull` — rumus LaTeX penuh saat Chrome tersedia.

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
