"""Planche du storyboard 3D : out/sb2/*.png -> docs/storyboard-3d.png"""
from pathlib import Path
import skia as sk
R = Path(__file__).resolve().parents[1]; F = sk.Typeface.MakeFromFile(str(R / "fonts/InterDisplay-Medium.otf"))
T = {"01.3500": ("Le BF s'allume", "Il monte du sol en se tordant, le LED grésille"), "03.6000": ("Merci 2026", "Les chiffres tombent et rebondissent, mous"), "06.1200": ("3, 2, 1", "Anneau de braises, tout s'écrase au tempo"), "08.1300": ("Il atterrit", "Les chiffres plient, leur lumière baisse"),
     "08.4600": ("Il prend son élan", "Corps comprimé comme un ressort"), "08.8600": ("Ralenti", "La caméra tourne, la langue ondule"), "09.1000": ("Impact", "Le 6 est tiré comme du chewing-gum"), "09.2400": ("Arraché", "Le 6 se tord, son LED fait court-circuit"),
     "09.6200": ("Avalé !", "La lumière du 6 file dans son corps, 7 s'allume"), "10.2500": ("Le saut", "Il s'étire, la queue traîne derrière"), "10.5200": ("Il se pose", "Le BF s'écrase et se rallume d'un coup"), "11.6000": ("Bonne année 2027", "Feux d'artifice en profondeur, reflets"),
     "14.0000": ("Gros plan", "Le décor s'éteint et devient flou"), "14.3600": ("Clin d'œil", "L'œil se ferme en arc lumineux")}
W, H, G, B = 480, 853, 28, 118; n = 7; rows = 2; S = sk.Surface(G + n * (W + G), 150 + rows * (H + B)); c = S.getCanvas(); c.clear(0xFF0B0908)
p = lambda col: sk.Paint(AntiAlias=True, Color=col); c.drawString("Storyboard 3D néon — Merci 2026 / Bonne année 2027", G, 92, sk.Font(F, 58), p(0xFFF97316))
for i, (k, (a, b)) in enumerate(T.items()):
    x, y = G + i % n * (W + G), 140 + i // n * (H + B); im = sk.Image.open(str(R / f"out/sb2/{k}.png")); c.drawImageRect(im, sk.Rect.MakeXYWH(x, y, W, H), sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear))
    c.drawString(f"{i + 1}. {a}", x, y + H + 40, sk.Font(F, 32), p(0xFFFFFFFF)); c.drawString(b, x, y + H + 74, sk.Font(F, 20.5), p(0xFFB9AEA8)); q = f"{float(k):.1f} s".replace(".", ","); f = sk.Font(F, 24); c.drawString(q, x + W - f.measureText(q), y + H + 38, f, p(0xFFF97316))
S.makeImageSnapshot().save(str(R / "docs/storyboard-3d.png")); print(S.width(), S.height())
