"""Paisagens das fotografias do atlas: ferramentas comuns (chão, água, árvores antigas, névoa, fumaça) e as terras de Aman e
de Beleriand. As da Segunda e da Terceira Era estão em natureza_terceira.py. As posições acompanham os esboços de
src/render/paisagens-naturais.ts. Medidas em km; árvores e construções são ampliadas para se verem no mapa."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU, ICO
from comum import *
from escultura import normais
from imladris import _segmentos, riacho

PI = math.pi
VERDE, PEDRA = (0x53702f, 0x7f9348), (0x8a8375, 0x57524a)


# ------------------------------------------------------------------ chão e água
def curva(P, passo=.012):
    """Linha suave pelos pontos (x, y…), reamostrada por comprimento."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; t = np.linspace(0, L[-1], max(8, int(L[-1] / passo))); Q = np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1)
    for _ in range(max(3, int(.05 / passo))): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return Q


def grade_rapida(gx, gy, Z):
    """Consulta bilinear de uma grade de eixos crescentes, por ponto ou por vetor."""
    def f(x, y):
        u, v = np.interp(x, gx, np.arange(len(gx))), np.interp(y, gy, np.arange(len(gy))); i, j = np.minimum(np.asarray(u, int), len(gx) - 2), np.minimum(np.asarray(v, int), len(gy) - 2); u, v = u - i, v - j; return (Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v
    return f


def distancia(Q, R, n=260):
    """Distância à linha Q dentro do quadrado de lado 2R, já calculada numa grade."""
    g = np.linspace(-R, R, n); X, Y = np.meshgrid(g, g); return grade_rapida(g, g, _segmentos(np.asarray(Q)[::max(1, len(Q) // 160)] if len(Q) > 160 else np.asarray(Q), X, Y)[0])


class Lago:
    """Espelho d'água de contorno irregular; q(x, y) vale 1 na margem."""
    def __init__(s, x, y, rx, ry, ang=0., z=0., sem=0): s.x, s.y, s.rx, s.ry, s.ang, s.z, s.sem = x, y, rx, ry, ang, z, sem
    def _borda(s, t): return 1 + .26 * fbm(xyz(np.cos(t) * 1.2, np.sin(t) * 1.2, s.sem * 3.7), 3, 11)
    def q(s, X, Y): c, n = math.cos(s.ang), math.sin(s.ang); u, v = ((X - s.x) * c + (Y - s.y) * n) / s.rx, (-(X - s.x) * n + (Y - s.y) * c) / s.ry; return np.hypot(u, v) / s._borda(np.arctan2(v, u))
    def agua(s, a, cor=0x47707a):
        n = 56; t = np.arange(n) * TAU / n; r = s._borda(t) * 1.1; c, m = math.cos(s.ang), math.sin(s.ang); u, v = r * np.cos(t) * s.rx, r * np.sin(t) * s.ry; j = np.arange(n)
        a.add('agua', np.r_[[[s.x, s.y, s.z]], np.c_[s.x + u * c - v * m, s.y + u * m + v * c, np.full(n, s.z)]], np.c_[0 * j, j + 1, (j + 1) % n + 1], cor, np.zeros((n + 1, 2)))


class Chao:
    """Chão modelado que nasce do relevo do atlas e volta a ele na borda, por transparência.
    f(X, Y) é a altura acima do relevo (ou a altitude, com `solto`). Com `estica`, vai no nó Base, em km sem exagero."""
    def __init__(s, c, a, f, R, n=170, sy=1., estica=False, solto=False, verde=VERDE, pedra=PEDRA, lim=(.55, 1.), cor=None, borda=.009, orla=(.8, 1.), rios=(), lagos=(), mats=('relva', 'rocha'), denso=.55):
        a.tom_absoluto = True   # `tom` das plantas é a cor desejada; montar.py a converte
        s.c, s.f, s.R, s.sy, s.k, s.solto, s.orla, s.lagos = c, f, R, sy, 1. if estica else 2.5, solto, orla, lagos; s.rios = []; s.estica = estica; e = .4 if estica else 1.
        s.fim = .016 * e; s.sobe = 0. if c.h == 0 else .0016 * e
        for P, larg, prof in rios:   # a água só desce: o nível é o menor chão já visto
            Q = curva(P); Q = Q[np.hypot(Q[:, 0], Q[:, 1] / sy) < R * .92]
            if Q.shape[1] == 2: z = s._base(Q[:, 0], Q[:, 1]); z = np.convolve(np.pad(z, 6, 'edge'), np.ones(13) / 13, 'valid') - prof; z = np.minimum.accumulate(z) if z[0] >= z[-1] else np.minimum.accumulate(z[::-1])[::-1]; Q = np.c_[Q, np.maximum(z, s.T(Q[:, 0], Q[:, 1]) + .0022 * e)]
            s.rios.append((Q, larg))
        for l in lagos: l.z = l.z + float(s._base(np.array(l.x), np.array(l.y)))
        w = lambda R: (lambda t: R * (denso * t + (1 - denso) * t ** 3))(np.linspace(-1, 1, n + 1)); gx, gy = w(R), w(R * sy); X, Y = np.meshgrid(gx, gy); Z = s(X, Y); s.sup = grade_rapida(gx, gy, Z); s.dist = [distancia(Q, R) for Q, _ in s.rios]; T = s.T(X, Y); V = np.stack([X, Y, Z], -1).reshape(-1, 3); m = n + 1; i, j = (g.ravel() for g in np.meshgrid(np.arange(n), np.arange(n), indexing='ij')); F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]
        d = (Z - T).ravel(); A = suave(d, 0, borda * e); F = F[(A[F] > .01).any(1)]; N = normais(V, F); g = np.hypot(N[:, 0], N[:, 1]) / np.maximum(N[:, 2], 1e-3) * (2.5 if estica else 1.)
        n1, n2 = fbm(xyz(X * 5 / R ** .5, Y * 5 / R ** .5, 3), 4, 61).ravel(), fbm(np.stack([X * 26 / R ** .5, Y * 26 / R ** .5, Z * 20], -1), 3, 62).ravel(); k = suave(g + .15 * n2, *lim); x, y, z = V.T
        cam = .5 + .5 * np.sin(z * 260 / R ** .5 + 5 * n1); ro = misto(pedra[0], pedra[1], np.clip(.4 + .4 * n1 + .25 * cam + .25 * n2, 0, 1)); gr = misto(verde[0], verde[1], np.clip(.5 + .7 * n1 + .35 * n2, 0, 1)); C = gr * (1 - k[:, None]) + ro * k[:, None]
        if cor: C = cor(x, y, z, g, n1, n2, C, k)
        for Q, larg in s.rios: q, _, _ = _segmentos(Q, x, y); C = misto(C, 0x5d5340, .6 * suave(q, larg * 1.7, larg * 1.05))
        for l in lagos: C = misto(C, 0x5b5342, .6 * suave(l.q(x, y), 1.16, 1.02))
        C = np.clip(C, 0, 1); opaca = (A[F] > .97).all(1); ing = k[F].mean(1) > .55; no = a.grupo('Base') if estica else a.em()
        with no:
            for sel, mat in ((opaca & ~ing, mats[0]), (opaca & ing, mats[1])): a.add(mat, V, F[sel], C, organico=True) if sel.any() else None
            if (~opaca).any(): a.add('solo', V, F[~opaca], np.c_[C, A], organico=True)
            for i, (Q, larg) in enumerate(s.rios): riacho(a, Q, larg, i * 7. + 3)
            for l in lagos: l.agua(a)
        s.V, s.N, s.A, s.F = V, N, A, F

    def T(s, X, Y): return s.k * s.c.terreno(X, Y) + s.sobe

    def _base(s, X, Y):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float)); T = s.T(X, Y); r = np.hypot(X / s.R, Y / s.R / s.sy); w = 1 - suave(r + .06 * fbm(xyz(X / s.R * 3, Y / s.R * 3, 7), 3, 5), *s.orla); return T + (s.f(X, Y) - (T if s.solto else 0)) * w - s.fim * suave(r, .93, 1.)

    def __call__(s, X, Y):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float)); Z = s._base(X, Y)
        for l in s.lagos: q = l.q(X, Y); w = suave(q, 1.45, 1.05); Z = np.where(q > 1, np.maximum(Z, (l.z + .002) * w + Z * (1 - w)), Z); u = suave(q, 1.08, .94); Z = Z * (1 - u) + np.minimum(Z, l.z - .006) * u
        for Q, larg in s.rios:
            d, u, _ = _segmentos(Q, X, Y); z = np.interp(u, np.arange(len(Q)), Q[:, 2]); b = suave(d, larg * 3.4, larg * 1.3); Z = np.where(d > larg, np.maximum(Z, (z + .0012) * b + Z * (1 - b)), Z); w = suave(d, larg * 1.9, larg * .8); Z = Z * (1 - w) + np.minimum(Z, z - .004) * w
        return Z

    def z(s, x, y): return float(s.sup(x, y))

    def plantar(s, a, n, esp, alt, onde=lambda x, y: 1., tom=0, exato=True, raio=.97, incl=1.1, seco=True):
        """Até n plantas onde o acaso ficar abaixo de onde(x, y), longe da água e das paredes."""
        x, y = a.rng.uniform(-1, 1, (2, n)) * s.R * raio; y = y * s.sy; sel = (np.hypot(x / s.R, y / s.R / s.sy) < raio) & (a.rng.random(n) < np.array([onde(p, q) for p, q in zip(x, y)])); x, y = x[sel], y[sel]; e = .004; Z = s.sup(x, y); T = s.T(x, y); g = np.hypot(s.sup(x + e, y) - Z, s.sup(x, y + e) - Z) / e * (2.5 if s.estica else 1.); ok = (g < incl) & (Z > T - .0005)
        if seco: ok &= np.all([l.q(x, y) > 1.1 for l in s.lagos] + [d(x, y) > w * 1.25 for d, (_, w) in zip(s.dist, s.rios)] or [np.ones(len(x), bool)], axis=0)
        toms = tom if isinstance(tom, (tuple, list)) else (tom,)
        with (a.grupo('Base') if s.estica else a.em()):
            for p, q, z in zip(x[ok], y[ok], Z[ok]): a.arvores([(p, q, z - .0008, a.r(*alt))], esp, tom=toms[int(a.rng.integers(0, len(toms)))], exato=exato)

    def espelho(s, a, dz, R, n=60, cor=0x47707a, onde=None):
        """Água rasa que acompanha o relevo dz acima dele: aparece onde o chão modelado fica mais baixo."""
        X, Y = np.meshgrid(np.linspace(-R, R, n + 1), np.linspace(-R, R, n + 1) * s.sy); Z = s.T(X, Y) + dz; m = n + 1; i, j = (g.ravel() for g in np.meshgrid(np.arange(n), np.arange(n), indexing='ij')); F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]; d = np.hypot(X / R, Y / R / s.sy) < 1.
        if onde is not None: d &= onde(X, Y)
        baixo = (s(X, Y) < Z + .004) & d; F = F[baixo.ravel()[F].any(1) & d.ravel()[F].all(1)]; a.add('agua', np.stack([X, Y, Z], -1).reshape(-1, 3), F, cor, np.zeros((m * m, 2)))


# ------------------------------------------------------------------ árvores antigas
def fuste(m, H, r0, cor, cor2, sem, raizes=6, torto=.0, topo=.3, abre=1.2, n=16, k=16, pe=.07, z0=-.05, mat='folhagem'):
    """Tronco com raízes em contraforte. Devolve o eixo como função da altura (0 a 1)."""
    t = np.linspace(0, 1, k); z = z0 + (H - z0) * t ** 1.45; q = np.arange(n) * TAU / n; fx, fy = (torto * H * fbm(xyz(t * 2.1, sem * 1.7, e), 3, sem) * suave(t, 0, .25) for e in (1., 9.))
    lob = np.abs(np.cos(raizes * q / 2 + sem)) ** .7; base = np.exp(-np.maximum(z, 0) / (pe * H))[:, None]; r = r0 * (1 - (1 - topo) * t[:, None]) * (1 + abre * base * (.25 + lob)) * (1 + .1 * fbm(xyz(np.cos(q)[None] * 2.4, np.sin(q)[None] * 2.4, t[:, None] * 5), 3, sem + 5)); V = np.stack([fx[:, None] + r * np.cos(q), fy[:, None] + r * np.sin(q), np.broadcast_to(z[:, None], r.shape)], -1); i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij')); j2 = (j + 1) % n
    C = misto(cor, cor2, np.clip(.5 + .8 * fbm(xyz(np.cos(q)[None] * 5, np.sin(q)[None] * 5, z[:, None] / H * 3), 3, sem) + .35 * base * (1 - lob), 0, 1)); a = m; a.add(mat, V.reshape(-1, 3), np.c_[i * n + j, i * n + j2, i * n + n + j2, i * n + n + j], C.reshape(-1, 3), organico=True)
    return lambda u: np.array([np.interp(u, z / H, fx), np.interp(u, z / H, fy), u * H])


def ramo(m, cor, p, d, L, r, nivel, rg, fol, torce=.5, sobe=.1, filhos=3, mat='madeira'):
    """Galho que se divide; as pontas entram em fol como (x, y, z, tamanho)."""
    p = np.asarray(p, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); P = [p]; k = 4
    for _ in range(k): d = d + rg.normal(0, torce * .34, 3) + [0, 0, sobe]; d /= np.linalg.norm(d); P.append(P[-1] + d * L / k)
    m.tubo(mat, cor, P, r, 5 if nivel else 4, r * (.55 if nivel else .2)); fol.append((*P[-1], L))
    if not nivel: return
    for i in range(filhos): b = P[2 + i % 3]; e = d + rg.normal(0, .75, 3); ramo(m, cor, b, e, L * rg.uniform(.5, .75), r * .5, nivel - 1, rg, fol, torce, sobe, filhos, mat)


def bosque_antigo(a, chave, moldes, fazer, lista, tufos=2, folha=(0x4f6d34,), tam=1., alto=.0, esp='tufo', livre=None):
    """Carimba árvores grandes (x, y, z, altura) feitas por fazer(k)(m) -> pontas da copa, em altura 1, e põe a folhagem."""
    copas = {}
    def f(k):
        def g(m): copas[k] = fazer(k, m)
        return g
    for x, y, z, h in lista:
        k = int(a.rng.integers(0, moldes)); M = mat4(x, y, z, a.r(0, TAU), h); a.carimbar((chave, k), f(k), [M], [np.full(3, a.r(.82, 1.12))])
        for px, py, pz, s in copas[k]:
            for _ in range(tufos):
                if pz < alto: continue
                q = (M @ [px + a.rng.normal(0, s * .3), py + a.rng.normal(0, s * .3), pz + a.rng.normal(0, s * .2), 1.])[:3]; t = h * s * a.r(.7, 1.15) * tam
                if livre and not livre(q[0], q[1]): continue   # a folhagem não tapa a câmera da visita
                a.arvores([(q[0], q[1], q[2] - t * .5, t)], esp, tom=folha[int(a.rng.integers(0, len(folha)))], exato=True)


# ------------------------------------------------------------------ ar: névoa, fumaça, gente
def nevoa(a, x, y, z, rx, ry, alfa=.25, cor=(.86, .9, .92), camadas=4, alto=.02, sem=0):
    """Bancos de névoa: folhas onduladas e translúcidas, densas no meio."""
    for c in range(camadas):
        n, nr = 40, 6; t = np.arange(n) * TAU / n; r = np.linspace(0, 1, nr + 1)[:, None]; e = 1 - .12 * c; X = x + r * rx * e * np.cos(t) * (1 + .2 * fbm(xyz(np.cos(t), np.sin(t), c + sem), 2, 3)); Y = y + r * ry * e * np.sin(t); Z = z + alto * (c + .5) / camadas + alto * .35 * fbm(xyz(X / rx * 2.5, Y / ry * 2.5, c + sem), 3, 9); al = alfa * (1 - r ** 1.6) * np.clip(.65 + .9 * fbm(xyz(X / rx * 3, Y / ry * 3, c * 2. + sem), 3, 13), 0, 1.4)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(nr), np.arange(n), indexing='ij')); j2 = (j + 1) % n; a.add('veu', np.stack([X, Y, Z], -1).reshape(-1, 3), np.c_[i * n + j, i * n + n + j, i * n + n + j2, i * n + j2], np.c_[np.broadcast_to(cor, (n * (nr + 1), 3)), np.clip(al * np.ones_like(X), 0, 1).ravel()], np.zeros((n * (nr + 1), 2)))


def halo(a, x, y, z, r, cor, alfa=.3, n=28):
    """Mancha de luz no chão."""
    t = np.arange(n) * TAU / n; j = np.arange(n); a.add('veu', np.r_[[[x, y, z]], np.c_[x + r * .5 * np.cos(t), y + r * .5 * np.sin(t), np.full(n, z)], np.c_[x + r * np.cos(t), y + r * np.sin(t), np.full(n, z)]], np.r_[np.c_[0 * j, j + 1, (j + 1) % n + 1, (j + 1) % n + 1], np.c_[j + 1, j + 1 + n, (j + 1) % n + 1 + n, (j + 1) % n + 1]], np.r_[[[*cor, alfa]], np.tile([*cor, alfa * .45], (n, 1)), np.tile([*cor, 0.], (n, 1))], np.zeros((2 * n + 1, 2)))


def _novelo(k):
    def f(m):
        V, F = ICO[2]; d = 1 + .3 * fbm(V * 1.5, 3, 40 + k); m.add('folhagem', V * d[:, None], F, (1., 1., 1.), organico=True)
    return f


def fumaca(a, x, y, z, h, r, cor=0x4a4541, vento=(.5, .2), n=16, abre=2.4, cor2=None):
    """Coluna de fumaça: novelos opacos que crescem, clareiam e se inclinam com o vento."""
    n = max(n, int(h / r * .95 * 2 / (1 + abre) * 1.6))
    for i in range(n):
        t = (i + a.r(0, .6)) / n; e = r * (1 + (abre - 1) * t ** .8) * (1 - .55 * suave(t, .75, 1.)); q = a.r(0, TAU); o = e * .5; X = x + vento[0] * h * t ** 1.6 + o * math.cos(q); Y = y + vento[1] * h * t ** 1.6 + o * math.sin(q); a.carimbar(('novelo', i % 4), _novelo(i % 4), [mat4(X, Y, z + h * t, q, e * a.r(.75, 1.15), e * a.r(.75, 1.15), max(e, h / n * .9) * a.r(.95, 1.25))], [misto(cor, cor2 if cor2 is not None else 0x8a857f, t) * a.r(.85, 1.1)])


def pessoas(a, lista, h=.008, cores=(0x3f5a78, 0x6b4a3a, 0x4d5a3c, 0x7a6a55, 0x8a8f98), lanterna=0.):
    """Figuras simples de manto, ampliadas para aparecerem no mapa: (x, y, z)."""
    def f(m): m.torno('tecido', (1., 1., 1.), [(.2, 0), (.16, .45), (.13, .7), (.06, .8)], 7); m.esfera('reboco', (.8, .62, .5), 0, 0, .88, .085, n=6)
    for i, (x, y, z) in enumerate(lista):
        e = h * a.r(.85, 1.1); a.carimbar(('pessoa',), f, [mat4(x, y, z, a.r(0, TAU), e)], [lin(cores[i % len(cores)])])
        if lanterna and a.r() < lanterna: a.torno('luzfria', (.8, .92, 1), [(0, 0), (e * .12, e * .14), (0, e * .3)], 5, x + e * .25, y, z + e * .55, tampa=False)


def celulas(rng, n, R, livre=lambda x, y: True, sy=1.):
    """Polígonos de Voronoi de n sementes num disco: placas de gelo, barro rachado."""
    S = []
    while len(S) < n:
        x, y = rng.uniform(-R, R), rng.uniform(-R, R) * sy
        if math.hypot(x, y / sy) < R and all((x - p) ** 2 + (y - q) ** 2 > (R * R * sy * 1.1 / n) for p, q in S): S.append((x, y))
        elif rng.random() < .002: S.append((x, y))
    S = np.array(S); out = []
    for i, (x, y) in enumerate(S):
        L = R * .5; P = [(x - L, y - L), (x + L, y - L), (x + L, y + L), (x - L, y + L)]
        for j in np.argsort(np.hypot(*(S - S[i]).T))[1:18]:
            mx, my = (S[j] + S[i]) / 2; nx, ny = S[j] - S[i]; Q = []
            for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
                da, db = (ax - mx) * nx + (ay - my) * ny, (bx - mx) * nx + (by - my) * ny
                if da <= 0: Q.append((ax, ay))
                if da * db < 0: t = da / (da - db); Q.append((ax + (bx - ax) * t, ay + (by - ay) * t))
            P = Q
            if len(P) < 3: break
        if len(P) >= 3 and livre(x, y): out.append(((x, y), np.array(P)))
    return out


def encolher(P, d):
    c = P.mean(0); v = P - c; r = np.linalg.norm(v, axis=1, keepdims=True); return c + v * np.maximum(1 - d / np.maximum(r, 1e-6), .15)


def seixos(a, ch, n, tam, cor=0x857e70, onde=lambda x, y: 1., raio=.9, afunda=.35):
    L = []
    for _ in range(n):
        x, y = a.r(-1, 1) * ch.R * raio, a.r(-1, 1) * ch.R * ch.sy * raio
        if math.hypot(x / ch.R, y / ch.R / ch.sy) < raio and a.r() < onde(x, y): t = a.r(*tam) * (1 if a.r() < .85 else 1.9); L.append((x, y, ch.z(x, y) - t * afunda, t))
    a.rochas(L, cor)


def visada(c, larg=.03, abre=.1):
    """Falso no corredor entre a câmera da visita e o alvo, para nenhuma árvore tapar a vista."""
    v = c.d['vista']; r, t = math.radians(v['rumo']), math.radians(v['inclinacao']); d = v['d'] * math.sin(t); px, py = -math.sin(r) * d, -math.cos(r) * d; ux, uy = math.sin(r), math.cos(r)
    def livre(x, y): k = (x - px) * ux + (y - py) * uy; l = abs((x - px) * uy - (y - py) * ux); return not (-.05 < k < d * 1.02 and l < larg + abre * max(0., 1 - k / d) + .02 * (k < .1))
    return livre


def junto(ch, i=0, perto=1.2, longe=3.):
    """Densidade que cai com a distância ao riacho i."""
    d, w = ch.dist[i], ch.rios[i][1]; return lambda x, y: float(suave(d(x, y), w * longe, w * perto))


# ------------------------------------------------------------------ Aman
def ezellohar(c):
    a = c.atelie(1); vivo = c.fase == 'ativo'; TE, LA = (0., .175), (0., -.175)
    f = lambda X, Y: .062 * suave(np.hypot(X, Y * .92), .5, .08) + .016 * (suave(np.hypot(X, Y - TE[1]), .1, .0) + suave(np.hypot(X, Y - LA[1]), .1, .0)) + .004 * fbm(xyz(X * 6, Y * 6, 2), 3, 4)
    def cor(x, y, z, g, n1, n2, C, k):
        if not vivo: return misto(misto(0x3f4034, 0x57523f, np.clip(.5 + n1, 0, 1)), 0x25231f, .8 * suave(np.minimum(np.hypot(x, y - .175), np.hypot(x, y + .175)) + .04 * n2, .2, .04))
        C = misto(C, 0x5f9040, .45); C = misto(C, 0xe0c860, .6 * suave(np.hypot(x, y + .2), .42, .03)); return misto(C, 0xb9d0cf, .55 * suave(np.hypot(x, y - .2), .42, .03))
    ch = Chao(c, a, f, .85, n=130, cor=cor)

    def arvore(k, m):
        rg = np.random.default_rng(31 + k + 7 * vivo); fol = []; prata = k == 0; cs = ((0x8f9a98, 0x59645f) if prata else (0x9a7a3c, 0x5f4824)) if vivo else (0x2b2826, 0x141312)
        ax = fuste(m, .52 if vivo else .62, .062, *cs, 3 + k, 7, .05, .5, 1.5, 22, 18, .09)
        for i in range(13 if vivo else 11):
            q = i * 2.4 + rg.uniform(-.2, .2); u = .52 + .46 * i / 12 if vivo else .4 + .6 * i / 10; ramo(m, cs[0], ax(u), (math.cos(q), math.sin(q), .75 if vivo else .55), .3 * (1.1 - .45 * (u - .5)), .026 * (1.25 - .6 * u), 2, rg, fol, .55 if vivo else .95, .02 if vivo else .12)
        return fol
    lst = [(*TE, ch.z(*TE) - .002, .44 if vivo else .4), (*LA, ch.z(*LA) - .002, .42 if vivo else .4)]; copas = {}
    for k, (x, y, z, h) in enumerate(lst):
        M = mat4(x, y, z, .7 + k * 2, h); a.carimbar(('arvore', k, vivo), lambda m, k=k: copas.__setitem__(k, arvore(k, m)), [M])
        if not vivo: continue
        folhas = ((0xe4edee, 0xc6d6d8, 0x8fa89a, 0xf2f6f6), (0xffd75c, 0xf5c542, 0xd8cf5a, 0xffe48a))[k]; luz = ('luzfria', 'luz')[k]; flores = []
        for px, py, pz, s in copas[k]:
            for _ in range(2 if s < .12 else 1): q = (M @ [px + a.rng.normal(0, .02), py + a.rng.normal(0, .02), pz, 1.])[:3]; t = h * a.r(.12, .19); a.arvores([(q[0], q[1], q[2] - t * .5, t)], 'tufo', tom=folhas[int(a.rng.integers(0, 4))], exato=True)
            q = (M @ [px, py, pz - .03, 1.])[:3]; flores.append((*q, a.r(.006, .011)))
        def flor(m, k=k): m.torno(luz, ((.86, .95, 1.), (1., .84, .34))[k], [(0, -2.6), (.34, -1.2), (.42, -.2), (0, .35)] if k else [(0, -.9), (.4, 0), (0, .5)], 5, tampa=False)
        a.carimbar(('flor', k), flor, [mat4(x, y, z, a.r(0, 6), e) for x, y, z, e in flores])
        cl = ((.82, .93, 1.), (1., .85, .42))[k]; halo(a, x, y, z + .006, .3, cl, .34)
        with a.em(.0, y + (.12 if k == 0 else -.12), ch.z(0, y + (.12 if k == 0 else -.12))): a.torno('cantaria', 0xe9e4d6, [(.026, -.006), (.028, .007), (.024, .007), (.023, .004)], 24, tampa=False); a.torno(luz, ((.86, .95, 1.), (1., .84, .34))[k], [(.023, .0045), (0, .005)], 24, tampa=False)   # os poços de Varda
    if vivo: a.arvores([(x, y, ch.z(x, y) - .001, a.r(.004, .007)) for x, y in ((a.r(-.6, .6), a.r(-.6, .6)) for _ in range(500)) if .06 < math.hypot(x, y) < .6], 'arbusto', tom=0x9ab85a, exato=True)
    else: nevoa(a, 0, 0, ch.z(0, 0) - .02, .6, .6, .32, (.32, .33, .36), 4, .05); a.rochas([(a.r(-.4, .4), a.r(-.4, .4), .02, a.r(.004, .012)) for _ in range(40)], 0x3a3733)
    pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((-.33, .05), (-.345, .04), (-.3, -.08), (-.31, -.095), (-.38, .0))], .011, (0xd8d2c0, 0x9fb3c4, 0xc9b27a)); return a


def taniquetil(c):
    a = c.atelie(2)
    def f(X, Y):
        r = np.hypot(X, Y); an = np.arctan2(Y, X); T = c.terreno(X, Y); cr = fbm(xyz(np.cos(an) * 2.6, np.sin(an) * 2.6, r * .9), 5, 8, crista=True) - .85; corpo = .62 * r * suave(r, 4.1, 1.3); D = corpo + (.2 * cr + .06 * (fbm(xyz(X * 3.2, Y * 3.2, 1), 4, 9, crista=True) - .9)) * suave(r, .26, 1.2); return np.maximum(D, .012 + np.maximum(0, (.004 - T) - np.maximum(0, r - .23) * 2.2) * (r < .6))
    def cor(x, y, z, g, n1, n2, C, k):
        neve = misto(0xf4f7fa, 0xb7c8d8, np.clip(.25 + .5 * n1 + .4 * n2, 0, 1)); ro = misto(0x8e96a2, 0x5a616d, np.clip(.5 + .6 * n2, 0, 1)); return neve * (1 - k[:, None]) + ro * k[:, None]
    ch = Chao(c, a, f, 4.2, n=300, estica=True, cor=cor, lim=(3.6, 5.2), mats=('reboco', 'rocha'), borda=.03, denso=.4)
    with a.grupo('Pontos no relevo'): pass
    B, AZ, OU = 0xf5f3ec, 0x8fa9c8, 0xd9b35a
    with a.grupo('Ilmarin', 'Pontos no relevo', mat4(0, 0, .014)):
        for r, z0, z1 in ((.25, -.12, .012), (.2, .012, .05), (.145, .05, .092)): patamar(a, 0, 0, r, r, z0, z1, 0xeef0f0, 'claro', 0xe3e4e0, 'calcamento', 72, 36)
        for q in np.arange(16) * TAU / 16: a.torre(.226 * math.cos(q), .226 * math.sin(q), .012, .011, .055 + .02 * (round(q / TAU * 16) % 2), B, 'claro', 'cone', AZ, luz='luzfria', altura_teto=3.2)
        for q in np.arange(8) * TAU / 8 + .2: a.torre(.172 * math.cos(q), .172 * math.sin(q), .05, .017, .12, B, 'claro', 'cone', AZ, luz='luzfria', altura_teto=3.6); casas(a, [(.17 * math.cos(q + .39), .17 * math.sin(q + .39), .05, q + .39 + PI / 2, .03)], 'aman', (1, 2))
        for sx, cor_c, luz in ((-.045, AZ, 'luzfria'), (.045, OU, 'luz')):   # os dois tronos: Varda e Manwë
            a.torno('claro', B, [(.046, .092), (.044, .165), (.05, .168), (.05, .174)], 32, 0, sx); a.colunata(B, .05 * 0, sx, .001, sx, .092, .07, .003, 2); a.cupula('telha' if luz == 'luzfria' else 'metal', cor_c, 0, sx, .174, .046, .052, ouro=OU)
            for q in np.arange(14) * TAU / 14: a.tubo('claro', 0xffffff, [(.054 * math.cos(q), sx + .054 * math.sin(q), .092), (.054 * math.cos(q), sx + .054 * math.sin(q), .166)], .0032, 6)
            a.torno(luz, (1, .95, .8), [(0, 0), (.007, .012), (0, .034)], 6, 0, sx, .246, tampa=False)
        for q in np.arange(4) * TAU / 4 + PI / 4: a.torre(.112 * math.cos(q), .112 * math.sin(q), .092, .014, .25, B, 'claro', 'cone', AZ, luz='luzfria', altura_teto=4.4, andares=5); a.torno('luzfria', (.9, .96, 1), [(0, 0), (.004, .006), (0, .016)], 6, .112 * math.cos(q), .112 * math.sin(q), .41, tampa=False)
        a.escada(.36, 0, -.16, .24, 0, .012, .05, 0xe6e6e0)
        for r, z in ((.9, -.32), (1.3, -.5)): nevoa(a, 0, 0, z, r, r, .16, (.93, .95, .98), 3, .12, int(r * 9))
    return a


def pelori(c):
    a = c.atelie(3)
    def fenda(X, Y): return np.abs(Y + .1 * np.sin(X * 2.1) + .03 * np.sin(X * 6)) - .075
    def f(X, Y):
        n = fbm(xyz(X * 1.1, Y * 1.1, 2), 5, 14, crista=True) - .9; m = fbm(xyz(X * .5, Y * .5, 6), 3, 15); costa = -.06 + .16 * m + .05 * n; d = costa - X; H = (1.75 + .5 * m + .75 * n + .55 * (fbm(xyz(X * .2, Y * .75, 9), 3, 16, crista=True) - .8)) * suave(np.abs(Y), 5.2, 1.6) ** .8; pr = .56 * suave(d, -.02, .3) + .14 * suave(d, .3, .62) + .3 * suave(d, .55, 1.25); Z = H * pr * (1 - .96 * suave(d, 1.5, 3.7)) + .13 * n * suave(d, .1, .6); g = fenda(X, Y); Z = np.minimum(Z, .004 + np.maximum(g, 0) * (5.4 + 2.2 * n) + .9 * np.maximum(g, 0) ** 2)
        b = Z * 7.5 + .7 * m; b = b - np.floor(b); Z = Z + .05 * (suave(b, .1, .55) - b) * suave(Z, .06, .3); return np.where(d > -.12, Z, -.05)
    def cor(x, y, z, g, n1, n2, C, k):
        ro = misto(0x5b616a, 0x33373e, np.clip(.45 + .45 * n1 + .4 * n2, 0, 1)); ro = misto(ro, 0x7a7466, .3 * suave(n1, .1, .6)); ve = misto(0x3f5638, 0x5d6d44, np.clip(.5 + n2, 0, 1)); C = misto(ro, ve, suave(g, 1.1, .7) * suave(z, 1.0, .7)); C = misto(C, 0xf1f5f9, suave(z + .22 * n1 + .12 * n2, 1.15, 1.42) * suave(g, 2.3, 1.5)); lu = suave(np.abs(y), .7, .05) * suave(z, 2.1, .3) * suave(x, -1.6, .1); return misto(C, 0xe8c37a, .5 * lu)
    ch = Chao(c, a, f, 5.2, n=250, solto=True, cor=cor, lim=(1.2, 1.9), mats=('rocha', 'rocha'), orla=(.9, 1.), denso=.32, borda=.02)
    # a luz das Árvores: fundo claro na boca da passagem, feixes na fenda e o caminho dourado sobre a água
    for x, w0, w1, h, m, al in ((-2.35, .06, .34, 1.5, 'luz', 1.), (-1.5, .1, .5, 1.75, 'veu', .5), (-.8, .1, .52, 1.8, 'veu', .36), (-.2, .1, .5, 1.6, 'veu', .22)):
        y0 = -.1 * math.sin(x * 2.1) - .03 * math.sin(x * 6); V = [(x, y0 - w0, 0), (x, y0 + w0, 0), (x, y0 + w1, h), (x, y0 - w1, h)]; a.add(m, V, [(0, 1, 2, 3)], [(1., .9, .6, al), (1., .9, .6, al), (.95, .95, .95, al * .15), (.95, .95, .95, al * .15)], np.zeros((4, 2)))
    n = 14; t = np.linspace(0, 1, n); L = np.c_[t * 3.4, -.05 - .16 * t - .05 * np.sin(t * 9), np.full(n, .0035)]; R = np.c_[t * 3.4, .05 + .16 * t + .05 * np.sin(t * 7 + 1), np.full(n, .0035)]; i = np.arange(n - 1); al = .7 * (1 - t) ** .8; a.add('veu', np.r_[L, R], np.c_[i, i + 1, i + 1 + n, i + n], np.r_[np.c_[np.tile((1., .84, .45), (n, 1)), al], np.c_[np.tile((1., .84, .45), (n, 1)), al]], np.zeros((2 * n, 2)))
    a.rochas([(a.r(.0, .45), y, -.03, a.r(.03, .11)) for y in np.r_[a.rng.uniform(-3.6, -.22, 26), a.rng.uniform(.22, 3.6, 26)]], 0x4a4e55); nevoa(a, .25, 1.6, .02, .5, 1.4, .2, (.8, .86, .92), 3, .1); nevoa(a, .25, -1.7, .02, .5, 1.4, .2, (.8, .86, .92), 3, .1)
    ch.plantar(a, 2600, ('pinheiro', 'abeto'), (.035, .06), lambda x, y: 1. if .12 < ch.z(x, y) < 1. else 0, 0x3a4f38, incl=1.4)
    for i, (x, y, g) in enumerate(((1.25, .5, 2.8), (1.7, -.35, 2.95), (2.3, .75, 3.1))): a.navio(x, y, 0, g, .13, 'elfico', 0xf6f4ea, 0xf0ece0)
    return a


def helcaraxe(c):
    a = c.atelie(4); Z0, R = .058, 1.62; canal = curva([(-1.7, -.95), (-1.1, -.5), (-.6, -.42), (-.2, -.08), (.25, .08), (.55, .42), (1.05, .55), (1.7, 1.0)], .03)
    perto = distancia(canal, 1.7); largo = lambda x, y: .085 - .035 * x
    Chao(c, a, lambda X, Y: np.full(np.shape(X), Z0 - .006), R, n=70, solto=True, cor=lambda x, y, z, g, n1, n2, C, k: misto(0xdbe8f0, 0xa9c3d4, np.clip(.4 + .8 * n1, 0, 1)), mats=('reboco', 'reboco'), orla=(.86, 1.))
    q = np.arange(80) * TAU / 80; a.add('agua', np.r_[[[0, 0, Z0]], np.c_[1.4 * np.cos(q), 1.4 * np.sin(q), np.full(80, Z0)]], np.c_[np.zeros(80, int), np.arange(80) + 1, (np.arange(80) + 1) % 80 + 1], 0x1f3240, np.zeros((81, 2)))
    for (x, y), P in celulas(a.rng, 330, 1.5):
        d = perto(x, y)
        if d < largo(x, y): continue
        solta = d < largo(x, y) + .1; P = encolher(P, a.r(.012, .03) if solta else a.r(.001, .007)); h = a.r(.008, .018) if solta else a.r(.012, .03); t = a.r(.86, 1.05); inc = a.rng.normal(0, .05, 2) if a.r() < .3 else (0, 0); r0 = len(P); cz = P.mean(0); T = cz + (P - cz) * .97; z1 = Z0 + h + (T - cz) @ np.array(inc); V = np.r_[np.c_[P, np.full(r0, Z0 - .004)], np.c_[T, z1]]; i = np.arange(r0); a.add('polido', V, np.c_[i, (i + 1) % r0, (i + 1) % r0 + r0, i + r0], lin(0x86b4cc) * t); V2 = np.r_[[[*cz, z1.mean() + .001]], np.c_[T, z1]]; a.add('reboco', V2, np.c_[0 * i, i + 1, (i + 1) % r0 + 1], misto(0xeef5fa, 0xc3d8e6, np.clip(.4 + 1.2 * fbm(V2 * 4, 2, 3), 0, 1)) * t, organico=True)
    # cristas de pressão, blocos e os montes de gelo
    for s in range(9):
        q = a.r(0, TAU); x, y = a.r(-1.1, 1.1), a.r(-1.1, 1.1); L = []
        for k in range(26):
            u = (k / 25 - .5) * a.r(.5, .75); X, Y = x + u * math.cos(q) + .03 * math.sin(k), y + u * math.sin(q) + .03 * math.cos(k * 1.7)
            if perto(X, Y) > largo(X, Y) + .05 and math.hypot(X, Y) < 1.35: L.append((X, Y, Z0 + .004, a.r(.012, .03), a.r(.01, .022), a.r(.018, .05), a.r(0, 6)))
        a.rochas(L, 0xb9d6e6, mat='polido')
    a.rochas([(x, y, Z0 - .01, s, s * .8, s * e, g) for x, y, s, e, g in ((.95, .98, .17, .95, .4), (.62, 1.14, .1, 1.1, 1.), (-.95, .75, .16, .8, 2.), (1.12, -.35, .18, .75, .2), (.35, -1.05, .13, 1., 2.6), (-.45, 1.05, .1, .9, 1.7), (-1.1, -.95, .12, .7, .9))], 0xcfe4ef, mat='reboco')
    a.rochas([(p[0] + a.r(-.05, .05), p[1] + a.r(-.05, .05), Z0 - .006, a.r(.008, .02)) for p in canal[4:-4:2]], 0xd9ebf4, .5, mat='reboco')
    with a.grupo('se:travessia'):   # a hoste de Fingolfin
        fila = curva([(-1.15, .02), (-.75, -.1), (-.4, .12), (-.05, .28), (.2, .42), (.45, .72), (.8, .86), (1.2, 1.12)], .016); pessoas(a, [(x + a.r(-.012, .012), y + a.r(-.012, .012), Z0 + .02) for x, y in fila if a.r() < .85], .017, (0x33506e, 0x46618a, 0x59646e, 0x6b5a48, 0x2d3c52), .28)
        for x, y in fila[::14]: a.bandeira(x, y, Z0 + .02, .042, (0x2f5fa8, 0xd8dde2)[int(a.r() * 2)])
    for x, y, r, s in ((.2, .3, 1.1, 1), (-.8, -.5, .7, 2), (.8, .8, .8, 3)): nevoa(a, x, y, Z0 + .035, r, r * .6, .3, (.74, .82, .9), 4, .05, s)
    return a


# ------------------------------------------------------------------ florestas de Beleriand
def _coluna(cs, H=.98, r0=.055, raizes=6, abre=1.1, copa=.62, n=11, L=.2, sobe=.12, nivel=1, sem=0, torto=.02):
    """Tronco reto e alto, de copa só em cima."""
    def fazer(k, m):
        rg = np.random.default_rng(sem + k); fol = []; ax = fuste(m, H, r0 * rg.uniform(.85, 1.15), *cs, sem + k, raizes, torto, .28, abre)
        for i in range(n): u = copa + (1 - copa) * i / (n - 1); q = i * 2.4 + rg.uniform(-.3, .3); ramo(m, cs[0], ax(u * .98), (math.cos(q), math.sin(q), .5), L * (1.25 - .6 * i / n), r0 * .2, nivel, rg, fol, .4, sobe, 2)
        fol.append((*ax(1.), .16)); return fol
    return fazer


def espalhar(a, ch, n, dist, livre, alt, raio=.92):
    """Posições (x, y, z, altura) com distância mínima entre si."""
    P = []
    for _ in range(n * 30):
        x, y = a.r(-1, 1) * ch.R * raio, a.r(-1, 1) * ch.R * raio
        if math.hypot(x, y) < ch.R * raio and livre(x, y) and all(math.hypot(x - p[0], y - p[1]) > dist for p in P): P.append((x, y, ch.z(x, y) - .002, a.r(*alt)))
        if len(P) >= n: break
    return P


def flores(a, ch, n, cor, tam, onde, raio=.9, mat='tecido'):
    """Flores miúdas: quatro pétalas em leque a pouca altura do chão."""
    def f(m): m.add(mat, [(0, 0, .6), (1, .25, 1), (.25, 1, 1), (-1, .25, 1), (-.25, 1, 1), (-1, -.25, 1), (-.25, -1, 1), (1, -.25, 1), (.25, -1, 1)], [(0, 1, 2), (0, 4, 3), (0, 5, 6), (0, 8, 7)], (1., 1., 1.), np.zeros((9, 2)))
    Ms, T = [], []; cores = cor if isinstance(cor, (tuple, list)) else (cor,)
    for _ in range(n):
        x, y = a.r(-1, 1) * ch.R * raio, a.r(-1, 1) * ch.R * raio
        if math.hypot(x, y) < ch.R * raio and a.r() < onde(x, y): Ms.append(mat4(x, y, ch.z(x, y) + tam * .4, a.r(0, TAU), tam * a.r(.7, 1.2))); T.append(lin(cores[int(a.rng.integers(0, len(cores)))]))
    a.carimbar(('florzinha', mat), f, Ms, T)


def doriath(c):
    a = c.atelie(5); rio = [(-.07, -.72), (-.02, -.5), (.05, -.3), (-.02, -.1), (-.06, .08), (.03, .28), (.02, .5), (.12, .72)]
    ch = Chao(c, a, lambda X, Y: .02 + .012 * fbm(xyz(X * 3, Y * 3, 1), 4, 21) + .02 * suave(np.abs(X - .02), .08, .5), .74, n=150, rios=[(rio, .017, .008)], verde=(0x4f7a2e, 0x86a848)); jr = junto(ch)
    longe = ch.dist[0]; vis = visada(c)
    P = espalhar(a, ch, 58, .066, lambda x, y: longe(x, y) > .04 and vis(x, y), (.2, .27)); bosque_antigo(a, 'faia', 4, _coluna((0x8d9484, 0x5f6a55), sem=11, copa=.55, L=.24), P, 2, (0x8fb84a, 0x7aa83e, 0xa6c75c, 0x6d9a3a), .95)
    ch.plantar(a, 700, ('faia', 'betula'), (.05, .09), lambda x, y: .8 if longe(x, y) > .12 and vis(x, y) else 0, 0x86ad48); flores(a, ch, 5200, (0xffffff, 0xf4f8ee), .0032, lambda x, y: jr(x, y) if longe(x, y) > .02 else 0); ch.plantar(a, 900, ('arbusto',), (.004, .009), lambda x, y: .6, 0x7fa548); seixos(a, ch, 260, (.004, .011), 0x7f8272, lambda x, y: float(suave(longe(x, y), .035, .016)))
    pessoas(a, [(.055, .1, ch.z(.055, .1)), (.062, .093, ch.z(.062, .093)), (.05, -.06, ch.z(.05, -.06))], .009, (0xb9c4c9, 0x7d9a76)); nevoa(a, 0, .3, .05, .35, .4, .1, (.95, .98, .8), 3, .05); return a


def nan_elmoth(c):
    a = c.atelie(6); vis = visada(c); tri = curva([(.02, -.7), (-.02, -.45), (.03, -.2), (-.01, .05), (.05, .24)], .02); longe = distancia(tri, 1.8)
    ch = Chao(c, a, lambda X, Y: .016 + .014 * fbm(xyz(X * 4, Y * 4, 1), 4, 31) + .012 * suave(_segmentos(tri, X, Y)[0], .02, .14), .66, n=140, verde=(0x2f3b26, 0x4b5a34), cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0x3a2f22, .8 * suave(_segmentos(tri, x, y)[0] + .006 * n2, .018, .008)))
    P = espalhar(a, ch, 60, .058, lambda x, y: longe(x, y) > .036 and math.hypot(x - .05, y - .3) > .085 and vis(x, y), (.26, .36)); bosque_antigo(a, 'sombra', 4, _coluna((0x453d37, 0x292522), r0=.066, raizes=7, abre=1.3, copa=.6, L=.22, sobe=-.06, sem=21), P, 3, (0x2e4229, 0x263826, 0x3a4c31), 1.1)
    ch.plantar(a, 520, ('abeto', 'pinheiro'), (.05, .1), lambda x, y: .9 if longe(x, y) > .07 and vis(x, y) else 0, 0x26332a); ch.plantar(a, 700, ('arbusto',), (.005, .01), lambda x, y: .5, 0x2f3c26); flores(a, ch, 500, 0xdfe6df, .0028, lambda x, y: .8 if .02 < longe(x, y) < .09 else 0)
    # a casa de Eöl e o fogo da forja
    with a.em(.05, .3, ch.z(.05, .3) - .002, .1):
        a.casa(0, 0, 0, .062, .034, .02, 0, 0x4a4a52, 0x2f3239, 'rustica', estilo='ogiva', chamine=False, alt=.8, luz='luz'); a.casa(-.042, -.004, 0, .026, .028, .015, PI / 2, 0x43434b, 0x2b2e35, 'rustica', estilo='ogiva', alt=.8, luz='luz'); a.torre_quadrada(.036, .008, 0, .016, .042, 0, 0x4a4a52, 'rustica', 'ameias'); a.torno('luz', (1, .5, .2), [(.004, 0), (0, .008)], 6, -.042, -.024, .002); halo(a, -.04, -.03, .004, .06, (1., .5, .2), .4); fumaca(a, -.035, .004, .03, .1, .006, 0x33302e, (.2, .1), 7)
    pessoas(a, [(-.0, -.1, ch.z(0, -.1))], .009, (0xd9dde2,), 1.)
    for x, y, s in ((.02, -.1, 1), (-.25, .1, 2), (.28, .05, 3)): nevoa(a, x, y, .04, .25, .3, .16, (.5, .6, .62), 3, .06, s)
    return a


def cabana(a, x, y, z, ang, w, d, h, tora=0x7a5a3a, palha=0x8a7a4a, luz=None):
    """Casa de toras com telhado de palha ou tábuas."""
    with a.em(x, y, z, ang):
        n = 6
        for i in range(n):
            e = h / n
            for s in (-1, 1): a.tubo('madeira', tora, [(-w * .56, s * d / 2, e * (i + .5)), (w * .56, s * d / 2, e * (i + .5))], e * .56, 5); a.tubo('madeira', tora, [(s * w / 2, -d * .58, e * (i + .9)), (s * w / 2, d * .58, e * (i + .9))], e * .56, 5)
        a.caixa('vao', 0x1c1712, w * .1, -d * .54, 0, w * .16, d * .06, h * .72, bisel=0); a.caixa('luz' if luz else 'vao', luz or 0x1c1712, -w * .24, -d * .54, h * .35, w * .12, d * .06, h * .28, bisel=0)
        a.duas_aguas('palha', palha, 0, 0, h, w * 1.1, d * 1.1, d * .8, parede='madeira', cor_parede=tora, beiral=.24); a.caixa('rustica', 0x857d70, w * .3, d * .3, h * .6, w * .12, w * .12, d * .95, bisel=0)


def brethil(c):
    a = c.atelie(7); vis = visada(c, .06, .12); rio = [(.36, -.7), (.24, -.44), (.17, -.2), (.2, .0), (.12, .2), (.2, .42), (.3, .7)]; tri = curva([(-.1, -.72), (-.03, -.45), (.04, -.24), (-.02, -.05), (-.05, .1), (.0, .2)], .02); longe = distancia(tri, 1.8)
    ch = Chao(c, a, lambda X, Y: .018 + .014 * fbm(xyz(X * 3, Y * 3, 1), 4, 41) + .012 * suave(np.abs(X), .15, .55), .74, n=150, rios=[(rio, .018, .007)], verde=(0x55762f, 0x86a048), cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0x9a8154, .75 * suave(_segmentos(tri, x, y)[0] + .004 * n2, .012, .006))); r = ch.dist[0]
    clar = lambda x, y: math.hypot(x + .02, (y - .2) * 1.1) < .13
    def betula(k, m):
        rg = np.random.default_rng(60 + k); fol = []; ax = fuste(m, .95, .02, 0xe6e4da, 0x6a655c, 60 + k, 4, .05, .35, .5, 7, 12)
        for i in range(9): u = .42 + .56 * i / 8; q = i * 2.4; p = ax(u * .95); e = np.array([math.cos(q), math.sin(q), .5]) * .17 * (1.3 - .7 * i / 8); m.tubo('madeira', 0xb9b5a8, [p, p + e * .6, p + e], .006, 3, .002); fol += [(*(p + e), .17), (*(p + e * .5 + [0, 0, -.03]), .15)]
        return fol
    P = espalhar(a, ch, 120, .034, lambda x, y: not clar(x, y) and longe(x, y) > .03 and r(x, y) > .034 and vis(x, y), (.1, .15)); bosque_antigo(a, 'betula', 4, betula, P, 1, (0x8db04c, 0xa4bd5c, 0x7a9c42), 1.05)
    ch.plantar(a, 700, ('betula', 'betula', 'carvalho'), (.045, .08), lambda x, y: 0 if clar(x, y) or longe(x, y) < .05 or not vis(x, y) else .7, 0x86a84a); ch.plantar(a, 2600, ('tufo',), (.006, .011), lambda x, y: 0 if clar(x, y) or longe(x, y) < .014 else .75, (0x7fa23c, 0x6b9036, 0x94b04a))   # samambaias
    for x, y, g, w in ((-.07, .22, .5, .036), (-.0, .275, -.1, .046), (.055, .2, -.9, .032), (-.085, .14, 1.2, .03), (.03, .115, -2.4, .026)): cabana(a, x, y, ch.z(x, y) - .001, g, w, w * .7, w * .36, luz=(1, .72, .4))
    for q in np.arange(26) * TAU / 26: x, y = -.02 + .125 * math.cos(q), .2 + .115 * math.sin(q); abs(q - 4.6) > .3 and a.tubo('madeira', 0x6d5236, [(x, y, ch.z(x, y) - .002), (x, y, ch.z(x, y) + .009)], .0022, 5)
    seixos(a, ch, 160, (.004, .01), 0x7c7a6c, lambda x, y: float(suave(r(x, y), .035, .018))); pessoas(a, [(-.02, .17, ch.z(-.02, .17)), (-.01, .165, ch.z(-.01, .165)), (.0, -.12, ch.z(0, -.12)), (.02, .22, ch.z(.02, .22))], .008); x, y = -.03, .185; a.chama(x, y, ch.z(x, y), .008); fumaca(a, x, y, ch.z(x, y) + .008, .09, .005, 0x8a8a88, (.2, .1), 7); return a


def cabed_en_aras(c):
    a = c.atelie(8); RIO = curva([(-1.13, 1.96), (-.97, 1.33), (-.74, .86), (-.44, .43), (-.11, .02), (.23, -.38), (.58, -.76), (.95, -1.1), (1.34, -1.48)], .03); H = .19
    def f(X, Y):
        d, u, l = _segmentos(RIO, X, Y); n = fbm(xyz(X * 4, Y * 4, 1), 4, 51); p = fbm(xyz(X * 13, Y * 13, 3), 4, 52, crista=True) - .95; w = .028 + .012 * n + .012 * p; pl = H * (1 + .22 * fbm(xyz(X * 1.6, Y * 1.6, 5), 3, 53)); t = d - w; Z = pl * (.58 * suave(t, 0, .022) + .27 * suave(t, .03, .052) + .15 * suave(t, .07, .2)) - .012; b = Z * 30 + n; b = b - np.floor(b); return Z + .012 * (suave(b, .1, .5) - b) * suave(t, 0, .01) * suave(t, .1, .05)
    ch = Chao(c, a, f, .95, n=260, lim=(.9, 1.5), orla=(.62, .98), verde=(0x3c4d2a, 0x5b6b3a), pedra=(0x6b6d6c, 0x363a3c), denso=.36)
    # água branca: leito escuro, cordões de espuma, névoa
    Q = np.array([p for p in RIO if math.hypot(*p) < .93]); d = np.gradient(Q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); lado = np.c_[-d[:, 1], d[:, 0]]; zr = ch.T(Q[:, 0], Q[:, 1]) + .006
    for mat, w, dz, cor in (('agua', .04, 0, 0x4d747c), ('polido', .03, .0012, None)):
        n = 9; t = np.linspace(-1, 1, n); k = len(Q); V = np.stack([Q[:, None, 0] + lado[:, None, 0] * t * w, Q[:, None, 1] + lado[:, None, 1] * t * w, zr[:, None] + dz + .003 * (mat == 'polido') * np.abs(fbm(xyz(np.arange(k)[:, None] * .8, t[None] * 3, 1), 3, 5))], -1).reshape(-1, 3); i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n - 1), indexing='ij')); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]; F = F if normais(V, F)[:, 2].sum() > 0 else F[:, ::-1]
        if mat == 'polido': es = fbm(np.c_[V[:, :2] * 24, V[:, :1] * 0], 3, 8); F = F[es[F].mean(1) > -.12]; a.add(mat, V, F, misto(0xa8c4c6, 0xffffff, np.clip(.5 + es, 0, 1)), organico=True)
        else: a.add(mat, V, F, cor, np.zeros((len(V), 2)))
    a.rochas([(x + s[0] * o, y + s[1] * o, z - .004, a.r(.006, .015)) for (x, y), s, z in zip(Q[::1], lado, zr) for o in (a.r(-.03, .03),)], 0x44484a)
    for i in range(3, len(Q) - 3, 5): nevoa(a, *Q[i], float(zr[i]) + .02, .09, .09, .3, (.86, .91, .93), 3, .06, i)
    dr = distancia(RIO, 1.); ch.plantar(a, 3000, ('pinheiro', 'abeto', 'pinheiro'), (.035, .062), lambda x, y: .8 if dr(x, y) > .085 else 0, (0x2f4430, 0x385038, 0x2a3c2c), incl=.9); penhascos(a, [(x + s[0] * o, y + s[1] * o, ch.z(x + s[0] * o, y + s[1] * o) - .012, a.r(.018, .036)) for (x, y), s in zip(Q[::2], lado[::2]) for o in (a.r(.06, .1), -a.r(.06, .1))], 1.1, 0x55595a, 1)
    # o salto do cervo
    with a.em(.012, .0, float(ch.T(0, 0)) + .19, .75, .018):
        m = 0x6b4a30; a.caixa('madeira', m, 0, 0, .3, .62, .2, .24); a.tubo('madeira', m, [(.28, 0, .44), (.46, 0, .72)], .07, 6, .05); a.caixa('madeira', m, .54, 0, .7, .22, .1, .11); [a.tubo('madeira', m, [(s * .26, y, .36), (s * .5, y, .2), (s * .72, y, .22)], .035, 4, .018) for s in (-1, 1) for y in (-.06, .06)]; [a.tubo('madeira', 0xb9a27a, [(.48, y * .04, .8), (.4, y * .14, 1.0), (.46, y * .2, 1.16)], .018, 4, .006) for y in (-1, 1)]
    return a


def ossiriand(c):
    a = c.atelie(9); vis = visada(c, .07, .16); rio = [(-.9, -.1), (-.62, -.16), (-.4, -.04), (-.2, .03), (.0, -.05), (.2, -.03), (.42, .08), (.65, .02), (.9, .1)]
    ch = Chao(c, a, lambda X, Y: .02 + .016 * fbm(xyz(X * 2.6, Y * 2.6, 1), 4, 71) + .03 * suave(np.abs(Y), .12, .6), .9, n=150, rios=[(rio, .026, .007)], verde=(0x5c8a34, 0x93b253)); r = ch.dist[0]
    bosq = lambda x, y: (1. if fbm(xyz(x * 3.2, y * 3.2, 4), 2, 72) > .08 else .06) * (r(x, y) > .06) * vis(x, y)
    ch.plantar(a, 950, ('carvalho', 'faia', 'carvalho', 'betula'), (.045, .08), bosq, (0, 0x7c9f46)); ch.plantar(a, 500, ('salgueiro', 'betula'), (.03, .05), lambda x, y: .3 if .035 < r(x, y) < .07 and vis(x, y) else 0)
    flores(a, ch, 5200, (0xffffff, 0xf4d95a, 0xffffff, 0xb58ad0), .0026, lambda x, y: float(np.clip(.4 + 1.5 * fbm(xyz(x * 5, y * 5, 9), 2, 73), 0, 1)) if r(x, y) > .034 else 0); ch.plantar(a, 900, ('arbusto',), (.004, .008), lambda x, y: .6, 0x86aa4c); ch.plantar(a, 420, ('junco',), (.006, .01), lambda x, y: 1. if .028 < r(x, y) < .045 else 0)
    seixos(a, ch, 420, (.004, .014), 0x9a9788, lambda x, y: float(suave(r(x, y), .05, .024)) + .04); pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((.1, .05), (.11, .058), (-.1, .09), (.22, -.12))], .009, (0x4f7a3c, 0x6b8a3f, 0x3f6a4a)); return a


def hithlum(c):
    a = c.atelie(10); lagos = [Lago(.62, -.12, .5, .24, .1, .004, 1), Lago(-.18, .04, .34, .17, -.2, .006, 2), Lago(-.8, -.08, .3, .13, .15, .009, 3), Lago(-1.36, .06, .24, .1, 0, .014, 4)]
    def f(X, Y): n = fbm(xyz(X * 1.6, Y * 1.6, 1), 5, 81, crista=True) - .9; m = fbm(xyz(X * 1.1, Y * 1.1, 5), 3, 82); v = np.abs(Y + .1 * np.sin(X * 1.6)); return .02 + .02 * m + (.42 + .16 * m + .2 * n) * suave(v, .42, 1.35) * (1.15 - .25 * X) + .02 * n
    ch = Chao(c, a, f, 2.35, n=220, lagos=lagos, verde=(0x56633a, 0x7e7f52), pedra=(0x7d7f80, 0x4b4f54), lim=(.42, .85), orla=(.72, 1.), denso=.42); perto = lambda x, y: min(float(l.q(np.array(x), np.array(y))) for l in lagos)
    for i in range(3): p, q = lagos[i], lagos[i + 1]; P = curva([(q.x, q.y, q.z), ((p.x + q.x) / 2, (p.y + q.y) / 2 + .02, (p.z + q.z) / 2 + .001), (p.x, p.y, p.z)], .015); riacho(a, P, .014, i)
    ch.plantar(a, 900, ('pinheiro', 'betula', 'pinheiro'), (.03, .055), lambda x, y: .5 if fbm(xyz(x * 2, y * 2, 3), 2, 83) > .12 and perto(x, y) > 1.3 else .02, (0x3c5038, 0x4a5c3e)); ch.plantar(a, 1500, ('arbusto',), (.006, .013), lambda x, y: .7, (0x7a6a5a, 0x6b7040, 0x85705f)); ch.plantar(a, 500, ('junco',), (.008, .014), lambda x, y: 1. if 1.02 < perto(x, y) < 1.25 else 0, seco=False)
    seixos(a, ch, 260, (.01, .035), 0x84867f, lambda x, y: .6 if abs(y) < 1.4 else .2)
    for i, (x, y, z, rx, ry, al) in enumerate(((.5, .15, .07, .7, .2, .08), (-.5, .25, .1, .6, .2, .12), (-1.5, .05, .13, .5, .5, .26), (-.6, 1.05, .34, .9, .35, .3), (-.6, -1.1, .34, .9, .35, .3), (.7, 1.2, .36, .8, .3, .24))): nevoa(a, x, y, z, rx, ry, al, (.84, .87, .9), 4, .09, i)
    return a


def dorthonion(c):
    a = c.atelie(11); vivo = c.fase == 'ativo'; lagos = [Lago(.06, -.02, .2, .12, .2, .001, 1), Lago(-.1, .36, .15, .09, -.3, .002, 2), Lago(.1, .68, .12, .07, .1, .004, 3)]; tri = curva([(-.34, -1.5), (-.3, -.9), (-.24, -.45), (-.3, -.1), (-.4, .3), (-.3, .8)], .03)
    def f(X, Y): n = fbm(xyz(X * 1.9, Y * 1.9, 1), 5, 91, crista=True) - .9; m = fbm(xyz(X * 1.6, Y * 1.6, 5), 3, 92); p = suave(Y + .22 * m + .1 * n, 1.02, 1.12) * suave(np.abs(X), 1.3, .5); return .012 + .014 * m + .035 * suave(np.abs(X - .02), .3, 1.1) + .075 * p * (1 + .35 * m) + .012 * n * suave(np.abs(X), .3, .8)
    v = (0x55603a, 0x7d7147) if vivo else (0x2b3128, 0x3f3c33)
    def cor(x, y, z, g, n1, n2, C, k): C = misto(C, 0x7a5570 if vivo else 0x35303a, .55 * suave(fbm(xyz(x * 6, y * 6, 2), 3, 94), .05, .45) * (1 - k)); return misto(C, 0xa08a62 if vivo else 0x4a4238, .7 * suave(_segmentos(tri, x, y)[0] + .008 * n2, .02, .01))
    ch = Chao(c, a, f, 1.75, n=210, lagos=lagos, estica=True, verde=v, pedra=(0x8b887c, 0x55534d) if vivo else (0x55555a, 0x2c2c31), cor=cor, lim=(.6, 1.1), denso=.42); perto = lambda x, y: min(float(l.q(np.array(x), np.array(y))) for l in lagos); vis = visada(c, .1, .3); dt = distancia(tri, 1.8)
    mata = lambda x, y: (1. if fbm(xyz(x * 2, y * 2, 3), 2, 93) + .5 * (abs(x) - .45) > 0 else .05) * (perto(x, y) > 1.4) * vis(x, y) * (dt(x, y) > .05)
    if vivo: ch.plantar(a, 3400, ('pinheiro', 'abeto', 'pinheiro'), (.045, .085), mata, (0x33482c, 0x3e5632, 0x2c3f2c)); ch.plantar(a, 1500, ('arbusto',), (.006, .012), lambda x, y: .7, (0x8a6480, 0x6c7040, 0x7a5a68))
    else: ch.plantar(a, 3000, ('pinheiro', 'morta', 'abeto', 'morta'), (.05, .09), mata, (0x1d2620, 0x232a26, 0x2a2a2c)); ch.plantar(a, 700, ('morta', 'arbusto'), (.008, .02), lambda x, y: .6, 0x33332f)
    with a.grupo('Base'): seixos(a, ch, 300, (.006, .02), 0x8b8a80 if vivo else 0x45464a, lambda x, y: .6)
    with a.grupo('Pontos no relevo'): pass
    for i, (x, y, al) in enumerate(((.05, .2, .1), (-.5, .9, .14), (.6, .8, .14)) if vivo else ((0, 0, .36), (-.5, .6, .4), (.6, .5, .4), (.1, 1., .4))):
        with a.grupo(f'Névoa {i + 1}', 'Pontos no relevo', mat4(x, y, ch.z(x, y))): nevoa(a, 0, 0, .04, .6, .4, al, (.84, .87, .88) if vivo else (.38, .4, .45), 4, .1, i)
    return a


def anfauglith(c):
    a = c.atelie(12); vivo = c.fase == 'ativo'
    f = lambda X, Y: .016 + .012 * fbm(xyz(X * 1.6, Y * 1.6, 1), 4, 101) + .05 * suave(np.hypot(X - .55, (Y - .8) * 1.3), .32, .05) + (.0 if vivo else .05) * suave(np.hypot(X, Y), .9, 1.3) * np.clip(fbm(xyz(X * 2.2, Y * 2.2, 5), 4, 102, crista=True) - .8, 0, 1)
    if vivo:   # Ard-galen, a planície verde
        ch = Chao(c, a, f, 1.75, n=130, verde=(0x5f8a36, 0xa3b45c)); m = lambda x, y: float(fbm(xyz(x * 2.4, y * 2.4, 6), 3, 103)); flores(a, ch, 5000, (0xffffff, 0xf0d860, 0xd98a9a), .004, lambda x, y: float(np.clip(m(x, y) * 3, .03, 1))); ch.plantar(a, 2600, ('arbusto', 'junco', 'junco'), (.007, .014), lambda x, y: .7, (0x8fae50, 0xb0b468)); ch.plantar(a, 150, ('carvalho', 'betula'), (.04, .06), lambda x, y: .8 if m(x, y) > .3 else .02); seixos(a, ch, 60, (.008, .02), 0x9a9685)
        for x, y in ((.1, .2), (.16, .24), (.2, .17), (-.2, .3), (-.27, .26), (-.23, .36), (.05, .3)):   # os cavalos dos Noldor
            with a.em(x, y, ch.z(x, y), a.r(0, 6), .017): co = (0x6b4a30, 0x8a6a48, 0xd8d2c4)[int(a.r() * 3)]; a.caixa('madeira', co, 0, 0, .42, .8, .26, .32); a.tubo('madeira', co, [(.34, 0, .62), (.58, 0, 1.0), (.76, 0, .9)], .1, 6, .07); [a.tubo('madeira', co, [(sx * .32, sy * .09, .45), (sx * .33, sy * .09, 0)], .05, 4, .03) for sx in (-1, 1) for sy in (-1, 1)]
        return a
    cinza = lambda x, y, z, g, n1, n2, C, k: misto(misto(0x55483b, 0x2c2622, np.clip(.45 + .6 * n1 + .3 * n2, 0, 1)), 0x7a6a56, .5 * suave(n2, .2, .7)); ch = Chao(c, a, f, 1.75, n=150, cor=cinza, mats=('rocha', 'rocha'), pedra=(0x40352c, 0x211d1a))
    for (x, y), P in celulas(a.rng, 700, 1.05):   # barro rachado, com brasas em algumas fendas
        P = encolher(P, a.r(.0018, .0055)); n = len(P); z = np.array([ch.z(*p) for p in P]); h = a.r(.0015, .0045); i = np.arange(n); co = misto(0x7a6852, 0x4a3e33, a.r()); T = encolher(P, .003); V = np.r_[np.c_[P, z - .001], np.c_[T, z + h]]; a.add('rocha', V, np.c_[i, (i + 1) % n, (i + 1) % n + n, i + n], co * .55); a.add('rocha', np.r_[[[x, y, ch.z(x, y) + h * .8]], V[n:]], np.c_[0 * i, i + 1, (i + 1) % n + 1], co * a.r(.85, 1.1), organico=True)
    for _ in range(26): x, y = a.r(-.9, .9), a.r(-.9, .9); q = a.r(0, 6); a.tubo('luz', (1, .38, .1), [(x + math.cos(q) * u, y + math.sin(q) * u + .006 * math.sin(u * 90), ch.z(x + math.cos(q) * u, y + math.sin(q) * u) + .0012) for u in np.linspace(0, a.r(.04, .1), 7)], .0014, 3)
    def toco(k, m):
        rg = np.random.default_rng(300 + k); ax = fuste(m, .8 if k < 3 else .45, .075, 0x2a2522, 0x100e0d, 300 + k, 5, .16, .35 if k < 3 else .5, 1.1, 8, 9, .1)
        if k < 3: [ramo(m, 0x1d1917, ax(u), (math.cos(q), math.sin(q), .5), .32, .03, 1, rg, [], .9, .06, 2) for u, q in ((.5, 1. + k), (.66, 3.4 + k), (.8, 5.2 + k))]
        return []
    P = espalhar(a, ch, 190, .05, visada(c, .02, .05), (.03, .075)); bosque_antigo(a, 'toco', 6, toco, [(x, y, z, h * (1.7 if i % 9 == 0 else 1)) for i, (x, y, z, h) in enumerate(P)], 0); a.arvores([(x, y, ch.z(x, y), a.r(.02, .05)) for x, y in ((a.r(-1.5, 1.5), a.r(-1.5, 1.5)) for _ in range(260)) if math.hypot(x, y) < 1.5], 'morta', tom=0x2a2624, exato=True); seixos(a, ch, 260, (.005, .018), 0x3a332d)
    for i, (x, y, h, r) in enumerate(((-.75, 1.0, .75, .05), (.2, 1.3, .9, .06), (.85, .7, .6, .04), (-1.05, .2, .5, .035))): fumaca(a, x, y, ch.z(x, y), h, r, 0x3a332f, (.7, .1), 14, 2.8, 0x7a6d62); halo(a, x, y, ch.z(x, y) + .006, .06, (1., .42, .12), .55); a.torno('luz', (1, .45, .15), [(.02, 0), (.008, .02), (0, .05)], 7, x, y, ch.z(x, y), tampa=False)
    for x, y, s in ((-.3, .5, 1), (.5, .3, 2), (0, 1., 3)): nevoa(a, x, y, .05, .8, .5, .2, (.52, .45, .38), 3, .08, s)
    return a


# ------------------------------------------------------------------ costas de Beleriand
def brithombar(c):
    a = c.atelie(13); vivo = c.fase == 'ativo'; Pd, Te = 0xa7a498, 0x55606a
    def f(X, Y):   # enseada aberta para o sul entre dois braços de rocha
        n = fbm(xyz(X * 4.5, Y * 4.5, 1), 5, 111, crista=True) - .9; m = fbm(xyz(X * 2, Y * 2, 5), 3, 112); r = np.hypot(X, (Y + .02) * 1.05); an = np.abs(np.arctan2(X, -(Y + .02))); boca = suave(an, .55, .8); s = r - (.33 + .02 * m); alto = .03 + .055 * suave(Y + .3 * np.abs(X), .15, .6) + .035 * suave(np.abs(X), .45, .8); fora = suave(Y + .35 * np.maximum(np.abs(X) - .5, 0) + .1 * m + .05 * n, -.36, -.24)
        return -.03 + (alto + .03 + .014 * n + .008 * m) * suave(s, .0, .035) * boca * fora
    def cor(x, y, z, g, n1, n2, C, k): C = misto(C, misto(0x6d6a60, 0x3c3b36, np.clip(.5 + n2, 0, 1)), suave(z, .02, .008)); return misto(C, 0xa39c8a, .75 * suave(np.hypot(x, y + .02) + .01 * n2, .43, .39) * suave(y, -.05, .05))
    ch = Chao(c, a, f, .9, n=210, solto=True, cor=cor, verde=(0x5b6f34, 0x8a8f50), pedra=(0x827d70, 0x4b4841), orla=(.86, 1.), borda=.006, denso=.4)
    pt = lambda q, r: (r * math.sin(q), -.02 + r * math.cos(q) / 1.05); queda = None if vivo else (lambda i: (.35, .8, .2, .55, .9, .15, .6)[i % 7]); kw = dict(m=.006, passo=.05, queda=queda)
    cais = [pt(q, .335) for q in np.linspace(-1.95, 1.95, 27)]; a.muralha(cais, -.03, .047, .022, Pd, m=.004, passo=.06, seteiras=False)   # cais
    ext = [pt(q, .5) for q in np.linspace(-1.75, 1.75, 21)]; ext = [(x, y) for x, y in ext]; zs = [max(ch.z(x, y), .012) for x, y in ext]
    for (p, z0), (q, z1) in zip(zip(ext, zs), zip(ext[1:], zs[1:])): a.muralha([p, q], min(z0, z1) - .012, .062, .018, Pd, **kw)
    for i in range(0, 21, 4): a.torre(*ext[i], zs[i] - .01, .021, .095 if vivo else a.r(.03, .07), Pd, 'cantaria', 'ameias' if vivo else 'nada', m=.006)
    for sg in (-1, 1):   # molhes de pedra que fecham o porto
        P = [(sg * .335, -.14), (sg * .315, -.25), (sg * .24, -.34), (sg * .14, -.385)] if sg < 0 else [(.335, -.14), (.31, -.24), (.225, -.325), (.13, -.35)]
        for p, q in zip(P, P[1:]): a.muralha([p, q] if sg < 0 else [q, p], -.04, .085, .034, Pd, m=.006, passo=.05, queda=queda, seteiras=False)
        x, y = P[-1]; a.torre_quadrada(x, y, -.04, .062, .19 if vivo else .1, .2 * sg, Pd, 'cantaria', 'ameias', luz='luz' if vivo else None); vivo and a.chama(x, y, .152, .022)
        a.rochas([(px + a.r(-.05, .05) + sg * .05, py + a.r(-.05, .03) - .03, -.012, a.r(.012, .032)) for px, py in P for _ in range(9)], 0x55524a)
    L = []
    for r, tam in ((.385, .032), (.445, .031), (.565, .03), (.63, .028)):
        for q in np.arange(-1.55, 1.56, tam * 1.45 / r):
            x, y = pt(q + a.r(-.02, .02), r + a.r(-.006, .006)); z = ch.z(x, y)
            if a.r() < (.93 if r < .5 else .5) and z > .012: L.append((x, y, z - .002, -q + PI + a.r(-.08, .08), tam * a.r(.85, 1.12)))
    if vivo: casas(a, L, 'norte', (1, 2, 2), parede=0xaaa79b, telha=Te, soco=0x86837a); a.torre(-.0, .42, ch.z(0, .42) - .004, .03, .15, 0xb5b2a6, 'cantaria', 'cone', Te, luz='luz', janela='ogiva')
    else: [a.casa_ruina(x, y, z, t * a.r(1.1, 1.5), t * .9, t * .6, g, 0x6f6b62) for x, y, z, g, t in L if a.r() < .72]; a.torre(0, .42, ch.z(0, .42) - .004, .03, .055, 0x85827a, 'cantaria', 'nada'); [fumaca(a, x, y, ch.z(x, y), .3, .018, 0x35312e, (.4, -.2), 9) for x, y in ((-.36, .22), (.3, .34), (.05, .52))]; [a.chama(x, y, ch.z(x, y), a.r(.014, .026)) for x, y in ((-.36, .22), (-.33, .26), (.3, .34), (.05, .52), (.42, .1))]
    for q in (-1.1, -.45, .3, 1.0):   # trapiches
        x, y = pt(q, .33); x1, y1 = pt(q, .24); g = math.atan2(y1 - y, x1 - x); a.caixa('madeira', 0x6b5138, (x + x1) / 2, (y + y1) / 2, .012, .095, .014, .004, g); [a.tubo('madeira', 0x4c3a28, [(x + (x1 - x) * u, y + (y1 - y) * u, -.02), (x + (x1 - x) * u, y + (y1 - y) * u, .02)], .0022, 5) for u in (.1, .4, .7, 1.)]
    if vivo:
        for x, y, g, l in ((-.13, .12, .8, .085), (.12, .16, 2.2, .08), (.2, .0, 1.7, .075), (-.2, -.06, -.5, .07), (.02, -.02, -1.4, .09), (-.05, -.62, -1.5, .09), (.4, -.75, -2.2, .08)): a.navio(x, y, 0, g, l, 'elfico', 0xf2efe4, 0xd9d5c8, velas=y < -.3 or l > .086)
    else:
        for x, y, g, l in ((-.1, .1, .8, .08), (.15, .05, 2.2, .08)):
            with a.em(x, y, -.012, g, M=None): a.navio(0, 0, 0, 0, l, 'elfico', 0x4a453e, 0x3f362c, velas=False)
    a.rochas([(x, y, -.014, a.r(.014, .045)) for x, y in ((a.r(-.75, .75), a.r(-.72, -.36)) for _ in range(46)) if abs(x) > .16], 0x5b584f); ch.plantar(a, 700, ('arbusto',), (.005, .011), lambda x, y: .8 if math.hypot(x, y) > .56 else 0, (0x6f7d42, 0x8a8a55)); seixos(a, ch, 160, (.008, .024), 0x827d70, lambda x, y: .7 if math.hypot(x, y) > .55 else 0); pessoas(a, [(*pt(q, .355), .018) for q in a.rng.uniform(-1.4, 1.4, 22)], .008) if vivo else None; return a


def portos_sirion(c):
    a = c.atelie(14); vivo = c.fase == 'ativo'; ILHAS = [(-.2, .02, .17, .1, .4), (-.36, -.22, .13, .09, 1.), (.07, .2, .19, .07, -.3), (.32, .1, .13, .06, -.5), (.27, -.12, .12, .05, -.6), (.05, -.42, .15, .045, -.4), (-.12, -.58, .12, .05, -.3), (-.42, .22, .17, .1, 0), (-.1, .45, .24, .08, .1), (.45, .34, .18, .07, -.4), (.55, -.2, .09, .035, -.8), (.36, -.48, .1, .03, -.7), (-.5, -.5, .14, .08, .3)]
    def f(X, Y):
        n = fbm(xyz(X * 7, Y * 7, 1), 4, 121); Z = np.full(X.shape, -.012)
        for x, y, rx, ry, g in ILHAS: u, v = (X - x) * math.cos(g) + (Y - y) * math.sin(g), -(X - x) * math.sin(g) + (Y - y) * math.cos(g); q = np.hypot(u / rx, v / ry) + .32 * n; Z = np.maximum(Z, -.012 + .0225 * suave(q, 1.12, .82) + .004 * suave(q, .8, .2))
        orla = suave(np.hypot(X, Y) + .08 * n, .7, .8) * suave(Y - X * .75, -.2, .15); return np.maximum(Z, -.012 + .021 * orla)
    def cor(x, y, z, g, n1, n2, C, k): return misto(C, 0xcbb98d, .8 * suave(z - ch0(x, y), .0068, .0035))
    T = lambda x, y: 2.5 * c.terreno(x, y); ch0 = lambda x, y: T(x, y); ch = Chao(c, a, f, .9, n=190, cor=cor, verde=(0x6b7438, 0x9d9a55), orla=(.88, 1.), borda=.004); ch.espelho(a, .0032, .8, 70, 0x5b8088); w = lambda x, y: float(T(x, y)) + .0032
    ch.plantar(a, 5200, ('junco',), (.009, .018), lambda x, y: 1. if ch.z(x, y) - w(x, y) < .0075 else .12, (0x9a9450, 0x7f8a45, 0xb0a262)); ch.plantar(a, 500, ('arbusto', 'salgueiro'), (.006, .016), lambda x, y: .4, 0x7d8a48)
    H = [(-.26, .04, .3, .04), (-.2, .06, .1, .05), (-.13, .03, -.4, .038), (-.2, -.03, .9, .036), (-.29, -.03, 1.4, .034), (-.36, -.2, .7, .042), (-.4, -.26, 1.8, .034), (-.32, -.27, -.3, .034), (.0, .21, -.2, .038), (.07, .2, -.5, .044), (.15, .17, .3, .036), (.33, .1, -.5, .036), (.27, -.12, -.4, .034), (-.44, .24, .2, .04), (-.36, .2, -.6, .036), (-.12, .45, .1, .04), (.0, .46, -.3, .036), (.05, -.42, .4, .032)]
    for x, y, g, t in H:
        z = ch.z(x, y)
        if vivo: a.casa(x, y, z, t, t * .66, t * .36, g, 0x8a7355, 0xa08c5a, 'madeira', 'palha', estilo='reta', chamine=False, alt=.95, soco=0x7a7466, enxaimel=0x5a452e, luz='luz')
        elif a.r() < .7: a.casa_ruina(x, y, z, t, t * .66, t * .3, g, 0x3a332c); [a.tubo('madeira', 0x1f1a17, [(x + a.r(-.5, .5) * t, y + a.r(-.4, .4) * t, z), (x + a.r(-.5, .5) * t, y + a.r(-.4, .4) * t, z + t * a.r(.4, .9))], .0016, 4, .0008) for _ in range(4)]
        if not vivo and a.r() < .5: a.chama(x, y, z, a.r(.008, .016)); fumaca(a, x, y, z + .006, .22, .009, 0x35312e, (.3, .3), 8)
    pas = [((-.13, .02), (.0, .2)), ((-.2, -.04), (-.33, -.18)), ((.16, .17), (.28, .11)), ((-.1, .0), (.05, -.05)), ((.3, .06), (.28, -.09)), ((-.28, .08), (-.37, .18)), ((-.08, .2), (-.12, .4))]
    for k, (p, q) in enumerate(pas):   # passarelas sobre estacas
        p, q = np.array(p), np.array(q); L = np.linalg.norm(q - p); g = math.atan2(*(q - p)[::-1]); n = int(L / .016)
        for i in range(n):
            if not vivo and (i * 7 + k) % 5 < 2: continue
            m = p + (q - p) * (i + .5) / n; z = w(*m) + .0065; a.caixa('madeira', a.tom(0x86704f if vivo else 0x3a322a, .15), *m, z, L / n * .94, .011, .0016, g, bisel=0); [a.tubo('madeira', 0x4c3d2b, [(m[0] - math.sin(g) * s * .005, m[1] + math.cos(g) * s * .005, z - .012), (m[0] - math.sin(g) * s * .005, m[1] + math.cos(g) * s * .005, z + .003)], .0012, 4) for s in (-1, 1)]
    if vivo:
        for x, y, g, l in ((.06, -.075, -.9, .11), (-.04, -.12, -1.1, .075), (.12, .06, -.6, .07), (-.22, -.13, .5, .06), (.2, -.32, -1.0, .075), (.62, -.55, -.8, .09)): a.navio(x, y, w(x, y), g, l, 'elfico', 0xfbfaf2, 0xf2efe6, friso=0xc9d3d8)
        pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((-.17, .03), (-.16, .025), (.03, .19), (-.34, -.23), (.1, .19), (-.22, .02), (.29, -.11))], .007)
    else:
        with a.em(.05, -.07, w(.05, -.07) - .004, -.9): a.navio(0, 0, 0, 0, .08, 'elfico', 0x5a544c, 0x4a4036, velas=False)
    return a


# ------------------------------------------------------------------ Montanhas Azuis e Cuiviénen
def ered_luin(c):
    a = c.atelie(15); rio = [(-2.6, .12), (-2.0, -.1), (-1.5, .1), (-1.05, -.06), (-.6, .1), (-.2, -.14), (.25, .02), (.7, -.16), (1.2, .04), (1.75, -.12), (2.5, .1)]; est = curva([(2.4, -.42), (1.5, -.36), (.9, -.3), (.4, -.34), (-.2, .28), (-.8, .34), (-1.5, .3), (-2.2, .36)], .03)
    def f(X, Y): n = fbm(xyz(X * 1.15, Y * 1.15, 1), 5, 131, crista=True) - .85; m = fbm(xyz(X * .7, Y * .7, 5), 3, 132); v = np.abs(Y + .16 * np.sin(X * 1.3)); oe = suave(X, 1.7, -1.4); return .035 + .02 * m + oe * (1.02 + .3 * m + .62 * n) * suave(v + .2 * n, .42 - .1 * oe, 1.75) + .05 * n * suave(v, .4, .8)
    def cor(x, y, z, g, n1, n2, C, k): az = misto(0x6b7f96, 0x3f5069, np.clip(.45 + .5 * n1 + .3 * n2, 0, 1)); C = misto(C, az, np.maximum(k, suave(z + .12 * n1, .42, .72))); C = misto(C, 0xf0f5fa, suave(z + .14 * n1 + .05 * n2, .88, 1.08) * suave(g, 2.2, 1.2)); return misto(C, 0xb09b70, .7 * suave(_segmentos(est, x, y)[0], .018, .01) * suave(z, .25, .15))
    ch = Chao(c, a, f, 2.9, n=230, rios=[(rio, .034, .012)], cor=cor, lim=(.75, 1.3), verde=(0x54792f, 0x8fae50), orla=(.74, 1.), denso=.42); r = ch.dist[0]; vis = visada(c, .1, .3)
    ch.plantar(a, 5200, ('pinheiro', 'abeto', 'pinheiro', 'faia'), (.05, .085), lambda x, y: (1. if .12 < ch.z(x, y) < .62 else .28 if fbm(xyz(x * 2.2, y * 2.2, 3), 2, 133) > .15 else .02) * (r(x, y) > .07) * vis(x, y), (0x33502f, 0x3f5f38, 0x2f4a38)); ch.plantar(a, 900, ('carvalho', 'betula', 'salgueiro'), (.04, .06), lambda x, y: .35 if r(x, y) < .2 and vis(x, y) else 0)
    seixos(a, ch, 220, (.012, .035), 0x8a929a, lambda x, y: float(suave(r(x, y), .09, .04)) + .1); x = .15; y = float(np.interp(x, ch.rios[0][0][:, 0], ch.rios[0][0][:, 1])); z = float(np.interp(x, ch.rios[0][0][:, 0], ch.rios[0][0][:, 2])); a.ponte(x, y - .085, x, y + .085, z + .022, .03, 3, .04, 0x9a9da0, 'rustica', arqueada=.014)   # a ponte da estrada dos anãos
    for i, (x, y, z, rx, ry) in enumerate(((-1.6, 0, .16, .8, .35), (-1.4, 1.2, .55, .8, .3), (-1.4, -1.3, .55, .8, .3), (-2.1, .1, .5, .5, .6))): nevoa(a, x, y, z, rx, ry, .2, (.78, .86, .95), 4, .12, i)
    return a


def cuivienen(c):
    a = c.atelie(16)
    def f(X, Y):   # a enseada, aberta para o oeste; altitudes em km sem exagero, a partir da margem
        n = fbm(xyz(X * 1.8, Y * 1.8, 1), 5, 141, crista=True) - .88; m = fbm(xyz(X * 1.3, Y * 1.3, 5), 3, 142); d = np.hypot((X + .42) / 1.12, Y) + .07 * m; boca = suave(X, -1.62, -1.1); anel = suave(d, .62, .78); colina = (.15 + .05 * m + .07 * n) * suave(d, .74, 1.3) * suave(np.hypot(X + .1, Y), 1.75, 1.2); return -.008 + anel * boca * (.012 + colina)
    def cor(x, y, z, g, n1, n2, C, k): return misto(C, 0x6d675a, .8 * suave(z, .016, .003) * suave(np.hypot(x + .42, y), 1.0, .8))
    ch = Chao(c, a, lambda X, Y: np.where(np.hypot((X + .42) / 1.12, Y) < .58, -.022, np.maximum(f(X, Y), np.where(X > .35, c.terreno(X, Y) + .004 + np.maximum(0, f(X, Y) - .004), -1))), 1.75, n=220, estica=True, solto=True, verde=(0x26361f, 0x46542f), pedra=(0x55575a, 0x2e3034), cor=cor, orla=(.84, 1.), denso=.42)
    q = np.arange(60) * TAU / 60
    with a.grupo('Base'): a.add('agua', np.r_[[[-.42, 0, .0015]], np.c_[-.42 + 1.0 * np.cos(q), .9 * np.sin(q), np.full(60, .0015)]], np.c_[np.zeros(60, int), np.arange(60) + 1, (np.arange(60) + 1) % 60 + 1], 0x24404e, np.zeros((61, 2)))
    vis = visada(c, .08, .2); ch.plantar(a, 4200, ('pinheiro', 'abeto', 'pinheiro'), (.05, .09), lambda x, y: .9 * vis(x, y) * (ch.z(x, y) > .014) * (fbm(xyz(x * 2.4, y * 2.4, 3), 2, 143) > -.25), (0x1f3024, 0x27392a, 0x1a2a22)); ch.plantar(a, 700, ('junco', 'arbusto'), (.007, .014), lambda x, y: 1. if ch.z(x, y) < .01 else .1, 0x4a5a38)
    with a.grupo('Base'): seixos(a, ch, 200, (.008, .03), 0x5b5d60, lambda x, y: 1. if ch.z(x, y) < .012 and math.hypot(x + .42, y) < 1.05 else 0)
    with a.grupo('Pontos no relevo'): pass
    def quedas(k, P, w):   # as águas que descem das alturas do leste
        z = [2.5 * (ch.z(x, y) + .001) for x, y in P]
        with a.grupo(f'Água {k}', 'Pontos no relevo', mat4(0, 0, 0)): riacho(a, [(x, y, v) for (x, y), v in zip(P, np.minimum.accumulate(z))], w, k)
    quedas(1, [tuple(p) for p in curva([(1.0, .5), (.75, .42), (.55, .36), (.38, .25), (.24, .2)], .012)], .013); quedas(2, [tuple(p) for p in curva([(.95, -.62), (.7, -.52), (.5, -.44), (.3, -.36), (.14, -.32)], .012)], .011)
    # os primeiros elfos na praia, e as estrelas na água
    pr = [(x, y) for x, y in ((a.r(.1, .42), a.r(-.35, .35)) for _ in range(300)) if .003 < ch.z(x, y) < .014][:26]
    for i, (x, y) in enumerate(pr[:26]):
        with a.grupo(f'Quendi {i + 1}', 'Pontos no relevo', mat4(x, y, ch.z(x, y))): pessoas(a, [(0, 0, 0)], .012, ((0xc9d2d8, 0x8fa6b8, 0xa9b89a)[i % 3],), .4)
    with a.grupo('Estrelas na água', 'Pontos no relevo', mat4(0, 0, .0018)):
        for _ in range(150):
            q, r = a.r(0, TAU), .62 * math.sqrt(a.r()); a.torno('luzfria', (.85, .93, 1), [(a.r(.0008, .0022), 0), (0, .0006)], 4, -.42 + r * math.cos(q) * 1.1, r * math.sin(q), .001, tampa=False)
    with a.grupo('Névoa', 'Pontos no relevo', mat4(-.5, 0, .004)): nevoa(a, 0, 0, .02, .8, .6, .14, (.5, .6, .72), 3, .05)
    return a
