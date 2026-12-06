#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
geom.py — pustaka matematika untuk menggambar objek 2D (bangun datar) dan
3D (bangun ruang) dari nol: matriks transformasi, trigonometri, posisi/orientasi
kamera, dilatasi (skala), dan proyeksi.

Konvensi (konsisten di seluruh pustaka):
  * Vektor kolom, perkalian kiri-kanan: p' = M @ p.
  * 2D  : koordinat homogen 3D  [x, y, 1].
  * 3D  : dunia kanan-tangan, Z ke atas (z = tinggi bangun ruang).
          Ruang kamera kanan-tangan melihat ke arah -Z (konvensi OpenGL).
  * Sudut selalu DERAJAT di antarmuka, dikonversi ke radian di dalam.
  * Semua pembangun bangun ruang menghasilkan penulisan titik (winding)
    berjarak luar, lalu dikoreksi otomatis oleh orientasi_keluar().

Sumber rujukan matematika: lihat references/sumber-riset.md
(Wikipedia 3D projection, Rotation matrix, Transformasi geometri id).
"""
from __future__ import annotations

import numpy as np

# =====================================================================
# 0. Utilitas dasar
# =====================================================================

def vektor(a) -> np.ndarray:
    return np.asarray(a, dtype=float)


def homogen4(pts) -> np.ndarray:
    """Titik Nx3 -> koordinat homogen Nx4 (tambah kolom w=1)."""
    p = np.asarray(pts, dtype=float)
    if p.ndim == 1:
        p = p.reshape(1, 3)
    return np.hstack([p, np.ones((len(p), 1))])


def aplikasi4(M, pts):
    """Terapkan matriks 4x4 ke titik Nx3.  -> (xyz Nx3, w N)."""
    q = homogen4(pts) @ vektor(M).T
    w = q[:, 3].copy()
    ws = np.where(np.abs(w) < 1e-12, np.nan, w)
    xyz = q[:, :3] / ws[:, None]
    return xyz, w


def normal_face(verts, face) -> np.ndarray:
    """Normal wajah (planar/cembung) memakai 3 titik pertama wajah."""
    p = np.asarray(verts, dtype=float)[list(face)]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    nn = np.linalg.norm(n)
    return n / nn if nn > 1e-12 else n


def orientasi_keluar(solid: dict) -> dict:
    """Balik urutan titik wajah yang normalnya menghadap ke dalam pusat."""
    V = np.asarray(solid["verts"], dtype=float)
    pusat = V.mean(axis=0)
    faces = [list(map(int, f)) for f in solid["faces"]]
    nr = normal_face_batch(V, faces)
    c = centroid_wajah(V, faces)
    balik = np.einsum("ij,ij->i", nr, c - pusat) < 0
    solid["faces"] = [f[::-1] if balik[i] else f
                      for i, f in enumerate(faces)]
    return solid


def pusatkan(pts) -> np.ndarray:
    """Pindahkan titik agar titik tengah bounding box ada di origin."""
    p = np.asarray(pts, dtype=float)
    lo, hi = p.min(axis=0), p.max(axis=0)
    return p - (lo + hi) / 2.0


# =====================================================================
# 1. Transformasi 2D (koordinat homogen 3x3)
# =====================================================================

def m_identitas(n=3) -> np.ndarray:
    return np.eye(n)


def m_translasi(dx, dy) -> np.ndarray:
    """Translasi (pergeseran): [x'] = [1 0 dx][x]"""
    return np.array([[1, 0, dx],
                     [0, 1, dy],
                     [0, 0, 1]], dtype=float)


def m_rotasi(sudut, cx=0.0, cy=0.0) -> np.ndarray:
    """Rotasi searah jarum jam jarum + (matematika: berlawanan jarum jam)
    sebesar `sudut` derajat, berpusat di (cx, cy)."""
    t = np.deg2rad(float(sudut))
    c, s = np.cos(t), np.sin(t)
    R = np.array([[c, -s, 0],
                  [s,  c, 0],
                  [0,  0, 1]], dtype=float)
    if cx or cy:
        R = m_translasi(cx, cy) @ R @ m_translasi(-cx, -cy)
    return R


def m_dilatasi(sx, sy=None, cx=0.0, cy=0.0) -> np.ndarray:
    """Dilatasi (skala) faktor sx (sumbu x) dan sy (sumbu y, default = sx),
    berpusat di (cx, cy)."""
    sy = sx if sy is None else sy
    D = np.diag([float(sx), float(sy), 1.0])
    if cx or cy:
        D = m_translasi(cx, cy) @ D @ m_translasi(-cx, -cy)
    return D


def m_refleksi(jenis="x") -> np.ndarray:
    """Refleksi (pencerminan). jenis: 'x' (sumbu-x), 'y', 'y=x', 'y=-x'."""
    peta = {
        "x":   np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1]], dtype=float),
        "y":   np.array([[-1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float),
        "y=x": np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1]], dtype=float),
        "y=-x": np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1]], dtype=float),
    }
    if jenis not in peta:
        raise ValueError(f"refleksi tidak dikenal: {jenis!r} (pilihan: {list(peta)})")
    return peta[jenis]


def m_geser(shx, shy) -> np.ndarray:
    """Geser (shear) arah x sebesar shx·y dan arah y sebesar shy·x."""
    return np.array([[1, shx, 0],
                     [shy, 1, 0],
                     [0, 0, 1]], dtype=float)


def aplikasi2d(M, pts) -> np.ndarray:
    """Terapkan matriks 3x3 ke titik Nx2 -> Nx2."""
    p = np.asarray(pts, dtype=float)
    q = np.hstack([p, np.ones((len(p), 1))]) @ vektor(M).T
    return q[:, :2] / q[:, 2:3]


def gabung2d(*Ms) -> np.ndarray:
    """Komposisi: gabung2d(A, B, C) = C @ B @ A  (A diterapkan lebih dulu)."""
    out = np.eye(3)
    for M in Ms:
        out = vektor(M) @ out
    return out


# --- metrik bangun datar -------------------------------------------------

def luas(poly) -> float:
    """Luas poligon tertutup memakai aturan shoelace (|A|)."""
    return abs(luas_signed(poly))


def luas_signed(poly) -> float:
    """Luas bersigned: positif bila titik berurutan berlawanan jarum jam (CCW)."""
    p = np.asarray(poly, dtype=float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def keliling(poly) -> float:
    p = np.asarray(poly, dtype=float)
    d = np.roll(p, -1, axis=0) - p
    return float(np.linalg.norm(d, axis=1).sum())


def pusat_massa(poly):
    """Titik berat poligon (bukan hanya rata-rata titik sudut)."""
    p = np.asarray(poly, dtype=float)
    x, y = p[:, 0], p[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    A = 0.5 * np.sum(x * y2 - x2 * y)
    if abs(A) < 1e-12:
        return p.mean(axis=0)
    cx = np.sum((x + x2) * (x * y2 - x2 * y)) / (6 * A)
    cy = np.sum((y + y2) * (x * y2 - x2 * y)) / (6 * A)
    return np.array([cx, cy])


def jarak(a, b) -> float:
    return float(np.linalg.norm(vektor(a) - vektor(b)))


def luas_wajah(verts, face) -> float:
    """Luas wajah poligonal (rumus Newell) — aman untuk quad tidak planar."""
    p = np.asarray(verts, dtype=float)[list(face)]
    n = np.zeros(3)
    for i in range(len(p)):
        n += np.cross(p[i], p[(i + 1) % len(p)])
    return float(np.linalg.norm(n) / 2.0)


def volume_solid(solid) -> float:
    """Volume bangun ruang lewat teorema divergensi: V = ⅓ Σ area·(n̂·c)."""
    V = solid["verts"]
    total = 0.0
    for f in solid["faces"]:
        n = normal_face(V, f)
        c = V[list(f)].mean(axis=0)
        total += luas_wajah(V, f) * float(np.dot(n, c)) / 3.0
    return total


def jumlah_tepi(solid) -> int:
    e = set()
    for f in solid["faces"]:
        for k in range(len(f)):
            e.add(tuple(sorted((f[k], f[(k + 1) % len(f)]))))
    return len(e)


# =====================================================================
# 2. Pembangun bangun datar (2D)
#    Semua mengembalikan dict: {nama, pts, info}
# =====================================================================

def _wrap(nama, pts, info) -> dict:
    return {"nama": nama, "pts": np.asarray(pts, dtype=float), "info": info}


def persegi(s=4.0) -> dict:
    p = [(0, 0), (s, 0), (s, s), (0, s)]
    return _wrap("Persegi", p, {
        "dimensi": f"s = {s:g}",
        "rumus": f"L = s² = {s**2:g}   K = 4s = {4*s:g}",
        "rumus_tex": rf"L = s^2 = {s**2:g} \quad K = 4s = {4*s:g}",
    })


def persegi_panjang(p=6.0, l=4.0) -> dict:
    pts = [(0, 0), (p, 0), (p, l), (0, l)]
    return _wrap("Persegi panjang", pts, {
        "dimensi": f"p = {p:g}, l = {l:g}",
        "rumus": f"L = p·l = {p*l:g}   K = 2(p+l) = {2*(p+l):g}",
        "rumus_tex": rf"L = p \cdot l = {p*l:g} \quad K = 2(p+l) = {2*(p+l):g}",
    })


def segitiga(a=5.0, b=5.0, c=6.0) -> dict:
    """Segitiga dengan panjang sisi a, b, c (a berhadapan dengan simpul C)."""
    a, b, c = float(a), float(b), float(c)
    if a + b <= c or a + c <= b or b + c <= a:
        raise ValueError(f"segitiga tidak valid: {a},{b},{c} (melanggar ket. segitiga)")
    # A=(0,0), B=(c,0); C dari irisan lingkaran
    x = (c * c + b * b - a * a) / (2 * c)
    y2 = b * b - x * x
    y = np.sqrt(max(y2, 0.0))
    s = "siku" if abs(y2) < 1e-9 else ("tumpul" if x < 0 else "lancip")
    # semuanya sama kaki?
    sama_kaki = abs(a - b) < 1e-9 or abs(a - c) < 1e-9 or abs(b - c) < 1e-9
    nama = "Segitiga " + ("sama kaki " if sama_kaki else "") + (
        "siku" if s == "siku" else "")
    nama = nama.strip() or "Segitiga"
    return _wrap(nama, [(0, 0), (c, 0), (x, y)], {
        "dimensi": f"a = {a:g}, b = {b:g}, c = {c:g}",
        "rumus": f"L = ½·c·t = {0.5*c*y:g}   K = {a+b+c:g}",
        "rumus_tex": rf"L = \tfrac12 \cdot c \cdot t = {0.5*c*y:g} \quad K = {a+b+c:g}",
        "catatan": f"tinggi t = {y:g}",
        "catatan_tex": rf"\text{{tinggi }} t = {y:g}",
    })


def jajar_genjang(a=6.0, b=4.0, sudut=60.0) -> dict:
    """Jajar genjang: sisi dasar a, sisi miring b, sudut di dasar `sudut`."""
    t = np.deg2rad(float(sudut))
    dx, dy = b * np.cos(t), b * np.sin(t)
    p = [(0, 0), (a, 0), (a + dx, dy), (dx, dy)]
    return _wrap("Jajar genjang", p, {
        "dimensi": f"a = {a:g}, b = {b:g}, sudut = {sudut:g}°",
        "rumus": f"L = a·t = {a*dy:g}   K = {2*(a+b):g}",
        "rumus_tex": rf"L = a \cdot t = {a*dy:g} \quad K = {2*(a+b):g}",
        "catatan": f"tinggi t = {dy:.3f}",
        "catatan_tex": rf"\text{{tinggi }} t = {dy:.3f}",
    })


def trapesium(a=7.0, b=4.0, h=4.0) -> dict:
    """Trapesium sama kaki: sisi bawah a, sisi atas b, tinggi h."""
    off = (a - b) / 2.0
    p = [(0, 0), (a, 0), (off + b, h), (off, h)]
    return _wrap("Trapesium", p, {
        "dimensi": f"a = {a:g}, b = {b:g}, t = {h:g}",
        "rumus": f"L = ½(a+b)·t = {0.5*(a+b)*h:g}   K = {a+b+2*np.hypot(off,h):g}",
        "rumus_tex": rf"L = \tfrac12 (a+b) \cdot t = {0.5*(a+b)*h:g} \quad K = {a+b+2*np.hypot(off,h):g}",
    })


def belah_ketupat(d1=8.0, d2=6.0) -> dict:
    p = [(d1/2, 0), (0, d2/2), (-d1/2, 0), (0, -d2/2)]
    sisi = np.hypot(d1/2, d2/2)
    return _wrap("Belah ketupat", p, {
        "dimensi": f"d1 = {d1:g}, d2 = {d2:g}",
        "rumus": f"L = ½·d1·d2 = {0.5*d1*d2:g}   K = {4*sisi:g}",
        "rumus_tex": rf"L = \tfrac12 \cdot d_1 \cdot d_2 = {0.5*d1*d2:g} \quad K = {4*sisi:g}",
        "catatan": f"sisi = {sisi:.3f}",
        "catatan_tex": rf"\text{{sisi }} = {sisi:.3f}",
    })


def layang_layang(atas=5.0, bawah=3.0, lebar=4.0) -> dict:
    """Layang-layang: diagonal tegak atas+bawah, diagonal datar `lebar`."""
    p = [(0, atas), (lebar/2, 0), (0, -bawah), (-lebar/2, 0)]
    s1 = np.hypot(lebar/2, atas)
    s2 = np.hypot(lebar/2, bawah)
    return _wrap("Layang-layang", p, {
        "dimensi": f"diagonal = {atas:g}+{bawah:g}, {lebar:g}",
        "rumus": f"L = ½·({atas+bawah:g})·{lebar:g} = {0.5*(atas+bawah)*lebar:g}"
                 f"   K = {2*(s1+s2):g}",
        "rumus_tex": rf"L = \tfrac12 ({atas+bawah:g}) \cdot {lebar:g} = {0.5*(atas+bawah)*lebar:g}"
                     rf" \quad K = {2*(s1+s2):g}",
    })


def lingkaran(r=4.0, n=128) -> dict:
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    p = np.c_[r*np.cos(t), r*np.sin(t)]
    return _wrap("Lingkaran", p, {
        "dimensi": f"r = {r:g}",
        "rumus": f"L = πr² = {np.pi*r**2:g}   K = 2πr = {2*np.pi*r:g}",
        "rumus_tex": rf"L = \pi r^2 = {np.pi*r**2:g} \quad K = 2\pi r = {2*np.pi*r:g}",
    })


def elips(a=5.0, b=3.0, n=128) -> dict:
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    p = np.c_[a*np.cos(t), b*np.sin(t)]
    return _wrap("Elips", p, {
        "dimensi": f"a = {a:g}, b = {b:g}",
        "rumus": f"L ≈ πab = {np.pi*a*b:g}   K ≈ π[3(a+b) − √((3a+b)(a+3b))]"
                 f" = {np.pi*(3*(a+b)-np.sqrt((3*a+b)*(a+3*b))):g}",
        "rumus_tex": rf"L \approx \pi ab = {np.pi*a*b:g} \quad"
                     rf" K \approx \pi\left[3(a+b) - \sqrt{{(3a+b)(a+3b)}}\right]"
                     rf" = {np.pi*(3*(a+b)-np.sqrt((3*a+b)*(a+3*b))):g}",
    })


def poligon(n=6, r=4.0) -> dict:
    n = int(n)
    if n < 3:
        raise ValueError("poligon butuh n >= 3")
    t = np.linspace(0, 2*np.pi, n, endpoint=False) + np.pi/2
    p = np.c_[r*np.cos(t), r*np.sin(t)]
    sisi = 2*r*np.sin(np.pi/n)
    return _wrap(f"Poligon beraturan {n} sisi", p, {
        "dimensi": f"n = {n}, R = {r:g}",
        "rumus": f"L = ½nR²·sin(360°/n) = {0.5*n*r*r*np.sin(2*np.pi/n):g}"
                 f"   K = {n*sisi:g}",
        "rumus_tex": rf"L = \tfrac12 n R^2 \sin\left(\tfrac{{360^\circ}}{{n}}\right)"
                     rf" = {0.5*n*r*r*np.sin(2*np.pi/n):g} \quad K = {n*sisi:g}",
    })


BANGUN_2D = {
    "persegi": persegi,
    "persegi_panjang": persegi_panjang,
    "segitiga": segitiga,
    "jajar_genjang": jajar_genjang,
    "trapesium": trapesium,
    "belah_ketupat": belah_ketupat,
    "layang_layang": layang_layang,
    "lingkaran": lingkaran,
    "elips": elips,
    "poligon": poligon,
}


# =====================================================================
# 3. Transformasi 3D (koordinat homogen 4x4)
# =====================================================================

def m_skala(sx, sy=None, sz=None) -> np.ndarray:
    """Dilatasi 3D. Sy/sz default mengikuti sx."""
    sy = sx if sy is None else sy
    sz = sx if sz is None else sz
    return np.diag([float(sx), float(sy), float(sz), 1.0])


def m_rotasi_x(sudut) -> np.ndarray:
    t = np.deg2rad(float(sudut)); c, s = np.cos(t), np.sin(t)
    return np.array([[1, 0, 0, 0],
                     [0, c, -s, 0],
                     [0, s,  c, 0],
                     [0, 0,  0, 1]], dtype=float)


def m_rotasi_y(sudut) -> np.ndarray:
    t = np.deg2rad(float(sudut)); c, s = np.cos(t), np.sin(t)
    return np.array([[ c, 0, s, 0],
                     [ 0, 1, 0, 0],
                     [-s, 0, c, 0],
                     [ 0, 0, 0, 1]], dtype=float)


def m_rotasi_z(sudut) -> np.ndarray:
    t = np.deg2rad(float(sudut)); c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0, 0],
                     [s,  c, 0, 0],
                     [0,  0, 1, 0],
                     [0,  0, 0, 1]], dtype=float)


def m_translasi3(dx, dy, dz) -> np.ndarray:
    M = np.eye(4); M[:3, 3] = (dx, dy, dz)
    return M


def m_pusatkan(pts) -> np.ndarray:
    """Matriks 4x4 yang memindahkan titik agar bounding box-nya di origin."""
    p = np.asarray(pts, dtype=float)
    lo, hi = p.min(axis=0), p.max(axis=0)
    c = -(lo + hi) / 2.0
    return m_translasi3(*c)


def gabung3d(*Ms) -> np.ndarray:
    """Komposisi kiri-ke-kanan: gabung3d(A,B,C) = C·B·A (A diterapkan dulu)."""
    out = np.eye(4)
    for M in Ms:
        out = vektor(M) @ out
    return out


def rotasi_euler(rx=0.0, ry=0.0, rz=0.0) -> np.ndarray:
    """Rotasi berurutan: Z dulu, lalu Y, lalu X (urutan XYZ intrinsik)."""
    return gabung3d(m_rotasi_z(rz), m_rotasi_y(ry), m_rotasi_x(rx))


# =====================================================================
# 4. Kamera & proyeksi
# =====================================================================

def posisi_kamera(target=(0, 0, 0), yaw=45.0, pitch=30.0, jarak=None):
    """Posisi kamera mengelilingi `target` (dunia Z ke atas).
    yaw  = azimut di bidang XY (0° = arah +X, berlawanan jarum jam)
    pitch = elevasi dari bidang XY (positif = melihat dari atas)
    """
    target = vektor(target)
    pitch = float(np.clip(pitch, -89.0, 89.0))
    a, e = np.deg2rad(yaw), np.deg2rad(pitch)
    arah = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    if jarak is None:
        jarak = 10.0
    return target + float(jarak) * arah


def look_at(eye, target=(0, 0, 0), up=(0, 0, 1)) -> np.ndarray:
    """Matriks pandangan: dunia -> ruang kamera (kamera di origin, lihat -Z)."""
    eye, target, up = vektor(eye), vektor(target), vektor(up)
    f = target - eye
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)
    ns = np.linalg.norm(s)
    if ns < 1e-9:                      # hampir sejajar sumbu atas
        s = np.cross(f, np.array([0.0, 1.0, 0.0]))
        ns = np.linalg.norm(s)
    s = s / ns
    u = np.cross(s, f)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = s, u, -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M


def proyeksi_perspektif(fov=50.0, near=0.1, far=1000.0) -> np.ndarray:
    """Matriks proyeksi perspektif (fov vertikal dalam derajat)."""
    f = 1.0 / np.tan(np.deg2rad(float(fov)) / 2.0)
    P = np.zeros((4, 4))
    P[0, 0] = f
    P[1, 1] = f
    P[2, 2] = (far + near) / (near - far)
    P[2, 3] = 2 * far * near / (near - far)
    P[3, 2] = -1.0
    return P


def proyeksi_ortografik(lebar=8.0, tinggi=6.0, near=0.1, far=1000.0) -> np.ndarray:
    """Matriks proyeksi ortografik (jendela -lebar/2..lebar/2, dst.)."""
    l, r = -lebar/2, lebar/2
    b, t = -tinggi/2, tinggi/2
    P = np.eye(4)
    P[0, 0] = 2/(r-l); P[0, 3] = -(r+l)/(r-l)
    P[1, 1] = 2/(t-b); P[1, 3] = -(t+b)/(t-b)
    P[2, 2] = -2/(far-near); P[2, 3] = -(far+near)/(far-near)
    return P


def orientasi_isometrik():
    """yaw & pitch klasik proyeksi isometrik: 45° dan arctan(1/√2) ≈ 35,26°."""
    return 45.0, float(np.degrees(np.arctan(1/np.sqrt(2))))


PROYEKSI = {
    # nama      -> (yaw, pitch, jenis)   jenis: 'perspektif' | 'ortografik'
    "isometrik":   (*orientasi_isometrik(), "ortografik"),
    "depan":       (0.0,   0.0,  "ortografik"),   # tampak depan  (XZ)
    "samping":     (90.0,  0.0,  "ortografik"),   # tampak samping (YZ)
    "atas":        (0.0,  90.0 - 1e-6, "ortografik"),  # tampak atas (XY)
    "perspektif":  (35.0, 22.0, "perspektif"),
    "ortografik":  (45.0, 30.0, "ortografik"),
    "dimetri":     (54.7, 26.6, "ortografik"),
    "kabinet":     (45.0,  0.0,  "ortografik"),
}


# =====================================================================
# 5. Pembangun bangun ruang (3D)
#    Bentuk: dict {nama, verts (N,3), faces (list[list[int]]), info}
# =====================================================================

def _solid(nama, verts, faces, info, orientasi=True) -> dict:
    """Bungkus jadi dict solid.  `orientasi=False` dipakai bila winding sudah
    benar dari konstruksi (bangun BERONGGA: wajah dalam normalnya menghadap
    ke pusat vertex, jadi heuristik `orientasi_keluar` akan membaliknya salah)."""
    s = {"nama": nama, "verts": np.asarray(verts, dtype=float),
         "faces": [list(map(int, f)) for f in faces], "info": info}
    return orientasi_keluar(s) if orientasi else s


def kubus(s=4.0) -> dict:
    h = s / 2.0
    V = np.array([[x, y, z] for z in (-h, h) for y in (-h, h) for x in (-h, h)])
    # indeks: 0..7 = (x,y,z) dengan x tercepat
    F = [[0, 1, 3, 2],   # z = -h (bawah)
         [4, 6, 7, 5],   # z = +h (atas)
         [0, 4, 5, 1],   # y = -h
         [2, 3, 7, 6],   # y = +h
         [0, 2, 6, 4],   # x = -h
         [1, 5, 7, 3]]   # x = +h
    return _solid("Kubus", V, F, {
        "dimensi": f"sisi s = {s:g}",
        "rumus": f"V = s³ = {s**3:g}   L = 6s² = {6*s*s:g}",
        "rumus_tex": rf"V = s^3 = {s**3:g} \quad L = 6s^2 = {6*s*s:g}",
    })


def balok(px=6.0, py=4.0, pz=5.0) -> dict:
    x, y, z = px/2, py/2, pz/2
    V = np.array([[a, b, c] for c in (-z, z) for b in (-y, y) for a in (-x, x)])
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1],
         [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return _solid("Balok", V, F, {
        "dimensi": f"p = {px:g}, l = {py:g}, t = {pz:g}",
        "rumus": f"V = p·l·t = {px*py*pz:g}   L = 2(pl+pt+lt) = "
                 f"{2*(px*py+px*pz+py*pz):g}",
        "rumus_tex": rf"V = p \cdot l \cdot t = {px*py*pz:g}"
                     rf" \quad L = 2(pl+pt+lt) = {2*(px*py+px*pz+py*pz):g}",
    })


def _poligon_sisi(n, r, z, pusat_asc=False):
    t = np.linspace(0, 2*np.pi, int(n), endpoint=False) + np.pi/2
    return np.c_[r*np.cos(t), r*np.sin(t), np.full(int(n), z)]


def limas(n=4, s=5.0, t=6.0) -> dict:
    """Limas beraturan: alas n sisi (sisi s), tinggi t."""
    n = int(n)
    R = s / (2*np.sin(np.pi/n))          # jari-jari lingkaran luar alas
    dasar = _poligon_sisi(n, R, 0.0)
    apex = np.array([[0.0, 0.0, t]])
    V = np.vstack([dasar, apex])
    F = [list(range(n))[::-1]]            # alas (nanti dikoreksi orientasi)
    for i in range(n):
        F.append([i, (i+1) % n, n])
    nama = {3: "Limas segitiga", 4: "Limas segi empat",
            5: "Limas segi lima", 6: "Limas segi enam"}.get(n, f"Limas {n} sisi")
    L_alas = 0.25 * n * s * s / np.tan(np.pi / n)
    return _solid(nama, V, F, {
        "dimensi": f"alas n = {n} sisi (sisi {s:g}), tinggi t = {t:g}",
        "rumus": f"V = ⅓·L_alas·t = {L_alas*t/3:g}   L_alas = {L_alas:g}",
        "rumus_tex": rf"V = \tfrac13 L_{{\text{{alas}}}} \cdot t = {L_alas*t/3:g}"
                     rf" \quad L_{{\text{{alas}}}} = {L_alas:g}",
    })


def limas_segim(s=5.0, t=6.0) -> dict:
    return limas(3, s, t)


def prisma(n=3, s=5.0, t=6.0) -> dict:
    """Prisma beraturan: alas n sisi (sisi s), tinggi t."""
    n = int(n)
    R = s / (2*np.sin(np.pi/n))
    bawah = _poligon_sisi(n, R, -t/2)
    atas = _poligon_sisi(n, R, t/2)
    V = np.vstack([bawah, atas])
    F = [list(range(n))[::-1], list(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        F.append([i, j, n+j, n+i])
    nama = {3: "Prisma segitiga", 4: "Prisma segi empat",
            5: "Prisma segi lima", 6: "Prisma segi enam"}.get(n, f"Prisma {n} sisi")
    L_alas = 0.25 * n * s * s / np.tan(np.pi / n)
    return _solid(nama, V, F, {
        "dimensi": f"alas n = {n} sisi (sisi {s:g}), tinggi t = {t:g}",
        "rumus": f"V = L_alas·t = {L_alas*t:g}   L_alas = {L_alas:g}",
        "rumus_tex": rf"V = L_{{\text{{alas}}}} \cdot t = {L_alas*t:g} \quad L_{{\text{{alas}}}} = {L_alas:g}",
    })


def prisma_segim(s=5.0, t=6.0) -> dict:
    return prisma(3, s, t)


def kerucut(r=3.0, t=6.0, segmen=64) -> dict:
    dasar = _poligon_sisi(segmen, r, -t/2)
    apex = np.array([[0.0, 0.0, t/2]])
    V = np.vstack([dasar, apex])
    F = [list(range(segmen))[::-1]]
    for i in range(segmen):
        F.append([i, (i+1) % segmen, segmen])
    return _solid("Kerucut", V, F, {
        "dimensi": f"jari-jari r = {r:g}, tinggi t = {t:g}",
        "rumus": f"V = ⅓πr²t = {np.pi*r*r*t/3:g}   L_selimut = πr√(r²+t²) = "
                 f"{np.pi*r*np.hypot(r,t):g}",
        "rumus_tex": rf"V = \tfrac13 \pi r^2 t = {np.pi*r*r*t/3:g}"
                     rf" \quad L_{{\text{{selimut}}}} = \pi r \sqrt{{r^2+t^2}} = {np.pi*r*np.hypot(r,t):g}",
        "catatan": f"garis pelukis l = {np.hypot(r,t):.3f}",
        "catatan_tex": rf"\text{{garis pelukis }} l = {np.hypot(r,t):.3f}",
    })


def tabung(r=3.0, t=6.0, segmen=64) -> dict:
    bawah = _poligon_sisi(segmen, r, -t/2)
    atas = _poligon_sisi(segmen, r, t/2)
    V = np.vstack([bawah, atas])
    F = [list(range(segmen))[::-1], list(range(segmen, 2*segmen))]
    for i in range(segmen):
        j = (i+1) % segmen
        F.append([i, j, segmen+j, segmen+i])
    return _solid("Tabung", V, F, {
        "dimensi": f"jari-jari r = {r:g}, tinggi t = {t:g}",
        "rumus": f"V = πr²t = {np.pi*r*r*t:g}   L = 2πr(r+t) = "
                 f"{2*np.pi*r*(r+t):g}",
        "rumus_tex": rf"V = \pi r^2 t = {np.pi*r*r*t:g} \quad L = 2\pi r(r+t) = {2*np.pi*r*(r+t):g}",
    })


def bola(r=4.0, lat=32, lon=48) -> dict:
    """Bola memakai jaring UV (lintang × bujur), kutub dipegang 1 titik
    agar tidak ada wajah degenerat (nol luas)."""
    lat, lon = int(lat), int(lon)
    if lat < 2 or lon < 3:
        raise ValueError("bola butuh lat >= 2 dan lon >= 3")
    V = [[0.0, 0.0, float(r)], [0.0, 0.0, -float(r)]]   # 0 = kutub utara, 1 = selatan
    for i in range(1, lat):
        phi = np.pi * i / lat
        z = r * np.cos(phi)
        rr = r * np.sin(phi)
        for j in range(lon):
            th = 2*np.pi * j / lon
            V.append([rr*np.cos(th), rr*np.sin(th), z])

    def idx(i, j):        # i = 1..lat-1 (baris), j = kolom (mod lon)
        return 2 + (i - 1) * lon + (j % lon)

    F = []
    for j in range(lon):                       # tutup kutub utara
        F.append([0, idx(1, j), idx(1, j+1)])
    for i in range(1, lat - 1):                # quad di tengah
        for j in range(lon):
            F.append([idx(i, j), idx(i, j+1), idx(i+1, j+1), idx(i+1, j)])
    for j in range(lon):                       # tutup kutub selatan
        F.append([1, idx(lat-1, j+1), idx(lat-1, j)])
    return _solid("Bola", V, F, {
        "dimensi": f"jari-jari r = {r:g}",
        "rumus": f"V = ⁴⁄₃πr³ = {4/3*np.pi*r**3:g}   L = 4πr² = {4*np.pi*r*r:g}",
        "rumus_tex": rf"V = \tfrac43 \pi r^3 = {4/3*np.pi*r**3:g} \quad L = 4\pi r^2 = {4*np.pi*r*r:g}",
    })


def _ikosahedron(r=1.0):
    """12 titik ikosahedron teratur pada jari-jari luar `r` + 20 segi tiga
    cembungnya (brute force: semua bidang tiga titik yang menyentuh semua
    titik di satu sisi)."""
    phi = (1 + 5**0.5) / 2
    dasar = []
    for s1 in (1, -1):
        for s2 in (1, -1):
            dasar += [(0.0, s1, s2 * phi), (s1, s2 * phi, 0.0),
                      (s2 * phi, 0.0, s1)]
    V = np.array(dasar, float)
    V = V / np.linalg.norm(V, axis=1, keepdims=True) * r
    n, eps = len(V), 1e-7 * r
    tri = []
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                nr = np.cross(V[j] - V[i], V[k] - V[i])
                if np.linalg.norm(nr) < 1e-12:
                    continue
                d = (V - V[i]) @ nr
                if d.max() <= eps or d.min() >= -eps:
                    # orientasi luar; jangan memutasi variabel loop
                    jj, kk = (k, j) if np.dot(
                        nr, (V[i] + V[j] + V[k]) / 3) < 0 else (j, k)
                    tri.append((i, jj, kk))
    return V, tri


def pola_bola_sepak(r=4.0, hitam=(26, 26, 30),
                    putih=(242, 242, 244)) -> dict:
    """Pola *datar* truncated icosahedron bola sepak: 60 titik, 32 wajah
    cembung pada jari-jari luar `r` -> 12 pentagon hitam + 20 heksagon
    putih.  -> {"verts", "faces", "warna"}"""
    V0, tri = _ikosahedron(r)
    n = len(V0)
    tetangga = {i: set() for i in range(n)}
    for i, j, k in tri:
        tetangga[i] |= {j, k}
        tetangga[j] |= {i, k}
        tetangga[k] |= {i, j}

    daftar, kunci = [], {}

    def titik(i, j):              # titik potong pada tepi i-j, dekat vertex i
        key = (i, j)
        if key not in kunci:
            kunci[key] = len(daftar)
            daftar.append((2/3) * V0[i] + (1/3) * V0[j])
        return kunci[key]

    wajah, warna_panel = [], []
    for i, j, k in tri:           # heksagon dari tiap segi tiga ikosahedron
        wajah.append([titik(i, j), titik(j, i), titik(j, k),
                      titik(k, j), titik(k, i), titik(i, k)])
        warna_panel.append(tuple(putih))
    for i in range(n):            # pentagon dari tiap vertex ikosahedron
        ps = [titik(i, j) for j in sorted(tetangga[i])]
        P = np.array([daftar[p] for p in ps])
        s = V0[i] / np.linalg.norm(V0[i])
        e1 = np.cross(s, [0.0, 0.0, 1.0])
        if np.linalg.norm(e1) < 1e-6:
            e1 = np.cross(s, [0.0, 1.0, 0.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(s, e1)
        c = P.mean(axis=0)
        ang = np.arctan2((P - c) @ e2, (P - c) @ e1)
        wajah.append([ps[t] for t in np.argsort(ang)])
        warna_panel.append(tuple(hitam))

    s = _solid("Pola bola sepak", daftar, wajah, {})
    return {"verts": s["verts"], "faces": s["faces"], "warna": warna_panel}


def bola_sepak(r=4.0, celah=0.045, hitam=(26, 26, 30),
               putih=(242, 242, 244), subdiv=4) -> dict:
    """Bola sepak: pola truncated icosahedron (12 pentagon hitam + 20
    heksagon putih) diproyeksikan ke PERMUKAAN bola, lalu tiap panel
    disubdivisi menjadi segitiga-segitiga halus -> siluet BULAT SEMPURNA,
    panel mengikuti lengkung bola (bukan panel datar yang menonjol).

    - `celah` = lebar garis jahitan sebagai fraksi jari-jari bola
      (0.045 ~ 2 px pada render 600 px).  `celah = 0` -> tanpa garis.
    - `subdiv` = tingkat halus panel: tiap sisi panel dibagi
      2**subdiv segmen (default 4 -> 16 segmen, ~46 ribu segitiga).
    """
    pola = pola_bola_sepak(r, hitam=hitam, putih=putih)
    Sv = np.asarray(pola["verts"], float)
    Sv = Sv / np.linalg.norm(Sv, axis=1, keepdims=True) * r   # ke permukaan
    n = 2 ** max(1, int(subdiv))

    verts, kunci = [], {}

    def idx(p):                   # dedup koordinat -> indeks bersama
        k = (round(float(p[0]), 9), round(float(p[1]), 9),
             round(float(p[2]), 9))
        if k not in kunci:
            kunci[k] = len(verts)
            verts.append(tuple(float(v) for v in p))
        return kunci[k]

    def komb(w, P):               # kombinasi barycentris -> titik di bola
        p = np.asarray(w, float) @ np.asarray(P, float)
        return p / (np.linalg.norm(p) + 1e-300) * r

    faces, warna, jahit = [], [], set()
    for f, wrn in zip(pola["faces"], pola["warna"]):
        B = Sv[list(f)]
        c = B.mean(axis=0)
        P = np.vstack([c / np.linalg.norm(c) * r, B])   # baris 0 = pusat
        m = len(B)
        for i in range(m):         # fan dari pusat panel
            A0, A1, A2 = P[0], P[1 + i], P[1 + (i + 1) % m]
            g = {}
            for u in range(n + 1):
                for v in range(n + 1 - u):
                    g[(u, v)] = idx(komb((u, v, n - u - v), (A0, A1, A2)))
            for u in range(n):
                for v in range(n - u):
                    faces.append([g[(u, v)], g[(u + 1, v)], g[(u, v + 1)]])
                    warna.append(wrn)
                    if u + v <= n - 2:      # segitiga terbalik di tengah
                        faces.append([g[(u + 1, v)], g[(u + 1, v + 1)],
                                      g[(u, v + 1)]])
                        warna.append(wrn)
            # tepi luar panel (A1-A2) = rantai jahitan
            rantai = [g[(0, v)] for v in range(n + 1)]
            for t in range(n):
                jahit.add(tuple(sorted((rantai[t], rantai[t + 1]))))

    V0, tri0 = _ikosahedron(r)
    asli = np.linalg.norm(V0[tri0[0][1]] - V0[tri0[0][0]])
    a = asli / 3.0                                   # sisi panel pola datar
    vol = (125 + 43*np.sqrt(5)) / 4 * a**3
    luas = (3*np.sqrt(25 + 10*np.sqrt(5)) + 30*np.sqrt(3)) * a**2
    info = {
        "dimensi": f"R = {r:g}, sisi panel a = {a:.4g}",
        "rumus": f"V = (125+43√5)/4·a³ = {vol:g}   L = 72,606·a² = {luas:g}",
        "rumus_tex": rf"V = \tfrac{{125+43\sqrt5}}{{4}} a^3 = {vol:g}"
                     rf" \quad L = \left(3\sqrt{{25+10\sqrt5}}"
                     rf"+30\sqrt3\right)a^2 = {luas:g}",
        "catatan": "12 pentagon hitam + 20 heksagon putih",
    }
    out = _solid("Bola sepak", verts, faces, info)
    out["warna_wajah"] = warna       # urutan wajah tidak berubah di _solid
    out["tepi_jahit"] = jahit if celah > 0 else set()
    out["lebar_jahit"] = 0.21 * float(celah)   # fraksi jari-jari bola
    out["matte"] = True      # kulit bola diffuse; spekular bikin bercak faceted
    return out


# ---------------------------------------------------------------------
# Cangkir / gelas (berongga: dinding + dasar + bibir, opsional isi
# cairan kopi/teh dan pegangan melengkung)
# ---------------------------------------------------------------------

def _putar(profil, segmen=64):
    """Putar profil (r, z) mengelilingi sumbu z -> (verts, faces, batas).

    `profil` = daftar (r, z) yang menutup (terakhir menyambung ke pertama).
    Titik r = 0 jadi kutub (satu titik, bukan cincin degenerat); segmen di
    sepanjang sumbu (kutub-kutub) dilewati.  Winding seragam mengikuti arah
    profil sehingga konsisten antar wajah; arah global dikoreksi pemanggil
    lewat tanda volume.  `batas` = jumlah wajah tiap segmen profil
    (dipakai untuk memberi warna per bagian, mis. permukaan isi)."""
    n = max(3, int(segmen))
    th = np.linspace(0.0, 2*np.pi, n, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    verts, cincin = [], []
    for r, z in profil:
        r, z = float(r), float(z)
        if abs(r) < 1e-12:
            cincin.append(("kutub", len(verts)))
            verts.append((0.0, 0.0, z))
        else:
            base = len(verts)
            for j in range(n):
                verts.append((r*ct[j], r*st[j], z))
            cincin.append(("cincin", base))
    faces, batas = [], []
    m = len(profil)
    for k in range(m):
        k2 = (k + 1) % m
        t1, i1 = cincin[k]
        t2, i2 = cincin[k2]
        n0 = len(faces)
        if not (t1 == "kutub" and t2 == "kutub"):     # segmen di sepanjang sumbu
            for j in range(n):
                j2 = (j + 1) % n
                if t1 == "kutub":
                    faces.append([i1, i2 + j2, i2 + j])
                elif t2 == "kutub":
                    faces.append([i1 + j, i1 + j2, i2])
                else:
                    faces.append([i1 + j, i1 + j2, i2 + j2, i2 + j])
        batas.append(len(faces) - n0)
    return np.asarray(verts, float), faces, batas


def _arahkan_luar(verts, faces):
    """Balik seluruh winding bila volume negatif (arah global saja;
    konsistensi antar wajah tetap utuh)."""
    if volume_solid({"verts": verts, "faces": faces}) < 0:
        return [f[::-1] for f in faces]
    return faces


def _pegangan(r_atas, r_bawah, t, tebal, r_peg, lebar,
              seg_arc=None, seg_tab=None, segmen=128):
    """Tabung melengkung di bidang XZ (pegangan cangkir).  Ujungnya berhenti
    di tengah dinding (setengah tebal dari permukaan luar) sehingga tutupnya
    tertanam rapi dan tidak menembus ke rongga."""
    if seg_arc is None:
        seg_arc = max(28, segmen // 3)     # busur 120° ikut `segmen`
    if seg_tab is None:
        seg_tab = max(24, segmen // 3)     # penampang tabung ikut `segmen`
    phi_e = np.deg2rad(60.0)
    z0, z1 = 0.16*t, 0.84*t

    def r_luar(z):
        return r_bawah + (r_atas - r_bawah)*(z/t)

    xe1 = r_luar(z1) - 0.5*tebal          # ujung atas, tertanam
    xe0 = r_luar(z0) - 0.5*tebal          # ujung bawah, tertanam
    xe_mid, dx = (xe1 + xe0)/2, (xe1 - xe0)/2
    # elips x(phi) = x_c + A cos(phi) + C sin(phi), z(phi) = z_c + B sin(phi)
    A = (r_atas + lebar - xe_mid) / (1 - np.cos(phi_e))
    x_c = xe_mid - A*np.cos(phi_e)
    C = dx / np.sin(phi_e)
    z_c = (z0 + z1)/2
    B = (z1 - z0) / (2*np.sin(phi_e))

    phis = np.linspace(-phi_e, phi_e, seg_arc)
    verts, cincin, sumbu = [], [], []
    for p in phis:
        cx = x_c + A*np.cos(p) + C*np.sin(p)
        cz = z_c + B*np.sin(p)
        sumbu.append((cx, cz))
        tx, tz = -A*np.sin(p) + C*np.cos(p), B*np.cos(p)
        nl = np.hypot(tx, tz) + 1e-12
        tx, tz = tx/nl, tz/nl
        u2 = np.array([-tz, 0.0, tx])      # tegak lurus tangen di bidang XZ
        base = len(verts)
        for j in range(seg_tab):
            psi = 2*np.pi*j/seg_tab
            off = np.cos(psi)*np.array([0.0, 1.0, 0.0]) + np.sin(psi)*u2
            verts.append(tuple(np.array([cx, 0.0, cz]) + r_peg*off))
        cincin.append(base)
    faces = []
    na = len(phis)
    for i in range(na - 1):
        b1, b2 = cincin[i], cincin[i+1]
        for j in range(seg_tab):
            j2 = (j + 1) % seg_tab
            faces.append([b1+j, b1+j2, b2+j2, b2+j])
    for i, maju in ((0, False), (na - 1, True)):     # tutup ujung (kipas)
        b = cincin[i]
        pc = len(verts)
        verts.append((sumbu[i][0], 0.0, sumbu[i][1]))
        for j in range(seg_tab):
            j2 = (j + 1) % seg_tab
            faces.append([pc, b+j, b+j2] if maju else [pc, b+j2, b+j])
    # tepi kedua tutup (tertanam di dinding -> jangan digambar renderer)
    tutup = set()
    for f in faces[-2*seg_tab:]:
        for k in range(len(f)):
            tutup.add(tuple(sorted((f[k], f[(k + 1) % len(f)]))))
    V = np.asarray(verts, float)
    return V, _arahkan_luar(V, faces), tutup


def cangkir(r_atas=2.6, r_bawah=2.1, t=5.0, tebal=0.28, isi=0.6,
            pegangan=True, r_peg=0.3, lebar_peg=1.6, segmen=128,
            keramik=(243, 242, 238), warna_isi=(146, 88, 46)) -> dict:
    """Cangkir/gelas berongga: dinding miring + dasar + bibir, opsional
    permukaan cairan (kopi/teh) dan pegangan melengkung.

    - `isi` = tinggi cairan 0..1 dari rongga (0 = kosong).
    - `pegangan` = False mematikan pegangan (jadi gelas polos).
    - `keramik`/`warna_isi` = tuple RGB (lewat API Python; --set CLI hanya
      menerima angka, seperti warna pada bola_sepak)."""
    t, tebal, isi = float(t), float(tebal), float(isi)
    if t <= 0 or not 0 < tebal < t/2:
        raise ValueError("butuh t > 0 dan 0 < tebal < t/2")
    if not 0.0 <= isi < 1.0:
        raise ValueError("isi harus 0 <= isi < 1")
    if min(float(r_atas), float(r_bawah)) <= tebal:
        raise ValueError("jari-jari harus lebih besar dari tebal dinding")

    z_isi = tebal + isi*(t - tebal) if isi > 0 else tebal

    def r_luar(z):
        return r_bawah + (r_atas - r_bawah)*(z/t)

    def r_dalam(z):
        return r_luar(z) - tebal

    # profil material: alas -> dinding luar -> bibir -> dinding dalam
    # -> permukaan isi (atau lantai bila kosong) -> sumbu
    profil = [(0.0, 0.0), (r_luar(0.0), 0.0), (r_luar(t), t),
              (r_dalam(t), t), (r_dalam(z_isi), z_isi), (0.0, z_isi)]
    V, F, batas = _putar(profil, segmen)
    F = _arahkan_luar(V, F)

    n_bahan = len(F)
    warna = [tuple(keramik)] * n_bahan
    if isi > 0:                       # segmen 4 = permukaan cairan
        a4 = sum(batas[:4])
        for i in range(a4, a4 + batas[4]):
            warna[i] = tuple(warna_isi)

    bisu = set()                      # tepi tutup pegangan (tertanam dinding)
    if pegangan:
        Vh, Fh, tutup = _pegangan(r_atas, r_bawah, t, tebal, r_peg,
                                  lebar_peg, segmen=segmen)
        off = len(V)
        Fh = [[i + off for i in f] for f in Fh]
        bisu = {tuple(sorted((a + off, b + off))) for a, b in tutup}
        V = np.vstack([V, Vh])
        F = F + Fh
        warna += [tuple(keramik)] * len(Fh)

    def frust(h, R, r):
        return np.pi*h/3*(R*R + R*r + r*r)

    vol_luar = frust(t, r_luar(0.0), r_luar(t))
    vol_rongga = frust(t - z_isi, r_dalam(z_isi), r_dalam(t)) \
        if z_isi < t else 0.0
    vol = vol_luar - vol_rongga                 # material + cairan
    vol_isi = frust(z_isi - tebal, r_dalam(tebal), r_dalam(z_isi)) \
        if isi > 0 else 0.0

    kat = []
    if isi > 0:
        kat.append(f"isi {int(round(isi*100))}% (tinggi {z_isi:g})")
    if pegangan:
        kat.append(f"pegangan r = {r_peg:g}")
    if not kat:
        kat.append("cangkir kosong")
    info = {
        "dimensi": (f"r_atas = {r_atas:g}, r_bawah = {r_bawah:g}, "
                    f"t = {t:g}, tebal = {tebal:g}"),
        "rumus": f"V = πh/3·(R²+Rr+r²) = {vol:g}"
                 + (f"   V_isi = {vol_isi:g}" if isi > 0 else ""),
        "rumus_tex": rf"V = \tfrac{{\pi h}}{{3}}(R^2+Rr+r^2) = {vol:g}"
                     + (rf" \quad V_{{\text{{isi}}}} = {vol_isi:g}"
                        if isi > 0 else ""),
        "catatan": ", ".join(kat),
    }
    out = _solid("Cangkir", V, F, info, orientasi=False)
    out["warna_wajah"] = warna
    if bisu:
        out["tepian_bisus"] = bisu
    return out


def gelas(r_atas=2.6, r_bawah=2.1, t=5.0, tebal=0.28, isi=0.6,
          segmen=128, keramik=(235, 240, 244), warna_isi=(216, 156, 64)) -> dict:
    """Gelas = cangkir tanpa pegangan (untuk teh/kopi)."""
    return cangkir(r_atas=r_atas, r_bawah=r_bawah, t=t, tebal=tebal, isi=isi,
                   pegangan=False, segmen=segmen, keramik=keramik,
                   warna_isi=warna_isi)


BANGUN_3D = {
    "kubus": kubus,
    "balok": balok,
    "limas": limas,
    "limas_segim": limas_segim,
    "prisma": prisma,
    "prisma_segim": prisma_segim,
    "kerucut": kerucut,
    "tabung": tabung,
    "bola": bola,
    "bola_sepak": bola_sepak,
    "gelas": gelas,
    "cangkir": cangkir,
}


# =====================================================================
# 6. Pipeline render: model -> kamera -> proyeksi -> layar
# =====================================================================

def jarak_bounding(verts) -> float:
    p = np.asarray(verts, dtype=float)
    c = p.mean(axis=0)
    return float(np.linalg.norm(p - c, axis=1).max())


def buat_kamera(solid, proyeksi="isometrik", yaw=None, pitch=None, jarak=None,
                fov=50.0):
    """Kembalikan (eye, view, proj, jenis)."""
    yaw0, pitch0, jenis = PROYEKSI.get(proyeksi, (45.0, 30.0, "ortografik"))
    yaw = yaw0 if yaw is None else yaw
    pitch = pitch0 if pitch is None else pitch
    R = jarak_bounding(solid["verts"])
    if jarak is None:
        if jenis == "perspektif":
            # Auto-fit membatalkan skala proyeksi murni, jadi fov hanya
            # berguna bila memengaruhi JARAK: fov sempit -> kamera jauh
            # (telefoto, datar), fov lebar -> kamera dekat (perspektif
            # kuat).  Sudut bingkai dijaga konstan pada acuan fov0 = 50°,
            # sehingga fov default tidak mengubah hasil lama.
            jarak = (R * 3.2 * np.tan(np.deg2rad(50.0)/2)
                     / np.tan(np.deg2rad(fov)/2))
        else:
            jarak = R * 6.0
    target = solid["verts"].mean(axis=0)
    eye = posisi_kamera(target, yaw, pitch, jarak)
    view = look_at(eye, target)
    if jenis == "perspektif":
        proj = proyeksi_perspektif(fov=fov, near=max(0.01, jarak - R*2),
                                   far=jarak + R*4)
    else:
        proj = proyeksi_ortografik(lebar=R*2.4, tinggi=R*2.4,
                                   near=0.01, far=jarak + R*4)
    return eye, view, proj, jenis


def proyeksi_ke_ndc(verts, model, view, proj):
    """Model -> kamera -> proyeksi -> NDC.  -> (ndc Nx3, w N, cam Nx3)"""
    Vw = (vektor(model) @ np.hstack([verts, np.ones((len(verts), 1))]).T).T[:, :3]
    Vc = (vektor(view) @ np.hstack([Vw, np.ones((len(Vw), 1))]).T).T[:, :3]
    q = (vektor(proj) @ np.hstack([Vc, np.ones((len(Vc), 1))]).T).T
    w = q[:, 3].copy()
    ws = np.where(np.abs(w) < 1e-12, np.nan, w)
    ndc = q[:, :3] / ws[:, None]
    return ndc, w, Vc


def ke_layar(ndc_xy, lebar, tinggi, margin=0.14, pusat=None, skala=None):
    """Peta NDC (x,y) ke piksel layar dengan bingkai margin, rasio terjaga.
    `pusat` & `skala` boleh diberikan agar titik tambahan (mis. sumbu) ikut
    terpetakan konsisten dengan gambar utama."""
    xy = np.asarray(ndc_xy, dtype=float)
    if pusat is None or skala is None:
        lo, hi = xy.min(axis=0), xy.max(axis=0)
        c = (lo + hi) / 2.0
        span = np.maximum(hi - lo, 1e-9)
        ruang_x = lebar * (1 - 2*margin)
        ruang_y = tinggi * (1 - 2*margin)
        skala = min(ruang_x / span[0], ruang_y / span[1]) if skala is None else skala
        pusat = c if pusat is None else pusat
    out = np.empty_like(xy)
    out[:, 0] = lebar/2 + (xy[:, 0] - pusat[0]) * skala
    out[:, 1] = tinggi/2 - (xy[:, 1] - pusat[1]) * skala   # sumbu y layar ke bawah
    return out, skala


def proyeksi_poin(pts3, model, view, proj, pusat, skala, lebar, tinggi):
    """Petakan titik 3D tambahan dengan pusat & skala yang sama dengan gambar."""
    ndc, _, _ = proyeksi_ke_ndc(np.asarray(pts3, dtype=float), model, view, proj)
    xy = ndc[:, :2]
    out = np.empty_like(xy)
    out[:, 0] = lebar/2 + (xy[:, 0] - pusat[0]) * skala
    out[:, 1] = tinggi/2 - (xy[:, 1] - pusat[1]) * skala
    return out


def _kel_per_panjang(faces):
    """Kelompokkan indeks wajah berdasarkan jumlah titiknya."""
    kel = {}
    for i, f in enumerate(faces):
        kel.setdefault(len(f), []).append(i)
    return kel


def tanda_wajah(ndc, faces):
    """Tanda luas di NDC (y ke atas): > 0 = menghadap kamera (winding luar-CCW).

    Dikelompokkan per panjang wajah supaya vektor (cepat untuk ribuan
    wajah, mis. bola sepak hasil subdivisi)."""
    hasil = np.empty(len(faces), dtype=float)
    for L, idx in _kel_per_panjang(faces).items():
        P = ndc[np.asarray([faces[i] for i in idx], dtype=int)]  # (m,L,2)
        x, y = P[..., 0], P[..., 1]
        hasil[idx] = 0.5 * np.sum(
            x * np.roll(y, -1, axis=1) - y * np.roll(x, -1, axis=1), axis=1)
    return hasil


def normal_face_batch(verts, faces):
    """Normal wajah (planar/cembung, 3 titik pertama) untuk banyak wajah
    sekaligus. -> array (n,3) satuan; hasil sama dengan `normal_face`."""
    V = np.asarray(verts, dtype=float)
    out = np.zeros((len(faces), 3), dtype=float)
    for L, idx in _kel_per_panjang(faces).items():
        P = V[np.asarray([faces[i] for i in idx], dtype=int)]    # (m,L,3)
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        nn = np.linalg.norm(n, axis=1, keepdims=True)
        out[idx] = n / np.where(nn > 1e-12, nn, 1.0)
    return out


def centroid_wajah(verts, faces):
    """Titik berat banyak wajah sekaligus. -> array (n,3)."""
    V = np.asarray(verts, dtype=float)
    out = np.zeros((len(faces), 3), dtype=float)
    for L, idx in _kel_per_panjang(faces).items():
        P = V[np.asarray([faces[i] for i in idx], dtype=int)]
        out[idx] = P.mean(axis=1)
    return out


def siapkan(solid, model=None, proyeksi="isometrik", yaw=None, pitch=None,
            jarak=None, fov=50.0, lebar=1200, tinggi=900, margin=0.14):
    """Jalankan pipeline penuh -> dict siap gambar."""
    model = np.eye(4) if model is None else vektor(model)
    eye, view, proj, jenis = buat_kamera(
        solid, proyeksi=proyeksi, yaw=yaw, pitch=pitch, jarak=jarak, fov=fov)
    ndc, w, Vc = proyeksi_ke_ndc(solid["verts"], model, view, proj)
    # pusat & skala bingkai dihitung sekali agar titik tambahan konsisten
    lo, hi = ndc[:, :2].min(axis=0), ndc[:, :2].max(axis=0)
    pusat = (lo + hi) / 2.0
    span = np.maximum(hi - lo, 1e-9)
    skala = min(lebar * (1 - 2*margin) / span[0], tinggi * (1 - 2*margin) / span[1])
    layar, skala = ke_layar(ndc[:, :2], lebar, tinggi, margin,
                            pusat=pusat, skala=skala)

    tanda = tanda_wajah(ndc, solid["faces"])
    nf = normal_face_batch(Vc, solid["faces"])       # normal ruang kamera
    pc_all = centroid_wajah(Vc, solid["faces"])

    faces = []
    for i, f in enumerate(solid["faces"]):
        if tanda[i] <= 1e-12:          # wajah belakang (backface culling)
            continue
        pc = pc_all[i]
        faces.append({
            "idx": list(f),
            "asal": i,                       # indeks wajah asli (warna per wajah)
            "kedalaman": float(np.linalg.norm(pc)),   # jauh dari kamera
            "normal_cam": nf[i],
            "centroid_cam": pc,
        })
    faces.sort(key=lambda d: -d["kedalaman"])         # painter's algorithm

    return {
        "solid": solid, "model": model, "view": view, "proj": proj,
        "jenis_proyeksi": jenis, "eye": eye, "ndc": ndc, "w": w,
        "layar": layar, "skala": skala, "faces": faces,
        "pusat_ndc": pusat, "margin": margin,
        "verts_cam": Vc, "lebar": lebar, "tinggi": tinggi,
        "yaw": yaw, "pitch": pitch, "fov": fov,
    }


def cahaya_normal(normal_cam, glossy=True, arah=None):
    """Lambert + specular kecil di ruang kamera. -> faktor 0..1.

    `arah` = vektor arah cahaya di RUANG KAMERA (default datang dari
    kiri-atas-depan: [-0.45, 0.7, 0.55])."""
    L = vektor([-0.45, 0.7, 0.55]) if arah is None else vektor(arah)
    L = L / (np.linalg.norm(L) + 1e-12)
    n = vektor(normal_cam)
    nl = np.dot(n, L)
    diffuse = max(0.0, nl)
    intens = 0.40 + 0.60 * diffuse
    if glossy and diffuse > 0:
        # vektor setengah arah kamera (kamera di origin, arah pandang -z)
        V = -n / (np.linalg.norm(n) + 1e-12)
        h = (L + V) / (np.linalg.norm(L + V) + 1e-12)
        intens += 0.30 * max(0.0, np.dot(n, h)) ** 24
    return float(np.clip(intens, 0.0, 1.35))


def cahaya_normal_batch(n, glossy=True, arah=None):
    """Versi vektor `cahaya_normal` untuk banyak normal sekaligus.
    `n` = array (m,3). -> array (m,) faktor 0..1.35 (nilai sama persis)."""
    L = vektor([-0.45, 0.7, 0.55]) if arah is None else vektor(arah)
    L = L / (np.linalg.norm(L) + 1e-12)
    N = np.atleast_2d(np.asarray(n, dtype=float))
    diffuse = np.maximum(0.0, N @ L)
    intens = 0.40 + 0.60 * diffuse
    if glossy and len(N):
        Vn = -N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
        h = (L + Vn) / (np.linalg.norm(L + Vn, axis=1, keepdims=True) + 1e-12)
        intens = intens + 0.30 * np.maximum(
            0.0, np.einsum("ij,ij->i", N, h)) ** 24
    return np.clip(intens, 0.0, 1.35)


def tepi_tersembunyi(solid, ndc):
    """Untuk bangun cembung: sisi (edge) tersembunyi bila kedua wajahnya
    menghadap jauh dari kamera.  -> {edge_tuple: bool_terlihat}"""
    tanda = tanda_wajah(ndc, solid["faces"])
    pemilik = {}
    for i, f in enumerate(solid["faces"]):
        for k in range(len(f)):
            e = tuple(sorted((f[k], f[(k+1) % len(f)])))
            pemilik.setdefault(e, []).append(i)
    hasil = {}
    for e, fs in pemilik.items():
        hasil[e] = any(tanda[i] > 1e-12 for i in fs)
    return hasil
