"""Fichiers reutilisables -> out/drive : .blend (modeles, cameleon anime), .glb, PNG transparents."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, bpy
import anim as an, rendu as R
OUT = an.ROOT / "out/drive"; OUT.mkdir(parents=True, exist_ok=True)
NOMS = {"an": "2026 - chiffre {}", "sept": "2027 - chiffre 7", "merci": "Merci - lettre {}", "bonne": "Bonne annee - lettre {}", "compte": "Compte a rebours - {}", "revoit": "On se revoit en - lettre {}", "boule": "Boule 8", "bf": "Logo BF", "corps": "Cameleon - corps", "raie": "Cameleon - raie {}", "machoire": "Cameleon - machoire", "gorge": "Cameleon - gorge", "patte": "Cameleon - patte {}", "pied": "Cameleon - pied {}", "oeil": "Cameleon - oeil {}", "langue": "Cameleon - langue", "globe": "Cameleon - globe de l'oeil"}
def nom(k): b = k.rstrip("0123456789"); n = k[len(b):]; return NOMS[b].format(3 - int(n) if b == "compte" else int(n or 0) + 1)
CAMEL = ("corps", "raie", "machoire", "gorge", "patte", "pied", "oeil", "langue", "globe"); groupe = lambda k: nom(k).split(" - ")[0]

def models(t=11.6):
    """Tous les elements au repos, ranges par collection et nommes."""
    s = R.Scene(1080, 1920, 64); s.set(t); col = {}
    rest = {k: an.F[k + "_v"] + [an.F[k + "_x"], 0, 0] for k in s.ob if k + "_v" in an.F.files}
    for k, o in s.ob.items():
        g = groupe(k)
        if g not in col: col[g] = bpy.data.collections.new(g); s.S.collection.children.link(col[g])
        s.S.collection.objects.unlink(o); col[g].objects.link(o); o.name = o.data.name = nom(k)
        if k in rest and k != "bf0" and t < 15:
            v = rest[k].copy(); v += {"an": [0, 0, 0], "se": [an.AX[3], 0, 0], "me": [0, -.1, 3.95], "re": [.45, -.1, 5.95], "bo": [0, -.1, 3.72], "co": [0, 0, 4.35]}[k[:2]]; o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()
        o.color = ({"Logo BF": .9}.get(g, 1.), 0, 0, 1)
        o.hide_viewport = o.hide_render = (k in ("an3", "sept0") or g in ("Merci", "Bonne annee", "Compte a rebours")) if t > 15 else k == "an3" or g in ("Merci", "Compte a rebours", "On se revoit en", "Boule 8") or k == "langue"
        o.data.attributes.remove(o.data.attributes["velocity"])
    for o, n in ((s.key, "Lumiere principale"), (s.rim, "Contre-jour orange"), (s.rim2, "Contre-jour blanc"), (s.sweep, "Lumiere du BF"), (s.fill, "Lumiere douce"), (s.cam, "Camera"), (s.sp, "Etincelles et feux d'artifice")): o.name = n
    for o in s.pts: bpy.data.objects.remove(o)
    return s, col

def save(name): bpy.ops.wm.save_as_mainfile(filepath=str(OUT / name), compress=True, copy=True); print(name, round((OUT / name).stat().st_size / 1e6, 2), "Mo", flush=True)

def animated():
    """Cameleon + langue, toutes les deformations en cles de forme : lisible dans Blender sans Python."""
    s = R.Scene(1080, 1920, 48); s.set(8.4); keep = [k for k in s.ob if nom(k).startswith("Cameleon")]; a, b = 188, 360
    for k in list(s.ob):
        if k not in keep: bpy.data.objects.remove(s.ob[k])
    bpy.data.objects.remove(s.sp); frames = list(range(a, b + 1)); G = [R.shapes(f / R.FPS) for f in frames]
    for k in keep:
        o = s.ob[k]; o.name = o.data.name = nom(k); o.hide_render = False; o.color = (an.level(k, 11) or 0, 0, 0, 1); o.data.attributes.remove(o.data.attributes["velocity"])
        for f, g in zip(frames, G):
            q = o.shape_key_add(name=f"image {f}", from_mix=False); q.data.foreach_set("co", g[k].astype(np.float32).ravel())
        K = o.data.shape_keys; K.use_relative = False
        for q in K.key_blocks: q.interpolation = "KEY_LINEAR"
        fr = [q.frame for q in K.key_blocks]; K.eval_time = fr[0]; K.keyframe_insert("eval_time", frame=a); K.eval_time = fr[-1]; K.keyframe_insert("eval_time", frame=b)
        for l in K.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for c in cb.fcurves:
                        for p in c.keyframe_points: p.interpolation = "LINEAR"
    s.cam.animation_data_clear()
    for f in frames:
        p, t, lens, foc, stop = an.camera(f / R.FPS); s.cam.location = p; s.cam.rotation_euler = (R.Vector(t) - R.Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.cam.data.lens = lens; s.cam.data.dof.focus_distance = foc; s.cam.data.dof.aperture_fstop = stop
        s.cam.keyframe_insert("location", frame=f); s.cam.keyframe_insert("rotation_euler", frame=f); s.cam.data.keyframe_insert("lens", frame=f); s.cam.data.dof.keyframe_insert("focus_distance", frame=f); s.cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    s.S.frame_start, s.S.frame_end = a, b
    for f in (200, 216, 245, 343):                                          # controle : la cle de forme redonne bien la pose calculee
        s.S.frame_set(f); e = s.ob["corps"].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; v = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", v); print("  image", f, "ecart max", float(np.abs(v.reshape(-1, 3) - G[f - a]["corps"]).max()))
    s.S.frame_set(208); save("cameleon-anime.blend")

LISTE = (("Cameleon", "cameleon"), ("Logo BF", "logo-bf"), ("2026", "2026"), ("2027", "chiffre-7"), ("Bonne annee", "bonne-annee"), ("Merci", "merci"), ("Compte a rebours", "compte-a-rebours"))
def boule_simple():
    """Le GLB ne lit pas le melange de couleurs : on peint le 8 dans une vraie texture."""
    m = bpy.data.materials["boule 8"]; L = m.node_tree.links; b = m.node_tree.nodes["Principled BSDF"]; im = bpy.data.images["huit"]; w, h = im.size; x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); a = x.reshape(-1, 4)[:, :1]
    lin = np.array([.0035, .0032, .0035]) * (1 - a) + np.array([.86, .80, .70]) * a; c = np.where(lin < .0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - .055); t = bpy.data.images.new("boule 8 couleur", w, h); t.pixels.foreach_set(np.c_[c, a * 0 + 1].astype(np.float32).ravel()); t.pack()
    for l in list(L):
        if l.to_node == b: L.remove(l)
    n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = t; L.new(n.outputs[0], b.inputs["Base Color"]); b.inputs["Emission Strength"].default_value = 0

def glb(s, col, liste=LISTE):
    for m in bpy.data.materials:                                            # le GLB ne connait pas le reglage LED : lumiere simple
        b = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
        if b and b.inputs["Emission Strength"].links: m.node_tree.links.remove(b.inputs["Emission Strength"].links[0]); b.inputs["Emission Strength"].default_value = 1.2
    for g, name in liste:
        bpy.ops.object.select_all(action="DESELECT")
        for o in col[g].objects: o.hide_viewport = False
        bpy.context.view_layer.update()
        for o in col[g].objects: o.select_set(o.name != "Cameleon - langue")
        bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), use_selection=True, export_format="GLB", export_animations=False); print(name + ".glb", round((OUT / f"{name}.glb").stat().st_size / 1e6, 2), "Mo", flush=True)

IMAGES = (("cameleon", lambda n: n.startswith("Cameleon") and "langue" not in n), ("logo-bf", lambda n: n == "Logo BF"), ("2026", lambda n: n.startswith("2026")), ("2027", lambda n: n.startswith("2027") or (n.startswith("2026") and not n.endswith("4"))), ("bonne-annee", lambda n: n.startswith("Bonne")), ("merci", lambda n: n.startswith("Merci")))
_2028 = lambda n: n == "Boule 8" or (n.startswith("2026") and not n.endswith("4"))
BILLARD = (("boule-8", lambda n: n == "Boule 8"), ("on-se-revoit-en", lambda n: n.startswith("On se")), ("2028", _2028), ("2028-cameleon-texte", lambda n: _2028(n) or n.startswith("On se") or (n.startswith("Cameleon") and "langue" not in n)))
def png(s, col, liste=IMAGES):
    """Chaque element seul, fond transparent."""
    S = s.S; S.render.film_transparent = True; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_mode = "RGBA"; S.render.use_motion_blur = False; s.cam.data.dof.use_dof = False; S.cycles.samples = 24; s.cam.animation_data_clear(); s.cam.data.type = "ORTHO"; s.cam.data.shift_y = 0; s.cam.rotation_euler = (np.pi / 2, 0, 0)
    for o in S.objects: o.hide_render = o.type == "MESH"
    for l, e in ((s.key, 230), (s.rim, 800), (s.rim2, 420), (s.fill, 60), (s.sweep, 0)): l.data.energy = e
    for name, test in liste:
        ob = [o for o in S.objects if o.type == "MESH" and test(o.name)]; P = np.array([[v.co[i] for i in range(3)] for o in ob for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); w, h = (hi - lo)[[0, 2]] * 1.08
        for o in ob: o.hide_render = False
        k = 1200 / max(w, h); S.render.resolution_x, S.render.resolution_y = round(w * k), round(h * k); s.cam.data.ortho_scale = max(w, h); s.cam.location = ((lo[0] + hi[0]) / 2, lo[1] - 12, (lo[2] + hi[2]) / 2)
        exr = str(OUT / f"{name}.exr"); S.render.filepath = exr; z = time.time(); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(exr); W, H = im.size; x = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(x); bpy.data.images.remove(im); Path(exr).unlink(); x = x.reshape(H, W, 4)[::-1]; al = np.clip(x[..., 3:], 0, 1); c = x[..., :3] / np.maximum(al, 1e-4)
        m = c.max(2, keepdims=True); c = c * np.where(m < .62, m, .62 + .38 * (1 - np.exp(-(m - .62) / .38))) / np.maximum(m, 1e-6); c = c + (1 - c) * np.clip((m - 4) / 14, 0, .8) * [1, .72, .45]                # meme etalonnage que la video
        c = np.where(c < .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); R.cv2.imwrite(str(OUT / f"{name}.png"), (np.clip(np.dstack([c[..., ::-1], al]), 0, 1) * 255).round().astype(np.uint8)); print(name + ".png", round(time.time() - z, 1), "s", flush=True)
        for o in ob: o.hide_render = True

if __name__ == "__main__":
    if sys.argv[1] == "anime": animated()
    elif sys.argv[1].startswith("billard"):
        OUT = an.ROOT / "out/billard"; OUT.mkdir(exist_ok=True); s, c = models(19.3)
        if sys.argv[1] == "billard-png": png(s, c, BILLARD)
        else: save("scene-2028.blend"); boule_simple(); glb(s, c, (("Boule 8", "boule-8"), ("On se revoit en", "on-se-revoit-en"), ("Cameleon", "cameleon-sur-la-boule")))
    else: s, c = models(); save("modeles-3d.blend"); glb(s, c) if sys.argv[1] == "glb" else png(s, c)
