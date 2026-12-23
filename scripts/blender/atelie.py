"""Ateliê: peças de arquitetura, relevo, vegetação e navios para os sítios em 3D do atlas.

Tudo em km, Z para cima, X leste, Y norte. As peças são acumuladas em NumPy por (nó, material) e só no fim
viram objetos do Blender, que assa a oclusão de ambiente (Cycles) e exporta o GLB (ver montar.py).
Cores entram em sRGB (0xRRGGBB) e vão por vértice; as texturas do aplicativo são neutras e as multiplicam.
"""
import math
from contextlib import contextmanager
import numpy as np

TAU = math.tau
# Tamanho (km) que um ladrilho de textura cobre, na escala 1.
LADRILHO = dict(claro=.09, cantaria=.045, rustica=.05, telha=.03, palha=.03, madeira=.03, rocha=.16, relva=.12, solo=.12, calcamento=.05, reboco=.06)
SEM_TEXTURA = {'metal', 'agua', 'vao', 'tecido', 'folhagem', 'luz', 'luzfria', 'luzmorgul', 'polido', 'veu'}


def lin(c):
    if not isinstance(c, (int, np.integer)):
        c = np.asarray(c, float)
        return c[..., :3]
    v = np.array([c >> 16 & 255, c >> 8 & 255, c & 255]) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def misto(a, b, t):
    t = np.asarray(t, float)[..., None]
    return lin(a) * (1 - t) + lin(b) * t


def suave(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ ruído de gradiente 3D
def ruido(p, semente=0):
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    def grad(dx, dy, dz):
        h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + semente * 1274126177) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        h ^= h >> 16
        a, b = (h & 0xffff) / 65535 * TAU, ((h >> 16) & 0xffff) / 32767.5 - 1
        r = np.sqrt(1 - b * b)
        return r * np.cos(a) * (f[..., 0] - dx) + r * np.sin(a) * (f[..., 1] - dy) + b * (f[..., 2] - dz)
    l = lambda a, b, t: a + (b - a) * t
    return 1.5 * l(l(l(grad(0, 0, 0), grad(1, 0, 0), u[..., 0]), l(grad(0, 1, 0), grad(1, 1, 0), u[..., 0]), u[..., 1]),
                   l(l(grad(0, 0, 1), grad(1, 0, 1), u[..., 0]), l(grad(0, 1, 1), grad(1, 1, 1), u[..., 0]), u[..., 1]), u[..., 2])


def fbm(p, oitavas=4, semente=0, crista=False):
    p, s, a = np.asarray(p, float), 0, 1.0
    for k in range(oitavas):
        n = ruido(p * 2 ** k, semente + k * 17)
        s = s + a * ((1 - 2 * np.abs(n)) if crista else n)
        a *= .5
    return s


def xyz(x, y, z=0.):
    return np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)), -1)


# ------------------------------------------------------------------ caixa chanfrada (topologia única)
def _chanfrada():
    S = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    ind = {(s, e): i * 3 + e for i, s in enumerate(S) for e in range(3)}
    pos = lambda s, e: np.array([s[k] * (1 if k == e else .8) for k in range(3)])
    faces = []
    for e in range(3):
        o = [k for k in range(3) if k != e]
        for sg in (-1, 1):
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]; s[e] = sg; s[o[0]] = a; s[o[1]] = b; q.append((tuple(s), e))
            faces.append((q, (e, sg)))
    for a in range(3):
        for b in range(a + 1, 3):
            c = 3 - a - b
            for sa in (-1, 1):
                for sb in (-1, 1):
                    s0, s1 = [0] * 3, [0] * 3
                    s0[a] = s1[a] = sa; s0[b] = s1[b] = sb; s0[c], s1[c] = -1, 1
                    faces.append(([(tuple(s0), a), (tuple(s1), a), (tuple(s1), b), (tuple(s0), b)], None))
    quads, topo_ok = [], []
    for q, tag in faces:
        P = np.array([pos(*v) for v in q]); n = np.cross(P[2] - P[0], P[3] - P[1])
        if n @ P.mean(0) < 0: q = q[::-1]
        quads.append([ind[v] for v in q]); topo_ok.append(tag != (2, -1))
    tris = []
    for s in S:
        q = [(s, 0), (s, 1), (s, 2)]; P = np.array([pos(*v) for v in q])
        if np.cross(P[1] - P[0], P[2] - P[0]) @ P.mean(0) < 0: q = q[::-1]
        tris.append([ind[v] for v in q])
    sinal = np.array([[s[k] for k in range(3)] for s in S for _ in range(3)], float)
    recuo = np.array([[0 if k == e else 1 for k in range(3)] for s in S for e in range(3)], float)
    return sinal, recuo, np.array([q for q, t in zip(quads, topo_ok) if t]), np.array(tris)


_CH = _chanfrada()
_CX_V = np.array([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0), (-.5, -.5, 1), (.5, -.5, 1), (.5, .5, 1), (-.5, .5, 1)], float)
_CX_F = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def mat4(x=0., y=0., z=0., ang=0., sx=1., sy=None, sz=None):
    c, s = math.cos(ang), math.sin(ang); sy = sx if sy is None else sy; sz = sx if sz is None else sz
    return np.array([[c * sx, -s * sy, 0, x], [s * sx, c * sy, 0, y], [0, 0, sz, z], [0, 0, 0, 1.]])


# A ordem das faixas do atlas de vistas (arvores.py).
ESPECIES = ['carvalho', 'faia', 'betula', 'salgueiro', 'pinheiro', 'abeto', 'cipreste', 'cedro', 'azevinho', 'mallorn', 'oliveira', 'pomar', 'laburno', 'perene', 'nevada', 'morta', 'arbusto', 'junco', 'tufo']


class Atelie:
    def __init__(s, semente=1, escala=1.0):
        s.partes, s.nos, s.plantas = {}, {'Cidade': (None, np.eye(4))}, {}
        s.no, s.pilha, s.escala, s.rng, s.moldes = 'Cidade', [np.eye(4)], escala, np.random.default_rng(semente), {}; s.ladrilho = {}   # tamanhos próprios do sítio, em km, por material

    # -------------------------------------------------------------- estado
    @contextmanager
    def em(s, x=0., y=0., z=0., ang=0., sx=1., sy=None, sz=None, M=None):
        s.pilha.append(s.pilha[-1] @ (mat4(x, y, z, ang, sx, sy, sz) if M is None else M))
        try: yield s
        finally: s.pilha.pop()

    @contextmanager
    def grupo(s, nome, pai=None, matriz=None):
        """Nó próprio no GLB; a matriz fica no nó, e as peças dentro dele são locais."""
        ant, pil = s.no, s.pilha
        s.nos.setdefault(nome, (pai, np.eye(4) if matriz is None else matriz))
        s.no = nome
        if matriz is not None: s.pilha = [np.eye(4)]
        try: yield s
        finally: s.no, s.pilha = ant, pil

    def r(s, a=0., b=1.): return a + (b - a) * s.rng.random()
    def tom(s, cor, v=.08):
        return np.clip(lin(cor) * (1 + s.r(-v, v)), 0, 1)

    def _guardar(s, mat, V, N, C, Q, UV, F):
        M = s.pilha[-1]; A = M[:3, :3]
        V = V @ A.T + M[:3, 3]
        it = np.linalg.inv(A).T
        N = N @ it.T; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        Q2 = Q @ it.T; Q2 = Q2 / np.maximum(np.linalg.norm(Q2, axis=1, keepdims=True), 1e-12)
        if np.linalg.det(A) < 0: F = F[:, ::-1]
        s.partes.setdefault((s.no, mat), []).append((V, N, C, np.where(np.isfinite(Q), Q2, Q), UV, F))

    def add(s, mat, V, F, cor, uv=None, N=None, organico=False):
        """F: polígonos (m, k), anti-horários vistos de fora. Sem uv: projeção plana por face."""
        V, F = np.asarray(V, float), np.asarray(F, int)
        if not len(F): return
        C = lin(cor) if isinstance(cor, (int, np.integer)) else np.asarray(cor, float)
        if C.ndim == 1: C = np.broadcast_to(C, (len(V), len(C)))
        if C.shape[1] == 3: C = np.c_[C, np.ones(len(C))]
        P = V[F]
        fn = np.cross(P[:, 2] - P[:, 0], (P[:, 3] - P[:, 1]) if F.shape[1] > 3 else (P[:, 1] - P[:, 0]))
        if F.shape[1] == 3: fn = -fn
        k = F.shape[1]
        leque = np.array([(0, i, i + 1) for i in range(1, k - 1)])
        if organico or (uv is not None and N is None):
            N = np.zeros_like(V)
            for j in range(k): np.add.at(N, F[:, j], fn)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
        if uv is not None:
            T = F[:, leque].reshape(-1, 3)
            return s._guardar(mat, V, N, C, np.full_like(V, np.nan), np.asarray(uv, float), T)
        if organico:
            eixo = np.abs(fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20) * [1, 1, 1.15]).argmax(1)
            T = F[:, leque].reshape(-1, 3); e = np.repeat(eixo, len(leque))
            ch, inv = np.unique(T * 3 + e[:, None], return_inverse=True)
            v, ax = ch // 3, ch % 3
            Q = np.eye(3)[ax]
            return s._guardar(mat, V[v], N[v], C[v], Q, np.zeros((len(v), 2)), inv.reshape(-1, 3))
        fn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
        Nf = np.repeat(fn, k, 0); base = np.arange(len(F)) * k
        T = (base[:, None, None] + leque[None]).reshape(-1, 3)
        s._guardar(mat, P.reshape(-1, 3), Nf if N is None else N[F].reshape(-1, 3), C[F].reshape(-1, 4), Nf, np.zeros((len(Nf), 2)), T)

    # -------------------------------------------------------------- moldes repetidos
    def molde(s, chave, fazer):
        if chave not in s.moldes:
            m = Atelie(abs(hash(str(chave))) % 9973, s.escala); m.moldes = s.moldes; fazer(m)
            s.moldes[chave] = {}
            for (_, mat), ps in m.partes.items():
                d = np.cumsum([0] + [len(p[0]) for p in ps])
                s.moldes[chave][mat] = tuple(np.concatenate([p[i] for p in ps]) for i in range(5)) + (np.concatenate([p[5] + o for p, o in zip(ps, d)]),)
        return s.moldes[chave]

    def carimbar(s, chave, fazer, Ms, tons=None):
        """Repete um molde em N matrizes 4×4; tons multiplica a cor de cada cópia."""
        Ms = np.asarray(Ms, float).reshape(-1, 4, 4)
        if not len(Ms): return
        tpl = s.molde(chave, fazer)
        G = s.pilha[-1] @ Ms; A = G[:, :3, :3]; it = np.linalg.inv(A).transpose(0, 2, 1); neg = np.linalg.det(A) < 0
        un = lambda X: X / np.maximum(np.linalg.norm(X, axis=-1, keepdims=True), 1e-12)
        for mat, (V, N, C, Q, UV, F) in tpl.items():
            n, m = len(Ms), len(V)
            VV = (np.einsum('nij,vj->nvi', A, V) + G[:, None, :3, 3]).reshape(-1, 3)
            NN = un(np.einsum('nij,vj->nvi', it, N)).reshape(-1, 3); QQ = un(np.einsum('nij,vj->nvi', it, Q)).reshape(-1, 3)
            CC = np.tile(C, (n, 1))
            if tons is not None and mat not in ('vao', 'luz', 'luzfria', 'luzmorgul'):
                CC[:, :3] = np.clip(CC[:, :3] * np.repeat(np.asarray(tons, float).reshape(n, -1), m, 0), 0, 1)
            FF = np.where(neg[:, None, None], F[None, :, ::-1], F[None]) + (np.arange(n) * m)[:, None, None]
            s.partes.setdefault((s.no, mat), []).append((VV, NN, CC, QQ, np.tile(UV, (n, 1)), FF.reshape(-1, 3)))

    # -------------------------------------------------------------- sólidos
    def caixa(s, mat, cor, x, y, z, w, d, h, ang=0., bisel=None, afina=1.):
        """Apoiada em z; bisel em km (None: proporcional), afina: escala do topo."""
        b = min(w, d, h) * .07 if bisel is None else min(bisel, min(w, d, h) * .45)
        with s.em(x, y, z, ang):
            if b <= 0:
                V = _CX_V * [w, d, h]
                if afina != 1: V[4:, :2] *= afina
                return s.add(mat, V, _CX_F, cor)
            sg, rc, Q, T = _CH
            V = sg * (np.array([w, d, h]) / 2 - rc * b); V[:, 2] += h / 2
            if afina != 1: V[:, :2] *= 1 + (afina - 1) * V[:, 2:3] / h
            s.add(mat, V, Q, cor); s.add(mat, V, T, cor)

    def prisma(s, mat, cor, pts, z0, z1, topo=True, cor_topo=None, mat_topo=None, afina=1.):
        P = np.asarray(pts, float); n = len(P)
        if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: P = P[::-1]
        c = P.mean(0); T = c + (P - c) * afina
        V = np.r_[np.c_[P, np.full(n, z0)], np.c_[T, np.full(n, z1)]]
        i = np.arange(n); j = (i + 1) % n
        s.add(mat, V, np.c_[i, j, j + n, i + n], cor)
        if topo:
            tris = _triangular(T)
            s.add(mat_topo or mat, np.c_[T, np.full(n, z1)], tris, cor if cor_topo is None else cor_topo)

    def torno(s, mat, cor, perfil, n=20, x=0., y=0., z=0., liso=False, tampa=True, facetado=False, a0=0., arco=TAU, sx=1., sy=1.):
        """Revolução de um perfil [(raio, z)…] de baixo para cima; liso funde as quinas do perfil."""
        pf = np.asarray(perfil, float); a = a0 + np.linspace(0, arco, n + 1); ca, sa = np.cos(a), np.sin(a)
        with s.em(x, y, z, 0, sx, sy, 1):
            d = np.diff(pf, axis=0); comp = np.hypot(d[:, 0], d[:, 1]); cs = np.r_[0, np.cumsum(comp)]
            nn = np.c_[d[:, 1], -d[:, 0]] / np.maximum(comp, 1e-12)[:, None]
            rm = max(pf[:, 0].max(), 1e-9)
            for k in range(len(d)):
                if comp[k] < 1e-9: continue
                na = nn[k] if not liso or k == 0 else nn[k - 1] + nn[k]; nb = nn[k] if not liso or k == len(d) - 1 else nn[k] + nn[k + 1]
                V, N, UV = [], [], []
                for (r, zz), nr, v in ((pf[k], na, cs[k]), (pf[k + 1], nb, cs[k + 1])):
                    V.append(np.c_[r * ca, r * sa, np.full(n + 1, zz)]); N.append(np.c_[nr[0] * ca, nr[0] * sa, np.full(n + 1, nr[1])]); UV.append(np.c_[a * rm, np.full(n + 1, v)])
                V, N, UV = map(np.concatenate, (V, N, UV)); i = np.arange(n); F = np.c_[i, i + 1, i + n + 2, i + n + 1]
                if facetado: s.add(mat, V, F, cor)
                else: s.add(mat, V, F, cor, UV, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12))
            if tampa and pf[-1, 0] > 1e-7:
                V = np.r_[np.c_[pf[-1, 0] * ca, pf[-1, 0] * sa, np.full(n + 1, pf[-1, 1])], [[0, 0, pf[-1, 1]]]]
                i = np.arange(n); s.add(mat, V, np.c_[i, i + 1, np.full(n, n + 1)], cor)

    def cilindro(s, mat, cor, x, y, z, r, h, n=16, r2=None, **k):
        s.torno(mat, cor, [(r, 0), (r if r2 is None else r2, h)], n, x, y, z, **k)

    def tubo(s, mat, cor, pts, r, n=6, r2=None):
        """Galhos, vergas e cabos: tubo por uma linha de pontos."""
        P = np.asarray(pts, float); m = len(P); d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        ref = np.where(np.abs(d[:, 2:3]) > .9, [[1., 0, 0]], [[0., 0, 1]]); u = np.cross(ref, d); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u)
        R = np.linspace(r, r if r2 is None else r2, m); a = np.linspace(0, TAU, n, endpoint=False)
        N = u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
        V = P[:, None] + N * R[:, None, None]; i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % n
        s.add(mat, V.reshape(-1, 3), np.c_[i * n + j, i * n + k, i * n + n + k, i * n + n + j], cor, np.zeros((m * n, 2)), N.reshape(-1, 3))

    def esfera(s, mat, cor, x, y, z, rx, ry=None, rz=None, n=12, meia=False):
        t = np.linspace(0 if meia else -math.pi / 2, math.pi / 2, (n // 2 if meia else n) // 2 * 2 // (1 if meia else 2) + 1)
        with s.em(x, y, z, 0, rx, ry, rz): s.torno(mat, cor, np.c_[np.maximum(np.cos(t), 0), np.sin(t)], n, liso=True, tampa=False)

    # -------------------------------------------------------------- coberturas
    def duas_aguas(s, mat, cor, x, y, z, w, d, h, ang=0., beiral=.12, parede=None, cor_parede=0xd8cfb8, curva=0., viga=None):
        """Cumeeira ao longo de X. curva > 0 abre a beirada (telhado élfico ou de palha)."""
        W, Dd = w / 2 * (1 + beiral * .7), d / 2 * (1 + beiral); k = 5 if curva else 2
        t = np.linspace(0, 1, k); yy = Dd * t; zz = h * (1 - t) + (-curva * h * np.sin(np.pi * t) * .5) - h * beiral * t * .5
        e = max(h * .07, .0004)
        with s.em(x, y, z, ang):
            for sg in (1, -1):
                V = np.array([(px, sg * a, b + o) for o in (0, -e) for a, b in zip(yy, zz) for px in (-W, W)])
                F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k - 1)] + [(2 * i + 2 * k + 1, 2 * i + 3 + 2 * k, 2 * i + 2 + 2 * k, 2 * i + 2 * k) for i in range(k - 1)]
                F += [(2 * k - 2, 4 * k - 2, 4 * k - 1, 2 * k - 1)] + [(2 * i, 2 * i + 2 * k, 2 * i + 2 + 2 * k, 2 * i + 2) for i in range(k - 1)] + [(2 * i + 3, 2 * i + 3 + 2 * k, 2 * i + 1 + 2 * k, 2 * i + 1) for i in range(k - 1)]
                F = np.array(F); s.add(mat, V, F[:, ::-1] if sg > 0 else F, cor)
            if parede:
                for sg in (1, -1):
                    V = np.array([(sg * w / 2, -d / 2, 0), (sg * w / 2, d / 2, 0), (sg * w / 2, 0, h * .97)]); s.add(parede, V, [(0, 1, 2)] if sg > 0 else [(1, 0, 2)], cor_parede)
            s.caixa(viga or mat, np.clip(lin(cor) * .8, 0, 1), 0, 0, h - e, 2 * W * 1.005, d * .05, e * 2.2, bisel=0)

    def quatro_aguas(s, mat, cor, x, y, z, w, d, h, ang=0., beiral=.1, curva=0., cumeeira=None):
        if w < d: w, d, ang = d, w, ang + math.pi / 2
        c = max(w - d, 0) / 2 if cumeeira is None else cumeeira * w / 2
        k = 5 if curva else 2; t = np.linspace(0, 1, k); W, Dd = w / 2 * (1 + beiral), d / 2 * (1 + beiral * w / d)
        zz = h * (1 - t) - curva * h * np.sin(np.pi * t) * .5 - h * beiral * .4 * t; e = max(h * .06, .0003)
        an = [np.array([(sx * (c + (W - c) * a), sy * Dd * a, b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for a, b in zip(t, zz)]
        an.append(an[-1] - [0, 0, e]); V = np.concatenate(an); F = []
        for i in range(k):
            for q in range(4):
                p = (q + 1) % 4; F.append((4 * i + 4 + q, 4 * i + 4 + p, 4 * i + p, 4 * i + q))
        with s.em(x, y, z, ang):
            s.add(mat, V, F, cor)
            if c > 0: s.caixa(mat, np.clip(lin(cor) * .8, 0, 1), 0, 0, h - e, 2 * c + d * .05, d * .05, e * 2, bisel=0)

    def coruchéu(s, mat, cor, x, y, z, r, h, n=16, facetado=False, ouro=0xd9b35a):
        s.torno(mat, cor, [(r * .96, -h * .02), (r * 1.06, 0), (r * .72, h * .22), (r * .36, h * .58), (r * .05, h)], n, x, y, z, liso=not facetado, facetado=facetado)
        if ouro is not None: s.torno('metal', ouro, [(r * .05, 0), (r * .1, h * .05), (r * .03, h * .09), (0, h * .22)], 6, x, y, z + h * .98)

    def cupula(s, mat, cor, x, y, z, r, h, n=28, nervuras=8, cor_nervura=None, lanterna=True, ouro=0xd9b35a):
        t = np.linspace(0, math.pi / 2, 9); pf = np.c_[r * np.cos(t), h * np.sin(t)]
        s.torno(mat, cor, pf, n, x, y, z, liso=True, tampa=False)
        for i in range(nervuras):
            a = i * TAU / nervuras; s.tubo(mat, cor_nervura if cor_nervura is not None else np.clip(lin(cor) * .72, 0, 1), np.c_[x + pf[::2, 0] * math.cos(a) * 1.005, y + pf[::2, 0] * math.sin(a) * 1.005, z + pf[::2, 1]], r * .022, 4)
        if lanterna:
            s.cilindro('cantaria', 0xe9e0cb, x, y, z + h * .97, r * .13, r * .2, 8); s.torno('metal', ouro, [(r * .17, 0), (r * .1, r * .08), (r * .015, r * .16), (0, r * .42)], 8, x, y, z + h * .97 + r * .2)

    # -------------------------------------------------------------- vãos (parede no plano XZ local, exterior em −Y)
    def _arco(s, w, h, k=5, ogiva=False):
        """Contorno do vão: sobe pela esquerda, arco, desce pela direita."""
        im = h - w * (.8 if ogiva else .5); a = np.linspace(math.pi, 0, 2 * k - 1)
        if ogiva:
            t = np.linspace(0, 1, k); e = np.c_[-w / 2 * np.cos(t * math.pi / 2) ** .9, im + (h - im) * np.sin(t * math.pi / 2)]; arco = np.r_[e, e[:-1][::-1] * [-1, 1]]
        else: arco = np.c_[w / 2 * np.cos(a), im + w / 2 * np.sin(a)]
        return np.r_[[(-w / 2, 0)], arco, [(w / 2, 0)]]

    def _janela(estilo, cor, luz):
        def f(a):
            tipo = estilo
            if tipo == 'leve':
                a.add(luz or 'vao', [(-.32, -.04, 0), (.32, -.04, 0), (.32, -.04, .9), (-.32, -.04, .9)], [(0, 1, 2, 3)], 0xffc774 if luz else 0x23282c)
                return a.add('cantaria', [(-.5, -.16, .9), (.5, -.16, .9), (.5, -.16, 1.08), (-.5, -.16, 1.08), (.5, 0, 1.08), (-.5, 0, 1.08)], [(0, 1, 2, 3), (3, 2, 4, 5)], cor)
            P = a._arco(.62, .9, 3, tipo == 'ogiva') if tipo != 'reta' else np.array([(-.31, 0), (-.31, .9), (.31, .9), (.31, 0)])
            n = len(P); i = np.arange(n - 1)
            E = np.c_[P[:, 0] * 1.42, np.where(P[:, 1] > 0, P[:, 1] + .13, 0)] if tipo != 'reta' else np.array([(-.44, 0), (-.44, 1.03), (.44, 1.03), (.44, 0)])
            f3 = lambda Q, y: np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]]
            a.add(luz or 'vao', f3(P, -.02), _triangular(P)[:, :], 0xffc774 if luz else 0x1c2024)
            V = np.r_[f3(P, -.16), f3(E, -.16), f3(E, 0), f3(P, -.02)]
            a.add('cantaria', V, np.r_[np.c_[i, i + n, i + 1 + n, i + 1], np.c_[i + 3 * n, i, i + 1, i + 1 + 3 * n]][:, ::-1], cor)
            a.add('cantaria', [(-.53, -.26, -.09), (.53, -.26, -.09), (.53, -.26, .01), (-.53, -.26, .01), (.53, 0, .01), (-.53, 0, .01)], [(0, 1, 2, 3), (3, 2, 4, 5)], cor)
        return f

    def janelas(s, x0, y0, x1, y1, z, h, passo, w, estilo='arco', cor=0xe9e0cb, luz=None, prof=None, margem=.5, porta=None):
        """Fila de janelas na fachada (x0,y0)→(x1,y1), com o exterior à direita do sentido."""
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / passo - margem * .4)); a = math.atan2(y1 - y0, x1 - x0); t = (np.arange(n) + .5) / n
        M = [mat4(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, z, a, w, prof or w, h) for i, k in enumerate(t) if i != porta]
        s.carimbar(('jan', estilo, cor if isinstance(cor, int) else str(cor), luz), Atelie._janela(estilo, cor, luz), M)

    def fachadas(s, x, y, z, w, d, h, ang, andar, passo, larg, **k):
        """Janelas nas quatro faces de um volume, em todos os andares que cabem."""
        c, sn = math.cos(ang), math.sin(ang); q = [(x + a * w / 2 * c - b * d / 2 * sn, y + a * w / 2 * sn + b * d / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for f in range(max(1, int(h / andar))):
            for i in range(4): s.janelas(*q[i], *q[(i + 1) % 4], z + andar * (f + .28), andar * .55, passo, larg, **k)

    def parede_arcos(s, mat, cor, x0, y0, x1, y1, z, h, esp, n, vao=.68, alto=.8, ogiva=False, fundo=None, luz=None):
        """Parede com n vãos em arco abertos de verdade; fundo fecha os vãos a meia espessura."""
        L = math.hypot(x1 - x0, y1 - y0); p = L / n; w, hv = p * vao, min(h * alto, h - p * .05); P = s._arco(w, hv, 6, ogiva); m = len(P); i = np.arange(m - 1)
        E = np.c_[np.clip(P[:, 0] / (w / 2), -1, 1) * p / 2, np.full(m, h)]; E[0] = (-p / 2, 0); E[-1] = (p / 2, 0); E[1, 0], E[-2, 0] = -p / 2, p / 2
        f3 = lambda Q, y: np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]]
        V = np.r_[f3(P, -esp / 2), f3(E, -esp / 2), f3(P, esp / 2), f3(E, esp / 2)]
        F = np.r_[np.c_[i, i + 1, i + 1 + m, i + m], np.c_[i + 2 * m, i + 3 * m, i + 1 + 3 * m, i + 1 + 2 * m], np.c_[i, i + 2 * m, i + 1 + 2 * m, i + 1], np.c_[i + m, i + 1 + m, i + 1 + 3 * m, i + 3 * m]]
        with s.em(x0, y0, z, math.atan2(y1 - y0, x1 - x0)):
            for k in range(n):
                with s.em(p * (k + .5)):
                    s.add(mat, V, F, cor)
                    if fundo is not None: s.add(luz or 'vao', f3(P, 0), _triangular(P), fundo)

    def colunata(s, cor, x0, y0, x1, y1, z, h, r, n, mat='cantaria'):
        def f(a):
            a.caixa(mat, cor, 0, 0, 0, 2.6, 2.6, .05, bisel=0); a.torno(mat, cor, [(1.2, .05), (1, .09), (.84, .88), (1.15, .94)], 10, liso=False, tampa=False); a.caixa(mat, cor, 0, 0, .94, 2.7, 2.7, .06, bisel=0)
        s.carimbar(('coluna', mat, str(cor)), f, [mat4(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z, 0, r, r, h) for t in (np.linspace(0, 1, n) if n > 1 else [.5])])

    # -------------------------------------------------------------- fortificação
    def ameias(s, mat, cor, x0, y0, x1, y1, z, m, esp, forma='reta'):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / (m * 1.9))); a = math.atan2(y1 - y0, x1 - x0)
        def f(q):
            q.caixa(mat, cor, 0, 0, 0, 1, 1, 1, bisel=0)
            if forma == 'ponta': q.add(mat, [(-.5, -.5, 1), (.5, -.5, 1), (.5, .5, 1), (-.5, .5, 1), (0, 0, 1.9)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], cor)
        s.carimbar(('ameia', mat, str(cor), forma), f, [mat4(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z, a, m, esp, m * 1.15) for t in (np.arange(n) + .5) / n])

    def muralha(s, pts, z, h, esp, cor=0xcfc6b3, mat='cantaria', fechada=False, m=None, forma='reta', seteiras=True, talude=1.22, contraforte=True, friso=None, passo=None, queda=None):
        """Muro por pontos (x, y[, z]): talude, passeio, parapeito com ameias, seteiras e contrafortes.
        queda(i) em [0, 1] rebaixa o trecho i (ruína)."""
        P = [tuple(p) + ((z,) if len(p) == 2 else ()) for p in pts]; m = m or h * .13
        for i in range(len(P) if fechada else len(P) - 1):
            (x0, y0, z0), (x1, y1, z1) = P[i], P[(i + 1) % len(P)]; L = math.hypot(x1 - x0, y1 - y0)
            if L < 1e-6: continue
            q = 1. if queda is None else queda(i)
            if q <= 0: continue
            a = math.atan2(y1 - y0, x1 - x0); zm = min(z0, z1)
            with s.em(x0, y0, 0, a):
                if q < .98:   # trecho arruinado: topo em dentes irregulares
                    n = max(3, int(L / (h * .35))); t = np.linspace(0, L, n + 1); hh = h * q * (1 + s.rng.uniform(-.38, .3, n + 1))
                    b, c = esp * talude / 2, esp * .46; zb = z0 + (z1 - z0) * t / L
                    V = np.r_[np.c_[t, np.full(n + 1, -b), zb], np.c_[t, np.full(n + 1, -c), zb + hh], np.c_[t, np.full(n + 1, c), zb + hh * .93], np.c_[t, np.full(n + 1, b), zb]]; j = np.arange(n); k = n + 1
                    s.add(mat, V, np.r_[np.c_[j, j + 1, j + 1 + k, j + k], np.c_[j + k, j + 1 + k, j + 1 + 2 * k, j + 2 * k], np.c_[j + 2 * k, j + 1 + 2 * k, j + 1 + 3 * k, j + 3 * k]], np.clip(lin(cor) * .85, 0, 1))
                    s.add(mat, V, [(0, k, 2 * k, 3 * k), (n + 3 * k, n + 2 * k, n + k, n)], np.clip(lin(cor) * .7, 0, 1)); continue
                b, c = esp * talude / 2, esp / 2; sec = [(-b, 0), (-c, h * .28), (-c, h * .86), (-c * 1.16, h * .9), (-c * 1.16, h), (c * 1.1, h), (c * 1.1, h * .92), (c, h * .88), (c, h * .2), (b, 0)]
                V = np.array([(px, yy, zc + zz) for px, zc in ((0, z0), (L, z1)) for yy, zz in sec]); k = len(sec); j = np.arange(k - 1)
                s.add(mat, V, np.c_[j, j + k, j + 1 + k, j + 1], cor); s.add(mat, V, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))], cor)
                if abs(z1 - z0) < h * .02:
                    s.ameias(mat, cor, 0, -c * 1.02, L, -c * 1.02, z0 + h, m, esp * .24, forma); s.caixa(mat, cor, L / 2, c * 1.0, z0 + h, L, esp * .14, m * .5, bisel=0)
                else:
                    for k2 in range(n2 := max(2, int(L / (m * 1.9)))): t = (k2 + .5) / n2; s.caixa(mat, cor, L * t, -c * 1.02, z0 + (z1 - z0) * t + h * .97, m, esp * .24, m * 1.3, bisel=0)
                if friso is not None: s.caixa('reboco', friso, L / 2, -c * 1.02, zm + h * .72, L, esp * .06, h * .07, bisel=0)
                if seteiras:
                    for t in np.arange(.5, max(1, int(L / (h * 1.1)))) / max(1, int(L / (h * 1.1))): s.caixa('vao', 0x15171a, L * t, -c * 1.0, z0 + (z1 - z0) * t + h * .5, h * .028, esp * .05, h * .2, bisel=0)
                if contraforte:
                    for t in np.arange(1, nk := max(1, int(L / (passo or h * 2.3)))) / nk: s.caixa(mat, cor, L * t, -c * 1.25, z0 + (z1 - z0) * t - h * .02, h * .16, esp * .5, h * .82, bisel=h * .012, afina=.8)

    def torre(s, x, y, z, r, h, cor=0xcfc6b3, mat='cantaria', teto='ameias', telha=0x51626b, mat_teto='telha', n=18, lados=None, m=None, janela='arco', luz=None, andares=None, altura_teto=2.4, base=1.16, forma='reta', ouro=0xd9b35a, cor_det=None, afina=.93, moldura=None):
        """Torre redonda (ou de n lados) com talude, frisos, janelas em espiral, matacães e coroamento."""
        fac = lados is not None; n = lados or n; a0 = math.pi / n if fac else 0; det = cor if cor_det is None else cor_det; q = r * afina
        s.torno(mat, cor, [(r * base, 0), (r * 1.02, h * .1), (q, h * .84), (q * 1.2, h * .9), (q * 1.2, h)], n, x, y, z, facetado=fac, a0=a0)
        for f in (.105, .5): s.torno(mat, det, [(r * 1.0, 0), (r * 1.07, r * .05), (r * 1.07, r * .14), (r * .95, r * .19)], n, x, y, z + h * f, facetado=fac, a0=a0, tampa=False)
        k = 12 if not fac else n
        s.carimbar(('misula', mat, str(det)), lambda a: a.add(mat, [(-.5, 0, 1), (.5, 0, 1), (-.5, -1, 1), (.5, -1, 1), (-.5, 0, 0), (.5, 0, 0)], [(2, 4, 5, 3), (0, 1, 3, 2)], det) or a.add(mat, [(-.5, 0, 1), (.5, 0, 1), (-.5, -1, 1), (.5, -1, 1), (-.5, 0, 0), (.5, 0, 0)], [(0, 4, 2), (1, 3, 5)], det),
                   [mat4(x + math.cos(a) * q * .97, y + math.sin(a) * q * .97, z + h * .81, a + math.pi / 2, r * .16, r * .27, h * .09) for a in np.arange(k) * TAU / k + a0 * (1 if not fac else 2)])
        an = andares or max(1, int(h / (r * 1.7))); w = min(r * .34, h / an * .3)
        M = [mat4(x + math.cos(a) * rr, y + math.sin(a) * rr, z + h * (.2 + .58 * f / an), a + math.pi / 2, w, w, w * 2.1) for f in range(an) for j in range(4) for a in [j * TAU / 4 + (f % 2) * TAU / 8 + (a0 if fac and n % 4 == 0 and n > 4 else 0) + (math.pi / 4 if n == 4 else 0) * 0] for rr in [(r * 1.02 + (q - r * 1.02) * ((.2 + .58 * f / an) - .1) / .74) * (math.cos(math.pi / n) if fac else .995)]]
        jc = moldura if moldura is not None else (det if isinstance(det, int) else 0xe9e0cb)
        s.carimbar(('jan', janela, jc, luz), Atelie._janela(janela, jc, luz), M)
        m = m or r * .22; R = q * 1.12
        if teto in ('ameias', 'cone', 'piramide'):
            kk = max(6, int(TAU * R / (m * 2)))
            for i in range(kk):
                a = (i + .5) * TAU / kk
                if teto == 'ameias' or i % 1 == 0:
                    rr = R if not fac else R * math.cos(math.pi / n) / math.cos((a - a0 * 0 + 0) % (TAU / n) - math.pi / n) if n != 4 else R * .72 / max(abs(math.cos(a)), abs(math.sin(a))) if a0 == 0 else R
                    s.ameias(mat, cor, x + math.cos(a) * rr - math.sin(a) * -m / 2, y + math.sin(a) * rr + math.cos(a) * -m / 2, x + math.cos(a) * rr - math.sin(a) * m / 2, y + math.sin(a) * rr + math.cos(a) * m / 2, z + h, m, m * .55, forma)
        if teto in ('cone', 'piramide'):
            s.torno(mat, cor, [(q * .84, 0), (q * .84, r * .42)], n, x, y, z + h, facetado=fac, a0=a0); s.coruchéu(mat_teto, telha, x, y, z + h + r * .4, q * 1.02, r * altura_teto, n, facetado=fac, ouro=ouro)
        elif teto == 'cupula':
            s.torno(mat, det, [(q * .95, 0), (q * .95, r * .5), (q * 1.08, r * .55), (q * 1.08, r * .64)], n, x, y, z + h, facetado=fac, a0=a0); s.cupula(mat_teto, telha, x, y, z + h + r * .64, q * 1.0, r * .95, max(16, n), 6, ouro=ouro)
        elif teto == 'lanterna':
            for i in range(8): a = i * TAU / 8; s.colunata(det, x + math.cos(a) * q * .85, y + math.sin(a) * q * .85, 0, 0, z + h, r * 1.1, r * .09, 1) if False else s.cilindro(mat, det, x + math.cos(a) * q * .85, y + math.sin(a) * q * .85, z + h, r * .09, r * 1.1, 6)
            s.torno(mat, det, [(q * 1.05, 0), (q * 1.05, r * .12)], n, x, y, z + h + r * 1.1); s.coruchéu(mat_teto, telha, x, y, z + h + r * 1.2, q * 1.02, r * altura_teto, n, ouro=ouro)

    def torre_quadrada(s, x, y, z, w, h, ang=0., cor=0xcfc6b3, mat='cantaria', teto='ameias', telha=0x51626b, mat_teto='telha', janela='arco', luz=None, andar=None, det=None, altura_teto=1.3, passo=None, forma='reta', talude=1.12, m=None, d=None, moldura=None, jan=None):
        """Torre ou corpo quadrado: talude, cunhais, frisos, janelas por andar e coroamento."""
        d = d or w; dc = cor if det is None else det; u = min(w, d)
        with s.em(x, y, z, ang):
            s.caixa(mat, cor, 0, 0, 0, w * talude, d * talude, h * .1, afina=1 / talude * 1.03, bisel=u * .015); s.caixa(mat, cor, 0, 0, 0, w, d, h, bisel=u * .012)
            for sx in (-1, 1):
                for sy in (-1, 1): s.caixa(mat, dc, sx * w * .485, sy * d * .485, 0, u * .11, u * .11, h * .93, bisel=u * .012)
            for f in (.34, .67): s.caixa(mat, dc, 0, 0, h * f, w * 1.035, d * 1.035, u * .03, bisel=0)
            s.caixa(mat, dc, 0, 0, h * .93, w * 1.1, d * 1.1, h * .07, bisel=u * .015)
            an = andar or u * .55
            s.fachadas(0, 0, h * .11, w, d, h * .78, 0, an, passo or u * .3, jan or min((passo or u * .3) * .38, an * .3), estilo=janela, cor=moldura if moldura is not None else (dc if isinstance(dc, int) else 0xe9e0cb), luz=luz)
            m = m or u * .1
            if teto in ('ameias', 'piramide'):
                W, Dd = w * .55 - m * .3, d * .55 - m * .3
                for a, b in (((-W, -Dd), (W, -Dd)), ((W, -Dd), (W, Dd)), ((W, Dd), (-W, Dd)), ((-W, Dd), (-W, -Dd))): s.ameias(mat, cor, *a, *b, h, m, m * .6, forma)
            if teto == 'piramide': s.caixa(mat, cor, 0, 0, h, w * .82, d * .82, u * .16, bisel=0); s.quatro_aguas(mat_teto, telha, 0, 0, h + u * .16, w * .84, d * .84, u * altura_teto, curva=.12, beiral=.12)
            elif teto == 'telhado': s.quatro_aguas(mat_teto, telha, 0, 0, h, w * 1.06, d * 1.06, u * altura_teto, curva=.1)

    def portal(s, x, y, z, w, h, esp, ang=0., cor=0xe9e0cb, mat='cantaria', folhas=0x5b4129, mat_folhas='madeira', ogiva=False, torres=True, aberto=False, frontao=True, cor_torre=None, **kt):
        """Casa de portão: vão em arco com arquivolta, folhas, grade e duas torres."""
        with s.em(x, y, z, ang):
            s.parede_arcos(mat, cor, -w, 0, w, 0, 0, h * 1.45, esp, 1, vao=.5, alto=.69, ogiva=ogiva)
            s.parede_arcos(mat, np.clip(lin(cor) * 1.08, 0, 1), -w * .72, -esp * .5, w * .72, -esp * .5, 0, h * 1.12, esp * .16, 1, vao=.7, alto=.895, ogiva=ogiva)
            if not aberto:
                P = s._arco(w, h, 6, ogiva); s.add(mat_folhas, np.c_[P[:, 0], np.full(len(P), -esp * .12), P[:, 1]], _triangular(P), folhas)
                s.caixa('metal', 0x3a3632, 0, -esp * .14, 0, w * .025, esp * .05, h * .97, bisel=0)
                for f in (.2, .5, .75): s.caixa('metal', 0x3a3632, 0, -esp * .14, h * f, w * .9, esp * .04, h * .035, bisel=0)
            s.ameias(mat, cor, -w, -esp * .42, w, -esp * .42, h * 1.45, h * .13, esp * .2)
            if frontao: s.duas_aguas(mat, cor, 0, 0, h * 1.45, w * .001 + esp * .8, w * 1.1, h * .3, math.pi / 2, parede=mat, cor_parede=cor) if False else None
            if torres:
                for sg in (-1, 1): s.torre(sg * w * 1.12, 0, 0, w * .42, h * 2.05, cor=cor if cor_torre is None else cor_torre, mat=mat, **kt)

    def escada(s, x0, y0, z0, x1, y1, z1, larg, cor=0xd8cfba, mat='cantaria', n=None, guarda=True):
        L = math.hypot(x1 - x0, y1 - y0); n = n or max(4, min(40, int(abs(z1 - z0) / (L * .012 + 1e-9)))); a = math.atan2(y1 - y0, x1 - x0); zb = min(z0, z1)
        with s.em(x0, y0, 0, a):
            for i in range(n): z = z0 + (z1 - z0) * (i + 1) / n; s.caixa(mat, cor, L * (i + .5) / n, 0, zb - .001 * s.escala, L / n * 1.002, larg, z - zb + .001 * s.escala, bisel=0)
            if guarda:
                e = larg * .07; hh = larg * .12
                for sg in (-1, 1):
                    V = np.array([(px, sg * larg / 2 + q * e, zz) for px, zz in ((0, zb), (0, z0 + hh), (L, z1 + hh), (L, zb)) for q in (-1, 1)])
                    s.add(mat, V, [(0, 6, 4, 2), (1, 3, 5, 7), (2, 4, 5, 3), (0, 2, 3, 1), (6, 7, 5, 4)], cor)

    def ponte(s, x0, y0, x1, y1, z, larg, n, funda, cor=0xcfc6b3, mat='cantaria', arqueada=0., guarda=True, pilar=True, faltando=(), ogiva=False):
        """Ponte de n arcos com talhamares; arqueada ergue o meio; faltando omite vãos."""
        L = math.hypot(x1 - x0, y1 - y0); p = L / n; a = math.atan2(y1 - y0, x1 - x0); al = lambda t: z + arqueada * 4 * t * (1 - t)
        with s.em(x0, y0, 0, a):
            for i in range(n):
                if i in faltando: continue
                za, zb = al(i / n), al((i + 1) / n); k = 11; t = np.linspace(0, 1, k); X = p * (i + t); zt = za + (zb - za) * t if not arqueada else al((i + t) / n)
                esp = funda * .16; vao = p * .42; zi = z - funda + 0 * t; c = np.abs(t - .5) * p; dentro = c < vao
                zi = np.where(dentro, z - funda + (funda - esp + (zt - z)) * np.sqrt(np.clip(1 - (c / vao) ** 2, 0, 1)) ** (1 if not ogiva else .8), z - funda)
                b = larg / 2; V = np.array([(X[j], sg * b, q[j]) for q in (zi, zt) for sg in (-1, 1) for j in range(k)]); j = np.arange(k - 1)
                s.add(mat, V, np.r_[np.c_[j, j + 1, j + 1 + 2 * k, j + 2 * k], np.c_[j + k, j + 3 * k, j + 1 + 3 * k, j + 1 + k], np.c_[j, j + k, j + 1 + k, j + 1]], cor); s.add('calcamento', V, np.c_[j + 2 * k, j + 1 + 2 * k, j + 1 + 3 * k, j + 3 * k], np.clip(lin(cor) * .85, 0, 1))
                s.add(mat, V, [(0, 2 * k, 3 * k, k), (k - 1, 2 * k - 1, 4 * k - 1, 3 * k - 1)], cor)
                if guarda:
                    for sg in (-1, 1):
                        for j in range(0, k - 1, 1): s.caixa(mat, cor, (X[j] + X[j + 1]) / 2, sg * b * .96, min(zt[j], zt[j + 1]), p / (k - 1) * 1.02, larg * .06, larg * .13, bisel=0)
            if pilar:
                for i in range(1, n):
                    if i in faltando and i - 1 in faltando: continue
                    w = p * .17; b = larg * .5
                    s.prisma(mat, cor, [(p * i - w, -b), (p * i, -b - w * 1.6), (p * i + w, -b), (p * i + w, b), (p * i, b + w * 1.6), (p * i - w, b)], z - funda * 1.35, z - funda * .35, afina=.92)

    # -------------------------------------------------------------- casas
    def casa(s, x, y, z, w, d, h, ang=0., parede=0xe4dac2, telha=0x51626b, mat='reboco', mat_teto='telha', teto='duas', estilo='reta', andar=None, chamine=True, alt=.55, luz=None, curva=0., soco=0x9c9484, moldura=0xcfc3a8, enxaimel=None, passo=None, leve=False):
        if leve: estilo, chamine = 'leve', False; passo = passo or min(w, d) * .46
        u = min(w, d); an = andar or max(u * .42, h / 3); f = max(1, round(h / an)); an = h / f; ps = passo or u * .38; lj = min(ps * .4, an * .3)
        with s.em(x, y, z, ang):
            s.caixa('rustica', soco, 0, 0, -u * .05, w * 1.05, d * 1.05, u * .14, bisel=0); s.caixa(mat, parede, 0, 0, 0, w, d, h, bisel=0 if leve else u * .012)
            if f > 1: s.caixa(mat, np.clip(lin(parede) * .82, 0, 1), 0, 0, an * .97, w * 1.025, d * 1.025, u * .025, bisel=0)
            if enxaimel is not None:
                for sx in (-1, 1):
                    for sy in (-1, 1): s.caixa('madeira', enxaimel, sx * w * .49, sy * d * .49, 0, u * .06, u * .06, h, bisel=0)
                for sy in (-1, 1): s.caixa('madeira', enxaimel, 0, sy * d * .5, h * .93, w * 1.02, u * .05, u * .06, bisel=0)
            porta = max(1, int(w / ps - .2)) // 2
            for k in range(f):
                s.janelas(-w / 2, -d / 2, w / 2, -d / 2, an * (k + .3), an * .5, ps, lj, estilo=estilo, cor=moldura, luz=luz, porta=porta if k == 0 else None); s.janelas(w / 2, d / 2, -w / 2, d / 2, an * (k + .3), an * .5, ps, lj, estilo=estilo, cor=moldura, luz=luz)
                s.janelas(w / 2, -d / 2, w / 2, d / 2, an * (k + .3), an * .5, ps * 1.2, lj, estilo=estilo, cor=moldura, luz=luz); s.janelas(-w / 2, d / 2, -w / 2, -d / 2, an * (k + .3), an * .5, ps * 1.2, lj, estilo=estilo, cor=moldura, luz=luz)
            np_ = max(1, int(w / ps - .2)); s.caixa('madeira', 0x5b4129, -w / 2 + w * (porta + .5) / np_, -d / 2, 0, lj * 1.25, u * .03, an * .74, bisel=0); s.caixa('cantaria', moldura, -w / 2 + w * (porta + .5) / np_, -d / 2 - u * .02, an * .74, lj * 1.7, u * .07, u * .035, bisel=0)
            if teto == 'duas': s.duas_aguas(mat_teto, telha, 0, 0, h, w, d, d * alt, parede=mat, cor_parede=parede, curva=curva, beiral=.2 if mat_teto == 'palha' else .14)
            elif teto == 'quatro': s.quatro_aguas(mat_teto, telha, 0, 0, h, w, d, u * alt, curva=curva, beiral=.13)
            elif teto == 'plano':
                s.caixa('cantaria', moldura, 0, 0, h, w * 1.06, d * 1.06, u * .05, bisel=0)
                for a, b, c, e in ((0, -1, w, u * .06), (0, 1, w, u * .06), (-1, 0, u * .06, d), (1, 0, u * .06, d)): s.caixa(mat, parede, a * w * .49, b * d * .49, h + u * .05, c, e, u * .1, bisel=0)
            if chamine and teto != 'plano': s.caixa('rustica', soco, w * .28, d * .16, h + u * alt * .25, u * .13, u * .13, u * alt * .95, bisel=0); s.caixa('rustica', np.clip(lin(soco) * .8, 0, 1), w * .28, d * .16, h + u * alt * 1.2, u * .17, u * .17, u * .04, bisel=0)

    def casa_ruina(s, x, y, z, w, d, h, ang=0., cor=0xa39b88):
        with s.em(x, y, z, ang):
            q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; e = min(w, d) * .08
            for i in range(4):
                (ax, ay), (bx, by) = q[i], q[(i + 1) % 4]
                if s.r() < .14: continue
                L = math.hypot(bx - ax, by - ay); n = 4; t = np.linspace(0, L, n + 1); hh = h * np.clip(s.r(.25, .95) + s.rng.uniform(-.28, .28, n + 1), .06, 1.15); k = n + 1; j = np.arange(n)
                with s.em(ax, ay, 0, math.atan2(by - ay, bx - ax)):
                    V = np.r_[np.c_[t, np.zeros(k), np.zeros(k)], np.c_[t, np.zeros(k), hh], np.c_[t, np.full(k, e), hh], np.c_[t, np.full(k, e), np.zeros(k)]]
                    s.add('rustica', V, np.r_[np.c_[j, j + 1, j + 1 + k, j + k], np.c_[j + k, j + 1 + k, j + 1 + 2 * k, j + 2 * k], np.c_[j + 2 * k, j + 1 + 2 * k, j + 1 + 3 * k, j + 3 * k]], cor); s.add('rustica', V, [(0, k, 2 * k, 3 * k), (n + 3 * k, n + 2 * k, n + k, n)], cor)
                    if L > w * .5: s.caixa('vao', 0x1a1c1e, L * .3, -e * .02, h * .12, L * .1, e * .1, min(h * .3, hh.min() * .7), bisel=0)
        s.entulho(x, y, z, min(w, d) * .55, 2, min(w, d) * .15, cor)

    def entulho(s, x, y, z, r, n, tam, cor=0x9a9282):
        s.rochas([(x + math.cos(a) * q, y + math.sin(a) * q, z, tam * s.r(.45, 1.2)) for a, q in zip(s.rng.uniform(0, TAU, n), r * np.sqrt(s.rng.random(n)))], cor, achat=.7)

    # -------------------------------------------------------------- natureza
    def rochas(s, lista, cor=0x7d776b, achat=.75, modelos=None, mat='rocha'):
        """lista: (x, y, z, tamanho) ou (x, y, z, sx, sy, sz, ang). Moldes esculpidos em rochas_blender()."""
        g = {}
        for p in lista:
            k = int(s.rng.integers(0, 6)); a = s.r(0, TAU)
            M = mat4(p[0], p[1], p[2], a, p[3] * s.r(.8, 1.25), p[3] * s.r(.8, 1.25), p[3] * achat * s.r(.7, 1.2)) if len(p) == 4 else mat4(p[0], p[1], p[2], p[6], *p[3:6]); g.setdefault(k, []).append(M)
        for k, Ms in g.items(): s.carimbar(('rocha', k, mat), lambda a, k=k: a.add(mat, *ROCHAS[k], (.98, .98, .98), organico=True), Ms, [lin(cor) * s.r(.78, 1.12) for _ in Ms])

    MISTURAS = dict(folhosa=('carvalho', 'carvalho', 'faia', 'betula'), leve=('carvalho', 'betula', 'pomar'), pinheiro=('pinheiro', 'pinheiro', 'abeto'))

    def arvores(s, lista, tipo='folhosa', cores=None, tom=0, exato=False):
        """lista: (x, y, z, altura). Não gera malha: as plantas vão para o .json da maquete e o aplicativo as desenha com o
        atlas de vistas de arvores.py. `tipo` é uma espécie, uma mistura ou uma lista de espécies."""
        esp = s.MISTURAS.get(tipo, (tipo,)) if isinstance(tipo, str) else tipo; M = s.pilha[-1]; e = float(np.linalg.norm(M[:3, 2])); teto = .078 if 'mallorn' in esp else .046
        for p in lista:
            x, y, z = (M @ [p[0], p[1], p[2], 1.])[:3]; s.plantas.setdefault(s.no, []).append((x, y, z, p[3] * e if exato else min(p[3] * e * .74, teto), ESPECIES.index(esp[int(s.rng.integers(0, len(esp)))]), tom))

    def relevo(s, fz, fcor, R, na=96, nr=28, r0=0., mat='rocha', expo=1., cx=0., cy=0., sy=1.):
        """Malha polar z = fz(x, y) com cor fcor(x, y, z, inclinação)."""
        a = np.arange(na) * TAU / na; t = np.linspace(0, 1, nr + 1) ** expo; r = r0 + (R - r0) * t
        X = cx + r[:, None] * np.cos(a); Y = cy + r[:, None] * np.sin(a) * sy; Z = fz(X, Y); V = np.stack([X, Y, Z], -1)
        gr = np.linalg.norm(np.stack([np.gradient(Z, axis=0) / np.maximum(np.gradient(r)[:, None], 1e-9), (np.roll(Z, -1, 1) - np.roll(Z, 1, 1)) / np.maximum(2 * r[:, None] * TAU / na, 1e-9)], -1), axis=-1)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(nr), np.arange(na), indexing='ij')); k = (j + 1) % na
        s.add(mat, V.reshape(-1, 3), np.c_[i * na + j, i * na + na + j, i * na + na + k, i * na + k], np.asarray(fcor(X, Y, Z, gr)).reshape(na * (nr + 1), -1), organico=True)

    def grade(s, fz, fcor, x0, y0, x1, y1, nx, ny, mat='rocha', dentro=None):
        """Malha retangular; dentro(x, y) recorta as faces fora do contorno."""
        X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)); Z = fz(X, Y); gy, gx = np.gradient(Z, (y1 - y0) / ny, (x1 - x0) / nx)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')); w = nx + 1
        F = np.c_[i * w + j, i * w + j + 1, i * w + w + j + 1, i * w + w + j]; F = F if dentro is None else F[np.asarray(dentro(X, Y)).ravel()[F].any(1)]
        s.add(mat, np.stack([X, Y, Z], -1).reshape(-1, 3), F, np.asarray(fcor(X, Y, Z, np.hypot(gx, gy))).reshape((nx + 1) * (ny + 1), -1), organico=True)

    # -------------------------------------------------------------- navios
    def navio(s, x, y, z, ang, L, tipo='numenor', vela=0xefe6d0, casco=0x6b4a2e, mastros=1, velas=True, remos=0, friso=0xc9a24b):
        def f(a):
            n, m = 18, 7; t = np.linspace(0, 1, n); B = {'elfico': .11, 'armada': .13, 'pesca': .17}.get(tipo, .125); boca = B * np.sin(np.pi * np.clip(t * .92 + .06, 0, 1)) ** .7
            boca[0] = B * (.32 if tipo != 'elfico' else .05); boca[-1] = .004; sob = {'elfico': .13, 'armada': .12, 'pesca': .035}.get(tipo, .09); borda = .055 + sob * (np.abs(2 * t - 1) ** 3.2) + (.03 if tipo == 'armada' else 0) * (t < .2); fundo = -.045 + .05 * np.abs(2 * t - 1) ** 4
            q = np.linspace(-1, 1, m * 2 - 1); X = t - .5 + (.05 * (2 * t - 1) ** 5)
            V = np.array([(X[i], boca[i] * math.copysign(abs(c) ** .62, c), fundo[i] + (borda[i] - fundo[i]) * abs(c) ** 2.1) for i in range(n) for c in q]); w = len(q); i, j = (g.ravel() for g in np.meshgrid(np.arange(n - 1), np.arange(w - 1), indexing='ij')); C = np.where((np.abs(np.tile(q, n)) > .9)[:, None], lin(friso), lin(casco))
            F = np.c_[i * w + j, i * w + j + 1, i * w + w + j + 1, i * w + w + j]; a.add('madeira', V, F[:, ::-1], C, V[:, [0, 2]]); a.add('madeira', V * [1, .93, 1], F, lin(casco) * .8, V[:, [0, 2]])
            c0 = np.array([(X[i], sg * boca[i] * .86, borda[i] * .52 + .008) for i in range(n) for sg in (-1, 1)]); i = np.arange(n - 1); a.add('madeira', c0, np.c_[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1], 0xa98558)
            a.tubo('madeira', friso, [(X[-1] - .01, 0, borda[-1]), (X[-1] + .035, 0, borda[-1] + .06), (X[-1] + .03, 0, borda[-1] + .12), (X[-1] + (.075 if tipo == 'elfico' else .0), 0, borda[-1] + (.115 if tipo == 'elfico' else .15))], .011, 5, .006)
            if tipo != 'pesca': a.tubo('madeira', friso, [(X[0], 0, borda[0]), (X[0] - .04, 0, borda[0] + .06), (X[0] - .01, 0, borda[0] + .11)], .01, 5, .005)
            if tipo == 'armada': a.caixa('madeira', casco, X[1] + .05, 0, .06, .13, B * 1.25, .07, bisel=.004); a.caixa('madeira', friso, X[1] + .05, 0, .13, .14, B * 1.35, .008, bisel=0)
            ms = {1: [.02], 2: [-.13, .16], 3: [-.24, .0, .23]}[mastros]
            for k, mx in enumerate(ms):
                H = (.62 if mastros == 1 else .56 - .07 * abs(k - (mastros - 1) / 2)) * (.72 if tipo == 'pesca' else 1); a.tubo('madeira', 0x57402a, [(mx, 0, 0), (mx, 0, H)], .009, 6, .005); a.tubo('madeira', 0x57402a, [(mx, -.2, H * .9), (mx, .2, H * .9)] if tipo != 'elfico' else [(mx - .12, 0, H * .22), (mx + .17, 0, H * .97)], .005, 4)
                for sg in (-1, 1): a.tubo('madeira', 0x3b3027, [(mx, 0, H * .93), (mx - .03, sg * B * .85, .06)], .0016, 3); a.tubo('madeira', 0x3b3027, [(mx, 0, H * .95), (.47 * sg, 0, .1)], .0016, 3)
                if velas:
                    nu, nv = 9, 7; u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv)); bj = np.cos(u * math.pi / 2 * .9) * np.sin(np.pi * np.clip(v * .8 + .12, 0, 1))
                    if tipo == 'elfico': Xx = mx - .17 + (u + 1) / 2 * .36 * (1 - v * .75) + .16 * v ** 1.3; P = np.stack([Xx, .055 * bj, H * (.16 + .8 * v)], -1)
                    else: P = np.stack([mx + .012 + .085 * bj, u * (.2 - .035 * (1 - v) * -1) * (1 - .12 * v), H * (.3 + .6 * v)], -1)
                    cv = np.where((np.abs(u) < .12)[..., None] & (tipo == 'armada'), lin(friso), lin(vela)) * (.86 + .14 * bj[..., None]); i, j = (g.ravel() for g in np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing='ij')); a.add('tecido', P.reshape(-1, 3), np.c_[i * nu + j, i * nu + j + 1, i * nu + nu + j + 1, i * nu + nu + j], cv.reshape(-1, 3), np.zeros((nu * nv, 2)))
                else: a.tubo('tecido', vela, [(mx, -.18, H * .87), (mx, 0, H * .855), (mx, .18, H * .87)] if tipo != 'elfico' else [(mx - .1, 0, H * .25), (mx + .14, 0, H * .92)], .014, 6)
                a.add('tecido', [(mx, 0, H * 1.0), (mx, 0, H * 1.05), (mx - .11, .02, H * 1.03)], [(0, 1, 2)], friso)
            for k in range(remos):
                for sg in (-1, 1): px = -.28 + .56 * k / max(remos - 1, 1); a.tubo('madeira', 0xa98558, [(px, sg * B * .8, .045), (px - .03, sg * (B + .14), -.03)], .003, 3)
        s.carimbar(('navio', tipo, vela, casco, mastros, velas, remos, friso), f, [mat4(x, y, z, ang, L)])

    def chama(s, x, y, z, h, mat='luz'):
        s.torno(mat, (1, .75, .4), [(h * .12, 0), (h * .3, h * .22), (h * .2, h * .55), (0, h)], 7, x, y, z, liso=True)

    def bandeira(s, x, y, z, h, cor):
        s.tubo('madeira', 0x4a3a2a, [(x, y, z), (x, y, z + h)], h * .018, 4); t = np.linspace(0, 1, 6); V = np.array([(x + a * h * .5, y + math.sin(a * 6) * h * .05 * a, z + h * (.98 if q else .7) - a * h * .04) for a in t for q in (0, 1)]); i = np.arange(5); s.add('tecido', V, np.c_[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1], cor, np.zeros((12, 2)))

    # -------------------------------------------------------------- fechamento
    def final(s):
        """{(nó, material): (V, N, C, UV, F)} com UV já em ladrilhos."""
        out = {}
        for (no, mat), ps in s.partes.items():
            d = np.cumsum([0] + [len(p[0]) for p in ps]); V, N, C, Q, UV = (np.concatenate([p[i] for p in ps]) for i in range(5)); F = np.concatenate([p[5] + o for p, o in zip(ps, d)])
            if mat in SEM_TEXTURA: UV = np.zeros((len(V), 2))
            else:
                pl = np.isfinite(Q[:, 0]); q = Q[pl]; T = np.c_[-q[:, 1], q[:, 0], np.zeros(len(q))]; l = np.linalg.norm(T, axis=1); T = np.where((l > .05)[:, None], T / np.maximum(l, 1e-9)[:, None], [[1., 0, 0]]); B = np.cross(q, T)
                UV = UV.copy(); UV[pl] = np.c_[(V[pl] * T).sum(1), (V[pl] * B).sum(1)]; UV /= s.ladrilho.get(mat, LADRILHO[mat] * s.escala)
            out[no, mat] = V, N, C, UV, F
        return out


def _triangular(P):
    """Triangulação de um polígono simples anti-horário (corte de orelhas)."""
    P = np.asarray(P, float); n = len(P); idx = list(range(n)); area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0: idx = idx[::-1]
    out = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); guarda = 0
    while len(idx) > 3 and guarda < 4 * n:
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(P[a], P[b], P[c]) <= 1e-15: continue
            if any(cr(P[a], P[b], P[q]) > 1e-15 and cr(P[b], P[c], P[q]) > 1e-15 and cr(P[c], P[a], P[q]) > 1e-15 for q in idx if q not in (a, b, c)): continue
            out.append((a, b, c)); idx.pop(k); break
        else: break
        guarda += 1
    out += [(idx[0], idx[i], idx[i + 1]) for i in range(1, len(idx) - 1)]
    return np.array(out)


# ------------------------------------------------------------------ moldes esculpidos no Blender
ICO, ROCHAS = {}, []


def preparar_moldes():
    """Icosferas e seis rochas: deslocamento por Voronoi, planos de fratura e dizimação com modificadores."""
    import bpy, bmesh
    from mathutils import Vector
    for n in (1, 2, 3):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); bm.verts.ensure_lookup_table(); ICO[n] = (np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])); bm.free()
    for k in range(6):
        rg = np.random.default_rng(90 + k); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
        for _ in range(9):
            nv = Vector(rg.normal(size=3)).normalized(); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=nv * rg.uniform(.62, .9), plane_no=nv, clear_outer=True); ab = [e for e in bm.edges if e.is_boundary]
            if ab: bmesh.ops.holes_fill(bm, edges=ab)
        me = bpy.data.meshes.new('rocha'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('rocha', me); bpy.context.scene.collection.objects.link(o)
        r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .07
        for tipo, esc, f in (('VORONOI', .8, .16), ('CLOUDS', .3, .1)): t = bpy.data.textures.new(f'{tipo}{k}', tipo); t.noise_scale = esc; d = o.modifiers.new(tipo, 'DISPLACE'); d.texture = t; d.strength = f
        dz = o.modifiers.new('d', 'DECIMATE'); dz.ratio = .03; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
        ROCHAS.append((np.array([v.co[:] for v in ev.vertices]), np.array([t.vertices[:] for t in ev.loop_triangles]))); bpy.data.objects.remove(o)
