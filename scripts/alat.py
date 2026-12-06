#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alat.py — alat gambar bersama untuk render2d & render3d (hanya Pillow + numpy).

Berisi: font, gradasi latar, warna, garis putus-putus, panah, teks berbingkai,
dan pemetaan dunia -> piksel dengan aspek rasio terjaga.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DEJAVU = "/usr/share/fonts/truetype/dejavu"
FONT_LIB = "/usr/share/fonts/truetype/liberation"
FONT_MONO = "DejaVuSansMono.ttf"


def font(nama="DejaVuSans.ttf", ukuran=16):
    for d in (FONT_DEJAVU, FONT_LIB):
        p = f"{d}/{nama}"
        try:
            return ImageFont.truetype(p, ukuran)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def gelap(warna, faktor=0.42):
    return tuple(int(c * faktor) for c in warna)


def hex_ke_rgb(t):
    t = t.lstrip("#")
    if len(t) == 3:
        t = "".join(ch * 2 for ch in t)
    return tuple(int(t[i:i+2], 16) for i in (0, 2, 4))


def latar(lebar, tinggi, atas=(252, 253, 255), bawah=(234, 239, 247)):
    """Gradasi latar vertikal halus -> PIL Image RGB."""
    y = np.linspace(0, 1, tinggi)[:, None]
    grad = (np.array(atas) * (1 - y) + np.array(bawah) * y).astype(np.uint8)
    return Image.fromarray(np.repeat(grad[:, None, :], lebar, axis=1), "RGB")


def garis_putus(d, p1, p2, warna, tebal, panjang=9.0, jeda=7.0, S=1):
    """Garis putus-putus. `p1/p2` dan `panjang/jeda` harus dalam SATU ruang
    koordinat yang sama; hasilnya dikalikan `S` sebelum digambar (untuk
    supersampling)."""
    x1, y1 = p1
    x2, y2 = p2
    L = float(np.hypot(x2 - x1, y2 - y1))
    if L < 1e-6:
        return
    n = max(int(L / (panjang + jeda)), 1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    for i in range(n):
        a = i * (panjang + jeda)
        b = min(a + panjang, L)
        d.line([((x1 + ux*a)*S, (y1 + uy*a)*S),
                ((x1 + ux*b)*S, (y1 + uy*b)*S)], fill=warna, width=tebal)


def panah(d, p1, p2, warna, tebal, S=1, ukuran=11):
    """Garis dengan kepala panah di ujung p2 (koordinat dalam piksel akhir)."""
    x1, y1 = p1
    x2, y2 = p2
    d.line([(x1*S, y1*S), (x2*S, y2*S)], fill=warna, width=tebal)
    ang = np.arctan2(y2 - y1, x2 - x1)
    a1, a2 = ang + 2.5, ang - 2.5
    d.polygon([(x2*S, y2*S),
               ((x2 + ukuran*np.cos(a1))*S, (y2 + ukuran*np.sin(a1))*S),
               ((x2 + ukuran*np.cos(a2))*S, (y2 + ukuran*np.sin(a2))*S)],
              fill=warna)


def teks(d, xy, teks_, f, fill, S=1, anchor=None, bayang=False):
    """Teks dengan koordinat piksel akhir (bukan ruang supersampling)."""
    if bayang:
        d.text((xy[0]+1, xy[1]+1), teks_, font=f, fill=(255, 255, 255, 200),
               anchor=anchor)
    d.text(xy, teks_, font=f, fill=fill, anchor=anchor)


def lebar_teks(d, teks_, f):
    return d.textlength(teks_, font=f)


def ukuran_bingkai(d, baris, pad=12, jarak=26):
    """(lebar, tinggi) kotak keterangan untuk daftar `baris`."""
    if not baris:
        return 0, 0

    def _lebar(it):
        if isinstance(it, Image.Image):
            return it.width
        t, f = it
        return d.textlength(t, font=f)

    def _tinggi(it):
        if isinstance(it, Image.Image):
            return max(jarak, it.height + 6)
        return jarak

    w = max(_lebar(it) for it in baris) + 2*pad
    h = sum(_tinggi(it) for it in baris) + 2*pad - 6
    return w, h


def baris_info(info, f_besar, f_kecil, tambahan=None, ukuran_tex=17,
               warna_tex="#2c364a"):
    """Susun daftar baris kotak keterangan dari dict `info` bangun.

    Memakai varian LaTeX (`rumus_tex`, `catatan_tex`) bila KaTeX tersedia;
    kalau tidak, jatuh ke teks biasa (`rumus`, `catatan`).
    """
    baris = []
    if info.get("dimensi"):
        baris.append((info["dimensi"], f_besar))
    if info.get("rumus"):
        im = None
        if info.get("rumus_tex"):
            import latex as Lx
            if Lx.tersedia():
                im = Lx.gambar(info["rumus_tex"], ukuran=ukuran_tex,
                               warna=warna_tex)
        baris.append(im or (info["rumus"], f_kecil))
    if info.get("catatan"):
        im = None
        if info.get("catatan_tex"):
            import latex as Lx
            if Lx.tersedia():
                im = Lx.gambar(info["catatan_tex"], ukuran=max(13, ukuran_tex - 2),
                               warna=warna_tex)
        baris.append(im or (info["catatan"], f_kecil))
    if tambahan:
        baris.append((tambahan, f_kecil))
    return baris


def bingkai_teks(d, xy, baris, pad=12, jarak=26, fill=(255, 255, 255, 236),
                 outline=(214, 221, 233), warna_teks=(44, 54, 74), S=1,
                 canvas=None):
    """Kotak keterangan berisi daftar baris. xy = pojok kiri atas (akhir).

    Tiap baris boleh berupa:
      - (teks, font)   -> teks biasa
      - PIL.Image      -> gambar (mis. hasil render LaTeX); butuh `canvas`
                          (objek PIL yang sedang digambar `d`).
    """
    if not baris:
        return 0, 0

    def _lebar(it):
        if isinstance(it, Image.Image):
            return it.width
        t, f = it
        return d.textlength(t, font=f)

    def _tinggi(it):
        if isinstance(it, Image.Image):
            return max(jarak, it.height + 6)
        return jarak

    w = max(_lebar(it) for it in baris) + 2*pad
    h = sum(_tinggi(it) for it in baris) + 2*pad - 6
    x, y = xy
    d.rectangle([x, y, x + w, y + h], fill=fill, outline=outline, width=1)
    yy = y + pad - 4
    for it in baris:
        if isinstance(it, Image.Image):
            if canvas is not None:
                canvas.paste(it, (int(x + pad),
                                  int(yy + (_tinggi(it) - it.height) / 2)), it)
        else:
            t, f = it
            d.text((x + pad, yy), t, font=f, fill=warna_teks)
        yy += _tinggi(it)
    return w, h


class Pemeta:
    """Pemetaan koordinat dunia (x kanan, y atas) -> piksel layar (y ke bawah),
    dengan aspek rasio dijaga dan margin bingkai."""

    def __init__(self, titik, lebar, tinggi, margin=0.14):
        p = np.asarray(titik, dtype=float)
        lo, hi = p.min(axis=0), p.max(axis=0)
        c = (lo + hi) / 2.0
        span = np.maximum(hi - lo, 1e-9)
        ruang_x = lebar * (1 - 2*margin)
        ruang_y = tinggi * (1 - 2*margin)
        self.skala = min(ruang_x / span[0], ruang_y / span[1])
        self.c = c
        self.lebar, self.tinggi = lebar, tinggi
        self.margin = margin

    def __call__(self, titik):
        p = np.atleast_2d(np.asarray(titik, dtype=float))
        out = np.empty((len(p), 2))
        out[:, 0] = self.lebar/2 + (p[:, 0] - self.c[0]) * self.skala
        out[:, 1] = self.tinggi/2 - (p[:, 1] - self.c[1]) * self.skala
        return out

    def piksel(self, titik):
        """Hasil dalam tuple int siap dipakai ImageDraw."""
        q = self(titik)
        return [(float(a), float(b)) for a, b in q]

    def unit(self, panjang_dunia):
        """Panjang dalam dunia -> piksel."""
        return panjang_dunia * self.skala

    def jendela(self):
        """Jendela tampilan (x0, y0, x1, y1) dalam koordinat dunia."""
        rx = self.lebar * (1 - 2*self.margin) / 2 / self.skala
        ry = self.tinggi * (1 - 2*self.margin) / 2 / self.skala
        return (self.c[0] - rx, self.c[1] - ry, self.c[0] + rx, self.c[1] + ry)


def langkah_grid(span):
    """Langkah grid 'cantik' (1, 2, 5 × 10^k) untuk rentang `span`."""
    if span <= 0:
        return 1.0
    mentah = span / 7.0
    pangkat = 10 ** np.floor(np.log10(mentah))
    for faktor in (1, 2, 5, 10):
        if mentah <= faktor * pangkat:
            return float(faktor * pangkat)
    return float(10 * pangkat)
