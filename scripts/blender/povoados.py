"""Imladris, Vila dos Hobbits, Isengard, Bri, Esgaroth, Valle, Amon Sûl, Dol Guldur, Argonath, Dol Amroth, Alqualondë,
Vinyamar, Morannon, Himring, Tol Sirion e Pelargir. As posições acompanham src/render/povoados.ts."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU, _triangular
from comum import *
from cidades import salao, rotunda, fonte, lampiao, dock, ruina_de_salao

S, PI = -math.pi / 2, math.pi
FRENTE = lambda x, y, z: np.array([[1., 0, 0, x], [0, 0, -1., y], [0, 1., 0, z], [0, 0, 0, 1.]])   # o eixo Z local passa a apontar para −Y


def orla_de_relva(c, fz, rx, ry, cx=0., cy=0.):
    """O chão modelado passa por cima da emenda da fundação, encosta no relevo do atlas (com o exagero padrão) e mergulha além dela."""
    def g(X, Y): r = np.hypot((X - cx) / rx, (Y - cy) / ry); w = suave(r, .8, 1.); T = 2.5 * c.terreno(X, Y) + .0025; return np.maximum(fz(X, Y) * (1 - w) + T * w, T) - .014 * suave(r, 1.07, 1.13)
    return g


def monte(a, fz, R, sy=1., cx=0., cy=0., verde=(0x5c7038, 0x7d8f48), pedra=0x857e72, na=128, nr=44, lim=(.5, 1.1), mat='relva', r0=0.):
    """Chão modelado: relva nas partes suaves, pedra nas íngremes. Devolve a altura em um ponto."""
    a.relevo(fz, lambda X, Y, Z, g: misto(misto(verde[0], verde[1], np.clip(.5 + fbm(xyz(X * 11, Y * 11, 1), 3), 0, 1)), pedra, suave(g, *lim)), R, na, nr, r0, mat, 1, cx, cy, sy)
    return lambda x, y: float(fz(np.array(float(x)), np.array(float(y))))


def trilha(a, pts, larg, z, cor=0xa89a78, mat='calcamento', n=7, alt=.0012):
    """Caminho assentado no chão z(x, y)."""
    P = np.asarray(pts, float); t = np.linspace(0, len(P) - 1, (len(P) - 1) * n + 1); i = np.arange(len(P)); X, Y = np.interp(t, i, P[:, 0]), np.interp(t, i, P[:, 1])
    for _ in range(4): X[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4; Y[1:-1] = (Y[:-2] + 2 * Y[1:-1] + Y[2:]) / 4
    rampa(a, [(x, y, z(x, y) + alt) for x, y in zip(X, Y)], larg, cor, mat)


def sebe(a, pts, h, esp, z=lambda x, y: 0., cor=0x4f6d32):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / (h * 2.2)))
        for k in range(n):
            t = (k + .5) / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; a.caixa('relva', a.tom(cor, .16), x, y, z(x, y) - h * .15, L / n * 1.12, esp * a.r(.85, 1.15), h * a.r(.95, 1.25), math.atan2(y1 - y0, x1 - x0) + a.r(-.05, .05), bisel=esp * .25, afina=.86)


def penhasco(a, fz, x0, y0, x1, y1, nx, ny, cor=0x86806f, escura=0x5d574d, relva=0x6d7d42, dentro=None):
    """Encosta talhada: camadas horizontais na face e relva nos altos."""
    def fc(X, Y, Z, g):
        cam = .5 + .5 * np.sin(Z * 210 + 5 * fbm(xyz(X * 7, Y * 7, 3), 3)); q = misto(cor, escura, np.clip(.25 * cam + .6 * fbm(xyz(X * 13, Y * 13, Z * 13), 3) + .15, 0, 1)); return misto(q, relva, suave(g, .75, .3) * suave(Z, .015, .05)) if relva is not None else q
    a.grade(fz, fc, x0, y0, x1, y1, nx, ny, 'rocha', dentro)


def mar_de_casas(a, rx, ry, aneis, tam, z, estilo, livre=lambda x, y: True, folga=1.5, cx=0., cy=0., **extra):
    casas(a, [p for i, r in enumerate(aneis) for p in anel_de_casas(a, rx * r, z, tam * (1 if i % 2 else .92), ry / rx, cx, cy, livre=livre, folga=folga)], estilo, **extra)


def mirante(a, x, y, z, r, h, cor, telha, luz=None):
    """Torreão élfico: oito faces, frisos finos, um belvedere aberto em ogivas e telhado de curva suave."""
    n = 8; a0 = PI / 8; a.torno('cantaria', cor, [(r * 1.12, 0), (r, h * .06), (r * .93, h * .97), (r * 1.12, h)], n, x, y, z, facetado=True, a0=a0)
    for f in (.34, .66): a.torno('cantaria', cor, [(r * .97, 0), (r * 1.06, r * .06), (r * .97, r * .14)], n, x, y, z + h * f, facetado=True, a0=a0, tampa=False)
    ap = math.cos(PI / 8); w = r * .3
    for k in range(3):
        for i in range(8):
            q = i * TAU / 8 + PI / 4 * 0; d = r * (.985 - .03 * k) * ap; a.janelas(x + d * math.cos(q) + w * math.sin(q), y + d * math.sin(q) - w * math.cos(q), x + d * math.cos(q) - w * math.sin(q), y + d * math.sin(q) + w * math.cos(q), z + h * (.12 + .32 * k), h * .17, w * 2, w * .8, 'ogiva', cor, luz=luz) if (i + k) % 2 else None
    zb = z + h; R = r * 1.0; hb = r * 1.7
    for i in range(8): q0, q1 = (i - .5) * TAU / 8, (i + .5) * TAU / 8; a.parede_arcos('cantaria', cor, x + R * math.cos(q0), y + R * math.sin(q0), x + R * math.cos(q1), y + R * math.sin(q1), zb, hb, r * .1, 1, vao=.74, alto=.88, ogiva=True)
    a.torno('madeira', 0x8a6a44, [(r * 1.0, 0), (r * 1.2, r * .08), (r * 1.2, r * .16)], n, x, y, zb + hb, facetado=True, a0=a0); t = np.linspace(0, 1, 9); a.torno('telha', telha, [(r * 1.36 * (1 - u) ** 1.55 + r * .03, r * (.1 + 2.3 * u)) for u in t], 16, x, y, zb + hb, liso=True); a.torno('metal', 0xd9b35a, [(r * .05, 0), (r * .11, r * .12), (r * .03, r * .25), (0, r * .75)], 6, x, y, zb + hb + r * 2.35)


# ------------------------------------------------------------------ Imladris
def imladris(c):
    a = c.atelie(1697); P, M, T, W = 0xe6d9ba, 0xf3e9cf, 0x6f7a55, 0x7a5a3a
    c.fundacao(a, .27, .17, .13, relva=0x66803c, rug=.02, borda=.05, cy=.07)
    def fz(X, Y): return .0005 + .03 * suave(Y, .13, .24) * suave(np.abs(X), .3, .08) + .006 * suave(Y, -.05, .0) + .004 * fbm(xyz(X * 9, Y * 9, 2), 3, 4) * suave(np.hypot(X / .1, (Y - .05) / .08), .9, 1.6) - .0015 * suave(np.hypot(X / .27, (Y - .07) / .17), .85, 1.)
    z = monte(a, orla_de_relva(c, fz, .27, .17, 0, .07), .27 * 1.13, .63, 0, .07, (0x4c632e, 0x6a7f3b)); Z = .0065
    kw = dict(estilo='ogiva', curva=.3, moldura=M, contra=False)
    a.caixa('cantaria', P, 0, .045, -.006, .2, .125, .0125); a.caixa('calcamento', 0xcfc4a6, 0, .045, Z - .0002, .196, .121, .0006, bisel=0)
    # corpo central, em dois andares, com alpendre para o vale
    salao(a, 0, .055, Z, .125, .044, .04, 0, P, T, andar=.0165, alt=.75, **kw); a.quatro_aguas('telha', T, 0, .055, Z + .058, .03, .03, .022, curva=.35); mirante(a, 0, .055, Z + .052, .0085, .03, M, T)
    a.parede_arcos('cantaria', M, -.056, .026, .056, .026, Z, .017, .0024, 9, vao=.72, alto=.86, ogiva=True); a.caixa('calcamento', 0xd7ccb0, 0, .0315, Z + .017, .116, .014, .0016, bisel=0)
    a.colunata(M, -.055, .0255, .055, .0255, Z + .0186, .012, .0009, 13, 'madeira'); a.duas_aguas('telha', T, 0, .031, Z + .0306, .118, .016, .006, curva=.25)
    for s in (-1, 1):
        salao(a, s * .078, .012, Z, .088, .03, .029, PI / 2, P, T, andar=.0135, alt=.8, **kw); x = s * .0585
        a.parede_arcos('cantaria', M, x, -.03 if s < 0 else .03, x, .03 if s < 0 else -.03, Z, .0125, .0018, 6, vao=.72, alto=.86, ogiva=True); a.caixa('calcamento', 0xd7ccb0, s * .0605, 0, Z + .0125, .0062, .062, .0012, bisel=0)
        mirante(a, s * .066, .058, Z - .002, .0125, .056 if s < 0 else .068, M, T); mirante(a, s * .078, -.036, Z - .002, .0095, .026, M, T)
        salao(a, s * .142, .082, z(s * .142, .082) + .001, .05, .026, .022, s * .5, P, T, andar=.011, alt=.8, **kw); salao(a, s * .185, .035, z(s * .185, .035) + .001, .04, .022, .017, s * -.9, 0xd8caa6, T, andar=.0085, alt=.85, **kw)
        a.escada(s * .035, -.0255, -.0005, s * .035, -.0165, Z + .0004, .016, M, n=7)
    # o alpendre redondo do Conselho e o Salão do Fogo, voltados para o norte
    rotunda(a, 0, .117, Z + .003, .024, .04, P, T, 'telha', 12, 'ogiva', M)
    # terraços, parapeitos e fontes
    a.colunata(M, -.098, -.0165, -.045, -.0165, Z, .005, .0008, 14); a.colunata(M, .045, -.0165, .098, -.0165, Z, .005, .0008, 14); [a.caixa('cantaria', M, s * .0715, -.0165, Z + .005, .056, .0022, .0009, bisel=0) for s in (-1, 1)]
    fonte(a, 0, .002, Z, .008, M); [fonte(a, s * .12, -.03, z(s * .12, -.03), .006, M) for s in (-1, 1)]
    for x, y in ((-.125, .02), (.14, -.005), (-.165, -.02), (.05, .165)):   # caramanchões
        w = z(x, y); [a.torno('madeira', W, [(.0009, 0), (.0007, .011)], 6, x + .0085 * math.cos(q), y + .0085 * math.sin(q), w, tampa=False) for q in np.arange(6) * TAU / 6]; a.torno('calcamento', 0xd7ccb0, [(.011, 0), (.011, .0012)], 18, x, y, w - .0006); a.coruchéu('telha', T, x, y, w + .011, .0105, .012, 12)
    # a cascata que desce dos penedos do nordeste até o Bruinen
    q = [(.2, .15, .036), (.185, .135, .035), (.176, .124, .018), (.17, .105, .0165), (.163, .085, .015), (.158, .078, .0045), (.166, .03, .004), (.16, -.02, .003), (.172, -.06, .001), (.165, -.11, -.003)]
    a.rochas([(x + s * a.r(.012, .024), y + a.r(-.01, .01), h - .012, a.r(.012, .024)) for x, y, h in q[:6] for s in (-1, 1) for _ in range(2)] + [(.2 + a.r(-.03, .03), .165 + a.r(0, .02), .006, a.r(.025, .04)) for _ in range(9)] + [(x + s * .009, y + a.r(-.02, .02), h - .001, a.r(.003, .007)) for x, y, h in q[5:] for s in (-1, 1) for _ in range(3)], 0x837d72)
    rampa(a, q, .0115, 0x8fc0c8, 'agua'); a.torno('agua', 0xa9d2d6, [(.014, 0), (0, .0005)], 18, .158, .073, .0046)
    # a ponte estreita, sem parapeito, e o caminho que sobe em curvas
    a.ponte(.0485, -.323, .064, -.213, .004, .0085, 3, .014, 0xcabf9f, arqueada=.007, guarda=False, ogiva=True); a.rochas([(x, y, -.006, a.r(.006, .012)) for x, y in ((.038, -.318), (.06, -.33), (.052, -.212), (.078, -.216), (.03, -.225), (.092, -.232))], 0x8a8478)
    trilha(a, [(.064, -.214), (.085, -.17), (.05, -.135), (-.01, -.12), (-.02, -.085), (.0, -.05), (0, -.028)], .009, lambda x, y: max(z(x, y), .0032) + .0012, 0xb9a981)
    for x, y in ((.09, -.168), (.045, -.127), (-.026, -.08), (.012, -.04), (-.012, -.03), (.055, -.21)): lampiao(a, x, y, max(0, z(x, y)), .009, 'luzfria')
    a.arvores([(x, y, z(x, y), a.r(.024, .044)) for x, y in ((a.r(-.255, .255), a.r(-.08, .22)) for _ in range(150)) if math.hypot(x / .26, (y - .07) / .165) < .97 and not (abs(x) < .115 and -.045 < y < .15) and math.hypot(abs(x) - .142, y - .082) > .03 and math.hypot(abs(x) - .185, y - .035) > .024 and abs(x - .165) > .016 and math.hypot(abs(x) - .12, y + .03) > .015 and not (abs(x) < .06 and y < -.02)], ('pinheiro', 'faia', 'carvalho', 'faia', 'betula')); a.arvores([(s * a.r(.02, .1), a.r(-.045, -.025), 0, a.r(.006, .011)) for s in (-1, 1) for _ in range(16)], 'arbusto'); return a


# ------------------------------------------------------------------ Condado
def _disco(m, mat, cor, x, y, z, r, h, n=18):
    with m.em(M=FRENTE(x, y, z)): m.torno(mat, cor, [(r, 0), (r, h)], n)


def _toca(porta, janelas=1, muro=0xeadfbe, luz=False):
    """Smial de meia-largura 1: o outeiro de relva cortado na frente, porta redonda, janelas redondas e chaminé."""
    def f(m):
        H = .74; na, nr = 40, 12; q = np.arange(na) * TAU / na; r = np.linspace(0, 1, nr + 1)[:, None]; X, Y = 1.18 * r * np.cos(q), r * np.sin(q); Z = H * np.maximum(1 - r ** 2.4, 0) ** .62 * np.ones(na) - .03; Y = np.maximum(Y, -.5)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(nr), np.arange(na), indexing='ij')); k = (j + 1) % na
        C = misto(0x5f8036, 0x8aa84c, np.clip(.5 + .8 * fbm(xyz(X * 2.5, Y * 2.5, 1), 3), 0, 1)); m.add('relva', np.stack([X, Y, Z], -1).reshape(-1, 3), np.c_[i * na + j, i * na + na + j, i * na + na + k, i * na + k], C.reshape(na * (nr + 1), -1), organico=True)
        t = np.linspace(PI, 0, 21); F = np.r_[[(-.86, 0)], np.c_[.86 * np.cos(t), .05 + .52 * np.sin(t) ** .8], [(.86, 0)]]; n = len(F); e = np.arange(n - 1); f3 = lambda Q, y: np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]]
        m.add('reboco', f3(F, -.55), _triangular(F), muro); G = F * [1.09, 1.1]; m.add('rustica', np.r_[f3(F, -.55), f3(F, -.6), f3(G, -.6), f3(G, -.42)], np.r_[np.c_[e + n, e + 2 * n, e + 1 + 2 * n, e + 1 + n], np.c_[e + 2 * n, e + 3 * n, e + 1 + 3 * n, e + 1 + 2 * n], np.c_[e, e + n, e + 1 + n, e + 1]], 0xa08d68)
        _disco(m, 'madeira', 0x6b4a2e, 0, -.55, .25, .245, .07, 26); _disco(m, 'reboco', porta, 0, -.6, .25, .2, .035, 26); _disco(m, 'metal', 0xe0b64a, 0, -.635, .25, .026, .03, 8); m.caixa('rustica', 0xb3a47e, 0, -.72, -.03, .5, .22, .06, bisel=0)
        for s in (-1, 1):
            for w in range(janelas):
                x, d = s * (.44 + .22 * w), .105 - .022 * w; _disco(m, 'madeira', 0xf1e7c8, x, -.55, .27, d, .05); _disco(m, 'luz' if luz else 'vao', 0xffc774 if luz else 0x2a2f33, x, -.595, .27, d * .74, .01); m.caixa('madeira', 0xf1e7c8, x, -.607, .27 - d * .74, d * .13, .012, d * 1.48, bisel=0); m.caixa('madeira', 0xf1e7c8, x, -.607, .262, d * 1.48, .012, d * .13, bisel=0)
        m.caixa('rustica', 0xb08a68, .45, .1, H * .55, .15, .15, .4, bisel=.01); m.torno('telha', 0xa8583a, [(.05, 0), (.035, .12)], 8, .45, .1, H * .55 + .4)
        for s in (-1, 1):   # canteiros junto à parede
            for w in range(5): m.esfera('relva', (0xd9604f, 0xe9c14a, 0xc77fc0, 0xf0ead8, 0x7f9a40)[(w + (s > 0)) % 5], s * (.3 + .13 * w), -.7, .03, .06, .055, .06, 6)
    return f


PORTAS = (0x3f7d3a, 0xc2a13a, 0x2f5f8a, 0x9a3b2c, 0x7a4f2c, 0x4f8a86)


def tocas(a, lista):
    """lista: (x, y, z, ang, meia-largura)."""
    for k in range(6):
        Ms = [mat4(x, y, z, g, t) for i, (x, y, z, g, t) in enumerate(lista) if (i * 5 + i // 6) % 6 == k]
        if Ms: a.carimbar(('toca', k), _toca(PORTAS[k], 1 + k % 2, (0xeadfbe, 0xf0e6cc, 0xdcc89a)[k % 3], k % 3 == 0), Ms, [np.full(3, a.r(.93, 1.06)) for _ in Ms])


CONDADO = dict(parede=0xeee3c6, telha=0xb8964f, mat='reboco', mat_teto='palha', alt=.85, curva=.12, moldura=0x7d5a38, soco=0xa39272)


def moinho(a, x, y, z, ang, t):
    with a.em(x, y, z, ang, t):
        a.casa(0, 0, 0, 1.5, 1.1, 1.35, parede=0xe9dcba, telha=0xa9643f, soco=0x9a8c70, moldura=0x7d5a38, andar=.45, alt=.7, enxaimel=0x5e4329); a.casa(1.05, .1, 0, .8, .85, .7, parede=0xdccda6, telha=0xa9643f, soco=0x9a8c70, moldura=0x7d5a38, alt=.7, chamine=False)
        with a.em(M=FRENTE(-.1, -.66, .38)):   # roda d'água
            for w in (0, .22): a.torno('madeira', 0x5e4329, [(.52, w), (.58, w), (.58, w + .035), (.52, w + .035)], 24, tampa=False)
            for k in range(12): b = k * TAU / 12; a.caixa('madeira', 0x6e5033, .53 * math.cos(b), .53 * math.sin(b), 0, .17, .02, .25, b, bisel=0); a.tubo('madeira', 0x5e4329, [(0, 0, .12), (.54 * math.cos(b), .54 * math.sin(b), .12)], .018, 4)
            a.torno('madeira', 0x4b3521, [(.07, -.15), (.07, .3)], 8)
        a.caixa('madeira', 0x6e5033, -.9, -.62, .8, 1.2, .16, .05, bisel=0); [a.caixa('madeira', 0x5e4329, x0, -.62, -.2, .05, .05, 1., bisel=0) for x0 in (-1.4, -.9)]


def vila_dos_hobbits(c):
    a = c.atelie(1601); novo = c.fase == 'mallorn'; hx, hy, rx, ry, cy = .05, .38, .6, .43, .29
    c.fundacao(a, rx, ry, .12, relva=0x6f8f3c, rug=.012, borda=.05, cy=cy)
    def fz(X, Y):
        r = np.hypot(X - hx, (Y - hy) * 1.05); h = .088 * suave(r, .3, .03) ** 1.15 + .012 * suave(r, .46, .2)
        for x, y, q, k in ((-.36, .5, .17, .022), (.42, .52, .16, .02), (-.3, .16, .14, .01), (.44, .22, .13, .008)): h = h + k * suave(np.hypot(X - x, Y - y), q, 0)
        h = h + .003 * fbm(xyz(X * 8, Y * 8, 3), 3, 6); t = np.hypot((X - hx) / .075, (Y - .215) / .03); h = h + (.053 - h) * suave(t, 1.35, .75)   # o terraço do jardim de Bolsão
        return .001 + h * suave(np.hypot(X / rx, (Y - cy) / ry), 1., .88)
    z = monte(a, orla_de_relva(c, fz, rx, ry, 0, cy), rx * 1.13, ry / rx, 0, cy, (0x567030, 0x73893e), na=170, nr=64, lim=(1.2, 2.2))
    # Bolsão: a porta verde, as janelas para o jardim e para o prado, a cerca e o carvalho no alto
    with a.em(hx, .254, .0515, 0, .05):
        _toca(0x3f8a3a, 2, 0xf1e7cd, True)(a)
        for s in (-1, 1):
            with a.em(s * 1.35, .28, .02, s * .35, .62): _toca(0x3f8a3a, 1, 0xf1e7cd, True)(a)
    for s in (-1, 1): sebe(a, [(hx + s * .012, .197), (hx + s * .055, .2), (hx + s * .072, .225)], .0055, .005, z, 0x5d7f36)
    for k in range(26): x, y = hx + a.r(-.06, .06), a.r(.202, .222); abs(x - hx) > .008 and a.esfera('relva', (0xd9604f, 0xe9c14a, 0xe58a2f, 0xf0ead8, 0x8a5fb0)[k % 5], x, y, z(x, y) + .001, a.r(.0018, .003), n=6)
    a.arvores([(hx, .37, z(hx, .37), .058)], 'carvalho', exato=True)
    # Rua do Bolsinho, logo abaixo, e as fileiras de smials
    vias = [[(-.1, -.29), (-.09, -.2), (-.06, -.12), (.02, -.075), (.1, .02), (.11, .09), (.06, .135), (hx, .165), (hx, .222)], [(-.52, .045), (-.36, .01), (-.2, -.06), (-.06, -.12)], [(.02, -.075), (.2, -.06), (.36, .02), (.54, .06)], [(-.24, .19), (-.1, .12), (.11, .09), (.24, .19), (.34, .3)], [(.0, -.262), (-.04, -.2), (-.075, -.16)]]
    for v in vias: trilha(a, v, .0125 if v is not vias[0] else .015, z, 0xb89d6a)
    D = [(np.asarray(v[:-1]) + np.linspace(0, 1, 9)[:-1, None, None] * (np.asarray(v[1:]) - np.asarray(v[:-1]))).reshape(-1, 2) for v in vias]; D = np.concatenate(D)
    longe = lambda x, y, d: np.hypot(D[:, 0] - x, D[:, 1] - y).min() > d
    T = [(x, y, z(x, y) - .001, g, t) for x, y, g, t in ((-.012, .185, -.12, .027), (.05, .178, 0, .001), (.112, .187, .14, .027), (-.075, .165, -.25, .025), (.17, .205, .3, .025), (-.44, .07, .1, .034), (-.36, .052, .0, .032), (-.275, .03, -.15, .034), (-.195, .0, -.3, .031), (-.125, -.045, -.45, .028), (.2, -.015, .12, .032), (.285, .02, .25, .034), (.365, .062, .3, .03), (.45, .088, .15, .034), (-.3, .23, -.1, .035), (-.21, .24, .15, .032), (-.39, .29, -.2, .03), (.3, .37, .35, .034), (.41, .33, .1, .032), (-.12, .22, -.5, .027), (-.33, .42, .1, .034), (.42, .46, .1, .032)) if t > .01]
    if novo: T += [(x, .148, z(x, .148) - .001, 0, .02) for x in (.155, .2)]   # a Rua Nova, feita depois do expurgo
    tocas(a, T)
    # casas baixas de palha, o moinho e a ponte do Água
    Q = [(-.17, -.19, .3, .03), (-.045, -.235, .1, .028), (.045, -.17, -.1, .03), (.13, -.165, .15, .029), (.225, -.135, .2, .031), (-.28, -.13, -.35, .03), (-.38, -.075, -.3, .031), (.335, -.085, .35, .03), (.44, -.03, .2, .029), (-.14, -.135, .5, .024), (.17, -.225, .1, .027), (-.49, -.01, -.2, .028)]
    casas(a, [(x, y, max(z(x, y), 0) if math.hypot(x / rx, (y - cy) / ry) < 1 else 0, g, t) for x, y, g, t in Q], 'norte', andares=(1,), prop=(1.35, 1.8), **CONDADO); moinho(a, .012, -.273, 0, -.27, .02)
    a.ponte(-.114, -.342, -.088, -.246, .0035, .013, 3, .012, 0xb9a988, 'rustica', arqueada=.005)
    # hortas cercadas, sebes e a Grande Quinta
    for x, y, g, w, d in ((-.36, .13, .2, .1, .06), (.21, .075, .1, .07, .05), (-.44, .16, .1, .06, .07), (.5, .19, -.2, .07, .08), (-.18, .33, .3, .07, .06), (.33, .16, .25, .07, .05)):
        C = [(x + math.cos(g) * u - math.sin(g) * v, y + math.sin(g) * u + math.cos(g) * v) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2 + .012))]; sebe(a, C, .0045, .005, z)
        for k in range(8):
            v = (k + .8) / 9 * d - d / 2
            for u in np.arange(-w / 2 + .008, w / 2 - .006, .0075): X, Y = x + math.cos(g) * u - math.sin(g) * v, y + math.sin(g) * u + math.cos(g) * v; a.caixa('relva', (0x7da33f, 0xb9a23e, 0x55803a, 0x9c6b3a)[k % 4], X, Y, z(X, Y) - .0006, .0068, .0032, .0022, g, bisel=0)
    # Campo da Festa
    px, py = .27, .12
    if novo: a.arvores([(px, py, z(px, py), .07)], 'mallorn', tom=0xe0b84a, exato=True)
    else:
        a.arvores([(px, py, z(px, py), .066)], 'carvalho', exato=True)
        for k, (x, y, t) in enumerate(((.225, .148, .013), (.245, .165, .01), (.305, .15, .012), (.318, .118, .009), (.232, .1, .009))):   # os pavilhões do aniversário
            w = z(x, y); n = 10; r = np.arange(n) * TAU / n; cc = [(0xf3ead2, 0xd24d3e, 0xe3b23c, 0x4f86b0)[k % 4], 0xf6f0e0]
            for i in range(n):
                q = [r[i], r[(i + 1) % n]]; b = [(x + t * math.cos(u), y + t * math.sin(u), w + t * .62) for u in q]; a.add('tecido', b + [(x, y, w + t * 1.5)], [(0, 1, 2)], cc[i % 2]); a.add('tecido', [(p[0], p[1], w) for p in b] + b[::-1], [(0, 1, 2, 3)], cc[(i + 1) % 2])
            a.bandeira(x, y, w + t * 1.45, t * .8, 0xd24d3e)
        for k in range(5): a.caixa('madeira', 0xa77c4a, .25 + .012 * k, .098 + .004 * k, z(.25, .098) - .0002, .004, .02, .0022, .3, bisel=0)
        for k in range(10): q = k * TAU / 10; x, y = px + .038 * math.cos(q), py + .034 * math.sin(q); lampiao(a, x, y, z(x, y), .009)
    lv = lambda x, y: longe(x, y, .016) and all(math.hypot(x - p[0], y - p[1]) > p[4] * 1.35 for p in T) and all(math.hypot(x - p[0], y - p[1]) > .036 for p in Q) and math.hypot(x - hx, y - .23) > .085 and math.hypot(x - px, y - py) > .062 and math.hypot(x - .02, y + .27) > .04
    a.arvores([(x, y, z(x, y), a.r(.016, .034)) for x, y in ((a.r(-.56, .56), a.r(-.12, .7)) for _ in range(330)) if math.hypot(x / rx, (y - cy) / ry) < .97 and lv(x, y)], ('carvalho', 'pomar', 'pomar', 'arbusto', 'arbusto', 'faia', 'betula')); a.arvores([(x + a.r(-.004, .004), y + a.r(-.004, .004), z(x, y), a.r(.012, .017)) for x, y in ((-.47 + .022 * i, .345 + .022 * j) for i in range(5) for j in range(5)) if lv(x, y)], 'pomar'); return a


# ------------------------------------------------------------------ Isengard
def orthanc(a, h, luz):
    """Quatro pilares de muitas faces, fundidos em um só, que se abrem em pontas junto ao topo."""
    N, B = 0x24262b, 0x2f3238; k = h / .2
    a.torno('polido', B, [(.062 * k, -.006), (.06 * k, .004), (.052 * k, .006), (.05 * k, .012), (.046 * k, .014)], 8, facetado=True, a0=PI / 8); a.torre_quadrada(0, 0, .01 * k, .048 * k, .128 * k, PI / 4 * 0, N, 'polido', teto='nada', janela='ogiva', luz=luz, andar=.022 * k, det=B, talude=1.05, moldura=0x40444c)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = math.atan2(sy, sx); x, y = sx * .0225 * k, sy * .0225 * k; sec = [(.0185, .008, 0.), (.0168, .05, 0.), (.0152, .1, 0.), (.0142, .135, .0012), (.0128, .152, .0035), (.0092, .172, .0085), (.0052, .188, .0125), (.0006, .206, .0145)]
            for (r0, z0, d0), (r1, z1, d1) in zip(sec, sec[1:]):
                n = 6; i = np.arange(n); j = (i + 1) % n; u = i * TAU / n + q
                V = np.r_[np.c_[x + k * (d0 * math.cos(q) + r0 * np.cos(u)), y + k * (d0 * math.sin(q) + r0 * np.sin(u)), np.full(n, z0 * k)], np.c_[x + k * (d1 * math.cos(q) + r1 * np.cos(u)), y + k * (d1 * math.sin(q) + r1 * np.sin(u)), np.full(n, z1 * k)]]; a.add('polido', V, np.c_[i, j, j + n, i + n], N)
            for f in (.05, .1): a.torno('polido', B, [(.0165 * k, 0), (.0182 * k, .001 * k), (.0182 * k, .0028 * k), (.0155 * k, .004 * k)], 6, x, y, f * k, facetado=True, a0=q, tampa=False)
    a.caixa('polido', B, 0, 0, .137 * k, .05 * k, .05 * k, .0035 * k); a.caixa('polido', 0x4a4e57, 0, 0, .1405 * k, .036 * k, .036 * k, .0008 * k, bisel=0)   # o piso entre as pontas
    a.escada(.082 * k, 0, 0, .036 * k, 0, .022 * k, .016 * k, B, 'polido', n=27); a.portal(.0265 * k, 0, .022 * k, .009 * k, .013 * k, .005 * k, PI / 2, B, 'polido', folhas=0x17181b, mat_folhas='metal', ogiva=True, torres=False); a.caixa('polido', B, .031 * k, 0, .046 * k, .009 * k, .014 * k, .0018 * k, bisel=0); a.janelas(.0262 * k, -.005 * k, .0262 * k, .005 * k, .048 * k, .01 * k, .01 * k, .0045 * k, 'ogiva', 0x40444c, luz=luz)


def isengard(c):
    a = c.atelie(2759); f = c.fase; jardim, agua = f == 'jardim', f == 'inundada'; P, E = (0x8e897d, 0x77736a) if jardim else (0x6d6a64, 0x57544f); R = .62
    c.fundacao(a, .67, .67, .34, relva=0x71803f if jardim else 0x6f6c4a, rocha=0x77726a, rug=.03, borda=.02)
    piso(a, 'relva' if jardim else 'solo' if False else 'calcamento', 0x6f8b3f if jardim else 0x57564f if agua else 0x6a645a, R, R, .001)
    def queda(i): return a.r(.0, .8) if agua and a.r() < .72 else 1.
    n = 44; g = .085; an = np.linspace(S + g, S + TAU - g, n + 1)   # o anel: parede de rocha, mais alta que qualquer muro de cidade
    for i, (b, e) in enumerate(zip(an, an[1:])):
        q = queda(i); m = (b + e) / 2; L = R * (e - b); h = .062 * a.r(.94, 1.06)
        if q > .9:
            with a.em(R * math.cos(m), R * math.sin(m), -.006, m + PI / 2):
                V = np.array([(sx * L * .505, y, zz) for sx in (-1, 1) for y, zz in ((-.034, 0), (-.026, h * .45), (-.019, h), (.014, h * 1.02), (.018, h * .6), (.026, 0))]); j = np.arange(5); a.add('rocha', V, np.c_[j, j + 6, j + 7, j + 1], a.tom(P, .06)); a.add('rocha', V, [(0, 1, 2, 3, 4, 5)[::-1], (6, 7, 8, 9, 10, 11)], P); a.ameias('rustica', E, -L / 2, -.0175, L / 2, -.0175, h, .0045, .003); a.caixa('rustica', E, a.r(-.02, .02), -.027, 0, .012, .014, h * .96, bisel=.001, afina=.75)
                if not jardim or i % 2: [a.caixa('vao', 0x14161a, sx * L * .28, .0205, zz, .0045, .006, .0075, bisel=0) for sx in (-1, 0, 1) for zz in (.012, .03)]; f == 'saruman' and i % 3 == 0 and a.caixa('luz', (1, .5, .18), 0, .0215, .012, .003, .006, .005, bisel=0)
        else: a.rochas([(R * math.cos(m) + a.r(-.045, .045), R * math.sin(m) + a.r(-.045, .045), -.004, a.r(.014, .034)) for _ in range(9)], P); q > .3 and a.muralha([(R * math.cos(b), R * math.sin(b)), (R * math.cos(e), R * math.sin(e))], -.004, h, .036, P, 'rustica', queda=lambda _: q)
    if agua: a.rochas([(a.r(-.1, .1), -R + a.r(-.05, .05), -.004, a.r(.012, .03)) for _ in range(34)], P); [a.torre(s * .058, -R, -.006, .024, h, P, 'rustica', teto='nada') for s, h in ((-1, .04), (1, .065))]
    else: a.portal(0, -R, -.002, .038, .046, .06, 0, P, 'rustica', folhas=0x2d2b2a, mat_folhas='metal', aberto=jardim, janela='reta', luz=None if jardim else 'luz')
    orthanc(a, .2, None if jardim else 'luz')
    for k in range(4 if not jardim else 8):   # caminhos retos até a torre
        q = S + k * TAU / (4 if not jardim else 8); d = np.array([math.cos(q), math.sin(q)])
        if agua: continue
        rampa(a, [(*(d * r), .0024) for r in (.075, .3, .575)], .02, 0xb8ad93 if jardim else 0x7f796d)
        for r in np.arange(.12, .57, .032):
            for s in (-1, 1):
                x, y = d * r + s * .0165 * np.array([-d[1], d[0]])
                if jardim: a.arvores([(x, y, .002, a.r(.03, .038))], ('carvalho', 'faia', 'laburno'))
                else: a.torno('metal', 0x3b3a3a, [(.0022, 0), (.0018, .011), (.0024, .012)], 6, x, y, .001); r > .13 and a.tubo('metal', 0x2c2b2b, [(x, y, .0105), (x - d[0] * .016, y - d[1] * .016, .0065), (x - d[0] * .032, y - d[1] * .032, .0105)], .0006, 3)
    if jardim:
        a.torno('cantaria', 0xa59f8e, [(.1, .001), (.1, .004), (.095, .004)], 48, -.27, .11, 0, tampa=False, sy=.7); a.torno('agua', 0x5f97a3, [(.096, .0032), (0, .0034)], 48, -.27, .11, 0, tampa=False, sy=.7); [fonte(a, .27 * math.cos(q), .27 * math.sin(q), .001, .012) for q in (.39, 2 * PI - .39, PI + .39)]
        casas(a, [(r * math.cos(q), r * math.sin(q), .001, q + PI / 2, .03) for q in np.arange(26) * TAU / 26 + .12 for r in (.545,) if abs(math.sin(q) + 1) > .03], 'gondor', andares=(1, 2)); a.arvores([(r * math.cos(q), r * math.sin(q), .001, a.r(.024, .042)) for r, q in ((a.r(.12, .5), a.r(0, TAU)) for _ in range(300)) if abs(math.sin(4 * q)) * r > .11 and math.hypot(r * math.cos(q) + .27, (r * math.sin(q) - .11) / .7) > .115], ('carvalho', 'faia', 'pomar', 'laburno'))
    elif f == 'saruman':
        for k in range(64):   # as bocas dos poços: cúpulas baixas, fumaça e fogo
            r, q = a.r(.13, .53), a.r(0, TAU)
            if abs(math.sin(2 * q)) * r < .05: continue
            x, y, t = r * math.cos(q), r * math.sin(q), a.r(.008, .0145); a.torno('rustica', 0x4c4843, [(t * 1.15, 0), (t, t * .35), (t * .75, t * .8), (t * .35, t * 1.05), (t * .32, t * 1.2)], 12, x, y, .001, liso=True, tampa=False); a.torno('luz', (1, .45, .14), [(t * .33, t * 1.06), (0, t * 1.06)], 10, x, y, .001, tampa=False); a.caixa('vao', 0x120d0a, x + t * 1.02 * math.cos(q + PI), y + t * 1.02 * math.sin(q + PI), .001, t * .5, t * .4, t * .55, q + PI / 2, bisel=0)
        casas(a, [(r * math.cos(q), r * math.sin(q), .001, q + PI / 2 + a.r(-.2, .2), a.r(.026, .036)) for q in np.arange(34) * TAU / 34 for r in (.55, .5) if abs(math.sin(q) + 1) > .03 and a.r() < .7], 'sombrio', andares=(1, 2), luz='luz')
        for k in range(16): r, q = a.r(.2, .5), a.r(0, TAU); x, y = r * math.cos(q), r * math.sin(q); a.caixa('madeira', 0x4b3a2a, x, y, .001, .012, .008, .003, a.r(0, 3)); [a.tubo('madeira', 0x5c452f, [(x - .008, y + .002 * j, .005 + .002 * (j % 2)), (x + .008, y + .002 * j, .005 + .002 * (j % 2))], .0011, 5) for j in range(-2, 3)]
        a.arvores([(.7 * math.cos(q), .7 * math.sin(q), -.002, a.r(.02, .034)) for q in np.linspace(0, TAU, 26)], 'morta')
    else:
        a.torno('agua', 0x4f7480, [(R * .985, .007), (0, .0072)], 90, tampa=False)
        for k in range(120): r, q = a.r(.09, .58), a.r(0, TAU); a.caixa('madeira', a.tom(0x54412e, .2), r * math.cos(q), r * math.sin(q), .0062, a.r(.006, .018), a.r(.0015, .004), .0018, a.r(0, 3), bisel=0)
        for k in range(26): r, q = a.r(.14, .5), a.r(0, TAU); t = a.r(.008, .013); a.torno('rustica', 0x4c4843, [(t * 1.15, 0), (t, t * .5), (t * .6, t * .95), (t * .3, t * 1.1)], 10, r * math.cos(q), r * math.sin(q), .001, liso=True)
        ps = [(.5 * math.cos(q), .5 * math.sin(q), .001, .036, .028, .024, q) for q in a.rng.uniform(0, TAU, 14)]; [a.casa_ruina(*p, 0x5a5650) for p in ps]; a.arvores([(r * math.cos(q), r * math.sin(q), -.003, a.r(.034, .058)) for r, q in ((a.r(.68, .86), a.r(-.9, 4.1)) for _ in range(90))], ('carvalho', 'faia', 'pinheiro', 'carvalho'), exato=False)
    return a


# ------------------------------------------------------------------ Bri
def bri(c):
    a = c.atelie(1300); hx, hy = .32, .18; cx, cy, rx, ry = .12, .05, .5, .42
    c.fundacao(a, .66, .52, .2, relva=0x748a40, rug=.012, borda=.05, cx=.16, cy=.08)
    def fz(X, Y):
        r = np.hypot(X - hx, Y - hy); q = np.hypot((X - cx) / rx, (Y - cy) / ry); an = np.arctan2((Y - cy) / ry, (X - cx) / rx) % TAU; cerca = suave(an, 1.8, 1.98) * suave(an, 5.9, 5.7); fosso = .006 * np.exp(-((q - 1.045) / .022) ** 2) * cerca; h = .092 * suave(r, .32, .04) + .0025 * fbm(xyz(X * 8, Y * 8, 5), 3, 6) + .007 * np.exp(-((q - .985) / .02) ** 2) * cerca; return .0075 + h * suave(np.hypot((X - .16) / .66, (Y - .08) / .52), 1., .9) - fosso
    z = monte(a, orla_de_relva(c, fz, .66, .52, .16, .08), .66 * 1.13, .52 / .66, .16, .08, (0x566d31, 0x72833f), na=190, nr=72, lim=(.9, 1.6)); W, So = PI + .03, S - .3
    el = lambda q, k=1.: (cx + rx * k * math.cos(q), cy + ry * k * math.sin(q)); pw, ps = el(W), el(So)
    # a sebe sobre o aterro, aberta nos dois portões da Estrada
    for b, e in ((1.92, W - .075), (W + .075, So + TAU - .085), (So + TAU + .085, 5.75)): sebe(a, [el(q, .985) for q in np.linspace(b, e, max(3, int((e - b) * 13)))], .0125, .0125, z, 0x47632d)
    for (x, y), g in ((pw, -PI / 2 + .05), (ps, -.24)):
        a.caixa('rustica', 0x9c8f76, x, y, z(x, y) - .001, .034, .03, .0035, g, bisel=0)
        with a.em(x, y, z(x, y) + .002, g):
            for s in (-1, 1): a.caixa('rustica', 0xa89b82, s * .019, 0, -.003, .007, .008, .022)
            [a.caixa('madeira', 0x5b4129, s * .0078, 0, 0, .0145, .0018, .0145, bisel=0) for s in (-1, 1)]; a.caixa('madeira', 0x4a3522, 0, 0, .0165, .046, .005, .0025); a.casa(s := .034, .02, -.002, .02, .016, .013, 0, 0xcfc3a6, 0x8a6a40, 'rustica', alt=.7)
    inn = (-.02, -.03); vias = [[(pw[0] - .1, pw[1] - .01), pw, (-.26, .025), (-.13, -.035), (-.02, -.085), (.09, -.15), (.07, -.27), ps, (ps[0] - .03, ps[1] - .09)], [(-.02, -.085), (.08, -.045), (.16, .03), (.17, .14), (.14, .26)], [(-.13, -.035), (-.13, .09), (-.05, .2), (.06, .29)], [(.09, -.15), (.24, -.12), (.38, -.13), (.48, -.09)], [(-.13, .09), (0, .1), (.16, .03)]]
    for i, v in enumerate(vias): trilha(a, v, .019 if i == 0 else .012, z, 0xb3a07a if i == 0 else 0xa79670)
    D = np.concatenate([(np.asarray(v[:-1]) + np.linspace(0, 1, 13)[:-1, None, None] * (np.asarray(v[1:]) - np.asarray(v[:-1]))).reshape(-1, 2) for v in vias]); H = []
    def cabe(x, y, d): return np.hypot(D[:, 0] - x, D[:, 1] - y).min() > .012 + d * .55 and all(math.hypot(x - p[0], y - p[1]) > (d + p[4]) * .8 for p in H) and math.hypot((x - cx) / rx, (y - cy) / ry) < .93 and not (abs(x - inn[0]) < .062 and -.055 < y < .075)
    for v in vias:   # casas de pedra de frente para as ruas
        for (x0, y0), (x1, y1) in zip(v, v[1:]):
            L = math.hypot(x1 - x0, y1 - y0); g = math.atan2(y1 - y0, x1 - x0)
            for t in np.arange(.5, max(1, L // .043)) / max(1, L // .043):
                for s in (-1, 1):
                    d = a.r(.027, .034); k = s * (.0125 + d * .62) * a.r(1.05, 1.35); x, y = x0 + (x1 - x0) * t - math.sin(g) * k, y0 + (y1 - y0) * t + math.cos(g) * k
                    if cabe(x, y, d) and z(x, y) < .05: H.append((x, y, z(x, y) - .0008, g + (0 if s > 0 else PI) + a.r(-.08, .08), d))
    for _ in range(900):
        x, y, d = a.r(-.36, .56), a.r(-.33, .44), a.r(.024, .031)
        if len(H) < 118 and cabe(x, y, d * 1.25) and z(x, y) < .035: H.append((x, y, z(x, y) - .0008, a.r(0, TAU), d))
    casas(a, H, 'norte', andares=(1, 1, 2), prop=(1.1, 1.6), parede=0xc4b797, telha=0x9a7a48, mat_teto='palha', alt=.8, moldura=0x6e5236, soco=0x8d8269, curva=.1)
    # as tocas dos hobbits na encosta (Staddle fica do outro lado)
    TT = [(hx + r * math.cos(q), hy + r * math.sin(q), q + PI / 2, .024) for r, n, d in ((.2, 9, 0), (.145, 6, .14)) for q in np.linspace(PI + .1 + d, TAU - .55, n)]; tocas(a, [(x, y, z(x, y) - .006, g, t) for x, y, g, t in TT if np.hypot(D[:, 0] - x, D[:, 1] - y).min() > .03 and all(math.hypot(x - p[0], y - p[1]) > .04 for p in H)])
    # O Pônei Empinado: três andares, duas alas para trás, o arco para o pátio e a tabuleta
    k = dict(parede=0xe6d8b4, telha=0x9c5a3a, soco=0x8d8269, moldura=0x6e5236, enxaimel=0x5a4028, luz='luz', andar=.0135); w = z(*inn) - .0005
    a.casa(inn[0], inn[1], w, .078, .032, .042, alt=.75, **k)
    for s in (-1, 1): a.casa(inn[0] + s * .027, inn[1] + .043, w, .056, .024, .029, PI / 2, alt=.8, **k)
    a.caixa('vao', 0x17130f, inn[0], inn[1] - .0164, w, .0105, .0012, .012, bisel=0); a.parede_arcos('cantaria', 0xb7a888, inn[0] - .008, inn[1] - .0172, inn[0] + .008, inn[1] - .0172, w, .0155, .0018, 1, vao=.7, alto=.85); a.tubo('madeira', 0x4a3522, [(inn[0] + .014, inn[1] - .017, w + .019), (inn[0] + .014, inn[1] - .026, w + .0195)], .0006, 4); a.caixa('madeira', 0xe9e2cc, inn[0] + .014, inn[1] - .0235, w + .0125, .0008, .0055, .006, bisel=0); a.caixa('madeira', 0x5b4129, inn[0], inn[1] + .072, w, .034, .012, .01); a.duas_aguas('palha', 0x9a7a48, inn[0], inn[1] + .072, w + .01, .034, .012, .007)
    lv = lambda x, y: np.hypot(D[:, 0] - x, D[:, 1] - y).min() > .016 and all(math.hypot(x - p[0], y - p[1]) > .034 for p in H) and all(math.hypot(x - p[0], y - p[1]) > .034 for p in TT) and not (abs(x - inn[0]) < .055 and -.055 < y < .075)
    a.arvores([(x, y, z(x, y), a.r(.018, .036)) for x, y in ((a.r(-.4, .68), a.r(-.36, .5)) for _ in range(420)) if math.hypot((x - .16) / .66, (y - .08) / .52) < .95 and lv(x, y) and abs(math.hypot((x - cx) / rx, (y - cy) / ry) - 1.02) > .045], ('carvalho', 'faia', 'pomar', 'arbusto', 'betula')); return a


# ------------------------------------------------------------------ Esgaroth e Valle
def esgaroth(c):
    a = c.atelie(2941); fim = c.fase == 'queimada'; A, B, F = 0x8a6a45, 0x6b4f33, .0165; X, Y = .31, .25; C = 0x2a2522
    praca = lambda x, y: abs(x) < .052 and abs(y) < .047; canais = lambda x, y: abs(x) < .009 and y < -.04 or abs(y - .0) < .009 and x > .045
    def estacas(n, cor, z1): a.carimbar(('estaca', str(cor)), lambda m: m.torno('madeira', cor, [(1, 0), (.86, 1)], 6), [mat4(x, y, -.03, a.r(0, 3), .0026, None, .03 + (z1() if callable(z1) else z1)) for x, y in n])
    g = [(x, y) for x in np.arange(-X + .008, X, .0245) for y in np.arange(-Y + .008, Y, .0245)]
    if fim:
        for p in range(3): estacas([(x + a.r(-.004, .004), y + a.r(-.004, .004)) for x, y in g if a.r() < .28 and not praca(x, y)], (C, 0x3a322c, 0x1d1a18)[p], lambda: a.r(.001, .017))
        for _ in range(46): x, y = a.r(-.29, .29), a.r(-.23, .23); w = a.r(.02, .05); a.caixa('madeira', a.tom(C, .3), x, y, a.r(.004, .013), w, w * a.r(.4, .9), .0014, a.r(0, .4), bisel=0)
        for _ in range(90): q = a.r(0, TAU); r = a.r(.02, .42); a.caixa('madeira', a.tom(C, .4), r * math.cos(q), r * .8 * math.sin(q), -.0008, a.r(.006, .02), a.r(.0012, .004), .0014, a.r(0, 3), bisel=0)
        for _ in range(16): x, y = a.r(-.27, .27), a.r(-.2, .2); [a.tubo('madeira', C, [(x + sx * .012, y + sy * .008, .006), (x + sx * .012 + a.r(-.004, .004), y + sy * .008, a.r(.016, .034))], .0012, 4) for sx in (-1, 1) for sy in (-1, 1)]
        for x in np.arange(-.62, -.4, .02): [a.caixa('madeira', B, x, s * .0075, -.03, .0028, .0028, .045, bisel=0) for s in (-1, 1)]; a.caixa('madeira', A, x + .01, 0, .0135, .021, .018, .0018, bisel=0)
        [a.navio(x, y, 0, q, .032, 'pesca', velas=False) for x, y, q in ((-.4, .12, .5), (-.45, -.1, 2.), (-.36, -.24, .2), (-.5, .05, 1.1))]; a.casa(-.66, .04, .003, .04, .026, .018, .4, 0x8a6a45, 0xa88a50, 'madeira', 'palha', alt=.8); return a
    estacas([p for p in g if not praca(*p) and not canais(*p)], B, F - .003)
    T = [(x0, y0, x1, y1) for x0, y0, x1, y1 in ((-X, -Y, -.009, -.047), (.009, -Y, X, -.047), (-X, -.047, -.052, .047), (.052, -.047, X, -.009), (.052, .009, X, .047), (-X, .047, X, Y))]   # o tablado, partido pelos canais
    for x0, y0, x1, y1 in T:
        a.caixa('madeira', B, (x0 + x1) / 2, (y0 + y1) / 2, F - .004, x1 - x0, y1 - y0, .0034, bisel=0); n = max(1, round((x1 - x0) / .0125)); w = (x1 - x0) / n
        for k in range(n): a.caixa('madeira', a.tom(A, .12), x0 + w * (k + .5), (y0 + y1) / 2, F - .0008, w * .95, y1 - y0, .001, bisel=0)
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): L = math.hypot(q[0] - p[0], q[1] - p[1]); m = max(2, int(L / .014)); [a.caixa('madeira', B, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, F, .0013, .0013, .0048, bisel=0) for t in np.linspace(.02, .98, m)]
    for x, y, g0, L in ((0, -.09, 0, .024), (0, -.19, 0, .024), (.11, 0, PI / 2, .024), (.22, 0, PI / 2, .024)): a.ponte(x - L / 2 * math.cos(g0), y - L / 2 * math.sin(g0), x + L / 2 * math.cos(g0), y + L / 2 * math.sin(g0), F + .0004, .013, 1, .006, A, 'madeira', arqueada=.0035, pilar=False)
    H = []; ok = lambda x, y, d: all(not (abs(x) < .052 + d * .7 + .012 and abs(y) < .047 + d * .6 + .012) for _ in (0,)) and not (abs(x) < .009 + d * .85 and y < 0) and not (abs(y) < .009 + d * .8 and x > 0) and not (abs(x) < .085 and .05 < y < .185) and not (abs(y) < .016 + d * .5 and x < 0) and abs(x) < X - d * .85 and abs(y) < Y - d * .7
    ys = [-.222, -.174, -.128, -.08, -.034, .035, .08, .126, .172, .22]
    for j, y in enumerate(ys):
        x = -X + .03
        while x < X - .02:
            d = a.r(.0265, .034)
            if ok(x, y, d) and a.r() < .95: H.append((x, y + a.r(-.003, .003), F, (0 if j % 2 else PI) + (PI / 2 if a.r() < .22 else 0) + a.r(-.03, .03), d))
            x += d * a.r(1.35, 1.6)
    casas(a, H, 'rohan', andares=(1, 2, 2, 1), prop=(1.05, 1.5), parede=0x94744c, telha=0x9d8348, luz=None, alt=.9, enxaimel=0x4c3420, moldura=0xc7ad7a)
    # salão do Mestre, com o cais e a escada para a praça das águas
    k = dict(mat='madeira', mat_teto='palha', soco=0x6b4f33, moldura=0xd8b266, enxaimel=0x4c3420, curva=.14)
    a.casa(0, .13, F, .125, .052, .036, parede=0xa07c4e, telha=0xc09a4e, alt=.95, andar=.018, **k); [a.casa(s * .05, .108, F, .046, .03, .03, PI / 2, parede=0x94744c, telha=0xb7924e, alt=.95, andar=.015, chamine=False, **k) for s in (-1, 1)]; a.torre_quadrada(0, .13, F + .05, .018, .03, 0, 0x94744c, 'madeira', teto='piramide', telha=0xc09a4e, mat_teto='palha', altura_teto=1.7, janela='reta')
    [a.caixa('madeira', 0x5a3d24, x, .082, F, .0028, .0028, .021, bisel=0) for x in np.linspace(-.032, .032, 6)]; a.duas_aguas('palha', 0xb7924e, 0, .09, F + .021, .075, .024, .011)
    for s in (-1, 1): a.bandeira(s * .068, .078, F, .036, 0x2f6078)
    a.caixa('madeira', A, 0, .053, .004, .05, .014, .0016, bisel=0); [a.escada(s * .02, .046, .0055, s * .02, .058, F, .009, A, 'madeira', n=6) for s in (-1, 1)]; [a.lampiao if False else lampiao(a, x, y, F, .012) for x in (-.058, .058) for y in (-.052, .052)]; [a.navio(x, y, 0, q, .034, 'pesca', velas=False) for x, y, q in ((-.022, .008, .3), (.024, -.014, 2.1), (-.005, -.03, 1.2))]
    for k in range(9): x = -.044 + .011 * k; a.caixa('madeira', a.tom(0x9c7a4e), x, -.056, F, .008, .006, .0045); a.duas_aguas('tecido', (0xc65a43, 0xe0b64a, 0x4f86a0)[k % 3], x, -.056, F + .0055, .009, .008, .003) if abs(x) > .012 else None
    # a ponte de madeira para a margem oeste e a sua guarita
    a.caixa('madeira', A, -.47, 0, F - .002, .325, .021, .0024, bisel=0); [a.caixa('madeira', B, x, s * .0085, -.03, .003, .003, .053, bisel=0) for x in np.arange(-.625, -.312, .0195) for s in (-1, 1)]; [a.caixa('madeira', B, -.47, s * .0085, F + .004, .325, .0011, .0011, bisel=0) for s in (-1, 1)]
    for x, h in ((-.325, .034), (-.615, .026)): [a.torre_quadrada(x, s * .018, F - .012, .0135, h + .012, 0, 0x8a6a45, 'madeira', teto='piramide', telha=0x9d8348, mat_teto='palha', janela='reta', altura_teto=1.2) for s in (-1, 1)]; a.caixa('madeira', 0x5a3d24, x, 0, F + .022, .009, .03, .006)
    for x, y, g0, L in ((.31, -.12, -PI / 2, .055), (.31, .14, -PI / 2, .06), (-.16, -.25, PI, .055), (.16, -.25, PI, .06), (.12, .25, 0, .05), (-.14, .25, 0, .055)):   # trapiches
        with a.em(x, y, 0, g0): a.caixa('madeira', A, 0, L / 2, F - .008, .013, L, .0018, bisel=0); [a.caixa('madeira', B, s * .0055, t, -.03, .0024, .0024, .043, bisel=0) for s in (-1, 1) for t in np.arange(.008, L, .015)]; a.navio(.016, L * .6, 0, PI / 2, .046, 'pesca', 0xe6d7b0); a.navio(-.016, L * .45, 0, PI / 2, .036, 'pesca', velas=False)
    [a.navio(x, y, 0, q, t, 'pesca', v) for x, y, q, t, v in ((.42, .05, .7, .055, 0xe6d7b0), (.37, -.31, 2.2, .05, 0xd9b98a), (-.4, .27, -.6, .05, 0xe6d7b0), (-.42, -.2, 1.4, .045, 0xd9b98a))]; a.casa(-.665, .035, .003, .045, .028, .02, .3, 0x94744c, 0x9d8348, 'madeira', 'palha', alt=.9); a.casa(-.68, -.03, .003, .036, .025, .016, -.2, 0x94744c, 0x9d8348, 'madeira', 'palha', alt=.9); return a


def valle(c):
    a = c.atelie(2770); ruina = c.fase != 'ativo'; P, M, T = (0x9d9280, 0xa99e8a, 0x7a5040) if ruina else (0xd3c6a8, 0xe7dcc2, 0x9c5137)
    c.fundacao(a, .47, .36, .3, relva=0x787a45 if ruina else 0x74873f, rug=.02); piso(a, 'relva' if ruina else 'calcamento', 0x6c6a48 if ruina else 0xb09f7f, .43, .33, .001)
    q = (lambda i: a.r(-.05, .95)) if ruina else None; N, SS = PI / 2 + .1, S - .1; kt = dict(teto='cone', telha=0x4f7480, janela='arco')
    recinto(a, .42, .32, 0, .044, .02, P, 26, (SS, N), 13, tr=2.1, th=1.6, queda=q, mat='rustica', **kt)
    if not ruina: [a.portal(.42 * math.cos(g), .32 * math.sin(g), 0, .036, .044, .03, g + PI / 2, M, teto='cone', telha=0x4f7480) for g in (SS, N)]
    patamar(a, 0, .05, .2, .145, 0, .013, P, 'rustica', 0x8c8068 if ruina else 0xbcae8f, contra=18); patamar(a, 0, .05, .1, .075, .013, .025, M, 'cantaria', 0x9a8e75 if ruina else 0xcdbf9f, contra=14); fora = lambda x, y: math.hypot(x / .2, (y - .05) / .145) > 1.13 and abs(x + y * .02) > .024
    if ruina:
        for r, t, z, f in ((.86, .04, .001, fora), (.7, .042, .001, fora)): [a.casa_ruina(x, y, zz, s * 1.35, s, s * .9, g, a.tom(0x8f8474)) for x, y, zz, g, s in anel_de_casas(a, .42 * r, z, t, .762, livre=f) if a.r() < .85]
        [a.casa_ruina(x, y, .013, s * 1.35, s, s, g, 0x97897a) for x, y, _, g, s in anel_de_casas(a, .152, .013, .036, .725, 0, .05)]; ruina_de_salao(a, 0, .095, .025, .11, .045, .04, 0, M)
        a.torno('cantaria', M, [(.027, 0), (.024, .03), (.0235, .05)], 8, 0, .04, .025, tampa=False, facetado=True); [a.caixa('cantaria', M, .02 * math.cos(k), .04 + .02 * math.sin(k), .07, .008, .012, a.r(.004, .03), k) for k in np.arange(7) * TAU / 7]; a.rochas([(.03, .015, .026, .013, .013, .012, .4)], 0x8a7a52)
        a.entulho(0, .05, .02, .16, 80, .012, 0x8f8474); a.entulho(0, 0, .001, .38, 110, .01, 0x857b6b); a.arvores([(x, y, 0, a.r(.018, .034)) for x, y in ((a.r(-.4, .4), a.r(-.3, .3)) for _ in range(46)) if math.hypot(x / .4, y / .3) < 1], 'morta'); return a
    k = dict(parede=0xe4d6b6, telha=T, alt=.62)
    mar_de_casas(a, .42, .32, (.875, .75, .63), .034, .001, 'gondor', fora, 1.35, **k); casas(a, anel_de_casas(a, .158, .013, .03, .72, 0, .05, livre=lambda x, y: abs(x) > .02 or y > .05, folga=1.35), 'gondor', andares=(2, 3), **k); casas(a, anel_de_casas(a, .272, .001, .034, .745, 0, .03, livre=lambda x, y: abs(x) > .026, folga=1.35), 'gondor', **k)
    # a torre dos sinos, o paço de Girion e o mercado
    a.torre_quadrada(0, .04, .025, .03, .088, 0, M, teto='nada', andar=.02); a.parede_arcos; [a.torre_quadrada(sx * .0115, .04 + sy * .0115, .113, .0055, .02, 0, M, teto='nada', janela='reta') for sx in (-1, 1) for sy in (-1, 1)]; a.torno('metal', 0xd2a94f, [(.0078, 0), (.0066, .003), (.0045, .009), (.0015, .012)], 14, 0, .04, .118); a.caixa('cantaria', M, 0, .04, .133, .034, .034, .003); a.quatro_aguas('telha', 0x4f7480, 0, .04, .136, .032, .032, .042, curva=.3); a.torno('metal', 0xd9b35a, [(.0008, 0), (.002, .003), (0, .012)], 6, 0, .04, .176)
    salao(a, 0, .096, .025, .125, .036, .036, 0, 0xe2d5b6, 0x4f7480, portico=.012, andar=.017, alt=.7); [a.torre(s * .07, .092, .024, .0115, .062, M, teto='cone', telha=0x4f7480, altura_teto=2.8) for s in (-1, 1)]
    a.escada(0, -.112, .001, 0, -.093, .0135, .022, M, n=8); a.escada(0, -.042, .013, 0, -.024, .0255, .018, M, n=8); trilha(a, [(-.045, -.36), (-.03, -.31), (0, -.24), (0, -.112)], .026, lambda x, y: .001, 0xcabb99)
    fonte(a, -.045, .01, .025, .009); fonte(a, .045, .01, .025, .009)
    for i in range(34): q = a.r(0, TAU); x, y = (.0 + .125 * math.cos(q), .05 + .088 * math.sin(q)); abs(x) > .018 and (a.caixa('madeira', 0x9c7a4e, x, y, .013, .008, .006, .004, q), a.duas_aguas('tecido', (0xc6513c, 0xe0b64a, 0x3f7d8a, 0xf0ead8)[i % 4], x, y, .0185, .01, .009, .003, q))
    for i in range(9): q = S + TAU * (i + .5) / 9; a.bandeira(.42 * math.cos(q), .32 * math.sin(q), .044, .045, 0x2b6076 if i % 2 else 0xd2a94f)
    for q in np.arange(24) * TAU / 24: a.arvores([(.31 * math.cos(q), .235 * math.sin(q) + .012, .001, a.r(.018, .027))], ('laburno', 'pomar', 'faia'))
    a.arvores([(x, y, 0, a.r(.022, .038)) for q in a.rng.uniform(0, TAU, 60) for x, y in [(a.r(.455, .53) * math.cos(q), a.r(.35, .42) * math.sin(q))] if abs(x) > .07], ('carvalho', 'pinheiro', 'pomar', 'betula')); return a


# ------------------------------------------------------------------ Amon Sûl e Dol Guldur
def amon_sul(c):
    a = c.atelie(1409); ruina = c.fase != 'ativo'; P, M = (0x928d80, 0x9f998a) if ruina else (0xbdb6a5, 0xd3ccbb); T = 0x4d5d68; R = .085
    c.fundacao(a, .125, .125, .16, relva=0x767c46, rocha=0x7f7a6e, rug=.03, borda=.12)
    def fz(X, Y): r = np.hypot(X, Y); return .0005 - .0045 * suave(r, .098, .132) + .002 * fbm(xyz(X * 30, Y * 30, 1), 3, 5) - (.003 * suave(r, .06, .0) if ruina else 0)
    z = monte(a, fz, .13, verde=(0x71793f, 0x949057), nr=26); g = S + .4
    if ruina:
        for i in range(40):   # o anel de pedras partidas
            q = g + .1 + (TAU - .2) * i / 40; h = max(0, a.r(-.004, .013)) if i % 7 else a.r(.012, .021); x, y = R * math.cos(q), R * math.sin(q)
            if h > .001: a.caixa('rustica', a.tom(P, .1), x, y, -.003, .0125, .0115, h + .003, q + PI / 2 + a.r(-.06, .06), bisel=.0012, afina=a.r(.8, 1.)); a.r() < .5 and a.caixa('rustica', a.tom(M, .1), x + a.r(-.002, .002), y, h, .0075, .0095, a.r(.002, .006), q + PI / 2 + a.r(-.3, .3), bisel=.0008)
        for r, n, h in ((.034, 12, .009), (.026, 9, .006)): [a.caixa('rustica', a.tom(P, .12), r * math.cos(q), r * math.sin(q), -.005, .011, .007, .004 + a.r(.0, h), q + PI / 2, bisel=.001) for q in np.arange(n) * TAU / n if a.r() < .8]
        a.torno('calcamento', 0x7d7869, [(.032, -.0022), (0, -.0018)], 28, tampa=False); a.entulho(0, 0, -.002, .075, 90, .005, P); a.entulho(.02, -.1, -.004, .04, 26, .008, P); a.rochas([(.108 * math.cos(q), .108 * math.sin(q), -.006, a.r(.005, .013)) for q in a.rng.uniform(0, TAU, 34)], 0x857f72)
        [a.rochas([(x, y, -.002, .0022)], 0x4a4640) for x, y in ((.05 + .004 * math.cos(q), .012 + .004 * math.sin(q)) for q in np.arange(7) * TAU / 7)]; a.chama(.05, .012, -.0015, .0065); a.arvores([(.11 * math.cos(q), .11 * math.sin(q), -.004, a.r(.006, .012)) for q in a.rng.uniform(0, TAU, 40)], ('arbusto', 'tufo')); return a
    piso(a, 'calcamento', 0xa59d89, .08, .08, .0012); recinto(a, R, R, -.002, .03, .0105, P, 22, (g,), 7, tr=2.2, th=1.5, mat='rustica', teto='ameias', janela='reta'); a.portal(R * math.cos(g), R * math.sin(g), -.001, .013, .017, .012, g + PI / 2, M, teto='cone', telha=T)
    patamar(a, 0, 0, .046, .046, 0, .007, M, contra=16); a.torre(0, 0, .007, .028, .066, P, 'cantaria', teto='ameias', lados=8, andares=3, cor_det=M); a.torre(0, 0, .07, .0205, .066, P, 'cantaria', teto='ameias', lados=8, andares=3, cor_det=M); a.torre(0, 0, .134, .0135, .022, M, 'cantaria', teto='lanterna', telha=T, lados=8, altura_teto=2.6, andares=1); a.esfera('luzfria', (.75, .9, 1), 0, 0, .1625, .0035, n=10)
    a.escada(.052 * math.cos(g), .052 * math.sin(g), .0005, .041 * math.cos(g), .041 * math.sin(g), .0072, .014, M, n=6)
    for q in (g + 1.7, g + PI, g + 4.4): salao(a, .063 * math.cos(q), .063 * math.sin(q), .001, .03, .0135, .0125, q + PI / 2, 0xc8c0ae, T, contra=False, alt=.8)
    [a.bandeira(R * math.cos(q), R * math.sin(q), .036, .024, 0x33557f) for q in (g + .35, g - .35, g + PI)]; a.rochas([(.112 * math.cos(q), .112 * math.sin(q), -.008, a.r(.005, .012)) for q in a.rng.uniform(0, TAU, 26)], 0x857f72); return a


def dol_guldur(c):
    a = c.atelie(1050); ruina = c.fase != 'ativo'; N, E, T = (0x5a5858, 0x66646a, 0x3b3c43) if ruina else (0x4b4c55, 0x5c5d67, 0x343540)
    c.fundacao(a, .47, .47, .4, relva=0x4f5236, rocha=0x4f4c49, rug=.07, borda=.09)
    def fz(X, Y): r = np.hypot(X, Y); return .001 + .034 * suave(r, .34, .24) + .03 * suave(r, .17, .11) + .012 * (fbm(xyz(X * 7, Y * 7, 2), 4, 9, crista=True) - .9) * suave(r, .12, .2) * suave(r, .46, .36) - .005 * suave(r, .43, .47)
    z = monte(a, fz, .47, verde=(0x4a4a34, 0x5d5a41), pedra=0x4d4a49, na=150, nr=56, lim=(.25, .6), mat='rocha'); g = S - .5; q = (lambda i: a.r(-.1, .75)) if ruina else None; k = dict(mat='rustica', forma='ponta', teto='cone', telha=T, janela='ogiva', luz=None if ruina else 'luzmorgul', altura_teto=3.6, ouro=None, queda=q)
    recinto(a, .4, .4, -.003, .048, .024, N, 26, (g,), 13, tr=2., th=1.9, **k); recinto(a, .235, .235, .033, .05, .022, E, 18, (g + 1.1,), 9, tr=2., th=2., **k)
    if ruina:
        a.torno('rustica', E, [(.062, 0), (.054, .05), (.052, .07)], 8, 0, .02, .064, facetado=True, tampa=False); a.torno('rustica', 0x3a393b, [(.046, .07), (.046, .004), (0, .002)], 8, 0, .02, .064, facetado=True, tampa=False); [a.caixa('rustica', E, .05 * math.cos(b), .02 + .05 * math.sin(b), .13, .016, .03, a.r(.004, .06), b, bisel=.002, afina=.8) for b in np.arange(8) * TAU / 8 + .2]
        a.entulho(0, .02, .064, .1, 70, .018, N); a.entulho(0, 0, .02, .4, 190, .016, N); [a.torno('vao', 0x0b0b0d, [(t, .0008), (0, .001)], 16, x, y, z(x, y) + .001, tampa=False) or a.rochas([(x + t * 1.1 * math.cos(b), y + t * 1.1 * math.sin(b), z(x, y) - .003, t * .45) for b in np.arange(9) * TAU / 9], N) for x, y, t in ((.16, -.24, .024), (-.29, .06, .02), (.27, .12, .022), (-.12, .28, .018))]   # os poços abertos
        a.arvores([(r * math.cos(b), r * math.sin(b), z(r * math.cos(b), r * math.sin(b)), a.r(.012, .024)) for r, b in ((a.r(.1, .46), a.r(0, TAU)) for _ in range(90))], ('arbusto', 'betula', 'tufo', 'morta')); return a
    kp = dict(folhas=0x1d1d21, mat_folhas='metal', ogiva=True, teto='cone', telha=T, janela='ogiva', luz='luzmorgul', forma='ponta', ouro=None, altura_teto=3.4); a.portal(.4 * math.cos(g), .4 * math.sin(g), 0, .04, .052, .034, g + PI / 2, E, 'rustica', **kp); a.portal(.235 * math.cos(g + 1.1), .235 * math.sin(g + 1.1), .035, .034, .046, .03, g + 1.1 + PI / 2, E, 'rustica', **kp)
    v = [(.4, 0), (.33, .1), (.3, .45), (.3, .8), (.27, 1.03), (.235, 1.1), (.18, 1.25), (.13, 1.4), (.09, 1.5)]; trilha(a, [(r * math.cos(g + b), r * math.sin(g + b)) for r, b in v], .026, z, 0x5c5854, 'rustica')
    # a torre do Necromante, com contrafortes que terminam em espigões
    kt = dict(mat='rustica', forma='ponta', teto='cone', telha=T, janela='ogiva', luz='luzmorgul', ouro=None, cor_det=E); w = .063
    a.torre(0, .02, w, .062, .15, N, lados=8, altura_teto=.1, andares=5, **{**kt, 'teto': 'ameias'}); a.torre(0, .02, w + .145, .04, .1, N, lados=8, altura_teto=3.2, andares=3, **kt)
    for i in range(8): b = i * TAU / 8 + PI / 8; x, y = .078 * math.cos(b), .02 + .078 * math.sin(b); a.caixa('rustica', E, x, y, w - .01, .034, .013, .118 + .02 * (i % 2), b, bisel=.001, afina=.62); a.torno('metal', 0x2a2b31, [(.006, 0), (.0045, .02), (0, .05)], 5, .07 * math.cos(b), .02 + .07 * math.sin(b), w + .1 + .02 * (i % 2), facetado=True)
    for i, (b, h) in enumerate(((.2, .15), (2.2, .175), (3.6, .13), (5.2, .16))): x, y = .125 * math.cos(b), .01 + .125 * math.sin(b); a.torre(x, y, z(x, y) - .006, .021, h, E, lados=6, altura_teto=3.8, andares=5, **kt); a.ponte(x * .85, y * .85, .058 * math.cos(b), .02 + .058 * math.sin(b), .063 + h * .5, .011, 1, .012, E, 'rustica', pilar=False)
    casas(a, [p for r, t in ((.345, .034), (.29, .032)) for p in anel_de_casas(a, r, z, t, 1., livre=lambda x, y: abs(math.atan2(math.sin(math.atan2(y, x) - g), math.cos(math.atan2(y, x) - g))) > .2, folga=2.1)], 'sombrio', luz='luzmorgul', telha=T, parede=0x4a4a50)
    a.arvores([(r * math.cos(b), r * math.sin(b), z(min(r, .46) * math.cos(b), min(r, .46) * math.sin(b)) - .002, a.r(.022, .042)) for r, b in ((a.r(.43, .56), a.r(0, TAU)) for _ in range(110))], 'morta'); return a


# ------------------------------------------------------------------ Argonath
def rei(a, x, y, z, h, ang, cor):
    """Rei de pedra: a mão esquerda erguida, com a palma para fora, o machado na direita, elmo e coroa."""
    E = np.clip(lin(cor) * .92, 0, 1); L = np.clip(lin(cor) * 1.08, 0, 1)
    with a.em(x, y, z, ang, h):
        a.torno('reboco', cor, [(.165, 0), (.15, .06), (.128, .22), (.112, .4), (.104, .5), (.118, .58), (.138, .68), (.136, .74), (.1, .785), (.05, .81), (.044, .835)], 24, liso=True, sy=.74)
        for i in range(17):   # pregas do manto
            q = PI + PI * (i + .5) / 17 if i % 2 else PI + PI * (i + .5) / 17 + .03; a.tubo('reboco', E if i % 2 else L, [(r * math.cos(q), r * .74 * math.sin(q), zz) for r, zz in ((.168, .0), (.153, .06), (.131, .22), (.114, .4), (.105, .49))], .0105, 5, .006)
        V = []; ts = np.linspace(-1.25, 1.25, 13)
        for zz, r in ((0, .2), (.2, .172), (.45, .15), (.66, .152), (.76, .12)): V += [(r * math.sin(t), r * .85 * math.cos(t), zz) for t in ts]
        i, j = (g.ravel() for g in np.meshgrid(np.arange(4), np.arange(12), indexing='ij')); F = np.c_[i * 13 + j, i * 13 + 13 + j, i * 13 + 14 + j, i * 13 + j + 1]; a.add('reboco', V, F, E); a.add('reboco', V, F[:, ::-1], E)   # capa
        a.torno('reboco', L, [(.107, 0), (.115, .008), (.115, .026), (.106, .034)], 24, 0, 0, .47, tampa=False, sy=.76); a.caixa('reboco', L, 0, -.088, .465, .035, .016, .042)
        for s in (-1, 1): a.esfera('reboco', L, s * .128, 0, .725, .052, .05, .045, 10)
        # cabeça: rosto, nariz, barba, elmo com aletas e coroa
        a.esfera('reboco', cor, 0, -.012, .872, .05, .056, .066, 14); a.caixa('reboco', cor, 0, -.066, .858, .012, .016, .03, afina=.6); [a.caixa('reboco', E, s * .021, -.0615, .876, .018, .007, .007) for s in (-1, 1)]; a.torno('reboco', E, [(.004, -.075), (.03, -.045), (.04, -.005), (.034, .02)], 10, 0, -.03, .845, sy=.7, liso=True)
        a.torno('reboco', L, [(.06, 0), (.062, .02), (.058, .05), (.042, .078), (.012, .096), (0, .1)], 16, 0, -.004, .888, liso=True, sy=1.08, tampa=False); a.torno('reboco', L, [(.066, 0), (.07, .022), (.063, .022)], 16, 0, -.004, .893, tampa=False, sy=1.08); [a.caixa('reboco', L, .066 * math.cos(q), -.004 + .071 * math.sin(q), .912, .013, .008, .03, q + PI / 2, afina=.35) for q in np.arange(9) * TAU / 9 - PI / 2]
        # braço esquerdo (a leste, para quem olha o sul) erguido em advertência
        a.tubo('reboco', cor, [(.13, 0, .725), (.168, -.05, .69), (.172, -.12, .72), (.166, -.165, .82)], .04, 10, .026); a.tubo('reboco', E, [(.17, -.055, .7), (.172, -.12, .7), (.172, -.13, .63)], .032, 8, .012); a.caixa('reboco', L, .165, -.178, .825, .05, .018, .05); [a.caixa('reboco', L, .148 + .0115 * i, -.18, .873, .0098, .015, (.042, .05, .046, .034)[i]) for i in range(4)]; a.caixa('reboco', L, .136, -.18, .838, .01, .014, .035, .0)
        # braço direito e o machado
        a.tubo('reboco', cor, [(-.13, 0, .725), (-.178, -.045, .6), (-.15, -.125, .5)], .04, 10, .026); a.esfera('reboco', L, -.147, -.14, .5, .027, .026, .026, 8); a.tubo('reboco', L, [(-.147, -.145, .0), (-.147, -.145, .69)], .0125, 8)
        t = np.linspace(-1, 1, 9); lam = np.r_[[(0, .03), (0, -.03)], np.c_[.085 + .022 * (1 - t ** 2), t * .075]]
        for s in (-1, 1): G = lam * [s, 1]; G = G if s > 0 else G[::-1]; V = np.r_[np.c_[-.147 + G[:, 0], np.full(11, -.153), .615 + G[:, 1]], np.c_[-.147 + G[:, 0], np.full(11, -.137), .615 + G[:, 1]]]; tri = _triangular(G); e = np.arange(11); a.add('reboco', V, tri, L); a.add('reboco', V, tri[:, ::-1] + 11, L); a.add('reboco', V, np.c_[e, e + 11, (e + 1) % 11 + 11, (e + 1) % 11], L); a.add('reboco', V, np.c_[e, (e + 1) % 11, (e + 1) % 11 + 11, e + 11], L)


def argonath(c):
    a = c.atelie(1340); P = 0xaaa392
    with a.em(ang=.26):
        for s in (-1, 1):
            def fz(X, Y):
                U = np.abs(X); face = .205 + .062 * np.exp(-(Y / .062) ** 4) + .022 * fbm(xyz(Y * 6, s * 3., 1), 3, 7); q = fbm(xyz(X * 6, Y * 6, 5), 4, 9, crista=True) - .9; alto = .2 * suave(np.abs(Y), .68, .16) * suave(U, .8, .33) * (1 + .22 * q); return -.03 + (alto + .03) * suave(U - face, .0, .024) ** .6 + .012 * q * suave(U - face, .02, .08) * suave(U, .8, .6)
            penhasco(a, fz, min(s * .17, s * .8), -.7, max(s * .17, s * .8), .7, 84, 130, 0x8d8675, 0x5f594e, 0x66773c)
            x = s * .187; [a.caixa('rustica', np.clip(lin(P) * k, 0, 1), x, 0, zz, w, w, h, bisel=.0025) for zz, w, h, k in ((-.03, .098, .042, .8), (.012, .084, .018, .9), (.03, .074, .012, 1.))]; rei(a, x, 0, .042, .2, PI, P)
            pp = [(s * a.r(.29, .62), a.r(-.42, .42)) for _ in range(110)]; a.arvores([(px, py, float(fz(np.array(px), np.array(py))) - .002, a.r(.016, .03)) for px, py in pp], ('pinheiro', 'pinheiro', 'abeto', 'betula', 'arbusto'))
            a.rochas([(s * a.r(.145, .2), y, -.012, a.r(.008, .024)) for y in a.rng.uniform(-.62, .62, 44) if abs(y) > .07], 0x7d7668)
        [a.navio(x, y, 0, g, .026, 'elfico', 0xd8d2bc, 0x9a9b94, velas=False) for x, y, g in ((.01, .2, -1.6), (-.02, .27, -1.5), (.015, .33, -1.62))]
    return a


# ------------------------------------------------------------------ Dol Amroth, Alqualondë, Pelargir
def cisne(a, x, y, ang, L):
    """Navio em forma de cisne: casco branco, pescoço curvo, bico de ouro, asas e vela."""
    def f(m):
        n, k = 20, 11; t = np.linspace(0, 1, n); q = np.linspace(-1, 1, k); b = .125 * np.sin(PI * np.clip(t * .94 + .03, 0, 1)) ** .75; bd = .075 + .05 * np.abs(2 * t - 1) ** 3; X = t - .5
        V = np.array([(X[i], b[i] * math.copysign(abs(u) ** .6, u), -.04 + (bd[i] + .04) * abs(u) ** 2) for i in range(n) for u in q]); i, j = (g.ravel() for g in np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing='ij')); F = np.c_[i * k + j, i * k + j + 1, i * k + k + j + 1, i * k + k + j]
        m.add('polido', V, F[:, ::-1], 0xf4f2ea, np.zeros((len(V), 2))); m.add('polido', V * [1, .93, 1], F, 0xd9d3c0, np.zeros((len(V), 2))); m.add('madeira', [(X[i], s * b[i] * .85, .045) for i in range(n) for s in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], 0xcdb98c)
        m.tubo('polido', 0xf7f5ee, [(.45, 0, .08), (.53, 0, .15), (.545, 0, .24), (.5, 0, .31), (.47, 0, .37), (.5, 0, .42), (.55, 0, .42)], .034, 8, .02); m.esfera('polido', 0xf7f5ee, .55, 0, .42, .036, .024, .026, 8); m.torno('metal', 0xe0b040, [(.02, 0), (.012, .035), (.002, .06)], 6, .575, 0, .415) if False else m.tubo('metal', 0xe0b040, [(.575, 0, .418), (.635, 0, .4)], .015, 6, .003)
        for s in (-1, 1):   # asas erguidas junto à popa
            for u in range(5): m.add('polido', [(-.05 - .07 * u, s * .11, .07), (-.13 - .07 * u, s * .1, .07), (-.24 - .06 * u, s * (.14 + .01 * u), .2 - .015 * u), (-.16 - .06 * u, s * (.15 + .01 * u), .21 - .015 * u)], [(0, 1, 2, 3), (3, 2, 1, 0)], (0xf7f5ee, 0xe9e6da)[u % 2])
        m.tubo('madeira', 0xb99a62, [(0, 0, .04), (0, 0, .66)], .01, 6, .005); uu, vv = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 7)); bj = np.cos(uu * 1.4) * np.sin(PI * np.clip(vv * .8 + .12, 0, 1)); P = np.stack([.015 + .09 * bj, uu * (.21 - .06 * vv), .2 + .42 * vv], -1); i, j = (g.ravel() for g in np.meshgrid(np.arange(6), np.arange(8), indexing='ij')); m.add('tecido', P.reshape(-1, 3), np.c_[i * 9 + j, i * 9 + j + 1, i * 9 + j + 10, i * 9 + j + 9], lin(0xf6f3ea) * (.88 + .12 * bj.reshape(-1, 1)), np.zeros((63, 2))); m.tubo('madeira', 0xb99a62, [(0, -.16, .62), (0, .16, .62)], .006, 4)
    a.carimbar(('cisne',), f, [mat4(x, y, 0, ang, L)])


def dol_amroth(c):
    a = c.atelie(1981); P, M, T, Z = 0xe3dcc9, 0xf3eddd, 0x3f6886, .07; rx, ry, cy = .42, .335, .05
    def raio(q): return 1 + .06 * fbm(xyz(np.cos(q) * 2, np.sin(q) * 2, 4), 3, 5)
    def fz(X, Y):
        q = np.arctan2(Y - cy, X); r = np.hypot(X / rx, (Y - cy) / ry) / raio(q); terra = suave(np.cos(q - .62), .45, .9); cai = suave(r, 1., 1.09) * (1 - terra) + suave(r, 1., 1.62) * terra; f = fbm(xyz(X * 8, Y * 8, 1), 4, 9, crista=True) - .9; return Z - .0015 - (Z + .028 - .03 * terra) * cai + .02 * f * suave(r, .98, 1.06) * (1 - .6 * terra) + .006 * f * suave(r, 1.04, .97) * suave(r, .93, .97)
    def fc(X, Y, Zz, g): r = np.hypot(X / rx, (Y - cy) / ry); n = fbm(xyz(X * 11, Y * 11, Zz * 20), 4); return misto(misto(0x6f8b3f, 0x8fa050, np.clip(.5 + n, 0, 1)), misto(0xa39a86, 0x6c665b, np.clip(.4 + .7 * n, 0, 1)), suave(g, .35, .8))
    a.relevo(fz, fc, .7, 190, 100, 0, 'rocha', 1, 0, cy, ry / rx)
    piso(a, 'calcamento', 0xb9ad94, .385, .305, Z, cy=cy); g = .55; W = PI + .05; kt = dict(teto='cone', telha=T, cor_det=M) if False else dict(teto='cone', telha=T)
    recinto(a, .395, .315, Z - .006, .043, .018, P, 28, (g,), 14, tr=2.1, th=1.7, cy=cy, **kt); a.portal(.395 * math.cos(g), cy + .315 * math.sin(g), Z - .001, .034, .043, .03, g + PI / 2 - .08, M, teto='cone', telha=T)
    patamar(a, -.03, .08, .19, .135, Z, Z + .014, P, contra=20); tx, ty = -.12, .05; livre = lambda x, y: math.hypot((x + .03) / .19, (y - .08) / .135) > 1.16 and abs(math.atan2(y - cy, x) - g) > .1; k = dict(telha=T, parede=0xf0ead9)
    mar_de_casas(a, .395, .315, (.87, .74, .61, .5), .033, Z, 'gondor', livre, 1.35, cy=cy, **k)
    # a torre voltada para o mar (Tirith Aear) e o paço dos príncipes
    w = Z + .014; patamar(a, tx, ty, .042, .042, w, w + .008, M, contra=12); a.torre(tx, ty, w + .008, .027, .1, M, teto='ameias', telha=T, lados=8, andares=4, cor_det=P); a.torre(tx, ty, w + .104, .0195, .072, M, teto='ameias', lados=8, andares=3, cor_det=P); a.torre(tx, ty, w + .172, .0125, .022, M, teto='lanterna', telha=T, altura_teto=4, andares=1); a.torno('luz', (1, .85, .55), [(0, 0), (.004, .003), (0, .009)], 8, tx, ty, w + .197, tampa=False)
    salao(a, .035, .112, w, .15, .05, .046, 0, 0xeee7d5, T, portico=.018, andar=.021, alt=.7); [salao(a, .035 + s * .075, .07, w, .07, .03, .032, PI / 2, 0xeee7d5, T, andar=.015, alt=.75, contra=False) for s in (-1, 1)]; [a.torre(.035 + s * .08, .125, w, .0135, .08, M, teto='cone', telha=T, altura_teto=3.2) for s in (-1, 1)]; fonte(a, .035, .05, w, .012); a.escada(.035, -.075, Z, .035, -.05, w, .03, M, n=9)
    for i in range(12): q = S + TAU * (i + .5) / 12; a.bandeira(.395 * math.cos(q), cy + .315 * math.sin(q), Z + .037, .05, 0x2f5f9a)
    a.bandeira(.035, .112, w + .085, .05, 0x2f5f9a)
    # porto ao pé do rochedo, com a escada talhada
    pz = .0075; a.prisma('cantaria', 0xc9bfa8, [(-.2, -.27), (.23, -.27), (.23, -.44), (.13, -.47), (-.13, -.47), (-.2, -.43)], -.03, pz, mat_topo='calcamento', cor_topo=0xb5ab95); casas(a, [(x, y, pz, 0 if y > -.32 else PI, .031) for y in (-.33, -.39) for x in np.arange(-.165, .21, .05)], 'gondor', andares=(1, 2), telha=0x5b6870)
    esc = [(.17, -.32, pz), (.24, -.305, .02), (.2, -.283, .034), (.12, -.276, .048), (.06, -.258, Z)]; [a.escada(*p, *q, .014, M, n=12) for p, q in zip(esc, esc[1:])]; [a.caixa('rustica', 0xa39a86, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + .004, -.01, math.hypot(q[0] - p[0], q[1] - p[1]), .024, (p[2] + q[2]) / 2 + .006, math.atan2(q[1] - p[1], q[0] - p[0]), bisel=0) for p, q in zip(esc, esc[1:])]
    for x, L in ((-.12, .1), (.0, .12), (.12, .1)): dock(a, x, -.465, .02, L, pz, 0xc9bfa8, PI)
    cisne(a, -.06, -.53, S, .075); cisne(a, .06, -.54, S + .05, .08); cisne(a, -.23, -.6, .5, .085); cisne(a, .27, -.56, 2.6, .075); [a.navio(x, y, 0, q, t, 'numenor', 0xe9e2cc) for x, y, q, t in ((.165, -.53, S, .06), (-.165, -.525, S, .06), (-.42, -.42, .9, .07))]
    a.rochas([(x, y, -.02, a.r(.014, .04)) for q in a.rng.uniform(1.75, 5.6, 60) for x, y in [(rx * 1.1 * math.cos(q), cy + ry * 1.1 * math.sin(q))] if not (-.22 < x < .25 and y < 0)], 0x8c8473); a.arvores([(x, y, float(fz(np.array(x), np.array(y))) - .001, a.r(.018, .036)) for x, y in ((r * math.cos(q), cy + r * .8 * math.sin(q)) for r, q in ((a.r(.47, .62), a.r(.05, 1.35)) for _ in range(110)))], ('cipreste', 'oliveira', 'pinheiro', 'arbusto')); a.arvores([(-.03 + .175 * math.cos(q), .08 + .12 * math.sin(q), w, a.r(.02, .028)) for q in np.arange(22) * TAU / 22], ('cipreste', 'laburno')); return a


def alqualonde(c):
    a = c.atelie(3000); P, M, T = 0xf2efe6, 0xfbfaf5, 0xa9c2c4
    # o cais em meia-lua: a cidade se abre para a baía, a leste, e sobe em três patamares curvos
    def orla(y): return .035 + .42 * np.abs(y) ** 1.9
    def fundo(y, k=0): return -.36 - .2 * np.sqrt(np.maximum(1 - (np.abs(y) / (.56 - .06 * k)) ** 2.6, 0)) + .03 * k
    Y = np.linspace(-.56, .56, 41); a.prisma('cantaria', P, [(orla(y), y) for y in Y] + [(fundo(y), y) for y in Y[::-1]], -.04, .02, mat_topo='calcamento', cor_topo=0xcfc9b8); NV = ((.075, .5, .032), (.17, .44, .046), (.265, .38, .062))
    for i, (dx, m, h) in enumerate(NV): Y = np.linspace(-m, m, 33); a.prisma('cantaria', M, [(orla(y * .9) - dx, y) for y in Y] + [(fundo(y, i + 1), y) for y in Y[::-1]], 0, h, mat_topo='calcamento', cor_topo=(0xd6d0bf, 0xdcd7c8, 0xe3dfd2)[i])
    def zz(x, y): return next((h for i, (dx, m, h) in reversed(list(enumerate(NV))) if abs(y) < m - .006 and fundo(y, i + 1) + .008 < x < orla(y * .9) - dx - .006), .02)
    orlax = lambda y: float(orla(y)); H = []; vazio = [(-.3, .06, .066), (-.17, 0, .058), (-.33, -.2, .056), (-.32, .27, .048)]
    for _ in range(5200):
        yy = a.r(-.5, .5); k = int(a.r(0, 12)); x = float(orla(yy * .9)) - .03 - .0472 * k - (.012 if k > 1 else 0); d = a.r(.029, .036)
        if len(H) < 170 and x > float(fundo(yy)) + .03 and abs(yy) > .014 + d * .5 and all(math.hypot(x - p, yy - q) > r for p, q, r in vazio) and all((x - h[0]) ** 2 + (yy - h[1]) ** 2 > (.76 * (d + h[4])) ** 2 for h in H) and all(abs(zz(x + dx, yy + dy) - zz(x, yy)) < 1e-6 for dx in (-.019, .019) for dy in (-.02, .02)): H.append((x, yy, zz(x, yy), PI / 2 - .7 * yy + a.r(-.08, .08), d))
    [a.escada(float(orla(0)) - dx + .03, 0, h - (.012 if i == 0 else .014 if i == 1 else .016), float(orla(0)) - dx - .002, 0, h + .0004, .024, M, n=8) for i, (dx, m, h) in enumerate(NV)]
    casas(a, H, 'aman', telha=T, andares=(1, 2, 2), luz='luzfria')
    # a torre e os salões de pérola de Olwë
    a.torre(-.3, .06, .061, .03, .105, M, teto='ameias', janela='ogiva', luz='luzfria', andares=4); a.torre(-.3, .06, .162, .0205, .07, M, teto='lanterna', telha=0xdfe9e8, mat_teto='polido', janela='ogiva', luz='luzfria', altura_teto=3.6, andares=3)
    rotunda(a, -.33, -.2, .061, .042, .06, M, 0xe6ecea, 'polido', 16, 'ogiva', 0xffffff, luz='luzfria'); salao(a, -.19, 0, .045, .085, .036, .036, PI / 2, M, T, estilo='ogiva', portico=.014, curva=.3, moldura=0xffffff, contra=False, alt=.75, andar=.017, luz='luzfria'); rotunda(a, -.32, .29, .061, .032, .05, M, 0xe6ecea, 'polido', 12, 'ogiva', 0xffffff, luz='luzfria')
    [a.esfera('polido', 0xfdfcf8, orlax(y) - .012, y, .0245, .0045, n=10) for y in np.linspace(-.52, .52, 27)]; [lampiao(a, orlax(y) - .022, y, .02, .02, 'luzfria') for y in np.linspace(-.5, .5, 19)]
    for y in (-.4, -.24, -.08, .08, .24, .4): L = .17 - .3 * abs(abs(y) - .0) ** 1.3; dock(a, orlax(y) - .01, y, .018, L, .012, P, S); cisne(a, orlax(y) + L * .72, y + .027, .0, .075); abs(y) > .1 and cisne(a, orlax(y) + L * .7, y - .027, PI, .068); lampiao(a, orlax(y) + L - .016, y, .012, .018, 'luzfria')
    for x, y, q, t in ((.37, .16, 2.9, .09), (.42, -.12, .3, .095), (.35, -.3, .8, .08), (.5, .03, .05, .1), (.78, -.05, .1, .1), (.36, .33, -.5, .085), (.9, .12, 2.7, .09)): cisne(a, x, y, q, t)
    # os braços de rocha e o arco de pedra viva sobre a entrada do porto
    t = np.linspace(0, 1, 60); CX, CY = .235 + .405 * np.sin(t * PI / 2) ** .85, .66 - .5 * t ** 1.8; CH = .045 + .1 * t ** 1.6
    for s in (-1, 1):
        def fr(X, Y):
            D = np.hypot(X[..., None] - CX, s * Y[..., None] - CY); k = D.argmin(-1); d = D.min(-1) * (1 + .28 * fbm(xyz(X * 7, Y * 7, 2), 4, 5)); f = fbm(xyz(X * 13, Y * 13, 5), 4, 9); return -.05 + (CH[k] + .05) * suave(d, .078, .018) ** .8 * (1 + .3 * f)
        def cr(X, Y, Z, g): n = fbm(xyz(X * 15, Y * 15, Z * 30), 4); return misto(misto(0xc9c0ac, 0x8f8674, np.clip(.4 + .75 * n, 0, 1)), 0x7f9450, suave(g, 1., .45) * suave(Z, .03, .06))
        a.grade(fr, cr, .1, min(s * .05, s * .78), .78, max(s * .05, s * .78), 120, 130, 'rocha', lambda X, Y, s=s: np.hypot(X[..., None] - CX, s * Y[..., None] - CY).min(-1) < .105)
        a.arvores([(x + a.r(-.01, .01), s * y, h * .9, a.r(.014, .026)) for x, y, h in zip(CX[4:46:3], CY[4:46:3], CH[4:46:3])], ('perene', 'arbusto')); a.rochas([(.235 + a.r(-.08, .42), s * a.r(.2, .72), -.02, a.r(.008, .02)) for _ in range(24)], 0xa79e8b)
    n, k = 40, 14; th = np.linspace(0, PI, n); V = []
    for i, q in enumerate(th):   # corda de rocha com espessura irregular
        cx, cz = -.137 * math.cos(q), -.03 + .165 * math.sin(q) ** .85; e = .036 + .02 * abs(math.cos(q)) ** 2; ux, uz = -math.cos(q), math.sin(q)
        for j in range(k): w = j * TAU / k; f = e * (1 + .3 * float(fbm(xyz(np.array(cx * 14 + math.cos(w)), np.array(math.sin(w) * 1.3), np.array(cz * 14)), 3, 5))); V.append((.64 + 1.15 * f * math.sin(w), cx + ux * f * math.cos(w), cz + uz * f * math.cos(w)))
    i, j = (g.ravel() for g in np.meshgrid(np.arange(n - 1), np.arange(k), indexing='ij')); V = np.array(V); G = np.c_[i * k + j, i * k + (j + 1) % k, i * k + k + (j + 1) % k, i * k + k + j]; a.add('rocha', V, G, misto(0xd6cfbf, 0xa79e8b, np.clip(.45 + .8 * fbm(xyz(V[:, 0] * 14, V[:, 1] * 14, V[:, 2] * 14), 3), 0, 1)), organico=True)
    a.arvores([(x, y, zz(x, y), a.r(.02, .034)) for x, y in ((a.r(-.5, .1), a.r(-.46, .46)) for _ in range(420)) if fundo(y) + .015 < x < orla(y) - .035 and all(math.hypot(x - h[0], y - h[1]) > .029 for h in H) and all(math.hypot(x - p, y - q) > r * .95 for p, q, r in vazio) and abs(y) > .02][:70], ('nevada', 'perene', 'betula')); return a


def pelargir(c):
    a = c.atelie(2350); P, M, T = 0xd9d0bb, 0xeae2ce, 0x55697a; z = .016; rx, ry, cy = .55, .335, .14
    with a.em(ang=.478):
        # plataforma sobre a margem, reta diante do rio e curva para a terra
        n = np.linspace(0, PI, 40); O = [(-.6, -.2), (.6, -.2)] + [(.6 * math.cos(q), .1 + .36 * math.sin(q)) for q in n]; a.prisma('cantaria', 0xb8ad97, O, -.045, z, mat_topo='calcamento', cor_topo=0xada28b); a.caixa('cantaria', M, 0, -.2, z - .004, 1.2, .012, .0065, bisel=0); piso(a, 'calcamento', 0xb3a88f, .5, .3, z + .0004, cy=.13)
        k = dict(teto='cone', telha=T); pts = [(rx * math.cos(q), .1 + ry * math.sin(q)) for q in np.linspace(0, PI, 25)]; a.muralha([(rx, -.115), (rx, 0), (rx, .1)] + pts[1:12], z - .004, .045, .018, P); a.muralha(pts[13:] + [(-rx, 0), (-rx, -.115)], z - .004, .045, .018, P); [a.torre(x, y, z - .006, .019, .074, P, **k) for x, y in pts[::3] if abs(x) > .03] + [a.torre(s * rx, -.115, z - .006, .022, .085, M, **k) for s in (-1, 1)]; a.portal(0, .1 + ry, z - .002, .036, .045, .03, PI, M, **k)
        a.muralha([(-rx, -.115), (-.03, -.115)], z - .002, .024, .012, P, contraforte=False); a.muralha([(.03, -.115), (rx, -.115)], z - .002, .024, .012, P, contraforte=False); a.portal(0, -.115, z, .03, .032, .02, 0, M, **k)
        patamar(a, 0, .14, .12, .095, z, z + .012, M, contra=18); rotunda(a, 0, .15, z + .012, .052, .072, 0xeae2ce, T, 'telha', 16); [salao(a, s * .185, .15, z, .12, .042, .042, PI / 2, 0xe4dbc6, T, portico=.013, andar=.02, alt=.6) for s in (-1, 1)]; [fonte(a, s * .075, .085, z + .012, .009) for s in (-1, 1)]; a.escada(0, .028, z, 0, .046, z + .012, .034, M, n=7)
        ruas = (-.42, -.27, -.09, .09, .27, .42); H = []
        for y in (-.082, -.034, .014, .064, .114, .164, .214, .264, .314, .362, .408):
            x = -.53
            while x < .53:
                d = a.r(.03, .037); x += d * .75
                if math.hypot(x / (rx - .035), max(0, y - .1) / (ry - .035)) < 1 and min(abs(x - r) for r in ruas) > .009 + d * .5 and not (abs(x) < .135 and .03 < y < .25) and not (abs(abs(x) - .185) < .05 and .07 < y < .23) and abs(x) > .02: H.append((x, y + a.r(-.003, .003), z, (0 if a.r() < .5 else PI) + a.r(-.04, .04), d))
                x += d * .62
        casas(a, H, 'gondor', telha=T); [a.caixa('calcamento', 0xc3b89f, r, .1, z + .0002, .015, .42 if abs(r) < .4 else .34, .001, bisel=0) for r in ruas]
        # estaleiros, armazéns, molhes e a frota
        casas(a, [(x, -.155, z, PI, .034) for x in np.arange(-.52, -.2, .058)], 'gondor', andares=(1, 2), teto='duas', telha=0x7a5a45)
        for x in (.29, .38, .47):
            [a.caixa('madeira', 0x6b4f33, x + s * .024, y, z, .004, .004, .034, bisel=0) for s in (-1, 1) for y in np.linspace(-.19, -.135, 4)]; a.duas_aguas('telha', 0x7a5a45, x, -.162, z + .034, .07, .056, .018, PI / 2); a.navio(x, -.165, z + .004, S, .056, 'numenor', velas=False); a.add('calcamento', [(x - .02, -.2, z), (x + .02, -.2, z), (x + .02, -.245, -.012), (x - .02, -.245, -.012)], [(3, 2, 1, 0)], 0xa3977f)
        for x in (-.48, -.32, -.16, 0, .16): dock(a, x, -.195, .03, .11, .009, P, PI); a.torre(x, -.3, -.02, .009, .045, M, teto='lanterna', telha=T, luz='luz', andares=1); a.navio(x + .036, -.262, 0, S, .082, 'armada' if x in (-.32, .0) else 'numenor', 0x22252c if x == 0 else 0xeee6d0, mastros=2); a.navio(x - .036, -.255, 0, S, .066, 'numenor', velas=x > -.2)
        for x, y, q, t, m in ((-.25, -.42, .15, .11, 3), (.22, -.4, PI + .1, .1, 2), (.45, -.36, .05, .085, 2), (-.52, -.4, .3, .08, 1)): a.navio(x, y, 0, q, t, 'armada' if m > 1 else 'numenor', 0xf0ead8, mastros=m)
        for i in range(10): a.bandeira(-.5 + i / 9, -.198, z, .034, 0x22252c if i % 2 else 0xf0ead8)
        a.arvores([(sx * r + s * .0, y, z, a.r(.018, .026)) for r in (.27, .42) for sx in (-1, 1) for s in (0,) for y in np.arange(-.05, .3, .035)], ('cipreste', 'oliveira', 'laburno')); a.arvores([(.64 * math.cos(q) * a.r(1, 1.12), .1 + .42 * math.sin(q) * a.r(1, 1.12), 0, a.r(.02, .036)) for q in a.rng.uniform(.25, PI - .25, 70)], ('oliveira', 'cipreste', 'carvalho', 'arbusto'))
    return a


# ------------------------------------------------------------------ Beleriand
def vinyamar(c):
    a = c.atelie(116); so = c.fase != 'ativo'; P, M, T = (0xc4beb0, 0xcfc9ba, 0x5c6a73) if so else (0xe6e1d4, 0xf4f0e4, 0x47687c)
    c.fundacao(a, .4, .33, .36, relva=0x6f7f45, rug=.05, borda=.06, cy=.03); piso(a, 'relva', 0x74834a, .38, .3, .0008, cy=.03); casa = a.casa_ruina
    # três terraços largos, de muros claros, com escadas de frente
    L = ((0, .03, .62, .42, 0, .022), (0, .09, .5, .29, .022, .046), (0, .15, .36, .165, .046, .073))
    for x, y, w, d, z0, z1 in L:
        a.caixa('cantaria', P, x, y, z0 - .012, w, d, z1 - z0 + .012, bisel=.002); a.caixa('relva' if so else 'calcamento', 0x7f8658 if so else 0xc9c1ac, x, y, z1 - .0003, w * .985, d * .98, .0008, bisel=0); a.caixa('cantaria', M, x, y - d / 2, z1 - .001, w * 1.004, .006, .005, bisel=.0006)
        for i in range(int(w / .036)): a.caixa('cantaria', M, x - w / 2 + .036 * (i + .5), y - d / 2 - .002, z0 - .002, .007, .008, z1 - z0, afina=.8, bisel=.0006)
        a.escada(x, y - d / 2 - .04, z0 if z0 else -.001, x, y - d / 2 + .001, z1 + .0006, .05, M, n=14)
    z1, z2, z3 = .0225, .0465, .0735
    # o salão de Turgon: colunas e trono; na parede do fundo, o escudo e a cota que Tuor encontrou
    salao(a, 0, .165, z3, .2, .08, .07, 0, P, T, estilo='ogiva', portico=.028, andar=.03, alt=.6, curva=.2, moldura=M); a.caixa('metal', 0x5f8fb0, 0, .1215, z3 + .046, .014, .0015, .016)
    for s in (-1, 1): a.torre(s * .125, .16, z3 - .002, .02, .135 if not so or s > 0 else .085, M, teto='cone' if not so else 'ameias' if s > 0 else 'nada', telha=T, janela='ogiva', altura_teto=3.2, andares=4); a.colunata(M, s * .165, .08, s * .165, .22, z3, .026, .0028, 8); a.caixa('cantaria', M, s * .165, .15, z3 + .026, .009, .15, .004)
    for s in (-1, 1): a.parede_arcos('cantaria', M, min(s * .07, s * .235), .04, max(s * .07, s * .235), .04, z2, .022, .004, 8, vao=.66, alto=.84, ogiva=True); a.caixa('cantaria', M, s * .1525, .042, z2 + .022, .17, .014, .003, bisel=0); salao(a, s * .212, .165, z2, .085, .036, .032, PI / 2, P, T, estilo='ogiva', contra=False, andar=.015, alt=.65); fonte(a, s * .1, .005, z2, .011, M)
    H = [(x, y, z1, (0 if y < -.09 else PI) + a.r(-.04, .04), a.r(.032, .038)) for y in (-.148, -.088) for x in np.arange(-.27, .28, .057) if abs(x) > .045] + [(s * .283, y, z1, s * PI / 2, .034) for s in (-1, 1) for y in np.arange(-.03, .22, .058)]
    if so: vivos = [h for h in H if a.r() < .45]; casas(a, vivos, 'cinza', telha=0x66727a, parede=0xc9c5b8); [casa(h[0], h[1], h[2], h[4] * 1.35, h[4], h[4] * .8, h[3], 0xb9b3a4) for h in H if h not in vivos]; a.entulho(0, 0, z1, .26, 50, .007, 0xb0aa9b); a.entulho(-.13, .13, z3, .05, 24, .009, M)
    else: casas(a, H, 'cinza', telha=T, parede=0xe9e5d9)
    q = lambda i: (a.r(.2, 1.1) if so else 1.); R = [(.4 * math.cos(t), .03 + .315 * math.sin(t)) for t in np.linspace(S + .13, S + TAU - .13, 23)]; a.muralha(R, -.004, .034, .014, P, queda=q); [a.torre(x, y, -.006, .0155, .056, P, teto='nada' if so and i % 4 else 'cone', telha=T, janela='ogiva') for i, (x, y) in enumerate(R) if i % 3 == 0 or i == 22]
    if not so: [a.bandeira(s * x, y, zz, .05, 0x3f7fb0) for s in (-1, 1) for x, y, zz in ((.05, -.02, z2), (.09, .09, z3), (.3, -.18, z1))]
    a.arvores([(s * a.r(.03, .3), a.r(-.13, -.11), z1, a.r(.012, .02)) for s in (-1, 1) for _ in range(10)] + ([(a.r(-.29, .29), a.r(-.16, .23), z1, a.r(.012, .03)) for _ in range(40)] if so else []), ('betula', 'arbusto', 'faia')); a.arvores([(.44 * math.cos(t), .03 + .36 * math.sin(t), -.004, a.r(.02, .036)) for t in a.rng.uniform(S + .3, S + TAU - .3, 60)], ('betula', 'pinheiro', 'arbusto')); return a


def morannon(c):
    a = c.atelie(3019); f = c.fase; mal, caiu, gondor = f == 'ativo', f == 'destruido', f == 'gondor'; N, E, T = (0xa39c8d, 0xb8b1a1, 0x4d565c) if gondor else (0x6f6a63, 0x7d7870, 0x3a3a3f) if f == 'abandonado' else (0x3f3d3f, 0x4d4b4e, 0x29292e)
    for s in (-1, 1):   # os penhascos onde a muralha se prende
        def fz(X, Y): U = np.abs(X); face = .93 + .035 * fbm(xyz(Y * 5, s * 2., 1), 3, 7) + .05 * suave(np.abs(Y), .1, .5); q = fbm(xyz(X * 5, Y * 5, 5), 4, 9); h = .29 * suave(np.abs(Y), .74, .1) * suave(U, 1.62, 1.12) * (1 + .5 * q); return -.05 + (h + .05) * suave(U - face, 0., .07) ** .7 + .02 * q * suave(U - face, .02, .1) * suave(U, 1.62, 1.4)
        penhasco(a, fz, min(s * .86, s * 1.64), -.78, max(s * .86, s * 1.64), .78, 96, 170, 0x453d34, 0x26211c, None); x, y = s * .8, .02
        a.rochas([(s * a.r(.72, .96), y0, -.012, a.r(.012, .045)) for y0 in a.rng.uniform(-.6, .6, 70)], 0x3d3832)
        w = lambda r: [(x + r * math.cos(q), y + r * math.sin(q)) for q in np.arange(18) * TAU / 18]; mont = lambda X, Y: -.012 + .05 * suave(np.hypot(X - x, Y - y), .19, .08) + .01 * (fbm(xyz(X * 12, Y * 12, 2), 4, 3, crista=True) - .9); a.relevo(mont, lambda X, Y, Z, g: misto(0x453f39, 0x2e2a26, np.clip(.5 + fbm(xyz(X * 14, Y * 14, 1), 3), 0, 1)), .2, 48, 20, 0, 'rocha', 1, x, y, 1.)   # esporão sob cada Dente
        if caiu:
            a.torre(x, y, .034, .07, .07 if s > 0 else .11, N, 'rustica', teto='nada', lados=8, andares=2); [a.caixa('rustica', N, x + .062 * math.cos(q), y + .062 * math.sin(q), .09, .022, .03, a.r(.01, .07), q, bisel=.002, afina=.8) for q in np.arange(8) * TAU / 8]; a.entulho(x - s * .1, y + .05, 0, .2, 150, .026, N); continue
        k = dict(mat='rustica', lados=8, janela='ogiva' if mal else 'arco', luz='luz' if mal else None, cor_det=E, forma='ponta' if mal else 'reta', ouro=None); a.torre(x, y, .034, .078, .19, N, andares=5, teto='ameias', **k); a.torre(x, y, .22, .054, .13, N, andares=4, **{**k, 'teto': 'ameias' if f != 'gondor' else 'cone', 'telha': T, 'altura_teto': 1.7})
        for i in range(8): q = i * TAU / 8 + PI / 8; a.caixa('rustica', E, x + .088 * math.cos(q), y + .088 * math.sin(q), .02, .03, .018, .15, q, bisel=.0015, afina=.65)
        if mal: [a.torno('metal', 0x2c2c31, [(.011, 0), (.009, .05), (0, .115)], 5, x + .052 * math.cos(q), y + .052 * math.sin(q), .345, facetado=True) for q in np.arange(6) * TAU / 6]; a.chama(x, y, .352, .045)
        if f == 'abandonado': a.entulho(x, y + .1, .01, .12, 40, .014, N)
    h = .115; e = .062
    if gondor: casas(a, [(s * .8 + .15 * math.cos(q) * -s, .02 + .15 * math.sin(q), .004, q, .034) for s in (-1, 1) for q in np.linspace(-1., 1., 6)], 'gondor', telha=T); a.muralha([(-.68, .3), (-.2, .36)], -.006, .022, .014, N); a.muralha([(.2, .36), (.68, .3)], -.006, .022, .014, N); [a.bandeira(s * .8, .02, .44, .07, 0x22252c) for s in (-1, 1)]; [a.torre(s * .2, .36, -.006, .018, .05, N, teto='cone', telha=T) for s in (-1, 1)]
    if mal:
        for s in (-1, 1): p = [(s * .13, 0), (s * .45, .0), (s * .76, .0)]; p = p[::-1] if s > 0 else p[::-1][::-1]; p = p if p[0][0] > p[-1][0] else p[::-1]; a.muralha(p, -.014, h + .014, e, N, 'rustica', forma='ponta', passo=.07); [a.torre(s * x, 0, -.014, .036, h * 1.42, E, 'rustica', teto='ameias', forma='ponta', lados=6, janela='ogiva', luz='luz') for x in (.33, .55)]
        # o portão único, de três vãos de ferro, sob o arco
        a.parede_arcos('rustica', E, .14, 0, -.14, 0, -.012, h * 1.28, .085, 1, vao=.62, alto=.8, ogiva=True); a.portal(0, -.0, -.012, .15, .118, .07, PI, E, 'rustica', folhas=0x232327, mat_folhas='metal', ogiva=True, teto='ameias', forma='ponta', lados=8, janela='ogiva', luz='luz'); [a.caixa('metal', 0x36363c, x, .045, -.01, .004, .006, .104, bisel=0) for x in np.linspace(-.066, .066, 7)]; [a.torno('metal', 0x2c2c31, [(.006, 0), (.004, .02), (0, .045)], 5, x, 0, h * 1.36, facetado=True) for x in np.linspace(-.11, .11, 7)]
        rampa(a, [(0, y0, -.004 - .006 * (y0 > .3)) for y0 in np.linspace(-.6, .6, 15)], .075, 0x39342f); [a.chama(s * .1, .075, .01, .024) or a.torno('metal', 0x2c2c31, [(.004, -.01), (.003, .008), (.008, .012)], 6, s * .1, .075, 0) for s in (-1, 1)]
        casas(a, [(sx * x, y0, -.004, a.r(0, 3), .04) for sx in (-1, 1) for y0 in (-.14, -.22, -.3) for x in np.arange(.14, .68, .085)], 'sombrio', andares=(1, 2), luz='luz', telha=T, parede=0x4c4a4c); a.arvores([], 'morta')
    if caiu:
        for s in (-1, 1): p = [(s * x, 0) for x in np.linspace(.16, .74, 9)]; p = p if s < 0 and False else p[::-1] if s > 0 else p; a.muralha(p, -.014, h, e, N, 'rustica', queda=lambda i: a.r(.05, .6))
        a.entulho(0, 0, -.006, .3, 160, .03, N); a.entulho(0, 0, -.006, .75, 200, .022, 0x4a4745); [a.caixa('metal', 0x29292d, x, y0, -.004, .06, .1, .004, q) for x, y0, q in ((-.05, .12, .5), (.09, .15, -.7))]; [a.torno('vao', 0x141212, [(t, 0), (0, .0005)], 18, x, y0, -.004, tampa=False) for x, y0, t in ((.2, -.25, .07), (-.32, -.2, .09))]
    return a


def himring(c):
    a = c.atelie(455); ruina = c.fase != 'ativo'; P, M, T = (0x8f8d87, 0x9b9992, 0x4b555c) if ruina else (0xb4b1a8, 0xcbc8be, 0x465867)
    c.fundacao(a, .47, .385, .36, relva=0x80845a, rocha=0x7d7a72, rug=.07, borda=.08); piso(a, 'relva' if ruina else 'calcamento', 0x7c7f58 if ruina else 0x98948a, .43, .35, .001); q = (lambda i: a.r(-.1, 1.)) if ruina else None; g = S; k = dict(mat='rustica', teto='cone', telha=T, janela='ogiva', queda=q)
    recinto(a, .42, .34, -.003, .062, .026, P, 26, (g,), 13, tr=2.5, th=1.5, **{**k, 'teto': 'ameias'}); patamar(a, 0, .03, .225, .19, 0, .02, P, 'rustica', 0x8d897d, contra=22); recinto(a, .2, .168, .017, .075, .022, M, 16, (g,), 8, tr=2.2, th=1.55, cy=.03, **k)
    if ruina:
        [a.casa_ruina(x, y, z, s * 1.4, s, s * .85, w, 0x93908a) for r in (.86, .7) for x, y, z, w, s in anel_de_casas(a, .42 * r, .001, .042, .81, folga=1.8, livre=lambda x, y: math.hypot(x / .245, (y - .03) / .21) > 1.05 and abs(x) > .03) if a.r() < .75]
        a.torno('rustica', M, [(.056, 0), (.05, .02), (.047, .075)], 8, 0, .05, .02, facetado=True, tampa=False); a.torno('rustica', 0x5d5b57, [(.038, .075), (.038, .004), (0, .003)], 8, 0, .05, .02, facetado=True, tampa=False); [a.caixa('rustica', M, .043 * math.cos(b), .05 + .043 * math.sin(b), .09, .012, .028, a.r(.006, .05), b, afina=.8) for b in np.arange(8) * TAU / 8 + .39]
        a.entulho(0, .05, .02, .15, 80, .016, P); a.entulho(0, 0, .001, .4, 120, .012, P); a.arvores([(a.r(-.38, .38), a.r(-.3, .3), .001, a.r(.008, .018)) for _ in range(80)], ('arbusto', 'tufo')); return a
    a.portal(0, -.34, 0, .04, .05, .036, 0, M, 'rustica', teto='cone', telha=T, janela='ogiva'); a.portal(0, -.138, .019, .032, .044, .03, 0, M, 'rustica', teto='cone', telha=T, janela='ogiva'); rampa(a, [(0, -.35, .0022), (0, -.22, .0024), (0, -.165, .018), (0, -.12, .0212)], .028, 0xa8a496)
    w = .02; a.torre(0, .05, w, .052, .13, P, 'rustica', teto='ameias', lados=8, janela='ogiva', andares=4, cor_det=M); a.torre(0, .05, w + .126, .034, .075, P, 'rustica', teto='cone', telha=T, lados=8, janela='ogiva', andares=3, cor_det=M, altura_teto=2.4); [a.torre(.066 * math.cos(b), .05 + .066 * math.sin(b), w, .016, .105, M, 'rustica', teto='cone', telha=T, janela='ogiva', altura_teto=3) for b in np.arange(4) * TAU / 4 + PI / 4]
    [salao(a, s * .125, .05, w, .1, .036, .036, PI / 2, 0xc2beb3, T, estilo='ogiva', andar=.017, alt=.7) for s in (-1, 1)]; salao(a, 0, .148, w, .11, .034, .034, 0, 0xc2beb3, T, estilo='ogiva', andar=.016, alt=.7)
    casas(a, [p for r, t in ((.87, .036), (.73, .036)) for p in anel_de_casas(a, .42 * r, .001, t, .81, livre=lambda x, y: math.hypot(x / .245, (y - .03) / .21) > 1.08 and abs(x) > .032, folga=1.45)], 'cinza', parede=0xb9b6ab, telha=T, mat='rustica'); [a.bandeira(.42 * math.cos(b), .34 * math.sin(b), .062, .055, 0xa33a2c) for b in S + TAU * (np.arange(8) + .5) / 8]; a.bandeira(0, .05, .31, .05, 0xa33a2c); return a


def tol_sirion(c):
    a = c.atelie(457); ruina = c.fase != 'ativo'; P, M, T = (0x7d7a74, 0x8a8780, 0x3f4347) if ruina else (0xdcd8ca, 0xefebde, 0x4b6c7c)
    with a.em(ang=-.69):
        def fz(X, Y): r = np.hypot(X / .24, Y / .34) * (1 + .07 * fbm(xyz(X * 6, Y * 6, 2), 3, 5)); f = fbm(xyz(X * 9, Y * 9, 1), 4, 9, crista=True) - .9; return -.02 + .037 * suave(r, 1., .78) + .022 * suave(r, .62, .25) + .008 * f * suave(r, .55, .8) * suave(r, 1., .85)
        z = monte(a, fz, .37, 1.02, verde=(0x5b5a45, 0x6d6850) if ruina else (0x5f8038, 0x87a54b), pedra=0x7c766a, na=150, nr=60, lim=(.35, .8)); q = (lambda i: a.r(-.1, .85)) if ruina else None; g = PI; zz = .0155
        recinto(a, .165, .235, zz - .004, .036, .015, P, 22, (g,), 11, tr=2.2, th=1.6, queda=q, vao=.036, teto='cone', telha=T, janela='ogiva'); a.rochas([(.235 * math.cos(b) * 1.0, .335 * math.sin(b), -.012, a.r(.008, .026)) for b in a.rng.uniform(0, TAU, 70) if abs(math.cos(b) + 1) > .03], 0x7f796d)
        a.ponte(-.47, 0, -.215, 0, .013, .024, 6, .02, P, faltando=(2, 3) if ruina else ()); trilha(a, [(-.215, 0), (-.165, 0), (-.1, .0), (-.06, .0)], .02, lambda x, y: max(z(x, y), .012), 0xb5ab95 if not ruina else 0x77726a); k = dict(lados=8, janela='ogiva', cor_det=M)
        if ruina:
            a.torno('rustica', P, [(.052, 0), (.045, .02), (.042, .06)], 8, 0, .03, .034, facetado=True, tampa=False); a.torno('rustica', 0x4b4946, [(.034, .06), (.034, .003), (0, .002)], 8, 0, .03, .034, facetado=True, tampa=False); [a.caixa('rustica', M, .039 * math.cos(b), .03 + .039 * math.sin(b), .088, .01, .026, a.r(.005, .045), b, afina=.8) for b in np.arange(8) * TAU / 8]
            a.entulho(.02, .02, .03, .11, 90, .013, P); a.entulho(0, 0, .015, .2, 70, .01, P); [a.casa_ruina(x, y, z(x, y) - .001, .04, .03, .024, a.r(0, 3), P) for x, y in ((.07, -.1), (-.06, -.12), (.0, -.16), (.08, .14), (-.07, .15))]; a.arvores([(x, y, z(x, y), a.r(.014, .032)) for x, y in ((a.r(-.2, .2), a.r(-.3, .3)) for _ in range(70)) if math.hypot(x / .21, y / .3) < 1 and math.hypot(x, y - .03) > .07], 'morta'); return a
        a.portal(-.165, 0, zz - .002, .024, .032, .02, S, M, teto='cone', telha=T, ogiva=True); patamar(a, 0, .03, .066, .066, .03, .042, M, contra=14)
        a.torre(0, .03, .042, .036, .1, M, teto='ameias', andares=4, **k); a.torre(0, .03, .14, .025, .06, M, teto='cone', telha=T, andares=3, altura_teto=3., **k); [a.torre(.05 * math.cos(b), .03 + .05 * math.sin(b), .04, .011, .064, P, teto='cone', telha=T, janela='ogiva', altura_teto=3) for b in np.arange(4) * TAU / 4 + PI / 4]
        H = [(x, y, z(x, y) - .001, w, t) for r, t in ((.8, .03), (.6, .03)) for x, y, _, w, t in anel_de_casas(a, .165 * r, 0, t, 1.42, livre=lambda x, y: math.hypot(x, y - .03) > .092 and not (x < 0 and abs(y) < .03), folga=1.5)]; casas(a, H, 'elfos', telha=T, parede=0xe6e1d2); salao(a, 0, -.105, z(0, -.105) - .002, .07, .03, .028, 0, 0xe6e1d2, T, estilo='ogiva', contra=False, andar=.013, alt=.75)
        [a.bandeira(.165 * math.cos(b), .235 * math.sin(b), .045, .042, 0x3f8a5a) for b in np.arange(8) * TAU / 8 + .3]; dock(a, .1, -.255, .014, .1, .006, P, S - .7); a.navio(.17, -.33, 0, .9, .055, 'elfico', 0xeef0e8); a.navio(.245, -.18, 0, 1.2, .05, 'elfico', velas=False)
        a.arvores([(x, y, z(x, y), a.r(.018, .034)) for x, y in ((a.r(-.23, .23), a.r(-.33, .33)) for _ in range(200)) if .8 < math.hypot(x / .22, y / .31) < 1.0 and not (x < 0 and abs(y) < .03)] + [(x, y, z(x, y), a.r(.014, .024)) for x, y in ((a.r(-.13, .13), a.r(-.2, .2)) for _ in range(40)) if math.hypot(x, y - .03) > .08 and all(math.hypot(x - h[0], y - h[1]) > .034 for h in H) and abs(y + .105) > .03], ('faia', 'salgueiro', 'betula', 'carvalho'))
    return a
