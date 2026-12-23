"""Paisagens das fotografias: Númenor na Queda e as terras da Terceira Era. Ferramentas em natureza.py."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU
from comum import *
from escultura import normais
from imladris import _segmentos, riacho
from natureza import (Chao, Lago, PI, bosque_antigo, celulas, curva, distancia, encolher, espalhar, flores, fumaca, fuste, halo, junto, nevoa, pessoas, ramo, seixos, visada, _coluna)


def fita(a, mat, cor, P, larg, z, alt=.001, alfa=None):
    """Faixa pousada no chão z(x, y): estradas, lava, espuma."""
    Q = curva(np.asarray(P, float)[:, :2], max(larg * .8, .008)); d = np.gradient(Q, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); l = np.c_[-d[:, 1], d[:, 0]]; k, n = len(Q), 5; t = np.linspace(-1, 1, n); X, Y = Q[:, None, 0] + l[:, None, 0] * t * larg / 2, Q[:, None, 1] + l[:, None, 1] * t * larg / 2; Z = z(X, Y) + alt; V = np.stack([X, Y, Z], -1).reshape(-1, 3); i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n - 1), indexing='ij')); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]
    C = cor(V) if callable(cor) else np.tile(lin(cor), (len(V), 1)); C = C if alfa is None else np.c_[C, np.tile(alfa * (1 - np.abs(t) ** 2), k)]; a.add(mat, V, F, C, organico=mat not in ('veu', 'luz'), uv=np.zeros((len(V), 2)) if mat in ('veu', 'luz') else None)


# ------------------------------------------------------------------ a Queda
def numenor(c):
    a = c.atelie(21)
    def f(X, Y):
        n = fbm(xyz(X * 3, Y * 3, 1), 5, 201, crista=True) - .9; m = fbm(xyz(X * 1.4, Y * 1.4, 5), 3, 202); q = np.hypot((X - .12) / .62, Y / 1.45) + .13 * m + .06 * n; ilha = .062 * suave(q, 1., .86) + .09 * suave(np.hypot((X + .05) / .3, (Y - .62) / .4), 1., .1); r = np.hypot(X + .75, Y - 1.75); s = np.arctan2(Y - 1.75, X + .75); monte = 1.12 * np.maximum(1 - (r + .06 * n) / 1.12, 0) ** 1.35 + .05 * np.sin(s * 9 + 3 * m) * suave(r, .1, .4) * suave(r, 1., .6); cr = suave(r, .12, .05) * .12; return -.03 + np.maximum(ilha + .012 * n * suave(q, 1., .8), np.where(r < 1.12, monte - cr, 0))
    lav = [[(-.75, 1.75), (-.62, 1.6), (-.5, 1.42), (-.42, 1.2), (-.3, 1.02)], [(-.75, 1.75), (-.72, 1.5), (-.68, 1.25), (-.7, 1.0)], [(-.75, 1.75), (-.5, 1.72), (-.25, 1.62), (.02, 1.6)]]; dl = [distancia(curva(l), 2.6) for l in lav]
    def cor(x, y, z, g, n1, n2, C, k): mo = suave(np.hypot(x + .75, y - 1.75), 1.15, .95); C = misto(C, misto(0x4a4642, 0x262422, np.clip(.5 + .7 * n2, 0, 1)), mo); C = misto(C, 0x4d4a44, suave(z, .024, .008)); return misto(C, 0xa84a20, .6 * suave(np.min([d(x, y) for d in dl], axis=0), .07, .02) * mo)
    ch = Chao(c, a, f, 2.7, n=250, solto=True, cor=cor, orla=(.94, 1.), borda=.006, verde=(0x4b6632, 0x74864a), denso=.42)
    for l, w in zip(lav, (.045, .03, .026)): fita(a, 'luz', (1., .42, .1), l, w, ch.sup, .006)
    a.torno('luz', (1., .5, .14), [(.1, 0), (.0, .012)], 20, -.75, 1.75, ch.z(-.75, 1.75) + .01, tampa=False); fumaca(a, -.75, 1.75, ch.z(-.75, 1.75) + .05, 1.25, .12, 0x2d2b2d, (.35, -.3), 22, 3.4, 0x55555c); [fumaca(a, -1.35 + .8 * k, -.5 + .95 * k, 2.35, .12, .32, 0x34363c, (4., 2.), 5, 1.2, 0x4a4d55) for k in range(3)]
    # a onda: costas longas, crista que se dobra, face côncava com veios de espuma
    U = np.array([(-1.75, -.02), (-1.3, .06), (-.95, .2), (-.62, .43), (-.36, .69), (-.14, .89), (.06, .985), (.25, 1.), (.42, .95), (.54, .85), (.585, .74), (.56, .67), (.5, .71), (.4, .79), (.27, .82), (.14, .78), (.03, .68), (-.05, .54), (-.08, .39), (-.05, .25), (.04, .13), (.2, .05), (.42, .015), (.75, -.02)]); u = np.linspace(0, len(U) - 1, 92); perf = np.stack([np.interp(u, np.arange(len(U)), U[:, i]) for i in (0, 1)], 1)
    for _ in range(3): perf[1:-1] = (perf[:-2] + 2 * perf[1:-1] + perf[2:]) / 4
    m = 130; s = np.linspace(0, 1, m); Y = -2.75 + 3.75 * s; alt = 1.02 * suave(s, -.04, .3) * (1 - .66 * suave(s, .5, 1.)) * (1 + .07 * np.sin(s * 23)) + .02; X0 = -1.12 - .42 * np.sin(s * 2.3 + .2) + .06 * np.sin(s * 14) + .25 * suave(s, .7, 1.); fr = .55 + .45 * suave(s, .02, .35)
    P = np.stack([X0[:, None] + perf[None, :, 0] * alt[:, None] * fr[:, None] * 1.05, np.broadcast_to(Y[:, None], (m, len(perf))) + .1 * perf[None, :, 1] * alt[:, None], np.maximum(perf[None, :, 1], -.02) * alt[:, None]], -1); k = len(perf); v = np.arange(k) / k; est = fbm(xyz(v[None] * 7, s[:, None] * 46, 3), 4, 203); gr = fbm(xyz(v[None] * 22, s[:, None] * 30, 8), 3, 204); P += (np.stack([gr, 0 * gr, gr], -1) * .014 + np.stack([est, 0 * est, est], -1) * .02) * np.minimum(alt[:, None, None] * 2, 1)
    dentro = suave(v, .5, .62)[None] * np.ones((m, 1)); lume = suave(np.abs(v - .7), .2, .02)[None] * np.ones((m, 1)); C = misto(misto(0x1f4f49, 0x2f7565, np.clip(.5 + .8 * est, 0, 1)), 0x5fb896, .6 * dentro * lume); esp = np.clip(suave(np.abs(v - .41), .13, .02)[None] * (.75 + est) + suave(est + .3 * dentro, .34, .72) * .85 + suave(v, .86, .97)[None] * (.6 + est) + .7 * suave(gr, .45, .8), 0, 1); C = misto(C, 0xf2f8f6, esp); i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing='ij')); F = np.c_[i * k + j, i * k + j + 1, i * k + k + j + 1, i * k + k + j]; V = P.reshape(-1, 3); N = normais(V, F); F = F if N.reshape(m, k, 3)[m // 3, 10, 2] > 0 else F[:, ::-1]; a.add('polido', V, F, C.reshape(-1, 3), organico=True)
    for i in range(6, m - 2, 3):   # a coroa de espuma e o borrifo que o vento leva
        for q in (34, 39):
            if a.r() < .82: x, y, z = P[i, q]; e = .06 * alt[i] * a.r(.5, 1.25); a.rochas([(x + a.r(-.03, .03), y, z - e * .3, e, e, e * .7, a.r(0, 6))], 0xf4f9f8, mat='folhagem')
        x, y, z = P[i, 36]; h = alt[i] * a.r(.12, .3); a.add('veu', [(x - .06, y - .06, z - .02), (x - .02, y + .07, z - .02), (x - h * 1.3, y + .1, z + h), (x - h * 1.4, y - .08, z + h * .8)], [(0, 1, 2, 3)], [(.94, .98, .98, .5), (.94, .98, .98, .5), (.94, .98, .98, 0.), (.94, .98, .98, 0.)], np.zeros((4, 2)))
    a.rochas([(P[i, -6][0] + a.r(-.06, .08), P[i, -6][1], .0, a.r(.03, .08) * min(1, alt[i] * 1.6)) for i in range(4, m - 2)], 0xe9f3f2, .6, mat='folhagem')
    # vagas em volta e espuma na costa
    for w in range(15):
        x0, y0, L, h = .8 + .24 * (w % 5) + a.r(-.06, .06), -2.1 + .3 * w + a.r(-.1, .1), a.r(.5, 1.), a.r(.018, .04); t = np.linspace(-1, 1, 15); q = np.linspace(-1, 1, 7); X, Yy = np.meshgrid(q, t); H = h * np.exp(-(X * 2.) ** 2) * (1 - t[:, None] ** 2); V = np.stack([x0 + X * .11 + .07 * np.sin(Yy * 2.2 + w), y0 + Yy * L * .5, H - .004], -1).reshape(-1, 3); i, j = (g.ravel() for g in np.meshgrid(np.arange(14), np.arange(6), indexing='ij')); F = np.c_[i * 7 + j, i * 7 + j + 1, i * 7 + 7 + j + 1, i * 7 + 7 + j]; a.add('polido', V, F, misto(0x23504f, 0xe6f1f0, suave(H / h, .72, .98).ravel() * np.clip(.7 + fbm(V * 20, 2, w), 0, 1)), organico=True)
    a.rochas([(.12 + .66 * math.cos(q) * a.r(.95, 1.12), 1.45 * math.sin(q) * a.r(.95, 1.05), -.012, a.r(.018, .05)) for q in a.rng.uniform(-1.45, 1.25, 60)], 0x3d3b38); a.rochas([(.12 + .7 * math.cos(q) * a.r(.98, 1.14), 1.45 * math.sin(q) * a.r(.98, 1.08), -.004, a.r(.012, .03)) for q in a.rng.uniform(-1.45, 1.25, 80)], 0xeaf3f3, .5, mat='folhagem')
    # a cidade branca
    livre = lambda x, y: ch.z(x, y) > .026 and ch.sup(x + .03, y) > .02; L = [(x, y, ch.z(x, y) - .003, g, t) for x in np.arange(-.14, .62, .062) for y in np.arange(-1.12, .98, .062) for x, y, g, t in ((x + a.r(-.016, .016), y + a.r(-.016, .016), PI / 2 + a.r(-.12, .12), a.r(.034, .046)),) if livre(x, y) and a.r() < .8 and math.hypot(x - .24, y + .1) > .13 and math.hypot(x + .05, y - .62) > .13]; casas(a, L, 'gondor', (1, 2, 3), parede=0xf3eee0, telha=0x9c5a44)
    z = ch.z(.24, -.1) - .004; patamar(a, .24, -.1, .1, .1, z - .02, z + .014, 0xece6d6); a.torno('claro', 0xf4efe2, [(.05, 0), (.05, .06), (.055, .064)], 32, .24, -.1, z + .014); a.cupula('metal', 0xc9b26a, .24, -.1, z + .078, .052, .055); [a.torre(.24 + .085 * math.cos(q), -.1 + .085 * math.sin(q), z + .014, .011, .13, 0xf4efe2, 'cantaria', 'cone', 0x7d8a96, luz='luz') for q in np.arange(4) * TAU / 4 + .78]
    z = ch.z(-.05, .62) - .006; a.torre(-.05, .62, z, .035, .3, 0xf4efe2, 'cantaria', 'cone', 0x7d8a96, luz='luz', andares=6); recinto(a, .1, .1, z - .004, .05, .014, 0xe9e2d2, 10, cx=-.05, cy=.62)
    P2 = [(x, y) for x, y in ((.12 + .56 * math.cos(q), 1.3 * math.sin(q)) for q in np.linspace(-1.1, .75, 15))]; [a.muralha([p, q], min(ch.z(*p), ch.z(*q)) - .02, .05, .016, 0xe4dccb, m=.006, passo=.06) for p, q in zip(P2, P2[1:]) if min(ch.z(*p), ch.z(*q)) > .012]
    for x, y, g, l in ((.86, -.25, 2.6, .11), (.95, .35, .8, .1), (.8, -.75, 1.9, .09)):
        with a.em(x, y, .006, g): a.navio(0, 0, 0, .0, l, 'numenor', 0xe9e2cf, velas=False)
    for x, y, z0, sem in ((-.4, .95, 2.3, 1), (-1.3, -.9, 2.4, 2), (.3, 2.1, 2.2, 3)):   # raios
        rg = np.random.default_rng(sem); n = 11; q = np.linspace(0, 1, n); a.tubo('luzfria', (.85, .92, 1.), np.c_[x + np.cumsum(rg.normal(0, .06, n)), y + np.cumsum(rg.normal(0, .06, n)), z0 * (1 - q * .72)], .009, 4, .003)
    return a


# ------------------------------------------------------------------ Eriador e as montanhas
def emyn_beraid(c):
    a = c.atelie(22); M = [(0, 0, .5, .13), (.12, .5, .38, .082), (-.12, -.48, .36, .076), (-.75, .15, .4, .06), (.72, -.3, .42, .055), (-.55, -.72, .36, .05), (.7, .5, .4, .05)]; tri = curva([(.95, -.55), (.62, -.32), (.36, -.3), (.2, -.16), (.1, -.04), (.02, -.02)], .02)
    f = lambda X, Y: .012 + sum(h * suave(np.hypot(X - x, Y - y) + .05 * fbm(xyz(X * 3, Y * 3, x * 9), 3, 211), r, r * .08) for x, y, r, h in M) + .01 * fbm(xyz(X * 5, Y * 5, 1), 4, 212)
    ch = Chao(c, a, f, 1.15, n=170, cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0xb3a37c, .75 * suave(_segmentos(tri, x, y)[0] + .003 * n2, .012, .006)), verde=(0x5e7f36, 0x9aa956))
    B, T = 0xf2efe6, 0xe3e0d6
    for i, (x, y, h, r) in enumerate(((0, .0, .4, .03), (.12, .5, .235, .022), (-.12, -.48, .22, .021))):   # Elostirion no meio
        z = ch.z(x, y) - .004; a.torno('cantaria', T, [(r * 2.3, -.02), (r * 2.2, .006), (r * 1.8, .008), (r * 1.75, .014), (r * 1.4, .016)], 32, x, y, z); a.torno('claro', B, [(r * 1.28, .014), (r * 1.06, h * .1), (r * .86, h * .74), (r * .84, h * .76)], 32, x, y, z, liso=True, tampa=False)
        for u in (.2, .42, .62): a.torno('cantaria', T, [(r * (1.06 - .25 * u), 0), (r * (1.16 - .25 * u), r * .1), (r * (1.04 - .25 * u), r * .22)], 32, x, y, z + h * u, tampa=False)
        a.torno('cantaria', T, [(r * .84, h * .74), (r * 1.2, h * .79), (r * 1.22, h * .8), (r * 1.12, h * .8)], 32, x, y, z)
        for q in np.arange(10) * TAU / 10: a.tubo('claro', B, [(x + r * .95 * math.cos(q), y + r * .95 * math.sin(q), z + h * .8), (x + r * .95 * math.cos(q), y + r * .95 * math.sin(q), z + h * .88)], r * .09, 6)
        a.torno('luzfria' if i == 0 else 'claro', (.82, .92, 1.) if i == 0 else B, [(r * .5, h * .8), (r * .5, h * .88)], 16, x, y, z, tampa=False); a.torno('cantaria', T, [(r * 1.08, h * .88), (r * 1.16, h * .89), (r * 1.08, h * .9)], 32, x, y, z); a.coruchéu('telha', 0x8fa3ad, x, y, z + h * .9, r * 1.1, h * .24, 24, ouro=0xdfe5e8)
        a.portal(x, y - r * 1.2, z + .012, r * .7, h * .09, r * .3, 0, B, ogiva=True, torres=False)
        for u in np.arange(.14, .72, .075): q = u * 26 + i; rr = r * (1.05 - .24 * u); a.janelas(x + rr * math.cos(q) + r * .3 * math.sin(q), y + rr * math.sin(q) - r * .3 * math.cos(q), x + rr * math.cos(q) - r * .3 * math.sin(q), y + rr * math.sin(q) + r * .3 * math.cos(q), z + h * u, h * .035, r * .6, r * .3, 'ogiva', T, luz='luz')
    ch.plantar(a, 1200, ('arbusto',), (.006, .013), lambda x, y: .8 if fbm(xyz(x * 5, y * 5, 2), 2, 213) > .1 else .05, (0x6f7f3a, 0xb9a43e, 0x5f7336)); ch.plantar(a, 60, ('carvalho', 'betula'), (.03, .045), lambda x, y: .5 if math.hypot(x, y) > .5 else 0); seixos(a, ch, 110, (.005, .018), 0xa19c8d); pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((.16, -.12), (.17, -.13), (.06, -.05))], .008, (0xc9cdd0, 0x8a98a8)); return a


def hithaeglir(c):
    a = c.atelie(23); gel = curva([(-.1, -.25), (-.16, -.6), (-.05, -1.0), (-.22, -1.5), (-.1, -2.05), (-.25, -2.5)], .05)
    def f(X, Y):
        r = np.hypot(X, Y); an = np.arctan2(Y, X); n = fbm(xyz(X * 1.5, Y * 1.5, 1), 5, 221, crista=True) - .87; cr = fbm(xyz(np.cos(an) * 2.2, np.sin(an) * 2.2, r * .5), 4, 222, crista=True) - .85; corpo = .3 * r * suave(r, 2.9, 1.); chifre = .24 * np.maximum(1 - r / .5, 0) ** 1.2 + .1 * suave(np.hypot(X - .34, Y - .1), .32, .02) + .08 * suave(np.hypot(X + .36, Y + .02), .3, .02); vale = suave(_segmentos(gel, X, Y)[0], .34, .06); return np.maximum(.012, (corpo + (.2 * cr + .13 * n) * suave(r, .12, .9) + chifre) * (1 - .62 * vale))
    def cor(x, y, z, g, n1, n2, C, k):
        r = np.hypot(x, y); verm = misto(0x9a5b48, 0x5d362f, np.clip(.45 + .5 * n1 + .45 * n2, 0, 1)); ro = misto(0x7d8087, 0x484b52, np.clip(.45 + .5 * n1 + .4 * n2, 0, 1)); ro = misto(ro, verm, suave(r + .25 * n1, 1.5, 1.)); neve = misto(0xf5f8fb, 0xc0d0de, np.clip(.3 + .7 * n2, 0, 1)); C = ro * k[:, None] + neve * (1 - k[:, None]); C = misto(C, neve, suave(r + .03 * n2, .16, .08)); return misto(C, misto(0xdde9f0, 0x9fbacb, np.clip(.5 + n2 + .5 * np.sin(y * 60), 0, 1)), suave(_segmentos(gel, x, y)[0] + .04 * n1, .16, .08))
    ch = Chao(c, a, f, 2.9, n=250, estica=True, cor=cor, lim=(1.45, 2.05), mats=('reboco', 'rocha'), borda=.03, denso=.42)
    with a.grupo('Pontos no relevo'): pass
    for i, (x, y, r) in enumerate(((-1.5, -1.3, 1.), (1.5, -1.2, 1.), (1.2, 1.5, 1.1), (-1.5, 1.2, 1.))):
        with a.grupo(f'Névoa {i + 1}', 'Pontos no relevo', mat4(x, y, ch.z(x, y) + .06)): nevoa(a, 0, 0, 0, r, r * .6, .28, (.92, .95, .98), 4, .2, i)
    return a


def ered_nimrais(c):
    a = c.atelie(24); M = [(0, 0, .55, .17), (-.95, -.35, .5, .13), (.85, -.55, .5, .14), (-.35, -1.35, .55, .16), (1.45, -1.35, .5, .15), (-1.7, -1.2, .5, .15), (.45, 1.1, .5, .07), (-1.2, .9, .5, .07)]; est = curva([(-2.4, .55), (-1.6, .35), (-.8, .5), (-.1, .72), (.7, .55), (1.5, .75), (2.4, .5)], .04); sob = curva([(-.1, .72), (.12, .5), (-.08, .36), (.12, .22), (.02, .1)], .02)
    f = lambda X, Y: .02 + sum(h * suave(np.hypot(X - x, (Y - y) * 1.08) + .07 * fbm(xyz(X * 2.4, Y * 2.4, x * 7), 3, 231), r, r * .1) for x, y, r, h in M) + .016 * fbm(xyz(X * 2.6, Y * 2.6, 1), 5, 232)
    ch = Chao(c, a, f, 2.5, n=210, cor=lambda x, y, z, g, n1, n2, C, k: misto(misto(C, 0x7c776c, .6 * suave(n2 + .4 * n1, .45, .8)), 0xa9987a, .75 * np.maximum(suave(_segmentos(est, x, y)[0] + .006 * n2, .022, .012), suave(_segmentos(sob, x, y)[0], .012, .006))), verde=(0x4d6732, 0x808b4b), denso=.45)
    def farol(m):   # plataforma de pedra, pilha de toras cruzadas, chama e casa dos vigias
        m.torno('rustica', 0x8d877a, [(.062, -.03), (.056, .008), (.05, .008)], 14); g = 0
        for i in range(7):
            L = .062 - .005 * i
            for s in (-1, 0, 1): d = s * L * .36; m.tubo('madeira', 0x4a3524, [(-L / 2, d, .012 + .007 * i), (L / 2, d, .012 + .007 * i)] if i % 2 else [(d, -L / 2, .012 + .007 * i), (d, L / 2, .012 + .007 * i)], .0038, 5)
        for x, y, h, e in ((0, 0, .1, 1), (.013, .006, .07, .8), (-.013, .004, .075, .8), (.002, -.014, .06, .8), (-.004, .015, .062, .8)): m.torno('luz', (1., .55, .16), [(h * .16 * e, 0), (h * .27 * e, h * .2), (h * .17 * e, h * .55), (0, h)], 7, x, y, .05, liso=True, tampa=False)
        m.casa(.1, .02, -.004, .036, .024, .014, .3, 0x9a9488, 0x5c5348, 'rustica', chamine=True, luz='luz')
    for i, (x, y, r, h) in enumerate(M[:6]): z = ch.z(x, y); a.carimbar(('farol',), farol, [mat4(x, y, z, i * 1.1, 1. if i == 0 else .85)]); fumaca(a, x, y, z + .14, .42, .018, 0x5a4a42, (.5, .15), 16, 3.2, 0x8a8280); halo(a, x, y, z + .012, .15, (1., .55, .2), .5)
    seixos(a, ch, 520, (.008, .032), 0x8c877b, lambda x, y: .75 if fbm(xyz(x * 3, y * 3, 6), 2, 233) > .05 else .08); ch.plantar(a, 1500, ('pinheiro', 'abeto', 'carvalho'), (.04, .062), lambda x, y: .8 if fbm(xyz(x * 1.7, y * 1.7, 9), 2, 234) > .16 and min(math.hypot(x - p[0], y - p[1]) for p in M[:6]) > .3 else 0, (0x34482f, 0x3e5233)); ch.plantar(a, 1500, ('arbusto',), (.006, .012), lambda x, y: .5, (0x6f7d44, 0x5e7038)); x, y = -.5, .55
    for k in range(2):   # o cavaleiro que leva a notícia pela estrada
        with a.em(x + k * .06, y - k * .01, ch.z(x, y) + .002, .2, .016): m = (0x4a3626, 0xd8d8d6)[k]; a.caixa('madeira', m, 0, 0, .42, .8, .24, .3); a.tubo('madeira', m, [(.34, 0, .62), (.6, 0, .95), (.78, 0, .85)], .1, 6, .06); [a.tubo('madeira', m, [(s * .3, t * .08, .45), (s * .5, t * .08, 0)], .05, 4, .03) for s in (-1, 1) for t in (-1, 1)]; a.torno('tecido', 0x3f4f63, [(.2, .68), (.13, 1.15), (0, 1.3)], 7)
    return a


# ------------------------------------------------------------------ florestas da Terceira Era
def _retorcida(cs, r0, raizes, n=9, L=.34, torce=.95, sobe=.0, sem=0, torto=.13, pend=False):
    """Árvore velha e torta: tronco grosso, raízes que serpenteiam pelo chão e galhos em cotovelo."""
    def fazer(k, m):
        rg = np.random.default_rng(sem + k); fol = []; ax = fuste(m, .82, r0 * rg.uniform(.85, 1.2), *cs, sem + k, raizes, torto, .42, 1.7, 14, 15, .085)
        for i in range(raizes + 2):   # raízes à mostra
            q = i * TAU / (raizes + 2) + rg.uniform(-.2, .2); R = [(math.cos(q) * r0 * 1.1, math.sin(q) * r0 * 1.1, .07)]; d = q
            for s in range(5): d += rg.normal(0, .45); u = R[-1]; R.append((u[0] + math.cos(d) * .055, u[1] + math.sin(d) * .055, max(.07 - .022 * (s + 1), -.012) + .014 * (s % 2)))
            m.tubo('folhagem', misto(cs[0], cs[1], .3), R, r0 * .36, 6, r0 * .08)
        for i in range(n):
            u = .4 + .6 * i / (n - 1); q = i * 2.4 + rg.uniform(-.3, .3); ramo(m, cs[0], ax(u * .8), (math.cos(q), math.sin(q), .35), L * rg.uniform(.8, 1.2) * (1.2 - .4 * i / n), r0 * .34, 2 if i % 2 else 1, rg, fol, torce, sobe, 2, 'folhagem')
        if pend:   # barbas de líquen
            for px, py, pz, s in fol[::2]:
                for _ in range(2): x, y, h = px + rg.normal(0, .02), py + rg.normal(0, .02), rg.uniform(.04, .11); w = .008; m.add('tecido', [(x - w, y, pz), (x + w, y, pz), (x + w * .3, y + .004, pz - h), (x - w * .3, y - .004, pz - h * .9)], [(0, 1, 2, 3)], misto(0x9fae84, 0x6d7f5c, rg.random()), np.zeros((4, 2)))
        return fol
    return fazer


def fangorn(c):
    a = c.atelie(25); vis = visada(c, .075, .14); rio = [(-.62, .36), (-.42, .22), (-.24, .17), (-.1, .04), (.06, -.0), (.2, -.12), (.38, -.18), (.6, -.36)]
    ch = Chao(c, a, lambda X, Y: .026 + .022 * fbm(xyz(X * 4.5, Y * 4.5, 1), 4, 241) + .03 * suave(np.abs(X * .5 + Y * .86), .05, .35) + .03 * (X * -.86 + Y * .5) , .66, n=170, rios=[(rio, .02, .012)], verde=(0x3f5e2a, 0x6f8f3e), pedra=(0x6c7259, 0x454a3b), cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0x4c4430, .55 * suave(n2 + .5 * n1, .1, .7))); r = ch.dist[0]
    P = espalhar(a, ch, 42, .085, lambda x, y: r(x, y) > .05 and vis(x, y), (.17, .27)); bosque_antigo(a, 'fangorn', 5, _retorcida((0x66664a, 0x3c3a2a), .058, 6, sem=251, pend=True), P, 1, (0x53743a, 0x44632f, 0x64823f, 0x3d5a33), 1.15, livre=visada(c, .05, .1))
    seixos(a, ch, 620, (.005, .017), 0x6f7a50, lambda x, y: float(suave(r(x, y), .06, .02)) + .12); a.rochas([(x, y, z - .004, a.r(.005, .012)) for x, y, z in ch.rios[0][0][8:-8:5] for x, y in ((x + a.r(-.014, .014), y + a.r(-.014, .014)),)], 0x5f6a4c)
    ch.plantar(a, 2200, ('tufo', 'arbusto'), (.005, .012), lambda x, y: .6 if r(x, y) > .024 else 0, (0x5f8a36, 0x4d7530, 0x779c46)); ch.plantar(a, 260, ('carvalho', 'faia'), (.05, .09), lambda x, y: .9 if r(x, y) > .16 and vis(x, y) else 0, 0x46632f)
    with a.em(.02, .085, ch.z(.02, .085), -.6, .034):   # um Ent parado entre as árvores
        t1, t2 = 0x6d6248, 0x4d5a34; a.tubo('folhagem', t1, [(-.1, 0, 0), (-.08, 0, .4), (0, 0, .5)], .07, 7, .09); a.tubo('folhagem', t1, [(.12, .04, 0), (.1, .02, .4), (0, 0, .5)], .07, 7, .09); a.tubo('folhagem', t1, [(0, 0, .45), (.01, 0, .75), (0, 0, 1.0)], .13, 9, .09); a.tubo('folhagem', t1, [(0, 0, .85), (.22, -.05, .7), (.26, -.14, .42)], .045, 5, .02); a.tubo('folhagem', t1, [(0, 0, .85), (-.2, -.06, .66), (-.24, -.12, .36)], .045, 5, .02); a.esfera('folhagem', t2, 0, 0, 1.06, .1, .1, .12, 8); a.tubo('folhagem', 0x8c9468, [(0, -.09, 1.02), (0, -.12, .8), (0, -.08, .62)], .05, 5, .01)
    pessoas(a, [(-.02, .1, ch.z(-.02, .1)), (-.03, .092, ch.z(-.03, .092))], .0065, (0x5f6b52, 0x6b5a3f)); [nevoa(a, x, y, ch.z(x, y) + .03, .28, .22, .12, (.72, .84, .68), 3, .07, i) for i, (x, y) in enumerate(((-.2, .14), (.15, .1), (-.35, -.2)))]; return a


def _teia(a, p, q, h, queda):
    """Teia entre dois troncos: leque translúcido com fios."""
    p, q = np.array(p, float), np.array(q, float); n, m = 9, 6; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); X = p[None, None] + (q - p) * u[..., None]; b = np.sin(u * PI); X[..., 2] += h * (1 - v) * (.72 + .28 * np.abs(2 * u - 1)) - queda * b * (.3 + v) ; i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij')); a.add('veu', X.reshape(-1, 3), np.c_[i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j], np.c_[np.tile((.78, .82, .84), (n * m, 1)), (.2 + .12 * (np.arange(n * m) % 2))], np.zeros((n * m, 2)))
    for k in range(0, m): a.tubo('tecido', 0xc9ced0, X[k], .0007, 3)
    for k in range(1, n - 1, 2): a.tubo('tecido', 0xc9ced0, X[:, k], .0006, 3)


def floresta_trevas(c):
    a = c.atelie(26); vis = visada(c, .055, .1); tri = curva([(-.7, -.05), (-.45, .01), (-.2, -.03), (.05, .02), (.3, -.03), (.52, .03), (.7, .0)], .02); d = distancia(tri, .8)
    ch = Chao(c, a, lambda X, Y: .02 + .016 * fbm(xyz(X * 5, Y * 5, 1), 4, 261) + .024 * suave(_segmentos(tri, X, Y)[0], .015, .16), .66, n=150, verde=(0x2f3524, 0x4a4a30), cor=lambda x, y, z, g, n1, n2, C, k: misto(misto(C, 0x40362a, .5 * suave(n2, -.1, .5)), 0x574a38, .85 * suave(_segmentos(tri, x, y)[0] + .004 * n2, .016, .007)))
    P = espalhar(a, ch, 54, .068, lambda x, y: d(x, y) > .034 and vis(x, y), (.17, .27)); bosque_antigo(a, 'trevas', 5, _retorcida((0x4a4038, 0x282320), .05, 6, sem=271, torce=1.05, sobe=-.03), P, 1, (0x37482f, 0x2e3e2c, 0x434f33), 1.1, livre=visada(c, .035, .08))
    perto = sorted(P, key=lambda p: d(p[0], p[1])); feitas = 0
    for i, p in enumerate(perto[:34]):
        for q in perto[i + 1:34]:
            L = math.hypot(p[0] - q[0], p[1] - q[1])
            if .05 < L < .14 and feitas < 22 and a.r() < .5: z = a.r(.02, .07); _teia(a, (p[0], p[1], p[2] + z), (q[0], q[1], q[2] + z + a.r(-.01, .02)), a.r(.035, .07), .02); feitas += 1
    ch.plantar(a, 420, ('pinheiro', 'abeto', 'morta'), (.06, .12), lambda x, y: .9 if d(x, y) > .1 and vis(x, y) else 0, (0x26302a, 0x2c342a)); ch.plantar(a, 1300, ('arbusto', 'tufo'), (.004, .01), lambda x, y: .5 if d(x, y) > .016 else 0, (0x39452c, 0x4a4a30)); seixos(a, ch, 160, (.003, .009), 0x4f4f48)
    for _ in range(26):   # olhos no escuro
        x, y = a.r(-.55, .55), a.r(-.5, .5)
        if .05 < d(x, y) < .3 and vis(x, y): z, g = ch.z(x, y) + a.r(.01, .05), a.r(0, 6); [a.torno('luzmorgul', (.6, 1., .5), [(0, 0), (.0011, .0011), (0, .0022)], 5, x + s * .0022 * math.cos(g), y + s * .0022 * math.sin(g), z, tampa=False) for s in (-1, 1)]
    pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((.1, .012), (.115, .008), (.13, .0), (.147, -.004), (.16, -.008), (.176, -.01))], .0065, (0x5a6a4a, 0x7a5a3a, 0x4a5a78, 0x8a7a4a)); [nevoa(a, x, y, ch.z(x, y) + .02, .24, .2, .18, (.5, .56, .54), 4, .07, i) for i, (x, y) in enumerate(((.25, .0), (-.1, .25), (.0, -.28), (.45, .1)))]; return a


# ------------------------------------------------------------------ águas da Terceira Era
def rio_anduin(c):
    a = c.atelie(27); RIO = curva([(.68, 2.89), (.63, 2.4), (.76, 1.88), (.8, 1.45), (.58, 1.01), (.35, .58), (.12, .14), (-.1, -.29), (-.32, -.72), (-.54, -1.16), (-.78, -1.59), (-1.23, -2.04)], .05); d = distancia(RIO, 1.7); ILHAS = [(.42, .72, .2, .05, 1.05), (.26, .46, .15, .04, 1.1), (.06, .12, .19, .05, 1.15), (.2, .1, .08, .022, 1.1), (-.16, -.3, .14, .036, 1.1), (-.02, -.42, .1, .028, 1.15), (-.4, -.78, .15, .04, 1.1), (.68, 1.1, .16, .045, .9)]; M = .3
    def f(X, Y):
        n = fbm(xyz(X * 4, Y * 4, 1), 4, 281); q = _segmentos(RIO, X, Y)[0] + .05 * n; Z = -.02 + .034 * suave(q, M, M + .06) + .13 * suave(q + .1 * fbm(xyz(X * 1.4, Y * 1.4, 4), 3, 282), .5, 1.25)
        for x, y, rx, ry, g in ILHAS: u, v = (X - x) * math.cos(g) + (Y - y) * math.sin(g), -(X - x) * math.sin(g) + (Y - y) * math.cos(g); Z = np.maximum(Z, -.02 + .03 * suave(np.hypot(u / rx, v / ry) + .3 * n, 1.15, .75))
        return Z
    T = lambda x, y: 2.5 * c.terreno(x, y); ch = Chao(c, a, f, 1.55, n=230, cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0xc2ab7c, .85 * suave(z - T(x, y), .009, .0045)), verde=(0x6e7a38, 0xa79f56), orla=(.8, 1.), borda=.004, denso=.45); ch.espelho(a, .003, 1.45, 80, 0x4f7a80, lambda X, Y: _segmentos(RIO, X, Y)[0] < M + .12)
    vis = visada(c, .12, .3); ch.plantar(a, 5200, ('carvalho', 'faia', 'betula', 'carvalho'), (.04, .07), lambda x, y: vis(x, y) * (1. if fbm(xyz(x * 2, y * 2, 7), 2, 283) > -.1 else .2) if d(x, y) > M + .07 else 0, (0xb5582a, 0xc98a34, 0x8f3f26, 0x9a8a3a, 0x6f7f36, 0xd0a040)); ch.plantar(a, 5200, ('junco', 'junco', 'arbusto'), (.008, .016), lambda x, y: 1. if d(x, y) < M + .07 else .05, (0xb09a50, 0x8f8f45, 0xc0a860)); ch.plantar(a, 160, ('salgueiro', 'betula'), (.022, .035), lambda x, y: .8 if d(x, y) < M else 0, (0xa8a040, 0xb58a3a))
    w = lambda x, y: float(T(x, y)) + .0035
    for x, y, g in ((-.03, .33, -1.95), (.03, .38, -1.9), (.0, .45, -1.98)): a.navio(x, y, w(x, y), g, .036, 'pesca', 0xd9d6c8, 0xa8a79c, velas=False, remos=2); pessoas(a, [(x + .006 * k * math.cos(g), y + .006 * k * math.sin(g), w(x, y) + .001) for k in (-1, 1)], .008, (0x5f6b52, 0x6b5a3f, 0x4a5a4a))
    seixos(a, ch, 90, (.006, .018), 0x8a8574, lambda x, y: 1. if d(x, y) < M + .08 else .05); [fita(a, 'veu', 0xffffff, [(x - .012 * math.sin(q), y - .05), (x + .01, y), (x + .02, y + .05)], .008, lambda X, Y: T(X, Y) + .0035, .001, .5) for x, y, q in ((a.r(-.12, .12) + .12 + (v - .14) * .51, v, a.r(0, 6)) for v in a.rng.uniform(-.9, 1., 34))]; return a


def campos_de_lis(c):
    a = c.atelie(28); CAN = [curva(p, .03) for p in ([(1.0, .06), (.7, -.02), (.45, .07), (.2, -.03), (-.05, .05), (-.35, -.04), (-.65, .06), (-1.0, -.02)], [(.62, .9), (.5, .55), (.3, .3), (.2, -.03)], [(-.3, -.9), (-.22, -.5), (-.4, -.25), (-.35, -.04)], [(-.8, .8), (-.62, .5), (-.42, .3), (-.05, .05)], [(.75, -.8), (.55, -.5), (.6, -.25), (.7, -.02)])]; W = (.055, .03, .032, .026, .028)
    def f(X, Y): n = fbm(xyz(X * 5, Y * 5, 1), 4, 291); q = np.min([_segmentos(p, X, Y)[0] - w for p, w in zip(CAN, W)], axis=0) + .03 * n; poca = suave(fbm(xyz(X * 3.4, Y * 3.4, 8), 3, 292), .34, .5); return -.012 + (.026 + .008 * n) * suave(q, 0, .03) * (1 - poca)
    ch = Chao(c, a, f, .95, n=200, verde=(0x5f6f30, 0x8f9446), orla=(.82, 1.), borda=.004); ch.espelho(a, .003, .88, 70, 0x5d7a70); T = lambda x, y: float(2.5 * c.terreno(x, y)) + .003; alto = lambda x, y: ch.z(x, y) - T(x, y); vis = visada(c, .05, .1)
    ch.plantar(a, 3600, ('junco',), (.009, .017), lambda x, y: (1. if alto(x, y) < .009 else .1) * (1 if vis(x, y) else .25)); ch.plantar(a, 300, ('salgueiro', 'betula'), (.03, .05), lambda x, y: .5 if math.hypot(x, y) > .6 and vis(x, y) else 0)
    def iris(m):
        m.tubo('folhagem', 0x5f7a34, [(0, 0, 0), (.03, 0, .5), (.02, .02, .86)], .022, 3); [m.add('tecido', [(.02, 0, 0), (.02 + .1 * math.cos(q), .1 * math.sin(q), .4), (.02 + .2 * math.cos(q), .2 * math.sin(q), .72)], [(0, 1, 2)], 0x6f8a3a, np.zeros((3, 2))) for q in (.4, 2.5, 4.4)]
        for q in np.arange(3) * TAU / 3: ca, sa = math.cos(q), math.sin(q); m.add('tecido', [(.02, .02, .84), (.02 + .13 * ca - .07 * sa, .02 + .13 * sa + .07 * ca, .95), (.02 + .24 * ca, .02 + .24 * sa, .83), (.02 + .13 * ca + .07 * sa, .02 + .13 * sa - .07 * ca, .95)], [(0, 1, 2, 3)], 0xf3c728, np.zeros((4, 2))); m.add('tecido', [(.02, .02, .84), (.02 - .05 * sa + .03 * ca, .02 + .05 * ca + .03 * sa, 1.08), (.02 + .05 * sa + .03 * ca, .02 - .05 * ca + .03 * sa, 1.08)], [(0, 1, 2)], 0xffdf5a, np.zeros((3, 2)))
    Ms = []
    for _ in range(9000):
        x, y = a.r(-.85, .85), a.r(-.85, .85); h = alto(x, y)
        if .002 < h < .012 and math.hypot(x, y) < .85 and fbm(xyz(x * 4, y * 4, 5), 2, 293) > -.2 and len(Ms) < 1700: Ms.append(mat4(x, y, ch.z(x, y) - .001, a.r(0, 6), a.r(.019, .029)))
    a.carimbar(('iris',), iris, Ms); [a.torno('folhagem', 0x5f7f3a, [(r, 0), (0, .0006)], 7, x, y, T(x, y) + .0006, tampa=False) for x, y, r in ((a.r(-.8, .8), a.r(-.8, .8), a.r(.003, .007)) for _ in range(900)) if alto(x, y) < -.003 and fbm(xyz(x * 7, y * 7, 2), 2, 294) > .1]; nevoa(a, -.4, 0, .03, .5, .4, .1, (.95, .9, .75), 3, .05); return a


def mar_rhun(c):
    a = c.atelie(29); IL = [(.72, .42, .22, .07, .3), (1.0, -.32, .28, .08, -.2), (1.25, .2, .2, .06, .1), (.4, -.62, .2, .05, .5), (.3, .82, .24, .06, -.3)]
    def f(X, Y):
        n = fbm(xyz(X * 4, Y * 4, 1), 4, 301); m = fbm(xyz(X * 1.5, Y * 1.5, 5), 3, 302); Z = -.02 + .036 * suave(-X + .22 * m + .07 * n, -.12, .05) + .02 * m * suave(X, .0, -.6)
        for x, y, rx, ry, g in IL: u, v = (X - x) * math.cos(g) + (Y - y) * math.sin(g), -(X - x) * math.sin(g) + (Y - y) * math.cos(g); Z = np.maximum(Z, -.02 + .036 * suave(np.hypot(u / rx, v / ry) + .3 * n, 1.12, .6))
        return Z
    T = lambda x, y: 2.5 * c.terreno(x, y); ch = Chao(c, a, f, 1.55, n=210, cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0xc9b487, .85 * suave(z - T(x, y), .01, .004)), verde=(0x7d8042, 0xb3a566), orla=(.84, 1.), borda=.004, denso=.45); ch.espelho(a, .0025, 1.45, 70, 0x55808a, lambda X, Y: X > -.6)
    alto = lambda x, y: ch.z(x, y) - float(T(x, y)); vis = visada(c, .1, .25); ch.plantar(a, 5200, ('junco',), (.009, .018), lambda x, y: 1. if .001 < alto(x, y) < .011 else .1, (0xa89a58, 0x8d9048, 0xbda867)); ch.plantar(a, 210, ('carvalho', 'oliveira', 'salgueiro'), (.034, .055), lambda x, y: vis(x, y) * (.8 if alto(x, y) > .012 and fbm(xyz(x * 2.5, y * 2.5, 6), 2, 303) > .1 else .03), (0x6f8040, 0x7d8a48)); ch.plantar(a, 1300, ('arbusto',), (.005, .011), lambda x, y: .6 if alto(x, y) > .008 else 0, (0x8f8f4c, 0xa39a58)); seixos(a, ch, 130, (.006, .018), 0x9a917c, lambda x, y: 1. if alto(x, y) < .01 else .15)
    y0 = -.18; z = float(T(.12, y0)) + .009
    for i in range(16): a.caixa('madeira', a.tom(0x7a6448, .15), -.06 + .016 * i, y0, z, .0145, .022, .0018, 0, bisel=0); i % 3 == 0 and [a.tubo('madeira', 0x4c3d2b, [(-.06 + .016 * i, y0 + s * .01, z - .02), (-.06 + .016 * i, y0 + s * .01, z + .004)], .0014, 4) for s in (-1, 1)]
    for x, y, g in ((-.13, -.12, .3), (-.17, -.2, -.2), (-.12, -.27, .9)): a.casa(x, y, ch.z(x, y) - .001, .04, .026, .014, g, 0x9a8258, 0xa8925c, 'madeira', 'palha', estilo='reta', chamine=False, alt=.9)
    for x, y, g, l in ((.16, -.2, .4, .05), (.62, .1, 1.1, .06), (1.1, .02, 2.2, .06)): a.navio(x, y, float(T(x, y)) + .003, g, l, 'pesca', 0xc98a4a, 0x6b4a2e)
    return a


def rauros(c):
    a = c.atelie(30); H, YF = .19, -.12
    eixo = lambda Y: np.interp(Y, [-2., -1.18, -.26, .67, 1.14, 1.61, 2.1], [.78, .48, .1, -.17, -.33, -.49, -.67])
    nivel = lambda Y: .004 + H * suave(Y, YF - .02, YF + .02) * (1 - .97 * suave(Y, .75, 1.72))
    def f(X, Y):
        n = fbm(xyz(X * 2.6, Y * 2.6, 1), 5, 311, crista=True) - .9; m = fbm(xyz(X * 1.2, Y * 1.2, 5), 3, 312); u = np.abs(X - eixo(Y)) + .07 * m + .04 * n; norte = suave(Y + .05 * n, YF - .07, YF + .01); larg = .34 + .22 * suave(Y, .0, .55) - .06 * suave(Y, -.2, -.8); lado = suave(u, larg, larg + .1); col = (.3 + .1 * m + .12 * n) * suave(u, larg + .03, larg + .62) * suave(np.abs(Y - .25), 1.75, .55); return nivel(Y) * norte - .02 + lado * (.03 + .1 * suave(Y, YF - .75, YF) * (1 - norte) + col)
    ch = Chao(c, a, f, 1.95, n=240, verde=(0x476530, 0x7f9048), pedra=(0x7f7c72, 0x4a4843), lim=(.75, 1.3), orla=(.84, 1.), borda=.006, denso=.42)
    # o lago, com uma queda de nível suave para o norte, e o rio abaixo
    for y0, y1, m in ((YF + .02, 1.74, 46), (-1.75, YF - .015, 34)):
        y = np.linspace(y0, y1, m); u = np.linspace(-.74, .74, 26); X = eixo(y)[:, None] + u[None]; Y = np.broadcast_to(y[:, None], X.shape); Z = ch.T(X, Y) + nivel(Y); i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(25), indexing='ij')); F = np.c_[i * 26 + j, i * 26 + j + 1, i * 26 + 26 + j + 1, i * 26 + 26 + j]; seco = (ch.sup(X, Y) > Z + .006).ravel(); a.add('agua', np.stack([X, Y, Z], -1).reshape(-1, 3), F[~seco[F].all(1)], 0x8ab8c6, np.zeros((m * 26, 2)))
    # a cortina de Rauros, em ferradura
    xc = float(eixo(YF)); k, n = 40, 90; t = np.linspace(-1, 1, n); v = np.linspace(0, 1, k)
    for cam, (mat, fora, z0) in enumerate((('polido', .012, 0), ('veu', .03, .006))):
        X = xc + t[None] * .4 * (1 + .04 * v[:, None]); fio = fbm(xyz(X * 22, v[:, None] * 1.6, cam + 1.), 4, 313 + cam); Y = YF + .02 + .07 * (np.abs(t[None]) ** 2) * -1 + .05 - fora - .075 * np.sqrt(v[:, None]) + .012 * fio; topo = ch.T(X, Y * 0 + YF + .05) + .004 + H; pe = ch.T(X, Y) + .002; Z = topo + z0 + (pe - topo) * v[:, None] ** 1.35; i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n - 1), indexing='ij')); F = np.c_[i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1]; V = np.stack([X, Y, Z], -1).reshape(-1, 3); F = F if normais(V, F)[:, 1].sum() < 0 else F[:, ::-1]; C = misto(0x9dc0c6, 0xffffff, suave(fio + .35 * v[:, None], -.35, .35)).reshape(-1, 3)
        a.add(mat, V, F, C if cam == 0 else np.c_[C, (.5 * suave(fio, -.1, .5) * suave(np.abs(np.broadcast_to(t, X.shape)), 1., .8)).ravel()], organico=True)
    for i, (dx, r, z, al) in enumerate(((-.28, .24, .03, .5), (0, .3, .05, .55), (.28, .24, .03, .5), (0, .55, .09, .3), (.1, .5, .16, .18))): nevoa(a, xc + dx, YF - .16, float(ch.T(xc, YF - .16)) + z, r, r * .6, al, (.93, .96, .97), 4, .07, i)
    a.rochas([(xc + a.r(-.42, .42), YF - a.r(.07, .2), float(ch.T(xc, YF)) - .01, a.r(.015, .04)) for _ in range(34)], 0x55544e); a.rochas([(xc + x, YF + .035, float(ch.T(xc, YF)) + H - .02, .04, .035, .05, x * 9) for x in (-.4, -.17, .12, .41)], 0x5f5d56)
    # Tol Brandir e as duas ilhas menores
    for x, y, r, h, s in ((-.16, .52, .115, .5, 1), (-.42, .82, .05, .11, 2), (.12, .86, .055, .13, 3)):
        z0 = float(ch.T(x, y) + nivel(np.array(y))) - .02; n, k = 34, 26; q = np.arange(n) * TAU / n; u = np.linspace(0, 1, k)[:, None]; cr = fbm(xyz(np.cos(q)[None] * 3., np.sin(q)[None] * 3., u * 1.6 + s * 5), 4, 320 + s, crista=True) - .9; R = r * (1.12 - .42 * u ** 1.4 - .5 * suave(u, .82, 1.) * u) * (1 + .3 * cr) ; b = u * 7 + .5 * cr; R = R * (1 + .05 * (suave(b - np.floor(b), .1, .6))); V = np.stack([x + R * np.cos(q), y + R * np.sin(q), np.broadcast_to(z0 + h * u, R.shape) + .012 * cr * u], -1); i, j = (g.ravel() for g in np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij')); j2 = (j + 1) % n; C = misto(misto(0x7f7b70, 0x46443f, np.clip(.45 - .9 * cr, 0, 1)), 0x5c7038, .75 * suave(fbm(V * 14, 3, 5), .1, .45)); a.add('rocha', V.reshape(-1, 3), np.c_[i * n + j, i * n + j2, i * n + n + j2, i * n + n + j], C.reshape(-1, 3), organico=True)
        T = V[-1]; a.add('relva', np.r_[[[x, y, T[:, 2].mean() + r * .12]], T], np.c_[np.zeros(n, int), np.arange(n) + 1, (np.arange(n) + 1) % n + 1], 0x5c7436, organico=True); a.arvores([(x + a.r(-.6, .6) * r * .5, y + a.r(-.6, .6) * r * .5, z0 + h, a.r(.022, .038)) for _ in range(12)] + [(V[i, j][0], V[i, j][1], V[i, j][2] - .004, a.r(.014, .026)) for i, j in zip(a.rng.integers(3, k - 2, 26), a.rng.integers(0, n, 26))], ('pinheiro', 'betula'), exato=True); a.rochas([(x + r * 1.15 * math.cos(g), y + r * 1.15 * math.sin(g), z0 + .008, a.r(.01, .026)) for g in a.rng.uniform(0, TAU, 14)], 0x5b5952)
    # Amon Hen, a oeste, com o Assento da Visão; Amon Lhaw, a leste
    for x, y, nome in ((-1.02, .28, 'Hen'), (.9, .3, 'Lhaw')):
        q = [(ch.z(x + i * .05, y + j * .05), x + i * .05, y + j * .05) for i in range(-5, 6) for j in range(-5, 6)]; z, x, y = max(q); a.torno('calcamento', 0xb5ad9b, [(.05, -.02), (.05, .004), (.046, .004)], 28, x, y, z); [a.caixa('cantaria', 0xc3bba8, x + sx * .013, y + sy * .013, z + .003, .006, .006, .026, bisel=.0006) for sx in (-1, 1) for sy in (-1, 1)]; a.caixa('cantaria', 0xcfc7b4, x, y, z + .029, .04, .04, .004); a.caixa('cantaria', 0xcfc7b4, x, y + .009, z + .033, .016, .004, .016)
        for g in np.arange(16) * TAU / 16: a.r() < .7 and a.caixa('rustica', 0xa39b8a, x + .047 * math.cos(g), y + .047 * math.sin(g), z, .012, .005, a.r(.004, .012), g + PI / 2)
    agua = lambda x, y: abs(x - float(eixo(np.array(y)))) < .3; vis = visada(c, .3, .4); ch.plantar(a, 4600, ('pinheiro', 'carvalho', 'faia', 'betula'), (.034, .058), lambda x, y: vis(x, y) * (not agua(x, y)) * (.9 if fbm(xyz(x * 2, y * 2, 3), 2, 314) > -.15 else .15) * (ch.z(x, y) > float(ch.T(x, y) + nivel(np.array(y))) + .008), (0x47602f, 0x5a7236, 0x3d5532), incl=1.0); a.navio(-.02, 1.2, float(ch.T(-.02, 1.2) + nivel(np.array(1.2))), -1.2, .034, 'pesca', 0xd9d6c8, 0xa8a79c, velas=False, remos=2); return a


def belegaer(c):
    a = c.atelie(31); T = lambda X, Y: 2.5 * c.terreno(X, Y)
    def f(X, Y): n = fbm(xyz(X * 3.6, Y * 3.6, 1), 5, 331, crista=True) - .9; m = fbm(xyz(X * 1.7, Y * 1.7, 5), 3, 332); t = T(X, Y) + .007 * m + .005 * n; p = .62 * suave(t, .007, .0092) + .38 * suave(t, .0115, .0135); Z = (.185 + .04 * m) * p; b = Z * 32 + n; b = b - np.floor(b); return -.02 + Z + .02 * suave(t, .0066, .0078) + .008 * (suave(b, .1, .5) - b) * suave(p, .05, .3) * suave(p, 1., .8) + .006 * n * (p > .98)
    ch = Chao(c, a, f, 1.25, n=250, solto=True, verde=(0x64803a, 0x9ea355), pedra=(0x94826a, 0x574a3c), lim=(.8, 1.4), orla=(.74, 1.), borda=.006, cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0x3f3a33, suave(z, .016, .004)), denso=.42); borda = lambda x, y: ch.sup(x, y) < .012 and max(ch.sup(x + .05, y + .05), ch.sup(x + .08, y)) > .02
    a.rochas([(x, y, -.012, a.r(.012, .04)) for x, y in ((a.r(-.9, 1.), a.r(-1., .95)) for _ in range(900)) if borda(x, y)][:110], 0x5f5447); a.rochas([(x - .02, y - .02, -.006, a.r(.006, .015)) for x, y in ((a.r(-.9, 1.), a.r(-1., .95)) for _ in range(900)) if borda(x, y)][:150], 0xeef5f4, .4, mat='folhagem')
    a.rochas([(x, y, -.03, s, s * .8, h, g) for x, y, s, h, g in ((-.42, .1, .045, .12, .3), (-.52, .02, .03, .07, 1.), (.1, -.52, .04, .1, 2.), (-.3, -.16, .022, .045, .6))], 0x84725c)
    for k in range(9):   # vagas que chegam à costa
        o = -.16 - .11 * k; t = np.linspace(-.7, .7, 12) + a.r(-.1, .1); P = np.c_[o * .707 + t * .707 + .03 * np.sin(t * 9 + k), o * .707 - t * .707 + .03 * np.cos(t * 7 + k)]; P = P[[ch.z(*p) < .0 for p in P]][k % 3:k % 3 + 7 + k % 2]; len(P) > 3 and fita(a, 'veu', 0xffffff, P, .006 if k > 1 else .014, lambda X, Y: 0 * X, .003, .34 if k < 3 else .16)
    a.navio(-.72, -.5, 0, 3.6, .13, 'elfico', 0xfbfaf4, 0xf0ede2, friso=0xc9d3d8); ch.plantar(a, 1500, ('arbusto',), (.005, .011), lambda x, y: .7 if ch.z(x, y) > .1 else 0, (0x7f8a42, 0xa89a4e, 0x6a7a3c)); ch.plantar(a, 40, ('pinheiro', 'carvalho'), (.022, .034), lambda x, y: .6 if ch.z(x, y) > .13 and x + y > .6 else 0); pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((.2, .12), (.212, .11))], .009, (0x8a98a8, 0x5a6a4a))
    for x, y, z in ((a.r(-.6, .2), a.r(-.6, .3), a.r(.1, .3)) for _ in range(16)): g = a.r(0, 6); a.add('tecido', [(x, y, z), (x + .011 * math.cos(g), y + .011 * math.sin(g), z + .004), (x + .004 * math.cos(g + 1.5), y + .004 * math.sin(g + 1.5), z), (x - .011 * math.cos(g), y - .011 * math.sin(g), z + .004)], [(0, 1, 2), (0, 2, 3)], 0xf4f4f0, np.zeros((4, 2)))
    return a


# ------------------------------------------------------------------ Mordor e seus arredores
def orodruin(c):
    a = c.atelie(32); esp = [(1.95 - 1.5 * t, t * 2 * TAU * .92 - .6) for t in np.linspace(0, 1, 90)]; EST = np.array([(r * math.cos(q), r * math.sin(q)) for r, q in esp]); LAV = [[(.05, -.02), (.32, -.16), (.6, -.2), (.95, -.36), (1.35, -.4), (1.7, -.6)], [(.0, .06), (.1, .4), (.06, .75), (.22, 1.2), (.2, 1.6)], [(-.04, -.05), (-.1, -.35), (-.02, -.7), (-.16, -1.1)]]; dl = [distancia(curva(l), 2.6) for l in LAV]
    def f(X, Y):
        r = np.hypot(X, Y); an = np.arctan2(Y, X); n = fbm(xyz(X * 2, Y * 2, 1), 5, 341, crista=True) - .9; su = fbm(xyz(np.cos(an) * 5, np.sin(an) * 5, r * .4), 3, 342); T = c.terreno(X, Y); corpo = .5 * np.maximum(1 - r / 2.35, 0) ** 1.75; Z = corpo + (.022 * su + .014 * n) * suave(r, .16, .5); cr = suave(r + .03 * su, .2, .1); return .008 + Z * (1 - cr) + np.minimum(Z, .26 - T) * cr
    cor = lambda x, y, z, g, n1, n2, C, k: misto(misto(misto(0x4f4843, 0x2a2624, np.clip(.45 + .5 * n1 + .5 * n2, 0, 1)), 0x6a5a4c, .4 * suave(n1 - .3 * n2, .15, .6)), 0x9a3c18, .7 * np.maximum(suave(np.min([d(x, y) for d in dl], axis=0) + .02 * n2, .07, .02), suave(np.hypot(x, y), .19, .1)))
    ch = Chao(c, a, f, 2.45, n=250, estica=True, cor=cor, mats=('rocha', 'rocha'), borda=.02, denso=.4, orla=(.86, 1.))
    with a.grupo('Base'):
        for l, w in zip(LAV, (.05, .034, .03)): fita(a, 'luz', (1., .36, .08), l, w, ch.sup, .0035)
        a.torno('luz', (1., .5, .12), [(.13, 0), (0, .004)], 26, 0, 0, ch.z(0, 0) + .006, tampa=False); fita(a, 'calcamento', 0x8a7d6c, EST, .04, ch.sup, .003); a.rochas([(x * 1.02, y * 1.02, ch.z(x, y) - .003, a.r(.012, .024)) for x, y in EST[::1]], 0x55493f, .4); seixos(a, ch, 420, (.01, .035), 0x3f3834)
    with a.grupo('Pontos no relevo'): pass
    x, y = EST[-1]; g = math.atan2(y, x)
    with a.grupo('Sammath Naur', 'Pontos no relevo', mat4(x * .9, y * .9, ch.z(x, y), g + PI / 2)):   # a porta voltada para fora
        a.caixa('rocha', 0x3a322d, 0, .06, -.05, .26, .16, .22, bisel=.02, afina=.7); a.parede_arcos('rustica', 0x55483e, -.06, -.03, .06, -.03, -.02, .13, .03, 1, vao=.62, alto=.8, fundo=0x1a0d08); a.add('luz', [(-.03, -.028, 0), (.03, -.028, 0), (.026, -.028, .075), (0, -.028, .095), (-.026, -.028, .075)], [(0, 1, 2, 3, 4)], (1., .42, .1), np.zeros((5, 2))); halo(a, 0, -.07, .012, .1, (1., .42, .12), .5)
    with a.grupo('Fumaça', 'Pontos no relevo', mat4(0, 0, ch.z(.17, 0) - .02)): fumaca(a, 0, 0, .0, 2.4, .15, 0x2a2624, (.55, .35), 30, 4.2, 0x5d5753)
    with a.grupo('Clarão', 'Pontos no relevo', mat4(0, 0, ch.z(0, 0) + .03)): halo(a, 0, 0, .05, .2, (1., .45, .12), .55)
    return a


def mordor(c):
    a = c.atelie(33); CR = [(.06, .1, .2), (-.38, .34, .16), (.44, .46, .18), (-.16, -.36, .15), (.42, -.18, .13), (-.62, -.12, .17), (.05, .72, .2), (-.5, .82, .15), (.72, .08, .12), (.24, -.6, .12), (-.95, .4, .16), (.6, -.62, .14), (-.72, -.62, .15), (-.2, 1.12, .16), (.9, .72, .15), (.33, .16, .07), (-.12, .3, .06), (.2, -.3, .06)]
    EST = [curva(p, .03) for p in ([(1.4, -1.1), (.9, -.42), (.58, .12), (.22, .32), (-.1, .5), (-.42, .58), (-.9, .82), (-1.5, 1.05)], [(-1.4, -.7), (-.9, -.36), (-.4, -.14), (-.1, -.12), (.22, .32)], [(-.1, .5), (.22, .98), (.5, 1.5)], [(.58, .12), (1.0, .3), (1.6, .3)])]
    def f(X, Y):
        n = fbm(xyz(X * 2, Y * 2, 1), 5, 351, crista=True) - .9; m = fbm(xyz(X * 1.2, Y * 1.2, 5), 3, 352); Z = .05 + .014 * m + .008 * n; e = np.min([_segmentos(p, X, Y)[0] for p in EST], axis=0)
        for x, y, r in CR: q = np.hypot(X - x, Y - y) / r + .1 * n; Z = Z + (.14 * r * np.exp(-((q - 1.) / .2) ** 2) - .3 * r * suave(q, .95, .35)) * suave(e, .02, .05)
        v = np.abs(X * .83 + Y * .56 + .12 * m); return Z + (.34 + .12 * m + .42 * n) * suave(v + .12 * n, .95, 1.55)   # cristas negras nos dois lados da vista
    cor = lambda x, y, z, g, n1, n2, C, k: misto(misto(misto(0x6a5a4d, 0x413730, np.clip(.45 + .6 * n1 + .3 * n2, 0, 1)), 0x2f2b2a, k), 0x94805f, .75 * suave(np.min([_segmentos(p, x, y)[0] for p in EST], axis=0) + .006 * n2, .026, .014) * (1 - k))
    ch = Chao(c, a, f, 1.9, n=240, cor=cor, mats=('rocha', 'rocha'), lim=(.7, 1.3), orla=(.84, 1.), denso=.45); livre = lambda x, y: all(math.hypot(x - p, y - q) > r * 1.35 for p, q, r in CR) and min(_segmentos(p, np.array([x]), np.array([y]))[0][0] for p in EST) > .05
    seixos(a, ch, 620, (.006, .024), 0x3c3532); a.arvores([(x, y, ch.z(x, y), a.r(.008, .016)) for x, y in ((a.r(-1.4, 1.4), a.r(-1.4, 1.4)) for _ in range(320))], ('morta', 'arbusto'), tom=0x4a3f30, exato=True)
    for i, (x, y, r) in enumerate(CR[1:15:3]): fumaca(a, x, y, ch.z(x, y), .42, .022, 0x4a413c, (.4, .25), 14, 3., 0x83786f); halo(a, x, y, ch.z(x, y) + .006, r * .5, (1., .42, .12), .4)
    nevoa(a, 0, .7, .1, 1., .6, .14, (.5, .38, .3), 3, .1)
    with a.grupo('se:guerra'):   # os acampamentos
        def tenda(m): m.torno('tecido', (1., 1., 1.), [(.55, 0), (.5, .28), (0, .85)], 8, tampa=False); m.tubo('madeira', 0x2f251d, [(0, 0, .8), (0, 0, 1.05)], .025, 4)
        Ms, T = [], []
        for cx, cy, g, nx, ny in ((.3, .62, .3, 9, 6), (-.72, .3, -.3, 8, 6), (.85, -.05, .1, 7, 5), (-.3, -.62, .2, 7, 5), (-.25, .85, .6, 6, 5)):
            for i in range(nx):
                for j in range(ny):
                    u, v = (i - nx / 2) * .042, (j - ny / 2) * .044; x, y = cx + u * math.cos(g) - v * math.sin(g), cy + u * math.sin(g) + v * math.cos(g)
                    if livre(x, y): Ms.append(mat4(x, y, ch.z(x, y) - .001, a.r(0, 6), a.r(.024, .032))); T.append(lin((0x7a5a3f, 0x5a4436, 0x6b3a2c, 0x4a4038)[int(a.r() * 4)]))
            for _ in range(5): x, y = cx + a.r(-.18, .18), cy + a.r(-.14, .14); a.chama(x, y, ch.z(x, y), a.r(.01, .018)); halo(a, x, y, ch.z(x, y) + .004, .035, (1., .5, .15), .5)
            a.bandeira(cx, cy, ch.z(cx, cy), .08, 0x8a1f18); a.torre_quadrada(cx + .2, cy + .16, ch.z(cx + .2, cy + .16) - .004, .03, .1, g, 0x3f342b, 'madeira', 'ameias')
        a.carimbar(('tenda',), tenda, Ms, T); P = EST[0][8:-14]; pessoas(a, [(x + k * .007, y + a.r(-.003, .003), ch.z(x, y)) for x, y in P[::1] for k in (-1, 0, 1)], .0085, (0x2c2725, 0x3a2c26, 0x4a2a22))
    return a


def dagorlad(c):
    a = c.atelie(34)
    def f(X, Y): n = fbm(xyz(X * 3.2, Y * 3.2, 1), 4, 361); m = fbm(xyz(X * 9, Y * 9, 4), 3, 362); q = np.hypot(X + .02, Y * 1.25) ; p = suave(n + .25 * m, -.02, .16) * suave(q + .18 * n, .2, .34); return -.012 + (.022 + .008 * m) * p + .02 * suave(q, .55, .95) * suave(n, 0, .5)
    ch = Chao(c, a, f, .95, n=210, verde=(0x4a4632, 0x6b6146), pedra=(0x5a564c, 0x35332e), orla=(.82, 1.), borda=.004, cor=lambda x, y, z, g, n1, n2, C, k: misto(C, 0x2f2b22, .7 * suave(z - 2.5 * c.terreno(x, y), .012, .004))); ch.espelho(a, .003, .88, 70, 0x2c3a3c); T = lambda x, y: float(2.5 * c.terreno(x, y)) + .003; alto = lambda x, y: ch.z(x, y) - T(x, y)
    ch.plantar(a, 5200, ('junco',), (.008, .017), lambda x, y: 1. if -.002 < alto(x, y) < .009 else .3, (0x6b6240, 0x57543a, 0x7a6c48), seco=False); ch.plantar(a, 240, ('morta', 'arbusto'), (.012, .028), lambda x, y: .8 if alto(x, y) > .004 else 0, 0x45402f); seixos(a, ch, 200, (.006, .022), 0x4c4a44, lambda x, y: .8 if alto(x, y) < .012 else .2)
    n = 0
    for _ in range(2500):   # as velas dos mortos e os rostos sob a água
        x, y = a.r(-.75, .75), a.r(-.75, .75)
        if alto(x, y) > -.006 or n >= 64 or math.hypot(x, y) > .78: continue
        n += 1; z = T(x, y); e = a.r(.7, 1.3); a.torno('luzmorgul' if n % 3 else 'luzfria', (.75, 1., .85), [(0, .0), (.0022 * e, .003 * e), (.0013 * e, .007 * e), (0, .013 * e)], 6, x, y, z + .004, tampa=False); halo(a, x, y, z + .0012, .02 * e, (.62, .95, .8), .5, 14)
        if n % 3 == 0: a.torno('veu', (.7, .8, .74), [(.0, .0007), (.004, .0006)], 9, x + .012, y + .008, z, tampa=False)
    [a.tubo('madeira', 0x4a4236, [(x, y, T(x, y) - .004), (x + a.r(-.01, .01), y + a.r(-.01, .01), T(x, y) + a.r(.014, .03))], .0014, 4, .0006) for x, y in ((a.r(-.7, .7), a.r(-.7, .7)) for _ in range(46)) if alto(x, y) < .006]; pessoas(a, [(x, y, ch.z(x, y)) for x, y in ((.3, -.36), (.315, -.35), (.285, -.375))], .008, (0x5f6b52, 0x6b5a3f, 0x7d7a6d)); [nevoa(a, x, y, T(x, y) + .012, .5, .36, .22, (.55, .6, .58), 4, .05, i) for i, (x, y) in enumerate(((0, 0), (-.4, .3), (.4, .3), (.2, -.5)))]; return a
