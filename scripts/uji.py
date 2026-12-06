#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uji.py — pengujian otomatis skill gambar2d3d.

Menguji: (1) matriks transformasi 2D/3D, (2) trigonometri & metrik bangun,
(3) kamera + proyeksi, (4) konsistensi winding/culling/painter, (5) volume
bangun ruang vs rumus analitik, (6) asap render semua bentuk & proyeksi.

Jalankan:  python3 uji.py [--cepat] [--keluar DIR]
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G  # noqa: E402

HASIL = []
DAFTAR = []          # diisi oleh dekorator @uji, urut sesuai deklarasi


class Lewati(Exception):
    """Dilewat karena kondisi lingkungan tidak tersedia (bukan kegagalan)."""


def lewati(alasan: str):
    """Panggil di dalam tes untuk menandainya SKIP/LEWAT."""
    raise Lewati(alasan)


def uji(nama):
    """Dekorator: daftarkan fungsi tes bernama `nama`."""
    def wrap(fn):
        def jalan():
            try:
                fn()
                HASIL.append((nama, True, ""))
                print(f"  PASS  {nama}")
            except Lewati as e:
                HASIL.append((nama, "LEWAT", str(e)))
                print(f"  SKIP  {nama}  -> {e}")
            except Exception as e:  # noqa: BLE001
                msg = f"{type(e).__name__}: {e}"
                HASIL.append((nama, False, msg))
                print(f"  FAIL  {nama}  ->  {msg}")
                if os.environ.get("UJI_VERBOSE"):
                    traceback.print_exc()
        jalan.__nama_uji__ = nama
        DAFTAR.append(jalan)
        return jalan
    return wrap


def dekat(a, b, tol=1e-9):
    if not np.allclose(a, b, atol=tol, rtol=0):
        raise AssertionError(f"{np.asarray(a)} != {np.asarray(b)} (tol {tol})")


# ------------------------------------------------------------------ 2D

@uji("2D: rotasi 90° memetakan (1,0) ke (0,1)")
def _():
    dekat(G.aplikasi2d(G.m_rotasi(90), [[1, 0]]), [[0, 1]], 1e-12)


@uji("2D: matriks rotasi ortogonal (RᵀR = I, det = +1)")
def _():
    R = G.m_rotasi(37)[:2, :2]
    dekat(R.T @ R, np.eye(2), 1e-12)
    dekat(np.linalg.det(R), 1.0, 1e-12)


@uji("2D: rotasi searah jarum jam = negatif (matriks R(-θ))")
def _():
    dekat(G.m_rotasi(-45), G.m_rotasi(45).T, 1e-12)


@uji("2D: rotasi berpusat (a,b) mempertahankan titik pusat")
def _():
    p = np.array([[3.0, -2.0]])
    dekat(G.aplikasi2d(G.m_rotasi(73, 3, -2), p), p, 1e-10)


@uji("2D: translasi mempertahankan jarak (isometri)")
def _():
    a, b = np.array([1.0, 2.0]), np.array([5.0, -3.0])
    M = G.m_translasi(-7, 4)
    dekat(G.jarak(G.aplikasi2d(M, [a])[0], G.aplikasi2d(M, [b])[0]),
          G.jarak(a, b), 1e-12)


@uji("2D: dilatasi faktor s memperbesar jarak s× dan luas s²×")
def _():
    segi = G.persegi(4)["pts"]
    s = 2.5
    bentar = G.aplikasi2d(G.m_dilatasi(s), segi)
    dekat(G.jarak(bentar[0], bentar[1]), 4*s, 1e-12)
    dekat(G.luas(bentar), 16*s*s, 1e-10)
    dekat(G.luas(G.aplikasi2d(G.m_dilatasi(2, 3), segi)), 16*6, 1e-10)


@uji("2D: refleksi involutif (M² = I) dan det = -1")
def _():
    for j in ("x", "y", "y=x", "y=-x"):
        M = G.m_refleksi(j)
        dekat(M @ M, np.eye(3), 1e-12)
        dekat(np.linalg.det(M), -1.0, 1e-12)


@uji("2D: komposisi A lalu B = B·A (urutan perkalian benar)")
def _():
    pts = np.array([[2.0, 1.0], [-1.0, 3.0]])
    A, B = G.m_rotasi(30), G.m_translasi(4, -2)
    dekat(G.aplikasi2d(B, G.aplikasi2d(A, pts)),
          G.aplikasi2d(B @ A, pts), 1e-12)


@uji("2D: rotasi memakai identitas trigonometri cos²+sin² = 1 (panjang sisi tetap)")
def _():
    tri = G.segitiga(5, 6, 7)["pts"]
    for t in (0, 17, 45, 90, 200, 359):
        p = G.aplikasi2d(G.m_rotasi(t, 1, 1), tri)
        dekat(G.keliling(p), G.keliling(tri), 1e-10)


@uji("2D: luas shoelace = rumus analitik (persegi, segitiga siku, trapesium, lingkaran)")
def _():
    dekat(G.luas(G.persegi(5)["pts"]), 25, 1e-12)
    dekat(G.luas(G.segitiga(3, 4, 5)["pts"]), 6, 1e-12)      # ½·3·4
    dekat(G.luas(G.trapesium(8, 4, 3)["pts"]), 18, 1e-12)    # ½(8+4)·3
    dekat(G.luas(G.belah_ketupat(6, 8)["pts"]), 24, 1e-12)   # ½·6·8
    dekat(G.luas(G.lingkaran(5, 512)["pts"]), np.pi*25, 1e-2)


@uji("2D: keliling poligon beraturan = n·2R·sin(π/n)")
def _():
    n, R = 6, 4.0
    dekat(G.keliling(G.poligon(n, R)["pts"]), n*2*R*np.sin(np.pi/n), 1e-10)


@uji("2D: segitiga melanggar ketentuan ditolak")
def _():
    try:
        G.segitiga(1, 2, 10)
    except ValueError:
        return
    raise AssertionError("segitiga(1,2,10) seharusnya ValueError")


@uji("2D: semua pembangun bangun datar menghasilkan poligon valid")
def _():
    for n, fn in G.BANGUN_2D.items():
        b = fn()
        p = b["pts"]
        assert len(p) >= 3, f"{n}: kurang dari 3 titik"
        assert np.all(np.isfinite(p)), f"{n}: ada NaN/inf"
        assert G.luas(p) > 0, f"{n}: luas 0"
        assert np.isfinite(G.keliling(p)), f"{n}: keliling bukan bilangan"


# ------------------------------------------------------------------ 3D

@uji("3D: rotasi_z 90° memetakan (1,0,0) ke (0,1,0)")
def _():
    p = G.aplikasi4(G.m_rotasi_z(90), [[1, 0, 0]])[0]
    dekat(p, [0, 1, 0], 1e-12)


@uji("3D: matriks rotasi 3D ortogonal, det = +1")
def _():
    for M in (G.m_rotasi_x(31), G.m_rotasi_y(-58), G.m_rotasi_z(120)):
        R = M[:3, :3]
        dekat(R.T @ R, np.eye(3), 1e-12)
        dekat(np.linalg.det(R), 1.0, 1e-12)


@uji("3D: rotasi 3D TIDAK komutatif (urutan penting)")
def _():
    Rx, Rz = G.m_rotasi_x(30), G.m_rotasi_z(45)
    assert np.abs(Rx @ Rz - Rz @ Rx).max() > 1e-3, "seharusnya berbeda"


@uji("3D: rotasi_euler = Rz lalu Ry lalu Rx (urutan kiri-ke-kanan)")
def _():
    p = np.array([[1.0, 2.0, 3.0]])
    gabung = G.gabung3d(G.m_rotasi_z(20), G.m_rotasi_y(35), G.m_rotasi_x(15))
    dekat(G.aplikasi4(gabung, p)[0], G.aplikasi4(G.rotasi_euler(15, 35, 20), p)[0],
          1e-12)


@uji("3D: dilatasi s memperbesar jarak s× dan volume s³×")
def _():
    k = G.kubus(2)
    bentar = G.aplikasi4(G.m_skala(3), k["verts"])[0]
    dekat(G.volume_solid({"verts": bentar, "faces": k["faces"]}), 8*27, 1e-8)


@uji("3D: translasi + rotasi komposisi konsisten dengan penerapan berurutan")
def _():
    p = np.array([[1.0, -2.0, 3.0]])
    A = G.m_translasi3(5, 1, -2)
    B = G.rotasi_euler(10, 20, 30)
    dekat(G.aplikasi4(B, G.aplikasi4(A, p)[0])[0],
          G.aplikasi4(B @ A, p)[0], 1e-12)


@uji("3D: semua pembangun bangun ruang valid (winding luar, ada isinya)")
def _():
    # Bangun BERONGGA (cangkir/gelas): wajah dalam normalnya menghadap ke
    # pusat vertex, jadi heuristik "menjauhi pusat" tidak berlaku -- divalidasi
    # khusus di tes "cangkir & gelas berongga" (watertight + volume).
    rongga = {"cangkir", "gelas"}
    for n, fn in G.BANGUN_3D.items():
        s = fn()
        V, F = s["verts"], s["faces"]
        assert np.all(np.isfinite(V)), f"{n}: NaN pada verteks"
        pusat = V.mean(axis=0)
        for i, f in enumerate(F):
            assert len(f) >= 3, f"{n}: wajah {i} < 3 titik"
            if n not in rongga:
                assert G.normal_face(V, f) @ (V[list(f)].mean(axis=0) - pusat) > 0, \
                    f"{n}: wajah {i} menghadap ke dalam"
        vol = G.volume_solid(s)
        assert vol > 0, f"{n}: volume {vol} <= 0"


@uji("3D: cangkir & gelas berongga valid (watertight, volume analitik, isi)")
def _():
    # volume analitik: frustum luar - frustum rongga (toleransi poligon 64 sisi)
    r_a, r_b, t, tebal = 2.6, 2.1, 5.0, 0.28

    def frust(h, R, r):
        return np.pi*h/3*(R*R + R*r + r*r)

    # rongga berdiri di z = tebal (ada dasar), alasnya r_luar(tebal) - tebal
    r_alas_rongga = r_b + (r_a - r_b)*(tebal/t) - tebal
    harap = frust(t, r_b, r_a) - frust(t - tebal, r_a - tebal, r_alas_rongga)

    for nama, s in (("gelas", G.gelas(isi=0)),
                    ("cangkir", G.cangkir(isi=0, pegangan=False))):
        V, F = s["verts"], s["faces"]
        assert np.all(np.isfinite(V)), f"{nama}: NaN pada verteks"
        # tertutup + winding konsisten: tiap tepi berarah muncul tepat sekali
        # dan arah berlawanannya juga muncul tepat sekali
        arah = {}
        for f in F:
            for k in range(len(f)):
                e = (f[k], f[(k + 1) % len(f)])
                arah[e] = arah.get(e, 0) + 1
        for (a, b), c in arah.items():
            assert c == 1, f"{nama}: tepi ({a},{b}) muncul {c}x"
            assert arah.get((b, a), 0) == 1, \
                f"{nama}: tepi ({a},{b}) tanpa pasangan arah berlawanan"
        v = G.volume_solid(s)
        rel = abs(v - harap)/harap
        assert rel < 5e-3, f"{nama}: V={v:.4f} vs {harap:.4f} (rel {rel:.4%})"
        # warna per wajah sejajar daftar wajah
        w = s.get("warna_wajah")
        assert w and len(w) == len(F), f"{nama}: warna_wajah tidak sejajar"
    # isi > 0: volume bertambah & permukaan cairan berwarna kopi
    s0, s1 = G.cangkir(isi=0), G.cangkir(isi=0.6)
    assert G.volume_solid(s1) > G.volume_solid(s0) + 1.0, "isi tidak menambah volume"
    n_isi = sum(1 for c in s1["warna_wajah"] if tuple(c) == (146, 88, 46))
    # permukaan cairan = kipas segitiga sebanyak `segmen` (default 128)
    assert n_isi == 128, f"permukaan isi: {n_isi} wajah (harap 128)"
    # konsistensi: segmen eksplisit ikut mengubah jumlah wajah permukaan isi
    s2 = G.cangkir(isi=0.6, segmen=64)
    n2 = sum(1 for c in s2["warna_wajah"] if tuple(c) == (146, 88, 46))
    assert n2 == 64, f"permukaan isi segmen=64: {n2} wajah"
    # pegangan menambah volume & menyediakan tepi bisu (tertanam di dinding)
    sh = G.cangkir()
    assert G.volume_solid(sh) > G.volume_solid(s0) + 0.5, "pegangan tidak ada"
    assert sh.get("tepian_bisus"), "tepian_bisus tidak diisi"


@uji("3D: volume vs rumus analitik (kubus, balok, limas, prisma, kerucut, tabung, bola)")
def _():
    cek = [
        (G.kubus(4), 64, 1e-9),
        (G.balok(6, 4, 5), 120, 1e-9),
        (G.limas(4, 6, 9), 0.25*4*36/np.tan(np.pi/4)*9/3, 1e-9),
        (G.prisma(3, 6, 10), 0.25*3*36/np.tan(np.pi/3)*10, 1e-9),
        (G.kerucut(3, 6, 96), np.pi*9*6/3, 2e-3),
        (G.tabung(3, 6, 96), np.pi*9*6, 2e-3),
        (G.bola(4, 64, 96), 4/3*np.pi*64, 1e-2),
    ]
    for s, harapan, tol in cek:
        v = G.volume_solid(s)
        rel = abs(v - harapan) / harapan
        assert rel <= tol, (f"{s['nama']}: V={v:.4f} vs {harapan:.4f} "
                            f"(rel {rel:.4%} > {tol:.4%})")


@uji("3D: look_at memusatkan kamera di origin & arah pandang -Z")
def _():
    eye = np.array([10.0, -6.0, 8.0])
    target = np.array([1.0, 2.0, 3.0])
    V = G.look_at(eye, target)
    d = float(np.linalg.norm(eye - target))
    dekat(G.aplikasi4(V, [eye])[0], [0, 0, 0], 1e-10)       # kamera = origin
    dekat(G.aplikasi4(V, [target])[0], [0, 0, -d], 1e-10)   # target di depan (-Z)
    # vektor kamera -> target berimpit dengan sumbu pandang -Z kamera
    f = (target - eye) / d
    zc = G.aplikasi4(V, [eye + f])[0] - G.aplikasi4(V, [eye])[0]
    dekat(zc / np.linalg.norm(zc), [0, 0, -1], 1e-10)


@uji("3D: proyeksi ortografik = rumus Wikipedia (bx = sx·ax + cx)")
def _():
    lebar = 8.0
    P = G.proyeksi_ortografik(lebar=lebar, tinggi=lebar)
    ndc = G.aplikasi4(P, [[1.0, 2.0, 3.0]])[0]
    dekat(ndc[0, 0], 2*1.0/lebar, 1e-12)     # sx = 2/lebar, cx = 0
    dekat(ndc[0, 1], 2*2.0/lebar, 1e-12)


@uji("3D: proyeksi perspektif memakai pembagian koordinat homogen (x/z, y/z)")
def _():
    fov = 60.0
    f = 1/np.tan(np.deg2rad(fov)/2)
    P = G.proyeksi_perspektif(fov=fov, near=0.1, far=100)
    # titik di ruang kamera (x, y, -d) -> ndc = (f·x/d, f·y/d)
    for d in (5.0, 10.0, 20.0):
        ndc = G.aplikasi4(P, [[1.5, -0.75, -d]])[0]
        dekat(ndc[0, 0], f*1.5/d, 1e-9)
        dekat(ndc[0, 1], f*(-0.75)/d, 1e-9)


@uji("3D: benda lebih jauh tampak lebih kecil (skala ∝ 1/jarak)")
def _():
    fov = 50.0
    P = G.proyeksi_perspektif(fov=fov, near=0.1, far=1000)
    a = G.aplikasi4(P, [[2.0, 0, -5]])[0][0, 0]
    b = G.aplikasi4(P, [[2.0, 0, -20]])[0][0, 0]
    assert b < a and abs(a/b - 4.0) < 1e-9, f"{a} vs {b}"


@uji("3D: sudut pandang kamera berkaitan dengan fov (α = 2·arctan(1/e_z))")
def _():
    fov = 60.0
    e_z = 1/np.tan(np.deg2rad(fov)/2)
    dekat(np.degrees(2*np.arctan(1/e_z)), fov, 1e-9)


@uji("3D: fov memengaruhi jarak kamera perspektif (telefoto vs kuat)")
def _():
    # auto-fit membatalkan skala proyeksi murni, jadi fov dijadikan pendorong
    # jarak: fov sempit -> kamera jauh (datar), fov lebar -> kamera dekat
    s = G.kubus(4)
    pusat = s["verts"].mean(axis=0)
    R = G.jarak_bounding(s["verts"])

    def jarak(fov):
        eye, _, _, _ = G.buat_kamera(s, proyeksi="perspektif", fov=fov)
        return float(np.linalg.norm(eye - pusat))

    j35, j50, j65 = jarak(35), jarak(50), jarak(65)
    assert j35 > j50 > j65, f"urutan jarak salah: {j35}, {j50}, {j65}"
    dekat(j50, 3.2*R, 1e-9)            # acuan fov 50 = jarak lama 3,2 R
    dekat(j35/j50, np.tan(np.deg2rad(50)/2)/np.tan(np.deg2rad(35)/2), 1e-9)
    # hasil render benar-benar berbeda (bukan cuma metadata)
    import render3d as R3
    a = np.asarray(R3.render(s, proyeksi="perspektif", fov=35,
                             lebar=320, tinggi=240, sumbu=False))
    b = np.asarray(R3.render(s, proyeksi="perspektif", fov=65,
                             lebar=320, tinggi=240, sumbu=False))
    assert np.abs(a.astype(int) - b.astype(int)).max() > 10, \
        "render fov 35 vs 65 identik"


@uji("3D: proyeksi isometrik memakai yaw 45° & pitch arctan(1/√2)")
def _():
    yaw, pitch, jenis = G.PROYEKSI["isometrik"]
    dekat(yaw, 45.0, 1e-12)
    dekat(pitch, np.degrees(np.arctan(1/np.sqrt(2))), 1e-9)
    assert jenis == "ortografik"


@uji("3D: sumbu isometrik sama pendeknya (koreksi foreshortening)")
def _():
    # pada isometrik, panjang terproyeksi sumbu x, y, z harus sama
    s = G.kubus(2)
    st = G.siapkan(s, proyeksi="isometrik", lebar=600, tinggi=600)
    L = st["layar"]
    c = st["verts_cam"].mean(axis=0)
    # panjang vektor sumbu dunia setelah diproyeksikan (pakai NDC)
    uji_pts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    ndc = G.proyeksi_ke_ndc(uji_pts, np.eye(4), st["view"], st["proj"])[0]
    d = np.linalg.norm(ndc[1:] - ndc[0], axis=1)
    assert d.max() - d.min() < 1e-6, f"panjang sumbu berbeda: {d}"
    assert np.allclose(d, d[0], rtol=1e-6)


@uji("3D: pipeline tanpa NaN dan semua wajah lolos culling menghadap kamera")
def _():
    for n, fn in G.BANGUN_3D.items():
        s = fn()                            # dibangun sekali (bola = berat)
        nomor = {tuple(f): i for i, f in enumerate(s["faces"])}
        for proj in ("isometrik", "perspektif", "depan", "atas", "dimetri"):
            st = G.siapkan(s, proyeksi=proj, lebar=400, tinggi=300)
            assert np.all(np.isfinite(st["layar"])), f"{n}/{proj}: NaN di layar"
            assert np.all(np.isfinite(st["ndc"])), f"{n}/{proj}: NaN di NDC"
            assert len(st["faces"]) > 0, f"{n}/{proj}: tidak ada wajah terlihat"
            tanda = G.tanda_wajah(st["ndc"], s["faces"])
            for f in st["faces"]:
                assert tanda[nomor[tuple(f["idx"])]] > 0, \
                    f"{n}/{proj}: wajah terculled tapi dipakai"


@uji("3D: back-face culling kubus = 3 wajah terlihat, 9 tepi terlihat, 3 tersembunyi")
def _():
    s = G.kubus(4)
    st = G.siapkan(s, proyeksi="isometrik", lebar=400, tinggi=400)
    assert len(st["faces"]) == 3, f"terlihat {len(st['faces'])} wajah (harus 3)"
    e = G.tepi_tersembunyi(s, st["ndc"])
    terlihat = sum(1 for v in e.values() if v)
    assert terlihat == 9 and len(e) - terlihat == 3, \
        f"terlihat {terlihat}, tersembunyi {len(e)-terlihat}"


@uji("3D: painter's algorithm mengurutkan wajah jauh -> dekat")
def _():
    st = G.siapkan(G.balok(6, 4, 10), proyeksi="perspektif",
                   yaw=25, pitch=15, lebar=400, tinggi=300)
    ked = [f["kedalaman"] for f in st["faces"]]
    assert all(ked[i] >= ked[i+1] - 1e-12 for i in range(len(ked)-1)), ked


@uji("3D: titik tambahan (sumbu) terpetakan konsisten dengan gambar utama")
def _():
    s = G.kubus(4)
    st = G.siapkan(s, proyeksi="isometrik", lebar=800, tinggi=600)
    p = G.proyeksi_poin(s["verts"], st["model"], st["view"], st["proj"],
                        st["pusat_ndc"], st["skala"], 800, 600)
    dekat(p, st["layar"], 1e-9)


@uji("3D: rotasi objek mengubah wajah yang terlihat (bukan gambar statis)")
def _():
    s = G.kubus(4)
    a = G.siapkan(s, proyeksi="depan", lebar=300, tinggi=300)
    st = G.siapkan(s, model=G.rotasi_euler(0, 0, 30), proyeksi="depan",
                   lebar=300, tinggi=300)
    assert np.abs(a["layar"] - st["layar"]).max() > 1e-6, "rotasi tidak berefek"


# ------------------------------------------------------------------ render

@uji("render: semua bangun 3D tergambar (shaded & wireframe, semua proyeksi)")
def _():
    import render3d as R3
    d = tempfile.mkdtemp(prefix="uji3d_")
    for n in G.BANGUN_3D:
        for mode in ("shaded", "wireframe"):
            img = R3.render(G.BANGUN_3D[n](), mode=mode, proyeksi="isometrik",
                            lebar=480, tinggi=360, sumbu=True)
            assert img.size == (480, 360), f"{n}/{mode}: ukuran {img.size}"
            arr = np.asarray(img)
            # ada variasi warna (bukan kanvas kosong)
            assert arr.std() > 5, f"{n}/{mode}: gambar kosong (std {arr.std():.2f})"
            img.save(os.path.join(d, f"{n}_{mode}.png"))
    for proj in G.PROYEKSI:
        img = R3.render(G.kubus(), proyeksi=proj, lebar=400, tinggi=300,
                        sumbu=False, bayangan=False)
        assert np.asarray(img).std() > 5, f"proyeksi {proj}: gambar kosong"
    # transformasi objek
    for kw in ({"rotasi": (30, 0, 25)}, {"dilatasi": (1.6, 1.6, 1.6)},
               {"posisi": (2, -1, 3)}):
        img = R3.render(G.balok(), lebar=400, tinggi=300, **kw)
        assert np.asarray(img).std() > 5, f"{kw}: gambar kosong"


@uji("render: semua bangun datar & semua demo transformasi tergambar")
def _():
    import render2d as R2
    d = tempfile.mkdtemp(prefix="uji2d_")
    for n in G.BANGUN_2D:
        b = G.BANGUN_2D[n]()
        img = R2.render_satu(b, lebar=480, tinggi=360)
        assert img.size == (480, 360), f"{n}: ukuran {img.size}"
        assert np.asarray(img).std() > 5, f"{n}: gambar kosong"
        img.save(os.path.join(d, f"{n}.png"))
    for demo in R2.DEMO:
        b = G.BANGUN_2D["jajar_genjang"]()
        img = R2.render_demo(demo, b, lebar=480, tinggi=360)
        assert np.asarray(img).std() > 5, f"demo {demo}: gambar kosong"
        img.save(os.path.join(d, f"demo_{demo}.png"))


@uji("render: CLI render3d & render2d berjalan tanpa galat")
def _():
    import subprocess
    sk = os.path.dirname(os.path.abspath(__file__))
    d = tempfile.mkdtemp(prefix="ujiCLI_")
    perintah = [
        [sys.executable, os.path.join(sk, "render3d.py"), "kubus", "--set", "s=4",
         "--out", os.path.join(d, "k.png"), "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "render3d.py"), "bola", "--mode", "keduanya",
         "--out", os.path.join(d, "b.png"), "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "render3d.py"), "gelas",
         "--set", "isi=0.5", "--out", os.path.join(d, "gl.png"),
         "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "render3d.py"), "cangkir",
         "--set", "pegangan=0", "--set", "isi=0",
         "--out", os.path.join(d, "ck.png"), "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "render3d.py"), "--daftar"],
        [sys.executable, os.path.join(sk, "render2d.py"), "--bangun", "trapesium",
         "--out", os.path.join(d, "t.png"), "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "render2d.py"), "--demo", "rotasi",
         "--bangun", "persegi", "--sudut", "45", "--out", os.path.join(d, "r.png")],
        [sys.executable, os.path.join(sk, "render2d.py"), "--daftar"],
    ]
    for cmd in perintah:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, f"{cmd[-3:]} -> rc={r.returncode}\n{r.stderr[-800:]}"
        if "--out" in cmd:
            p = cmd[cmd.index("--out") + 1]
            assert os.path.getsize(p) > 5_000, f"{p} terlalu kecil"


@uji("LaTeX: semua rumus bangun (rumus_tex) ter-render KaTeX")
def _():
    import latex as Lx
    if not Lx.tersedia():
        lewati("KaTeX/Chrome tidak tersedia (keterangan rumus jatuh ke teks biasa)")
    texs = []
    for kumpulan in (G.BANGUN_2D, G.BANGUN_3D):
        for n in kumpulan:
            info = kumpulan[n]()["info"]
            for kunci in ("rumus_tex", "catatan_tex"):
                if info.get(kunci):
                    texs.append((f"{n}/{kunci}", info[kunci]))
    assert len(texs) >= 20, f"hanya {len(texs)} rumus_tex"
    ims = Lx.gambar_banyak([t for _, t in texs], ukuran=18)
    gagal = [n for (n, _), im in zip(texs, ims) if im is None]
    assert not gagal, f"gagal render: {gagal}"


@uji("LaTeX: rumus rusak mengembalikan None (fallback teks aman)")
def _():
    import latex as Lx
    if not Lx.tersedia():
        lewati("KaTeX/Chrome tidak tersedia (fallback teks tidak teruji di sini)")
    assert Lx.gambar(r"\frac{1}") is None
    assert Lx.gambar(r"\text{bukan rumus } x^2") is not None


@uji("grafik: kuadrat tergambar, akar x²-4 = ±2 tepat")
def _():
    import grafik as Gf
    f, tex, _ = Gf.parsing("x^2 - 4")
    assert tex == "x^{2} - 4", tex
    xs, ys = Gf._sampel(f, -6, 6)
    akar = Gf._akar(f, xs, ys)
    assert len(akar) == 2, akar
    dekat(sorted(akar), [-2, 2], 1e-3)
    img = Gf.render_grafik(["x^2 - 4"], -6, 6, judul="Kuadrat",
                           lebar=480, tinggi=360)
    assert img.size == (480, 360)
    assert np.asarray(img).std() > 5, "grafik kosong"


@uji("grafik: diskontinuitas (tan, 1/x) dipotong tanpa galat")
def _():
    import grafik as Gf
    for ekspresi in ("tan(x)", "1/x"):
        f, _, _ = Gf.parsing(ekspresi)
        xs, ys = Gf._sampel(f, -10, 10)
        seg = Gf._potong(xs, ys, *Gf.rentang_y([ys]))
        assert 1 < len(seg) < len(xs), f"{ekspresi}: {len(seg)} segmen"
        img = Gf.render_grafik([ekspresi], -10, 10, lebar=480, tinggi=360)
        assert np.asarray(img).std() > 5, f"{ekspresi}: gambar kosong"
    # asimptot BUKAN akar: tan hanya punya akar 0 pada (-2, 2); 1/x nol
    ft, _, _ = Gf.parsing("tan(x)")
    xt, yt = Gf._sampel(ft, -2, 2)
    at = Gf._akar(ft, xt, yt)
    assert len(at) == 1 and abs(at[0]) < 1e-6, f"tan: {at}"
    fi, _, _ = Gf.parsing("1/x")
    xi, yi = Gf._sampel(fi, -6, 6)
    assert Gf._akar(fi, xi, yi) == [], "1/x seharusnya tanpa akar"


@uji("grafik: notasi 2x, pecahan, dan judul LaTeX diterima")
def _():
    import grafik as Gf
    f, _, _ = Gf.parsing("2x + 1")
    dekat(f(3.0), 7.0, 1e-12)
    img = Gf.render_grafik(["1/x"], -5, 5, judul_tex=r"\frac{1}{x}",
                           lebar=480, tinggi=360, titik=[(1, 1)])
    assert np.asarray(img).std() > 5


@uji("render: CLI grafik.py & latex.py berjalan tanpa galat")
def _():
    import subprocess
    sk = os.path.dirname(os.path.abspath(__file__))
    d = tempfile.mkdtemp(prefix="ujiGrafik_")
    perintah = [
        [sys.executable, os.path.join(sk, "grafik.py"), "--f", "x^2",
         "--x", "-5,5", "--out", os.path.join(d, "g.png"),
         "--resolusi", "400x300"],
        [sys.executable, os.path.join(sk, "grafik.py"), "--f", "sin(x)",
         "--f", "cos(x)", "--x", "-7,7", "--out", os.path.join(d, "g2.png")],
        [sys.executable, os.path.join(sk, "latex.py"), r"x^2+y^2=r^2",
         "--out", os.path.join(d, "t.png")],
    ]
    for cmd in perintah:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, f"{cmd[-3:]} -> rc={r.returncode}\n{r.stderr[-800:]}"
        p = cmd[cmd.index("--out") + 1]
        assert os.path.getsize(p) > 3_000, f"{p} terlalu kecil"


def _bola_mask(lum):
    """Mask 'bola' dari citra: latar (>=239) di-flood dari tepi gambar,
    lalu ambil komponen terbesar (membuang teks judul/tag).  -> ndarray bool"""
    bg = lum >= 239
    H, W = bg.shape
    seen = np.zeros_like(bg, bool)
    st = [(y, x) for x in range(W) for y in (0, H - 1) if bg[y, x]]
    st += [(y, x) for y in range(H) for x in (0, W - 1) if bg[y, x]]
    for p in st:
        seen[p] = True
    while st:
        y, x = st.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and bg[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                st.append((ny, nx))
    mask = ~seen
    lab = np.zeros((H, W), np.int32)
    cur, best = 0, (0, 0)
    for y0 in range(H):
        for x0 in range(W):
            if mask[y0, x0] and lab[y0, x0] == 0:
                cur += 1
                n = 0
                q = [(y0, x0)]
                lab[y0, x0] = cur
                while q:
                    y, x = q.pop()
                    n += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if (0 <= ny < H and 0 <= nx < W and mask[ny, nx]
                                and lab[ny, nx] == 0):
                            lab[ny, nx] = cur
                            q.append((ny, nx))
                if n > best[1]:
                    best = (cur, n)
    return lab == best[0]


@uji("bola sepak: pola truncated icosahedron (12 pentagon + 20 heksagon)")
def _():
    s = G.pola_bola_sepak(4.0)
    n5 = sum(1 for f in s["faces"] if len(f) == 5)
    n6 = sum(1 for f in s["faces"] if len(f) == 6)
    assert (n5, n6) == (12, 20), f"panel {n5}/{n6}"
    E = set()
    for f in s["faces"]:
        for i in range(len(f)):
            E.add(tuple(sorted((f[i], f[(i + 1) % len(f)]))))
    V, F = len(s["verts"]), len(s["faces"])
    assert (V, len(E), F) == (60, 90, 32), (V, len(E), F)
    assert V - len(E) + F == 2, "euler tidak 2"
    P = s["verts"]
    for f in s["faces"]:              # semua wajah datar (planar)
        pts = P[f]
        nr = G.normal_face(pts, list(range(len(pts))))
        assert np.abs((pts - pts.mean(0)) @ nr).max() < 1e-9, "wajah tidak datar"
    # volume & luas == rumus analitik truncated icosahedron
    V0, tri = G._ikosahedron(4.0)
    a = np.linalg.norm(V0[tri[0][1]] - V0[tri[0][0]]) / 3
    vol = (125 + 43 * np.sqrt(5)) / 4 * a**3
    luas = (3 * np.sqrt(25 + 10 * np.sqrt(5)) + 30 * np.sqrt(3)) * a**2
    dekat(G.volume_solid(s), vol, 1e-9 * vol)
    L = 0.0
    for f in s["faces"]:
        pts = P[f]
        nrm = np.zeros(3)
        for i in range(len(pts)):
            nrm += np.cross(pts[i], pts[(i + 1) % len(pts)])
        L += np.linalg.norm(nrm) / 2
    dekat(L, luas, 1e-9 * luas)


@uji("bola sepak: semua titik pada permukaan bola, tertutup rapat, jahitan tipis")
def _():
    import collections
    s = G.bola_sepak(celah=0.045)
    V = np.asarray(s["verts"])
    rad = np.linalg.norm(V, axis=1)
    assert np.abs(rad - 4.0).max() < 1e-9, "titik tidak pada permukaan bola"
    assert all(len(f) == 3 for f in s["faces"]), "wajah bukan segitiga"
    nb = sum(1 for w in s["warna_wajah"] if tuple(w) == (26, 26, 30))
    assert (nb, len(s["faces"]) - nb) == (12 * 5 * 256, 20 * 6 * 256), \
        (nb, len(s["faces"]))      # subdiv=4 -> 16 segmen, 256 segitiga/sisi
    # tertutup rapat (watertight): tiap tepi dimiliki tepat 2 wajah
    E = collections.Counter()
    for f in s["faces"]:
        for i in range(3):
            E[tuple(sorted((f[i], f[(i + 1) % 3])))] += 1
    assert set(E.values()) == {2}, "permukaan tidak tertutup"
    # jahitan: 90 tepi pola x 16 segmen
    assert len(s["tepi_jahit"]) == 90 * 16, len(s["tepi_jahit"])
    assert 0 < s["lebar_jahit"] < 0.05, s["lebar_jahit"]
    s0 = G.bola_sepak(celah=0)
    assert not s0["tepi_jahit"], "celah=0 seharusnya tanpa garis jahitan"

@uji("bola sepak: panel hitam & putih tergambar, siluet bulat & cahaya benar")
def _():
    import render3d as R3
    s = G.bola_sepak(celah=0.045)
    assert len(s["warna_wajah"]) == len(s["faces"])
    img = R3.render(s, proyeksi="isometrik", lebar=600, tinggi=600)
    a = np.asarray(img.convert("RGB")).astype(int)
    lum = a.mean(axis=2)
    # panel putih memang mirip latar terang, jadi jangan pakai ambang
    # siluet ketat; pakai jumlah "pulau" panel hitam sebagai pola.
    # (ambient 0,40: panel hitam terukur ~35k px < 70 — ambang 30k)
    assert (lum < 70).sum() > 30_000, "panel hitam hilang"
    # panel putih yang ternaungi (195..236) = lebih gelap dari latar
    # (latar gradien 240..253), jadi bebas dari salah hitung latar
    assert ((lum > 195) & (lum < 236)).sum() > 5_000, "panel putih hilang"
    # pola: pada panel rapat, tiap pentagon hitam = pulau terpisah
    img0 = R3.render(G.bola_sepak(celah=0), proyeksi="isometrik",
                     lebar=600, tinggi=600)
    l0 = np.asarray(img0.convert("RGB")).astype(int).mean(axis=2)
    # 42: panel hitam maks ~35, garis tepi ~49 (jangan sampai menyatu)
    mask = l0 < 42
    H0, W0 = mask.shape
    seen = np.zeros_like(mask, bool)
    pulau = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        st = [(y, x)]; seen[y, x] = True; area = 0
        while st:
            cy, cx = st.pop(); area += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if (0 <= ny < H0 and 0 <= nx < W0 and mask[ny, nx]
                        and not seen[ny, nx]):
                    seen[ny, nx] = True; st.append((ny, nx))
        if area > 400:
            pulau.append(area)
    assert 4 <= len(pulau) <= 9, f"pulau panel hitam: {len(pulau)}"
    img2 = R3.render(s, proyeksi="isometrik", lebar=600, tinggi=600,
                     cahaya=[0.7, 0.3, 0.5])
    selisih = np.abs(a - np.asarray(img2.convert("RGB")).astype(int)).mean()
    assert selisih > 1.0, "arah cahaya tak berpengaruh"

    # ---- siluet BULAT SEMPURNA (tanpa kotak keterangan/sumbu/bayangan)
    s2 = dict(s); s2["info"] = {}
    b = R3.render(s2, proyeksi="isometrik", lebar=600, tinggi=600,
                  sumbu=False, bayangan=False)
    lb = np.asarray(b.convert("RGB")).astype(int).mean(axis=2)
    bola = _bola_mask(lb)
    ys, xs = np.nonzero(bola)
    cy, cx = ys.mean(), xs.mean()
    Rf = np.sqrt(bola.sum() / np.pi)
    # pasangan lingkaran: lebar-tinggi bbox ~ sama
    assert abs((ys.max() - ys.min()) - (xs.max() - xs.min())) <= 3, \
        "bbox siluet tidak persegi"
    out = ~bola
    E = np.zeros_like(bola)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        E |= bola & np.roll(out, (dy, dx), (0, 1))
    ey, ex = np.nonzero(E)
    dev = np.abs(np.hypot(ey - cy, ex - cx) - Rf)
    # panel datar lama menyimpang ~3-6 px; bola halus < 1,5 px
    assert np.percentile(dev, 99) < 2.0 and dev.max() < 3.0, \
        f"siluet tidak bulat: p99={np.percentile(dev, 99):.2f} max={dev.max():.2f}"

@uji("bola sepak: CLI --set celah & --cahaya berjalan")
def _():
    import subprocess
    sk = os.path.dirname(os.path.abspath(__file__))
    d = tempfile.mkdtemp(prefix="ujiBola_")
    perintah = [
        [sys.executable, os.path.join(sk, "render3d.py"), "bola_sepak",
         "--out", os.path.join(d, "a.png"), "--resolusi", "400x400"],
        [sys.executable, os.path.join(sk, "render3d.py"), "bola_sepak",
         "--set", "celah=0", "--mode", "keduanya",
         "--out", os.path.join(d, "b.png"), "--resolusi", "400x400"],
        [sys.executable, os.path.join(sk, "render3d.py"), "bola_sepak",
         "--cahaya", "-0.2,0.9,0.3", "--no-bayangan",
         "--out", os.path.join(d, "c.png"), "--resolusi", "400x400"],
        [sys.executable, os.path.join(sk, "render3d.py"), "--daftar"],
    ]
    for cmd in perintah:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, f"{cmd[-3:]} -> rc={r.returncode}\n{r.stderr[-600:]}"
        if "--out" in cmd:
            p = cmd[cmd.index("--out") + 1]
            assert os.path.getsize(p) > 8_000, f"{p} terlalu kecil"
    r = subprocess.run(perintah[-1], capture_output=True, text=True, timeout=60)
    assert "bola_sepak" in r.stdout, "bola_sepak tidak muncul di --daftar"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cepat", action="store_true",
                    help="lewati uji render yang berat")
    ap.add_argument("--keluar", default=None, help="salinan ringkasan ke file ini")
    a = ap.parse_args()

    print("=== uji skill gambar2d3d ===")
    fungs = list(DAFTAR)
    if a.cepat:
        fungs = [f for f in fungs if not f.__nama_uji__.startswith(("render", "CLI"))]

    for f in fungs:
        f()

    ok = sum(1 for _, l, _ in HASIL if l is True)
    lewat = [h for h in HASIL if h[1] == "LEWAT"]
    gagal = [h for h in HASIL if h[1] is False]
    ringk = (f"\nHASIL: {ok}/{len(HASIL)} lulus, {len(lewat)} dilewati, "
             f"{len(gagal)} gagal\n")
    for n, _, m in gagal:
        ringk += f"  GAGAL: {n} -> {m}\n"
    for n, _, m in lewat:
        ringk += f"  LEWAT: {n} -> {m}\n"
    print(ringk)
    if a.keluar:
        with open(a.keluar, "w", encoding="utf-8") as fh:
            fh.write("Hasil uji otomatis skill gambar2d3d\n")
            fh.write("=" * 60 + "\n")
            for n, l, m in HASIL:
                t = "PASS" if l is True else ("SKIP" if l == "LEWAT" else "FAIL")
                fh.write(f"[{t}] {n}" + (f"  -> {m}" if m else "") + "\n")
            fh.write(ringk)
    return 0 if not gagal else 1


if __name__ == "__main__":
    # tandai dekorator uji agar terkumpul
    raise SystemExit(main())
