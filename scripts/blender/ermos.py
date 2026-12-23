"""Salões escavados (Erebor, Thranduil, Nargothrond), Angband, Abismo de Helm, Caras Galadhon, Orfalch, Rammas e Meneltarma."""
import contextlib
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, ICO, TAU
from comum import *
from cidades import salao, fonte, lampiao, dock


def estatua(a, x, y, z, h, ang=0., cor=0xa9a294, tipo='anao'):
    """Guardião de pedra: manto, ombros, braços, cabeça, elmo ou coroa e arma."""
    with a.em(x, y, z, ang, h):
        L = 1.35 if tipo == 'anao' else 1.; a.caixa('cantaria', cor, 0, 0, 0, .42 * L, .36 * L, .1); a.torno('cantaria', cor, [(.17 * L, .1), (.13 * L, .3), (.105 * L, .5), (.145 * L, .7), (.12 * L, .77), (.045 * L, .81)], 12, liso=True, sy=.72)
        for i in range(7): q = i * TAU / 7; a.tubo('cantaria', np.clip(lin(cor) * .88, 0, 1), [(r * L * math.cos(q), r * L * .72 * math.sin(q), zz) for r, zz in ((.172, .1), (.133, .3), (.107, .5))], .014, 4)
        a.esfera('cantaria', cor, 0, -.012, .865, .062 * (1.15 if tipo == 'anao' else 1), .066, .078, 10)
        if tipo == 'anao': a.torno('cantaria', np.clip(lin(cor) * .85, 0, 1), [(.01, -.27), (.06, -.12), (.055, .0)], 8, 0, -.055, .85, sy=.6); a.torno('cantaria', cor, [(.085, 0), (.078, .05), (.0, .11)], 8, 0, -.005, .885)
        else: a.torno('metal', 0xc9a85a, [(.066, 0), (.075, .05)], 8, 0, -.01, .91, tampa=False)
        for sg in (-1, 1): a.tubo('cantaria', cor, [(sg * .135 * L, 0, .7), (sg * .175 * L, -.06, .55), (sg * .05, -.15 * L, .5)], .036 * L, 6, .028 * L)
        a.tubo('cantaria', cor, [(0, -.16 * L, .1), (0, -.16 * L, .6)], .017, 5)
        if tipo == 'anao': [a.caixa('cantaria', cor, sg * .07, -.16 * L, .1, .12, .03, .14, bisel=.01) for sg in (-1, 1)]


def dragao(a, pts, r, cor, asas=True, z=0., cauda=.35):
    """Corpo por uma linha: da cabeça à cauda; crista, patas, cabeça com chifres e asas dobradas."""
    P = np.array([p if len(p) == 3 else (*p, 0) for p in pts], float); u = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, 46); from_ = lambda k: np.interp(t, u, P[:, k]); Q = np.stack([from_(k) for k in range(3)], -1)
    for _ in range(3): Q[1:-1] = (Q[:-2] + Q[1:-1] * 2 + Q[2:]) / 4
    R = r * np.interp(t, [0, .06, .16, .36, .55, .8, 1], [.42, .36, .4, 1, .85, .32, .03]); Q[:, 2] += z + R * .82; d = np.gradient(Q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s_ = np.cross(d, [0, 0, 1.]); s_ /= np.linalg.norm(s_, axis=1, keepdims=True); up = np.cross(s_, d); n = 10; q = np.arange(n) * TAU / n
    V = Q[:, None] + (s_[:, None] * np.cos(q)[None, :, None] + up[:, None] * np.sin(q)[None, :, None]) * R[:, None, None]; i, j = (g.ravel() for g in np.meshgrid(np.arange(45), np.arange(n), indexing='ij')); k = (j + 1) % n; C = np.tile(np.where((np.sin(q) < -.3)[:, None], lin(cor) * 1.7, lin(cor)), (46, 1)) * np.repeat(np.where(np.arange(46) % 2, .82, 1.08), n)[:, None]
    F = np.c_[i * n + n + j, i * n + n + k, i * n + k, i * n + j]; a.add('polido', V.reshape(-1, 3), F, np.clip(C, 0, 1), np.zeros((len(V) * n, 2)))
    for m in range(4, 42, 2): b = Q[m] + up[m] * R[m] * .95; a.add('polido', [b - d[m] * R[m] * .3, b + d[m] * R[m] * .35, b + up[m] * R[m] * .5 + d[m] * R[m] * .3, b + s_[m] * R[m] * .1, b - s_[m] * R[m] * .1], [(0, 3, 2), (3, 1, 2), (1, 4, 2), (4, 0, 2)], np.clip(lin(cor) * .6, 0, 1))
    h, f = Q[0], -d[0]; ang = math.atan2(f[1], f[0])
    with a.em(*h, ang, r):
        for zz, e, c2 in ((.02, .2, 1.), (-.2, .1, .85)): a.add('polido', [(-.2, -.36, zz - e / 2), (-.2, .36, zz - e / 2), (.95, .15, zz - e / 3), (.95, -.15, zz - e / 3), (-.15, -.3, zz + e * 1.4), (-.15, .3, zz + e * 1.4), (.9, .11, zz + e * .6), (.9, -.11, zz + e * .6)], [(3, 2, 1, 0), (5, 6, 7, 4), (0, 1, 5, 4)[::-1], (3, 7, 6, 2)[::-1], (0, 4, 7, 3)[::-1], (1, 2, 6, 5)], np.clip(lin(cor) * c2, 0, 1))
        for sg in (-1, 1): a.tubo('polido', 0xd9cdb0, [(-.1, sg * .25, .25), (-.5, sg * .4, .5), (-.95, sg * .38, .6)], .08, 5, .01); a.esfera('luz', (1, .7, .2), .22, sg * .24, .2, .06, n=6)
    for m, lado in ((15, 1), (15, -1), (25, 1), (25, -1)):
        b = Q[m]; e = b + s_[m] * lado * R[m] * 1.5; chao = Q[m, 2] - R[m] * .82; a.tubo('polido', cor, [b + s_[m] * lado * R[m] * .6, e + d[m] * R[m] * .3 + [0, 0, R[m] * .3], [*(e - d[m] * R[m] * .2)[:2], chao + R[m] * .1], [*(e - d[m] * R[m] * .75)[:2], chao + R[m] * .08]], R[m] * .3, 6, R[m] * .1)
    if asas:
        for lado in (-1, 1):
            o = Q[16] + up[16] * R[16] * .6; x, w = -d[16], s_[16] * lado; ponta = [o, o + w * r * 1.2 + [0, 0, r * 1.5] - x * r * .3, o + w * r * 2.2 - x * r * 1.6 + [0, 0, r * .9], o + w * r * 1.8 - x * r * 3.0 + [0, 0, r * .2], o + w * r * 1.1 - x * r * 3.1 + [0, 0, r * .1], o - x * r * 2.4 + [0, 0, r * .1]]
            a.add('tecido', np.array(ponta), [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], np.clip(lin(cor) * .75, 0, 1), np.zeros((6, 2)))
            for e in ponta[2:5]: a.tubo('polido', cor, [o, ponta[1], e], r * .09, 5, r * .02)


def ouro(a, x, y, z, rx, ry, h, n=900):
    """Monte de moedas, taças e gemas."""
    f = lambda X, Y: z + h * np.clip(1 - np.hypot((X - x) / rx, (Y - y) / ry), 0, 1) ** .8 * (1 + .22 * fbm(xyz(X * 26, Y * 26, 1), 3)) - .001; a.relevo(f, lambda X, Y, Z, g: misto(0xd9a93a, 0xf3d37a, np.clip(.5 + .8 * fbm(xyz(X * 90, Y * 90, 2), 2), 0, 1)), rx, 56, 20, 0, 'metal', 1, x, y, ry / rx)
    b = a.rng.uniform(0, TAU, n); r = np.sqrt(a.rng.random(n)) * .97; X, Y = x + rx * r * np.cos(b), y + ry * r * np.sin(b); Z = f(X, Y); e = h * .035
    a.carimbar('moeda', lambda m: m.torno('metal', 0xf0c757, [(1, 0), (1, .35)], 6), [mat4(p, q, w, 0, e, e, e) for p, q, w in zip(X, Y, Z)], [np.array([1, a.r(.85, 1.05), a.r(.6, 1.1)]) for _ in range(n)])
    for p, q, w in list(zip(X, Y, Z))[:26]: a.torno('metal', 0xf3d37a, [(e * .9, 0), (e * .25, e * .5), (e * .25, e * 1.3), (e * 1.1, e * 2), (e * 1.2, e * 3)], 8, p, q, w, tampa=False)


def saloes(c):
    est = {'erebor': 'erebor', 'saloes-thranduil': 'elfos', 'nargothrond': 'narog'}[c.id]; f = c.fase; vazio = any(k in f for k in ('abandonad', 'smaug', 'glaurung')); drag = 'smaug' in f or 'glaurung' in f; a = c.atelie(533); E, El, N = est == 'erebor', est == 'elfos', est == 'narog'
    RO, RO2 = (0x8b8378, 0x625c56) if E else (0x7a8268, 0x575c4c) if El else (0xbd9d6c, 0x8f7450); P = 0x93a08c if E else 0xb9ab8c if El else 0xd6bd8d; M = 0xc4b78f if E else 0xd3c39c if El else 0xead6a8; luz = None if vazio else 'luz'
    if N: c.fundacao(a, .33, .33, .26, relva=0x7d7a4a, rocha=RO, rug=.015, borda=.06, cx=.1, cy=.06)
    else: c.fundacao(a, .60, .60, .42 if E else .3, relva=0x5d7038 if El else 0x4a4034 if vazio else 0x6d7548, rocha=RO, rug=.07 if E else .02, borda=.1)
    with a.grupo('Salões', None, mat4(.1, .06, 0, math.radians(42), .54)) if N else contextlib.nullcontext(): _interior(c, a, est, f, vazio, drag, E, El, N, RO, RO2, P, M, luz)
    return a


def _interior(c, a, est, f, vazio, drag, E, El, N, RO, RO2, P, M, luz):
    W, Y0, Y1 = .33, -.26, .36; H = .23
    def fz(X, Y):
        d = fbm(xyz(X * 4.2, Y * 4.2, 3), 5, 6, crista=True) - .9; r = np.hypot(X / .64, (Y - .02) / .62); lad = suave(np.abs(X), W * .9, W + .11); fun = suave(Y, Y1 - .02, Y1 + .1); base = np.maximum(lad * suave(Y, -.44, -.22), fun)
        alto = (H + (.42 if E else .1) * fun * suave(np.abs(X), .62, .05) + .06 * lad) * base + (.12 if E else .06) * d * base; return np.where((np.abs(X) < W) & (Y < Y1) & (Y > -.5), .0005, alto) * suave(r, 1.02, .8) - .02 * suave(r, .9, 1.02)
    def cor(X, Y, Z, g): b = misto(RO, RO2, np.clip(.35 * g + .45 * fbm(xyz(X * 7, Y * 7, Z * 9), 4), 0, 1)); v = suave(g, 1.1, .4) * (.85 if El else .55); b = b * (1 - v[..., None]) + misto(0x5f7337, 0x7b8547, np.clip(.5 + fbm(xyz(X * 12, Y * 12, 1), 2), 0, 1)) * v[..., None]; return b * (1 - (nv := suave(Z + .04 * fbm(xyz(X * 9, Y * 9, 0), 3), .48, .58) if E else 0 * Z)[..., None]) + lin(0xeef1f3) * nv[..., None]
    a.grade(fz, cor, -.64, -.6, .64, .64, 150, 145, dentro=lambda X, Y: np.hypot(X / .64, (Y - .02) / .62) < .985)
    # salão: piso em xadrez, paredes de cantaria com galeria, pilares e arcos de abóbada
    a.caixa('calcamento', 0x8f8a78 if not vazio else 0x77705f, 0, (Y0 + Y1) / 2, 0, 2 * W, Y1 - Y0, .004, bisel=0); q = .055
    a.carimbar(('laje', est), lambda m: m.caixa('polido', 0x54695b if E else 0x7d6f4e if El else 0x9a7b4c, 0, 0, 0, 1, 1, 1, bisel=0), [mat4(x, y, .004, 0, q * .94, q * .94, .0008) for i, x in enumerate(np.arange(-W + .035, W, q)) for j, y in enumerate(np.arange(Y0 + .03, Y1, q)) if (i + j) % 2])
    for sg in (-1, 1):
        p, r_ = (sg * W, Y0), (sg * W, Y1); p, r_ = (p, r_) if sg < 0 else (r_, p); p, r_ = r_, p
        a.parede_arcos('cantaria', P, *p, *r_, .004, .105, .022, 9, vao=.62, alto=.86, ogiva=El, fundo=0x201d1a if vazio else 0xffc27a, luz=luz); a.caixa('cantaria', M, sg * W, (Y0 + Y1) / 2, .109, .05, Y1 - Y0, .008, bisel=0); a.parede_arcos('cantaria', P, *p, *r_, .117, .085, .018, 16, vao=.6, alto=.86, ogiva=El, fundo=0x1a1816); a.caixa('cantaria', M, sg * W, (Y0 + Y1) / 2, .202, .06, Y1 - Y0, .012)
    a.parede_arcos('cantaria', P, W, Y1, -W, Y1, .004, .2, .024, 5, vao=.5, alto=.8, ogiva=El, fundo=0x201d1a if vazio else 0xffc27a, luz=luz); a.caixa('cantaria', M, 0, Y1, .204, 2 * W, .05, .012)
    ys = np.linspace(Y0 + .06, Y1 - .12, 6)
    for sg in (-1, 1):
        x = sg * .185
        for y in ys:
            if E: a.caixa('cantaria', P, x, y, .004, .052, .052, .016); a.torno('cantaria', P, [(.026, 0), (.021, .02), (.019, .13), (.03, .15)], 8, x, y, .02, facetado=True, a0=.39); a.caixa('cantaria', M, x, y, .168, .062, .062, .014); [a.caixa('metal', 0xc79b46, x, y, z, .046, .046, .004, bisel=0) for z in (.05, .13)]
            elif El: a.torno('cantaria', 0x8a7355, [(.036, 0), (.02, .02), (.0155, .07), (.018, .13), (.034, .178)], 10, x, y, .004, liso=True); [a.tubo('madeira', 0x7a6245, [(x + math.cos(k) * r, y + math.sin(k) * r, z) for r, z in ((.034, .004), (.019, .05), (.019, .12), (.045, .182), (.07, .2))], .005, 4, .003) for k in np.arange(5) * TAU / 5]
            else: a.torno('cantaria', M, [(.03, 0), (.022, .012), (.0185, .13), (.032, .152), (.034, .165)], 14, x, y, .004); a.caixa('cantaria', M, x, y, .168, .064, .064, .012)
            if luz: a.chama(x - sg * .028, y, .075, .013); a.torno('metal', 0x8a6a3c, [(.002, 0), (.007, .008)], 6, x - sg * .028, y, .068)
            t = np.linspace(0, math.pi, 13)   # arco sobre a nave e sobre a lateral
            a.tubo('cantaria', M, [(x + sg * .072 - sg * .072 * math.cos(k), y, .182 + .035 * math.sin(k)) for k in t[::2]], .009, 4)
        a.caixa('cantaria', M, x, (ys[0] + ys[-1]) / 2, .18, .026, ys[-1] - ys[0] + .06, .01)
    for y in ys[::2] if not vazio else ys[3::2]: a.tubo('cantaria', M, [(-.185 * math.cos(k), y, .186 + .085 * math.sin(k)) for k in np.linspace(0, math.pi, 17)], .011, 5)
    # trono
    for i in range(4): a.caixa('cantaria', M, 0, Y1 - .055, .004 + .007 * i, .2 - .034 * i, .1 - .012 * i, .007, bisel=0)
    a.caixa('polido' if E else 'madeira', 0x3f5a4a if E else 0x6b4b2e if El else 0xc7a25f, 0, Y1 - .04, .032, .03, .02, .016); a.caixa('metal', 0xd2a94f, 0, Y1 - .031, .032, .032, .005, .06, afina=.6); [a.tubo('metal' if not El else 'madeira', 0xd2a94f if not El else 0xb9a07a, [(sg * .014, Y1 - .031, .08), (sg * .035, Y1 - .031, .1), (sg * .03, Y1 - .031, .125), (sg * .05, Y1 - .031, .14)], .003, 4, .001) for sg in (-1, 1)]
    if E and not drag: a.torno('luzfria', (.95, .95, 1), [(0, 0), (.006, .007), (0, .014)], 8, 0, Y1 - .031, .1, liso=True, tampa=False)   # a Pedra Arken
    if drag:
        gx, gy = 0, .1; ouro(a, gx, gy, .004, .155, .2, .055)
        if E: dragao(a, [(.03, -.1, .035), (.1, -.05, .045), (.115, .06, .05), (.05, .15, .055), (-.05, .17, .055), (-.11, .09, .045), (-.1, -.02, .02), (-.04, -.075, .01), (.02, -.16, .0), (.1, -.2, 0)], .034, 0x8f2b1c)
        else: dragao(a, [(-.02, -.12, .02), (.06, -.07, .035), (.11, .03, .045), (.06, .13, .05), (-.05, .15, .05), (-.11, .07, .04), (-.09, -.04, .02), (-.03, -.05, .02), (.0, -.2, .0), (.08, -.235, 0)], .036, 0xa88a35, asas=False)
    elif vazio: a.entulho(0, .05, .004, .28, 70, .011, RO); [a.torno('cantaria', P, [(.02, 0), (.017, .02), (.016, a.r(.04, .08))], 8, a.r(-.1, .1), y, .004) for y in (-.1, .16)]
    else:
        for y in np.linspace(Y0 + .1, Y1 - .16, 4): a.caixa('madeira', 0x7a5a38, -.06, y, .004, .02, .07, .011); a.caixa('madeira', 0x7a5a38, .06, y, .004, .02, .07, .011)
        a.caixa('tecido', 0x8c2f2b if not El else 0x3f6b3a, 0, .02, .0052, .036, .5, .0006, bisel=0)
        for sg in (-1, 1):
            for y in ys[1:-1]: a.add('tecido', [(sg * .158, y - .011, .16), (sg * .158, y + .011, .16), (sg * .158, y + .011, .09), (sg * .158, y, .08), (sg * .158, y - .011, .09)], [(0, 1, 2, 3, 4)] if sg < 0 else [(4, 3, 2, 1, 0)], 0x2f5277 if E else 0x48713c if El else 0x7d5a2a, np.zeros((5, 2)))
        if E:   # forjas numa ala
            for y in (-.12, 0, .12): a.caixa('rustica', 0x5b5650, .272, y, .004, .05, .05, .02); a.torno('luz', (1, .5, .15), [(.018, 0), (0, .004)], 8, .272, y, .024, tampa=False); a.torno('rustica', 0x5b5650, [(.013, 0), (.009, .1)], 6, .3, y, .024)
            a.caixa('luz', (1, .45, .1), .238, 0, .0045, .006, .4, .0012, bisel=0)
    # fachada e portão
    a.caixa('cantaria', P, 0, Y0 - .02, 0, .30, .06, .21, afina=.93); [a.caixa('cantaria', P, sg * .24, Y0 - .005, 0, .2, .045, .17, afina=.9) for sg in (-1, 1)]
    abre = 'smaug' in f or 'glaurung' in f or 'abandonada' in f; a.portal(0, Y0 - .055, .0, .1, .13, .035, 0, M, folhas=0x4d6a5c if E else 0x6b7f56 if El else 0x9a6b3a, mat_folhas='metal', ogiva=El, torres=False, aberto=abre, frontao=False)
    if abre: a.entulho(0, Y0 - .12, 0, .1, 30, .012, RO)
    if N: [a.portal(sg * .17, Y0 - .032, .0, .06, .085, .025, 0, M, folhas=0x9a6b3a, mat_folhas='metal', torres=False, aberto=abre) for sg in (-1, 1)]
    if E: [estatua(a, sg * .15, Y0 - .085, 0, .2, 0, 0x9aa08f) for sg in (-1, 1)]
    if El: [a.torno('cantaria', 0x8a7355, [(.03, 0), (.017, .03), (.014, .16), (.03, .19)], 9, sg * .12, Y0 - .08, 0, liso=True) for sg in (-1, 1)]
    # rio e ponte
    if not N:
        yr = -.44; a.grade(lambda X, Y: .002 + .0008 * np.sin(X * 80 + Y * 40), lambda X, Y, Z, g: misto(0x4b7f86, 0x2f5c66, suave(np.abs(Y - yr), .05, 0)), -.43, yr - .055, .43, yr + .055, 44, 5, 'agua'); a.ponte(0, yr - .085, 0, yr + .085, .03, .07, 3, .034, M, arqueada=.012, ogiva=El); [a.rochas([(x, yr + sg * .06, -.004, a.r(.008, .02)) for x in a.rng.uniform(-.42, .42, 30) if abs(x) > .06], RO) for sg in (-1, 1)]
        if E: [(a.grade(lambda X, Y: .004 + 0 * X, lambda X, Y, Z, g: misto(0x4b7f86, 0x4b7f86, 0 * X), sg * .075 - .012, yr + .04, sg * .075 + .012, Y0 - .06, 2, 8, 'agua'), a.caixa('vao', 0x15181a, sg * .075, Y0 - .076, 0, .028, .006, .03, bisel=0)) for sg in (-1, 1)]
    rampa(a, [(0, y, .004) for y in np.linspace(-.6 if not N else -.52, Y0 - .06, 8)], .06, M)
    if El:   # adega, comporta e barris no rio subterrâneo
        a.grade(lambda X, Y: .0065 + 0 * X, lambda X, Y, Z, g: misto(0x3f6f74, 0x3f6f74, 0 * X), .262, -.42, .305, .2, 3, 20, 'agua')
        for i in range(26): x, y = (.284 + a.r(-.012, .012), a.r(-.42, .0)) if i < 12 else (.238 + a.r(-.008, .008), a.r(-.2, .18)); a.torno('madeira', 0x8c6238, [(.0062, 0), (.0082, .007), (.0062, .014)], 9, x, y, .0055 if i > 11 else .003); a.torno('metal', 0x4a4038, [(.0083, .0055), (.0083, .0085)], 9, x, y, .0055 if i > 11 else .003, tampa=False)
    pin = lambda n, rr: [(x, y, float(fz(np.array(x), np.array(y))) - .004, a.r(*rr)) for x, y in ((a.r(-.6, .6), a.r(-.58, .6)) for _ in range(n)) if (abs(x) > W + .06 or y > Y1 + .07) and math.hypot(x / .62, (y - .02) / .6) < 1 and not (abs(y + .44) < .08)]
    a.arvores([p for p in pin(330 if El else 110, (.05, .095) if El else (.03, .06)) if p[2] < .4], ('faia', 'faia', 'carvalho', 'abeto') if not E else 'pinheiro', (0x3f6131, 0x55753a, 0x6d7f3d) if not E else (0x3f5a3a, 0x4a6440)); a.rochas([(x, y, z - .01, t * .4) for x, y, z, t in pin(70, (.04, .13))], RO)


def angband(c):
    a = c.atelie(14); P, P2, F = 0x55525a, 0x45424a, 0x3f3d44; c.fundacao(a, 4.6, 3.0, 2.2, relva=0x5b5340, rocha=0x4c4744, rug=.18, borda=.12, cy=.6)
    def fz(X, Y): d = fbm(xyz(X * .8, Y * .8, 3), 6, 6, crista=True) - .9; b = suave(Y - .28 * np.abs(X) ** 1.2 * .4, .0, .8); pic = sum(h * np.exp(-((X - x) ** 2 / .55 + (Y - y) ** 2 / .7)) for x, y, h in ((-2.2, 1.9, 1.5), (.1, 2.2, 2.3), (2.3, 1.8, 1.4))); r = suave(np.hypot(X / 4.5, (Y - .6) / 2.95), 1.0, .72); return (b * (.75 + .55 * d) + pic * (1 + .35 * d)) * r - .02
    a.grade(fz, lambda X, Y, Z, g: misto(misto(0x5b5450, 0x3a3638, np.clip(.4 * g + .5 * fbm(xyz(X * 2, Y * 2, Z * 2), 4), 0, 1)), 0x7a7470, suave(Z, 1.6, 2.5)), -4.5, -2.3, 4.5, 3.5, 190, 130, dentro=lambda X, Y: np.hypot(X / 4.5, (Y - .6) / 2.95) < .985)
    # portões de ferro
    a.caixa('rustica', P, 0, .12, 0, 2.3, .5, 1.25, afina=.9); a.portal(0, -.17, 0, .85, .95, .2, 0, P2, 'rustica', 0x34323a, 'metal', True, teto='cone', telha=P2, forma='ponta', altura_teto=3, ouro=None, janela='ogiva', luz='luz')
    for k in range(9): a.tubo('metal', F, [(-.38 + .095 * k, -.2, 0), (-.38 + .095 * k, -.2, .92 - .05 * abs(k - 4) ** 1.3)], .014, 4)
    for sg in (-1, 1):
        for k, (x, y, h) in enumerate(((1.25, .02, 1.5), (1.85, .25, 1.15), (2.5, .5, 1.0))): a.torre(sg * x, y, -.05, .2 - .02 * k, h, P if k % 2 else P2, 'rustica', teto='cone', telha=P2, lados=8, forma='ponta', altura_teto=3.4, ouro=None, janela='ogiva', luz='luz')
        a.muralha([(-2.5, .5), (-1.85, .25), (-1.25, .02)] if sg < 0 else [(1.25, .02), (1.85, .25), (2.5, .5)], 0, .62, .2, P, 'rustica', forma='ponta')
        pts = [(sg * .75, -.35), (sg * .8, -1.), (sg * .95, -1.7)]; a.muralha(pts if sg > 0 else pts[::-1], 0, .26, .11, P2, 'rustica', forma='ponta'); [a.torre(x, y, 0, .12, .45, P, 'rustica', teto='cone', telha=P2, lados=8, forma='ponta', altura_teto=3., ouro=None, luz='luz', janela='ogiva') for x, y in pts]
        for y in np.arange(-1.8, -.4, .28): a.torno('metal', F, [(.02, 0), (.014, .12), (.05, .17)], 6, sg * .42, y, 0, tampa=False); a.chama(sg * .42, y, .15, .13)
        for i in range(6): x, y = sg * a.r(1.3, 3.), a.r(-1.6, -.4); a.torno('rocha', 0x3a3335, [(a.r(.12, .22), 0), (.1, .03), (.05, -.04)], 14, x, y, .0, tampa=False); a.torno('luz', (1, .4, .1), [(.09, .012), (0, .014)], 10, x, y, 0, tampa=False)
    rampa(a, [(0, y, .012) for y in np.linspace(-2.2, -.25, 12)], .62, 0x6a6462); a.tubo('metal', F, [(-.5, -.3, 1.45), (0, -.36, 1.62), (.5, -.3, 1.45)], .05, 5, .02)
    penhascos(a, [(sg * a.r(.9, 4.), a.r(-.4, .7) + .25 * i * 0, -.1, a.r(.18, .5)) for sg in (-1, 1) for i in range(26)], 1.8, 0x55504f, 1); a.entulho(0, -.8, 0, 2.2, 90, .07, 0x5b5552); casas(a, [(sg * a.r(1.1, 2.6), a.r(-1.4, -.1), 0, a.r(0, 6), a.r(.14, .2)) for sg in (-1, 1) for _ in range(13)], 'sombrio'); return a


def aglarond(a, x0, y0, M):
    """As Cavernas Cintilantes: boca larga na rocha, colunas e cortinas minerais em volta de um lago quieto, à luz de uma tocha."""
    creme, ocre, rosa = 0xe9d8bd, 0xb87f4c, 0xd3a493; W, D, H = .125, .165, .175
    def brilho(P):   # o aplicativo não projeta sombra na gruta: a penumbra e o calor da tocha vão na cor
        P = np.atleast_2d(np.asarray(P, float)); q = np.linalg.norm(P - [-.061, .029, .035], axis=1); f = .09 + .62 * np.exp(-q / .055) + .3 * np.clip(1 - P[:, 1] / .06, 0, 1); return f[:, None] * [1.12, .84, .58]
    tom = lambda c, x, y, z=.04: np.clip(misto(c, c, 0.) * brilho((x, y, z))[0], 0, 1)
    with a.em(x0, y0, 0, math.pi):
        a.parede_arcos('rocha', 0x8d8574, -.15, .004, .15, .004, -.012, .24, .03, 1, vao=.62, alto=.7)
        # paredes, teto e fundo numa casca só, voltada para dentro
        n, m = 40, 22; q, u = np.meshgrid(np.linspace(-.06, math.pi + .06, n), np.linspace(0, 1, m)); e = np.sqrt(np.clip(1 - u ** 2.6, 0, 1)) ** .7; d = fbm(xyz(np.cos(q) * 3, np.sin(q) * 3, u * 4), 5, 71, crista=True) - .9; r = (1 + .16 * d) * e; V = np.stack([W * 1.04 * np.cos(q) * r, .012 + D * u, H * np.maximum(np.sin(q), -.08) * r], -1).reshape(-1, 3); i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij'))
        a.add('rocha', V, np.c_[i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j], misto(misto(0xb98a60, 0x5d4432, np.clip(.5 - 1.2 * d, 0, 1)), 0xe0b98c, np.clip(.8 * fbm(xyz(q * 5, u * 9, 3), 3, 72), 0, .6)).reshape(-1, 3) * brilho(V), organico=True)
        a.add('rocha', [(-W, -.02, .0008), (W, -.02, .0008), (W, D, .0008), (-W, D, .0008)], [(0, 1, 2, 3)], tom(0x8a6a4c, 0, .06)); a.add('polido', [(.066 * math.cos(g), .078 + .066 * math.sin(g), .003) for g in np.arange(24) * TAU / 24], [tuple(range(24))], 0x1c3f3c, np.zeros((24, 2)))
        for sg in (-1, 1):   # bordas de calcário em degraus
            for k in range(4): a.torno('polido', tom(misto(creme, rosa, .25 * k), sg * .09, .06, .02), [(.05 - .009 * k, 0), (.052 - .009 * k, .005), (.046 - .009 * k, .008)], 22, sg * (.092 + .004 * k), .07 + .012 * k, .002 + .0065 * k, sy=1.35, liso=True)
        teto = lambda x, y: H * .93 * math.sqrt(max(0., 1 - (x / (W * 1.06)) ** 2)) * math.sqrt(max(.1, 1 - (y / D) ** 2.6))
        for x, y, r in ((-.082, .035, .0095), (.08, .03, .0105), (-.05, .075, .007), (.052, .068, .0075), (-.078, .1, .008), (.082, .105, .008), (-.024, .118, .006), (.026, .112, .0065), (0, .142, .006), (-.05, .135, .006), (.055, .14, .006)):
            h = teto(x, y); c1 = tom(misto(creme, (ocre, rosa, creme)[int(a.r() * 3)], a.r(.1, .55)), x, y, .05); a.torno('polido', c1, [(r * 2., 0), (r * 1.35, h * .05), (r * .8, h * .16), (r * .62, h * .42), (r * .72, h * .6), (r * 1.3, h * .78), (r * 2.2, h * .92), (r * 3., h * 1.03)], 14, x, y, .002, liso=True, tampa=False)
            for g in np.arange(9) * TAU / 9 + a.r(): a.tubo('polido', np.clip(np.asarray(c1) * 1.06, 0, 1), [(x + r * 2.5 * math.cos(g), y + r * 2.5 * math.sin(g), h * .99), (x + r * 1.25 * math.cos(g), y + r * 1.25 * math.sin(g), h * .77), (x + r * .72 * math.cos(g), y + r * .72 * math.sin(g), h * a.r(.42, .62))], r * .3, 5, r * .1)
        for _ in range(130):   # estalactites
            x, y = a.r(-.112, .112), a.r(.014, .15); h = teto(x, y); L = a.r(.008, .04) * (1.3 if abs(x) > .05 else 1)
            if h > .05: a.torno('polido', tom(misto(creme, (ocre, rosa)[int(a.r() * 2)], a.r(0, .6)), x, y, h * .7), [(0, -L), (.0011, -L * .6), (.0032, .006)], 6, x, y, h, tampa=False)
        for _ in range(34): g = a.r(-.35, math.pi + .35); x, y = a.r(.07, .084) * math.cos(g), .078 + .078 * math.sin(g); a.torno('polido', tom(misto(creme, ocre, a.r(0, .5)), x, y), [(.0042, 0), (.0022, .006), (0, a.r(.008, .024))], 7, x, y, .002, liso=True)
        for _ in range(70):   # cristais e veios que devolvem a luz da tocha
            g, k = a.r(.15, math.pi - .15), a.r(.1, .75); f = .9 * math.sqrt(1 - k ** 2.6) ** .7; a.torno(('luz', 'luzfria', 'luz')[int(a.r() * 3)], ((1, .82, .5), (.75, .92, 1), (1, .7, .62))[int(a.r() * 3)], [(0, -.0012), (.0009, 0), (0, .0012)], 4, W * math.cos(g) * f, .012 + D * k, H * math.sin(g) * f, tampa=False)
        a.tubo('madeira', 0x5a3d24, [(-.062, .03, .008), (-.0615, .029, .03)], .0011, 5); a.chama(-.0615, .029, .029, .012); a.torno('luz', (1, .62, .28), [(.0026, 0), (0, .0035)], 6, .05, .125, .03, tampa=False)
        [a.torno('tecido', k, [(.0036, 0), (.0024, .011), (0, .013)], 7, x, y, .008) or a.esfera('reboco', 0xd9b08c, x, y, .0142, .0016, .0016, .0018, 6) for x, y, k in ((-.071, .034, 0x5f6b48), (-.066, .042, 0x7a4a2c))]


def helm(c):
    a = c.atelie(3019); ruina = c.fase == 'ruina'; P, M = 0xada596, 0xc0b8a8; c.fundacao(a, .84, .8, .34, relva=0x74803f, rug=.03, borda=.05)
    larg = lambda Y: np.interp(Y, [-.75, -.56, -.45, -.2, .1, .4, .8], [.02, .12, .2, .3, .4, .5, .62]); xr = lambda Y: .052 + .03 * np.sin(np.asarray(Y) * 7) * np.clip(np.abs(np.asarray(Y) - .13) * 4, 0, 1)
    def fz(X, Y):
        d = fbm(xyz(X * 5, Y * 5, 3), 5, 6, crista=True) - .9; w = larg(Y) + .05 * fbm(xyz(X * 0, Y * 7, 5), 3); k = suave(np.abs(X), w, w + .11); dg = np.floor((k * .43 + .05 * d) * 9) / 9; Z = k * (.36 + .13 * d) * (1 - .45 * suave(Y, .1, .75)) * .7 + k * dg * .3
        esp = np.hypot((X - .31) / .19, (Y - .19) / .16); Z = np.maximum(Z, .078 * suave(esp + .12 * d, 1.12, .84)); r = (np.abs(X / .84) ** 4 + np.abs(Y / .8) ** 4) ** .25; Z = Z * suave(r, 1., .86); return Z - .012 * suave(np.abs(X - xr(Y)), .032, .018) * (Z < .03) - .004 * suave(r, .92, 1.)
    vale = fz; fz = lambda X, Y: np.where(Y < -.518, np.maximum(vale(X, Y), (.225 + .05 * fbm(xyz(X * 7, Y * 7, 9), 4, 7)) * suave(np.abs(X - .05), .3, .15) * suave(Y, -.8, -.7)), vale(X, Y))
    a.grade(fz, lambda X, Y, Z, g: misto(misto(0x8d8574, 0x6a6459, np.clip(.2 * g + .5 * fbm(xyz(X * 8, Y * 8, Z * 14), 4), 0, 1)), misto(0x6f7f3c, 0x8a8a50, np.clip(.5 + fbm(xyz(X * 9, Y * 9, 1), 3), 0, 1)), suave(g, .9, .35)), -.84, -.8, .84, .8, 170, 160, dentro=lambda X, Y: ((X / .84) ** 4 + (Y / .8) ** 4 < .94) & ~((np.abs(X - .05) < .118) & (np.abs(Y + .52) < .012)))
    Yr = np.linspace(-.5, .78, 40); Xr = xr(Yr); i = np.arange(39); a.add('agua', np.r_[np.c_[Xr - .02, Yr, np.full(40, -.003)], np.c_[Xr + .02, Yr, np.full(40, -.003)]], np.c_[i, i + 40, i + 41, i + 1], 0x4f8790)
    # Muro de Helm: 20 pés de altura… na maquete, ampliado; ameias voltadas ao norte
    kw = dict(m=.0115, passo=.09, seteiras=True); W0, W1 = (.175, .15), (-.44, .13)
    if ruina: a.muralha([W0, (.105, .145)], 0, .075, .03, P, **kw); a.muralha([(-.01, .14), W1], 0, .075, .03, P, **kw); [a.muralha([(.105, .145), (.085, .144)], 0, .075, .03, P, queda=lambda i: .5), a.muralha([(.012, .141), (-.01, .14)], 0, .075, .03, P, queda=lambda i: .4)]; a.entulho(.05, .15, -.004, .07, 60, .014, P); a.torno('rocha', 0x3a342e, [(.045, .001), (.02, -.004), (0, -.005)], 12, .05, .165, .003, tampa=False)
    else:
        a.muralha([W0, (.085, .143)], 0, .075, .03, P, **kw); a.muralha([(.02, .14), W1], 0, .075, .03, P, **kw); a.parede_arcos('cantaria', P, .085, .143, .02, .14, -.006, .081, .034, 1, vao=.34, alto=.3); a.ameias('cantaria', P, .085, .158, .02, .155, .075, .0115, .008)
        [a.tubo('metal', 0x3d3a36, [(.0415 + .0055 * k, .158, -.005), (.0415 + .0055 * k, .158, .018)], .0012, 4) for k in range(5)]
    for x in (-.36, -.2): a.escada(x, .03, 0, x, .118, .073, .022, P)
    # Forte da Trombeta sobre a rocha
    R = lambda q, r=1.: (.315 + .135 * r * math.cos(q), .19 + .108 * r * math.sin(q)); g = 1.95; an = np.linspace(g + .17, g + TAU - .17, 13); a.muralha([R(q) for q in an], .068, .072, .024, M, m=.01, passo=.06); [a.torre(*R(q), .06, .021, .11, M, m=.007) for q in an[2:-1:3]]
    a.portal(*R(g, 1.), .069, .036, .046, .026, g + math.pi / 2, M, teto='ameias')
    casas(a, [(*R(q, .66), .07, q + math.pi / 2 * -1, .027) for q in np.arange(2.9, 7.2, .42)], 'norte', (1, 2)); salao(a, .30, .165, .07, .09, .045, .04, .1, P, 0x6d5a44, contra=False, alt=.6)
    a.torre(.375, .15, .066, .037, .21, M, teto='ameias', cor_det=0xd0c8b7, m=.009, andares=5); a.torre(.375, .15, .27, .02, .06, M, teto='cone', telha=0x6d5a44, altura_teto=2.2); a.tubo('metal', 0xc9a04a, [(.375, .17, .315), (.375, .19, .32), (.37, .207, .33), (.365, .215, .345)], .003, 6, .0085)
    rampa(a, [(*p, z) for p, z in ((R(g, 1.12), .069), (R(g + .1, 1.4), .058), (R(g + .32, 1.75), .035), (R(g + .55, 2.1), .012), (R(g + .7, 2.5), .003))], .03, 0xa39b89, 'calcamento', .012)
    aglarond(a, .05, -.52, M)   # no fundo do desfiladeiro, voltada ao norte
    penhascos(a, [(sg * (float(larg(y)) + a.r(.03, .12)), y, float(fz(np.array(sg * (float(larg(y)) + .04)), np.array(y))) - .05, a.r(.05, .1)) for sg in (-1, 1) for y in a.rng.uniform(-.55, .6, 18) if not (sg > 0 and .02 < y < .36)], 1.3, 0x857d6d, 1); a.rochas([(sg * float(larg(y)) * a.r(.86, 1.), y, -.003, a.r(.008, .028)) for sg in (-1, 1) for y in a.rng.uniform(-.5, .7, 60)], 0x857d6d)
    a.arvores([(x, y, float(fz(np.array(x), np.array(y))) - .003, a.r(.03, .06)) for x, y in ((a.r(-.8, .8), a.r(-.7, .72)) for _ in range(300)) if abs(x) > float(larg(y)) + .13 and float(fz(np.array(x), np.array(y))) > .12], 'pinheiro', (0x3f5a3a, 0x4a6440, 0x35503a)); a.arvores([(a.r(-.36, .0), a.r(-.35, .02), 0, a.r(.025, .045)) for _ in range(10)], 'folhosa')
    if ruina: [a.tubo('madeira', 0x5d4630, [(x, y, 0), (x + a.r(-.01, .01), y - .035, .07)], .0022, 4) for x, y in ((-.1, .19), (-.17, .19), (-.28, .185))]; [a.chama(a.r(-.4, .3), a.r(.2, .5), 0, a.r(.012, .024)) for _ in range(5)]
    return a


def caras_galadhon(c):
    a = c.atelie(777); vivo = c.fase == 'ativo'; B, V = 0xe9ece6, 0x5c7a34; rx, ry = .47, .38; g = -math.pi / 2
    c.fundacao(a, .6, .5, .34, relva=0x5f7a34, rug=.02); fz = lambda X, Y: .001 + .075 * suave(np.hypot(X / rx, Y / ry), .86, .1); z = lambda x, y: float(fz(np.array(x), np.array(y)))
    a.relevo(lambda X, Y: fz(X, Y) - .02 * suave(np.abs(np.hypot(X / .53, Y / .435) - 1), .05, .015), lambda X, Y, Z, k: misto(misto(0x6a8a38, 0x86a048, np.clip(.5 + fbm(xyz(X * 13, Y * 13, 1), 3), 0, 1)), 0xd6c25a, np.clip(.8 * fbm(xyz(X * 21, Y * 21, 7), 2), 0, .5)), .6, 120, 44, 0, 'relva', sy=.83)
    e = elipse(rx, ry, 46, g + .11, g + TAU - .11, fecha=True)   # muro verde
    for (x0, y0), (x1, y1) in zip(e, e[1:]): L = math.hypot(x1 - x0, y1 - y0); a.caixa('relva', a.tom(V, .12), (x0 + x1) / 2, (y0 + y1) / 2, -.002, L * 1.12, .026 + a.r(0, .005), .05 + a.r(0, .008), math.atan2(y1 - y0, x1 - x0), bisel=.006, afina=.9)
    a.portal(0, -ry * 1.0, 0, .042, .06, .03, 0, B, ogiva=True, teto='lanterna', telha=0x7f9a92, janela='ogiva', altura_teto=3, folhas=0xc9b26a, aberto=not vivo); a.ponte(0, -.50, 0, -.40, .012, .04, 2, .025, B, arqueada=.006, ogiva=True); a.torno('calcamento', B, [(.545, .0), (.55, .0015), (.535, .0015)], 90, tampa=False, sy=.82)
    copas = {}
    def mall(k):
        def f(m):
            rg = np.random.default_rng(700 + k); tc = lin(0xc3c6bf)
            for q in np.arange(7) * TAU / 7: m.tubo('madeira', tc, [(.1 * math.cos(q), .1 * math.sin(q), -.02), (.045 * math.cos(q), .045 * math.sin(q), .05), (.02 * math.cos(q), .02 * math.sin(q), .25)], .02, 5, .012)
            m.tubo('madeira', tc, [(0, 0, -.02), (.004, 0, .3), (-.004, .003, .6), (0, 0, .95)], .044, 10, .012); fol = []
            for i in range(15):
                q = i * 2.4 + rg.uniform(-.2, .2); b = .46 + .034 * i; L = .31 * (1 - .035 * i) * rg.uniform(.85, 1.1); p1 = (math.cos(q) * L * .55, math.sin(q) * L * .55, b + .075); p2 = (math.cos(q) * L, math.sin(q) * L, b + .1); m.tubo('madeira', tc, [(0, 0, b), p1, p2], .0125, 5, .004); fol += [(p2, .105), (p1, .085), ((p2[0] * .8 + rg.uniform(-.06, .06), p2[1] * .8 + rg.uniform(-.06, .06), p2[2] + .055), .085)]
            fol += [((0, 0, 1.0), .12), ((.05, .03, .93), .1)]
            copas.setdefault(k, fol)
        return f
    P = [(0, .03, .40)] + [(.17 * math.cos(q), .02 + .135 * math.sin(q), a.r(.27, .32)) for q in np.arange(5) * TAU / 5 + .3] + [(.335 * math.cos(q), .265 * math.sin(q), a.r(.22, .29)) for q in np.arange(11) * TAU / 11 + .1 if abs(math.sin(q) + 1) > .06]
    cores = (0xd9b04a, 0xe6c464, 0xcfa23c) if vivo else (0xb59a55, 0x9a8a50, 0xc0a558)
    for i, (x, y, h) in enumerate(P):
        M = mat4(x, y, z(x, y) - .004, a.r(0, 6), h * .92, None, h); a.carimbar(('mallorn', i % 3), mall(i % 3), [M], None)
        for p, r in copas[i % 3]:   # cada ramo termina em tufos de folhas
            for _ in range(3 if h > .3 else 2): q = (M @ [*(np.array(p) + a.rng.normal(0, r * .42, 3) * [1, 1, .7]), 1.])[:3]; t = h * r * a.r(2., 2.9); a.arvores([(q[0], q[1], q[2] - t / 2, t)], 'tufo', tom=cores[int(a.rng.integers(0, 3))], exato=True)
    pisos = []
    for i, (x, y, h) in enumerate(P):   # telain, escadas em caracol e lanternas
        z0 = z(x, y); n = 3 if i == 0 else 2 if h > .26 else 1
        for k in range(n):
            zp = z0 + h * (.2 + .13 * k); r = (.062 if i == 0 else .042) * (1 - .12 * k); pisos.append((x, y, zp, r, i, k))
            if not vivo and (i * 3 + k) % 3 == 0: continue
            a.torno('madeira', 0xb9a680, [(r * .55, -.006), (r, 0), (r, .0025)], 20, x, y, zp); a.torno('madeira', 0xe3dcc6, [(r * .985, .010), (r * 1.0, .0115), (r * .985, .012)], 20, x, y, zp, tampa=False)
            for q in np.arange(14) * TAU / 14: a.tubo('madeira', 0xe3dcc6, [(x + r * .985 * math.cos(q), y + r * .985 * math.sin(q), zp), (x + r * .985 * math.cos(q), y + r * .985 * math.sin(q), zp + .011)], .0008, 3)
            if vivo or a.r() < .4:
                rr = r * .62; hh = .02 if i else .03
                for q in np.arange(8) * TAU / 8: a.tubo('madeira', B, [(x + rr * math.cos(q), y + rr * math.sin(q), zp), (x + rr * math.cos(q), y + rr * math.sin(q), zp + hh)], .0018, 4)
                a.coruchéu('telha', 0x8fae9f, x, y, zp + hh, rr * 1.25, hh * 1.1, 16, ouro=0xe3c46a)
            if vivo: [a.torno(('luz', 'luzfria')[int(q * 3) % 2], (1, .9, .6), [(0, 0), (.0032, .004), (0, .009)], 6, x + r * .9 * math.cos(q), y + r * .9 * math.sin(q), zp + .013, tampa=False) for q in np.arange(4) * TAU / 4 + i]
        t = np.arange(int(h * .2 / .0042)) * .42 + 1; alto = z0 + h * .2; [a.caixa('madeira', 0xe3dcc6, x + (.055 * h + .009) * math.cos(q), y + (.055 * h + .009) * math.sin(q), z0 + .0042 * j, .016, .0058, .0016, q, bisel=0) for j, q in enumerate(t)]
    niv = [p for p in pisos if p[5] == 0]; pares = [(0, k) for k in range(1, 6)] + [(k, 1 + k % 5) for k in range(1, 6)] + [(k, k + 1) for k in range(6, len(P) - 1)] + [(1 + k % 5, 6 + (2 * k) % (len(P) - 6)) for k in range(5)]
    for k, (i, j) in enumerate(pares):   # passarelas suspensas
        if not vivo and k % 2: continue
        A, B2 = np.array(niv[i][:3]), np.array(niv[j][:3]); d = (B2 - A)[:2]; L = np.linalg.norm(d); u = d / L; n = max(6, int(L / .008)); s0, s1 = niv[i][3] / L, 1 - niv[j][3] / L; t = np.linspace(s0, s1, n); Q = A + (B2 - A) * t[:, None]; Q[:, 2] -= .1 * L * np.sin(np.pi * (t - s0) / (s1 - s0)) * .35; ang = math.atan2(*u[::-1])
        for q in Q: a.caixa('madeira', 0xcbb98f, *q, L * (s1 - s0) / n * .8, .012, .0013, ang, bisel=0)
        for sg in (-1, 1): a.tubo('madeira', 0xe3dcc6, Q[::2] + [-u[1] * sg * .0062, u[0] * sg * .0062, .009], .0008, 3)
    if vivo: a.torno('cantaria', B, [(.024, 0), (.025, .006), (.021, .006)], 20, .06, -.09, z(.06, -.09), tampa=False); fonte(a, .06, -.09, z(.06, -.09), .02, B); a.torno('metal', 0xdfe6e8, [(.003, 0), (.002, .008), (.009, .012)], 10, -.12, -.12, z(-.12, -.12))
    rampa(a, [(.05 * math.sin(y * 16) * (y > -.36), y, z(.05 * math.sin(y * 16) * (y > -.36), y) + .0018) for y in np.linspace(-.4, -.03, 22)], .02, 0xdad5c4); return a


# ------------------------------------------------------------------ passagens e muros no relevo
def orfalch(c):
    a = c.atelie(116); ruina = c.fase == 'abandonado'
    with a.grupo('Pontos no relevo'): pass
    MAT = dict(Madeira=(0x8a6a48, 'madeira', 0x6b4b2e, 'madeira', 0x8c8474), Pedra=(0x9b978c, 'rustica', 0x7d7a72, 'cantaria', 0x8f8b80), Bronze=(0xb9a98c, 'cantaria', 0xb07a3c, 'metal', 0x9c8f78), Ferro=(0x77767a, 'rustica', 0x3f3d42, 'metal', 0x66656a), Prata=(0xe3e6e6, 'cantaria', 0xcfd8dd, 'metal', 0xd3d6d6), Ouro=(0xefe3c4, 'cantaria', 0xe0b04a, 'metal', 0xdccda6), Aço=(0xb9c0c6, 'cantaria', 0x93a0aa, 'metal', 0xa3abb2))
    for no in c.d['nos']:
        if not no['nome'].startswith('Portão de '): continue
        nome = no['nome']; ch = nome[10:].split()[0]; cor, mat, fol, mf, tor = MAT[ch]; M4 = np.array(no['matriz']).reshape(4, 4).T
        with a.grupo(nome, 'Pontos no relevo', M4):
            q = (lambda i: a.r(.2, .8)) if ruina else None; H = .1
            for sg in (-1, 1):   # muros até as escarpas e rochas que fecham a passagem
                pts = [(sg * .11, 0), (sg * .3, .01)]; a.muralha(pts if sg > 0 else pts[::-1], -.02, H + .02, .035, cor, mat, queda=q, m=.012); a.torre(sg * .1, 0, -.02, .034, (.2 if not ruina else a.r(.07, .13)), tor, mat, teto='nada' if ruina else ('cupula' if ch in ('Ouro', 'Prata') else 'cone'), telha=fol, mat_teto=mf if mf != 'cantaria' else 'telha', altura_teto=2.4)
                penhascos(a, [(sg * a.r(.28, .42), a.r(-.12, .12), -.05, a.r(.1, .2)) for _ in range(7)], 1.7, 0x8a867b, 2)
            if ruina: a.entulho(0, 0, -.004, .16, 40, .016, cor); continue
            a.portal(0, 0, -.004, .075, .09, .04, 0, cor, mat, fol, mf, ch in ('Ouro', 'Prata', 'Bronze'), torres=False)
            if ch == 'Madeira': [a.tubo('madeira', 0x5d4228, [(x, -.028, 0), (x, -.028, .115)], .006, 6, .003) for x in np.arange(-.069, .07, .0115) if abs(x) > .042]
            if ch == 'Ferro': [a.tubo('metal', 0x35333a, [(.036 * math.sin(t * 2.2 + k), -.026, .008 + .012 * t) for t in np.linspace(0, 6.4, 14)], .0026, 4) for k in np.arange(6) * TAU / 6]
            if ch == 'Prata': a.torno('luzfria', (.9, .95, 1), [(0, -.012), (.012, 0), (0, .012)], 14, 0, -.028, .108, liso=True, tampa=False)
            if ch == 'Ouro': [a.tubo('metal', fol, [(0, -.028, .105), (.022 * math.cos(k), -.028, .105 + .022 * math.sin(k))], .0022, 4, .0005) for k in np.arange(12) * TAU / 12]
            if ch == 'Aço': [a.tubo('metal', 0xcdd6dc, [(x, -.03, 0), (x, -.03, .1), (x, -.03, .122)], .0028, 4, .0004) for x in np.arange(-.066, .067, .011)]; a.torno('metal', 0xe9eef2, [(.012, 0), (.016, .012)], 8, 0, 0, .145)
            rampa(a, [(0, y, .001) for y in np.linspace(-.2, .2, 5)], .06, 0x9a9484)
            [lampiao(a, sg * .045, -.06, 0, .03) for sg in (-1, 1)]
    return a


def rammas(c):
    a = c.atelie(3019); P = 0xc6bda9
    with a.grupo('Relevo'):
        for no in c.d['nos']:
            if no.get('geo') is None or c.d['nos'][no['pai']]['nome'] != 'Relevo': continue
            V, _ = c.malha(no); p = V.reshape(-1, 4, 3).mean(1); p[:, 2] = V.reshape(-1, 4, 3)[:, ::2, 2].mean(1) - .012; fim = c.fase == 'ruina'
            Q = [tuple(x) for x in p][::-1]; a.muralha(Q, 0, .05, .06, P, m=.02, seteiras=False, passo=.3, queda=(lambda i, n=len(Q): .45 if i in (0, n - 2) else 1.) if fim else None)
            for x, y, z in Q[::4]: a.torre(x, y, z - .01, .055, .085, 0xb7ae9b, m=.02, andares=1)
            if fim: [a.entulho(*q, .18, 26, .03, P) for q in (Q[0], Q[-1])]
            else:   # o muro chega até as fortalezas
                M4 = c.pontos('Fortalezas da Calçada'); pontas = [(M4 @ [0, sg * .6, 0, 1])[:2] for sg in (-1, 1)]
                for q, inicio in ((Q[0], True), (Q[-1], False)):
                    e = min(pontas, key=lambda w: math.hypot(w[0] - q[0], w[1] - q[1])); t = np.linspace(0, 1, 6); l = [(x, y, float(c.terreno(x, y)) - .012) for x, y in zip(e[0] + (q[0] - e[0]) * t, e[1] + (q[1] - e[1]) * t)]
                    if .05 < math.dist(e, q[:2]) < 3: a.muralha(l if inicio else l[::-1], 0, .05, .06, P, m=.02, seteiras=False, passo=.3)
    with a.grupo('Pontos no relevo'): pass
    with a.grupo('Fortalezas da Calçada', 'Pontos no relevo', c.pontos('Fortalezas da Calçada')):
        for sg in (-1, 1): a.torre(0, sg * .2, -.02, .085, .23, 0xd9d1be, teto='ameias'); a.torre(-.16, sg * .27, -.02, .05, .15, P, teto='cone', telha=0x586873); a.muralha([(0, sg * .2), (.0, sg * .62)][::sg], -.01, .075, .05, P, m=.016); casas(a, [(-.12 - .07 * k, sg * (.13 + .02 * (k % 2)), 0, sg * math.pi / 2 + math.pi / 2, .04) for k in range(5)], 'gondor')
        a.portal(0, 0, 0, .1, .11, .07, math.pi / 2, 0xe6dfcd, torres=False, aberto=c.fase == 'ruina'); a.caixa('cantaria', 0xe6dfcd, 0, 0, .159, .09, .32, .012); rampa(a, [(x, 0, .003) for x in np.linspace(-.7, .7, 15)], .09, 0xb3aa95, 'calcamento', .008); [a.bandeira(0, sg * .2, .2, .12, 0x23272e) for sg in (-1, 1)]
    return a


def meneltarma(c):
    a = c.atelie(32)
    with a.grupo('Relevo'):
        V, F = c.malha(next(n for n in c.d['nos'] if n.get('geo') is not None)); V = V.reshape(-1, 4, 3); e, d = V[:, 0], V[:, 2]; n = len(V); k = 5; t = np.linspace(0, 1, k); G = (e[:, None] * (1 - t)[None, :, None] + d[:, None] * t[None, :, None]); G[:, 0, 2] -= .02; G[:, -1, 2] -= .02; i, j = (g.ravel() for g in np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing='ij'))
        cor = misto(0xb9ae96, 0x9a8f78, np.clip(.5 + fbm(G * 3, 3), 0, 1)); Fq = np.c_[i * k + j, i * k + j + 1, i * k + k + j + 1, i * k + k + j]; q = G.reshape(-1, 3)[Fq[0]]; Fq = Fq if np.cross(q[1] - q[0], q[3] - q[0])[2] > 0 else Fq[:, ::-1]; a.add('calcamento', G.reshape(-1, 3), Fq, cor.reshape(-1, 3), organico=True)
        for lado in (e, d): a.rochas([(*p[:2], p[2] - .006, a.r(.012, .03)) for p in lado[::2]], 0xa39b8a, .5)
        for p, q2 in zip(e[::20], d[::20]): a.torno('cantaria', 0xd9d1be, [(.02, 0), (.015, .01), (.012, .07), (0, .085)], 4, *p, facetado=True); a.torno('cantaria', 0xd9d1be, [(.02, 0), (.015, .01), (.012, .07), (0, .085)], 4, *q2, facetado=True)
    return a
