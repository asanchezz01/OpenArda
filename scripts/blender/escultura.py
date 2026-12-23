"""Escultura por volume: formas somadas num campo de distância, malha extraída por "surface nets", erosão nos vértices e
redução com o modificador Decimate do Blender. Serve às figuras que a caixa, o torno e o tubo do ateliê não alcançam."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz


def _uniao(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


class Volume:
    """Grade regular em `caixa` = ((x0, x1), (y0, y1), (z0, z1)), com passo e. Dentro das formas o campo é negativo."""
    def __init__(s, caixa, e):
        s.e = e; s.eixos = [np.arange(a, b + e, e, dtype=np.float32) for a, b in caixa]; s.D = np.full([len(q) for q in s.eixos], 1., np.float32)

    def op(s, f, lim=None, k=.01, corta=False):
        """Junta (ou subtrai) a forma f(X, Y, Z), avaliada só dentro de lim."""
        sl = []
        for i, q in enumerate(s.eixos):
            a, b = (0, len(q)) if lim is None else np.searchsorted(q, [lim[i][0] - k - 2 * s.e, lim[i][1] + k + 2 * s.e]); sl.append(slice(max(0, a), b))
        X, Y, Z = np.meshgrid(*[q[c] for q, c in zip(s.eixos, sl)], indexing='ij', sparse=True); sl = tuple(sl)
        if 0 in s.D[sl].shape: return s
        d = np.broadcast_to(f(X, Y, Z), s.D[sl].shape); s.D[sl] = -_uniao(-s.D[sl], d, k) if corta else _uniao(s.D[sl], d, k); return s

    # ------------------------------------------------------------- formas
    def bola(s, c, r, k=.01, ang=0., corta=False):
        """Elipsoide; ang gira em torno de X (inclina para a frente)."""
        c = np.asarray(c, float); r = np.broadcast_to(np.asarray(r, float), 3); m = r.max(); ca, sa = math.cos(ang), math.sin(ang)
        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]; y, z = y * ca + z * sa, z * ca - y * sa
            a = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); b = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2); return a * (a - 1) / np.maximum(b, 1e-6)
        return s.op(f, [(q - m, q + m) for q in c], k, corta)

    def osso(s, pts, rs, k=.01, corta=False, achata=None):
        """Cadeia de cápsulas de raio variável; achata = (nx, ny, nz, fator) comprime a seção numa direção."""
        P = np.asarray(pts, float); rs = np.broadcast_to(np.asarray(rs, float), len(P))
        for a, b, ra, rb in zip(P, P[1:], rs, rs[1:]):
            v = b - a; L = max(float(v @ v), 1e-12); m = max(ra, rb)
            def f(X, Y, Z):
                x, y, z = X - a[0], Y - a[1], Z - a[2]; t = np.clip((x * v[0] + y * v[1] + z * v[2]) / L, 0, 1); x, y, z = x - t * v[0], y - t * v[1], z - t * v[2]; q = x * x + y * y + z * z
                if achata is not None: n = np.asarray(achata[:3], float); q = q + (x * n[0] + y * n[1] + z * n[2]) ** 2 * (1 / achata[3] ** 2 - 1)
                return np.sqrt(q) - (ra + (rb - ra) * t)
            s.op(f, [(min(p, q) - m, max(p, q) + m) for p, q in zip(a, b)], k, corta)
        return s

    def caixa(s, c, d, r=.002, k=.004, R=None, corta=False):
        """Caixa de cantos arredondados; R (3×3) gira do espaço local para o da figura."""
        c = np.asarray(c, float); h = np.asarray(d, float) / 2; R = np.eye(3) if R is None else np.asarray(R, float); al = np.abs(R) @ h
        def f(X, Y, Z):
            p = [X - c[0], Y - c[1], Z - c[2]]; q = [np.abs(sum(R[i, j] * p[i] for i in range(3))) - (h[j] - r) for j in range(3)]
            return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
        return s.op(f, [(q - a, q + a) for q, a in zip(c, al)], k, corta)

    def pano(s, perfil, dobra=None, k=.01, frente=None, corta=False, faixa=None):
        """Tecido em volta de um eixo: perfil [(z, cx, cy, rx, ry)…]; dobra(ang, z) desloca a superfície; ang = 0 na frente (−Y).
        frente(X, Y, Z) devolve uma distância que recorta (manto aberto)."""
        P = np.asarray(perfil, float); P = P[np.argsort(P[:, 0])]; g = 1.5 * P[:, 3:].max() + .02; z0, z1 = faixa or (P[0, 0], P[-1, 0])
        def f(X, Y, Z):
            cx, cy, rx, ry = (np.interp(Z, P[:, 0], P[:, i]).astype(np.float32) for i in (1, 2, 3, 4)); x, y = X - cx, Y - cy; a = np.sqrt((x / rx) ** 2 + (y / ry) ** 2); b = np.sqrt((x / rx ** 2) ** 2 + (y / ry ** 2) ** 2); d = a * (a - 1) / np.maximum(b, 1e-4)
            if dobra is not None: d = d - dobra(np.arctan2(x, -y), Z)
            d = np.maximum(d, np.maximum(z0 - Z, Z - z1))
            return d if frente is None else np.maximum(d, frente(X, Y, Z))
        cx, cy = P[:, 1], P[:, 2]; return s.op(f, [((cx - P[:, 3]).min() - .02, (cx + P[:, 3]).max() + .02), ((cy - P[:, 4]).min() - .02, (cy + P[:, 4]).max() + .02), (z0, z1)], k, corta)

    # ------------------------------------------------------------- malha
    def malha(s):
        """Um vértice por célula cortada, na média dos cruzamentos das arestas; um quadrilátero por aresta cortada."""
        D = np.pad(s.D, 1, constant_values=1.); org = np.array([q[0] for q in s.eixos]) - s.e; dentro = D < 0; n = np.array(D.shape); cel = np.zeros(n, bool)
        u = np.eye(3, dtype=int); cortes = []
        for ex in range(3):
            E = np.argwhere(np.diff(dentro, axis=ex)); p, q = u[(ex + 1) % 3], u[(ex + 2) % 3]; cels = [E - w for w in (0 * p, p, p + q, q)]; cortes.append((ex, E, cels))
            for w in cels: cel[tuple(w.T)] = True
        I = np.argwhere(cel); ident = np.full(n, -1, np.int32); ident[tuple(I.T)] = np.arange(len(I)); S = np.zeros((len(I), 3)); Q = np.zeros(len(I)); F = []
        for ex, E, cels in cortes:
            A = D[tuple(E.T)]; B = D[tuple((E + u[ex]).T)]; P = E + (A / (A - B))[:, None] * u[ex]; v = [ident[tuple(w.T)] for w in cels]
            for w in v: np.add.at(S, w, P); np.add.at(Q, w, 1)
            f = np.stack(v, 1); F.append(np.where((A < 0)[:, None], f, f[:, ::-1]))
        return S / Q[:, None] * s.e + org, np.concatenate(F)


def normais(V, F):
    fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]) if F.shape[1] == 4 else np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for j in range(F.shape[1]): np.add.at(N, F[:, j], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)


def media(X, F, vezes=1):
    """Média com os vizinhos pelas arestas da malha."""
    k = F.shape[1]; g = np.zeros(len(X)); [np.add.at(g, F[:, j], 2) for j in range(k)]
    for _ in range(vezes):
        S = np.zeros_like(X)
        for j in range(k): np.add.at(S, F[:, j], X[F[:, (j + 1) % k]]); np.add.at(S, F[:, (j + 1) % k], X[F[:, j]])
        X = S / g.reshape(-1, *[1] * (X.ndim - 1))
    return X


def concavidade(V, F, e, vezes=6):
    """> 0 nos vincos, < 0 nas quinas, na escala de alguns passos da grade."""
    return np.einsum('ij,ij->i', media(V, F, vezes) - V, normais(V, F)) / e


def reduzir(V, F, C, alvo):
    """Decimate do Blender até `alvo` triângulos; a cor vai junto por interpolação do vértice mais próximo."""
    import bpy
    from mathutils.kdtree import KDTree
    n = len(F) * (F.shape[1] - 2)
    me = bpy.data.meshes.new('escultura'); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new('escultura', me); bpy.context.scene.collection.objects.link(o)
    if alvo < n: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = alvo / n
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); W = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', W); W = W.reshape(-1, 3); T = np.empty(len(ev.loop_triangles) * 3, 'i4'); ev.loop_triangles.foreach_get('vertices', T)
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); return W, T.reshape(-1, 3), C[[kd.find(w)[1] for w in W]]


def pedra_antiga(V, F, e, cor, semente=0, gasto=.0014, musgo=.5, escala=1., riscos=1.):
    """Erosão e pátina: quinas comidas, fendas, camadas da rocha, escorridos de chuva e musgo onde a água para."""
    s = semente; N = normais(V, F); k = escala; q = concavidade(V, F, e); P = V * k
    fenda = np.clip(fbm(P * 7 + 3, 3, s + 40, crista=True) - 1.52, 0, .16) / .16; cam = .5 + .5 * np.sin(P[:, 2] * 95 + 2.2 * fbm(P * [3, 3, 5], 2, s + 9))
    d = gasto * (.75 * fbm(P * 16, 3, s) + .45 * fbm(P * 48, 2, s + 5) - .5 * cam - 2.4 * fenda * suave(q, .3, -.2)); d = d - gasto * 1.1 * suave(-q, .12, .5) * (1 + fbm(P * 30, 2, s + 3))
    V = V + N * d[:, None]; N = normais(V, F); n1, n2 = fbm(P * 5, 3, s + 11), fbm(P * [38, 38, 3.2], 3, s + 21)
    C = lin(cor) * (1 + .24 * n1 + .14 * fbm(P * 30, 2, s + 13))[:, None]; C = misto(C, lin(0x5d5a52), .55 * riscos * suave(n2, .05, .75) * suave(N[:, 2], .75, .1)); C = misto(C, lin(0xcfcabb), .35 * suave(-n2, .15, .8) * suave(-q, -.05, .3)); C = misto(C, lin(0x35322d), .8 * suave(q, .03, .45)); C = misto(C, lin(0x4a463e), .6 * fenda)
    m = musgo * np.clip(suave(N[:, 2], .15, .8) * suave(fbm(P * 9, 3, s + 31), -.35, .35) + .55 * suave(q, .15, .6) * suave(n1, -.1, .5), 0, 1); C = misto(C, misto(0x59662f, 0x79803f, suave(fbm(P * 40, 2, s + 33), -.5, .5)), m); return V, np.clip(C, 0, 1)
