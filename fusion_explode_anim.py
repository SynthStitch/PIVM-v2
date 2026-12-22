"""Exploded-view loop for the pivm Fusion doc, non-destructive: draws custom-graphics copies of the visible
bodies, hides the originals, moves the copies in stages, saves one PNG per frame, then puts everything back
(timeline untouched). Paste into the Fusion MCP script runner; set OUT/FRAMES below. Frames -> GIF: make_gif.py
ponytail: offsets are hand-picked per group, not from joints (the design is single-component, no joints)."""
import adsk.core, adsk.fusion, math, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'renders', 'explode')   # what make_gif.py reads
FRAMES = 72          # one full assemble -> explode -> assemble cycle
W, H = 900, 700
ONLY = None          # e.g. 0.5 to render a single test frame at that phase

# group: (explode offset cm (x,y,z), stage start, stage end) - stages are fractions of the explode half-cycle
GROUPS = {
    'bezel': ((0, -9, 0), 0.00, 0.45),
    'lcd':   ((0, -5, 0), 0.15, 0.60),
    'back':  ((0, 7, 0), 0.25, 0.70),
    'fan':   ((0, 11, 0), 0.40, 0.85),
    'side':  ((6, 0, 0), 0.50, 0.95),
    'plq':   ((9, 0, 0), 0.55, 1.00),
    'shell': ((0, 0, 0), 0, 1),
}
NAMED = {'BezelFrame': 'bezel', 'Body930': 'bezel', 'LCD_7in_ref': 'lcd', 'pcb_LCD_hdmi': 'lcd',
         'BackCover': 'back', 'FanGuard': 'fan', 'SideFrameR': 'side', 'Handle_R': 'side',
         'Plq_Orange_R': 'plq', 'Plq_Spec_R': 'plq', 'Monitor': 'shell'}
SKIP = ('FuseCover', 'HandlePegs', 'MagnetSleeves')   # print-plate parts parked beside the case


def group_of(b):
    if b.name in NAMED: return NAMED[b.name]
    bb = b.boundingBox; x = (bb.minPoint.x + bb.maxPoint.x) / 2; y = (bb.minPoint.y + bb.maxPoint.y) / 2
    if y < 0.3: return 'bezel'                 # front decals ride on the bezel
    if y > 13.1: return 'back'                 # rear decals ride on the back cover
    if x > 10.2: return 'plq' if b.name.startswith('inlay_Plq') else 'side'
    return 'shell'


def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def run(_context: str):
    app = adsk.core.Application.get(); vp = app.activeViewport
    d = adsk.fusion.Design.cast(app.activeProduct); root = d.rootComponent
    os.makedirs(OUT, exist_ok=True)
    bodies = [b for b in root.bRepBodies if b.isVisible and not b.name.startswith(SKIP)]
    hidden_extra = [b for b in root.bRepBodies if b.isVisible and b.name.startswith(SKIP)]
    cg = root.customGraphicsGroups.add()
    items = []
    for b in bodies:
        g = cg.addBRepBody(b)
        if b.appearance: g.color = adsk.fusion.CustomGraphicsAppearanceColorEffect.create(b.appearance)
        items.append((g, GROUPS[group_of(b)]))
    cam0 = vp.camera
    try:
        for b in bodies + hidden_extra: b.isLightBulbOn = False
        cam = vp.camera
        cam.isSmoothTransition = False
        cam.target = adsk.core.Point3D.create(2, 6.5, 9)
        cam.eye = adsk.core.Point3D.create(2 + 230, 6.5 - 330, 9 + 170)
        cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
        cam.isFitView = False; cam.viewExtents = 48
        vp.camera = cam
        phases = [ONLY] if ONLY is not None else [i / FRAMES for i in range(FRAMES)]
        for i, p in enumerate(phases):
            t = min(1, 1.25 * (1 - abs(2 * p - 1)))           # 0 -> 1 -> 0 with a short hold at full explode
            for g, (off, s, e) in items:
                k = ease((t - s) / (e - s))
                m = adsk.core.Matrix3D.create()
                m.translation = adsk.core.Vector3D.create(off[0] * k, off[1] * k, off[2] * k)
                g.transform = m
            vp.refresh(); adsk.doEvents()
            vp.saveAsImageFile(os.path.join(OUT, 'f%03d.png' % i), W, H)
    finally:
        cg.deleteMe()
        for b in bodies + hidden_extra: b.isLightBulbOn = True
        vp.camera = cam0; vp.refresh()
    print('frames', len(phases), 'bodies', len(items), OUT)
