#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render2d.py — gambar bangun datar (objek 2D) dan demo transformasi geometri
(translasi, rotasi, dilatasi, refleksi, komposisi) memakai pustaka geom.py.

Hanya butuh Pillow + numpy (tanpa matplotlib).
Pembagian kerja: bentuk/grid/garis digambar pada resolusi 3× lalu diperkecil
(LANCZOS) agar halus; SEMUA teks digambar setelah diperkecil agar tajam.

Contoh:
  python3 render2d.py --bangun segitiga --set a=5 --set b=5 --set c=6
  python3 render2d.py --bangun persegi --set s=4 --demo rotasi --sudut 45
  python3 render2d.py --demo komposisi --bangun jajar_genjang
  python3 render2d.py --daftar
"""
from __future__ import annotations

import argparse
import inspect
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G          # noqa: E402
import alat as A          # noqa: E402

DEMO = ["rotasi", "dilatasi", "translasi", "refleksi", "komposisi"]
S = 3                                    # faktor supersampling
WARNA_ISI = (91, 134, 201)
WARNA_TEPI = (40, 68, 128)
WARNA_BENDA = (138, 146, 164)
WARNA_GARIS = (192, 86, 58)


def bangun_dari_cli(nama, setelan):
    if nama not in G.BANGUN_2D:
        raise SystemExit(f"bangun {nama!r} tidak dikenal. Lihat --daftar.")
    fn = G.BANGUN_2D[nama]
    sig = inspect.signature(fn)
    kwargs = {}
    for k, v in setelan.items():
        if k not in sig.parameters:
            raise SystemExit(f"parameter {k!r} tidak ada pada {nama} "
                             f"(pilihan: {[p for p in sig.parameters]})")
        tipo = sig.parameters[k].default
        kwargs[k] = int(v) if isinstance(tipo, int) else float(v)
    return fn(**kwargs)


# ------------------------------------------------------------------ dasar

def _dasar(titik, lebar, tinggi, margin=0.20):
    """Latar + grid + sumbu pada resolusi 3×.

    -> (img_HR, pemeta, ticks_x, ticks_y)   label angka sumbu (koordinat akhir)
    """
    pm = A.Pemeta(titik, lebar, tinggi, margin=margin)
    img = A.latar(lebar*S, tinggi*S, atas=(253, 254, 255), bawah=(239, 244, 250))
    d = ImageDraw.Draw(img, "RGBA")

    x0, y0, x1, y1 = pm.jendela()
    step = A.langkah_grid(min(x1 - x0, y1 - y0))
    ticks_x, ticks_y = [], []

    v = np.arange(np.floor(x0/step)*step, x1 + step*0.999, step)
    for x in v:
        if abs(x) < step*1e-6:
            continue
        px = pm([[x, 0]])[0]
        d.line([(px[0]*S, 0), (px[0]*S, tinggi*S)],
               fill=(203, 212, 226, 255), width=1*S)
        ticks_x.append((px[0], f"{x:g}"))
    h = np.arange(np.floor(y0/step)*step, y1 + step*0.999, step)
    for y in h:
        if abs(y) < step*1e-6:
            continue
        py = pm([[0, y]])[0]
        d.line([(0, py[1]*S), (lebar*S, py[1]*S)],
               fill=(222, 229, 240, 255), width=1*S)
        ticks_y.append((py[1], f"{y:g}"))

    # sumbu koordinat (berpanah)
    o = pm([[0, 0]])[0]
    uj_x, uj_y = pm([[x1, 0]])[0], pm([[0, y1]])[0]
    A.panah(d, (0, o[1]), (uj_x[0], o[1]), (74, 84, 106, 255), 2*S, S=S, ukuran=9)
    A.panah(d, (o[0], tinggi), (o[0], uj_y[1]), (74, 84, 106, 255), 2*S, S=S,
            ukuran=9)
    return img, pm, ticks_x, ticks_y


def _teks_sumbu(d, pm, ticks_x, ticks_y):
    f = A.font(ukuran=11)
    for px, t in ticks_x:
        d.text((px + 3, pm.tinggi - 20), t, font=f, fill=(120, 130, 150))
    for py, t in ticks_y:
        d.text((8, py - 14), t, font=f, fill=(120, 130, 150))
    f2 = A.font("DejaVuSans-Bold.ttf", 15)
    x0, y0, x1, y1 = pm.jendela()
    ujx, ujy = pm([[x1, 0]])[0], pm([[0, y1]])[0]
    if 0 <= ujx[0] <= pm.lebar:
        d.text((ujx[0] + 7, ujx[1] - 22), "x", font=f2, fill=(74, 84, 106))
    if 0 <= ujy[1] <= pm.tinggi:
        d.text((ujy[0] + 8, ujy[1] - 10), "y", font=f2, fill=(74, 84, 106))
    o = pm([[0, 0]])[0]
    if 0 <= o[0] <= pm.lebar and 0 <= o[1] <= pm.tinggi:
        d.text((o[0] - 17, o[1] + 6), "O", font=f2, fill=(74, 84, 106))


def _judul(d, judul, lebar):
    f_judul = A.font("DejaVuSans-Bold.ttf", 26)
    w = d.textlength(judul, font=f_judul)
    x = (lebar - w)/2
    d.rounded_rectangle([x-14, 12, x+w+14, 52], radius=8,
                        fill=(255, 255, 255, 240), outline=(226, 232, 242))
    d.text((x, 19), judul, font=f_judul, fill=(26, 36, 56))


def _kotak_label(d, xy, t, f, warna):
    w = d.textlength(t, font=f)
    d.rounded_rectangle([xy[0]-w/2-5, xy[1]-10, xy[0]+w/2+5, xy[1]+10],
                        radius=5, fill=(255, 255, 255, 236),
                        outline=(226, 232, 242))
    d.text((xy[0]-w/2, xy[1]-9), t, font=f, fill=warna)


def _label_sisi(d, pm, poly, warna=WARNA_TEPI):
    p = np.asarray(poly, float)
    c = p.mean(axis=0)
    f = A.font(ukuran=13)
    ukuran = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]))
    for i in range(len(p)):
        a, b = p[i], p[(i+1) % len(p)]
        mid = (a + b) / 2
        arah = mid - c
        n = np.linalg.norm(arah)
        arah = arah/n if n > 1e-9 else np.array([0.0, 1.0])
        xy = pm([mid + arah*ukuran*0.075])[0]
        _kotak_label(d, xy, f"{np.linalg.norm(b - a):.3g}", f, warna)


def _sudut_intern(poly):
    """Sudut dalam (derajat) tiap simpul. Poligon cembung berorientasi CCW:
    sudut dalam = -sudut belok (atan2 cross/dot), dibulatkan modulo 360."""
    p = np.asarray(poly, float)
    if G.luas_signed(p) < 0:
        p = p[::-1]
    n = len(p)
    out = []
    for i in range(n):
        v = p[i]
        a = p[(i-1) % n] - v          # arah ke simpul sebelumnya
        b = p[(i+1) % n] - v          # arah ke simpul sesudahnya
        ang = np.degrees(np.arctan2(np.cross(a, b), np.dot(a, b)))
        out.append((-ang) % 360.0)
    return out


def _label_sudut(d, pm, poly):
    p = np.asarray(poly, float)
    if len(p) > 6:
        return
    sudut = _sudut_intern(p)
    ukuran = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]))
    r = ukuran * 0.085
    f = A.font(ukuran=13)
    for i, (v, s) in enumerate(zip(p, sudut)):
        a = p[(i-1) % len(p)] - v
        b = p[(i+1) % len(p)] - v
        t1 = np.arctan2(b[1], b[0])            # arah ke simpul sesudahnya
        t2 = np.arctan2(a[1], a[0])            # arah ke simpul sebelumnya
        while t2 <= t1 + 1e-12:
            t2 += 2*np.pi
        # PIL: sudut layar = -sudut matematika, arah maju = searah jarum jam layar
        s1, s2 = -np.degrees(t2), -np.degrees(t1)
        if s2 <= s1:
            s2 += 360
        q = pm([v])[0]
        rr = r*pm.skala
        if abs(s - 90.0) <= 1.0:
            # siku-siku: tanda kotak (bukan busur lingkaran)
            u1 = pm([v + 0.5*a])[0] - q
            u2 = pm([v + 0.5*b])[0] - q
            n1, n2 = np.linalg.norm(u1), np.linalg.norm(u2)
            if n1 > 0 and n2 > 0:
                u1, u2 = u1/n1, u2/n2
                p1 = q + u1*rr
                p2 = q + u1*rr + u2*rr
                p3 = q + u2*rr
                d.line([tuple(p1), tuple(p2), tuple(p3)],
                       fill=WARNA_GARIS + (255,), width=2*S, joint="curve")
            mid = (t1 + t2) / 2
            xy = pm([v + 2.1*r*np.array([np.cos(mid), np.sin(mid)])])[0]
        else:
            d.arc([q[0]-rr, q[1]-rr, q[0]+rr, q[1]+rr],
                  start=s1, end=s2, fill=WARNA_GARIS + (255,), width=2*S)
            mid = (t1 + t2) / 2
            xy = pm([v + 1.6*r*np.array([np.cos(mid), np.sin(mid)])])[0]
        _kotak_label(d, xy, f"{s:.0f}°", f, (168, 68, 43))


# ------------------------------------------------------------------ gambar

def render_satu(b, judul_tambahan=None, lebar=1000, tinggi=750) -> Image.Image:
    pts = b["pts"]
    img, pm, ticks_x, ticks_y = _dasar(pts, lebar, tinggi)
    d = ImageDraw.Draw(img, "RGBA")

    poli = pm.piksel(pts)
    d.polygon([(x*S, y*S) for x, y in poli], fill=WARNA_ISI + (78,))
    d.line([(x*S, y*S) for x, y in poli] + [(poli[0][0]*S, poli[0][1]*S)],
           fill=WARNA_TEPI + (255,), width=3*S, joint="curve")

    lingkaran = b["nama"] in ("Lingkaran", "Elips")
    if lingkaran:
        o = pm([[0, 0]])[0]
        uj = pm([pts[0]])[0]
        A.panah(d, o, uj, WARNA_GARIS + (255,), 2*S, S=S, ukuran=8)
        d.ellipse([o[0]-3*S, o[1]-3*S, o[0]+3*S, o[1]+3*S],
                  fill=WARNA_TEPI + (255,))
    else:
        for x, y in poli:
            d.ellipse([x*S-4*S, y*S-4*S, x*S+4*S, y*S+4*S],
                      fill=WARNA_TEPI + (255,))

    img = img.resize((lebar, tinggi), Image.LANCZOS)
    d = ImageDraw.Draw(img, "RGBA")
    _teks_sumbu(d, pm, ticks_x, ticks_y)

    if lingkaran:
        mid = pm([np.asarray(pts[0])*0.55])[0]
        _kotak_label(d, mid, f"r = {np.linalg.norm(pts[0]):.3g}",
                     A.font(ukuran=14), WARNA_GARIS)
    else:
        _label_sisi(d, pm, pts)
        _label_sudut(d, pm, pts)

    judul = b["nama"] + (f" — {judul_tambahan}" if judul_tambahan else "")
    _judul(d, judul.upper(), lebar)

    baris = A.baris_info(b["info"], A.font(ukuran=14), A.font(ukuran=13))
    A.bingkai_teks(d, (18, 58), baris, canvas=img)
    return img


def render_demo(jenis, b, sudut=45.0, faktor=1.6, geser=(3.0, 2.0),
                refleksi="y=x", pusat=None, judul_tambahan=None,
                lebar=1000, tinggi=750) -> Image.Image:
    pts = np.asarray(b["pts"], float)
    if pusat is None:
        pusat = tuple(G.pusat_massa(pts))
    cx, cy = pusat

    if jenis == "rotasi":
        langkah = [("rotasi", G.m_rotasi(sudut, cx, cy),
                    f"rotasi {sudut:g}° pusat ({cx:.2f}, {cy:.2f})")]
    elif jenis == "dilatasi":
        langkah = [("dilatasi", G.m_dilatasi(faktor, cx=cx, cy=cy),
                    f"dilatasi faktor {faktor:g} pusat ({cx:.2f}, {cy:.2f})")]
    elif jenis == "translasi":
        langkah = [("translasi", G.m_translasi(*geser),
                    f"translasi ({geser[0]:g}, {geser[1]:g})")]
    elif jenis == "refleksi":
        langkah = [("refleksi", G.m_refleksi(refleksi),
                    f"refleksi terhadap {refleksi}")]
    else:
        langkah = [
            ("translasi", G.m_translasi(*geser),
             f"translasi ({geser[0]:g}, {geser[1]:g})"),
            ("rotasi", G.m_rotasi(sudut, cx, cy), f"rotasi {sudut:g}°"),
            ("dilatasi", G.m_dilatasi(faktor, cx=cx, cy=cy),
             f"dilatasi {faktor:g}×"),
        ]

    rantai, M_total = [], np.eye(3)
    for _, M, _ in langkah:
        M_total = M @ M_total
        rantai.append(G.aplikasi2d(M_total, pts))

    semua = np.vstack([pts] + rantai)
    garis_cermin = None
    if jenis == "refleksi":
        batas = float(np.abs(pts).max()) * 1.7
        t = np.linspace(-batas, batas, 2)
        if refleksi == "x":
            garis_cermin = np.c_[t, np.zeros_like(t)]
        elif refleksi == "y":
            garis_cermin = np.c_[np.zeros_like(t), t]
        else:
            m = 1.0 if refleksi == "y=x" else -1.0
            garis_cermin = np.c_[t, m*t]
        semua = np.vstack([semua, garis_cermin])

    img, pm, ticks_x, ticks_y = _dasar(semua, lebar, tinggi, margin=0.20)
    d = ImageDraw.Draw(img, "RGBA")

    def poly(P, warna, isi=None, tebal=3, putus=False):
        q = pm.piksel(P)
        koord = [(x*S, y*S) for x, y in q]
        if isi:
            d.polygon(koord, fill=isi)
        if putus:
            for i in range(len(q)):
                A.garis_putus(d, q[i], q[(i+1) % len(q)], warna, tebal*S,
                              panjang=9, jeda=7, S=S)
        else:
            d.line(koord + [koord[0]], fill=warna, width=tebal*S, joint="curve")

    if garis_cermin is not None:
        q = pm.piksel(garis_cermin)
        A.garis_putus(d, q[0], q[1], WARNA_GARIS + (255,), 3*S,
                      panjang=14*S, jeda=9*S, S=S)

    poly(pts, WARNA_BENDA + (255,), isi=WARNA_BENDA + (54,), tebal=2, putus=True)

    warna_langkah = [(63, 127, 82), (176, 106, 42), (122, 79, 176)]
    for k, P in enumerate(rantai):
        w_ = warna_langkah[k % 3]
        terakhir = (k == len(rantai) - 1)
        poly(P, w_ + (255,), isi=w_ + (66,) if terakhir else None,
             tebal=3, putus=not terakhir)

    # penanda pusat rotasi/dilatasi + panah perpindahan simpul pertama
    o = pm([[cx, cy]])[0]
    d.line([(o[0]-7*S, o[1]), (o[0]+7*S, o[1])], fill=WARNA_GARIS + (255,),
           width=2*S)
    d.line([(o[0], o[1]-7*S), (o[0], o[1]+7*S)], fill=WARNA_GARIS + (255,),
           width=2*S)
    a0, a1 = pm([pts[0]])[0], pm([rantai[-1][0]])[0]
    A.panah(d, a0, a1, WARNA_GARIS + (255,), 2*S, S=S, ukuran=9)

    img = img.resize((lebar, tinggi), Image.LANCZOS)
    d = ImageDraw.Draw(img, "RGBA")
    _teks_sumbu(d, pm, ticks_x, ticks_y)

    # label bentuk asal & langkah
    f_b = A.font(ukuran=13)
    _kotak_label(d, pm([pts.mean(axis=0)])[0], "benda", f_b, (100, 110, 130))
    for k, P in enumerate(rantai[:-1]):
        w_ = warna_langkah[k % 3]
        t = f"langkah {k+1}"
        _kotak_label(d, pm([P.mean(axis=0)])[0], t, A.font(ukuran=12), w_)

    judul = f"TRANSFORMASI {jenis.upper()} — {b['nama']}"
    if judul_tambahan:
        judul += f" ({judul_tambahan})"
    _judul(d, judul, lebar)

    # kotak matriks (kiri bawah, di atas label sumbu-x)
    baris = ["matriks komposisi M"] + [
        "  " + "  ".join(f"{v:7.3f}" for v in barisM) for barisM in M_total]
    h_kotak = 25*len(baris) + 22
    A.bingkai_teks(d, (18, tinggi - 44 - h_kotak),
                   [(t_, A.font(A.FONT_MONO, 13)) for t_ in baris],
                   pad=11, jarak=25, fill=(243, 246, 252, 242))

    # kotak keterangan transformasi (kanan atas)
    ket = "  ·  ".join(k[2] for k in langkah)
    f_k = A.font(ukuran=13)
    w = d.textlength(ket, font=f_k)
    d.rounded_rectangle([lebar - w - 42, 58, lebar - 18, 88], radius=6,
                        fill=(255, 247, 236, 242), outline=(230, 207, 168))
    d.text((lebar - w - 30, 65), ket, font=f_k, fill=(90, 62, 26))

    # kotak ukuran benda (kiri atas)
    A.bingkai_teks(d, (18, 58),
                   [(b["info"]["dimensi"], A.font(ukuran=14))])
    return img


# ------------------------------------------------------------------ CLI

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Gambar bangun datar 2D & demo transformasi geometri.")
    ap.add_argument("--bangun", default="persegi")
    ap.add_argument("--set", action="append", default=[], metavar="k=v")
    ap.add_argument("--demo", choices=DEMO, default=None)
    ap.add_argument("--sudut", type=float, default=45.0)
    ap.add_argument("--faktor", type=float, default=1.6)
    ap.add_argument("--geser", default="3,2", metavar="dx,dy")
    ap.add_argument("--refleksi", default="y=x",
                    choices=["x", "y", "y=x", "y=-x"])
    ap.add_argument("--pusat", default=None, metavar="x,y")
    ap.add_argument("--judul", default=None)
    ap.add_argument("--resolusi", default="1000x750", metavar="WxH")
    ap.add_argument("--out", default=None)
    ap.add_argument("--daftar", action="store_true")
    a = ap.parse_args(argv)

    if a.daftar:
        print("Bangun datar tersedia:")
        for n, fn in G.BANGUN_2D.items():
            p = ", ".join(f"{k}={v.default!r}" for k, v in
                          inspect.signature(fn).parameters.items())
            print(f"  {n:16s} ({p})")
        print("Demo transformasi:", ", ".join(DEMO))
        return 0

    setelan = {}
    for kv in a.set:
        if "=" not in kv:
            raise SystemExit(f"--set harus format k=v, bukan {kv!r}")
        k, v = kv.split("=", 1)
        setelan[k.strip()] = v.strip()

    b = bangun_dari_cli(a.bangun, setelan)
    geser = tuple(float(x) for x in a.geser.split(","))
    pusat = tuple(float(x) for x in a.pusat.split(",")) if a.pusat else None
    W, H = (int(x) for x in a.resolusi.lower().split("x"))

    if a.demo:
        img = render_demo(a.demo, b, sudut=a.sudut, faktor=a.faktor,
                          geser=geser, refleksi=a.refleksi, pusat=pusat,
                          judul_tambahan=a.judul, lebar=W, tinggi=H)
        out = a.out or f"demo_{a.demo}_{a.bangun}.png"
    else:
        img = render_satu(b, judul_tambahan=a.judul, lebar=W, tinggi=H)
        out = a.out or f"bangun_{a.bangun}.png"

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out)
    print(f"tersimpan: {out}  ({os.path.getsize(out)//1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
