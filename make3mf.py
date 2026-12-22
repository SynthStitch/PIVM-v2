import struct, zipfile, sys, os
import numpy as np

# Bambu Studio filament slots on the A1 + AMS (PETG)
SLOT = {'white': 1, 'gray': 2, 'orange': 3, 'black': 4}
# embedded project filament list so Bambu opens every file with the right colours (A1 + AMS lite, Generic PETG)
PROJECT_FILAMENTS = [('white', '#FFFFFF'), ('gray', '#D3B7A7'), ('orange', '#FF6A13'), ('black', '#000000')]

def project_settings_json():
    import json
    n = len(PROJECT_FILAMENTS)
    return json.dumps({
        'printer_settings_id': 'Bambu Lab A1 0.4 nozzle', 'printer_model': 'Bambu Lab A1', 'nozzle_diameter': ['0.4'],
        'print_settings_id': '0.20mm Standard @BBL A1',
        'filament_settings_id': ['Generic PETG @BBL A1'] * n, 'filament_type': ['PETG'] * n,
        'filament_colour': [c for _, c in PROJECT_FILAMENTS], 'filament_ids': ['GFG99'] * n,
        'from': 'project', 'name': 'project_settings', 'version': '02.00.00.00'}, indent=4)

def read_stl(path):
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    if 84 + n * 50 == len(data):
        a = np.frombuffer(data, dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]), count=n, offset=84)
        return a['v'].reshape(-1, 3).astype(np.float64)
    pts = [list(map(float, l.split()[1:4])) for l in data.decode(errors='ignore').splitlines() if l.strip().startswith('vertex')]
    return np.array(pts, dtype=np.float64)

def mesh_xml(tri_pts, oid):
    v, idx = np.unique(np.round(tri_pts, 5), axis=0, return_inverse=True)
    t = idx.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    vs = ''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in v)
    ts = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(r) for r in t)
    return '<object id="%d" type="model"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (oid, vs, ts), len(t)

def main(out, name, bed, parts):          # parts: [(stl, part_name, extruder)]
    meshes = [read_stl(p) for p, _, _ in parts]
    allp = np.vstack(meshes)
    span = allp.max(0) - allp.min(0)
    scale = 1.0                                          # STLs are mm
    meshes = [m * scale for m in meshes]
    R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # rotate +90 about X: model front face (y=0) -> bed
    meshes = [m @ R.T for m in meshes]
    allp = np.vstack(meshes); lo, hi = allp.min(0), allp.max(0)
    off = np.array([bed / 2 - (lo[0] + hi[0]) / 2, bed / 2 - (lo[1] + hi[1]) / 2, -lo[2]])
    meshes = [m + off for m in meshes]
    objs, comps, cfg_parts = [], [], []
    for i, (m, (_, pname, ext)) in enumerate(zip(meshes, parts), start=1):
        x, nt = mesh_xml(m, i); objs.append(x)
        comps.append('<component objectid="%d"/>' % i)
        cfg_parts.append('<part id="%d" subtype="normal_part"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/></part>' % (i, pname, ext))
        print(pname, 'triangles', nt, 'extruder', ext)
    pid = len(parts) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Title">%s</metadata><resources>%s<object id="%d" type="model"><components>%s</components></object></resources>'
             '<build><item objectid="%d"/></build></model>') % (name, ''.join(objs), pid, ''.join(comps), pid)
    cfg = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="%d"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/>%s</object></config>'
           % (pid, name, parts[0][2], ''.join(cfg_parts)))
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct); z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model); z.writestr('Metadata/model_settings.config', cfg); z.writestr('Metadata/project_settings.config', project_settings_json())
    sz = hi - lo
    print('footprint %.1f x %.1f, height %.1f mm' % tuple(sz), '->', out, os.path.getsize(out) // 1024, 'KB')

if __name__ == '__main__':
    d = sys.argv[1]
    main(os.path.join(d, 'PIVM_shell_multicolor.3mf'), 'PIVM shell', 256.0,
         [(os.path.join(d, 'shell__gray.stl'), 'shell (gray)', SLOT['gray']),
          (os.path.join(d, 'shell__black_wordmark.stl'), 'wordmark (black)', SLOT['black']),
          (os.path.join(d, 'shell__orange_stripe.stl'), 'stripe (orange)', SLOT['orange'])])


# ---------- multi-object builds (several separate parts on one plate) ----------
ROT = {'flat': np.eye(3), 'flip': np.diag([1.0, -1.0, -1.0]), 'back_down': np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), 'front_down': np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float),   # model -Y face on bed
       'posx_down': np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float),    # model +X face on bed
       'negx_down': np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)}    # model -X face on bed

def main_multi(out, bed, objects, gap=8.0):
    """objects: [(name, rot_key, [(stl, part_name, extruder), ...])] -> one 3MF, objects laid out in rows."""
    res_xml, build, cfg, oid = [], [], [], 1
    placed = []
    for name, rk, parts in objects:
        ms = [read_stl(p) for p, _, _ in parts]
        sc = 1.0  # STLs are mm
        ms = [(m * sc) @ ROT[rk].T for m in ms]
        lo = np.vstack(ms).min(0); ms = [m - lo for m in ms]
        placed.append((name, ms, parts, np.vstack(ms).max(0)))
    x = y = row_h = 0.0
    total = []
    for name, ms, parts, size in placed:
        if x + size[0] > bed - 10 and x > 0: x, y, row_h = 0.0, y + row_h + gap, 0.0
        total.append((name, ms, parts, np.array([x, y, 0.0])))
        x += size[0] + gap; row_h = max(row_h, size[1])
    span = np.array([max(t[3][0] + (np.vstack(t[1]).max(0))[0] for t in total), max(t[3][1] + (np.vstack(t[1]).max(0))[1] for t in total)])
    centre = np.array([(bed - span[0]) / 2, (bed - span[1]) / 2, 0.0])
    for name, ms, parts, off in total:
        comp_ids, cfg_parts = [], []
        for m, (_, pname, ext) in zip(ms, parts):
            xml, nt = mesh_xml(m + off + centre, oid); res_xml.append(xml); comp_ids.append(oid)
            cfg_parts.append('<part id="%d" subtype="normal_part"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/></part>' % (oid, pname, ext))
            oid += 1
        res_xml.append('<object id="%d" type="model"><components>%s</components></object>' % (oid, ''.join('<component objectid="%d"/>' % i for i in comp_ids)))
        build.append('<item objectid="%d"/>' % oid)
        cfg.append('<object id="%d"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/>%s</object>' % (oid, name, parts[0][2], ''.join(cfg_parts)))
        oid += 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<resources>%s</resources><build>%s</build></model>') % (''.join(res_xml), ''.join(build))
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct); z.writestr('_rels/.rels', rels); z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', '<?xml version="1.0" encoding="UTF-8"?>\n<config>%s</config>' % ''.join(cfg)); z.writestr('Metadata/project_settings.config', project_settings_json())
    print(out, len(total), 'objects', os.path.getsize(out) // 1024, 'KB')
