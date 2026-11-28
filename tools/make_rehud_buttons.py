# Cuts the L, A and B button panels out of the user's reference image (no generated art).
import sys
from PIL import Image, ImageDraw
src = Image.open(sys.argv[1]).convert('RGBA'); out = sys.argv[2]
S = 4
def cut(name, box, polys, circles):
    X0, Y0, X1, Y1 = box; W, H = X1 - X0, Y1 - Y0
    m = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([((x - X0) * S, (y - Y0) * S) for x, y in p], fill=255)
    for cx, cy, r in circles: d.ellipse([(cx - r - X0) * S, (cy - r - Y0) * S, (cx + r - X0) * S, (cy + r - Y0) * S], fill=255)
    c = src.crop(box); c.putalpha(m.resize((W, H), Image.LANCZOS)); c.save(f'{out}/rehud_{name}.png')
    print(name, box, W, H)
cut('L', (30, 50, 480, 130), [[(36, 122), (68, 61), (80, 54), (175, 54), (169, 67), (473, 67), (476, 73), (443, 127), (40, 127)]], [])
cut('A', (1252, 736, 1608, 806), [[(1257, 801), (1287, 746), (1299, 739), (1548, 739), (1548, 802), (1260, 802)]], [(1570.5, 774.5, 34.5)])
cut('B', (1243, 810, 1605, 884), [[(1246, 880), (1278, 820), (1291, 813), (1545, 813), (1545, 881), (1250, 881)]], [(1567.5, 849, 35)])
