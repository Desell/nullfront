"""prop_bridge_console_angled: ONE straight console unit, 1.6 m wide, counter 0.85 m (spec piece 3, kit image 19).

WHY THE FIRST VERSION WAS BENT
  I copied the wrap-around plan of the full bridge picture (reference 14) into the single prop. The spec and the
  kit-piece image define a straight unit; the wrap is made in the scene by standing several of these at angles
  (Pilot_Helm, CoPilot_Drop, Sensor_Array, Power_Shields). Same technique, one segment: the side profile is
  a polygon lofted along a straight line.

OBJECT BRIEF
  What it is: one control station. You stand/sit at the front (-Y), stick under the left hand, throttle under the
    right, eyes on the 45 degree screen. Real size 1600 wide x ~620 deep x 1180 high (counter 850).
  Parts (root = deck): deck (lip, sloped top, riser), bumper, cabinet (plinth, front), front_panel (recessed
    service panel), vents, hoods (left small screen, centre 0.6 x 0.35 screen, tall end block with small screen),
    glass + display lines (flush), lamps, gauge, key banks, toggles + guard, throttle (3 real slots), stick.
  Wear: scuffed lip, chips on chamfers, grime low. Verify from: close hood, stick, throttle, front, 3/4.
"""
import math

import bmesh
import cnb_prop as cp
from cnb_prop import MM
from mathutils import Matrix, Vector

WIDTH = 1.6
PATH = [Vector((0, 0)), Vector((WIDTH, 0))]  # built from x = 0, centred at the end of build()
NSEG = 1
DIRS = [Vector((1, 0))]
PHI = [0.0]
# Dashboard = three sections side by side, each a side profile (u from the back, z up) extruded along x.
# Every section: knee underside, front lip, a nearly flat SHELF for the hands, then a FACE rising at 60 degrees
# (the screen is a flat rectangle cut into the face), then the top. Left is lower, centre is deepest/tallest.
UNDER = 0.62
SECT = {
    "dash_l": (0.00, 0.46, [(0, UNDER), (0.52, UNDER), (0.52, 0.725), (0.49, 0.76), (0.46, 0.78), (0.34, 0.80), (0.18, 1.08), (0.04, 1.08), (0, 1.06)]),
    "dash_c": (0.46, 1.12, [(0, UNDER), (0.66, UNDER), (0.66, 0.775), (0.63, 0.81), (0.60, 0.84), (0.38, 0.86), (0.16, 1.24), (0.04, 1.24), (0, 1.22)]),
    "dash_r": (1.12, 1.60, [(0, UNDER), (0.58, UNDER), (0.58, 0.765), (0.55, 0.80), (0.52, 0.82), (0.34, 0.84), (0.144, 1.18), (0.04, 1.18), (0, 1.16)]),
}
SHELF = {"dash_l": ((0.46, 0.78), (0.34, 0.80)), "dash_c": ((0.60, 0.84), (0.38, 0.86)), "dash_r": ((0.52, 0.82), (0.34, 0.84))}
FACE = {"dash_l": ((0.34, 0.80), (0.18, 1.08)), "dash_c": ((0.38, 0.86), (0.16, 1.24)), "dash_r": ((0.34, 0.84), (0.144, 1.18))}


def ep(edge, s, t):
    """Point and outward normal (local) at fraction t along a profile edge ((u0,z0),(u1,z1)), x = s."""
    (u0, z0), (u1, z1) = edge
    du, dz = u1 - u0, z1 - z0
    ln = math.hypot(du, dz)
    n = Vector((0, -dz / ln, -du / ln)) if dz * du < 0 else Vector((0, dz / ln, -du / ln))
    n = Vector((0, -(-dz) / ln * -1, 0)) if False else n
    # outward = toward the pilot (+u => -y) and up
    nu, nz = (-dz / ln, du / ln)
    if nz < 0:
        nu, nz = -nu, -nz
    return L(s, u0 + du * t, z0 + dz * t), Vector((0, -nu, nz)).normalized()


def ext(x0, x1, prof):
    global PATH, DIRS
    PATH = [Vector((x0, 0)), Vector((x1, 0))]
    return loft(0, 1, prof)


def screen_in(bm, lip, depth=0.016):
    face = cp.face_facing(bm, (0, -0.87, 0.5))
    fl = cp.pocket(bm, face, lip, depth, slope=0.010)
    n, ex, ey = frame_of(fl)
    verts = [v.co.copy() for v in fl.verts]
    cen = sum(verts, Vector()) / len(verts)
    hw = (max(v.dot(ex) for v in verts) - min(v.dot(ex) for v in verts)) / 2
    hh = (max(v.dot(ey) for v in verts) - min(v.dot(ey) for v in verts)) / 2
    glass = cp.hull([v - n * 0.001 for v in verts] + [v + n * 0.0115 for v in verts], bevel=0)
    return glass, dict(cen=cen, n=n, ex=ex, ey=ey, hw=hw, hh=hh)




def deck_z(u):
    for (ua, za), (ub, zb) in zip(TOP, TOP[1:]):
        if ub <= u <= ua:
            return zb + (u - ub) / (ua - ub) * (za - zb), Vector(((zb - za) / (ua - ub), 1.0)).normalized()
    return 0.88, Vector((0, 1))


# ---- loft: profile swept along the mitred plan polyline --------------------------------------------------

def _nrm(i):
    d = DIRS[i]
    return Vector((d.y, -d.x))


def loft(i0, i1, prof):
    bm = bmesh.new()
    rings = []
    for i in range(i0, i1 + 1):
        if 0 < i < NSEG:
            na, nb = _nrm(i - 1), _nrm(i)
            m = (na + nb) / (1.0 + na.dot(nb))
        else:
            m = _nrm(0 if i == 0 else NSEG - 1)
        rings.append([bm.verts.new((PATH[i].x + m.x * u, PATH[i].y + m.y * u, z)) for u, z in prof])
    n = len(prof)
    for r in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((rings[r][j], rings[r][k], rings[r + 1][k], rings[r + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cp.do_bevel(bm, 6 * MM)
    return cp._finish(bm)


# ---- local placement: local x = distance along the segment, local y = -u (front = -Y), z up -------------

def L(s, u, z):
    return Vector((s, -u, z))


def place(bm, seg):
    c, s_ = math.cos(PHI[seg]), math.sin(PHI[seg])
    o = PATH[seg]
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * c - y * s_ + o.x, x * s_ + y * c + o.y, z))
    return cp._finish(bm)


def orient(bm, pos, n, spin=0.0):
    """Take a part built around the origin with +Z outward and stand it on a surface with normal n."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(n).normalized())
    M = Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    bm.transform(M)
    return bm


def surf(s, u):
    """Point and outward normal (local) on the top surface at (s, u)."""
    z, n2 = deck_z(u)
    return L(s, u, z), Vector((0, -n2.x, n2.y)).normalized()


def frame_of(face):
    n = face.normal.copy()
    ex = Vector((1, 0, 0))
    ey = n.cross(ex).normalized()
    ex = ey.cross(n).normalized()
    return n, ex, ey


def to_frame(bm, origin, ex, ey, n):
    M = Matrix(((ex.x, ey.x, n.x, origin.x), (ex.y, ey.y, n.y, origin.y), (ex.z, ey.z, n.z, origin.z), (0, 0, 0, 1)))
    bm.transform(M)
    return bm


# ---- screen hood ------------------------------------------------------------------------------------------

def hood(seg, s, wb, zt=1.12, u_back=0.06, u_front=0.36, u_top=0.19, wtaper=0.10):
    zb = 0.76
    wt = wb - wtaper
    pts = [L(s + sx * wb / 2, u_back, zb) for sx in (-1, 1)] + [L(s + sx * wb / 2, u_front, zb) for sx in (-1, 1)] + \
          [L(s + sx * wt / 2, u_back, zt) for sx in (-1, 1)] + [L(s + sx * wt / 2, u_top, zt) for sx in (-1, 1)]
    bm = cp.hull(pts, bevel=6 * MM)
    face = cp.face_facing(bm, (0, -0.9, 0.42))
    fl = cp.pocket(bm, face, 0.030, 0.016, slope=0.012)
    n, ex, ey = frame_of(fl)
    verts = [v.co.copy() for v in fl.verts]
    cen = sum(verts, Vector()) / len(verts)
    hw = (max(v.dot(ex) for v in verts) - min(v.dot(ex) for v in verts)) / 2
    hh = (max(v.dot(ey) for v in verts) - min(v.dot(ey) for v in verts)) / 2
    glass = cp.hull([v - n * 0.001 for v in verts] + [v + n * 0.0115 for v in verts], bevel=0)
    return bm, glass, dict(seg=seg, cen=cen, n=n, ex=ex, ey=ey, hw=hw, hh=hh, face=None)


# ---- display line work (all in the screen plane: a along ex, b along ey) -----------------------------------

def _bar(a, b, w, h, t=0.0026, z=0.0):
    return cp.box((w, h, t), (a, b, z), 0)


def _ring(cx, cy, r, w=0.0035, seg=20):
    path = [(cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), 0) for k in range(seg + 1)]
    return cp.sweep(path, cp.rect_section(w, 0.0026), up=(0, 0, 1))


def _line(x0, y0, x1, y1, w=0.003):
    return cp.sweep([(x0, y0, 0), (x1, y1, 0)], cp.rect_section(w, 0.0026), up=(0, 0, 1))


def ui_radar(hw, hh, rng):
    r = min(hw * 0.62, hh * 0.78)
    cx = -hw * 0.22
    out = [_ring(cx, 0, r), _ring(cx, 0, r * 0.62), _ring(cx, 0, r * 0.3), _line(cx - r, 0, cx + r, 0), _line(cx, -r, cx, r)]
    ang = rng.uniform(0.4, 1.2)
    out.append(_line(cx, 0, cx + r * math.cos(ang), r * math.sin(ang), 0.005))
    for _ in range(3):
        a, d = rng.uniform(0, 6.28), rng.uniform(0.2, 0.9) * r
        out.append(_bar(cx + d * math.cos(a), d * math.sin(a), 0.012, 0.012))
    for k in range(5):
        out.append(_bar(hw * 0.7, hh * 0.6 - k * hh * 0.28, rng.uniform(0.05, 0.12) * hw / 0.2, 0.008))
    return out


def ui_scope(hw, hh, rng):
    out = []
    for k in range(4):
        out.append(_bar(0, -hh * 0.6 + k * hh * 0.4, hw * 1.7, 0.0018))
    ph = rng.uniform(0, 6.28)
    path = [(-hw * 0.85 + 1.7 * hw * k / 40, hh * 0.45 * math.sin(ph + k * 0.55) * (0.5 + 0.5 * math.sin(k * 0.2)), 0) for k in range(41)]
    out.append(cp.sweep(path, cp.rect_section(0.0045, 0.0026), up=(0, 0, 1)))
    for k in range(7):
        out.append(_bar(-hw * 0.8 + k * hw * 0.27, -hh * 0.84, hw * 0.16, rng.uniform(0.01, 0.03)))
    return out


def ui_bars(hw, hh, rng):
    out = [_ring(-hw * 0.45, hh * 0.1, min(hw, hh) * 0.5, 0.004, 16), _ring(-hw * 0.45, hh * 0.1, min(hw, hh) * 0.22, 0.003, 10)]
    for k in range(8):
        hgt = rng.uniform(0.2, 0.9) * hh
        out.append(_bar(hw * 0.12 + k * hw * 0.11, -hh * 0.85 + hgt / 2, hw * 0.07, hgt))
    out.append(_bar(-hw * 0.45, -hh * 0.82, hw * 0.8, 0.008))
    return out


# ---- controls --------------------------------------------------------------------------------------------

def gauge(r, rng):
    """Dial: faceted bezel ring with a pocket, returns (bezel, glass, needle) around the origin, +Z out."""
    bz = cp.cyl(r, -0.004, 0.020, seg=14, r_top=r * 0.94, bevel=1.5 * MM)
    face = cp.face_facing(bz, (0, 0, 1))
    cp.pocket(bz, face, 0.006, 0.012, slope=0.004)
    gl = cp.cyl(r * 0.66, 0.0035, 0.0110, seg=14, bevel=0)
    a = rng.uniform(-2.2, 0.6)
    nd = cp.box((r * 0.52, 0.0035, 0.0032), (r * 0.22, 0, 0.0120), 0)
    nd.transform(Matrix.Rotation(a, 4, "Z"))
    return bz, gl, nd


def key_bank(rows, cols, rng, pitch=0.0185):
    """Plate with a grid of key caps sunk 1 mm; +Z outward. Returns (plate, keys list of (bm, colour index))."""
    w, d = cols * pitch + 0.02, rows * pitch + 0.02
    plate = cp.box((w, d, 0.012), (0, 0, 0.004), 2 * MM)
    keys = []
    for r in range(rows):
        for c in range(cols):
            if rng.random() < 0.08:
                continue
            kw = pitch - 0.003 + (0.0 if rng.random() > 0.15 else pitch * 0.9)
            kh = rng.uniform(0.007, 0.010)
            x = -w / 2 + 0.01 + pitch * (c + 0.5)
            y = -d / 2 + 0.01 + pitch * (r + 0.5)
            keys.append((cp.box((min(kw, pitch * 0.95 * 1.9), pitch - 0.003, kh), (x, y, 0.010 + kh / 2 - 0.001), 1 * MM),
                         0 if rng.random() > 0.22 else (1 if rng.random() > 0.4 else 2)))
    return plate, keys


def toggle(rng, tilt=None):
    t = rng.uniform(-0.45, 0.45) if tilt is None else tilt
    col = cp.cyl(0.0075, -0.002, 0.006, seg=10, r_top=0.0085, bevel=1 * MM)
    lev = cp.cyl(0.0042, 0.0, 0.026, seg=8, r_top=0.0052, bevel=0)
    lev.transform(Matrix.Translation((0, 0, 0.004)) @ Matrix.Rotation(t, 4, "X"))
    return col, lev


# ---- loft: profile swept along the mitred plan polyline --------------------------------------------------

def _nrm(i):
    d = DIRS[i]
    return Vector((d.y, -d.x))


def loft(i0, i1, prof):
    bm = bmesh.new()
    rings = []
    for i in range(i0, i1 + 1):
        if 0 < i < NSEG:
            na, nb = _nrm(i - 1), _nrm(i)
            m = (na + nb) / (1.0 + na.dot(nb))
        else:
            m = _nrm(0 if i == 0 else NSEG - 1)
        rings.append([bm.verts.new((PATH[i].x + m.x * u, PATH[i].y + m.y * u, z)) for u, z in prof])
    n = len(prof)
    for r in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((rings[r][j], rings[r][k], rings[r + 1][k], rings[r + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cp.do_bevel(bm, 6 * MM)
    return cp._finish(bm)


# ---- local placement: local x = distance along the segment, local y = -u (front = -Y), z up -------------

def L(s, u, z):
    return Vector((s, -u, z))


def place(bm, seg):
    c, s_ = math.cos(PHI[seg]), math.sin(PHI[seg])
    o = PATH[seg]
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * c - y * s_ + o.x, x * s_ + y * c + o.y, z))
    return cp._finish(bm)


def orient(bm, pos, n, spin=0.0):
    """Take a part built around the origin with +Z outward and stand it on a surface with normal n."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(n).normalized())
    M = Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    bm.transform(M)
    return bm


def surf(s, u):
    """Point and outward normal (local) on the top surface at (s, u)."""
    z, n2 = deck_z(u)
    return L(s, u, z), Vector((0, -n2.x, n2.y)).normalized()


def frame_of(face):
    n = face.normal.copy()
    ex = Vector((1, 0, 0))
    ey = n.cross(ex).normalized()
    ex = ey.cross(n).normalized()
    return n, ex, ey


def to_frame(bm, origin, ex, ey, n):
    M = Matrix(((ex.x, ey.x, n.x, origin.x), (ex.y, ey.y, n.y, origin.y), (ex.z, ey.z, n.z, origin.z), (0, 0, 0, 1)))
    bm.transform(M)
    return bm


# ---- screen hood ------------------------------------------------------------------------------------------

def hood(seg, s, wb, zt=1.12, u_back=0.06, u_front=0.36, u_top=0.19, wtaper=0.10):
    zb = 0.76
    wt = wb - wtaper
    pts = [L(s + sx * wb / 2, u_back, zb) for sx in (-1, 1)] + [L(s + sx * wb / 2, u_front, zb) for sx in (-1, 1)] + \
          [L(s + sx * wt / 2, u_back, zt) for sx in (-1, 1)] + [L(s + sx * wt / 2, u_top, zt) for sx in (-1, 1)]
    bm = cp.hull(pts, bevel=6 * MM)
    face = cp.face_facing(bm, (0, -0.9, 0.42))
    fl = cp.pocket(bm, face, 0.030, 0.016, slope=0.012)
    n, ex, ey = frame_of(fl)
    verts = [v.co.copy() for v in fl.verts]
    cen = sum(verts, Vector()) / len(verts)
    hw = (max(v.dot(ex) for v in verts) - min(v.dot(ex) for v in verts)) / 2
    hh = (max(v.dot(ey) for v in verts) - min(v.dot(ey) for v in verts)) / 2
    glass = cp.hull([v - n * 0.001 for v in verts] + [v + n * 0.0115 for v in verts], bevel=0)
    return bm, glass, dict(seg=seg, cen=cen, n=n, ex=ex, ey=ey, hw=hw, hh=hh, face=None)


# ---- display line work (all in the screen plane: a along ex, b along ey) -----------------------------------

def _bar(a, b, w, h, t=0.0026, z=0.0):
    return cp.box((w, h, t), (a, b, z), 0)


def _ring(cx, cy, r, w=0.0035, seg=20):
    path = [(cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), 0) for k in range(seg + 1)]
    return cp.sweep(path, cp.rect_section(w, 0.0026), up=(0, 0, 1))


def _line(x0, y0, x1, y1, w=0.003):
    return cp.sweep([(x0, y0, 0), (x1, y1, 0)], cp.rect_section(w, 0.0026), up=(0, 0, 1))


def ui_radar(hw, hh, rng):
    r = min(hw * 0.62, hh * 0.78)
    cx = -hw * 0.22
    out = [_ring(cx, 0, r), _ring(cx, 0, r * 0.62), _ring(cx, 0, r * 0.3), _line(cx - r, 0, cx + r, 0), _line(cx, -r, cx, r)]
    ang = rng.uniform(0.4, 1.2)
    out.append(_line(cx, 0, cx + r * math.cos(ang), r * math.sin(ang), 0.005))
    for _ in range(3):
        a, d = rng.uniform(0, 6.28), rng.uniform(0.2, 0.9) * r
        out.append(_bar(cx + d * math.cos(a), d * math.sin(a), 0.012, 0.012))
    for k in range(5):
        out.append(_bar(hw * 0.7, hh * 0.6 - k * hh * 0.28, rng.uniform(0.05, 0.12) * hw / 0.2, 0.008))
    return out


def ui_scope(hw, hh, rng):
    out = []
    for k in range(4):
        out.append(_bar(0, -hh * 0.6 + k * hh * 0.4, hw * 1.7, 0.0018))
    ph = rng.uniform(0, 6.28)
    path = [(-hw * 0.85 + 1.7 * hw * k / 40, hh * 0.45 * math.sin(ph + k * 0.55) * (0.5 + 0.5 * math.sin(k * 0.2)), 0) for k in range(41)]
    out.append(cp.sweep(path, cp.rect_section(0.0045, 0.0026), up=(0, 0, 1)))
    for k in range(7):
        out.append(_bar(-hw * 0.8 + k * hw * 0.27, -hh * 0.84, hw * 0.16, rng.uniform(0.01, 0.03)))
    return out


def ui_bars(hw, hh, rng):
    out = [_ring(-hw * 0.45, hh * 0.1, min(hw, hh) * 0.5, 0.004, 16), _ring(-hw * 0.45, hh * 0.1, min(hw, hh) * 0.22, 0.003, 10)]
    for k in range(8):
        hgt = rng.uniform(0.2, 0.9) * hh
        out.append(_bar(hw * 0.12 + k * hw * 0.11, -hh * 0.85 + hgt / 2, hw * 0.07, hgt))
    out.append(_bar(-hw * 0.45, -hh * 0.82, hw * 0.8, 0.008))
    return out


# ---- controls --------------------------------------------------------------------------------------------

def gauge(r, rng):
    """Dial: faceted bezel ring with a pocket, returns (bezel, glass, needle) around the origin, +Z out."""
    bz = cp.cyl(r, -0.004, 0.020, seg=14, r_top=r * 0.94, bevel=1.5 * MM)
    face = cp.face_facing(bz, (0, 0, 1))
    cp.pocket(bz, face, 0.006, 0.012, slope=0.004)
    gl = cp.cyl(r * 0.66, 0.0035, 0.0110, seg=14, bevel=0)
    a = rng.uniform(-2.2, 0.6)
    nd = cp.box((r * 0.52, 0.0035, 0.0032), (r * 0.22, 0, 0.0120), 0)
    nd.transform(Matrix.Rotation(a, 4, "Z"))
    return bz, gl, nd


def key_bank(rows, cols, rng, pitch=0.0185):
    """Plate with a grid of key caps sunk 1 mm; +Z outward. Returns (plate, keys list of (bm, colour index))."""
    w, d = cols * pitch + 0.02, rows * pitch + 0.02
    plate = cp.box((w, d, 0.012), (0, 0, 0.004), 2 * MM)
    keys = []
    for r in range(rows):
        for c in range(cols):
            if rng.random() < 0.08:
                continue
            kw = pitch - 0.003 + (0.0 if rng.random() > 0.15 else pitch * 0.9)
            kh = rng.uniform(0.007, 0.010)
            x = -w / 2 + 0.01 + pitch * (c + 0.5)
            y = -d / 2 + 0.01 + pitch * (r + 0.5)
            keys.append((cp.box((min(kw, pitch * 0.95 * 1.9), pitch - 0.003, kh), (x, y, 0.010 + kh / 2 - 0.001), 1 * MM),
                         0 if rng.random() > 0.22 else (1 if rng.random() > 0.4 else 2)))
    return plate, keys


def toggle(rng, tilt=None):
    t = rng.uniform(-0.45, 0.45) if tilt is None else tilt
    col = cp.cyl(0.0075, -0.002, 0.006, seg=10, r_top=0.0085, bevel=1 * MM)
    lev = cp.cyl(0.0042, 0.0, 0.026, seg=8, r_top=0.0052, bevel=0)
    lev.transform(Matrix.Translation((0, 0, 0.004)) @ Matrix.Rotation(t, 4, "X"))
    return col, lev


def build():
    P = cp.Prop("prop_bridge_console_angled", seed=23, size_mm=(1600, 660, 1240), ao_dist=0.12,
                required=["dash_l", "dash_c", "dash_r", "leg_l", "leg_r", "knee_panel", "glass_dash_c", "ui",
                          "stick_base", "stick_grip", "throttle_plate", "throttle_knob_l", "gauges"])
    lips = {"dash_l": 0.075, "dash_c": 0.035, "dash_r": 0.09}
    ui_all, names = [], []
    uis = {"dash_l": ui_bars, "dash_c": ui_scope, "dash_r": ui_radar}
    for i, (name, (x0, x1, prof)) in enumerate(SECT.items()):
        bm = ext(x0, x1, prof)
        gl, fr = screen_in(bm, lips[name])
        rng = cp.random.Random(11 + i)
        uim = cp.merge(uis[name](fr["hw"] * 0.92, fr["hh"] * 0.9, rng))
        to_frame(uim, fr["cen"] + fr["n"] * 0.0115, fr["ex"], fr["ey"], fr["n"])
        ui_all.append(uim)
        P.add("glass_" + name, gl, "glass_dark", attach=[name], emit=0.35, min_thick=3 * MM, ao=False)
        P.add(name, bm, "putty", root=(name == "dash_c"), attach=[] if name == "dash_c" else ["dash_c"], wear=0.35, min_thick=2 * MM)  # concave end caps: centroid falls outside the face, so the ray test reads a false thin wall
        names.append(name)
    P.add("ui", cp.merge(ui_all), "screen_teal", attach=["glass_dash_l", "glass_dash_c", "glass_dash_r"], emit=5.0, min_thick=0.25 * MM, ao=False)

    # ---- legs, plinths and the recessed knee panel (lower body stays straight)
    for nm, x0, x1 in (("leg_l", 0.05, 0.41), ("leg_r", 1.17, 1.55)):
        leg = cp.merge([cp.box((x1 - x0, 0.40, 0.66), ((x0 + x1) / 2, -0.28, 0.33), 4 * MM),
                        cp.box((x1 - x0 + 0.04, 0.44, 0.07), ((x0 + x1) / 2, -0.28, 0.035), 4 * MM)])
        P.add(nm, leg, "putty", attach=["dash_l" if nm == "leg_l" else "dash_r"], wear=0.25, min_thick=20 * MM)
        if nm == "leg_r":
            pn = cp.box((x1 - x0 - 0.10, 0.014, 0.40), ((x0 + x1) / 2, -0.485, 0.34), 3 * MM)
            cp.pocket(pn, cp.face_facing(pn, (0, -1, 0)), 0.02, 0.006, slope=0.006)
            P.add(nm + "_panel", pn, "panel_dark", attach=[nm], wear=0.25, min_thick=6 * MM)
    kp = cp.box((0.78, 0.06, 0.58), (0.78, -0.12, 0.34), 4 * MM)
    cp.pocket(kp, cp.face_facing(kp, (0, -1, 0)), 0.04, 0.008, slope=0.008)
    P.add("knee_panel", kp, "panel_dark", attach=["dash_c", "leg_l", "leg_r"], wear=0.2, min_thick=10 * MM)
    vr = []
    for k in range(7):
        vr.append(cp.box((0.26, 0.010, 0.0055), (0.23, -0.484, 0.16 + k * 0.045), 0.6 * MM))
    vr.append(cp.box((0.29, 0.012, 0.014), (0.23, -0.484, 0.145), 1 * MM))
    vr.append(cp.box((0.29, 0.012, 0.014), (0.23, -0.484, 0.145 + 7 * 0.045), 1 * MM))
    P.add("vents", cp.merge(vr), "panel_dark", attach=["leg_l"], min_thick=0.5 * MM)

    # ---- controls sit on the shelves (flat strip in front of the screens)
    for sec, s_, t_, rows, cols, sd, tag in (("dash_l", 0.14, 0.5, 3, 4, 41, "l"), ("dash_c", 0.77, 0.45, 2, 4, 42, "c"),
                                             ("dash_r", 1.50, 0.62, 2, 2, 43, "r")):
        pl, ks = key_bank(rows, cols, cp.random.Random(sd))
        p, nrm = ep(SHELF[sec], s_, t_)
        orient(pl, p, nrm)
        ka, kb, kc = [], [], []
        for k, col in ks:
            orient(k, p, nrm)
            (ka, kb, kc)[col].append(k)
        P.add("key_plate_" + tag, pl, "panel_dark", attach=[sec], wear=0.25, min_thick=0.5 * MM)
        if ka:
            P.add("keys_" + tag, cp.merge(ka), "keycap", attach=["key_plate_" + tag], wear=0.3, min_thick=0.5 * MM)
        if kb:
            P.add("keys_dark_" + tag, cp.merge(kb), "keycap_dark", attach=["key_plate_" + tag], min_thick=3 * MM)
        if kc:
            P.add("keys_lit_" + tag, cp.merge(kc), "amber", attach=["key_plate_" + tag], emit=2.5, min_thick=3 * MM)

    rt = cp.random.Random(77)
    s0, n_t = 1.30, 3
    p, nrm = ep(SHELF["dash_r"], s0, 0.4)
    pt = cp.box((0.035 * n_t + 0.02, 0.05, 0.012), (0, 0, 0.004), 2 * MM)
    orient(pt, p, nrm)
    tc, tl = [], []
    for k in range(n_t):
        col, lev = toggle(rt)
        for m in (col, lev):
            m.transform(Matrix.Translation(((k - (n_t - 1) / 2) * 0.035, rt.uniform(-0.004, 0.004), 0.006)))
            orient(m, p, nrm)
        tc.append(col)
        tl.append(lev)
    P.add("toggle_plates", pt, "panel_dark", attach=["dash_r"], wear=0.2, min_thick=5 * MM)
    P.add("toggle_collars", cp.merge(tc), "bolt", attach=["toggle_plates"], min_thick=2 * MM)
    P.add("toggle_levers", cp.merge(tl), "bare", attach=["toggle_collars"], wear=0.5, min_thick=2 * MM)
    gd = cp.merge([cp.box((0.038, 0.030, 0.004), (0, 0, 0.038), 0.6 * MM),
                   cp.box((0.004, 0.030, 0.038), (-0.017, 0, 0.018), 0.6 * MM), cp.box((0.004, 0.030, 0.038), (0.017, 0, 0.018), 0.6 * MM)])
    gp, gn = ep(SHELF["dash_r"], s0 + 0.035, 0.4)
    orient(gd, gp, gn)
    P.add("guard", gd, "red_paint", attach=["toggle_plates"], min_thick=0.9 * MM)

    # dials on the faces: above the small left screen, below the right screen
    rr = cp.random.Random(31)
    gb, gg, gnd = [], [], []
    for sec, s, t, r in (("dash_l", 0.23, 0.90, 0.028), ("dash_r", 1.36, 0.10, 0.026), ("dash_r", 1.45, 0.10, 0.021)):
        p, nrm = ep(FACE[sec], s, t)
        b, g, nd = gauge(r, rr)
        for m in (b, g, nd):
            orient(m, p, nrm)
        gb.append(b); gg.append(g); gnd.append(nd)
    P.add("gauges", cp.merge(gb), "trim", attach=["dash_l", "dash_r"], wear=0.3, min_thick=0.25 * MM)
    P.add("gauge_glass", cp.merge(gg), "glass_dark", attach=["gauges"], emit=0.6, min_thick=3 * MM, ao=False)
    P.add("gauge_needles", cp.merge(gnd), "led_red", attach=["gauge_glass"], emit=3.0, min_thick=1.2 * MM, ao=False)

    # ---- throttle (centre right): plate with three real slots
    p, nrm = ep(SHELF["dash_c"], 1.00, 0.5)
    base = cp.box((0.130, 0.130, 0.008), (0, 0, 0.002), 2 * MM)
    ribs = [cp.box((0.020, 0.130, 0.014), (x, 0, 0.007), 1 * MM) for x in (-0.055, 0.0, 0.055)]
    ribs += [cp.box((0.130, 0.014, 0.014), (0, y, 0.007), 1 * MM) for y in (-0.058, 0.058)]
    plate = cp.merge([base] + ribs)
    orient(plate, p, nrm)
    P.add("throttle_plate", plate, "panel_dark", attach=["dash_c"], wear=0.25, min_thick=0.5 * MM)
    for tag, (x, y) in (("l", (-0.0275, -0.02)), ("r", (0.0275, 0.02))):
        sl = cp.box((0.022, 0.030, 0.014), (x, y, 0.006), 1.2 * MM)
        st = cp.cyl(0.0055, 0.004, 0.050, seg=8, bevel=0, center=(x, y))
        kn = cp.cyl(0.0155, 0.044, 0.070, seg=10, r_top=0.0125, bevel=2 * MM, center=(x, y))
        for m in (sl, st, kn):
            orient(m, p, nrm)
        P.add("throttle_slider_" + tag, sl, "bare", attach=["throttle_plate"], wear=0.4, min_thick=5 * MM)
        P.add("throttle_stem_" + tag, st, "bolt", attach=["throttle_slider_" + tag], min_thick=4 * MM)
        P.add("throttle_knob_" + tag, kn, "red_paint", attach=["throttle_stem_" + tag], wear=0.5, min_thick=8 * MM)

    # ---- stick (centre left)
    p, nrm = ep(SHELF["dash_c"], 0.58, 0.5)
    sb = cp.cyl(0.065, -0.004, 0.016, seg=8, r_top=0.058, bevel=2 * MM)
    P.add("stick_base", orient(sb, p, nrm), "machine", attach=["dash_c"], wear=0.3, min_thick=10 * MM)
    boot = cp.lathe([(0, 0.014), (0.046, 0.014), (0.040, 0.028, 1), (0.024, 0.058), (0, 0.058)], seg=12)
    P.add("stick_boot", orient(boot, p, nrm), "cable", attach=["stick_base"], min_thick=10 * MM)
    stk = cp.cyl(0.0135, 0.040, 0.130, seg=8, bevel=0)
    stk.transform(Matrix.Rotation(0.10, 4, "X"))
    P.add("stick_shaft", orient(stk, p, nrm), "bolt", attach=["stick_boot"], min_thick=8 * MM)
    grip = cp.cyl(0.021, 0.110, 0.195, seg=8, r_top=0.0175, bevel=3 * MM)
    grip.transform(Matrix.Rotation(0.12, 4, "X"))
    P.add("stick_grip", orient(grip, p, nrm), "machine", attach=["stick_shaft"], wear=0.5, min_thick=10 * MM)
    trig = cp.box((0.012, 0.012, 0.026), (0, -0.021, 0.150), 1.2 * MM)
    trig.transform(Matrix.Rotation(0.12, 4, "X"))
    hat = cp.cyl(0.009, 0.185, 0.206, seg=8, bevel=1 * MM)
    hat.transform(Matrix.Rotation(0.12, 4, "X"))
    P.add("stick_trigger", orient(trig, p, nrm), "red_paint", attach=["stick_grip"], min_thick=5 * MM)
    P.add("stick_hat", orient(hat, p, nrm), "keycap", attach=["stick_grip"], min_thick=4 * MM)

    for o in P.parts.values():
        o.data.transform(Matrix.Translation((-WIDTH / 2, 0, 0)))
    P.focus = [("screen", (0.12, -0.27, 1.05), 0.40), ("stick", (-0.22, -0.50, 0.95), 0.22), ("throttle", (0.20, -0.50, 0.90), 0.18)]
    return P
