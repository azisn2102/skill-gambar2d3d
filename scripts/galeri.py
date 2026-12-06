#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""galeri.py — kumpulan sampel gambar 2D & 3D + lembar rangkum.

  python3 galeri.py --keluar /sdcard/Documents/gambar2d3d
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G      # noqa: E402
import alat as A      # noqa: E402
import render2d as R2  # noqa: E402
import render3d as R3  # noqa: E402


def lembar(daftar, keluar, judul, kolom=4, ws=340, hs=255):
    """Gabungkan daftar (path, keterangan) jadi satu lembar rangkum."""
    pad, hl = 14, 30
    baris = (len(daftar) + kolom - 1) // kolom
    W = kolom * (ws + pad) + pad
    H = baris * (hs + hl + pad) + pad + 56
    img = Image.new("RGB", (W, H), (247, 249, 252))
    d = ImageDraw.Draw(img)
    d.text((pad + 4, 16), judul, font=A.font("DejaVuSans-Bold.ttf", 24),
           fill=(26, 36, 56))
    f = A.font(ukuran=14)
    for i, (path, ket) in enumerate(daftar):
        r, c = divmod(i, kolom)
        x = pad + c * (ws + pad)
        y = 56 + pad + r * (hs + hl + pad)
        if not os.path.exists(path):
            d.text((x, y), "[hilang]", font=f, fill=(200, 60, 60))
            continue
        im = Image.open(path).convert("RGB")
        im.thumbnail((ws, hs), Image.LANCZOS)
        bx, by = x + (ws - im.width)//2, y + (hs - im.height)//2
        img.paste(im, (bx, by))
        d.rectangle([bx-1, by-1, bx+im.width, by+im.height],
                    outline=(214, 221, 233))
        d.text((x + 4, y + hs + 6), ket, font=f, fill=(51, 64, 92))
    img.save(keluar)
    print(f"  lembar: {keluar} ({os.path.getsize(keluar)//1024} KB)")


D_2D = [("persegi", {}, "persegi s=4"), ("persegi_panjang", {}, "p=6 l=4"),
        ("segitiga", {"a": 3, "b": 4, "c": 5}, "segitiga siku 3-4-5"),
        ("jajar_genjang", {}, "a=6 b=4 60°"), ("trapesium", {}, "7 / 4, t=4"),
        ("belah_ketupat", {}, "d1=8 d2=6"), ("layang_layang", {}, "5+3, lebar 4"),
        ("lingkaran", {"r": 4}, "r=4"), ("elips", {}, "a=5 b=3"),
        ("poligon", {"n": 6, "r": 4}, "heksagon R=4")]

D_DEMO = [("rotasi", "persegi", {"s": 4}, "rotasi 45°"),
          ("dilatasi", "segitiga", {"a": 5, "b": 5, "c": 6}, "faktor 1.8"),
          ("translasi", "jajar_genjang", {}, "(3, 2)"),
          ("refleksi", "persegi", {"s": 4}, "sumbu y=x"),
          ("komposisi", "jajar_genjang", {}, "T · R · D")]

D_3D = ["kubus", "balok", "limas", "limas_segim", "prisma", "prisma_segim",
        "kerucut", "tabung", "bola", "bola_sepak", "gelas", "cangkir"]

D_PROYEKSI = ["isometrik", "perspektif", "depan", "sisi", "atas", "dimetri"]


def bagian_2d(keluar, W, H):
    d2 = os.path.join(keluar, "2d")
    os.makedirs(d2, exist_ok=True)
    W2, H2 = W, H
    l2 = []

    for nama, kw, ket in D_2D:
        out = os.path.join(d2, f"bangun_{nama}.png")
        R2.render_satu(G.BANGUN_2D[nama](**kw), lebar=W2, tinggi=H2).save(out)
        l2.append((out, ket))
        print("  2d:", nama)

    for jen, nama, kw, ket in D_DEMO:
        out = os.path.join(d2, f"demo_{jen}_{nama}.png")
        R2.render_demo(jen, G.BANGUN_2D[nama](**kw),
                       faktor=1.8, lebar=W2, tinggi=H2).save(out)
        l2.append((out, f"demo {jen} — {ket}"))
        print("  2d demo:", jen)
    return l2


def bagian_3d(keluar, W, H):
    d3 = os.path.join(keluar, "3d")
    os.makedirs(d3, exist_ok=True)
    l3, lp, lt = [], [], []
    for nama in D_3D:
        s = G.BANGUN_3D[nama]()
        out = os.path.join(d3, f"{nama}.png")
        R3.render(s, proyeksi="isometrik", lebar=W, tinggi=H).save(out)
        l3.append((out, f"{s['nama']} — isometrik"))
        print("  3d:", nama)
    for proj in D_PROYEKSI:
        out = os.path.join(d3, f"proyeksi_kubus_{proj}.png")
        R3.render(G.kubus(4), proyeksi=proj, lebar=W, tinggi=H).save(out)
        lp.append((out, f"kubus - {proj}"))
        print("  proyeksi:", proj)
    mode = [("kubus", "wireframe", {}), ("kerucut", "keduanya", {"r": 2.5, "t": 5}),
            ("tabung", "wireframe", {"r": 2.4, "t": 5})]
    for nama, md, kw in mode:
        out = os.path.join(d3, f"mode_{nama}_{md}.png")
        R3.render(G.BANGUN_3D[nama](**kw), mode=md, lebar=W, tinggi=H).save(out)
        l3.append((out, f"{nama} - mode {md}"))
        print("  mode:", nama, md)
    tr = [("kubus", {}, (30, 0, 40), None, None, "rotasi 30/0/40"),
          ("balok", {"px": 7, "py": 4, "pz": 3}, None, (1.4, 1.4, 1.4), None, "dilatasi 1.4x"),
          ("prisma", {"n": 6, "s": 4, "t": 5}, (0, 0, 25), None, (1.5, 0, 0), "rotasi 25 + geser x")]
    for nama, kw, rot, dil, pos, ket in tr:
        out = os.path.join(d3, f"transformasi_{nama}.png")
        R3.render(G.BANGUN_3D[nama](**kw), rotasi=rot, dilatasi=dil,
                  posisi=pos, lebar=W, tinggi=H).save(out)
        lt.append((out, f"{nama} - {ket}"))
        print("  transformasi:", nama)
    return l3, lp, lt


def main(argv=None):
    ap = argparse.ArgumentParser(description="Galeri sampel 2D & 3D.")
    ap.add_argument("--keluar", default="sampel")
    ap.add_argument("--resolusi-2d", default="1000x750")
    ap.add_argument("--resolusi-3d", default="1200x900")
    a = ap.parse_args(argv)
    W2, H2 = (int(x) for x in a.resolusi_2d.split("x"))
    W3, H3 = (int(x) for x in a.resolusi_3d.split("x"))
    os.makedirs(a.keluar, exist_ok=True)

    l2 = bagian_2d(a.keluar, W2, H2)
    l3, lp, lt = bagian_3d(a.keluar, W3, H3)

    lembar(l2, os.path.join(a.keluar, "lembar-2d.png"), "Sampel bangun datar 2D")
    lembar(l3, os.path.join(a.keluar, "lembar-3d.png"), "Sampel bangun ruang 3D")
    lembar(lp, os.path.join(a.keluar, "lembar-proyeksi.png"), "Perbandingan proyeksi")
    lembar(lt, os.path.join(a.keluar, "lembar-transformasi.png"), "Transformasi objek 3D")
    print("selesai:", a.keluar)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
