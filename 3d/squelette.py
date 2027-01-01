"""Cameleon en lignes articulees. Coordonnees : pixels de assets/cameleon.png (y vers le bas)."""
import math
import numpy as np

def bez(*p, n=40):
    p = np.array(p, float); u = np.linspace(0, 1, n)[:, None]
    return (1-u)**3*p[0] + 3*(1-u)**2*u*p[1] + 3*(1-u)*u*u*p[2] + u**3*p[3]

def arc(cx, cy, r, a, b, n=36):
    t = np.linspace(a, b, n); return np.c_[cx + r*np.cos(t), cy + r*np.sin(t)]

PI = math.pi
SPIRAL = np.vstack([arc(264.5, 742, 57, PI, 2*PI), arc(225, 742, 96.5, 0, PI)[1:], arc(264.5, 742, 136.5, PI, 2*PI)[1:], arc(225, 742, 176.5, 0, PI)[1:]])
BACK = bez((48.5, 742), (48.5, 455), (208, 293), (495, 293), n=60)[1:]
CASQUE = bez((495, 293), (578, 293), (602, 205), (566, 105))[1:]
HEAD = bez((566, 105), (760, 157), (908, 283), (976, 455), n=50)[1:]
SNOUT = bez((976, 455), (992, 500), (968, 541), (912, 549), n=24)[1:]
LIP = np.c_[np.linspace(912, 657, 24), np.full(24, 549)][1:]
BODY = np.vstack([SPIRAL, BACK, CASQUE, HEAD, SNOUT, LIP])
NS = len(SPIRAL)
STRIPES = [bez((163, 551), (218, 437), (317, 381), (454, 371)), bez((274, 520), (316, 478), (373, 453), (443, 446))]
THROAT = bez((510, 697), (640, 697), (742, 642), (775, 549))
LEG = np.c_[np.full(20, 645.5), np.linspace(684, 828, 20)]
FOOT = np.vstack([bez((566, 919), (566, 869), (601, 828), (645.5, 828)), bez((645.5, 828), (690, 828), (725, 869), (725, 919))[1:]])
EYE, HINGE, R_LINE = (731, 390), (657, 549), 21.2

# pattes de la pose finale, accrochees a la barre du F
V = lambda x, y: (731 + (x - 1207) * .9768, 390 + (y - 415) * .9768)
def loop(dx):
    f = lambda *p: bez(*[V(x + dx, y) for x, y in p], n=24)
    return np.vstack([f((998, 893), (1036, 915), (1050, 965), (1046, 1020)), f((1046, 1020), (1042, 1100), (1026, 1147), (987, 1147))[1:],
                      f((987, 1147), (948, 1147), (936, 1095), (938, 1025))[1:], f((938, 1025), (941, 955), (962, 912), (998, 893))[1:]])
GRIP = [bez(V(981, 729), V(968, 790), V(978, 830), V(996, 885)), bez(V(1183, 700), V(1222, 752), V(1234, 815), V(1231, 885)), loop(0), loop(232)]
THROAT_GRIP = bez(V(981, 729), V(1120, 729), V(1225, 680), V(1251, 578))

if __name__ == "__main__":
    import cv2
    a = cv2.imread("assets/cameleon.png", -1)[..., 3] > 127
    def draw(ls, size=1024):
        m = np.zeros((size, size), np.uint8)
        for l in ls: cv2.polylines(m, [np.round(l * 16).astype(np.int32)], False, 255, 42, cv2.LINE_AA, 4)
        return m > 127
    b = draw([BODY, *STRIPES, THROAT, LEG, FOOT])
    print("fidelite au dessin (recouvrement) :", round((a & b).sum() / (a | b).sum(), 4))
    p = cv2.imread("assets/cameleon_pose.png", -1)[..., 3]; M = np.float32([[1/1.365, 0, 731 - 1609.6/1.365], [0, 1/1.365, 390 - 553.7/1.365]])
    p = cv2.warpAffine(p, M, (1300, 1300)) > 127; q = draw([BODY, *STRIPES, THROAT_GRIP, *GRIP], 1300)
    # le dessin s'interrompt la ou les boucles passent derriere le F : ces points sont exclus
    c = ~cv2.dilate((cv2.warpAffine(cv2.imread("assets/cameleon_pose.png", -1)[..., 3], M, (1300, 1300)) < 0).astype(np.uint8), np.ones((3, 3))).astype(bool)
    print("fidelite, pose finale :", round((p & q).sum() / (p | q).sum(), 4))
    im = np.zeros((1300, 2324, 3), np.uint8); im[:1024, :1024, 2] = a*255; im[:1024, :1024, 1] = b*255; im[:, 1024:, 2] = p*255; im[:, 1024:, 1] = q*255
    cv2.imwrite("out/sq.png", cv2.resize(im, None, fx=.6, fy=.6, interpolation=3))
