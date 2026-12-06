#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render3d.py — gambar bangun ruang (objek 3D) memakai pustaka geom.py.

Pipeline: model (rotasi/dilatasi/translasi) -> kamera (yaw/pitch/look-at)
          -> proyeksi (isometrik/ortografik/perspektif) -> NDC -> layar
          -> back-face culling -> painter's algorithm -> shading Lambert.

Contoh:
  python3 render3d.py kubus --set s=4 --proyeksi isometrik --out kubus.png
  python3 render3d.py kerucut --set r=3 --set t=6 --mode wireframe
  python3 render3d.py --daftar
"""
from __future__ import annotations

import argparse
import inspect
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G  # noqa: E402
import alat as A  # noqa: E402

# ---------------------------------------------------------------- palet
PALET = {
    "biru":    ((92, 134, 204), (24, 40, 72)),
    "hijau":   ((104, 176, 126), (24, 56, 36)),
    "jingga":  ((236, 156, 84), (86, 44, 14)),
    "merah":   ((216, 96, 96),  (78, 26, 26)),
    "abu":     ((152, 160, 174), (48, 52, 62)),
    "ungu":    ((150, 124, 204), (46, 34, 76)),
    "kuning":  ((238, 200, 96), (86, 66, 16)),
}
def bangun_dari_cli(nama, setelan):
    if nama not in G.BANGUN_3D:
        raise SystemExit(f"bangun {nama!r} tidak dikenal. --daftar untuk daftar.")
    fn = G.BANGUN_3D[nama]
    sig = inspect.signature(fn)
    kwargs = {}
    for k, v in setelan.items():
        if k not in sig.parameters:
            raise SystemExit(f"parameter {k!r} tidak ada pada {nama} "
                             f"(pilihan: {[p for p in sig.parameters]})")
        tipo = sig.parameters[k].default
        kwargs[k] = int(v) if isinstance(tipo, int) else float(v)
    return fn(**kwargs)


def model_matrix(rotasi, dilatasi, posisi):
    M = np.eye(4)
    if rotasi is not None:
        rx, ry, rz = rotasi
        M = G.gabung3d(G.m_rotasi_z(rz), G.m_rotasi_y(ry), G.m_rotasi_x(rx), M)
    if dilatasi is not None:
        M = G.gabung3d(G.m_skala(*dilatasi), M)
    if posisi is not None:
        M = G.gabung3d(G.m_translasi3(*posisi), M)
    return M


def render(solid, *, proyeksi="isometrik", yaw=None, pitch=None, jarak=None,
           fov=50.0, rotasi=None, dilatasi=None, posisi=None, mode="shaded",
           judul=None, tambahan=None, warna=None, sumbu=True, bayangan=True,
           lebar=1200, tinggi=900, palet="biru",
           cahaya=None) -> Image.Image:
    """`cahaya` = vektor arah cahaya di ruang kamera [x,y,z] (default
    [-0.45, 0.7, 0.55] = datang dari kiri-atas-depan)."""
    base, _edge = PALET.get(palet, PALET["biru"])
    if warna:
        base = A.hex_ke_rgb(warna)
    edge = A.gelap(base, 0.40)
    warna_per = solid.get("warna_wajah")     # warna per wajah (bola sepak)
    if warna_per:
        edge = (44, 47, 56)                  # jahitan netral gelap

    # ---- keterangan: hitung dulu agar ruang bawah bisa disisihkan ----
    f_judul = A.font("DejaVuSans-Bold.ttf", 30)
    f_tag = A.font("DejaVuSans.ttf", 16)
    f_besar = A.font("DejaVuSans-Bold.ttf", 18)
    f_kecil = A.font("DejaVuSans.ttf", 16)
    baris = A.baris_info(solid["info"], f_besar, f_kecil, tambahan)
    hbox = A.ukuran_bingkai(ImageDraw.Draw(Image.new("RGB", (8, 8))),
                            baris, pad=14, jarak=26)[1] if baris else 0
    # sisihkan bawah supaya kotak keterangan tidak menutupi dasar objek
    reserve = min(int(hbox * 0.62), int(tinggi * 0.16)) if baris else 0
    tinggi_gbr = tinggi - reserve

    model = model_matrix(rotasi, dilatasi, posisi)
    st = G.siapkan(solid, model=model, proyeksi=proyeksi, yaw=yaw, pitch=pitch,
                   jarak=jarak, fov=fov, lebar=lebar, tinggi=tinggi_gbr)

    S = 3                                    # supersampling faktor 3
    W, H = lebar * S, tinggi * S
    img = A.latar(W, H)
    d = ImageDraw.Draw(img, "RGBA")

    L = st["layar"] * S
    semua_pt = L  # semua titik (termasuk wajah belakang) untuk bbox bayangan
    x0, x1 = semua_pt[:, 0].min(), semua_pt[:, 0].max()
    y1 = semua_pt[:, 1].max()

    # ---- bayangan tanah (sebelum objek) ----------------------------
    if bayangan and mode in ("shaded", "keduanya"):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        cx = (x0 + x1) / 2
        rx = max((x1 - x0) * 0.46, 40*S)
        ry = rx * 0.20
        cy = min(y1 + ry * 0.35, H - 6*S)
        dl.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(50, 60, 80, 78))
        layer = layer.filter(ImageFilter.GaussianBlur(radius=14*S/3))
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        d = ImageDraw.Draw(img, "RGBA")

    # ---- sumbu koordinat dunia (GARIS di belakang objek, label di depan)
    p_akhir = None
    if sumbu:
        Vw = (model @ np.hstack([solid["verts"],
                                 np.ones((len(solid["verts"]), 1))]).T).T[:, :3]
        c = Vw.mean(axis=0)
        R = G.jarak_bounding(solid["verts"])
        uji = np.array([c, c + R*1.25*np.array([1, 0, 0]),
                        c + R*1.25*np.array([0, 1, 0]),
                        c + R*1.25*np.array([0, 0, 1])])
        p = G.proyeksi_poin(uji, np.eye(4), st["view"], st["proj"],
                            st["pusat_ndc"], st["skala"], lebar,
                            tinggi_gbr) * S
        p_akhir = p / S
        warna_sumbu = [(214, 74, 74), (66, 150, 96), (74, 110, 214)]
        for i in range(3):
            A.panah(d, p[0], p[i+1], warna_sumbu[i] + (255,), 3*S, S=1, ukuran=13)

    # ---- garis tersembunyi (di balik objek) untuk mode wireframe ---
    semua_e = (G.tepi_tersembunyi(solid, st["ndc"])
               if mode in ("wireframe", "keduanya") else {})
    front = st["faces"]

    # info tepi: sudut dihedral antara dua wajah pemilik -> tepi "halus"
    # (sudut < 18°) pada permukaan bulat (bola/kerucut/tabung) tidak digambar
    n_w = G.normal_face_batch(st["verts_cam"], solid["faces"])
    pemilik = {}
    for i, f in enumerate(solid["faces"]):
        idx = list(f)
        for k in range(len(idx)):
            e = tuple(sorted((idx[k], idx[(k+1) % len(idx)])))
            pemilik.setdefault(e, []).append(i)
    front_set = {tuple(f["idx"]) for f in front}

    # tepi wajah depan (dipakai isian & jahitan bola sepak)
    e_depan = set()
    for f in front:
        idx = f["idx"]
        for k in range(len(idx)):
            e_depan.add(tuple(sorted((idx[k], idx[(k+1) % len(idx)]))))

    def dihedral(e):
        if solid.get("matte"):        # permukaan bola: semua tepi halus
            return 0.0
        fs = pemilik.get(e, [])
        if len(fs) != 2:
            return 180.0
        return float(np.degrees(np.arccos(np.clip(
            np.dot(n_w[fs[0]], n_w[fs[1]]), -1.0, 1.0))))

    def halus(e):
        return dihedral(e) < 18.0

    def siluet(e):
        """Tepi batas wajah depan & belakang (garis luar benda)."""
        fs = pemilik.get(e, [])
        return len(fs) == 1 or sum(1 for i in fs
                                   if tuple(solid["faces"][i]) in front_set) == 1

    # ---- garis tersembunyi (di balik objek) ------------------------
    if mode in ("wireframe", "keduanya"):
        for (a, b), terlihat in semua_e.items():
            if not terlihat and not halus((a, b)):
                A.garis_putus(d, L[a], L[b], (110, 118, 132, 235), 2*S,
                              panjang=26, jeda=20, S=1)

    # ---- isi wajah (painter's algorithm) ---------------------------
    if mode in ("shaded", "keduanya"):
        inten_s = (G.cahaya_normal_batch(np.array([f["normal_cam"] for f in
                                                   front]), arah=cahaya,
                                         glossy=not solid.get("matte", False))
                   if front else np.zeros(0))
        bisu = solid.get("tepian_bisus", set())
        tergambar = set()          # indeks wajah asli yang sudah diisi
        e_sudah = set()            # tepi yang sudah digambar
        for f, inten in zip(front, inten_s):
            pts = [(int(round(L[i][0])), int(round(L[i][1]))) for i in f["idx"]]
            dasar = warna_per[f["asal"]] if warna_per else base
            col = tuple(min(255, int(c * inten)) for c in dasar)
            d.polygon(pts, fill=col)
            tergambar.add(f["asal"])
            # tepi tajam / siluet wajah ini — baru digambar setelah SEMUA
            # pemilik depannya terisi, supaya wajah yang lebih dekat kelak
            # ikut menutupinya.  Untuk benda cembung hasilnya sama persis;
            # untuk benda berongga (cangkir/gelas) ini mencegah tepi sisi
            # jauh (permukaan isi, lantai) bocor ke dinding luar.
            idx = f["idx"]
            for k in range(len(idx)):
                e = tuple(sorted((idx[k], idx[(k + 1) % len(idx)])))
                if e in e_sudah or e in bisu:
                    continue
                if not (not halus(e) or siluet(e)):
                    continue
                if all(o in tergambar or
                       tuple(solid["faces"][o]) not in front_set
                       for o in pemilik.get(e, [])):
                    a, b = e
                    d.line([(L[a][0], L[a][1]), (L[b][0], L[b][1])],
                           fill=edge + (255,), width=2*S)
                    e_sudah.add(e)
    else:
        # wireframe penuh: tepi terlihat di atas
        for (a, b), terlihat in semua_e.items():
            if terlihat and (not halus((a, b)) or siluet((a, b))):
                d.line([(L[a][0], L[a][1]), (L[b][0], L[b][1])],
                       fill=edge + (255,), width=3*S)

    # ---- jahitan bola sepak: garis pertemuan panel, tipis & melengkung
    jahit = solid.get("tepi_jahit")
    if jahit:
        frac = float(solid.get("lebar_jahit", 0.009))   # fraksi jari-jari
        rad = max((x1 - x0) / 2.0, 1.0)
        wj = max(S, int(round(frac * rad)))
        for e in jahit:
            if e in e_depan:                # sisi depan saja
                a, b = e
                d.line([(L[a][0], L[a][1]), (L[b][0], L[b][1])],
                       fill=(74, 76, 84, 255), width=wj)

    # ---- turunkan supersampling ------------------------------------
    img = img.resize((lebar, tinggi), Image.LANCZOS)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- label sumbu (di atas objek, berlatar putih agar terbaca) ---
    if p_akhir is not None:
        warna_sumbu = [(214, 74, 74), (66, 150, 96), (74, 110, 214)]
        lbl = ["x", "y", "z"]
        f_sumbu = A.font("DejaVuSans-Bold.ttf", 16)
        for i in range(3):
            xy = (p_akhir[i+1][0] + 9, p_akhir[i+1][1] - 20)
            w = d.textlength(lbl[i], font=f_sumbu)
            d.rounded_rectangle([xy[0]-4, xy[1]-3, xy[0]+w+4, xy[1]+19],
                                radius=4, fill=(255, 255, 255, 235))
            d.text(xy, lbl[i], font=f_sumbu, fill=warna_sumbu[i])

    # ---- teks ------------------------------------------------------
    judul = judul or solid["nama"].upper()
    tw = d.textlength(judul, font=f_judul)
    tx = (lebar - tw) / 2
    d.rounded_rectangle([tx - 8, 14, tx + tw + 8, 56], radius=6,
                        fill=(255, 255, 255, 225))
    d.text((tx, 22), judul, font=f_judul, fill=(28, 38, 58))

    tag = f"proyeksi {proyeksi}"
    if yaw is not None or pitch is not None:
        # nilai default proyeksi (bila hanya salah satu yang diisi pengguna)
        y0, p0, _ = G.PROYEKSI.get(proyeksi, (45.0, 30.0, "ortografik"))
        yy = st['yaw'] if st['yaw'] is not None else y0
        pp = st['pitch'] if st['pitch'] is not None else p0
        tag += f"  ·  yaw {yy:.0f}° pitch {pp:.1f}°"
    twg = d.textlength(tag, font=f_tag)
    ty = 26
    if lebar - twg - 24 < tx + tw + 16:      # tabrakan dgn judul -> baris bawah
        ty = 62
    d.text((lebar - twg - 24, ty), tag, font=f_tag, fill=(110, 120, 138))

    if baris:
        pad, lh = 14, 26
        wbox, hbox = A.ukuran_bingkai(d, baris, pad=pad, jarak=lh)
        y0b = tinggi - hbox - 22
        A.bingkai_teks(d, (24, y0b), baris, pad=pad, jarak=lh, canvas=img)

    return img


def _norm_argv(argv):
    """Izinkan nilai angka berawalan '-' (mis. --yaw -30 -> --yaw=-30)."""
    keluar, i = [], 0
    while i < len(argv):
        t = argv[i]
        if (t in ("--rotasi", "--dilatasi", "--posisi", "--yaw", "--pitch",
                  "--jarak", "--fov", "--cahaya")
                and i + 1 < len(argv) and argv[i + 1][:1] == "-"
                and argv[i + 1] != "-"):
            keluar.append(t + "=" + argv[i + 1])
            i += 2
        else:
            keluar.append(t)
            i += 1
    return keluar


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Gambar bangun ruang 3D (matriks + proyeksi + shading).")
    ap.add_argument("bangun", nargs="?", help="nama bangun ruang (lihat --daftar)")
    ap.add_argument("--set", action="append", default=[], metavar="k=v",
                    help="parameter bangun, ulangi per parameter")
    ap.add_argument("--daftar", action="store_true", help="tampilkan daftar")
    ap.add_argument("--proyeksi", default="isometrik",
                    choices=sorted(G.PROYEKSI), help="jenis proyeksi")
    ap.add_argument("--yaw", type=float, default=None, help="azimut kamera (derajat)")
    ap.add_argument("--pitch", type=float, default=None, help="elevasi kamera (derajat)")
    ap.add_argument("--jarak", type=float, default=None, help="jarak kamera")
    ap.add_argument("--fov", type=float, default=50.0, help="sudut pandang perspektif")
    ap.add_argument("--rotasi", type=str, default=None, metavar="rx,ry,rz",
                    help="rotasi objek (derajat)")
    ap.add_argument("--dilatasi", type=str, default=None, metavar="s|sx,sy,sz",
                    help="dilatasi (skala) objek")
    ap.add_argument("--posisi", type=str, default=None, metavar="x,y,z",
                    help="translasi objek")
    ap.add_argument("--mode", default="shaded",
                    choices=["shaded", "wireframe", "keduanya"])
    ap.add_argument("--judul", default=None)
    ap.add_argument("--info", default=None, help="baris keterangan tambahan")
    ap.add_argument("--warna", default=None, help="warna objek hex, mis. #586ecc")
    ap.add_argument("--palet", default="biru", choices=sorted(PALET))
    ap.add_argument("--no-sumbu", action="store_true")
    ap.add_argument("--no-bayangan", action="store_true")
    ap.add_argument("--cahaya", default=None, metavar="X,Y,Z",
                    help="arah cahaya di ruang kamera, mis. -0.45,0.7,0.55")
    ap.add_argument("--resolusi", default="1200x900", metavar="WxH")
    ap.add_argument("--out", default=None, help="file PNG keluaran")
    a = ap.parse_args(_norm_argv(argv if argv is not None else sys.argv[1:]))

    if a.daftar or not a.bangun:
        print("Bangun ruang tersedia:")
        for n, fn in G.BANGUN_3D.items():
            p = ", ".join(f"{k}={v.default!r}" for k, v in
                          inspect.signature(fn).parameters.items())
            print(f"  {n:14s} ({p})")
        print("Proyeksi:", ", ".join(sorted(G.PROYEKSI)))
        return 0 if a.daftar else 2

    setelan = {}
    for kv in a.set:
        if "=" not in kv:
            raise SystemExit(f"--set harus format k=v, bukan {kv!r}")
        k, v = kv.split("=", 1)
        setelan[k.strip()] = v.strip()

    solid = bangun_dari_cli(a.bangun, setelan)

    def triplet(s, nama):
        if s is None:
            return None
        try:
            vals = [float(x) for x in s.split(",")]
        except ValueError:
            raise SystemExit(f"{nama} harus angka dipisah koma")
        if len(vals) == 1:
            return vals * 3
        if len(vals) != 3:
            raise SystemExit(f"{nama} butuh 1 atau 3 angka")
        return vals

    W, H = (int(x) for x in a.resolusi.lower().split("x"))
    img = render(solid, proyeksi=a.proyeksi, yaw=a.yaw, pitch=a.pitch,
                 jarak=a.jarak, fov=a.fov, rotasi=triplet(a.rotasi, "--rotasi"),
                 dilatasi=triplet(a.dilatasi, "--dilatasi"),
                 posisi=triplet(a.posisi, "--posisi"),
                 mode=a.mode, judul=a.judul, tambahan=a.info, warna=a.warna,
                 sumbu=not a.no_sumbu, bayangan=not a.no_bayangan,
                 lebar=W, tinggi=H, palet=a.palet,
                 cahaya=triplet(a.cahaya, "--cahaya"))

    out = a.out or f"bangun_{a.bangun}.png"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out)
    print(f"tersimpan: {out}  ({os.path.getsize(out)//1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
