"""Encoder knob in the style of the user's 'middle' EDC paracord bead (Test_EDC_beads.3mf):
stacked ridge bands with round grooves + vertical notches, rounded ends, plain Ø6.0 through-bore
(same bore as the bead, which already fits the encoder shaft). Widened to a real knob.
python make_knob.py [OD mm] [height mm]  -> knob_OD.stl"""
import sys, struct, numpy as np

OD = float(sys.argv[1]) if len(sys.argv) > 1 else 22.0
HT = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
BORE = 6.0                      # keep: measured r = 3.00 on the bead
R = OD / 2
PITCH, GROOVE_W, GROOVE_D = 3.0, 1.0, 1.0      # bead: 3 mm band pitch, ~1 mm round grooves
NOTCH_D = 0.57 * OD / 12 if OD < 16 else 0.8   # bead: 0.57 deep at Ø12
N = max(10, round(10 * OD / 12))               # keep the bead's notch spacing
NOTCH_W = 0.33                                 # notch = 1/3 of a tooth period (bead profile)
FILLET, CHAMFER = 1.0, 0.4

def radius(th, z):
    # horizontal round grooves, centred between bands (bead: grooves at z = 3, 6, 9, 12)
    n_g = round(HT / PITCH) - 1
    centres = HT / 2 + (np.arange(n_g) - (n_g - 1) / 2) * PITCH
    d = np.min(np.abs(z[..., None] - centres), axis=-1) / GROOVE_W
    r = R - GROOVE_D * np.sqrt(np.clip(1 - d ** 2, 0, 1))
    # vertical round notches
    ph = (th * N / (2 * np.pi)) % 1.0 - 0.5
    q = ph / (NOTCH_W / 2)
    r = np.minimum(r, R - NOTCH_D * np.sqrt(np.clip(1 - q ** 2, 0, 1)))
    # rounded top/bottom edges
    e = np.minimum(z, HT - z)
    f = np.where(e < FILLET, FILLET - np.sqrt(np.clip(FILLET ** 2 - (FILLET - e) ** 2, 0, None)), 0)
    return r - f

NT, NZ = 540, 151                 # 0.13 mm at the rim, 0.1 mm layers
th = np.linspace(0, 2 * np.pi, NT, endpoint=False); z = np.linspace(0, HT, NZ)
TH, Z = np.meshgrid(th, z)
RO = radius(TH, Z)
e = np.minimum(Z, HT - Z); RI = BORE / 2 + np.clip(CHAMFER - e, 0, None)   # 0.4 lead-in chamfer at both ends

def ring_quads(rr, outward):
    P = np.stack([rr * np.cos(TH), rr * np.sin(TH), Z], -1)
    a, b = P[:-1, :], P[1:, :]
    a2, b2 = np.roll(a, -1, 1), np.roll(b, -1, 1)
    t1, t2 = np.stack([a, a2, b2], -2), np.stack([a, b2, b], -2)
    T = np.concatenate([t1.reshape(-1, 3, 3), t2.reshape(-1, 3, 3)])
    return T if outward else T[:, ::-1]

def cap(k, up):
    o = np.stack([RO[k] * np.cos(th), RO[k] * np.sin(th), np.full(NT, z[k])], -1)
    i = np.stack([RI[k] * np.cos(th), RI[k] * np.sin(th), np.full(NT, z[k])], -1)
    o2, i2 = np.roll(o, -1, 0), np.roll(i, -1, 0)
    T = np.concatenate([np.stack([i, o, o2], 1), np.stack([i, o2, i2], 1)])
    return T if up else T[:, ::-1]

tris = np.concatenate([ring_quads(RO, True), ring_quads(RI, False), cap(-1, True), cap(0, False)])
nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
out = 'knob_%g.stl' % OD
with open(out, 'wb') as fh:
    fh.write(b'PIVM encoder knob'.ljust(80, b' ')); fh.write(struct.pack('<I', len(tris)))
    rec = np.zeros(len(tris), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'] = nrm; rec['v'] = tris; fh.write(rec.tobytes())
# self-check: watertight (every edge used twice), outward normals (positive volume), bore kept
from collections import Counter
q = np.round(tris, 5).reshape(-1, 3); _, inv = np.unique(q, axis=0, return_inverse=True); f = inv.reshape(-1, 3)
E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
_, cnt = np.unique(E, axis=0, return_counts=True)
vol = np.einsum('ij,ij->i', tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6
assert (cnt == 2).all(), 'not manifold'; assert vol > 0
assert abs(RI[NZ // 2, 0] * 2 - BORE) < 1e-9
print('%s: OD %.1f, H %.1f, bore %.1f, %d notches, %d tris, vol %.0f mm3' % (out, OD, HT, BORE, N, len(tris), vol))
