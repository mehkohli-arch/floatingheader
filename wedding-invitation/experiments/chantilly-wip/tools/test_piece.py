"""Cut a ~60 x 80 mm settings test from the full lace envelope STL:
piece A: the left... (print view) one front-panel rose, the snap stud, the fold-1
hinge and a strip of the text panel; piece B: the flap-tip medallion with its
socket. Press A's stud into B's socket to test the snap. Usage:
  python3 tools/test_piece.py stl/lace_envelope.stl stl/lace_test_piece.stl"""
import json, re, sys, os
import numpy as np, trimesh, manifold3d as mf

src, dst = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.loads(re.search(r'PARAMS(\{.*\})', open(os.path.join(HERE, "..", "build", "params.echo")).read()).group(1))
half = P["y3t"] / 2                      # print y = view y - Ytot/2, print x = -view x
m = trimesh.load(src)
M = mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))

def cut(vx0, vx1, vy0, vy1, to_center):
    px0, px1 = -vx1, -vx0; py0, py1 = vy0 - half, vy1 - half
    box = mf.Manifold.cube([px1 - px0, py1 - py0, 20]).translate([px0, py0, -1])
    piece = M ^ box
    parts = piece.decompose()
    piece = max(parts, key=lambda p: p.volume())           # drop cut-off fragments
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    return piece.translate([to_center[0] - cx, to_center[1] - cy, 0]), len(parts) - 1

sc = P["stud_c"]; s = P["seal_c"]; r = P["seal_r"]
A, da = cut(-6, 54, sc[1] - 10.5, P["y2a"] + 7.5, (0, 16))          # rose + stud + hinge 1 + text strip
hA = (P["y2a"] + 7.5) - (sc[1] - 10.5)
B, db = cut(-(r + 3.5), r + 3.5, s[1] - r - 5.5, P["y3t"] + 2, (0, 16 - hA / 2 - 4 - (2 * r + 7.5) / 2))
out = A + B
mesh = out.to_mesh()
t = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts)
t.export(dst)
print(f"{dst}: {len(t.faces)} triangles, watertight={t.is_watertight}, pieces={len(t.split(only_watertight=False))}, "
      f"size={np.round(t.bounds[1]-t.bounds[0],1)}, dropped fragments {da}+{db}")
