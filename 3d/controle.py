"""Controle qualite mesure : chevauchement des gestes, contacts, vitesse avant impact, cadrage TikTok."""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, anim as an, squelette as sq
FPS = 24
def part(t, n):
    if n == "langue": return an.tip(t) if an.reach(t) > .01 else np.full(3, np.nan)
    L = {a: p for a, p, r in an.lines(t)}
    return {"pied": L["pied0"][:, :].mean(0), "corps": L["patte0"][0], "tete": L["oeil0"].mean(0), "nez": L["corps"][-24], "queue": L["corps"][0]}[n]
def proj(P, t):
    """Pixels 1080x1920."""
    p, a, lens, *_ = an.camera(t); f = a - p; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); d = np.asarray(P) - p; z = d @ f; k = 1920 * lens / 36
    return np.c_[540 + k * (d @ r) / z, 960 - k * (d @ u) / z + getattr(an, "shift", lambda t: 0)(t) * 1920]
print("1. CHEVAUCHEMENT : instant du pic de vitesse de chaque partie (image a 24 i/s)")
for nom, a, b in (("atterrissage sur 2026", 8.05, 8.30), ("tir de langue", 8.42, 8.66), ("saut", 9.80, 10.05), ("pose sur le BF", 10.45, 10.75)):
    T = np.arange(a, b, 1 / 240); o = []
    for n in ("corps", "tete", "nez", "queue"):
        k = an.base(0 if a < 9 else 11)[1] if 0 else 1; P = np.array([part(t, n) - (part(t, "pied") if a != 9.80 else 0) for t in T]); v = np.linalg.norm(np.diff(P, axis=0), axis=1); o.append(f"{n} {T[v.argmax()] * FPS:.1f}")
    print(f"   {nom:24s}", " | ".join(o))
print("2. CONTACTS : glissement du pied (px a l'ecran, camera retiree)")
F = [part(t, "pied") for t in np.arange(8.1, 9.6, 1 / 24)]; print("   sur 2026, ecart horizontal max", round(float(np.ptp(np.array(F)[:, 0])), 4), "unites")
print("   vide pied / chiffre 0 :", [round(float(an.part_gap(t)), 3) for t in (8.2, 8.5, 9.0, 9.7)] if hasattr(an, "part_gap") else "-")
print("3. VITESSE AVANT IMPACT (doit augmenter jusqu'au contact)")
for nom, f, t1 in (("arrivee", lambda t: an.base(t)[0], an.T_ON), ("chute sur le BF", lambda t: an.base(t)[0], an.T_LAND), ("langue", lambda t: an.tip(t), an.T_HIT)):
    v = [np.linalg.norm(f(t1 - i / FPS) - f(t1 - (i + 1) / FPS)) * FPS for i in (3, 2, 1, 0)]; print(f"   {nom:16s}", [round(float(x), 1) for x in v])
print("4. CADRE TIKTOK (zone sure : x 60-960, y 240-1540)")
for t in (3.6, 6.1, 8.5, 8.9, 9.0, 9.1, 9.6, 10.25, 10.6, 11.6, 12.6, 14.0, 14.4):
    o = []
    G = an.geom(t); num = np.vstack([v for k, v in G.items() if k[:2] in ("an", "se") and v[0, 2] > -20]); o.append(("chiffres", num))
    w = [v for k, v in G.items() if k[:2] in ("me", "bo", "co") and v[0, 2] > -20]; w and o.append(("mots", np.vstack(w)))
    o.append(("BF", G["bf0"])); t > an.T_ON and o.append(("cameleon", np.vstack([p for _, p, _ in an.lines(t)])))
    if t > 13: o = o[-1:]
    print(f"   {t:5.2f}", " ; ".join(f"{n} x{int(q[:,0].min())}-{int(q[:,0].max())} y{int(q[:,1].min())}-{int(q[:,1].max())}" for n, P in o for q in (proj(P, t),)))
