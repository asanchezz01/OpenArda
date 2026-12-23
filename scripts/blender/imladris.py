"""Imladris: a Última Casa Amiga num promontório sobre o Bruinen, no fundo de um vale fechado por penhascos e cascatas.
O Hobbit, cap. 3, e O Senhor dos Anéis, Livro II, cap. 1: o vale escondido, a descida em curvas, a ponte estreita sem parapeito,
os alpendres, o voltado para leste, os jardins em patamares e o som da água. A planta da casa é interpretação."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU, _triangular
from comum import *
from cidades import fonte, lampiao
from escultura import normais, concavidade

PI = math.pi
MURO, CLARO, TELHA, LENHO, OURO = 0xe6dabc, 0xf4ecd6, 0x7b9189, 0xa98656, 0xd9b35a
# Eixo do Bruinen em volta da casa, tal como o aplicativo o desenha (src/terrain/cursos.ts), e meia largura média.
RIO = np.array([(1.45, -.024), (1.292, -.021), (1.152, -.036), (1.012, -.094), (.878, -.16), (.75, -.2), (.627, -.191), (.505, -.158), (.4, -.14), (.295, -.17), (.2, -.215), (.128, -.243), (.055, -.268), (-.03, -.289), (-.12, -.3), (-.228, -.284), (-.34, -.28), (-.473, -.35), (-.62, -.42), (-.741, -.418), (-.87, -.407), (-.989, -.429), (-1.085, -.475), (-1.195, -.524), (-1.4, -.6)]); MEIA = .041
ALTO = .036   # o promontório
# Riachos: (x, y, z da água); onde o z despenca em pouco espaço há uma cascata.
RIACHOS = [
    ([(.36, .62, .222), (.32, .5, .214), (.292, .405, .208), (.286, .386, .204), (.28, .372, .064), (.268, .33, .06), (.25, .27, .056), (.238, .2, .05), (.222, .11, .042), (.206, .03, .036), (.205, -.05, .033), (.212, -.118, .031), (.214, -.132, .029), (.217, -.146, -.001), (.22, -.17, -.004)], .0085),
    ([(-.3, .66, .226), (-.25, .52, .215), (-.215, .418, .2), (-.211, .402, .195), (-.206, .39, .136), (-.2, .374, .133), (-.197, .364, .13), (-.193, .352, .07), (-.2, .3, .064), (-.232, .2, .052), (-.262, .1, .041), (-.274, .0, .034), (-.28, -.1, .03), (-.281, -.176, .027), (-.282, -.19, .024), (-.284, -.204, -.001), (-.286, -.226, -.004)], .0075),
    ([(.1, .6, .22), (.085, .48, .214), (.078, .418, .21), (.077, .404, .206), (.076, .39, .074), (.09, .355, .07), (.15, .335, .066), (.21, .33, .062), (.262, .325, .06)], .006)]
# Caminhos: a descida do sul até a ponte, a subida até a casa, a trilha do oeste e a do Passo Alto; z None acompanha o relevo do atlas.
CAMINHOS = [
    ([(.06, -1.12, None), (.02, -.86, .07), (.03, -.7, .098), (-.05, -.6, .094), (.07, -.545, .078), (-.05, -.49, .06), (.075, -.44, .042), (.0, -.39, .026), (.044, -.345, .013), (.0485, -.322, .012)], .010),
    ([(.064, -.215, .012), (.092, -.196, .017), (.12, -.172, .024), (.07, -.15, .031), (.015, -.135, .035), (.0, -.108, .036)], .010),
    ([(-.15, -.075, .036), (-.215, -.075, .036), (-.262, -.072, .036), (-.297, -.074, .036), (-.4, -.1, .032), (-.58, -.14, .03), (-.8, -.13, .024), (-1.02, -.125, None), (-1.26, -.144, None)], .010),
    ([(.12, .15, .042), (.17, .19, .05), (.216, .206, .057), (.262, .204, .058), (.36, .17, .07), (.48, .16, .092), (.6, .24, .126), (.76, .36, .13), (.93, .475, None), (1.2, .62, None)], .010)]


def _segmentos(P, X, Y):
    """Distância à polilinha, posição ao longo dela (em pontos) e lado (> 0 à direita do sentido)."""
    D = np.full(X.shape, 9.); U = np.zeros(X.shape); L = np.zeros(X.shape)
    for i, (a, b) in enumerate(zip(P, P[1:])):
        v = b[:2] - a[:2]; t = np.clip(((X - a[0]) * v[0] + (Y - a[1]) * v[1]) / (v @ v), 0, 1); dx, dy = X - a[0] - t * v[0], Y - a[1] - t * v[1]; d = np.hypot(dx, dy); m = d < D; D = np.where(m, d, D); U = np.where(m, i + t, U); L = np.where(m, np.sign(v[1] * dx - v[0] * dy), L)
    return D, U, L


class Vale:
    """O chão do vale. Fora da borda, o relevo do atlas, com o exagero padrão."""
    def __init__(s, c):
        s.c = c; T = lambda x, y: float(2.5 * c.terreno(x, y)) + .0045; s.cam = [(np.array([(x, y, T(x, y) if z is None else z) for x, y, z in P]), w) for P, w in CAMINHOS]; s.ria = [(np.array(P, float), w) for P, w in RIACHOS]

    def bruto(s, X, Y):
        d, _, l = _segmentos(RIO, X, Y); d = np.where(l >= 0, d, -d)   # o rio corre para oeste: o norte fica à direita
        n1, n2, n3 = fbm(xyz(X * 5, Y * 5, 1), 4, 31), fbm(xyz(X * 17, Y * 17, 3), 4, 37, crista=True) - .95, fbm(xyz(X * 2.2, Y * 2.2, 5), 3, 41)
        # norte: barranco, promontório que sobe de leve, anfiteatro de penhascos e charneca
        an = np.arctan2(Y + .05, X - .03); oeste = suave(np.abs(np.abs(an) - PI + .05), .62, .2) * (X < 0); leste = suave(np.abs(an - .38), .5, .14) * (X > 0)
        barr = suave(d + .012 * n2 + .01 * n1, MEIA + .004, MEIA + .034 + .03 * suave(np.abs(X + .02), .3, .5)); pl = ALTO + .045 * suave(Y + .02 * n1, .15, .36) - .012 * suave(X, -.35, -.7); q = np.hypot((X - .03) / .52, (Y + .06) / .44) + .055 * n1 + .035 * n2
        topo = .205 + .035 * n3 + .02 * n1; paredao = .64 * suave(q, .985, 1.03) + .36 * suave(q - .03 * n2 - .015 * n1, 1.08, 1.15); talus = .02 * suave(q, .8, 1.) * (1 + n2); N = -.012 + (pl + .012 + talus) * barr + (topo - pl) * paredao * (1 - .86 * oeste) * (1 - .35 * leste)
        # sul: margem baixa junto à ponte, depois a encosta em degraus
        e = -d - MEIA; S = -.012 + .018 * suave(e + .006 * n2, .0, .02) + (.052 + .02 * n1) * suave(e + .02 * n1 + .016 * n2, .03, .085) + (.05 + .03 * n3) * suave(e + .03 * n1 + .02 * n2, .16, .27); S = np.where(e > 0, S, -.012)
        Z = np.where(d > 0, N, S); g = Z * 34 + .8 * n1; b = g - np.floor(g); inc = suave(np.abs(paredao - .5), .5, .2) + suave(np.abs(barr - .5), .5, .25) * (d > 0); return Z + .011 * (suave(b, .1, .5) - b) * np.clip(inc, 0, 1) + .0035 * n2 * np.clip(inc, 0, 1)

    def __call__(s, X, Y):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float)); Z = s.bruto(X, Y)
        # patamares nivelados sob a casa
        for x, y, rx, ry, z in ((0, .035, .19, .125, ALTO), (.1, -.115, .05, .045, ALTO), (0, -.095, .14, .05, ALTO - .001)): w = 1 - suave(np.hypot((X - x) / rx, (Y - y) / ry), .92, 1.18); Z = Z * (1 - w) + z * w
        T = 2.5 * s.c.terreno(X, Y) + .0025; r = np.hypot(X / 1.3, Y / 1.14); w = suave(r + .05 * fbm(xyz(X * 3, Y * 3, 8), 2, 51), .62, .97); Z = np.maximum(Z * (1 - w) + T * w, np.where(r > .9, T, -1)) - .02 * suave(r, .985, 1.02)
        for P, l in s.cam: d, u, _ = _segmentos(P, X, Y); z = np.interp(u, np.arange(len(P)), P[:, 2]); w = 1 - suave(d, l * .75, l * 3.6); Z = Z * (1 - w) + z * w
        for P, l in s.ria: d, u, _ = _segmentos(P, X, Y); z = np.interp(u, np.arange(len(P)), P[:, 2]); w = 1 - suave(d, l * .8, l * 2.4); Z = Z * (1 - w) + np.minimum(Z, z - .004) * w
        d, _, _ = _segmentos(RIO, X, Y); return np.where(d < MEIA - .004, np.minimum(Z, -.012), Z)

    def z(s, x, y): return float(s(np.array(float(x)), np.array(float(y))))


def terreno(a, f):
    """Malha mais fina no centro do que na borda."""
    nx, ny = 290, 262; w = lambda n, R: (lambda t: R * (.55 * t + .45 * t ** 3))(np.linspace(-1, 1, n + 1)); X, Y = np.meshgrid(w(nx, 1.32), w(ny, 1.16)); Z = f(X, Y); V = np.stack([X, Y, Z], -1).reshape(-1, 3); i, j = (g.ravel() for g in np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')); m = nx + 1; F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]
    d, _, _ = _segmentos(RIO, X.ravel(), Y.ravel()); fora = (np.hypot(V[:, 0] / 1.3, V[:, 1] / 1.14) > 1.01) | (d < MEIA - .012); F = F[~fora[F].all(1)]; N = normais(V, F)
    # bancadas e colunas nas paredes: empurra as faces íngremes para fora e para dentro
    ing = suave(N[:, 2], .8, .45); g = V[:, 2] * 46 + 1.1 * fbm(V * [6, 6, 3], 3, 65); b = g - np.floor(g); col = fbm(V * [20, 20, 4], 3, 66, crista=True) - .95; hor = N[:, :2] / np.maximum(np.linalg.norm(N[:, :2], axis=1, keepdims=True), 1e-9); V[:, :2] += hor * (ing * (.011 * (suave(b, 0, .2) - b) + .009 * col))[:, None]; N = normais(V, F); q = concavidade(V, F, .006, 3)
    n1, n2 = fbm(V * 9, 3, 61), fbm(V * [34, 34, 6], 3, 62); cam = .5 + .5 * np.sin(V[:, 2] * 330 + 5 * n1); R = misto(0x8f897b, 0x5d5951, np.clip(.4 + .35 * n1 + .25 * cam, 0, 1)); R = misto(R, 0xb0a184, .45 * suave(n1 - .4 * n2, .3, .8)); R = misto(R, 0x3b3a34, .55 * suave(n2, .1, .8) + .4 * suave(q, .05, .5)); R = misto(R, 0x5b6a36, .5 * suave(fbm(V * 22, 2, 63), .1, .7))
    baixo = suave(V[:, 2], .16, .1); G = misto(0x5f6a34, 0x7d7a45, np.clip(.5 + n1, 0, 1)) * (1 - baixo[:, None]) + misto(0x3c5a24, 0x5d7634, np.clip(.5 + .7 * n1 + .3 * n2, 0, 1)) * baixo[:, None]; G = misto(G, 0x6d5f3f, .4 * suave(fbm(V * 28, 3, 64), .3, .9)); k = suave(N[:, 2], .86, .68); C = G * (1 - k[:, None]) + R * k[:, None]; C = misto(C, 0x3d4438, .7 * suave(V[:, 2], .006, -.002))
    rel = N[F].mean(1)[:, 2] > .77; a.add('relva', V, F[rel], C, organico=True); a.add('rocha', V, F[~rel], C, organico=True); return X, Y, Z, N.reshape(ny + 1, nx + 1, 3)


# ------------------------------------------------------------------ água
def _fita(P, passo=.004):
    """Reamostra (x, y, z) por comprimento, suavizando a planta."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], max(8, int(L[-1] / passo))); Q = np.stack([np.interp(t, L, P[:, i]) for i in range(3)], 1)
    for _ in range(3): Q[1:-1, :2] = (Q[:-2, :2] + 2 * Q[1:-1, :2] + Q[2:, :2]) / 4
    return Q


def riacho(a, P, larg, sem):
    Q = _fita(P); d = np.gradient(Q[:, :2], axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    for _ in range(6): d[1:-1] = (d[:-2] + d[1:-1] + d[2:]) / 3
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); lado = np.c_[-d[:, 1], d[:, 0]]; dz = np.abs(np.gradient(Q[:, 2])) / np.maximum(np.linalg.norm(np.gradient(Q, axis=0), axis=1), 1e-9); cai = dz > .72
    # trechos calmos
    n = 5; t = np.linspace(-1, 1, n); k = len(Q); W = larg * (1 + .18 * np.sin(np.arange(k) * .21 + sem)); V = Q[:, None] + np.stack([lado[:, None, 0] * t * W[:, None], lado[:, None, 1] * t * W[:, None], -.0012 * np.abs(np.broadcast_to(t, (k, n))) ** 2], -1); i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n - 1), indexing='ij')); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]; F = F[~(cai[i] & cai[i + 1])]; N = normais(V.reshape(-1, 3), F)
    if len(F) and N[:, 2].sum() < 0: F = F[:, ::-1]
    esp = suave(dz, .1, .5); C = misto(0x4f8f95, 0xbfdfe0, np.repeat(esp, n)); a.add('agua', V.reshape(-1, 3), F, C)
    # cascatas: véu opaco em fios, franjas translúcidas por fora e névoa no pé
    ini = np.flatnonzero(cai & ~np.r_[False, cai[:-1]]); fim = np.flatnonzero(cai & ~np.r_[cai[1:], False])
    for b, e in zip(ini, fim):
        A, B = Q[max(b - 1, 0)], Q[min(e + 1, k - 1)]; h = A[2] - B[2]
        if h < .012: continue
        s, u = lado[b], d[b]; m = max(16, int(h / .0035)); v = np.linspace(0, 1, m + 1); n = 25; t = np.linspace(-1, 1, n); vv, tt = np.meshgrid(v, t, indexing='ij'); fora = .006 + .012 * np.sqrt(vv) * min(1, h / .1)
        for cam, (mat, lg, ab) in enumerate((('polido', .8, 0.), ('veu', 1.25, .004))):
            fio = fbm(xyz(tt * 7, vv * h * 14, sem + cam), 3, 71 + cam); w = larg * lg * (1 + .35 * vv); off = fora + ab + .0035 * fio; cen = A[None, None] + (B - A) * np.stack([vv, vv, vv], -1); V = cen + np.stack([s[0] * tt * w + u[0] * off, s[1] * tt * w + u[1] * off, 0 * tt], -1); i, j = (g.ravel() for g in np.meshgrid(np.arange(m), np.arange(n - 1), indexing='ij')); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]
            C = misto(0xa9cbd1, 0xffffff, suave(fio + .25 * vv, -.45, .3)).reshape(-1, 3); a.add(mat, V.reshape(-1, 3), F if (np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0]) @ [u[0], u[1], 0]) > 0 else F[:, ::-1], C if mat == 'polido' else np.c_[C * .92, (.55 * suave(fio, -.1, .5) * suave(np.abs(tt), 1., .55)).ravel()], organico=True)
        for r, zz, al in ((1.7, .003, .2), (2.5, .0015, .1)):
            q = np.arange(24) * TAU / 24; jj = np.arange(24); kk = (jj + 1) % 24; cx, cy = B[0] + u[0] * .012, B[1] + u[1] * .012; V = np.r_[[[cx, cy, B[2] + zz + larg * .5]], np.c_[cx + larg * r * np.cos(q), cy + larg * r * np.sin(q), np.full(24, B[2] + zz)]]; a.add('veu', V, np.c_[0 * jj, jj + 1, kk + 1], np.r_[[[.9, .95, .96, al * 2.4]], np.tile([.9, .95, .96, 0.], (24, 1))], np.zeros((25, 2)))
        a.torno('agua', 0x8fbcc2, [(larg * 2.1, 0), (0, .0004)], 24, B[0] + u[0] * .012, B[1] + u[1] * .012, max(B[2], .0008) + .0006, tampa=False)
        a.rochas([(B[0] + u[0] * .012 + math.cos(q) * larg * a.r(1.5, 2.3), B[1] + u[1] * .012 + math.sin(q) * larg * a.r(1.5, 2.3), B[2] - .003, a.r(.0035, .008)) for q in a.rng.uniform(0, TAU, 9)] + [(A[0] + sg * s[0] * larg * 1.5, A[1] + sg * s[1] * larg * 1.5, A[2] - .004, a.r(.006, .01)) for sg in (-1, 1)], 0x6d6a60)


# ------------------------------------------------------------------ arquitetura
def telhado(a, x, y, z, w, d, h, ang=0., cor=TELHA, beiral=.2, sobe=.3, empena=True, muro=MURO, vitral=True, luz=True):
    """Duas águas côncavas, cumeeira que se ergue nas pontas, beirais longos, tábuas de empena e florões."""
    m, k = 14, 8; s = np.linspace(-1, 1, m + 1); t = np.linspace(0, 1, k + 1); W = w / 2 * (1 + beiral * .55 * d / w + .02) ; D = d / 2 * (1 + beiral); hr = h * (1 + sobe * np.abs(s) ** 3); ze = -h * .17 + h * .07 * np.abs(s) ** 3
    perf = lambda t: (1 - t) ** 1.42 + .035 * suave(t, .8, 1.) ; S, U = np.meshgrid(s, t, indexing='ij'); H = ze[:, None] + (hr - ze)[:, None] * perf(U); e = max(h * .045, .0004); i, j = (g.ravel() for g in np.meshgrid(np.arange(m), np.arange(k), indexing='ij')); n = k + 1
    with a.em(x, y, z, ang):
        for sg in (1, -1):
            X = S * W * (1 + .035 * U); V = np.stack([X, sg * U * D, H], -1).reshape(-1, 3); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]; F = F if sg > 0 else F[:, ::-1]; N = normais(V, F); a.add('telha', V, F, np.clip(lin(cor) * (1 + .1 * fbm(xyz(X * 60, U * 5, sg), 2, 81)).reshape(-1, 1), 0, 1), N=N); a.add('madeira', V - [0, 0, e], F[:, ::-1], np.clip(lin(LENHO) * .62, 0, 1), N=-N)
            q = np.arange(m); b = q * n + k; o = len(V); VV = np.r_[V, V - [0, 0, e]]; f = np.c_[b, b + n, b + n + o, b + o]; a.add('madeira', VV, f if sg > 0 else f[:, ::-1], LENHO)
            for p in (0, m): L = V.reshape(m + 1, n, 3)[p]; a.tubo('madeira', LENHO, L - [0, 0, e * .5], e * .95, 5)
        a.tubo('madeira', np.clip(lin(cor) * .7, 0, 1), np.c_[s * W, 0 * s, hr + ze * 0 + e * .3], e * .8, 6)
        for p in (-1, 1): a.tubo('metal', OURO, [(p * W, 0, hr[0]), (p * W * 1.0 + p * h * .05, 0, hr[0] + h * .16), (p * W + p * h * .16, 0, hr[0] + h * .3)], e * .7, 5, e * .15)
        if empena:
            tt = np.linspace(0, 1, 9) / (1 + beiral); zz = np.interp(1 - .0, s, ze) * 0 + (-h * .17) + (h * 1.0 + h * .17) * perf(tt) - e; yy = tt * D
            for p in (-1, 1): G = np.r_[np.c_[-yy[::-1], zz[::-1]], np.c_[yy[1:], zz[1:]]]; G = np.r_[[(-d / 2, 0)], G[(G[:, 1] > 0)], [(d / 2, 0)]]; tri = _triangular(G); V = np.c_[np.full(len(G), p * w / 2 * 1.0), G]; nn = np.cross(V[tri[0, 1]] - V[tri[0, 0]], V[tri[0, 2]] - V[tri[0, 0]])[0]; a.add('cantaria', V, tri if nn * p > 0 else tri[:, ::-1], muro)
            if vitral: [janelao(a, p * w / 2, 0, h * .04, d * .34, h * .56, p * PI / 2, luz) for p in (-1, 1)]


def _vitral(luz):
    def f(a):
        k = 7; ar = lambda w, h, im: np.array([(-w / 2, 0)] + [(-w / 2 * math.cos(q) ** .85, im + (h - im) * math.sin(q)) for q in np.linspace(0, PI / 2, k)] + [(w / 2 * math.cos(q) ** .85, im + (h - im) * math.sin(q)) for q in np.linspace(PI / 2, 0, k)[1:]] + [(w / 2, 0)]); P = ar(.8, .94, .56); f3 = lambda Q, y: np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]]
        a.add('luz' if luz else 'vao', f3(P, -.02), _triangular(P), 0xffd79a if luz else 0x2b3a40); a.tubo('cantaria', CLARO, f3(ar(.9, 1., .58), -.05), .06, 5)
        for x in (-.2, .2): a.tubo('cantaria', CLARO, f3(np.array([(x - .2, .5), (x - .17, .62), (x, .76), (x + .17, .62), (x + .2, .5)]), -.05), .022, 4)
        a.caixa('cantaria', CLARO, 0, -.05, 0, .045, .06, .62, bisel=0); [a.caixa('cantaria', CLARO, x, -.05, 0, .028, .05, .52, bisel=0) for x in (-.2, .2)]; a.caixa('cantaria', CLARO, 0, -.09, -.05, 1.08, .2, .05, bisel=0)
    return f


def janelao(a, x, y, z, w, h, ang, luz=False):
    """Janela em ogiva com montantes e arcos entrelaçados, voltada para −Y antes de girar."""
    a.carimbar(('vitral', bool(luz)), _vitral(luz), [mat4(x, y, z, ang, w, w, h)])


def corpo(a, w, d, h, andares=2, vao=.0125, cor=MURO, acesas=.45, contra=True):
    """Volume de pedra clara: soco, cornijas finas, pilastras com pináculos e janelões entre elas. Local: centro em (0, 0, 0)."""
    a.caixa('cantaria', np.clip(lin(cor) * .8, 0, 1), 0, 0, -.004, w * 1.03 + .0015, d + .0025, .0062); a.caixa('cantaria', cor, 0, 0, 0, w, d, h, bisel=.0003); an = h / andares
    for k in range(1, andares + 1): a.caixa('cantaria', CLARO, 0, 0, an * k - .001, w + .0014, d + .0014, .001, bisel=0)
    for L, D, r in ((w, d, 0), (w, d, PI), (d, w, PI / 2), (d, w, -PI / 2)):
        n = max(1, round(L / vao)); p = L / n
        with a.em(ang=r):
            for k in range(andares):
                for i in range(n): janelao(a, -L / 2 + p * (i + .5), -D / 2, an * k + an * .16, p * .52, an * .7, 0, a.r() < acesas)
            if contra:
                for i in range(n + 1): X = -L / 2 + p * i; a.caixa('cantaria', CLARO, X, -D / 2 - .0006, 0, .0015, .0016, h * .97, bisel=0, afina=.8); a.torno('cantaria', CLARO, [(.0009, 0), (.0004, .0018), (0, .0042)], 4, X, -D / 2 - .0006, h * .97, facetado=True, tampa=False)


def galeria(a, w, d, h, andares=1, vao=.0095, cor=CLARO):
    """Alpendre aberto dos dois lados: arcadas em ogiva, piso, balaústres e teto de madeira."""
    n = max(2, round(w / vao)); an = h / andares; a.caixa('cantaria', np.clip(lin(cor) * .82, 0, 1), 0, 0, -.005, w + .002, d + .002, .0056)
    for k in range(andares):
        z = an * k; a.caixa('calcamento', 0xd9ceb2, 0, 0, z, w, d, .0008, bisel=0)
        for sg in (-1, 1):
            a.parede_arcos('cantaria', cor, -w / 2 if sg < 0 else w / 2, sg * d / 2, w / 2 if sg < 0 else -w / 2, sg * d / 2, z, an, .0013, n, vao=.84, alto=.9, ogiva=True)
            for i in range(n + 1): a.torno('cantaria', cor, [(.0011, 0), (.0008, .0008), (.0007, an * .5), (.0012, an * .55)], 7, -w / 2 + w * i / n, sg * (d / 2 + .0002), z, tampa=False)
            if k: balaustrada(a, [(-w / 2, sg * d / 2), (w / 2, sg * d / 2)], z, .0026, cor)
        for sg in (-1, 1): a.parede_arcos('cantaria', cor, sg * w / 2, -d / 2 * sg, sg * w / 2, d / 2 * sg, z, an, .0013, max(1, round(d / vao / 1.3)), vao=.8, alto=.9, ogiva=True)
    a.caixa('madeira', LENHO, 0, 0, h - .0006, w + .0016, d + .0016, .0012, bisel=0)


def balaustrada(a, pts, z, h=.0032, cor=CLARO, passo=.0024):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); q = math.atan2(y1 - y0, x1 - x0); n = max(1, int(L / passo)); a.caixa('cantaria', cor, (x0 + x1) / 2, (y0 + y1) / 2, z + h * .86, L + h * .2, h * .34, h * .16, q, bisel=0)
        a.carimbar(('balaustre', str(cor)), lambda m: m.torno('cantaria', cor, [(.13, 0), (.2, .25), (.09, .6), (.15, .88)], 5, tampa=False), [mat4(x0 + (x1 - x0) * (i + .5) / n, y0 + (y1 - y0) * (i + .5) / n, z, q, h) for i in range(n)]); a.caixa('cantaria', cor, x0, y0, z, h * .5, h * .5, h * 1.25, q, bisel=0)


def torre(a, x, y, z, r, h, luz=True, agulha=3.1):
    """Torre esguia: fuste com faixa em espiral, janelas que a acompanham, belvedere aberto e telhado em agulha."""
    a.torno('cantaria', MURO, [(r * 1.22, -.006), (r * 1.16, h * .03), (r * 1.0, h * .09), (r * .88, h * .9), (r * 1.12, h * .965), (r * 1.18, h)], 28, x, y, z, liso=False)
    vol = 2.4; q = np.linspace(0, vol * TAU, 70); R = r * (1.01 - .13 * q / q[-1]); a.tubo('cantaria', CLARO, np.c_[x + R * np.cos(q), y + R * np.sin(q), z + h * (.08 + .8 * q / q[-1])], r * .07, 5)
    for i in range(int(vol * 5)): q = (i + .5) * TAU / 5; f = q / (vol * TAU); rr = r * (.995 - .13 * f); janelao(a, x + rr * math.cos(q), y + rr * math.sin(q), z + h * (.1 + .8 * f), r * .42, r * .95, q + PI / 2, luz and a.r() < .55)
    zb = z + h; n = 8; hb = r * 2.; a.torno('cantaria', CLARO, [(r * 1.18, 0), (r * 1.3, r * .1), (r * 1.3, r * .2)], 28, x, y, zb - r * .02); Rb = r * 1.0; balaustrada(a, [(x + r * 1.2 * math.cos(q), y + r * 1.2 * math.sin(q)) for q in np.linspace(0, TAU, 13)], zb + r * .18, r * .34)
    for i in range(n): q0, q1 = (i - .5) * TAU / n, (i + .5) * TAU / n; a.parede_arcos('cantaria', CLARO, x + Rb * math.cos(q0), y + Rb * math.sin(q0), x + Rb * math.cos(q1), y + Rb * math.sin(q1), zb + r * .18, hb, r * .1, 1, vao=.76, alto=.9, ogiva=True)
    coruchel(a, x, y, zb + r * .18 + hb, r * 1.42, r * agulha); a.esfera('luz', (1, .8, .5), x, y, zb + r * 1., r * .22, n=8) if luz else None


def coruchel(a, x, y, z, r, h, n=24):
    """Telhado redondo em curva de sino, com nervuras douradas e florão."""
    t = np.linspace(0, 1, 12); pf = np.c_[r * ((1 - t) ** 1.75 * .97 + .03), h * t - h * .03 * np.sin(PI * np.minimum(t * 4, 1))]; a.torno('telha', TELHA, pf, n, x, y, z, liso=True); a.torno('madeira', LENHO, [(r * .8, -r * .02), (r * 1.01, -r * .05), (r * 1.01, r * .01)], n, x, y, z, tampa=False)
    for i in range(8): q = i * TAU / 8; a.tubo('madeira', np.clip(lin(TELHA) * .72, 0, 1), np.c_[x + pf[::2, 0] * math.cos(q) * 1.01, y + pf[::2, 0] * math.sin(q) * 1.01, z + pf[::2, 1] + r * .01], r * .022, 4)
    a.torno('metal', OURO, [(r * .05, 0), (r * .1, r * .08), (r * .03, r * .18), (r * .055, r * .26), (0, r * .75)], 7, x, y, z + h * .985)


def quiosque(a, x, y, z, r, h, n=8, luz=True, aberto=False):
    """Pavilhão de colunas finas em ogiva; aberto: só as nervuras da cúpula, como um caramanchão."""
    for i in range(2): a.torno('cantaria', CLARO, [(r * (1.22 - .1 * i), -.003 if i == 0 else .0008), (r * (1.22 - .1 * i), .0008 * (i + 1))], 32, x, y, z)
    for i in range(n): q0, q1 = (i - .5) * TAU / n, (i + .5) * TAU / n; a.parede_arcos('cantaria', CLARO, x + r * math.cos(q0), y + r * math.sin(q0), x + r * math.cos(q1), y + r * math.sin(q1), z + .0016, h, r * .05, 1, vao=.86, alto=.92, ogiva=True); a.torno('cantaria', CLARO, [(r * .075, 0), (r * .05, r * .06), (r * .045, h * .9)], 7, x + r * 1.01 * math.cos(q0), y + r * 1.01 * math.sin(q0), z + .0016, tampa=False)
    if not aberto: coruchel(a, x, y, z + h + .0016, r * 1.24, r * 1.35)
    else:
        for i in range(n * 2): q = i * TAU / n / 2; a.tubo('madeira', LENHO, [(x + r * 1.02 * c * math.cos(q), y + r * 1.02 * c * math.sin(q), z + h + .0016 + r * .95 * v) for c, v in ((1, 0), (.93, .3), (.72, .6), (.4, .84), (.0, 1.))], r * .022, 4)
        [a.tubo('madeira', LENHO, [(x + r * 1.02 * c * math.cos(q), y + r * 1.02 * c * math.sin(q), z + h + .0016 + r * .95 * v) for q in np.linspace(0, TAU, 33)], r * .018, 4) for c, v in ((.93, .3), (.72, .6), (.4, .84))]; a.torno('metal', OURO, [(r * .06, 0), (r * .09, r * .06), (0, r * .5)], 8, x, y, z + h + r * .96)
    if luz: lampiao(a, x, y, z, h * .5, 'luz')


def casa_alta(a, x, y, z, w, d, h, ang, andares=2, cor=MURO, sobe=.3, porao=.03, **k):
    with a.em(x, y, z, ang): a.caixa('rustica', 0x9c947f, 0, 0, -porao, w * 1.1, d * 1.16, porao + .0004, afina=.95); corpo(a, w, d, h, andares, cor=cor, **k); telhado(a, 0, 0, h, w, d, d * .92, muro=cor, sobe=sobe)


def trapeira(a, x, y, z, w, h, ang):
    with a.em(x, y, z, ang): a.caixa('cantaria', MURO, 0, 0, 0, w, w * 1.5, h, bisel=0); janelao(a, 0, -w * .75, h * .12, w * .62, h * .9, 0, True); telhado(a, 0, 0, h, w * 1.5, w, w * .95, PI / 2, vitral=False)


def terraco(a, pts, z0, z1, cor=MURO, arcos=True, guarda=True, vaos=()):
    """Patamar com muro de arrimo em arcos cegos, cornija e balaustrada. pts em sentido anti-horário; vaos: lados sem guarda."""
    P = np.asarray(pts, float); a.prisma('cantaria', cor, P, z0, z1, mat_topo='calcamento', cor_topo=0xd3c8ab, afina=1.)
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]; L = np.linalg.norm(q - p); r = math.atan2(*(q - p)[::-1])
        if L > .02 and arcos: n = max(1, round(L / .014)); nn = np.array([(q - p)[1], -(q - p)[0]]) / L * .0009; a.parede_arcos('cantaria', CLARO, *(p + nn), *(q + nn), z0, (z1 - z0) * .94, .0018, n, vao=.7, alto=.84)
        a.caixa('cantaria', CLARO, *((p + q) / 2), z1 - .0012, L + .002, .0032, .0013, r, bisel=0)
        if guarda and i not in vaos: balaustrada(a, [tuple(p), tuple(q)], z1, .003)


def casa_de_elrond(a, f):
    Z = ALTO + .0065; B = ALTO - .014
    # patamar principal, com bastião redondo ao sul, e a escada que desce ao jardim
    arco = [(.047 * math.sin(q), -.052 - .03 * math.cos(q)) for q in np.linspace(-PI / 2, PI / 2, 13)]; terraco(a, [(-.142, .125), (-.142, -.052)] + arco + [(.142, -.052), (.142, .125)], B, Z, vaos=(7, 8, 16))
    a.escada(0, -.103, ALTO - .001, 0, -.082, Z, .016, CLARO, n=12); fonte(a, 0, -.05, Z, .0085, CLARO); [fonte(a, s * .062, -.022, Z, .005, CLARO) for s in (-1, 1)]
    # salão principal e o transepto do Salão do Fogo, com a grande empena voltada para o vale
    with a.em(0, .05, Z): corpo(a, .132, .038, .036, 2, .0132); telhado(a, 0, 0, .036, .132, .038, .038, luz=True); [trapeira(a, x, sg * .0125, .049, .0075, .0068, 0 if sg < 0 else PI) for x in (-.049, -.033, .033, .049) for sg in (-1, 1)]
    with a.em(0, .044, Z, PI / 2):
        corpo(a, .088, .034, .04, 2, .0113, acesas=.7); telhado(a, 0, 0, .04, .088, .034, .046, sobe=.34); 
        with a.em(-.0442, 0, 0, -PI / 2): janelao(a, 0, -.0006, .006, .0205, .036, 0, True)
    a.torno('cantaria', MURO, [(.0098, 0), (.0098, .012), (.0112, .0135), (.0112, .015)], 8, 0, .05, Z + .073, facetado=True); quiosque(a, 0, .05, Z + .088, .0088, .015, luz=True)
    # pórtico de entrada
    with a.em(0, -.0085, Z): galeria(a, .03, .014, .013, 1, .0075); telhado(a, 0, 0, .013, .016, .032, .013, PI / 2 * 0, vitral=False)
    # ala oeste: galeria de dois andares até o pavilhão sobre o vale
    with a.em(-.103, .022, Z, PI / 2): galeria(a, .098, .024, .0255, 2, .0098); telhado(a, 0, 0, .0255, .098, .024, .024)
    quiosque(a, -.103, -.038, Z, .0135, .017); casa_alta(a, -.108, .092, Z, .046, .032, .029, .0, 2, porao=.02)
    # ala leste: o alpendre onde Frodo encontra Bilbo, aberto para o nascente
    with a.em(.106, .012, Z, PI / 2): galeria(a, .078, .022, .0155, 1, .0095); telhado(a, 0, 0, .0155, .078, .022, .021)
    casa_alta(a, .104, .078, Z, .05, .034, .027, PI / 2, 2, porao=.02); quiosque(a, .106, -.037, Z, .0118, .0145)
    # torres
    torre(a, -.071, .078, Z, .0118, .078); torre(a, .0715, .08, Z, .0098, .058); torre(a, .071, .026, Z, .0068, .04, agulha=2.8); torre(a, -.0705, .024, Z, .0068, .046, agulha=2.8)
    # biblioteca, ao norte, ligada por uma passagem coberta
    zb = f.z(.0, .175) + .006; casa_alta(a, .0, .172, zb, .078, .034, .028, .06, 2, acesas=.6)
    with a.em(0, .128, Z, PI / 2): galeria(a, .052, .012, .0125, 1, .0085); telhado(a, 0, 0, .0125, .056, .012, .011, vitral=False)
    # jardins do patamar
    a.arvores([(s * x, y, Z, .02) for s in (-1, 1) for x, y in ((.03, -.03), (.082, -.045), (.05, .012))], ('betula', 'nevada', 'pomar')); a.arvores([(s * a.r(.02, .088), a.r(-.05, .012), Z, a.r(.005, .009)) for s in (-1, 1) for _ in range(20)], 'arbusto')


def conselho(a, x, y, r):
    """O pátio de Elrond: um círculo de assentos à beira do penhasco, sob nervuras abertas ao céu, com o pedestal no centro."""
    z = ALTO + .004; a.torno('cantaria', MURO, [(r * 1.02, -.03), (r, -.001), (r * 1.05, 0), (r * 1.05, .004)], 48, x, y, z - .004); piso(a, 'calcamento', 0xd8cdb0, r, r, z + .0002, .0004, 48, x, y)
    for k in (.92, .55): a.torno('cantaria', CLARO, [(r * k - .0008, .0003), (r * k - .0008, .0007), (r * k, .0007), (r * k, .0003)], 48, x, y, z, tampa=False)
    n = 12
    for i in range(n): q = (i + .5) * TAU / n; a.torno('cantaria', CLARO, [(.0016, 0), (.0011, .0012), (.0009, .0155), (.0017, .0172)], 8, x + r * .95 * math.cos(q), y + r * .95 * math.sin(q), z, tampa=False); a.tubo('madeira', LENHO, [(x + r * .95 * c * math.cos(q), y + r * .95 * c * math.sin(q), z + v) for c, v in ((1, .017), (.96, .0225), (.84, .0275), (.66, .031), (.5, .0325))], .0008, 5)
    for c, v in ((1., .0174), (.5, .0325)): a.tubo('madeira', LENHO, [(x + r * .95 * c * math.cos(q), y + r * .95 * c * math.sin(q), z + v) for q in np.linspace(0, TAU, 49)], .0009, 5)
    for i in range(16): q = PI * .62 + (i + .5) / 16 * TAU * .8; X, Y = x + r * .72 * math.cos(q), y + r * .72 * math.sin(q); a.caixa('madeira', LENHO, X, Y, z, .0022, .0022, .0012, q + PI / 2, bisel=0); a.caixa('madeira', LENHO, X + .001 * math.cos(q), Y + .001 * math.sin(q), z, .0022, .0004, .0042, q + PI / 2, bisel=0)
    a.torno('cantaria', CLARO, [(.0026, 0), (.0018, .0007), (.0014, .0024), (.0022, .0031)], 12, x, y, z); balaustrada(a, [(x + r * 1.0 * math.cos(q), y + r * 1.0 * math.sin(q)) for q in np.linspace(-PI * 1.12, PI * .2, 26)], z, .003)


def imladris(c):
    a = c.atelie(1697); f = Vale(c); X, Y, Z, N = terreno(a, f)
    for i, (P, w) in enumerate(f.ria): riacho(a, P, w, i * 7 + 2)
    # corredeiras no Bruinen e blocos nas margens
    for _ in range(150):
        i = int(a.r(3, len(RIO) - 5)); t = a.r(); p = RIO[i] * (1 - t) + RIO[i + 1] * t; v = RIO[i + 1] - RIO[i]; v = v / np.linalg.norm(v); s = a.r(-1.12, 1.12); s = math.copysign(abs(s) ** .45, s); x, y = p + np.array([-v[1], v[0]]) * MEIA * s; g = a.r(.003, .009)
        if math.hypot(x - .056, y + .268) < .03: continue
        a.rochas([(x, y, -.001 if abs(s) < .95 else .001, g)], 0x77736a)
    for P, w in f.ria:   # pedras soltas ao longo dos riachos
        Q = _fita(P, .006); d = np.gradient(Q[:, :2], axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); a.rochas([(x - g * dy * w * a.r(.95, 1.7), y + g * dx * w * a.r(.95, 1.7), z - .0015, a.r(.0014, .0042)) for (x, y, z), (dx, dy) in zip(Q, d) for g in (-1, 1) if a.r() < .55], 0x7d7a6e)
    # caminhos, pontes sobre os riachos e a ponte estreita do Bruinen, sem parapeito
    for P, w in f.cam: Q = _fita(P, .009); rampa(a, [(x, y, max(z, f.z(x, y)) + .0011) for x, y, z in Q], w, 0xb6a47e, 'calcamento')
    a.ponte(.0485, -.325, .064, -.212, .0125, .0085, 3, .024, 0xc9be9f, arqueada=.009, guarda=False, ogiva=True)
    for x0, y0, x1, y1, z in ((.224, .206, .254, .204, .0585), (-.258, -.072, -.301, -.074, .0372), (.186, .02, .226, .022, .038), (-.24, .108, -.284, .102, .046)): a.ponte(x0, y0, x1, y1, z, .008, 1, .011, 0xd8cdb0, arqueada=.0045, guarda=True, pilar=False, ogiva=True)
    casa_de_elrond(a, f); conselho(a, .1, -.118, .034)
    # casas e pavilhões espalhados pelos patamares, até a borda das cascatas
    for x, y, w, d, h, q, n in ((-.19, .125, .046, .026, .02, .55, 2), (-.12, .205, .05, .027, .022, .2, 2), (-.06, .262, .036, .023, .018, -.1, 1), (.125, .225, .044, .025, .02, -.35, 2), (.02, .3, .034, .022, .017, .1, 1), (.3, .12, .044, .025, .019, -1.0, 2), (.33, .02, .036, .023, .017, -1.35, 1), (-.33, .03, .042, .024, .019, 1.15, 2), (-.345, .15, .034, .022, .017, .9, 1), (.36, .24, .034, .022, .016, -.7, 1)): casa_alta(a, x, y, max(f.z(x + i * w * .5, y + j * d * .5) for i in (-1, 1) for j in (-1, 1)) + .0015, w, d, h, q, n, porao=.022)
    for x, y, r in ((.245, .3, .012), (-.16, .31, .011), (.265, -.05, .0115), (-.215, -.13, .011), (-.06, -.15, .0095), (.165, .11, .009)): quiosque(a, x, y, f.z(x, y) + .003, r, r * 1.3)
    torre(a, -.262, .215, f.z(-.262, .215) - .002, .0095, .05); torre(a, .205, .265, f.z(.205, .265) - .002, .0085, .042)
    # jardim de baixo: canteiros, sebes e lampiões à beira do caminho
    for s in (-1, 1):
        for x, y, w, d in ((.035, -.1, .026, .012), (.035 if s < 0 else .034, -.125, .022, .01), (.08, -.1 if s < 0 else -.075, .03, .012)): a.caixa('relva', a.tom(0x58752f, .1), s * x, y, f.z(s * x, y) - .002, w, d, .0066, bisel=.0008); a.arvores([(s * x + a.r(-.4, .4) * w, y + a.r(-.4, .4) * d, f.z(s * x, y) + .003, a.r(.004, .008)) for _ in range(9)], 'arbusto')
    for P, w in f.cam[1:3]: [lampiao(a, x + .007, y, f.z(x + .007, y), .008, 'luzfria') for x, y, z in _fita(P, .045)[1:12]]
    mata(a, f, X, Y, Z, N); return a


OCUPADO = [(0, .03, .16, .115), (0, .172, .055, .035), (.1, -.118, .045, .045), (0, -.1, .115, .045)]
def mata(a, f, X, Y, Z, N):
    """Pinheiros no alto; faias, carvalhos e bétulas já dourados no fundo do vale (é outubro quando Frodo chega)."""
    ev = [(x, y, .026) for x, y in ((-.19, .125), (-.12, .205), (-.06, .262), (.125, .225), (.02, .3), (.3, .12), (.33, .02), (-.33, .03), (-.345, .15), (.36, .24))] + [(x, y, .016) for x, y in ((.245, .3), (-.16, .31), (.265, -.05), (-.215, -.13), (-.06, -.15), (.165, .11), (-.262, .215), (.205, .265))]
    n = 30000; x, y = a.rng.uniform(-1.28, 1.28, n), a.rng.uniform(-1.12, 1.12, n); r = np.hypot(x / 1.3, y / 1.14); z = np.where(r > .97, 2.5 * f.c.terreno(x, y) + .002, f(x, y)); e = .004; inc = np.hypot((f(x + e, y) - f(x - e, y)) / (2 * e), (f(x, y + e) - f(x, y - e)) / (2 * e)); d, _, _ = _segmentos(RIO, x, y); ok = (r < 1.035) & (inc < 1.15) & (d > MEIA + .008) & (z > .002)
    for P, w in f.cam: ok &= _segmentos(P, x, y)[0] > w * 1.15
    for P, w in f.ria: ok &= _segmentos(P, x, y)[0] > w * 1.7
    for cx, cy, rx, ry in OCUPADO: ok &= np.hypot((x - cx) / rx, (y - cy) / ry) > 1.12
    for cx, cy, q in ev: ok &= np.hypot(x - cx, y - cy) > q
    m = fbm(xyz(x * 6, y * 6, 2), 3, 91); vale = (z < .13) & (np.hypot(x / .6, (y + .02) / .5) < 1.15); jardim = (np.abs(x) < .27) & (y > -.2) & (y < .3); ok &= np.where(jardim, a.rng.random(n) < .12, np.where(vale, (m > -.4) & (a.rng.random(n) < .62), (m > -.75 + .5 * suave(r, .75, .4)) & (a.rng.random(n) < .35 + .5 * suave(r, .55, .9)))); u = a.rng.random(n)
    for (esp, tom, lo, hi), sel in (((('faia', 'carvalho', 'faia', 'betula'), 0, .022, .038), ok & vale & (u < .42)), ((('betula', 'faia', 'betula'), 0xffdf9a, .02, .034), ok & vale & (u >= .42) & (u < .68)), ((('faia', 'carvalho'), 0xffc07a, .02, .034), ok & vale & (u >= .68) & (u < .8)), ((('pinheiro', 'abeto', 'pinheiro'), 0, .024, .046), ok & vale & (u >= .8)), ((('pinheiro', 'pinheiro', 'abeto', 'betula'), 0, .024, .044), ok & ~vale)): a.arvores([(px, py, pz - .002, a.r(lo, hi)) for px, py, pz in zip(x[sel], y[sel], z[sel])], esp, tom=tom)
    # arbustos agarrados às saliências dos penhascos
    k = np.argwhere((N[..., 2] > .45) & (N[..., 2] < .72) & (Z > .02)); a.arvores([(X[i, j], Y[i, j], Z[i, j] - .002, a.r(.009, .02)) for i, j in k[a.rng.choice(len(k), min(700, len(k)), replace=False)]], ('arbusto', 'arbusto', 'pinheiro', 'betula'))
