"""Rendu Blender : python 3d/rendu.py LARGEUR HAUTEUR QUALITE dossier t1 t2 ... -> dossier/<t>.png"""
import math, os, sys, time, warnings
from pathlib import Path
import cv2, numpy as np
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent))
import bpy
from mathutils import Vector
import anim as an
D, FPS, M = bpy.data, 24, 14

def material(name, col, rough=.25, em=0, coat=1, emcol=None):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*col, 1)), ("Roughness", rough), ("Coat Weight", coat), ("Coat Roughness", .08), ("Emission Color", (*(emcol or col), 1)), ("Emission Strength", em)): b.inputs[k].default_value = v
    return m

def led(name, body, core, tube=False, power=1):
    """Verre teinte sombre + ruban LED interieur. Puissance = couleur R de l'objet. Lettres : attribut u (0 bord, 1 coeur) ; tubes : le filament fait face a la camera."""
    m = material(name, body, .18); m.cycles.emission_sampling = "NONE"; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N = lambda x: nt.nodes.new("ShaderNode" + x); L = nt.links.new
    def ramp(src, a, z, lo, hi):
        r = N("MapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = a, z, lo, hi; L(src, r.inputs["Value"]); return r.outputs["Result"]
    def math2(op, a, c): n = N("Math"); n.operation = op; L(a, n.inputs[0]); (L(c, n.inputs[1]) if hasattr(c, "links") else setattr(n.inputs[1], "default_value", c)); return n.outputs[0]
    at = N("Attribute"); at.attribute_name = "neon"; info = N("ObjectInfo"); sep = N("SeparateColor"); L(info.outputs["Color"], sep.inputs[0])
    if tube: w = N("LayerWeight"); w.inputs[0].default_value = .5; u = math2("SUBTRACT", N("Value").outputs[0], w.outputs["Facing"]); u.node.inputs[0].links[0].from_node.outputs[0].default_value = 1.; s = math2("ADD", ramp(u, .52, .86, 0, 5.5), ramp(u, 0, .9, .10, .9)); s = math2("MULTIPLY", s, at.outputs["Fac"])
    else: s = math2("ADD", ramp(at.outputs["Fac"], .60, .86, 0, 5.5), ramp(at.outputs["Fac"], 0, .95, .03, .55))
    L(math2("MULTIPLY", math2("MULTIPLY", s, sep.outputs[0]), power), b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (*core, 1); return m

def mesh(name, v, faces, mat, smooth=True):
    me = D.meshes.new(name); me.from_pydata(v.tolist(), [], faces.tolist()); me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth)); me.materials.append(mat)
    o = D.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

CAP = 5
def tube(p, r, closed):
    """Trait rond, un peu plus epais en profondeur, bouts arrondis."""
    if not closed:
        a = np.sin(np.linspace(0, math.pi / 2, CAP + 1))[1:]; t0, t1 = p[0] - p[1], p[-1] - p[-2]; t0 = t0 / max(1e-9, np.linalg.norm(t0)); t1 = t1 / max(1e-9, np.linalg.norm(t1))
        p, r = np.vstack([(p[0] + t0 * (a * r[0])[:, None])[::-1], p, p[-1] + t1 * (a * r[-1])[:, None]]), np.r_[(r[0] * np.sqrt(np.maximum(0, 1 - a * a)))[::-1], r, r[-1] * np.sqrt(np.maximum(0, 1 - a * a))]
        T = np.gradient(p, axis=0)
    else: T = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    T = T / np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]; N = np.cross(T, [0, 1, 0]); N[:, 1] += 1e-9; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]; B = np.cross(N, T)
    th = np.linspace(0, 2 * math.pi, M, endpoint=False)
    return (p[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] + 1.45 * np.sin(th)[None, :, None] * B[:, None])).reshape(-1, 3)
def tube_faces(n, closed):
    i, j = np.meshgrid(np.arange(n if closed else n - 1), np.arange(M), indexing="ij"); k = (i + 1) % n; l = (j + 1) % M
    return np.stack([i * M + j, i * M + l, k * M + l, k * M + j], -1).reshape(-1, 4)

OCT = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1.], [0, 0, -1]]); OF = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]])
def spark_mesh(t):
    p, v, w, c = an.sparks(t); s = np.linalg.norm(v, axis=1); d = np.where(s[:, None] > 1e-6, v / np.maximum(s, 1e-6)[:, None], [0, 0, 1.])
    a = np.cross(d, [.31, .87, .38]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(d, a); L = np.where(w > 0, w + s * .013, 0)
    return (p[:, None] + OCT[None, :, 0:1] * (a * w[:, None])[:, None] + OCT[None, :, 1:2] * (b * w[:, None])[:, None] + OCT[None, :, 2:3] * (d * L[:, None])[:, None]).reshape(-1, 3), np.repeat(c, 6, 0)

def shapes(t):
    g = an.geom(t)
    for name, p, r in an.lines(t): g[name] = tube(p, r, name.startswith("oeil"))
    p, r = an.tongue(t); g["langue"] = tube(p, r, False); g["globe"] = an.dome(t); return g

def ball_material():
    """Resine polie d'une vraie boule de billard : noir profond, pastille ivoire, vernis brillant. Le 8 est projete depuis les deux poles."""
    import skia as sk
    q = 1024; su = sk.Surface(q, q); c = su.getCanvas(); c.clear(sk.ColorBLACK); w = sk.Paint(AntiAlias=True, Color=sk.ColorWHITE); c.drawCircle(q / 2, q / 2, q * .285, w)
    f = sk.Font(sk.Typeface.MakeFromFile(str(an.ROOT / "fonts/InterDisplay-Medium.otf")), q * .47); p = f.getPath(f.textToGlyphs("8")[0]); b = p.getBounds(); k = sk.Paint(AntiAlias=True, Color=sk.ColorBLACK); c.translate(q / 2 - b.centerX(), q / 2 - b.centerY()); c.drawPath(p, k)
    k.setStyle(sk.Paint.kStroke_Style); k.setStrokeWidth(q * .012); c.drawPath(p, k); a = su.toarray()[..., 0].astype(np.float32) / 255; im = D.images.new("huit", q, q, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a, a, a, a * 0 + 1])[::-1].astype(np.float32).ravel()); im.pack()
    m = material("boule 8", (.0035, .0032, .0035), .035, 0, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["IOR"].default_value = 1.62; b.inputs["Coat Roughness"].default_value = .012; N = lambda x: nt.nodes.new("ShaderNode" + x); L = nt.links.new
    uv, tx, mx = N("UVMap"), N("TexImage"), N("Mix"); uv.uv_map = "huit"; tx.image = im; tx.extension = "CLIP"; tx.interpolation = "Cubic"; mx.data_type = "RGBA"; mx.inputs[6].default_value = (.0035, .0032, .0035, 1); mx.inputs[7].default_value = (.86, .80, .70, 1)
    L(uv.outputs[0], tx.inputs[0]); L(tx.outputs[0], mx.inputs[0]); L(mx.outputs[2], b.inputs["Base Color"]); mu = N("Math"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .42; L(tx.outputs[0], mu.inputs[0]); L(mu.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1, .90, .78, 1); m.cycles.emission_sampling = "NONE"; return m

class Scene:
    def __init__(s, W, H, spp):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.S = S = bpy.context.scene; C = S.cycles; R = S.render
        R.engine = "CYCLES"; C.samples = spp; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.max_bounces = 4; C.glossy_bounces = 3; C.sample_clamp_indirect = 4; C.caustics_reflective = C.caustics_refractive = False
        R.resolution_x, R.resolution_y, R.fps, R.use_persistent_data, R.use_motion_blur, R.motion_blur_shutter = W, H, FPS, True, True, .5
        S.view_settings.view_transform = "Standard"; R.image_settings.file_format = "OPEN_EXR"; S.frame_start, S.frame_end = 0, 600
        o = (.95, .171, .008); orange = led("orange", (.20, .030, .003), (1, .215, .014)); neon = led("cameleon", (.42, .070, .004), (1, .30, .03), True, .8); white = led("blanc", (.30, .28, .28), (1, .84, .74), False, .55); tong = led("langue", (.95, .80, .76), (1, .78, .68), True, .45); glass = material("verre", (.004, .003, .003), .04, 0, 1)
        s.ob = {}; fc = an.F
        for k, v in shapes(0).items():
            if k + "_f" in fc.files: f = fc[k + "_f"]; m = white if k[:2] in ("bf", "me", "bo", "co", "re") else orange
            elif k == "boule":
                q, n = an._bm, an._bn; i, j = np.meshgrid(np.arange(q - 1), np.arange(n), indexing="ij"); f = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4); m = ball_material()
            elif k == "globe": n, q = 24, 10; i, j = np.meshgrid(np.arange(q - 1), np.arange(n), indexing="ij"); f = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n], -1).reshape(-1, 4); m = glass
            else: f = tube_faces(len(v) // M, k.startswith("oeil")); m = tong if k == "langue" else neon
            s.ob[k] = mesh(k, v, f, m); s.ob[k].data.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); s.ob[k].data.attributes.new("neon", "FLOAT", "POINT"); s.ob[k].data.attributes["neon"].data.foreach_set("value", fc[k + "_u"] if k + "_u" in fc.files else np.ones(len(v), np.float32))
        me = s.ob["boule"].data; uv = me.uv_layers.new(name="huit"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); B = an.BALL / an.RB; side = np.where(B[:, 1] > 0, -1, 1)
        uv.data.foreach_set("uv", np.c_[.5 + .5 * B[:, 0] * side, .5 + .5 * B[:, 2]][li].astype(np.float32).ravel())
        v, c = spark_mesh(0); m = D.materials.new("braise"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, a, out = (nt.nodes.new("ShaderNode" + x) for x in ("Emission", "Attribute", "OutputMaterial")); a.attribute_name = "col"; nt.links.new(a.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"
        s.sp = mesh("etincelles", v, (OF[None] + 6 * np.arange(len(v) // 6)[:, None, None]).reshape(-1, 3), m, False); s.sp.data.attributes.new("col", "FLOAT_COLOR", "POINT"); s.sp.visible_diffuse = False
        floor = material("sol", (.007, .0055, .005), .1, 0, .7); nt = floor.node_tree; b = nt.nodes["Principled BSDF"]; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .55; n.inputs["Detail"].default_value = 5; r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .35; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = .05; r.inputs["To Max"].default_value = .30
        g = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(g.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"]); mesh("sol", np.array([[-60, -40, 0], [60, -40, 0], [60, 60, 0], [-60, 60, 0.]]), np.array([[0, 1, 2, 3]]), floor, False)
        m = D.materials.new("lueur"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = lambda x: nt.nodes.new("ShaderNode" + x); tc, mp, gr, pw, em, out = N("TexCoord"), N("Mapping"), N("TexGradient"), N("Math"), N("Emission"), N("OutputMaterial")      # lueur chaude a l'horizon
        gr.gradient_type = "SPHERICAL"; mp.inputs["Scale"].default_value = (1 / 30, 1, 1 / 13); pw.operation = "MULTIPLY"; pw.inputs[1].default_value = .035; em.inputs["Color"].default_value = (1, .20, .03, 1); m.cycles.emission_sampling = "NONE"
        for x, y in ((tc.outputs["Object"], mp.inputs[0]), (mp.outputs[0], gr.inputs[0]), (gr.outputs[1], pw.inputs[0]), (pw.outputs[0], em.inputs["Strength"]), (em.outputs[0], out.inputs[0])): nt.links.new(x, y)
        mesh("lueur", np.array([[-60, 0, -5], [60, 0, -5], [60, 0, 40], [-60, 0, 40.]]), np.array([[0, 1, 2, 3]]), m, False).location = (0, 40, 1)
        w = D.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.0015, .001, .001, 1)
        s.cam = D.objects.new("cam", D.cameras.new("cam")); S.collection.objects.link(s.cam); S.camera = s.cam; s.cam.data.dof.use_dof = True; s.cam.data.dof.aperture_blades = 7; s.cam.data.clip_end = 200
        s.key = s.area((-7, -9, 10), 5, (1, .86, .74)); s.rim = s.area((6, 8, 8), 6, (1, .36, .09), False); s.rim2 = s.area((-7, 7, 5), 4, (1, .88, .80), False); s.sweep = s.area((0, -9, 3), .9, (1, .9, .82)); s.fill = s.area((1, -19, 5), 6, (1, .7, .5), False)
        col = D.collections.new("boule seule"); S.collection.children.link(col); col.objects.link(s.ob["boule"]); s.studio = []                          # softbox de studio : ne touchent que la boule
        for size, c in (((.9, 5.2), (1, .93, .85)), ((.55, 4.6), (1, .42, .10)), ((3.4, .5), (1, .95, .9)), ((7.5, 1.1), (1, .62, .34))):
            o = s.area((0, 0, 0), size[0], c); o.data.shape = "RECTANGLE"; o.data.size_y = size[1]; o.light_linking.receiver_collection = col; s.studio.append(o)
        s.pts = []
        for i in range(5): l = D.lights.new("f", "POINT"); l.shadow_soft_size = .5; o = D.objects.new("f", l); o.visible_glossy = False; S.collection.objects.link(o); s.pts.append(o)
    def area(s, loc, size, col, gl=True):
        l = D.lights.new("a", "AREA"); l.size = size; l.color = col; o = D.objects.new("a", l); s.S.collection.objects.link(o); o.visible_glossy = gl; o.location = loc; return o
    def aim(s, o, loc, tgt, e): o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.data.energy = e
    def set(s, t):
        """Place toute la scene a l'instant t."""
        f = round(t * FPS); dt = .004; A, Z = shapes(t - dt), shapes(t + dt)
        for k, v in shapes(t).items():
            me = s.ob[k].data; me.vertices.foreach_set("co", v.astype(np.float32).ravel()); vel = (Z[k] - A[k]) / (2 * dt); vel[np.linalg.norm(vel, axis=1) > 90] = 0
            me.attributes["velocity"].data.foreach_set("vector", vel.astype(np.float32).ravel()); me.update(); s.ob[k].hide_render = bool(v[0, 2] < -20)
            s.ob[k].color = (an.level(k, t), 0, 0, 1)
        b = an.bump(t); s.ob["corps"].data.attributes["neon"].data.foreach_set("value", np.repeat(np.r_[np.ones(CAP), 1 + 4 * b, np.ones(CAP)], M).astype(np.float32))
        v, c = spark_mesh(t); me = s.sp.data; me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.attributes["col"].data.foreach_set("color", np.c_[np.maximum(c, 0), np.ones(len(c))].astype(np.float32).ravel()); me.update()
        on = an.sm(t, 1.5, 2.4); act = np.array([0, an.YB, .8]) * (1 - on) + np.array([0, 0, 2.2]) * on; end = an.proche(t); act = act * (1 - end) + np.array([.66, an.YB, 1.8]) * end
        s.aim(s.key, (-6, -12 if end < .5 else -13, 9), act, 230 * on * (1 - .88 * end)); s.aim(s.rim, (6, 8 - 9 * end, 8), act, 800 * on * (1 - .8 * end) + 120); s.aim(s.rim2, (-7, 7 - 8 * end, 5.5), act, 420 * on * (1 - .8 * end) + 60); s.aim(s.fill, (1, -19, 5), act, 60 * on * (1 - .9 * end))
        u = an.sm(t, .15, 1.6); s.aim(s.sweep, (-3.2 + 6.4 * u - 2.6 * end, an.YB - 1.9, 2.6), (-1.1 + 2.2 * u, an.YB, .7 + 1.1 * end), 90 * an.sm(t, .1, .5) * (1 - .7 * on) + 60 * end)
        b, _ = an.ball_at(t); vis = t > 15.1
        for o, d, e in zip(s.studio, ((-3.6, -3.4, 2.6), (3.9, -1.6, 1.6), (.3, -1.2, 5.2), (0, 4.6, 3.4)), (150, 190, 120, 420)): s.aim(o, tuple(b + np.array(d) * an.RB / 1.5), tuple(b), e * (an.RB / 1.5) ** 2 * vis); o.hide_render = not vis
        for o, (p, e, c) in zip(s.pts, an.flashes(t)): o.location = p; o.data.energy = float(e) * (1 - .85 * end); o.data.color = c
        s.cam.animation_data_clear()
        for g in (f - 1, f + 1, f):
            p, a, lens, foc, stop = an.camera(t + (g - f) / FPS); s.cam.location = p; s.cam.rotation_euler = (Vector(a) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            s.cam.keyframe_insert("location", frame=g); s.cam.keyframe_insert("rotation_euler", frame=g)
        d = s.cam.data; d.lens = lens; d.shift_y = an.shift(t); d.dof.focus_distance = foc; d.dof.aperture_fstop = stop; s.S.frame_set(f)
    def frame(s, t, path):
        f = round(t * FPS); s.set(t)
        exr = str(path) + ".exr"; s.S.render.filepath = exr; bpy.ops.render.render(write_still=True)
        im = D.images.load(exr); x = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(x); W, H = im.size; D.images.remove(im); os.remove(exr)
        cv2.imwrite(str(path), grade(x.reshape(H, W, 4)[::-1, :, 2::-1].copy(), f))

def grade(a, seed=0):
    """Labo photo : halos, trainees anamorphiques, aberration, vignette, grain."""
    h, w = a.shape[:2]; s = w / 1080; hi = np.maximum(a - .6, 0); hi *= np.minimum(1, 7 / np.maximum(hi.max(2, keepdims=True), 1e-6)); g = sum(k * cv2.GaussianBlur(hi, (0, 0), r * s) for r, k in ((6, .22), (26, .17), (95, .13)))
    x = (a + g + cv2.GaussianBlur(np.maximum(hi - 5, 0), (0, 0), sigmaX=150 * s, sigmaY=2 * s) * .55 * np.array([.35, .55, 1], np.float32)) * 1.22
    m = x.max(2, keepdims=True); n = np.where(m < .62, m, .62 + .38 * (1 - np.exp(-(m - .62) / .38))); x = x * n / np.maximum(m, 1e-6); x = x + (1 - x) * np.clip((m - 4) / 14, 0, .8) * np.array([.45, .72, 1], np.float32)
    for i, z in ((0, 1.0016), (2, .9984)): x[..., i] = cv2.warpAffine(x[..., i], np.float32([[z, 0, w * (1 - z) / 2], [0, z, h * (1 - z) / 2]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
    yy, xx = np.mgrid[0:h, 0:w]; x = x * np.clip(1 - .36 * (((xx / w - .5) / .72) ** 2 + ((yy / h - .5) / .72) ** 2), 0, 1)[..., None]
    x = np.where(x < .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055) + np.random.default_rng(seed).normal(0, .009, (h, w, 1)); return (np.clip(x, 0, 1) * 255).round().astype(np.uint8)

if __name__ == "__main__":
    W, H, q = map(int, sys.argv[1:4]); out = Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True); S = Scene(W, H, q)
    for a in sys.argv[5:]: t = float(a); z = time.time(); S.frame(t, out / f"{t:07.4f}.png"); print("IMAGE", a, round(time.time() - z, 1), "s", flush=True)
