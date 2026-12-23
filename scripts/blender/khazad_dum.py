"""Khazad-dûm: a montanha inteira, aberta em corte ao sul para mostrar o que há dentro.
A Sociedade do Anel, Livro II, caps. 4 e 5: o paredão e o lago escuro, as portas de ithildin entre dois azevinhos, os
duzentos degraus, o Vigésimo Primeiro Salão com sua floresta de pilares, o facho de luz sobre o túmulo em Mazarbul, a
ponte estreita sem parapeito sobre o abismo e o Primeiro Salão, com as janelas altas a leste, junto aos Grandes Portões.
São interpretação a planta, as proporções, as minas e o fogo no fundo do abismo.

O aplicativo só tem a luz do dia, sem sombras: a penumbra e o clarão das brasas são assados nos vértices por
montar.assar_luz, a partir de `a.luzes`. X leste, Y norte, Z acima, em km."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU, _triangular
from comum import *
from escultura import Volume, normais, concavidade, reduzir
from natureza import bosque_antigo, fuste, ramo, nevoa, halo

PI = math.pi
ACESAS = ('durin', 'integra')              # o reino vivo, com lâmpadas
ALTO, BAIXO, PRIMEIRO = .43, .33, .335     # pisos: Vigésimo Primeiro Salão, Segundo Salão, Primeiro Salão
TETO = .70
PORTA = (-.868, -.12, -.084)               # Portas de Durin, voltadas para oeste
LAGO = (-1.105, -.125, .222, .168, -.0985) # centro, raios e nível da água
PONTE = (.664, .836, -.125)                # x inicial, x final, y
PORTAO = -.175                             # eixo (y) dos Grandes Portões
JANELAS = [-.062 + .068 * i for i in range(5)]
FUNDO = .088                               # fundo do abismo, logo acima do relevo do atlas
PEDRA, PEDRA2, LAVRADA, CLARA = 0x565b63, 0x363a42, 0x6d7178, 0x93959a


def caixa3(X, Y, Z, x0, x1, y0, y1, z0, z1):
    """Distância com sinal (aproximada) a uma caixa alinhada aos eixos."""
    return np.maximum(np.maximum(np.maximum(x0 - X, X - x1), np.maximum(y0 - Y, Y - y1)), np.maximum(z0 - Z, Z - z1))


class Ruido3:
    """Ruído calculado numa grade grossa e interpolado nos eixos da grade fina, para não pesar."""
    def __init__(s, caixa, passo, oitavas, sem, crista=False):
        s.g = [np.arange(a - passo, b + 2 * passo, passo) for a, b in caixa]; X, Y, Z = np.meshgrid(*s.g, indexing='ij'); s.A = fbm(np.stack([X, Y, Z], -1) / (passo * 5), oitavas, sem, crista).astype(np.float32)
    def __call__(s, X, Y, Z):
        A = s.A
        for e, q in enumerate((X, Y, Z)):
            u = np.interp(np.asarray(q).ravel(), s.g[e], np.arange(len(s.g[e]))); i = np.minimum(u.astype(int), len(s.g[e]) - 2); f = (u - i).astype(np.float32).reshape([-1 if k == e else 1 for k in range(3)]); A = np.take(A, i, e) * (1 - f) + np.take(A, i + 1, e) * f
        return A


# ------------------------------------------------------------------ a montanha
def corte(x, z):
    """Y da face aberta ao sul: inclinada para trás, com a borda quebrada."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return -.30 + .14 * suave(z, .30, .85) + .05 * suave(x, -.46, -.62) - .10 * suave(x, -.70, -.80) + .024 * fbm(xyz(x * 4.5, 0, z * 4.5), 4, 71) + .02 * suave(np.abs(x - .1), .6, 1.1)


class Montanha:
    PICOS = ((.05, .50, .50, .66), (-.40, .60, .37, .50), (.62, .60, .42, .52), (.34, .86, .24, .44), (-.16, .22, .14, .30), (.40, .24, .12, .28))   # x, y, altura, raio: Caradhras, Celebdil e Fanuidhol, mais os contrafortes
    def __init__(s, c): s.c = c
    def T(s, X, Y): return 2.5 * s.c.terreno(X, Y)
    def pe(s, X, Y):
        """Distância ao contorno do maciço: positiva do lado de fora."""
        qx, qy = np.abs(X - .10) - .86, np.where(Y > .28, Y - .92, -.7); return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - .40 + (.06 + .04 * suave(Y, .40, .80)) * fbm(xyz(X * 2.6, Y * 2.6, 2), 3, 13)
    def H(s, X, Y):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float)); d = -s.pe(X, Y); n = fbm(xyz(X * 2.3, Y * 2.3, 1), 5, 21, crista=True) - .9; m = fbm(xyz(X * 7, Y * 7, 4), 4, 22)
        base = .30 + .52 * suave(X, -.92, -.45) - .24 * suave(X, .66, 1.08); base = base * suave(d, -.02, .46) * (.42 + .58 * suave(Y, 1.24, .48)) - .12 * suave(-Y, -.10, .30)
        tx, ty = X + .10 * fbm(xyz(X * 3, Y * 3, 6), 3, 24), Y + .10 * fbm(xyz(X * 3, Y * 3, 9), 3, 25); aresta = fbm(xyz(tx * 1.9, ty * 1.9, 3.3), 5, 23, crista=True) - .85   # cristas e ravinas
        norte = suave(Y, .30, .60); base = base + norte * suave(d, .02, .22) * (.115 * aresta + .05 * n)   # contrafortes e vales da encosta norte
        pico = 0
        for x, y, h, r in s.PICOS: pico = np.maximum(pico, h * np.clip(1 - np.hypot(X - x, Y - y) / r * (1 + .22 * n - .20 * aresta), 0, 1) ** 1.25) + .12 * np.minimum(pico, h * np.clip(1 - np.hypot(X - x, Y - y) / r, 0, 1))
        return s.T(X, Y) - .05 * suave(d, .05, -.04) + base + pico + (.060 * n + .105 * aresta + .014 * m) * suave(d, .02, .30) * suave(Y, -.32, .05)


def _minas():
    """Galerias sob os salões: (nível, x inicial, x final) e poços (x, z de baixo, z de cima)."""
    return ((.330, -.36, -.10), (.300, .02, .22), (.215, -.50, .10), (.165, .12, .27), (.105, -.30, .02), (.075, -.56, -.36)), ((-.27, .105, .33), (.055, .10, .30), (-.44, .075, .215), (.17, .165, .30))


def rocha(a, c, mt):
    cx = ((-1.16, 1.12), (-.46, 1.44), (-.17, 1.60)); v = Volume(cx, .0092); r1, r2 = Ruido3(cx, .05, 3, 31), Ruido3(cx, .022, 2, 32); f32 = lambda f: f.astype(np.float32); XX, YY, ZZ = v.eixos
    H = f32(mt.H(XX[:, None], YY[None]))[..., None]; C = f32(corte(XX[:, None], ZZ[None]))[:, None, :]; N1, N2 = r1(XX, YY, ZZ), r2(XX, YY, ZZ)
    y = YY[None, :, None]; dy = y - PORTA[1]; lisa = f32(suave(np.abs(dy), .13, .07))   # em torno das portas a parede é lisa
    parede = -.866 - .26 * f32(suave(np.abs(dy + .01), .13, .36)) - .05 * f32(suave(np.abs(dy), .2, .5)) + (.05 * N1 + .018 * N2) * (1 - .96 * lisa) + .10 * np.clip(ZZ[None, None] - .12, 0, 1) * (1 - lisa * .3)
    leste = 1.065 - .16 * np.clip(ZZ[None, None] - .5, 0, 1) + .02 * N1 * f32(suave(np.abs(y + .02), .34, .40)) + .004 * N2
    def macico(X, Y, Z): return np.maximum.reduce(np.broadcast_arrays((Z - H) * .62 + .010 * N2, parede - X, X - leste, C - Y + .006 * N2))
    v.op(macico, None, 0.)
    # braço sul do paredão, mais baixo, que fecha o lago sem tapar o corte
    v.op(lambda X, Y, Z: np.maximum(np.hypot(np.maximum(np.abs(X + .97) - .12, 0), (Y + .355) * 1.15) - .050 + .10 * (Z + .1) + .060 * N1 + .020 * N2, Z + .050 - .22 * suave(X, -1.12, -.80) - .09 * N1), None, .02)
    tira = lambda x0, x1, y0, y1, z0, z1, ru=.004, k=.004: v.op(lambda X, Y, Z: caixa3(X, Y, Z, x0, x1, y0, y1, z0, z1) + ru * 2.2 * N1 + ru * N2, None, k, corta=True)
    tira(-.462, .062, -1, .345, ALTO - .011, TETO); tira(.098, .252, -1, -.098, ALTO - .011, .548, .002); tira(.03, .33, -.052, .022, ALTO - .004, .505, .002); tira(.05, .115, -.205, -.165, ALTO - .004, .478, .001, .002)
    tira(.285, .475, -1, .23, .235, .665, .016, .02); tira(.292, .470, -.235, .23, .098, .26, .01, .02)   # a caverna das escadas
    tira(.465, .70, -1, .265, BAIXO - .011, .545); tira(.80, 1.022, -1, .305, PRIMEIRO - .011, .535)
    larg = lambda Z: .012 * suave(Z, .3, .1)   # o abismo se estreita para o fundo
    v.op(lambda X, Y, Z: np.maximum(np.maximum(np.abs(X - .751) - .0905 + 2.2 * larg(Z) + .015 * N1 + .006 * N2, np.maximum(np.where(Z > .20 + .03 * N1, -1., -.255) - Y, Y - .34)), np.maximum(FUNDO - .012 - Z, Z - .64 + .03 * N1)), None, .006, corta=True)
    v.op(lambda X, Y, Z: caixa3(X, Y, Z, .99, 1.3, PORTAO - .052, PORTAO + .052, PRIMEIRO - .004, .478), None, 0, corta=True)
    for j in JANELAS: v.op(lambda X, Y, Z, j=j: caixa3(X, Y, Z, .99, 1.3, j - .0165, j + .0165, .382, .512), None, 0, corta=True)
    # escadaria do oeste: rasgo inclinado, aberto para o corte
    p, q = np.array([-.80, -.045]), np.array([-.45, .475]); u = q - p
    def rasgo(X, Y, Z): t = np.clip(((X - p[0]) * u[0] + (Z - p[1]) * u[1]) / (u @ u), 0, 1); return np.maximum(np.hypot(X - p[0] - t * u[0], Z - p[1] - t * u[1]) - .047 + .006 * N1, Y + .085)
    v.op(rasgo, None, .006, corta=True)
    ga, po = _minas()
    for z, x0, x1 in ga: v.op(lambda X, Y, Z, z=z, x0=x0, x1=x1: np.maximum(np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), (Z - z - .018) * 1.15) - .0255 + .008 * N1 + .004 * N2, Y + .055 + .03 * N1), None, .005, corta=True)
    for x, z0, z1 in po: v.op(lambda X, Y, Z, x=x, z0=z0, z1=z1: np.maximum(np.maximum(np.hypot(X - x, np.minimum(Y + .175, 0) * 0) - .0125 + .004 * N2, Y + .165), np.maximum(z0 - Z, Z - z1)), None, .004, corta=True)
    V, F = v.malha(); V = V.astype(float); N = normais(V, F)
    # relevo fino: colunas e juntas nas paredes, bancadas; dentro dos salões quase nada
    x, y, z = V.T; dentro = suave(y - corte(x, z), .012, .035) * suave(mt.H(x, y) - z, .03, .07) * suave(x, -.84, -.80) * suave(x, 1.05, 1.03); porta = suave(np.abs(y - PORTA[1]), .12, .075) * suave(np.abs(x + .866), .05, .03) * suave(z, .13, .10)
    face = suave(np.abs(y - corte(x, z)), .022, .008) * (x > -.82); ing = suave(np.abs(N[:, 2]), .72, .40); livre = (1 - .8 * dentro) * (1 - porta) * (1 - .55 * face)
    col = fbm(V * [15, 15, 2.6], 4, 41, crista=True) - .95; gr = z * 26 + 1.2 * fbm(V * [4, 4, 3], 3, 42); ban = gr - np.floor(gr); alto = (1 - .75 * suave(z, .55, .85)) * (1 - .82 * suave(y, .08, .32)); V = V + N * (livre * ing * alto * (.0150 * col + .0085 * (suave(ban, 0, .2) - ban)) + livre * (.0008 + .0022 * ing) * fbm(V * 55, 2, 43))[:, None]
    N = normais(V, F); q = concavidade(V, F, .0092, 3); x, y, z = V.T
    n1, n2, n3 = fbm(V * 6, 3, 44), fbm(V * [32, 32, 5], 3, 45), fbm(V * 40, 2, 46); k = suave(y, .08, .32); n2 = n2 * (1 - k) + k * fbm(V * [14, 14, 11], 4, 47)
    R = misto(0x7c8087, 0x4a4e57, np.clip(.42 + .5 * n1 + .3 * n2, 0, 1)); R = misto(R, 0x8d7f74, .4 * suave(n1 - .5 * n2, .25, .8)); R = misto(R, 0x2f3239, .6 * suave(n2, .1, .8) + .45 * suave(q, .05, .5)); R = misto(R, 0xa3a7ab, .35 * suave(-q, .08, .5))
    W = misto(0x5a5f69, 0x3a3e47, np.clip(.45 + .5 * n1 + .45 * n2, 0, 1)); oeste = suave(x, -.70, -.80); R = R * (1 - oeste[:, None]) + W * oeste[:, None]   # o paredão das portas é escuro
    S = misto(0x6c6a69, 0x413f42, suave(np.sin((z + .22 * x + .05 * n1) * 150) + .8 * n1, -.7, .8)); S = misto(S, 0x8b8782, .5 * suave(np.sin((z + .22 * x + .03 * n1) * 61), .86, .98)); S = misto(S, 0x23262c, .5 * suave(q, .05, .5)); R = R * (1 - face[:, None]) + S * face[:, None]
    I = misto(0x5d626b, 0x3d4149, np.clip(.45 + .5 * n1 + .3 * n3, 0, 1)); I = I * (1 - .62 * suave(z, .345, .325) * suave(x, .30, .27))[:, None]; R = R * (1 - dentro[:, None]) + I * dentro[:, None]
    fora = (1 - dentro) * (1 - face); neve = suave(z + .12 * n1 + .04 * n3, .82, .96) * suave(N[:, 2] + .10 * n2, .50, .68) * fora; R = misto(R, misto(0xf4f7fb, 0xc3cfdd, np.clip(.35 + .7 * n3 + .8 * suave(q, 0, .4), 0, 1)), neve)
    rel = suave(N[:, 2], .60, .80) * suave(z + .10 * n1, .52, .30) * fora * suave(y, -.30, -.2); R = misto(R, misto(0x5c6b38, 0x7b7a48, np.clip(.5 + n1, 0, 1)), rel * .9); R = np.where(porta[:, None] > .5, misto(0x4b505a, 0x3e424b, np.clip(.5 + .4 * n1 + .5 * n2, 0, 1)), R)
    k = (x > -.62) & (x < .46) & (np.abs(y - corte(x, z)) < .016); a.face = V[k]
    V, F, R = reduzir(V, F, np.c_[np.clip(R, 0, 1), neve], 130000); nv, R = R[:, 3], R[:, :3]; s = nv[F].mean(1) > .5
    a.add('reboco', V, F[s], R, organico=True); a.add('rocha', V, F[~s], R, organico=True)
    # pinheiros nas encostas do norte e arbustos nas bancadas
    N = normais(V, F); ok = np.flatnonzero((N[:, 2] > .62) & (V[:, 2] < .56) & (mt.H(V[:, 0], V[:, 1]) - V[:, 2] < .03) & (V[:, 1] > .05)); k = a.rng.choice(ok, min(620, len(ok)), replace=False); a.arvores([(*(V[i] - [0, 0, .004]), a.r(.030, .050)) for i in k[:460]], ('pinheiro', 'pinheiro', 'abeto')); a.arvores([(*(V[i] - [0, 0, .002]), a.r(.010, .018)) for i in k[460:]], ('arbusto',))


def saia(a, mt):
    """O chão em volta do maciço: cascalho e relva que somem no relevo do atlas."""
    x, y = np.linspace(-1.52, 1.62, 190), np.linspace(-.82, 1.62, 148); X, Y = np.meshgrid(x, y); T = mt.T(X, Y); qx, qy = np.abs(X - .10) - .66, np.abs(Y - .46) - .46; d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - .34 + .05 * fbm(xyz(X * 3, Y * 3, 7), 3, 51); lx, ly, rx, ry, zl = LAGO; ql = np.hypot((X - lx) / rx, (Y - ly) / ry); d = np.minimum(d, (ql - 1.28) * .2)
    n1, n2 = fbm(xyz(X * 7, Y * 7, 3), 4, 52), fbm(xyz(X * 30, Y * 30, 3), 3, 53); enc = suave(d, .10, -.10); Z = T + .0035 + enc * (.012 + .012 * n1 + .004 * n2) * suave(ql, .9, 1.4)
    tal = suave(Y, -.24, -.31) * suave(Y, -.52, -.32) * suave(X, -.84, -.70) * suave(X, 1.10, .98); Z = Z + tal * (.024 + .024 * n1 + .014 * n2)   # tálus ao pé do corte
    mg = suave(ql, 1.0, 1.16) * suave(ql, 1.7, 1.16); Z = np.maximum(Z, (zl + .010 + .006 * n1) * mg + Z * (1 - mg)); Z = np.where(ql < 1.03, np.minimum(Z, np.maximum(zl - .006, T + .0015)), Z)
    A = np.maximum(suave(d, .13, -.02), suave(tal, .05, .5)); C = misto(0x5d6b37, 0x7d7c49, np.clip(.5 + .8 * n1, 0, 1)); C = misto(C, 0x5f5e5d, np.clip(.75 * suave(n2 + .8 * enc, .25, .9) + tal, 0, 1) * .9); C = misto(C, 0x3d4138, .75 * suave(ql, 1.22, 1.0))
    m = len(x); i, j = (g.ravel() for g in np.meshgrid(np.arange(len(y) - 1), np.arange(m - 1), indexing='ij')); F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]; dentro = (X > -.70) & (X < .98) & (Y > -.18) & (Y < .85); F = F[(A.ravel()[F] > .01).any(1) & ~dentro.ravel()[F].all(1)]   # debaixo da montanha não há chão
    a.add('solo', np.stack([X, Y, Z], -1).reshape(-1, 3), F, np.c_[C.reshape(-1, 3), A.ravel()], organico=True)
    L = []
    for _ in range(430):
        px, py = a.r(-.82, 1.10), -.30 - a.rng.random() ** 1.6 * .17; t = a.r(.005, .021) * (1.9 if a.r() < .10 else 1); L.append((px, py, float(mt.T(px, py)) + .05 * float(suave(py, -.48, -.32)) - t * .3, t))
    a.rochas(L, 0x5f636b)
    L = [(LAGO[0] + LAGO[2] * r * math.cos(q), LAGO[1] + LAGO[3] * r * math.sin(q), LAGO[4] - .004, a.r(.005, .017)) for q, r in ((a.r(0, TAU), a.r(1.0, 1.12)) for _ in range(95)) if math.cos(q) < .80 or abs(math.sin(q)) > .55]; a.margem = L


# ------------------------------------------------------------------ cantaria anã
def pilar_quadrado(a, mat, cor, perfil, ch=.16):
    """Fuste de seção quadrada com quinas cortadas; perfil: [(meia largura, z)…]. Os anéis dão vértices à luz assada."""
    R = np.array([[(1, ch - 1), (1, 1 - ch), (1 - ch, 1), (ch - 1, 1), (-1, 1 - ch), (-1, ch - 1), (ch - 1, -1), (1 - ch, -1)]], float)[0]; n = 8; V = np.concatenate([np.c_[R * h, np.full(n, z)] for h, z in perfil]); i, j = (g.ravel() for g in np.meshgrid(np.arange(len(perfil) - 1), np.arange(n), indexing='ij')); k = (j + 1) % n; a.add(mat, V, np.c_[i * n + j, i * n + k, i * n + n + k, i * n + n + j], cor)


def _pilar(alto, larg, rico):
    """Pilar do salão, em km: soco em degraus, fuste com faixas talhadas, capitel que se abre em consolos."""
    def f(m):
        h, w = alto, larg; m0 = [(w * 1.62, 0), (w * 1.62, h * .035), (w * 1.36, h * .045), (w * 1.36, h * .075), (w * 1.08, h * .09)]; pilar_quadrado(m, 'cantaria', LAVRADA, m0); pilar_quadrado(m, 'cantaria', PEDRA, [(w, h * t) for t in (.092, .13, .18, .25, .33, .41, .49, .57, .65, .74)])
        cap = [(w, .74), (w * 1.2, .755), (w * 1.2, .785), (w * 1.42, .80), (w * 1.42, .835), (w * 1.72, .855), (w * 1.72, .90), (w * 2.05, .925), (w * 2.05, 1.)]; pilar_quadrado(m, 'cantaria', LAVRADA, [(r, h * t) for r, t in cap])
        for q in range(4):
            with m.em(ang=q * PI / 2):   # face voltada para −Y
                for s in (-1, 1): m.caixa('cantaria', LAVRADA, s * w * .52, -w * 1.02, h * .10, w * .16, w * .12, h * .63, bisel=0)
                for t, e in ((.26, .05), (.60, .05)): pilar = h * t; m.caixa('cantaria', CLARA, 0, -w * 1.05, pilar, w * 1.72, w * .13, h * e, bisel=0); [m.add('cantaria', [(x - w * .17, -w * 1.13, pilar + h * e * .5), (x, -w * 1.13, pilar + h * e * .1), (x + w * .17, -w * 1.13, pilar + h * e * .5), (x, -w * 1.13, pilar + h * e * .9)], [(0, 1, 2, 3)], 0x4a4e56) for x in (-w * .55, 0, w * .55)]
                if rico:   # divisas talhadas no meio do fuste
                    for k in range(5): z = h * (.35 + .045 * k); m.add('cantaria', [(-w * .36, -w * 1.03, z + h * .03), (0, -w * 1.03, z), (w * .36, -w * 1.03, z + h * .03), (w * .36, -w * 1.03, z + h * .044), (0, -w * 1.03, z + h * .014), (-w * .36, -w * 1.03, z + h * .044)], [(0, 1, 4, 5), (1, 2, 3, 4)], CLARA)
    return f


def arco_anao(a, p, q, z0, z1, esp, cor=PEDRA, n=8, vao=1.):
    """Arco facetado entre dois pilares, com o tímpano cheio até o teto."""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); t = np.array([0, .10, .10, .24, .40, .50, .60, .76, .90, .90, 1.]); h = np.array([0, .0, .30, .62, .84, .90, .84, .62, .30, .0, 0.]) * vao; x = t * L; z = z0 + h * (z1 - z0); m = len(t); e = esp / 2
    with a.em(p[0], p[1], 0, math.atan2(*(q - p)[::-1])):
        i = np.arange(m - 1); zt = np.full(m, z1 + .012)
        a.add('cantaria', np.r_[np.c_[x, np.full(m, -e), z], np.c_[x, np.full(m, -e), zt]], np.c_[i, i + 1, i + 1 + m, i + m], cor); a.add('cantaria', np.r_[np.c_[x, np.full(m, e), z], np.c_[x, np.full(m, e), zt]], np.c_[i + 1, i, i + m, i + 1 + m], cor); a.add('cantaria', np.r_[np.c_[x, np.full(m, -e), z], np.c_[x, np.full(m, e), z]], np.c_[i + 1, i, i + m, i + 1 + m], LAVRADA)


def lajeado(a, x0, y0, x1, y1, z, passo=.0115, cor=0x5c6068, faltam=.02, sub=2):
    """Lajes gastas até a borda quebrada do corte."""
    V, C = [], []; g = np.linspace(0, 1, sub + 1)
    ny = int(round((y1 - y0) / passo)); nx = int(round((x1 - x0) / passo)); dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + dx * i + (dx * .5 if j % 2 and 0 < i < nx - 1 else 0), y0 + dy * j
            if y < corte(x + dx / 2, z) + .012 + a.r(0, .008): continue
            e = dx * .025; zz = z + a.r(0, .0009) - (.002 if a.r() < faltam else 0); X, Y = np.meshgrid(x + e + (dx - 2 * e) * g, y + e + (dy - 2 * e) * g); V.append(np.stack([X, Y, np.full(X.shape, zz)], -1).reshape(-1, 3)); C.append(np.tile(np.clip(lin(cor) * a.r(.74, 1.22), 0, 1), ((sub + 1) ** 2, 1)))
    m = sub + 1; i, j = (q.ravel() for q in np.meshgrid(np.arange(sub), np.arange(sub), indexing='ij')); f = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]; k = len(V); a.add('reboco', np.concatenate(V), (f[None] + np.arange(k)[:, None, None] * m * m).reshape(-1, 4), np.concatenate(C)); 
    for i in range(nx): b = max(y0, float(corte(x0 + dx * (i + .5), z)) + .013); a.caixa('cantaria', PEDRA2, x0 + dx * (i + .5), (b + y1) / 2, z - .0142, dx, y1 - b, .0132, bisel=0)


def degraus(a, p, q, n, larg, cor=0x676b73, espessura=.014, quebra=()):
    """Lance de escada de pedra, maciço por baixo; quebra: degraus que faltam."""
    p, q = np.asarray(p, float), np.asarray(q, float); L = math.hypot(*(q - p)[:2]); g = math.atan2(q[1] - p[1], q[0] - p[0]); dz = (q[2] - p[2]) / n
    with a.em(p[0], p[1], 0, g):
        for i in range(n):
            if i in quebra: continue
            z = p[2] + dz * (i + (1 if dz > 0 else 0)); a.caixa('cantaria', a.tom(cor, .12), L * (i + .5) / n, 0, z - espessura - abs(dz), L / n * 1.01, larg, espessura + abs(dz), bisel=0)


def lampada(a, x, y, z, t=.0045):
    """Lâmpada de cristal em gaiola de ferro."""
    a.torno('luz', (1., .86, .58), [(t * .35, 0), (t * .75, t * .5), (t * .55, t * 1.5), (0, t * 2.1)], 6, x, y, z, facetado=True); a.torno('metal', 0x8a7142, [(t * .95, -t * .25), (t * .95, 0), (t * .5, 0)], 6, x, y, z, tampa=False)


def feixe(a, topo, base, r0, r1, cor=(.86, .92, 1.), alfa=.16, n=14, camadas=2):
    """Facho de luz: cones translúcidos encaixados, mais fortes em cima."""
    p, q = np.asarray(topo, float), np.asarray(base, float); t = np.arange(n) * TAU / n; j = np.arange(n); k = (j + 1) % n; s = np.linspace(0, 1, 5)
    for c in range(camadas):
        e = 1 - .42 * c if camadas < 4 else 1 - c / (camadas + .6); V = np.concatenate([p + (q - p) * u + np.c_[np.cos(t), np.sin(t), 0 * t] * (r0 + (r1 - r0) * u) * e for u in s]); A = np.repeat(alfa * (1 - .78 * s ** 1.3) * suave(s, -.02, .10), n)
        F = np.concatenate([np.c_[j + i * n, k + i * n, k + i * n + n, j + i * n + n] for i in range(len(s) - 1)]); a.add('veu', V, F, np.c_[np.broadcast_to(cor, (len(V), 3)), A], np.zeros((len(V), 2)))


# ------------------------------------------------------------------ os salões
def grade_de_pilares(a, xs, ys, z, teto, larg, cap=.80, rico=True, falta=()):
    alto = (teto - z) * cap; P = [(x, y) for i, x in enumerate(xs) for j, y in enumerate(ys) if y > corte(x, z) + .03 and (i, j) not in falta]; a.carimbar(('pilar', round(alto, 4), larg, rico), _pilar(alto, larg, rico), [mat4(x, y, z) for x, y in P], [np.full(3, a.r(.86, 1.12)) for _ in P]); S = {(round(x, 4), round(y, 4)) for x, y in P}; e = larg * 1.5
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if (round(x, 4), round(y, 4)) not in S: continue
            if i + 1 < len(xs) and (round(xs[i + 1], 4), round(y, 4)) in S: arco_anao(a, (x, y), (xs[i + 1], y), z + alto * .97, teto - .002, e)
            if j + 1 < len(ys) and (round(x, 4), round(ys[j + 1], 4)) in S: arco_anao(a, (x, y), (x, ys[j + 1]), z + alto * .97, teto - .002, e)
    return P


def vigesimo_primeiro(a, viva):
    xs = np.linspace(-.418, .018, 6); ys = np.linspace(-.232, .298, 7); lajeado(a, -.46, -.30, .06, .34, ALTO); P = grade_de_pilares(a, xs, ys, ALTO, TETO, .0142)
    for x in (xs[:-1] + xs[1:]) / 2:   # arcos cegos no fundo; o do meio é a saída norte
        w = .052; a.add('vao', [(x - w / 2, .3385, ALTO), (x + w / 2, .3385, ALTO), (x + w / 2, .3385, ALTO + .10), (x, .3385, ALTO + .135), (x - w / 2, .3385, ALTO + .10)], [(0, 1, 2, 3, 4)], 0x07080a)
        for s in (-1, 1): a.caixa('cantaria', LAVRADA, x + s * w * .62, .336, ALTO, w * .2, .012, .125, bisel=0)
    if viva:
        for x, y in P:
            for s in (-1, 1): lampada(a, x + s * .0205, y, ALTO + .118); a.luzes.append(('ponto', (x + s * .03, y, ALTO + .128), (1., .74, .42), .030, .006))
        for x in (xs[:-1] + xs[1:])[::2] / 2:
            for y in ((ys[:-1] + ys[1:]) / 2)[1::2]: a.tubo('metal', 0x241f18, [(x, y, TETO), (x, y, TETO - .072)], .0006, 4); a.torno('metal', 0x5e4c2b, [(.010, 0), (.0115, .002), (.010, .004)], 10, x, y, TETO - .078, tampa=False); lampada(a, x, y, TETO - .082, .007); a.luzes.append(('ponto', (x, y, TETO - .095), (1., .80, .52), .085, .01))
    else:
        for x, y, e in ((-.331, -.10, 1.), (-.069, .035, .8), (-.244, .165, .6)):   # poços de luz abertos na encosta
            feixe(a, (x, y, TETO + .01), (x + .035, y - .02, ALTO + .002), .012, .034, alfa=.055 * e, n=20, camadas=6); a.luzes.append(('foco', (x - .01, y + .006, TETO + .02), (.035, -.02, -.27), .30, (.72, .84, 1.), .95 * e)); halo(a, x + .035, y - .02, ALTO + .0025, .05, (.75, .86, 1.), .10 * e)
        for x in (-.375, -.20, -.025):
            for y in (-.10, .075, .25): a.luzes.append(('ponto', (x, y, ALTO + .16), (.60, .74, 1.), .034, .03))
        a.rochas([(a.r(-.44, .04), a.r(-.25, .32), ALTO, a.r(.0025, .008)) for _ in range(90)], 0x575b63)
        for x, y, g in ((-.27, -.21, .5), (-.05, -.19, 2.2)): a.caixa('cantaria', PEDRA, x, y, ALTO, .05, .016, .013, g, bisel=.001)


def mazarbul(a, viva):
    x0, x1, y0, y1 = .100, .250, -.262, -.100; z = ALTO; xc = .178; yc = -.182; lajeado(a, x0, y0 - .02, x1, y1, z, .0094, 0x646468)
    pano(a, x0, y1 - .002, x1, y1 - .002, z, z + .112); pano(a, x1 - .0025, y1, x1 - .0025, y0, z, z + .076); a.caixa('cantaria', PEDRA2, x1 + .003, (y0 + y1) / 2, z, .008, y1 - y0, .072, bisel=0)
    for y in (-.247, -.182, -.117): pilar_quadrado_em(a, x1 - .004, y, z, .0052, .104)
    for x in (.112, .150, .206, .240): pilar_quadrado_em(a, x, y1 - .005, z, .0050, .104)
    a.caixa('cantaria', LAVRADA, (x0 + x1) / 2, y1 - .006, z + .102, x1 - x0, .014, .007, bisel=0); a.caixa('cantaria', LAVRADA, x1 - .005, (y0 + y1) / 2, z + .102, .014, y1 - y0, .007, bisel=0)
    for i, x in enumerate((.131, .178, .223)):   # nichos com arcas de ferro
        a.add('vao', [(x - .011, y1 - .0032, z + .026), (x + .011, y1 - .0032, z + .026), (x + .011, y1 - .0032, z + .056), (x - .011, y1 - .0032, z + .056)], [(0, 1, 2, 3)], 0x0a0b0d); a.caixa('madeira', 0x4b3423, x, y1 - .012, z, .020, .011, .010, 0. if viva else (-.3, .7, .2)[i], bisel=.0006); [a.caixa('metal', 0x5a5a58, x + s * .006, y1 - .012, z, .0016, .0116, .0106, 0, bisel=0) for s in (-1, 1)]
    a.torno('cantaria', LAVRADA, [(.012, 0), (.012, .007), (.0085, .007)], 12, .122, -.236, z, tampa=False); a.torno('vao', 0x050507, [(.0085, .0055), (0, .0056)], 12, .122, -.236, z, tampa=False)   # o poço
    topo = np.array([x1 + .002, yc + .03, z + .100]); alvo = np.array([xc - .002, yc - .002, z + .018]); feixe(a, topo, alvo + [-.004, 0, -.016], .0085, .028, (1., .96, .84), .13, 20, 7); a.luzes.append(('foco', tuple(topo + [.0, .0, .003]), tuple(alvo - topo), .55, (1., .93, .78), .62)); a.luzes.append(('ponto', (xc, yc - .01, z + .06), (.95, .88, .75), .045, .012))
    a.caixa('luzfria', 0xffffff, x1 - .003, yc + .03, z + .083, .0035, .020, .018, bisel=0)
    if viva: [(lampada(a, x, y1 - .011, z + .062, .004), a.luzes.append(('ponto', (x, y1 - .022, z + .072), (1., .76, .44), .022, .005))) for x in (.150, .206)]


def tumulo_de_balin(a):
    """A laje branca com runas, o Livro de Mazarbul e os restos da última defesa."""
    x0, x1, y0, y1 = .100, .250, -.262, -.100; z = ALTO; xc = .178; yc = -.182
    with a.em(xc, yc, z, .0):
        a.caixa('cantaria', LAVRADA, 0, 0, 0, .062, .036, .004, bisel=.0006); [pano(a, *q, .004, .017, 0x7a7c80, .0045) for q in ((-.026, -.013, .026, -.013), (.026, -.013, .026, .013), (.026, .013, -.026, .013), (-.026, .013, -.026, -.013))]; [a.caixa('cantaria', CLARA, sx * .023, sy * .0105, .004, .006, .006, .013, bisel=0) for sx in (-1, 1) for sy in (-1, 1)]; a.caixa('reboco', 0xe9e8df, 0, 0, .017, .058, .031, .0045, bisel=.0008)
        for l, n in ((.0085, 9), (.0025, 7), (-.0035, 10), (-.009, 6)):   # runas
            for i in range(n):
                u = (i - (n - 1) / 2) * .0047; g = int(a.rng.integers(0, 6)); a.caixa('vao', 0x24262b, u, l, .0216, .0005, .0040, .0002, bisel=0)
                for du, dv, q in (((.0008, .0011, .7),), ((.0008, .0011, -.7), (.0008, -.0002, -.7)), ((.0008, .0012, .7), (.0008, .0002, -.7)), ((0, 0, .6),), ((-.0008, -.0010, .7), (.0008, .0010, .7)), ((.0008, .0004, -.7), (-.0008, .0004, .7)))[g]: a.caixa('vao', 0x24262b, u + du, l + dv, .0216, .0021, .00045, .0002, q, bisel=0)
    for _ in range(46): px, py = a.r(x0 + .008, x1 - .01), a.r(y0, y1 - .01); a.caixa(*(('madeira', 0x55402b) if a.r() < .55 else ('tecido', 0xb9ae94)), px, py, z + .0005, a.r(.004, .012), .0011, .0012, a.r(0, PI), bisel=0) if (abs(px - xc) > .036 or abs(py - yc) > .024) and py > corte(px, z) + .022 else None
    for _ in range(9): px, py = xc + a.r(-.05, .05), yc + a.r(-.045, -.026); a.esfera('reboco', 0xc9c1ab, px, py, z + .0018, .0018, n=6); a.tubo('reboco', 0xb9b19c, [(px + .003, py, z + .001), (px + .010, py + a.r(-.003, .003), z + .001)], .0006, 4)
    a.caixa('tecido', 0xa89470, xc + .044, yc + .012, z + .001, .010, .008, .0022, -.4, bisel=0)   # o Livro
    a.rochas([(a.r(x0, x1), a.r(y0, y1), z, a.r(.0015, .005)) for _ in range(26)], 0x5f6269)


def pano(a, x0, y0, x1, y1, z0, z1, cor=PEDRA, passo=.009, mat='cantaria'):
    """Parede de cantaria dividida em quadros, para guardar a luz assada; o lado visível fica à direita do sentido."""
    L = math.hypot(x1 - x0, y1 - y0); m, n = max(2, round(L / passo)), max(2, round((z1 - z0) / passo)); u, v = np.meshgrid(np.linspace(0, 1, m + 1), np.linspace(0, 1, n + 1)); i, j = (g.ravel() for g in np.meshgrid(np.arange(n), np.arange(m), indexing='ij')); k = m + 1
    a.add(mat, np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * v], -1).reshape(-1, 3), np.c_[i * k + j, i * k + j + 1, i * k + k + j + 1, i * k + k + j], np.clip(lin(cor) * (1 + .22 * fbm(xyz(u * L * 60, v * (z1 - z0) * 90, x0 * 9), 2, 91)).reshape(-1, 1), 0, 1))


def pilar_quadrado_em(a, x, y, z, w, h, cor=PEDRA, mat='cantaria'):
    with a.em(x, y, z): pilar_quadrado(a, mat, cor, [(w * 1.4, 0), (w * 1.4, h * .06), (w, h * .08)] + [(w, h * t) for t in (.3, .5, .7, .86)] + [(w * 1.35, h * .90), (w * 1.35, h)])


def escadas(a, viva):
    """Os lances que descem do nível alto ao Segundo Salão, suspensos sobre a caverna."""
    a.caixa('cantaria', PEDRA, .306, -.016, ALTO - .010, .055, .066, .010, bisel=.001); q = (.352, -.045, .392); degraus(a, (.330, -.030, ALTO), (.366, -.110, .402), 14, .026); a.caixa('cantaria', PEDRA, .370, -.128, .390, .042, .040, .011, bisel=.001)
    degraus(a, (.388, -.134, .400), (.470, -.150, BAIXO), 26, .024, quebra=() if viva else (11, 12, 13))
    for x, y, z in ((.370, -.128, .390), (.345, -.07, .402), (.306, -.016, .420), (.428, -.142, .352)):   # pilares que se perdem no escuro
        with a.em(x, y, .10): pilar_quadrado(a, 'cantaria', PEDRA2, [(.010, 0), (.0085, .05), (.0075, (z - .10) * .55), (.0075, (z - .10) * .85), (.012, z - .10)])
    degraus(a, (.300, .150, .560), (.452, .105, .435), 30, .018, 0x4b4f57); [pilar_quadrado_em(a, x, y, .10, .006, h, PEDRA2) for x, y, h in ((.335, .14, .40), (.415, .116, .34))]   # outro lance, ao fundo
    a.luzes.append(('ponto', (.38, -.05, .125), (1., .42, .12) if not viva else (1., .70, .38), .22 if not viva else .16, .03))
    if viva: [(lampada(a, x, y, z, .005), a.luzes.append(('ponto', (x, y, z + .014), (1., .76, .44), .05, .006))) for x, y, z in ((.370, -.112, .401), (.306, .008, ALTO), (.452, -.13, BAIXO + .018))]


def segundo_salao(a, viva):
    xs, ys = [.505, .590], np.linspace(-.225, .225, 6); lajeado(a, .468, -.30, .662, .262, BAIXO); grade_de_pilares(a, xs, ys, BAIXO, .545, .0118, .78, False)
    if viva: [(lampada(a, x, y - .0195, BAIXO + .085), a.luzes.append(('ponto', (x, y - .03, BAIXO + .095), (1., .74, .42), .028, .005))) for x in xs for y in ys if y > -.24]
    else:   # a fenda no piso, com fogo por baixo
        t = np.linspace(0, 1, 60); py = -.262 + .39 * t; px = .557 + .010 * np.sin(t * 13) + .006 * fbm(xyz(t * 22, 0, 1), 3, 66); w = (.0070 * np.sin(PI * np.clip(t * 1.02, 0, 1)) ** .6 + .0004) * (1 + .5 * fbm(xyz(t * 30, 2, 1), 2, 67)); i = np.arange(59); q = np.linspace(-1, 1, 5); V = np.stack([px[:, None] + w[:, None] * q, np.broadcast_to(py[:, None], (60, 5)), np.full((60, 5), BAIXO + .0018)], -1); j = np.arange(4); I, J = (g.ravel() for g in np.meshgrid(i, j, indexing='ij'))
        a.add('veu', V.reshape(-1, 3), np.c_[I * 5 + J, I * 5 + J + 1, I * 5 + J + 6, I * 5 + J + 5], _brasa(np.broadcast_to(1 - np.abs(q) ** 1.6 * .9, (60, 5))).reshape(-1, 4), np.zeros((300, 2)))
        for k in range(4, 58, 9): a.luzes.append(('ponto', (px[k], py[k], BAIXO + .012), (1., .34, .08), .020, .006)); halo(a, px[k], py[k], BAIXO + .0022, .030, (.9, .20, .03), .20)
        a.rochas([(a.r(.475, .655), a.r(-.25, .24), BAIXO, a.r(.002, .007)) for _ in range(40)], 0x55585f)


def _brasa(t):
    """Do vermelho apagado ao amarelo vivo, sem depender da luz do dia."""
    t = np.asarray(t, float)[..., None]; c = np.array([.055, .006, .002]) * (1 - suave(t, 0, .45)) + np.array([.80, .10, .008]) * suave(t, 0, .45) * (1 - suave(t, .45, 1)) + np.array([1.5, .62, .12]) * suave(t, .45, 1); return np.concatenate([np.clip(c, 0, 1), np.ones_like(t)], -1)


def abismo(a, mt, viva):
    """O fundo em brasa, a névoa clara do fogo e a claridade que sobe pelas paredes."""
    x, y = np.linspace(.645, .857, 58), np.linspace(-.262, .345, 160); X, Y = np.meshgrid(x, y); n = fbm(xyz(X * 22, Y * 22, 2), 4, 61, crista=True); q = fbm(xyz(X * 9, Y * 9, 5), 3, 62); Z = np.maximum(FUNDO + .009, mt.T(X, Y) + .009) + .005 * q;   # o relevo do atlas não é cortado: a brasa fica acima dele
    fogo = suave(n + .30 * q, .72, 1.62); m = len(x); i, j = (g.ravel() for g in np.meshgrid(np.arange(len(y) - 1), np.arange(m - 1), indexing='ij')); F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]
    W = np.stack([X, Y, Z], -1).reshape(-1, 3)
    if viva: a.add('polido', W, F, np.clip(misto(0x0d0f13, 0x7a3a12, fogo * .7), 0, 1).reshape(-1, 3), organico=True)
    else: a.add('veu', W, F, _brasa(fogo).reshape(-1, 4), np.zeros((len(W), 2)))
    if viva: a.luzes.append(('area', (.751, .03, FUNDO + .02), (0, 0, 1), (.15, .5), (1., .62, .30), .20)); return
    for k in range(7):   # clarão: camadas translúcidas, cada vez mais tênues
        z = FUNDO + .012 + .024 * k; al = .24 * (1 - k / 7) ** 1.5; s, t = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 15)); w = al * (1 - np.abs(s) ** 2.5 * .9) * (1 - np.abs(t) ** 5) * np.clip(.75 + .6 * fbm(xyz(s * 1.5, t * 3, k), 2, 63), 0, 1.3); i, j = (g.ravel() for g in np.meshgrid(np.arange(14), np.arange(6), indexing='ij')); a.add('veu', np.stack([.751 + s * .084, .035 + t * .29, z + .008 * fbm(xyz(s * 2, t * 4, k), 2, 64)], -1).reshape(-1, 3), np.c_[i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7], np.c_[np.broadcast_to((.85, .16 + .012 * k, .015), (105, 3)), np.clip(w, 0, 1).ravel()], np.zeros((105, 2)))
    a.luzes.append(('area', (.751, .03, FUNDO + .02), (0, 0, 1), (.16, .56), (1., .36, .09), 1.9))
    for _ in range(60): px, py, pz = a.r(.68, .82), a.r(-.22, .26), a.r(.12, .42); a.torno('luz', (1., .55, .15), [(.0007, 0), (0, .0012)], 4, px, py, pz, facetado=True, tampa=False)   # fagulhas


def ponte(a, partida):
    """Um só arco de pedra, fino e sem parapeito. Na queda resta o trecho do lado do Segundo Salão."""
    x0, x1, y = PONTE; n = 44; t = np.linspace(0, 1, n + 1); topo = BAIXO + (PRIMEIRO - BAIXO) * t + .021 * np.sin(PI * t); baixo = topo - .0062 - .050 * np.abs(2 * t - 1) ** 3.2; larg = .0062 + .005 * np.abs(2 * t - 1) ** 4; X = x0 - .006 + (x1 - x0 + .012) * t
    trechos = [(0, n)] if not partida else [(0, 13), (n - 3, n)]; rg = np.random.default_rng(4)
    for i0, i1 in trechos:
        for i in range(i0, i1):   # aduelas
            w = larg[i] * (1 if not partida or i < 11 or i0 else .8 - .22 * (i - 11)); cor = np.clip(lin(LAVRADA) * rg.uniform(.82, 1.15), 0, 1); q = [(X[i], -w, baixo[i]), (X[i + 1], -w, baixo[i + 1]), (X[i + 1], w, baixo[i + 1]), (X[i], w, baixo[i]), (X[i], -w, topo[i]), (X[i + 1], -w, topo[i + 1]), (X[i + 1], w, topo[i + 1]), (X[i], w, topo[i])]
            F = [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 0, 3, 2)] + ([(1, 2, 6, 5)] if i == i1 - 1 else []) + ([(3, 0, 4, 7)] if i == i0 else []); a.add('cantaria', np.array(q) + [0, y, 0], F, cor)
    if partida: a.rochas([(a.r(.70, .80), y + a.r(-.04, .04), FUNDO + .004, a.r(.005, .012)) for _ in range(14)], 0x4b4d53)


def primeiro_salao(a, viva):
    """Pilares quadrados, vigas de pedra e a fila de janelas altas a leste, por onde o dia cai no lajeado."""
    z, teto = PRIMEIRO, .535; lajeado(a, .842, -.30, 1.018, .30, z, .0118, 0x6d6f72, .01, 3); ys = [JANELAS[0] - .034 + .068 * i for i in range(6)]
    for i, y in enumerate(ys):
        pilar_quadrado_em(a, 1.008, y, z, .0112, .192, LAVRADA); pilar_quadrado_em(a, .866, y, z, .0125, .192, PEDRA)
        with a.em(.937, y, z + .176): a.caixa('cantaria', PEDRA, 0, 0, 0, .165, .017, .018, bisel=.001)
    for y in (-.232, -.118): pilar_quadrado_em(a, 1.010, y, z, .0125, .192, CLARA)
    for i, j in enumerate(JANELAS):   # peitoril, vão claro e o facho até o chão
        a.caixa('cantaria', CLARA, 1.030, j, .372, .062, .034, .010, bisel=.0008); a.add('luzfria', [(1.052, j + .0162, .383), (1.052, j - .0162, .383), (1.052, j - .0162, .511), (1.052, j + .0162, .511)], [(0, 1, 2, 3)], 0xf4f8ff)
        a.luzes.append(('feixe', (1.050, j, .450), (-.60, -.05, -.80), (.030, .115), (.93, .96, 1.), .30 if not viva else .24))
        A = np.array([(1.024, j - .0155, .388), (1.024, j - .0155, .508), (1.024, j + .0155, .508), (1.024, j + .0155, .388)]); B = A + np.array([-.60, -.05, -.80]) * np.array([.066, .216, .216, .066])[:, None]; B[:, 2] = np.maximum(B[:, 2], z + .003); V = np.r_[A, B]; al = .17 if not viva else .10
        a.add('veu', V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], np.c_[np.broadcast_to((.90, .95, 1.), (8, 3)), [al] * 4 + [al * .12] * 4], np.zeros((8, 2)))
    a.luzes.append(('area', (1.04, PORTAO, .41), (-1, 0, -.35), (.09, .10), (.93, .96, 1.), .10))
    if viva: [(lampada(a, .8815, y, z + .10), a.luzes.append(('ponto', (.893, y, z + .11), (1., .76, .44), .03, .005))) for y in ys]
    else: a.rochas([(.85 + a.rng.random() ** 2 * .15, a.r(-.27, .29), z, a.r(.0025, .0095)) for _ in range(58)], 0x6a6c70); [a.caixa('cantaria', PEDRA, *p, .03, .012, .010, g, bisel=.001) for *p, g in ((.905, -.02, z, .7), (.965, .13, z, 1.9), (.90, .21, z, .2))]


def guardiao(m):
    """Anão talhado na rocha, de elmo e barba em tranças, com o machado entre as mãos. Altura 1."""
    m.caixa('cantaria', PEDRA, 0, 0, 0, .52, .40, .09, bisel=.01); pilar_quadrado(m, 'cantaria', LAVRADA, [(.20, .09), (.215, .30), (.235, .50), (.225, .60), (.14, .66)], .3); m.caixa('cantaria', CLARA, 0, -.17, .30, .19, .12, .34, bisel=.02, afina=1.25); m.caixa('cantaria', LAVRADA, 0, -.01, .62, .23, .24, .20, bisel=.03)
    pilar_quadrado(m, 'cantaria', CLARA, [(.14, .78), (.145, .84), (.10, .93), (.03, 1.0)], .4); m.caixa('cantaria', CLARA, 0, -.14, .70, .04, .05, .12, bisel=.008); m.tubo('cantaria', CLARA, [(0, -.24, .10), (0, -.25, .52)], .022, 6)
    for s in (-1, 1): m.caixa('cantaria', LAVRADA, s * .235, -.03, .36, .11, .20, .26, bisel=.03); m.caixa('cantaria', LAVRADA, s * .13, -.20, .42, .18, .10, .08, s * -.25, bisel=.02); m.caixa('cantaria', PEDRA, s * .11, -.14, .09, .13, .14, .22, bisel=.02); m.add('cantaria', [(0, -.262, .16), (s * .15, -.262, .10), (s * .17, -.262, .22), (0, -.262, .26)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], CLARA)


def grandes_portoes(a, mt, viva):
    x, y, z = 1.062, PORTAO, PRIMEIRO; vz = .143
    with a.em(x, y, z, PI / 2):   # local −Y olha para leste
        for s in (-1, 1):
            for i in range(9): a.caixa('cantaria', a.tom(LAVRADA, .1), s * .0635, -.004, vz * i / 9, .024 if i % 2 else .021, .034, vz / 9 * .985, bisel=.0012)
            a.caixa('cantaria', LAVRADA, s * .103, -.006, 0, .048, .030, .016, bisel=.0012); a.caixa('cantaria', PEDRA2, s * .103, .008, .016, .046, .016, .150, bisel=.0012)
            with a.em(s * .103, -.008, .016, 0, .132): guardiao(a)
        for i in range(5): h = .014; a.caixa('cantaria', a.tom(CLARA if i % 2 else LAVRADA, .06), 0, -.006 - .0022 * i, vz + h * i, .150 + .022 * i, .036 + .004 * i, h * .985, bisel=.001)
        for i in range(11): u = (i - 5) * .0142; a.add('cantaria', [(u - .0055, -.0235, vz + .021), (u, -.0235, vz + .0155), (u + .0055, -.0235, vz + .021), (u, -.0235, vz + .0265)], [(0, 1, 2, 3)], 0x3a3d44)
        if viva:
            for s in (-1, 1): a.caixa('metal', 0x7d6f52, s * .048, -.034, .001, .005, .046, vz * .97, s * .15, bisel=.0008)
        else: a.caixa('madeira', 0x43352a, -.018, .018, .001, .044, .10, .005, .5, bisel=.0008); a.caixa('metal', 0x5b5548, .030, -.045, .001, .046, .085, .004, -.35, bisel=.0008); a.rochas([(a.r(-.05, .05), a.r(-.09, .03), 0, a.r(.003, .009)) for _ in range(20)], 0x63666c)
    # adro e escadaria para o Vale do Riacho Escuro
    a.caixa('cantaria', PEDRA, 1.098, y, z - .16, .075, .215, .159, bisel=.002, afina=.97); lajes = 13
    for i in range(lajes): a.caixa('calcamento', a.tom(0x74777b, .12), 1.066 + .0052 + .0052 * i, y, z - .001, .0050, .205, .0014, bisel=0)
    n = 34; xf = 1.335; zf = float(mt.T(xf, y)) + .004; zi = z
    for i in range(n): zz = zi + (zf - zi) * (i + 1) / n; xx = 1.135 + (xf - 1.135) * (i + .5) / n; chao = float(mt.T(xx, y)) - .01; a.caixa('cantaria', a.tom(0x74777b, .10), xx, y, chao, (xf - 1.135) / n * 1.01, .118 + .0018 * i, zz - chao, bisel=0)
    for s in (-1, 1):
        for i in range(6): t = (i + .5) / 6; xx = 1.135 + (xf - 1.135) * t; zz = zi + (zf - zi) * t; w = .066 + .031 * t; chao = float(mt.T(xx, y)) - .01; a.caixa('cantaria', LAVRADA, xx, y + s * w, chao, .034, .012, zz - chao + .018, bisel=.0012)


def escadaria_oeste(a, viva):
    y = -.135; degraus(a, (-.790, y, PORTA[2]), (-.462, y, ALTO), 60, .072, 0x6b6f77, .012); a.caixa('calcamento', 0x5c6068, -.822, -.13, PORTA[2] - .008, .072, .085, .008, bisel=0)
    for i in range(6):
        t = (i + .5) / 6; x, z = -.790 + .328 * t, PORTA[2] + (ALTO - PORTA[2]) * t; a.caixa('cantaria', LAVRADA, x, -.0935, z - .012, .012, .010, .078, bisel=.0008)
        if viva: lampada(a, x, -.102, z + .030, .004); a.luzes.append(('ponto', (x, -.115, z + .042), (1., .76, .44), .030, .005))
    if not viva: a.luzes.append(('ponto', (-.66, -.15, .16), (.62, .74, .95), .030, .02))


def minas(a, viva):
    ga, po = _minas(); rg = a.rng
    for k, (z, x0, x1) in enumerate(ga):
        n = max(2, int((x1 - x0) / .055))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n
            if any(abs(x - p[0]) < .016 for p in po): continue
            for s in (0, 1): a.caixa('madeira', 0x5a4531, x, -.195 - .058 * s, z - .008, .0038, .0038, .046, bisel=0)
            a.caixa('madeira', 0x5a4531, x, -.224, z + .036, .0045, .066, .0042, bisel=0)
        for s in (-1, 1): a.caixa('madeira', 0x3e3226, (x0 + x1) / 2, -.222 + s * .007, z - .0075, x1 - x0, .0016, .0018, bisel=0)
        for i in range(0 if not viva and k % 2 else 2 if viva else 1): x = x0 + (x1 - x0) * (.3 + .45 * i); q = (1., .72, .38) if viva else (1., .40, .12); (lampada(a, x, -.215, z + .026, .0032) if viva else None); a.luzes.append(('ponto', (x, -.205, z + .02), q, .030 if viva else .013, .005))
        if k in (0, 2, 4): x = x0 + (x1 - x0) * .62; a.caixa('madeira', 0x4a3a2a, x, -.222, z - .002, .021, .014, .010, bisel=.0008, afina=1.15); a.rochas([(x + a.r(-.007, .007), -.222 + a.r(-.004, .004), z + .009, .003) for _ in range(5)], 0x9fa8b4); [a.torno('metal', 0x55524c, [(.0026, -.0007), (.0026, .0007)], 8, x + sx * .006, -.222 + sy * .0075, z - .0042) for sx in (-1, 1) for sy in (-1, 1)]
    for x, z0, z1 in po:   # escadas de mão nos poços
        for s in (-1, 1): a.tubo('madeira', 0x5a4531, [(x + s * .0042, -.212, z0), (x + s * .0042, -.212, z1)], .0007, 4)
        for i in range(int((z1 - z0) / .009)): a.caixa('madeira', 0x5a4531, x, -.212, z0 + .009 * i, .0085, .0011, .0011, bisel=0)
    for k in range(8):   # veios de mithril, engastados na face do corte
        x, z = (-.50 + .11 * k + a.r(-.02, .02), (.265, .150, .05, .375, .250)[k % 5] + a.r(-.012, .012)); P = []; g = a.r(-.5, .5)
        for i in range(16):
            d = np.hypot(a.face[:, 0] - x, a.face[:, 2] - z); w = np.exp(-(d / .006) ** 2) * (d < .014); P.append((x, float(w @ a.face[:, 1] / w.sum()) - .0004, z) if (w > .05).sum() > 2 else None); g += rg.normal(0, .45) - .25 * g; x += math.cos(g) * .0055; z += math.sin(g) * .0055
        for i in range(15):
            if P[i] and P[i + 1]: a.tubo('metal', 0xb9c8da, [P[i], P[i + 1]], .0011 * math.sin(PI * (i + .6) / 16) + .0002, 5, .0011 * math.sin(PI * (i + 1.6) / 16) + .0002)


# ------------------------------------------------------------------ a Porta Oeste
def portas_de_durin(a):
    """O desenho de Tolkien em linhas de ithildin: arco com inscrição, colunas enlaçadas, árvores, coroa, sete estrelas, martelo, bigorna e a Estrela da Casa de Fëanor."""
    x, y, z = PORTA; W, S = .050, .092   # meia largura e altura do nascimento do arco
    with a.em(x, y, z, -PI / 2):
        arco = lambda r, n=18, e=0.: [(r * math.cos(q), S + (r + e) * math.sin(q)) for q in np.linspace(0, PI, n)]
        P = np.array([(W, 0)] + arco(W) + [(-W, 0)]); a.add('polido', np.c_[P[:, 0], np.full(len(P), -.0045), P[:, 1]], _triangular(P), 0x2b2f38); a.caixa('vao', 0x0b0c10, 0, -.0048, 0, .0007, .0004, S + W, bisel=0)
        for s in (-1, 1):   # batentes e aduelas, como na fotografia do atlas
            for i in range(7): a.caixa('cantaria', a.tom(0x596069, .1), s * (W + .0105), -.004, S * i / 7, .021, .019, S / 7 * .98, bisel=.0011)
            a.caixa('cantaria', 0x6a7079, s * (W + .0115), -.006, S - .004, .026, .024, .009, bisel=.0011)
        for i in range(13):
            q0, q1 = PI * i / 13 + .008, PI * (i + 1) / 13 - .008; r0, r1 = W + .0005, W + .0205; q = [(r * math.cos(t), S + r * math.sin(t)) for r, t in ((r0, q0), (r1, q0), (r1, q1), (r0, q1))]; V = np.array([(u, yy, v) for yy in (-.0135, .004) for u, v in q]); a.add('cantaria', V, [(3, 2, 1, 0)[::-1], (1, 5, 6, 2), (0, 3, 7, 4), (2, 6, 7, 3), (0, 4, 5, 1)], a.tom(0x596069, .12))
        G = np.r_[[[0, -.0052, .07]], np.c_[P[:, 0] * .98, np.full(len(P), -.0052), P[:, 1] * .99]]; k = np.arange(len(P)); a.add('veu', G, np.c_[0 * k, k + 1, (k + 1) % len(P) + 1], np.r_[[[.45, .66, .95, .20]], np.tile([.45, .66, .95, .03], (len(P), 1))], np.zeros((len(G), 2)))
        lz = lambda pts, r=.00052, r2=None: a.tubo('luzfria', 0xeaf3ff, [(u, -.0058, v) for u, v in pts], r, 4, r2)
        for r in (.0475, .0405): lz([(r, S)] + arco(r, 22)[1:-1] + [(-r, S)])
        for i in range(27):   # inscrição ilegível entre as duas faixas
            q = PI * (i + .8) / 27.6; c, n = math.cos(q), math.sin(q); f = lambda p, t: ((.0440 + p) * c - t * n, S + (.0440 + p) * n + t * c); lz([f(-.0016, -.0008), f(.0004, -.0011), f(.0010, .0002), f(-.0006, .0010), f(-.0018, .0004)] if i % 3 else [f(-.0018, 0), f(.0022, 0), f(.0014, .0013)], .00028)
        for s in (-1, 1):
            c = s * .0400
            for d in (-.0034, .0034): lz([(c + d, .006), (c + d, S - .003)])
            for v, w in ((.005, .0062), (.0075, .005), (S - .003, .005), (S - .0005, .0065)): lz([(c - w, v), (c + w, v)])
            lz([(c + .0052 * math.sin(t * 1.0), .009 + (S - .015) * t / 15.7) for t in np.linspace(0, 15.7, 46)], .00034)   # o ramo que sobe em volta da coluna
            b = s * .0225; tr = lambda v: b + s * .0016 * math.sin(v * 90); lz([(tr(v), v) for v in np.linspace(.008, .074, 12)], .0008, .0004); lz([(b - .004, .006), (b, .010), (b + .004, .006)], .0004)
            for i in range(6):   # galhos em voluta, com a ponta em crescente
                v = .026 + .0092 * i; R = .0098 - .0009 * abs(i - 2)
                for k in (-1, 1): lz([(tr(v) + k * (R * .5 - R * .5 * math.cos(t) * (1 - t / 9)), v + .003 + R * .55 * math.sin(t) * (1 - t / 9) + t * .0008) for t in np.linspace(0, 4.9, 13)], .0004, .00026)
            lz([(tr(.074), .074), (b - s * .002, .081), (b + s * .003, .086)], .0004)
        def estrela(u, v, r, n, fino=.0004, rr=.36): lz([(u + (r if i % 2 == 0 else r * rr) * math.sin(PI * i / n), v + (r if i % 2 == 0 else r * rr) * math.cos(PI * i / n)) for i in range(2 * n + 1)], fino)
        estrela(0, .046, .0125, 8, .0005, .30); estrela(0, .046, .0052, 8, .0003, .5)
        for i in range(7): q = PI / 2 + (i - 3) * .27; estrela(.0345 * math.cos(q), S - .001 + .0345 * math.sin(q), .0019, 4, .00032)
        v = S + .0125; lz([(-.0095, v), (.0095, v), (.0095, v + .0022), (-.0095, v + .0022), (-.0095, v)]); lz([(-.0095, v + .0022), (-.0118, v + .0105), (-.0062, v + .0058), (-.0036, v + .0118), (0, v + .0062), (.0036, v + .0118), (.0062, v + .0058), (.0118, v + .0105), (.0095, v + .0022)])
        v = S - .019; lz([(-.0085, v + .0085), (.0080, v + .0085), (.0040, v + .0052), (.0028, v + .0018), (.0058, v), (-.0058, v), (-.0028, v + .0018), (-.0040, v + .0052), (-.0085, v + .0085)]); lz([(-.0060, v + .0120), (.0046, v + .0145)], .0006); lz([(.0030, v + .0112), (.0072, v + .0122), (.0060, v + .0178), (.0018, v + .0168), (.0030, v + .0112)])
    # soleira e degraus até a margem
    for i in range(5): a.caixa('cantaria', a.tom(0x5a5f68, .1), x - .018 - .0105 * i, y, z - .004 - .0030 * (i + 1) - .012, .0125, .118 + .010 * i, .0165, bisel=.0008)


def azevinhos(a):
    """Dois azevinhos muito velhos, um de cada lado das portas."""
    def fazer(k, m):
        rg = np.random.default_rng(90 + k); fol = []; ax = fuste(m, .70, .062, 0x5e554b, 0x37322d, 90 + k, 6, .15, .46, 1.7, 14, 15, .085)
        for i in range(11): u = .34 + .66 * i / 10; q = i * 2.4 + rg.uniform(-.3, .3); ramo(m, 0x4a433b, ax(u * .92), (math.cos(q), math.sin(q), .42), .34 * rg.uniform(.8, 1.2) * (1.2 - .45 * i / 10), .024, 2 if i % 2 else 1, rg, fol, .8, .05, 2, 'folhagem')
        return fol
    bosque_antigo(a, 'azevinho', 2, fazer, [(PORTA[0] - .040, PORTA[1] + s * .108, PORTA[2] - .010, h) for s, h in ((-1, .150), (1, .162))], 15, (0x1c2f1a, 0x263d22, 0x152613), .27, .22, ('tufo', 'tufo', 'arbusto'), lambda x, y: abs(y - PORTA[1]) > .056)


def _lago(a, fases):
    """O lago escuro e parado, com o reflexo das portas, os troncos afogados e o Vigia na Água."""
    lx, ly, rx, ry, zl = LAGO
    with a.grupo('se:' + '|'.join(fases) + '#lago'):
        n, m = 72, 14; t = np.arange(n) * TAU / n; r = np.linspace(0, 1, m + 1)[:, None]; b = 1.07 + .05 * fbm(xyz(np.cos(t) * 1.6, np.sin(t) * 1.6, 3), 3, 81); X, Y = lx + rx * b * r * np.cos(t), ly + ry * b * r * np.sin(t); C = misto(0x0d161b, 0x1b2a30, np.clip(.4 + .4 * fbm(xyz(X * 7, Y * 7, 1), 2, 82), 0, 1)); C = misto(C, 0x06090c, .7 * suave(X, lx, lx + rx));
        i, j = (g.ravel() for g in np.meshgrid(np.arange(m), np.arange(n), indexing='ij')); k = (j + 1) % n; a.add('polido', np.stack([X, Y, np.full(X.shape, zl)], -1).reshape(-1, 3), np.c_[i * n + j, i * n + n + j, i * n + n + k, i * n + k], C.reshape(-1, 3), np.zeros((n * (m + 1), 2)))
        m, k = 45, 90; u, t = np.meshgrid(np.linspace(-.066, .066, m), np.linspace(0, 1, k)); f = lambda c, w: np.exp(-((np.abs(u) - c) / w) ** 2)   # o ithildin estremece na água
        onda = np.clip(.45 + .75 * np.sin(t * 105 + 5 * fbm(xyz(u * 22, t * 4, 1), 2, 85)), 0, 1) ** 1.5 * suave(t, .0, .03) * (1 - t) ** 1.25; al = onda * np.clip(.62 * f(.043, .0045) + .40 * f(.0225, .0055) * suave(t, .78, .55) + .45 * f(0, .0075) * suave(np.abs(t - .42), .14, .03) + .16 * f(0, .034), 0, 1)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(m - 1), indexing='ij')); a.add('veu', np.stack([lx + rx - .001 - .16 * t, PORTA[1] + u * (1 + .15 * t), np.full(u.shape, zl + .0004)], -1).reshape(-1, 3), np.c_[i * m + j, i * m + m + j, i * m + m + j + 1, i * m + j + 1], np.c_[np.tile((.55, .74, .95), (m * k, 1)), al.ravel()], np.zeros((m * k, 2)))
        a.rochas(a.margem, 0x4d5159)
        for _ in range(9): q, rr = a.r(1.4, 5.0), a.r(.55, .92); px, py = lx + rx * rr * math.cos(q), ly + ry * rr * math.sin(q); h = a.r(.016, .034); a.tubo('folhagem', 0x3b352e, [(px, py, zl - .004), (px + a.r(-.004, .004), py + a.r(-.004, .004), zl + h * .6), (px + a.r(-.010, .010), py + a.r(-.008, .008), zl + h)], .0016, 5, .0004)   # troncos afogados
        for px, py, g, h in ((lx - .06, ly + .055, .6, .030), (lx - .035, ly + .072, 2.4, .022), (lx - .088, ly + .040, 3.6, .024)):   # o Vigia na Água
            s = np.linspace(0, 1, 11); a.tubo('polido', 0x4f6350, np.c_[px + np.cos(g) * h * (.9 * s ** 2 + .25 * np.sin(s * 6)), py + np.sin(g) * h * .9 * s ** 2, zl - .003 + h * (1.55 * s - .75 * s ** 3)], .0024, 7, .0004)
            for rr in (.010, .016): q = np.arange(25) * TAU / 24; a.tubo('polido', 0x30434a, np.c_[px + rr * np.cos(q), py + rr * np.sin(q), np.full(25, zl + .0002)], .00035, 4)


def margem_oeste(a, mt, lago, seco):
    lx, ly, rx, ry, zl = LAGO
    if lago: _lago(a, lago)
    if seco:
        with a.grupo('se:' + '|'.join(seco[::-1]) + '#prado'):   # antes da represa: prado, estrada e o Sirannon
            n, m = 72, 16; t = np.arange(n) * TAU / n; r = np.linspace(0, 1, m + 1)[:, None]; X, Y = lx + rx * 1.36 * r * np.cos(t), ly + ry * 1.36 * r * np.sin(t); ql = 1.36 * r + 0 * X
            # sobe até a borda da saia e mergulha nela
            fundo = np.maximum(mt.T(X, Y) + .004, zl - .0045) + .001; beira = suave(ql, .72, 1.02) * (1 - suave(np.abs(Y - PORTA[1]), .098, .068) * suave(X, -1.03, -.98)); Z = fundo * (1 - beira) + np.maximum(fundo, zl + .0140 + .006 * fbm(xyz(X * 7, Y * 7, 3), 4, 52)) * beira - .024 * suave(ql, 1.20, 1.36); C = misto(0x5f7038, 0x7a7c48, np.clip(.5 + .8 * fbm(xyz(X * 14, Y * 14, 5), 3, 84), 0, 1)); i, j = (g.ravel() for g in np.meshgrid(np.arange(m), np.arange(n), indexing='ij')); k = (j + 1) % n; a.add('relva', np.stack([X, Y, Z], -1).reshape(-1, 3), np.c_[i * n + j, i * n + n + j, i * n + n + k, i * n + k], C.reshape(-1, 3), organico=True)
            def alt(x, y): q = math.hypot((x - lx) / rx, (y - ly) / ry); f = max(float(mt.T(x, y)) + .004, zl - .0045) + .001; b = float(suave(q, .72, 1.02) * (1 - suave(abs(y - PORTA[1]), .098, .068) * suave(x, -1.03, -.98))); return .0016 + f * (1 - b) + max(f, zl + .014 + .006 * float(fbm(xyz(np.array([x * 7]), np.array([y * 7]), 3), 4, 52)[0])) * b
            P = [(-.905, -.12), (-.98, -.125), (-1.07, -.10), (-1.17, -.115), (-1.30, -.15), (-1.42, -.19)]; u = np.linspace(-.6, 5.6, 80); g = np.exp(-((np.linspace(0, 5, 40)[:, None] - u) / .38) ** 2); g /= g.sum(1, keepdims=True); Q = np.c_[g @ np.interp(u, range(6), [p[0] for p in P]), g @ np.interp(u, range(6), [p[1] for p in P])]; rampa(a, [(*p, alt(*p)) for p in Q], .022, 0x7b7a74)
            W = np.array([(-.90 - .52 * u, -.205 + .07 * math.sin(u * 7) + .05 * u) for u in np.linspace(0, 1, 40)]); d = np.gradient(W, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); l = np.c_[-d[:, 1], d[:, 0]] * .0095; z = [alt(*p) + .0004 for p in W]; i = np.arange(39); a.add('agua', np.r_[np.c_[W - l, z], np.c_[W + l, z]], np.c_[i, i + 1, i + 41, i + 40], 0x47707a, np.zeros((80, 2)))


def tochas_de_balin(a):
    """A colônia ocupa poucos cômodos: tochas no Vigésimo Primeiro Salão, em Mazarbul e no Segundo Salão."""
    for x, y, z in ((-.069, -.2, ALTO), (.04, -.15, ALTO), (-.02, -.09, ALTO), (.115, -.12, ALTO), (.235, -.13, ALTO), (.52, -.19, BAIXO), (.60, -.10, BAIXO), (.306, .012, ALTO)): a.caixa('madeira', 0x4a3624, x, y, z, .0022, .0022, .026, bisel=0); a.chama(x, y, z + .025, .012); halo(a, x, y, z + .003, .050, (1., .58, .24), .34)
    for x, y, g in ((-.10, -.235, .3), (-.075, -.215, 1.2), (.0, -.225, .1)): a.caixa('madeira', 0x5b4129, x, y, ALTO, .015, .010, .009, g, bisel=.0006)


def khazad_dum(c):
    a = c.atelie(1419); a.luzes = []; a.tom_absoluto = True; a.fase_base = 'durin' if c.fase in ACESAS else None; a.ladrilho = dict(rocha=.17, reboco=.05, cantaria=.034); viva = c.fase in ACESAS; fases = c.sitio.fases; mt = Montanha(c); lago = [f for f in fases if f.startswith('lago')]; seco = [f for f in fases if f not in lago]; se = lambda *f: a.grupo('se:' + '|'.join(f) + '#k')
    rocha(a, c, mt); saia(a, mt); vigesimo_primeiro(a, viva); escadaria_oeste(a, viva); escadas(a, viva); segundo_salao(a, viva); abismo(a, mt, viva); primeiro_salao(a, viva); grandes_portoes(a, mt, viva); minas(a, viva); azevinhos(a)
    mazarbul(a, viva); margem_oeste(a, mt, lago, seco)
    if viva:
        ponte(a, False)
        with se('integra'): portas_de_durin(a)
    else:
        portas_de_durin(a)
        with se(*(f for f in fases if f not in ('abandonado', 'balin'))): tumulo_de_balin(a)
        with se(*(f for f in fases if f != 'lago-ponte-partida')): ponte(a, False)
        with se('lago-ponte-partida'): ponte(a, True)
        with se('balin'): tochas_de_balin(a)
    return a
