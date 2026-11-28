# Cuts the RE-style health module out of the user's reference image (no generated art).
import math, sys
from PIL import Image, ImageDraw, ImageFilter
src = Image.open(sys.argv[1]).convert('RGBA'); out = sys.argv[2]
X0, Y0, X1, Y1 = 150, 728, 690, 900
CX, CY, RO, RS = 235.5 - X0, 813 - Y0, 83.5, 55.5
crop = src.crop((X0, Y0, X1, Y1)); W, H = crop.size
S = 4  # supersampled mask
m = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(m)
d.ellipse([(CX - RO) * S, (CY - RO) * S, (CX + RO) * S, (CY + RO) * S], fill=255)
poly = [(300, 752), (312, 739), (612, 739), (626, 751), (656, 813), (668, 815), (683, 840), (671, 864), (656, 874), (300, 874)]
d.polygon([((x - X0) * S, (y - Y0) * S) for x, y in poly], fill=255)
d.ellipse([(CX - RS) * S, (CY - RS) * S, (CX + RS) * S, (CY + RS) * S], fill=0)  # screen: drawn live
mask = m.resize((W, H), Image.LANCZOS)
col = crop.copy(); aux = Image.new('RGBA', (W, H), (0, 0, 0, 255))
cp = col.load(); ap = aux.load(); mp = mask.load()
def green(p): return p[1] > 70 and p[1] > p[0] * 1.35 and p[1] > p[2] * 1.35
def lum(p): return int(min(255, 0.30 * p[0] + 0.59 * p[1] + 0.11 * p[2]))
# ring: green pixels around the screen become grey, tinted live
for y in range(H):
    for x in range(W):
        r = math.hypot(x + 0.5 - CX, y + 0.5 - CY); p = cp[x, y]
        if RS - 2 <= r <= 70 and green(p):
            g = (p[1] - max(p[0], p[2])) / max(1, p[1]); l = lum(p)
            cp[x, y] = (l, l, l, p[3]); ap[x, y] = (int(255 * min(1, g * 1.6)), 0, 0, 255)
# bar segments: green parallelograms, numbered left to right
bx0, by0, bx1, by1 = 316 - X0, 826 - Y0, 660 - X0, 860 - Y0
seen = [[False] * W for _ in range(H)]; comps = []
for y in range(by0, by1):
    for x in range(bx0, bx1):
        if seen[y][x] or not green(cp[x, y]): continue
        st = [(x, y)]; seen[y][x] = True; pts = []
        while st:
            a, b = st.pop(); pts.append((a, b))
            for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if bx0 <= u < bx1 and by0 <= v < by1 and not seen[v][u] and green(cp[u, v]): seen[v][u] = True; st.append((u, v))
        if len(pts) > 60: comps.append(pts)
comps.sort(key=lambda c: min(p[0] for p in c)); print('segments', len(comps))
segmask = Image.new('L', (W, H), 0); sp = segmask.load()
allp = set(p for c in comps for p in c)
allp |= set((x, y) for y in range(by0, by1) for x in range(bx0, bx1) if cp[x, y][1] > 60 and cp[x, y][1] > cp[x, y][0] * 1.2 and x >= min(p[0] for p in allp) - 1 and x <= max(p[0] for p in allp) + 1 and min(p[1] for p in allp) - 1 <= y <= max(p[1] for p in allp) + 1)
rows = {}
for a_, b_ in allp: rows.setdefault(b_, []).append(a_)
cent = {}
def runs(xs):
    xs = sorted(xs); out = [[xs[0], xs[0]]]
    for x in xs[1:]:
        if x <= out[-1][1] + 1: out[-1][1] = x
        else: out.append([x, x])
    return [r for r in out if r[1] - r[0] >= 3]
good = {y: runs([x for x in xs if green(cp[x, y])]) for y, xs in rows.items() if any(green(cp[x, y]) for x in xs)}
good = {y: r for y, r in good.items() if len(r) == 8}
print('rows with 8 runs', len(good), 'of', len(rows))
for y, xs in rows.items():
    ref = good.get(y) or good[min(good, key=lambda g: abs(g - y))]
    off = 0 if y in good else 0
    for x in xs:
        i = min(range(8), key=lambda k: 0 if ref[k][0] <= x <= ref[k][1] else min(abs(x - ref[k][0]), abs(x - ref[k][1])))
        sp[x, y] = (i + 1) * 16
# grow each segment by 1px so its anti-aliased edge goes too
for _ in range(1):
    g = segmask.filter(ImageFilter.MaxFilter(3)); gp = g.load()
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            if sp[x, y] == 0 and gp[x, y] and cp[x, y][1] > cp[x, y][0] * 1.1: sp[x, y] = gp[x, y]
for y in range(by0, by1):
    for x in range(bx0, bx1):
        if sp[x, y]:
            p = cp[x, y]; l = lum(p); cp[x, y] = (l, l, l, 255); ap[x, y] = (0, sp[x, y], 0, 255)
col.putalpha(mask)
col.save(out + '/rehud_panel.png'); aux.save(out + '/rehud_panel_aux.png')
print(W, H, 'screen', CX, CY, RS, 'outer', RO)
