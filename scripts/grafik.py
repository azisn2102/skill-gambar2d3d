#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
grafik.py — grafik fungsi y = f(x) dengan grid, sumbu berpanah, penanda akar,
dan legenda rumus LaTeX (KaTeX).

  python3 grafik.py --f "x^2" --f "2x+1" --x -6,6 --judul "Kuadrat" --out g.png
  python3 grafik.py --f "sin(x)/x" --x -12,12 --judul-tex "\\frac{\\sin x}{x}"

Notasi yang diterima: ^ (pangkat), 2x (perkalian implisit), sin cos tan asin
acos atan sinh cosh tanh exp log ln sqrt abs floor, pi, e, akar, pecahan.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alat as A          # noqa: E402
import latex as Lx        # noqa: E402

import sympy as sp        # noqa: E402
from sympy.parsing.sympy_parser import (   # noqa: E402
    parse_expr, standard_transformations, convert_xor,
    implicit_multiplication_application)

TRANS = standard_transformations + (convert_xor, implicit_multiplication_application)
DAFTAR = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log, "sqrt": sp.sqrt,
    "abs": sp.Abs, "floor": sp.floor, "sign": sp.sign,
    "pi": sp.pi, "e": sp.E, "E": sp.E,
}
PALET = [(31, 109, 178), (214, 96, 77), (58, 146, 92), (146, 88, 186),
         (200, 140, 30), (40, 150, 160)]
N_SAMPEL = 1600


def parsing(teks: str):
    """'x^2 + 2x' -> (fungsi numpy, string LaTeX, ekspresi sympy)."""
    x = sp.symbols("x")
    env = dict(DAFTAR)
    env["x"] = x
    expr = parse_expr(teks, local_dict=env, transformations=TRANS)
    f = sp.lambdify(x, expr, modules=["numpy"])
    return f, sp.latex(expr), expr


def _sampel(f, x0, x1):
    xs = np.linspace(x0, x1, N_SAMPEL)
    with np.errstate(all="ignore"):
        try:
            ys = np.asarray(f(xs), dtype=float)
        except Exception:   # noqa: BLE001
            ys = np.array([float(f(v)) for v in xs])
        if ys.shape != xs.shape:
            ys = np.broadcast_to(np.asarray(ys, float), xs.shape).copy()
    return xs, np.where(np.isfinite(ys), ys, np.nan)


def rentang_y(daftar):
    v = np.concatenate([y[np.isfinite(y)] for y in daftar if y.size])
    if v.size == 0:
        return -1.0, 1.0
    lo, hi = np.percentile(v, [1, 99])
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    pad = (hi - lo) * 0.12
    y0, y1 = lo - pad, hi + pad
    if v.min() < 0 < v.max():          # selalu tampilkan sumbu y = 0
        y0, y1 = min(y0, 0.0), max(y1, 0.0)
    return float(y0), float(y1)


def _potong(xs, ys, y0, y1):
    """Pecah kurva jadi segmen; putus di lonjakan (asimptot: tan, 1/x)."""
    lompat = np.zeros(len(xs), bool)
    lompat[1:] |= np.abs(np.diff(ys)) > 0.55 * (y1 - y0)
    lompat[1:] |= ~np.isfinite(ys[1:]) | ~np.isfinite(ys[:-1])
    idx = np.nonzero(lompat)[0]
    seg, awal = [], 0
    for i in idx:
        if i > awal:
            seg.append((xs[awal:i + 1], ys[awal:i + 1]))
        awal = i + 1
    if awal < len(xs):
        seg.append((xs[awal:], ys[awal:]))
    return [s for s in seg if len(s[0]) > 1]


def _akar(f, xs, ys):
    """Titik nol kurva pertama (perpotongan tanda + pembisekan)."""
    out = []
    fin = np.isfinite(ys)
    for i in range(1, len(xs)):
        if not (fin[i] and fin[i - 1]):
            continue
        if ys[i - 1] == 0:
            out.append(xs[i - 1])
        elif ys[i - 1] * ys[i] < 0:
            a, b, fa = xs[i - 1], xs[i], ys[i - 1]
            for _ in range(40):
                m = (a + b) / 2
                try:
                    with np.errstate(all="ignore"):
                        fm = float(f(m))
                except Exception:   # noqa: BLE001
                    break
                if not np.isfinite(fm):
                    break
                if fa * fm <= 0:
                    b = m
                else:
                    a, fa = m, fm
            r = (a + b) / 2
            # tolak lonjakan asimptot (tan, 1/x): tanda berubah tetapi
            # fungsi TIDAK lewat nol di titik itu
            try:
                with np.errstate(all="ignore"):
                    fr = float(f(r))
            except Exception:   # noqa: BLE001
                continue
            skala = max(1.0, float(np.nanmax(np.abs(ys))))
            if np.isfinite(fr) and abs(fr) <= 1e-6 * skala:
                out.append(r)
    # buang yang terlalu dekat satu sama lain
    out.sort()
    return [v for i, v in enumerate(out) if i == 0 or abs(v - out[i - 1]) > 1e-6]


def render_grafik(funcs, x0=-6.0, x1=6.0, y0=None, y1=None, judul=None,
                  judul_tex=None, grid=True, akar=True, titik=(),
                  lebar=1000, tinggi=750, S=3) -> Image.Image:
    """funcs: daftar string ekspresi (mis. ['x^2', 'sin(x)'])."""
    parsed = [parsing(t) for t in funcs]
    xs, yss = [], []
    for f, _, _ in parsed:
        a, b = _sampel(f, x0, x1)
        xs, ys = a, b
        yss.append(ys)
    if y0 is None or y1 is None:
        y0a, y1a = rentang_y(yss)
        y0 = y0a if y0 is None else y0
        y1 = y1a if y1 is None else y1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    skx = lebar / (x1 - x0)
    sky = tinggi / (y1 - y0)

    def P(x, y):
        return ((x - cx) * skx + lebar / 2, tinggi / 2 - (y - cy) * sky)

    img = A.latar(lebar * S, tinggi * S)
    d = ImageDraw.Draw(img, "RGBA")
    g = lambda v: v * S                                     # noqa: E731

    # ---- grid ------------------------------------------------------
    if grid:
        hx = A.langkah_grid(x1 - x0)
        hy = A.langkah_grid(y1 - y0)
        gx = np.arange(np.ceil(x0 / hx) * hx, x1 + hx * .5, hx)
        gy = np.arange(np.ceil(y0 / hy) * hy, y1 + hy * .5, hy)
        for v in gx:
            X = g(P(v, 0)[0])
            d.line([(X, 0), (X, g(tinggi))], fill=(226, 232, 242, 255),
                   width=max(1, int(1.4 * S)))
        for v in gy:
            Y = g(P(0, v)[1])
            d.line([(0, Y), (g(lebar), Y)], fill=(226, 232, 242, 255),
                   width=max(1, int(1.4 * S)))

    # ---- sumbu -----------------------------------------------------
    y_ax = P(0, 0)[1] if y0 <= 0 <= y1 else float(tinggi)
    x_ax = P(0, 0)[0] if x0 <= 0 <= x1 else 0.0
    A.panah(d, (0, y_ax), (lebar, y_ax), (74, 84, 106, 255),
            int(2.2 * S), S=S, ukuran=11)
    A.panah(d, (x_ax, tinggi), (x_ax, 56), (74, 84, 106, 255),
            int(2.2 * S), S=S, ukuran=11)

    # ---- kurva -----------------------------------------------------
    for i, ((f, _, _), ys) in enumerate(zip(parsed, yss)):
        warna = PALET[i % len(PALET)]
        for seg in _potong(xs, ys, y0, y1):
            xy = [(u * S, v * S) for u, v in (P(a, b)
                                              for a, b in zip(*seg))]
            d.line(xy, fill=warna + (255,), width=int(3.6 * S), joint="curve")

    img = img.resize((lebar, tinggi), Image.LANCZOS)
    d = ImageDraw.Draw(img, "RGBA")
    f_tick = A.font(ukuran=13)
    f_sumbu = A.font("DejaVuSans-Bold.ttf", 16)
    warna_teks = (74, 84, 106)

    # label grid + sumbu
    hx = A.langkah_grid(x1 - x0)
    hy = A.langkah_grid(y1 - y0)

    def _kotak_teks(t, X, Y, isi_ke_tengah=True):
        w = d.textlength(t, font=f_tick)
        X = min(max(X, 4 + w/2), lebar - 4 - w/2) if isi_ke_tengah else \
            min(max(X, 4), lebar - w - 4)
        Y = min(max(Y, 4), tinggi - 16)
        d.text((X - (w/2 if isi_ke_tengah else 0), Y), t,
               font=f_tick, fill=warna_teks)

    for v in np.arange(np.ceil(x0 / hx) * hx, x1 + hx * .5, hx):
        if abs(v) < 1e-12:
            continue                       # sudah ada penanda "O"
        X, Y = P(v, 0 if y0 <= 0 <= y1 else y0)
        _kotak_teks(f"{v:g}", X, min(max(Y + 6, 4), tinggi - 18))
    for v in np.arange(np.ceil(y0 / hy) * hy, y1 + hy * .5, hy):
        if abs(v) < 1e-12:
            continue
        X, Y = P(0 if x0 <= 0 <= x1 else x0, v)
        if Y - 8 < 58:
            continue                       # jangan menembus kotak judul
        _kotak_teks(f"{v:g}", X - 8, Y - 8, isi_ke_tengah=False)
    o = P(0, 0) if (x0 <= 0 <= x1 and y0 <= 0 <= y1) else None
    if o:
        d.text((o[0] - 17, o[1] + 6), "O", font=f_sumbu, fill=warna_teks)
    if x0 <= 0 <= x1:
        d.text((lebar - d.textlength("x") - 10, y_ax - 22), "x",
               font=f_sumbu, fill=warna_teks)
    if y0 <= 0 <= y1:
        d.text((x_ax + 24, 58), "y", font=f_sumbu, fill=warna_teks)

    # ---- penanda akar & titik -------------------------------------
    if akar:
        for a in _akar(parsed[0][0], xs, yss[0]):
            if abs(a) < 1e-9:
                a = 0.0                    # buang sisa pembisekan (1e-15)
            X, Y = P(a, 0)
            d.ellipse([X - 5, Y - 5, X + 5, Y + 5],
                      fill=PALET[0] + (255,), outline=(255, 255, 255, 255),
                      width=2)
            t = f"{a:.4g}"
            if a == 0.0 and o is not None:
                continue                   # sudah ada penanda "O" di asal
            w = d.textlength(t, font=A.font(ukuran=13))
            yy = Y + 12 if Y < tinggi - 60 else Y - 30
            d.rounded_rectangle([X - w/2 - 5, yy, X + w/2 + 5, yy + 20],
                                radius=5, fill=(255, 255, 255, 236),
                                outline=(226, 232, 242))
            d.text((X - w/2, yy + 3), t, font=A.font(ukuran=13),
                   fill=(168, 68, 43))
    for tx, ty in titik:
        X, Y = P(tx, ty)
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(40, 44, 60, 255),
                  outline=(255, 255, 255, 255), width=2)
        t = f"({tx:g}, {ty:g})"
        w = d.textlength(t, font=A.font(ukuran=13))
        d.rounded_rectangle([X - w/2 - 5, Y - 32, X + w/2 + 5, Y - 12],
                            radius=5, fill=(255, 255, 255, 236),
                            outline=(226, 232, 242))
        d.text((X - w/2, Y - 29), t, font=A.font(ukuran=13), fill=(40, 44, 60))

    # ---- judul -----------------------------------------------------
    jt = judul_tex or judul or "Grafik fungsi"
    if judul_tex and Lx.tersedia():
        im = Lx.gambar(judul_tex, ukuran=26, warna="#1a2438")
        if im:
            img.paste(im, (int((lebar - im.width) / 2), 16), im)
    else:
        f_j = A.font("DejaVuSans-Bold.ttf", 24)
        t = jt.upper() if not judul_tex else jt
        w = d.textlength(t, font=f_j)
        d.rounded_rectangle([(lebar - w)/2 - 14, 12, (lebar + w)/2 + 14, 52],
                            radius=8, fill=(255, 255, 255, 240),
                            outline=(226, 232, 242))
        d.text(((lebar - w)/2, 20), t, font=f_j, fill=(26, 36, 56))

    # ---- legenda (rumus LaTeX) ------------------------------------
    baris = []
    for i, (_, tex, _) in enumerate(parsed):
        warna = PALET[i % len(PALET)]
        label = "y = " + tex
        im = Lx.gambar(label, ukuran=18, warna="#24304c") if Lx.tersedia() else None
        if im is None:
            f_l = A.font(ukuran=15)
            w = d.textlength(label, font=f_l)
            im = Image.new("RGBA", (int(w), 24), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((0, 2), label, font=f_l,
                                    fill=(36, 48, 76, 255))
        row = Image.new("RGBA", (34 + im.width, max(14, im.height) + 8),
                        (0, 0, 0, 0))
        dr = ImageDraw.Draw(row)
        dr.rounded_rectangle([0, int(row.height/2) - 3, 26,
                              int(row.height/2) + 3],
                             radius=3, fill=warna + (255,))
        row.paste(im, (34, int((row.height - im.height) / 2)), im)
        baris.append(row)
    if baris:
        A.bingkai_teks(d, (18, 58), baris, canvas=img)
    return img


def _norm(argv):
    """Izinkan nilai berawalan '-' (mis. --x -6,6 -> --x=-6,6)."""
    out, i = [], 0
    while i < len(argv):
        t = argv[i]
        if t in ("--x", "--y") and i + 1 < len(argv) and argv[i + 1][:1] == "-":
            out.append(t + "=" + argv[i + 1])
            i += 2
        else:
            out.append(t)
            i += 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grafik fungsi y = f(x).")
    ap.add_argument("--f", action="append", default=[], metavar="EKSPRESI",
                    help="fungsi, mis. 'x^2' atau 'sin(x)/x' (ulangi untuk banyak)")
    ap.add_argument("--x", default="-6,6", metavar="X0,X1")
    ap.add_argument("--y", default=None, metavar="Y0,Y1",
                    help="rentang y (otomatis bila tidak diisi)")
    ap.add_argument("--judul", default=None)
    ap.add_argument("--judul-tex", default=None, help="judul sebagai rumus LaTeX")
    ap.add_argument("--titik", action="append", default=[], metavar="X,Y",
                    help="titik penanda (ulangi)")
    ap.add_argument("--tanpa-grid", action="store_true")
    ap.add_argument("--tanpa-akar", action="store_true")
    ap.add_argument("--resolusi", default="1000x750")
    ap.add_argument("--out", default="grafik.png")
    a = ap.parse_args(_norm(argv if argv is not None else sys.argv[1:]))
    if not a.f:
        ap.error("butuh minimal satu --f")
    x0, x1 = (float(v) for v in a.x.split(","))
    y0 = y1 = None
    if a.y:
        y0, y1 = (float(v) for v in a.y.split(","))
    titik = [tuple(float(v) for v in t.split(",")) for t in a.titik]
    W, H = (int(v) for v in a.resolusi.split("x"))
    img = render_grafik(a.f, x0, x1, y0, y1, judul=a.judul,
                        judul_tex=a.judul_tex, grid=not a.tanpa_grid,
                        akar=not a.tanpa_akar, titik=titik,
                        lebar=W, tinggi=H)
    img.save(a.out)
    print(f"{a.out}  {W}x{H}  ({len(a.f)} fungsi)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
