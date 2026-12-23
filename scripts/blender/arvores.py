"""Modela as árvores dos entornos, folha a folha, e renderiza o atlas de vistas usado pelo aplicativo.
Uso: blender -b -P scripts/blender/arvores.py -- <pasta> [espécie…]   (uma imagem por espécie: 8 direções × 4 elevações)
Depois: python scripts/blender/atlas-arvores.py <pasta>   (junta tudo em public/texturas3d/arvores.webp)"""
import math, os, sys
import bpy, numpy as np
ESPECIES = ['carvalho', 'faia', 'betula', 'salgueiro', 'pinheiro', 'abeto', 'cipreste', 'cedro', 'azevinho', 'mallorn', 'oliveira', 'pomar', 'laburno', 'perene', 'nevada', 'morta', 'arbusto', 'junco', 'tufo']
CEL, DIR, ELEV, MEIA = 96, 8, (5, 28, 52, 78), .58   # px por célula, direções, elevações (graus), meia largura da célula (altura da árvore = 1)
TAU = math.tau
lin = lambda h: (np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255]) / 255) ** 2.2


class Arvore:
    def __init__(s, semente): s.r = np.random.default_rng(semente); s.V, s.F, s.C, s.n = [], [], [], 0
    def add(s, V, F, C): V = np.asarray(V, float); s.V.append(V); s.F.append(np.asarray(F) + s.n); s.C.append(np.broadcast_to(C, (len(V), 3))); s.n += len(V)

    def galho(s, pts, r0, r1, cor, n=6):
        P = np.asarray(pts, float); m = len(P); R = np.linspace(r0, r1, m); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        A = np.cross(T, np.where(np.abs(T[:, 2:]) > .9, [[1., 0, 0]], [[0, 0, 1.]])); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); q = np.arange(n) * TAU / n
        V = P[:, None] + R[:, None, None] * (np.cos(q)[None, :, None] * A[:, None] + np.sin(q)[None, :, None] * B[:, None]); i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')); k = (j + 1) % n
        s.add(V.reshape(-1, 3), np.c_[i * n + j, i * n + k, i * n + n + k, i * n + n + j], lin(cor))

    def curva(s, a, b, sobe=.0, torto=.02, m=6):
        t = np.linspace(0, 1, m)[:, None]; P = np.asarray(a) * (1 - t) + np.asarray(b) * t; P[:, 2] += sobe * np.sin(t[:, 0] * math.pi); P[1:-1] += s.r.normal(0, torto, (m - 2, 3)); return P

    def folhas(s, P, N, tam, cores, alonga=1.5, solta=.7):
        """Um losango por folha (ou tufo), virado para fora com alguma desordem."""
        n = len(P); N = N / (np.linalg.norm(N, axis=1)[:, None] + 1e-9) + s.r.normal(0, solta, (n, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; A = np.cross(N, s.r.normal(0, 1, (n, 3))); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(N, A)
        t = tam * s.r.uniform(.6, 1.35, (n, 1)); V = np.stack([P - A * t * alonga, P - B * t * .62, P + A * t * alonga, P + B * t * .62], 1); cs = np.array([lin(c) for c in cores]); C = cs[s.r.integers(0, len(cs), n)] * s.r.uniform(.78, 1.2, (n, 1))
        s.add(V.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4), np.repeat(C, 4, 0))

    def tufo(s, c, raio, n, tam, cores, achata=.8, **k):
        """Copa parcial: folhas concentradas na casca de um elipsoide irregular."""
        D = s.r.normal(0, 1, (n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; q = s.r.random((n, 1)) ** .28; lob = 1 + .18 * np.sin(D[:, :1] * 5 + c[0] * 40) * np.cos(D[:, 1:2] * 4 + c[1] * 30)
        s.folhas(np.asarray(c) + D * q * lob * raio * [1, 1, achata], D + [0, 0, .35], tam, cores, **k)


def redonda(a, tronco, folhas, larg, z0, z1, n=16, tam=.021, folhagem=1100, raio=.15, r_tronco=.032, torto=.02, achata=.8, topo=.75):
    """Folhosa de copa redonda: tronco, galhos até cada tufo e tufos espalhados no envelope da copa."""
    b = z0 + (z1 - z0) * .12; a.galho(a.curva((0, 0, -.02), (a.r.normal(0, .02), a.r.normal(0, .02), z1 * .8), 0, torto * .5, 7), r_tronco, r_tronco * .25, tronco, 8); a.galho([(0, 0, -.03), (0, 0, .05)], r_tronco * 1.6, r_tronco, tronco, 8); m = (z0 + z1) / 2; H = (z1 - z0) / 2
    for i in range(n):
        u = (i + .5) / n; z = -1 + 2 * u; w = math.sqrt(max(0, 1 - abs(z) ** (2.2 if z > 0 else 2.8))); t = i * 2.39996 + a.r.uniform(-.3, .3); R = raio * a.r.uniform(.8, 1.2); f = larg - R * .8
        c = (math.cos(t) * w * f, math.sin(t) * w * f, m + z * (H - R * .7)); a.galho(a.curva((0, 0, min(b + .3 * u, c[2] - .02)), c, .02, torto), r_tronco * .42, .004, tronco, 5); a.tufo(c, R, folhagem, tam, folhas, achata)
    a.tufo((0, 0, m), larg * topo, int(folhagem * 2.5), tam, folhas, H / larg * .85)


def carvalho(a): redonda(a, 0x5b4a38, (0x4c6b2c, 0x5a7a33, 0x3f5c28, 0x6b8440), .5, .2, 1, 20, .02, 1200, .17, .042, .03)
def faia(a): redonda(a, 0x8d8c82, (0x5f8a35, 0x6f9a3e, 0x4d7730, 0x86a850), .37, .17, 1, 20, .019, 1200, .14, .034, .015)
def betula(a):
    for k, (x, y, h) in enumerate(((0, 0, 1), (.09, .05, .86))):
        a.galho(a.curva((x, y, -.02), (x + .05 * (k - .3), y + .03, h * .95), 0, .008, 8), .017, .004, 0xe6e2d6, 7)
        for z in np.linspace(.12, .7, 9): a.galho([(x, y, z), (x + .002, y, z + .008)], .0185, .0185, 0x3a3630, 7)
        for i in range(17): t = i * 2.4 + k; z = .3 + i * .04 * h; q = .2 * math.sin(math.pi * (.25 + .72 * i / 17)); c = (x + math.cos(t) * q, y + math.sin(t) * q, z * h + .03); a.galho(a.curva((x, y, z * h), c, .03, .008), .005, .002, 0xb9b3a4, 4); a.tufo(c, .085, 420, .014, (0x8bab48, 0x9dbb58, 0x76983c, 0xb0c565), 1.25)
def salgueiro(a):
    T = 0x6a5a44; a.galho(a.curva((0, 0, -.02), (.03, .02, .5), 0, .02), .045, .024, T, 8); F = (0x8fa45c, 0x7b9450, 0xa5b673, 0x6b8547)
    for i in range(24):
        t = i * 2.4; q = .4 * math.sqrt((i + .6) / 24); z = 1 - .28 * (q / .4) ** 2 - a.r.uniform(0, .06); c = np.array([math.cos(t) * q, math.sin(t) * q, z - .06]); a.galho(a.curva((.02, .01, .45), c, .08, .015), .012, .003, T, 4); a.tufo(c, .1, 420, .015, F, .7)
        for _ in range(13):
            d = c + a.r.normal(0, .055, 3) * [1, 1, .3]; L = min(d[2] - .05, a.r.uniform(.3, .62)); m = int(L * 120); u = np.linspace(0, 1, m)[:, None]; P = d + np.c_[u * math.cos(t) * .05, u * math.sin(t) * .05, -u * L] + a.r.normal(0, .005, (m, 3)); a.folhas(P, np.tile([math.cos(t), math.sin(t), .1], (m, 1)), .0115, F, 2.2, .5)
def pinheiro(a):
    T = 0x8a5a3a; F = (0x3f5f3c, 0x4b6d45, 0x345234, 0x5a7a4c); a.galho(a.curva((0, 0, -.02), (.03, -.02, .95), 0, .012, 8), .026, .007, T, 8)
    for i in range(20): u = i / 19; t = i * 2.4; z = .42 + .52 * u; q = (.3 - .2 * u) * a.r.uniform(.65, 1.1); c = (math.cos(t) * q, math.sin(t) * q, z + .05); a.galho(a.curva((0, 0, z - .04), c, .02, .01), .009, .003, T, 4); a.tufo(c, a.r.uniform(.085, .125), 700, .013, F, .55, alonga=2.2)
    for i in range(4): t = i * 1.9; a.galho(a.curva((0, 0, .25 + i * .05), (math.cos(t) * .1, math.sin(t) * .1, .27 + i * .05), 0, .005), .006, .002, T, 4)
def abeto(a, larg=.27, F=(0x35543a, 0x41644a, 0x2b4731, 0x4e7355)):
    a.galho([(0, 0, -.02), (0, 0, .97)], .022, .003, 0x5a4634, 7)
    for i in range(24):
        u = i / 23; z = .07 + .88 * u; R = larg * (1 - u) ** .85 + .012; n = max(5, int(11 * (1 - u) + 4))
        for k in range(n):
            t = k * TAU / n + i * 1.3 + a.r.normal(0, .12); L = R * a.r.uniform(.8, 1.12); m = int(60 + 260 * L / larg); v = a.r.random((m, 1)) ** .7; lado = a.r.normal(0, 1, (m, 1)) * (.032 + .05 * v) * (L / larg) ** .5 * (1.15 - v); d = np.array([math.cos(t), math.sin(t), 0]); p = np.array([-d[1], d[0], 0])
            a.folhas(np.array([0, 0, z]) + d * v * L + p * lado + np.array([0, 0, 1]) * (-.16 * L * v * 1.6 + .1 * L * v ** 3 + a.r.normal(0, .006, (m, 1))), np.tile([0, 0, 1.], (m, 1)) + d * .3, .0125, F, 1.9, .45)
    a.tufo((0, 0, .965), .02, 90, .009, F, 2)
def cipreste(a):
    a.galho([(0, 0, -.02), (0, 0, .2)], .018, .015, 0x6b5844); F = (0x2f4a2c, 0x3b5a34, 0x263e27, 0x486a3d)
    for i in range(26): u = i / 25; z = .08 + .87 * u; R = .125 * math.sin(math.pi * min(1, (u * .86 + .14))) ** .62; t = i * 2.4; a.tufo((math.cos(t) * R * .35, math.sin(t) * R * .35, z), max(R * .8, .014), 620, .011, F, 1.5, alonga=2.1, solta=.5)
def cedro(a):
    T = 0x5e4c3a; F = (0x4a6650, 0x587560, 0x3c5644, 0x6a8570); a.galho(a.curva((0, 0, -.02), (0, .02, .93), 0, .008), .04, .01, T, 8)
    for i in range(19):
        u = i / 18; t = i * 2.4; z = .24 + .7 * u; q = .5 * (1 - u ** 2.2) * a.r.uniform(.68, 1) + .03; d = np.array([math.cos(t), math.sin(t), 0]); a.galho(a.curva((0, 0, z - .03), d * q + [0, 0, z + .015], .015, .008), .012, .003, T, 4)
        for v in (.45, .72, .98): c = d * q * v + [0, 0, z + .025]; a.tufo(c + a.r.normal(0, .015, 3), .11 * (1.05 - .25 * v) + .02, 480, .0125, F, .22, alonga=1.7, solta=.4)
def azevinho(a):
    F = (0x24472b, 0x2f5735, 0x1d3a25, 0x477a4c); redonda(a, 0x7c7a70, F, .33, .07, 1, 22, .015, 1300, .12, .028, .01, 1.); D = a.r.normal(0, 1, (260, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; w = np.sqrt(np.clip(1 - D[:, 2] ** 2, 0, 1)); a.folhas(np.c_[D[:, 0] * .33, D[:, 1] * .33, .52 + D[:, 2] * .44], D, .012, (0xc8281f, 0xdc3a2a), .9, .1)
def mallorn(a):
    T = 0xcfcdc2; F = (0xd8a93a, 0xe6bd4e, 0xc4922c, 0xf0d070, 0xb9a13f); a.galho(a.curva((0, 0, -.02), (0, .01, .9), 0, .006, 8), .034, .012, T, 10); a.galho([(0, 0, -.03), (0, 0, .07)], .055, .033, T, 10)
    for i in range(26): u = i / 25; t = i * 2.4; z = .4 + .52 * u; q = .33 * math.sin(math.pi * (.2 + .72 * u)) ** .7 * a.r.uniform(.7, 1.05); c = (math.cos(t) * q, math.sin(t) * q, z + .03); a.galho(a.curva((0, 0, z - .16 + .05 * u), c, .015, .012, 7), .013, .003, T, 5); a.tufo(c, a.r.uniform(.09, .13), 850, .018, F, .7)
    a.tufo((0, 0, .7), .2, 1600, .018, F, 1.1)
def oliveira(a):
    T = 0x7b6d5a; F = (0x8a9a72, 0x76875f, 0xa3b08c, 0x64754f)
    for k in range(3): t = k * 2.1; a.galho(a.curva((.02 * math.cos(t), .02 * math.sin(t), -.02), (.2 * math.cos(t), .2 * math.sin(t), .6), .03, .03, 7), .05, .014, T, 7)
    for i in range(18): t = i * 2.4; u = (i + .5) / 18; q = .37 * math.sqrt(u); c = (math.cos(t) * q, math.sin(t) * q, .9 - .36 * u + a.r.normal(0, .04)); a.galho(a.curva((.12 * math.cos(t), .12 * math.sin(t), .45), c, .03, .015), .011, .003, T, 4); a.tufo(c, .135, 620, .0135, F, .75, alonga=2.1)
def pomar(a):
    F = (0x5d8638, 0x6e9744, 0x4c7230, 0x88ac55); redonda(a, 0x6a5743, F, .43, .24, .98, 14, .019, 900, .16, .034, .03); D = a.r.normal(0, 1, (330, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; a.folhas(np.c_[D[:, 0] * .43, D[:, 1] * .43, .62 + D[:, 2] * .36], D, .016, (0xc9392c, 0xe07a35, 0xd9b23c), .8, .1)
def cachos(a, larg, z0, z1, n, F, comp, tam=.0125):
    for _ in range(n):
        t = a.r.uniform(0, TAU); v = a.r.uniform(-1, .9); w = math.sqrt(1 - v * v) * larg * a.r.uniform(.8, 1.02); p = np.array([math.cos(t) * w, math.sin(t) * w, (z0 + z1) / 2 + v * (z1 - z0) / 2]); L = comp * a.r.uniform(.6, 1.2); m = 14; u = np.linspace(0, 1, m)[:, None]
        a.folhas(p - [0, 0, 1] * u * L + a.r.normal(0, .006, (m, 3)) * (1.2 - u), np.tile([math.cos(t), math.sin(t), .1], (m, 1)), tam, F, 1, .6)
def laburno(a): redonda(a, 0x6f6550, (0x6d8f3f, 0x7ea04a, 0x5b7c35), .42, .2, 1, 16, .017, 750, .15, .028, .02); cachos(a, .43, .22, 1, 300, (0xf2cf32, 0xf8dd58, 0xe0b41f), .15)
def perene(a): redonda(a, 0x6d5f4c, (0x356338, 0x437846, 0x2b532f, 0x5a9058), .36, .1, 1, 22, .017, 1250, .13, .03, .012, .95); cachos(a, .36, .14, 1, 60, (0xf0d9c4, 0xffffff, 0xe8b7c0), .03, .01)
def nevada(a): redonda(a, 0x8a8478, (0x5f8f5e, 0x76a36e), .4, .18, 1, 16, .016, 450, .14, .028, .02); redonda(a, 0x8a8478, (0xffffff, 0xf4f2ea, 0xe9eef0, 0xfaf0f0), .42, .2, 1, 18, .014, 850, .15, .02, .02)
def morta(a, T=0x6d6152):
    def rama(p, d, L, r, n):
        q = p + d * L; a.galho(a.curva(p, q, .01, L * .05, 5), r, r * .5, T, 5)
        if n:
            for k in range(a.r.integers(2, 5)): e = d + a.r.normal(0, .55, 3) + [0, 0, .12]; e /= np.linalg.norm(e); rama(p + d * L * a.r.uniform(.45, 1), e, L * a.r.uniform(.5, .75), r * .5, n - 1)
    rama(np.array([0, 0, -.02]), np.array([.03, .02, 1.]), .42, .034, 4)
def arbusto(a):
    F = (0x5d7038, 0x6c7f42, 0x4e602f, 0x808a4c)
    for i in range(11): t = i * 2.4; q = .4 * math.sqrt(i / 11); R = a.r.uniform(.14, .23); c = (math.cos(t) * q, math.sin(t) * q, R * .8 + a.r.uniform(0, .22) * (1 - q)); a.tufo(c, R, 1000, .02, F, .95)
def junco(a):
    n = 420; t = a.r.uniform(0, TAU, n); q = .42 * np.sqrt(a.r.random(n)); B = np.c_[np.cos(t) * q, np.sin(t) * q, np.zeros(n)]; H = a.r.uniform(.45, 1, n) * (1 - .35 * q); d = a.r.normal(0, .13, (n, 2)) + np.c_[np.cos(t), np.sin(t)] * .1
    for k in range(n):
        p = [B[k], B[k] + [d[k, 0] * .35, d[k, 1] * .35, H[k] * .6], B[k] + [d[k, 0], d[k, 1], H[k]]]; a.galho(p, .008, .002, (0x8a9a52, 0x9aa65e, 0x76864a, 0xb3a869)[k % 4], 3)
        if k % 5 == 0: a.galho([p[2], np.array(p[2]) + [0, 0, .07]], .013, .011, 0x6d4a2c, 5)

def tufo(a):
    """Folhagem clara e sem tronco, tingida pelo aplicativo: compõe as copas das árvores gigantes."""
    F = (0xffffff, 0xe6e6e6, 0xf4f4f4, 0xcfcfcf)
    for i in range(15): t = i * 2.4; q = .27 * math.sqrt(i / 15); a.tufo((math.cos(t) * q, math.sin(t) * q, .5 + .22 * math.sin(i * 1.7)), a.r.uniform(.17, .25), 800, .022, F, .9)


def renderizar(nome, pasta):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; a = Arvore(ESPECIES.index(nome) * 17 + 3); globals()[nome](a); V, F, C = np.concatenate(a.V), a.F, np.concatenate(a.C)
    esc = 1 / V[:, 2].max(); V = V * esc; lado = np.abs(V[:, :2]).max(); V = V if lado < .55 else V * [.55 / lado, .55 / lado, 1]
    C = C * (.62 + .5 * np.clip(V[:, 2:3], 0, 1))   # a parte de cima recebe mais céu
    me = bpy.data.meshes.new(nome); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); f = np.concatenate(F).astype('i4'); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype='i4') * 4); me.update(calc_edges=True)
    c = me.color_attributes.new('cor', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f4').ravel())
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); k = nt.nodes.new('ShaderNodeVertexColor'); k.layer_name = 'cor'; d = nt.nodes.new('ShaderNodeBsdfDiffuse'); t = nt.nodes.new('ShaderNodeBsdfTranslucent'); x = nt.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = .3
    for n in (d, t): nt.links.new(k.outputs[0], n.inputs[0])
    nt.links.new(d.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); me.materials.append(m)
    L = 2 * MEIA; esp = 3.   # as cópias ficam afastadas em profundidade alternada para não sombrear as vizinhas
    for j, e in enumerate(ELEV):
        for i in range(DIR):
            ob = bpy.data.objects.new(f'{i}{j}', me); s.collection.objects.link(ob); th = -math.radians(90 - e)
            from mathutils import Matrix, Vector
            ob.matrix_world = Matrix.Translation(((i + .5) * L, -(j + .5) * L, esp * ((i + j) % 2 + 2 * (j % 2)))) @ Matrix.Rotation(th, 4, 'X') @ Matrix.Rotation(i * TAU / DIR, 4, 'Z') @ Matrix.Translation((0, 0, -.5))
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.35
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'; cd.ortho_scale = DIR * L; cd.clip_end = 100; co = bpy.data.objects.new('c', cd); s.collection.objects.link(co); co.location = (DIR * L / 2, -len(ELEV) * L / 2, 30); s.camera = co
    r = s.render; r.engine = 'CYCLES'; s.cycles.samples = 64; s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.cycles.filter_width = 1.1; r.film_transparent = True; r.resolution_x, r.resolution_y = DIR * CEL, len(ELEV) * CEL; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; r.filepath = os.path.join(pasta, nome + '.png'); bpy.ops.render.render(write_still=True)
    print(f'ESPECIE {nome}: {len(f)} faces', flush=True)


if __name__ == '__main__':
    pasta, *so = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(pasta, exist_ok=True)
    for n in so or ESPECIES: renderizar(n, os.path.abspath(pasta))
