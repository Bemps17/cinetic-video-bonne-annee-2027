"""Lettres et BF en volume arrondi (maillage fin et regulier, pour pouvoir les plier). -> out/formes.npz"""
from pathlib import Path
import cv2, numpy as np, skia as sk
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
R = Path(__file__).resolve().parents[1]; Q = 160
FACE = sk.Typeface.MakeFromFile(str(R / "fonts/InterDisplay-Medium.otf"))

def volume(mask, x0, z1, g, h, r):
    """mask : image, Q pixels par unite ; x0, z1 : coin haut gauche. Extrusion a bords arrondis."""
    d = cv2.distanceTransform((mask < 128).astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((mask >= 128).astype(np.uint8), cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(d, (0, 0), Q * g * .45) / Q; H, W = d.shape
    X, Z = np.arange(0, W / Q, g), np.arange(0, H / Q, g); Y = np.arange(-h - 2 * g, h + 2.01 * g, g)
    s = map_coordinates(d, np.meshgrid(Z * Q, X * Q, indexing="ij"), order=1, mode="nearest")
    a = s[:, :, None] + r; b = np.abs(Y)[None, None] - h + r
    b = np.broadcast_to(b, a.shape[:2] + (len(Y),)); a = np.broadcast_to(a, b.shape)
    F = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
    v, f, _, _ = marching_cubes(gaussian_filter(F, .9), 0)
    hw = np.median(np.r_[-d[d < 0]]) * 2; loc = cv2.GaussianBlur(cv2.dilate(-d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(hw * Q * 1.3) | 1,) * 2)), (0, 0), hw * Q * .22)      # demi-largeur locale du trait
    u = map_coordinates(-d / np.maximum(loc, .3 * hw), [v[:, 0] * g * Q, v[:, 1] * g * Q], order=1, mode="nearest")      # 0 au bord, 1 au coeur du trait : place du ruban LED
    return np.c_[x0 + v[:, 1] * g, Y[0] + v[:, 2] * g, z1 - v[:, 0] * g].astype(np.float32), f.astype(np.int32), np.clip(u, 0, 1.2).astype(np.float32)

def word(text, size, g, h, r):
    f = sk.Font(FACE, size * Q); w = np.array(f.getWidths(f.textToGlyphs(text))) / Q; x = -w.sum() / 2; out = []
    for ch, a in zip(text, w):
        if ch != " ":
            b = sk.Path(); b = f.getPath(f.textToGlyphs(ch)[0]).getBounds(); m = .25 * Q
            W, H = int(b.width() + 2 * m), int(b.height() + 2 * m); s = sk.Surface(W, H); c = s.getCanvas(); c.clear(0)
            c.drawString(ch, m - b.left(), m - b.top(), f, sk.Paint(AntiAlias=True, Color=sk.ColorWHITE)); cx = b.centerX() / Q
            v, t, u = volume(s.toarray()[..., 3], -W / Q / 2, (m - b.top()) / Q, g, h, r); out.append((v, t, x + cx, u))
        x += a
    return out

if __name__ == "__main__":
    D = {}
    def add(key, items):
        D[key + "_n"] = len(items)
        for i, (v, f, x, u) in enumerate(items): D[f"{key}{i}_u"] = u; D[f"{key}{i}_v"], D[f"{key}{i}_f"], D[f"{key}{i}_x"] = v, f, x
    add("an", word("2026", 4.4, .045, .36, .17)); add("sept", word("7", 4.4, .045, .36, .17))
    add("merci", word("Merci", 1.9, .032, .16, .08)); add("bonne", word("Bonne année", 1.42, .028, .13, .065))
    add("revoit", word("On se revoit en", 1.34, .028, .13, .065))
    add("compte", [word(c, 2.9, .04, .24, .11)[0] for c in "321"])
    a = cv2.imread(str(R / "assets/bf.png"), -1)[..., 3]; H = 1.2; W = H * 1784 / 1350; m = int(.15 * Q)
    a = cv2.copyMakeBorder(cv2.resize(a, (int(W * Q), int(H * Q)), interpolation=cv2.INTER_AREA), m, m, m, m, cv2.BORDER_CONSTANT)
    v, f, u = volume(a, -a.shape[1] / Q / 2, H + m / Q, .014, .11, .045); add("bf", [(v, f, 0, u)])
    (R / "out").mkdir(exist_ok=True); np.savez(R / "out/formes.npz", **D)
    print({k: round(float(D[k]), 2) for k in D if k.endswith("_x")}, "points:", sum(len(D[k]) for k in D if k.endswith("_v")))
    print("2026 haut/bas", D["an0_v"][:, 2].max(), D["an1_v"][:, 2].min(), "bf", v.min(0), v.max(0))
