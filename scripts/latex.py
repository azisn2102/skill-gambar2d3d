#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
latex.py — merender rumus LaTeX menjadi gambar PNG transparan memakai KaTeX.

Alur: tulis HTML berisi KaTeX (vendored di ../vendor) -> buka dengan Chrome
headless (cache Playwright) -> screenshot -> potong tepi kosong -> PIL RGBA.
Banyak rumus dirender SEKALI jalan (sesi) supaya cepat (±1,3 dtk/sesi,
bukan per rumus).

  python3 latex.py "x^2 + \\frac{1}{2}" --ukuran 40 --out m.png

Pemakaiannya dari kode:
    import latex
    img = latex.gambar("y = x^2", ukuran=34)      # PIL RGBA, cache
    latex.tempel(kanvas, (x, y), "y = x^2")       # tempel ke kanvas PIL

Bila KaTeX/Chrome tidak ada atau rumus salah, fungsi membalikkan None
(pemanggil wajib jatuh ke teks biasa).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import tempfile

from PIL import Image

_SINI = os.path.dirname(os.path.abspath(__file__))
_DIST = os.path.join(_SINI, "..", "vendor", "node_modules", "katex", "dist")
_cache: dict = {}
_chrome: str | None = None
SEL_W = 1600                       # lebar sel (DIP) — rumus dipotong di sini
PER_SESI = 12                      # jumlah rumus per rilis Chrome
MAGENTA = (255, 0, 255, 255)


def cari_chrome() -> str | None:
    """Cari chrome-headless-shell (atau chrome) dari cache Playwright."""
    global _chrome
    if _chrome is not None:
        return _chrome or None
    pola = [
        os.path.expanduser("~/.cache/ms-playwright/*/chrome-headless-shell-*/"
                           "chrome-headless-shell-linux-*/chrome-headless-shell"),
        os.path.expanduser("~/.cache/ms-playwright/*/chrome-linux*/chrome"),
        "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome",
    ]
    for p in pola:
        k = sorted(glob.glob(p))
        if k:
            _chrome = k[-1]
            return _chrome
    _chrome = shutil.which("chrome-headless-shell") or ""
    return _chrome or None


def tersedia() -> bool:
    return os.path.exists(os.path.join(_DIST, "katex.min.js")) and bool(cari_chrome())


def _html(texs, ukuran: int, warna: str, display: bool, sel_h: int) -> str:
    k = "file://" + os.path.abspath(os.path.join(_DIST, "katex.min.css"))
    j = "file://" + os.path.abspath(os.path.join(_DIST, "katex.min.js"))
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{k}">
<style>
  html,body{{margin:0;background:transparent}}
  .sel{{width:{SEL_W}px;height:{sel_h}px;display:flex;align-items:center;
        justify-content:center;overflow:hidden;box-sizing:border-box}}
  .sel[data-ok="0"]{{background:#ff00ff}}
  .katex{{font-size:{ukuran}px;color:{warna}}}
</style></head><body>
{''.join(f'<div class="sel" data-ok="0"><span></span></div>' for _ in texs)}
<script src="{j}"></script>
<script>
  var texs = {json.dumps(texs)};
  var disp = {str(display).lower()};
  var els = document.querySelectorAll('.sel');
  for (var i = 0; i < els.length; i++) {{
    try {{ katex.render(texs[i], els[i].firstChild,
          {{throwOnError:true, displayMode:disp}}); els[i].dataset.ok = "1"; }}
    catch (e) {{ }}
  }}
</script></body></html>"""


def gambar_banyak(texs, ukuran: int = 34, warna: str = "#24304c",
                  display: bool = False, faktor: int = 2) -> list:
    """Render banyak rumus sekaligus. Mengembalikan daftar PIL RGBA | None."""
    hasil, antri = [], []
    for t in texs:
        kunci = (t, ukuran, warna, display, faktor)
        if kunci in _cache:
            hasil.append((kunci, _cache[kunci]))
        else:
            hasil.append((kunci, None))
            antri.append(kunci)
    if not tersedia():
        return [im for _, im in hasil]
    if not antri:
        return [im for _, im in hasil]

    chrome = cari_chrome()
    sel_h = max(160, ukuran * 4 + 60)
    for mulai in range(0, len(antri), PER_SESI):
        potong = antri[mulai:mulai + PER_SESI]
        with tempfile.TemporaryDirectory(prefix="tex-") as td:
            hp, op = os.path.join(td, "m.html"), os.path.join(td, "m.png")
            with open(hp, "w", encoding="utf-8") as f:
                f.write(_html([k[0] for k in potong], ukuran, warna, display,
                              sel_h))
            cmd = [chrome, "--headless", "--no-sandbox", "--disable-gpu",
                   "--hide-scrollbars", "--force-device-scale-factor=%d" % faktor,
                   "--default-background-color=00000000",
                   "--window-size=%d,%d" % (SEL_W, sel_h * len(potong)),
                   "--screenshot=" + op, "file://" + hp]
            try:
                subprocess.run(cmd, capture_output=True, timeout=60, check=False)
            except Exception:   # noqa: BLE001
                pass
            if not os.path.exists(op):
                for k in potong:
                    _cache[k] = None
                continue
            im = Image.open(op).convert("RGBA")
            for i, k in enumerate(potong):
                # screenshot = window * faktor (device pixel)
                y0, y1 = i * sel_h * faktor, (i + 1) * sel_h * faktor
                sel = im.crop((0, y0, im.width, y1))
                # sel magenta = KaTeX gagal (rumus salah) -> None
                if sel.getpixel((2 * faktor, 2 * faktor))[:3] == MAGENTA[:3]:
                    _cache[k] = None
                    continue
                bb = sel.getbbox()
                if not bb:
                    _cache[k] = None
                    continue
                g = sel.crop(bb)
                g = g.resize((max(1, g.width // faktor),
                              max(1, g.height // faktor)), Image.LANCZOS)
                _cache[k] = g
        # muat ulang cache untuk kunci sesi ini
    return [_cache[k] for k, _ in hasil]


def gambar(tex: str, ukuran: int = 34, warna: str = "#24304c",
           display: bool = False) -> Image.Image | None:
    """Render satu rumus LaTeX -> PIL RGBA (dipotong, cache)."""
    return gambar_banyak([tex], ukuran, warna, display)[0]


def tempel(kanvas, xy, tex: str, ukuran: int = 34, warna: str = "#24304c",
           anchor: str = "lt", display: bool = False) -> bool:
    """Tempel rumus ke kanvas PIL. anchor mengikuti konvensi PIL
    (lt = kiri-atas, mm = tengah, lb = kiri-bawah, dst)."""
    im = gambar(tex, ukuran, warna, display)
    if im is None:
        return False
    x, y = xy
    if anchor[0] == "m":
        x -= im.width / 2
    elif anchor[0] == "r":
        x -= im.width
    if anchor[1] == "m":
        y -= im.height / 2
    elif anchor[1] == "b":
        y -= im.height
    kanvas.paste(im, (int(round(x)), int(round(y))), im)
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render rumus LaTeX -> PNG.")
    ap.add_argument("tex", nargs="+", help=r"rumus LaTeX, mis. 'x^2 + \frac{1}{2}'")
    ap.add_argument("--ukuran", type=int, default=40)
    ap.add_argument("--warna", default="#24304c")
    ap.add_argument("--display", action="store_true",
                    help="mode tampilan (blok, bukan inline)")
    ap.add_argument("--out", default="rumus.png",
                    help="nama file; bila >1 rumus, diberi akhiran -1, -2, ...")
    a = ap.parse_args(argv)
    if not tersedia():
        print("KaTeX/Chrome tidak tersedia")
        return 1
    ims = gambar_banyak(a.tex, a.ukuran, a.warna, a.display)
    gagal = 0
    for i, (t, im) in enumerate(zip(a.tex, ims)):
        if im is None:
            print(f"  gagal: {t}")
            gagal += 1
            continue
        nama = a.out if len(a.tex) == 1 else (
            a.out.rsplit(".", 1)[0] + f"-{i+1}." + a.out.rsplit(".", 1)[-1])
        im.save(nama)
        print(f"{nama}  {im.width}x{im.height}")
    return 1 if gagal == len(a.tex) else 0


if __name__ == "__main__":
    raise SystemExit(main())
