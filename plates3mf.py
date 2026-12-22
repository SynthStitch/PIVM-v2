"""One Bambu Studio project (.3mf) with several build plates. Uses make3mf helpers."""
import math, os, zipfile
import numpy as np
from make3mf import read_stl, mesh_xml, project_settings_json, ROT


def _layout(objects, bed, gap=8.0):
    placed = []
    for name, rk, parts in objects:
        ms = [read_stl(p) for p, _, _ in parts]
        sc = 1.0  # STLs are mm   # Fusion may write cm
        ms = [(m * sc) @ ROT[rk].T for m in ms]
        lo = np.vstack(ms).min(0)
        ms = [m - lo for m in ms]
        placed.append((name, ms, parts, np.vstack(ms).max(0)))
    x = y = row_h = 0.0
    out = []
    for name, ms, parts, size in placed:
        if x + size[0] > bed - 10 and x > 0:
            x, y, row_h = 0.0, y + row_h + gap, 0.0
        out.append((name, ms, parts, np.array([x, y, 0.0])))
        x += size[0] + gap
        row_h = max(row_h, size[1])
    span_x = max(o[3][0] + np.vstack(o[1]).max(0)[0] for o in out)
    span_y = max(o[3][1] + np.vstack(o[1]).max(0)[1] for o in out)
    c = np.array([(bed - span_x) / 2, (bed - span_y) / 2, 0.0])
    return [(n, ms, parts, off + c) for n, ms, parts, off in out]


def main_plates(out, bed, plates):
    """plates: [(plate_name, [(obj_name, rot_key, [(stl, part_name, extruder), ...]), ...]), ...]"""
    cols = int(math.ceil(math.sqrt(len(plates))))
    stride = bed * 1.2                                   # Bambu lays plates out with a 1/5 gap
    res, build, cfg, plate_xml, oid = [], [], [], [], 1
    for pi, (pname, objects) in enumerate(plates):
        poff = np.array([(pi % cols) * stride, -(pi // cols) * stride, 0.0])
        inst = []
        for name, ms, parts, off in _layout(objects, bed):
            comp, cparts = [], []
            for m, (_, part, ext) in zip(ms, parts):
                xml, _n = mesh_xml(m + off + poff, oid)
                res.append(xml); comp.append(oid)
                cparts.append('<part id="%d" subtype="normal_part"><metadata key="name" value="%s"/>'
                              '<metadata key="extruder" value="%d"/></part>' % (oid, part, ext))
                oid += 1
            res.append('<object id="%d" type="model"><components>%s</components></object>'
                       % (oid, ''.join('<component objectid="%d"/>' % i for i in comp)))
            build.append('<item objectid="%d"/>' % oid)
            cfg.append('<object id="%d"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/>%s</object>'
                       % (oid, name, parts[0][2], ''.join(cparts)))
            inst.append(oid)
            oid += 1
        plate_xml.append('<plate><metadata key="plater_id" value="%d"/><metadata key="plater_name" value="%s"/>'
                         '<metadata key="locked" value="false"/>%s</plate>' % (
                             pi + 1, pname,
                             ''.join('<model_instance><metadata key="object_id" value="%d"/><metadata key="instance_id" value="0"/>'
                                     '<metadata key="identify_id" value="%d"/></model_instance>' % (o, 1000 + o) for o in inst)))
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<resources>%s</resources><build>%s</build></model>') % (''.join(res), ''.join(build))
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config',
                   '<?xml version="1.0" encoding="UTF-8"?>\n<config>%s%s</config>' % (''.join(cfg), ''.join(plate_xml)))
        z.writestr('Metadata/project_settings.config', project_settings_json())
    print(out, len(plates), 'plates', os.path.getsize(out) // 1024, 'KB')
