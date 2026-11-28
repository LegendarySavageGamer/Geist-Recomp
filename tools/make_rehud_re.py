# "Resident Evil inspired" HUD theme: cuts the user's own layout image (transparent PNG,
# 1672x941) into the pieces the renderer draws. No generated art: every pixel is the user's,
# except where baked-in words are filled from the same panel's texture (the game draws its
# own words there) and where a screen is cut out to be drawn live.
import sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw
src = np.array(Image.open(sys.argv[1]).convert('RGBA')); out = sys.argv[2]
IW, IH = src.shape[1], src.shape[0]
S = 4
def poly_mask(box, polys=(), circles=(), holes=()):
    X0, Y0, X1, Y1 = box; W, H = X1 - X0, Y1 - Y0
    m = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([((x - X0) * S, (y - Y0) * S) for x, y in p], fill=255)
    for cx, cy, r in circles: d.ellipse([(cx - r - X0) * S, (cy - r - Y0) * S, (cx + r - X0) * S, (cy + r - Y0) * S], fill=255)
    for cx, cy, r in holes: d.ellipse([(cx - r - X0) * S, (cy - r - Y0) * S, (cx + r - X0) * S, (cy + r - Y0) * S], fill=0)
    return np.array(m.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
def erase_text(img, box, sample=None):
    """Removes a baked-in word (white letters, dark outline) by inpainting it from the panel
    around it; the game draws its own word over the spot."""
    x0, y0, x1, y1 = box
    sub = img[y0:y1, x0:x1]
    l = 0.30 * sub[..., 0] + 0.59 * sub[..., 1] + 0.11 * sub[..., 2]
    m = (l > 120).astype(np.uint8)
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    full = np.zeros(img.shape[:2], np.uint8); full[y0:y1, x0:x1] = m * 255
    rgb = np.ascontiguousarray(img[..., :3]).astype(np.uint8)
    res = cv2.inpaint(rgb, full, 7, cv2.INPAINT_NS)
    # a little of the panel's grain back over the smooth fill
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 6, res.shape)
    k = (full > 0)[..., None]
    img[..., :3] = np.where(k, np.clip(res + noise, 0, 255), img[..., :3])
def green(p): return (p[..., 1] > 70) & (p[..., 1] > p[..., 0] * 1.35) & (p[..., 1] > p[..., 2] * 1.35)
def lum(p): return np.clip(0.30 * p[..., 0] + 0.59 * p[..., 1] + 0.11 * p[..., 2], 0, 255)
pieces = {}
def save(name, box, img, aux, extra):
    Image.fromarray(img.astype(np.uint8), 'RGBA').save(f'{out}/re_{name}.png')
    Image.fromarray(aux.astype(np.uint8), 'RGBA').save(f'{out}/re_{name}_aux.png')
    pieces[name] = dict(box=box, **extra)
def piece(box):
    X0, Y0, X1, Y1 = box
    img = src[Y0:Y1, X0:X1].astype(np.float32).copy()
    aux = np.zeros_like(img); aux[..., 3] = 255
    return img, aux
# --- top left: L / Boost, yellow meter (aux B = meter) ---
box = (20, 40, 478, 226); img, aux = piece(box)
erase_text(img, (205 - 20, 95 - 40, 345 - 20, 136 - 40), (350 - 20, 440 - 20))
yl = (img[..., 0] > 120) & (img[..., 1] > 90) & (img[..., 2] < 90) & (img[..., 0] > img[..., 2] * 1.8)
yl[:150 - 40, :] = False
aux[yl, 2] = 255
# its boost section shows only while the game shows its boost meter (aux alpha 128)
bm = Image.new('L', (img.shape[1], img.shape[0]), 0)
ImageDraw.Draw(bm).polygon([(x - 20, y - 40) for x, y in [(66, 158), (168, 158), (168, 152), (424, 152), (374, 224), (66, 224)]], fill=255)
aux[np.array(bm) > 0, 3] = 128
save('tl', box, img, aux, dict(anchor=-1, meter=[86 - 20, 386 - 20]))
# --- top right: Primary / Grenade, R and Z ---
box = (1194, 46, 1653, 230); img, aux = piece(box)
erase_text(img, (1310 - 1194, 96 - 46, 1490 - 1194, 140 - 46), (1222 - 1194, 1305 - 1194))
erase_text(img, (1322 - 1194, 158 - 46, 1508 - 1194, 198 - 46), (1282 - 1194, 1318 - 1194))
save('tr', box, img, aux, dict(anchor=1))
# --- top centre: enemy health monitor (screen drawn live); the name stays the game's ---
box = (578, 66, 1097, 169); img, aux = piece(box)
scr = [606 - 578, 88 - 66, 1070 - 578, 152 - 66]   # x0,y0,x1,y1 in piece pixels
ys, xs = np.mgrid[0:img.shape[0], 0:img.shape[1]]
inside = (xs >= scr[0]) & (xs < scr[2]) & (ys >= scr[1]) & (ys < scr[3])
img[inside, 3] = 0
save('tc', box, img, aux, dict(anchor=0, screen=scr))
# --- bottom right: Dispossess / B, A ---
box = (1170, 744, 1652, 900); img, aux = piece(box)
erase_text(img, (1246 - 1170, 826 - 744, 1482 - 1170, 868 - 744), (1212 - 1170, 1246 - 1170))
save('br', box, img, aux, dict(anchor=1))
# --- bottom left: heart monitor and segmented bar (the game's live portrait stays) ---
box = (176, 692, 836, 908); img, aux = piece(box)
X0, Y0 = box[:2]
CX, CY, RO, RS = 282.7, 799.0, 103.0, 69.0
m = poly_mask(box, polys=[[(340, 726), (350, 711), (737, 711), (773, 796), (796, 803), (832, 833), (806, 871), (360, 873), (340, 860)]],
              circles=[(CX, CY, RO)], holes=[(CX, CY, RS)])
img[..., 3] = img[..., 3] * m
ys, xs = np.mgrid[0:img.shape[0], 0:img.shape[1]]
r = np.hypot(xs + 0.5 + X0 - CX, ys + 0.5 + Y0 - CY)
ring = (r >= RS - 1) & (r <= 84) & green(img)
gg = (img[..., 1] - np.maximum(img[..., 0], img[..., 2])) / np.maximum(1, img[..., 1])
l = lum(img)
aux[ring, 0] = np.clip(255 * gg[ring] * 1.6, 0, 255)
for c in range(3): img[ring, c] = l[ring]
# bar segments numbered 1..8 left to right, by the runs in each row
loose = (img[..., 1] > 60) & (img[..., 1] > img[..., 0] * 1.05) & (img[..., 1] > img[..., 2] * 1.3)
bar = green(img) & (xs + X0 >= 380) & (xs + X0 <= 795) & (ys + Y0 >= 826) & (ys + Y0 <= 857)
good = {}
for y in range(img.shape[0]):
    row = np.nonzero(bar[y])[0]
    if len(row) == 0: continue
    runs = [[row[0], row[0]]]
    for x in row[1:]:
        if x <= runs[-1][1] + 1: runs[-1][1] = x
        else: runs.append([x, x])
    runs = [q for q in runs if q[1] - q[0] >= 3]
    if len(runs) == 8: good[y] = runs
print('bar rows with 8 runs', len(good))
for y in range(img.shape[0]):
    row = np.nonzero((bar | loose)[y] & (xs[y] + X0 >= 380) & (xs[y] + X0 <= 795) & (y + Y0 >= 826) & (y + Y0 <= 857))[0]
    if len(row) == 0: continue
    ref = good.get(y) or good[min(good, key=lambda g: abs(g - y))]
    for x in row:
        i = min(range(8), key=lambda k: 0 if ref[k][0] <= x <= ref[k][1] else min(abs(x - ref[k][0]), abs(x - ref[k][1])))
        aux[y, x, 1] = (i + 1) * 16; v = l[y, x]; img[y, x, :3] = v
# grow segments by a pixel over their soft green edge
from scipy import ndimage
seg = aux[..., 1]; grown = ndimage.grey_dilation(seg, size=3)
edge = (seg == 0) & (grown > 0) & (img[..., 1] > img[..., 0] * 1.1) & (img[..., 3] > 0)
aux[edge, 1] = grown[edge]; img[edge, 0] = img[edge, 1] = img[edge, 2] = l[edge]
save('bl', box, img, aux, dict(anchor=-1, screen_c=[CX - X0, CY - Y0], screen_r=RS + 1))
json.dump(dict(image=[IW, IH], pieces=pieces), open(f'{out}/re_layout.json', 'w'), indent=1)
print(json.dumps(pieces))
