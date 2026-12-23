"""Minas Tirith e Edoras."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU
from comum import *
from cidades import salao, fonte

PE = .0003048


def minas_tirith(c):
    a = c.atelie(2002); B, M, T, RO = 0xeeebe2, 0xfbf9f2, 0x8d99a3, 0x97907f; raio = lambda i: .62 - .08 * i; Z = lambda i: i * 100 * PE; oeste = lambda x, y, r: x < 0 and abs(y) < .135 + .05 * (1 - r / .62)
    c.fundacao(a, .67, .67, .6, relva=0x74803f, rocha=RO, nome='Rocha', rug=.05, borda=.03)
    # ombro do Mindolluin a oeste, colado à cidade
    def fz(X, Y):
        d = fbm(xyz(X * 4.5, Y * 4.5, 3), 5, 6, crista=True) - .9; e = suave(-X, .1, .3); perfil = np.interp(-X, [.1, .3, .6, .9, 1.3], [.19, .19, .2, .3, .5]); w = np.interp(-X, [.1, .5, .8, 1.3], [.09, .1, .26, .5]); return e * perfil * suave(np.abs(Y) + .04 * d, w + .17, w * .75) * (1 + .3 * d * suave(np.abs(Y), .05, .16)) - .03 * suave(-X, 1.22, 1.32) - .012
    a.grade(fz, lambda X, Y, Z_, g: misto(misto(RO, 0x6f695e, np.clip(.25 * g + .5 * fbm(xyz(X * 7, Y * 7, Z_ * 9), 4), 0, 1)), 0x7a8049, suave(g, .8, .3) * .6), -1.32, -.66, -.06, .66, 90, 100, dentro=lambda X, Y: fz(X, Y) > -.0085)
    # sete círculos: rocha talhada, muralha branca, casas e torres
    for i in range(7):
        r = raio(i); ext = i == 0; cor = 0x4a4c52 if ext else B; g = 0. if ext else (-.7 if i % 2 else .7); h = .05 if ext else .026; zb = Z(i)
        if i: a.torno('cantaria', 0xd9d5c9, [(r * 1.012, Z(i - 1) - .002), (r, zb - .003), (r * 1.006, zb)], 96, tampa=False)
        piso(a, 'calcamento', 0xcfcabc, r, r, zb + .0008, .0005, 96)
        vao = .035 / r if ext else .022 / r; proa = 0 if ext else .05 / r; trechos = [(g + vao, g + TAU - vao)] if ext else [(g + vao, TAU - proa), (proa, g - vao)] if g > 0 else [(proa, g + TAU - vao), (g + vao, -proa)]
        for q0, q1 in trechos:
            n = max(1, int((q1 - q0) * r / .062)); pts = [(r * math.cos(q), r * math.sin(q)) for q in np.linspace(q0, q1, n + 1)]; seg = []
            for p in pts + [None]:
                if p is not None and not oeste(*p, r): seg.append(p); continue
                if len(seg) > 1:
                    a.muralha(seg, zb - .002, h, .016 if ext else .009, cor, 'cantaria', m=.0062 if ext else .0042, seteiras=ext, contraforte=ext, passo=.06)
                    for j in range(0, len(seg), 3 if ext else 4): a.torre(*seg[j], zb - .004, .017 if ext else .0095, h * (1.75 if ext else 2.), cor, teto='ameias' if ext or j % 8 else 'cone', telha=T, m=.0055 if ext else .0036, andares=1)
                seg = []
        a.portal(r * math.cos(g), r * math.sin(g), zb, .034 if ext else .017, .042 if ext else .021, .024 if ext else .014, g + math.pi / 2, cor if ext else M, folhas=0x5f6a70 if ext else 0x6b5138, mat_folhas='metal' if ext else 'madeira', teto='ameias' if ext else 'cone', telha=T)
        if i < 6:
            rn = raio(i + 1); L = []
            for fr, t in ((.80, .0235), (.52, .0225), (.24, .022)): rr = rn + (r - rn) * fr; L += [p for p in anel_de_casas(a, rr, zb + .0008, t, folga=1.32, dentro=1 if fr > .3 else -1, livre=lambda x, y, r=rr: not (x > 0 and abs(y) < (.03 if ext else .062)) and not oeste(x, y, r) and all(abs(math.atan2(math.sin(math.atan2(y, x) - k), math.cos(math.atan2(y, x) - k))) * r > .026 for k in (g, 0. if i else 9, -.7 if (i + 1) % 2 else .7)))]
            casas(a, L, 'gondor', (1, 2, 2, 3), prop=(.95, 1.45), telha=T, parede=0xf1eee4, leve=True)
            for q in a.rng.uniform(.3, TAU - .3, 7):
                rr = rn + (r - rn) * .5; x, y = rr * math.cos(q), rr * math.sin(q)
                if not oeste(x * 1.02, y, rr): a.torre(x, y, zb, .0088, a.r(.045, .062), M, teto=('cone', 'cupula')[int(q * 7) % 2], telha=(T, 0x7f9aa0)[int(q * 7) % 2], andares=3)
            a.arvores([(rr * math.cos(q), rr * math.sin(q), zb, a.r(.011, .018)) for q in a.rng.uniform(.25, TAU - .25, 22) for rr in [rn + (r - rn) * .38] if not oeste(rr * math.cos(q), rr * math.sin(q), rr)], 'leve')
    # a proa: quilha de rocha com parapeito no alto
    zt = Z(7); q = np.linspace(0, 1, 12); hh = np.linspace(0, 1, 9); V = np.array([(.13 + (.375 - .03 * (1 - k) + .012 * math.sin(k * 21 + u * 9)) * (1 - 0) * u ** 1 + .0, sg * (.05 + .022 * (1 - k)) * (1 - u) ** .7 * (1 + .16 * math.sin(k * 17 + u * 13) + .1 * math.sin(k * 41 + u * 29)), Z(0) + (zt - Z(0)) * k) for sg in (-1, 1) for k in hh for u in q]); w = 12; i, j = (x.ravel() for x in np.meshgrid(np.arange(8), np.arange(11), indexing='ij'))
    for s_, o in ((-1, 0), (1, 108)): F = np.c_[o + i * w + j, o + i * w + j + 1, o + i * w + w + j + 1, o + i * w + w + j]; a.add('rocha', V, F if s_ < 0 else F[:, ::-1], 0xb5ae9e, organico=True)
    topo = np.r_[V[96:108], V[204:216][::-1]]; a.add('calcamento', topo, [(k, k + 1, 22 - k, 23 - k) for k in range(11)], 0xe3dfd3); [a.muralha([tuple(p[:2]) for p in (V[96:108:3] if sg < 0 else V[204:216:3][::-1])], zt - .001, .006, .003, M, m=.002, seteiras=False, contraforte=False) for sg in (-1, 1)]
    # Cidadela: parapeito, Pátio da Fonte, salão, Torre de Ecthelion
    z6 = Z(6); r = raio(6); a.torno('cantaria', B, [(r * 1.0, z6), (r * .985, zt)], 64, tampa=False); piso(a, 'calcamento', 0xe9e6db, r * .985, r * .985, zt, .0005, 64); a.muralha(elipse(r * .97, r * .97, 30), zt - .001, .006, .0032, M, fechada=True, m=.0022, seteiras=False, contraforte=False)
    TH = 300 * PE; tx = -.108; salao(a, -.052, 0, zt, .066, .034, .024, math.pi / 2 * 0, M, T, estilo='arco', alt=.55, curva=.1, andar=.012); [salao(a, -.035, sg * .058, zt, .05, .02, .014, 0 if sg > 0 else math.pi, B, T, alt=.6, contra=False) for sg in (-1, 1)]; [a.torre(x, y, zt, .0062, .042, M, teto='cone', telha=T, altura_teto=3) for x in (-.088, -.018) for y in (-.02, .02)]
    a.torno('cantaria', M, [(.0165, 0), (.0145, .012), (.012, .014), (.0105, TH * .42), (.0118, TH * .43), (.0118, TH * .45), (.0092, TH * .46), (.0082, TH * .74), (.0118, TH * .79), (.0118, TH * .82)], 16, tx, 0, zt)
    for k in range(8): b = k * TAU / 8; a.tubo('cantaria', B, [(tx + rr * math.cos(b), rr * math.sin(b), zt + zz) for rr, zz in ((.0175, 0), (.0125, .02), (.0112, TH * .43), (.0088, TH * .74), (.0125, TH * .82), (.0128, TH * .85))], .0011, 4, .0004); a.tubo('cantaria', M, [(tx + .0088 * math.cos(b), .0088 * math.sin(b), zt + TH * .82), (tx + .0088 * math.cos(b), .0088 * math.sin(b), zt + TH * .88)], .0009, 4)
    for f_ in range(9):
        for k in range(4): b = k * TAU / 4 + (f_ % 2) * .785; rr = .0119 - .00038 * f_; t = .001; a.janelas(tx + rr * math.cos(b) + t * math.sin(b), rr * math.sin(b) - t * math.cos(b), tx + rr * math.cos(b) - t * math.sin(b), rr * math.sin(b) + t * math.cos(b), zt + .034 + f_ * .0042, .003, .002, .0014, estilo='ogiva', cor=M)
    a.torno('cantaria', M, [(.0105, 0), (.0108, .001), (.009, .002)], 16, tx, 0, zt + TH * .88); a.coruchéu('metal', 0xe3e9ec, tx, 0, zt + TH * .9, .009, TH * .1, 16, ouro=0xffffff); a.bandeira(tx, 0, zt + TH * .98, .016, 0xf4f4f0)
    a.torno('relva', 0x7f9a4a, [(.022, .0004), (0, .0006)], 24, .04, 0, zt, tampa=False); fonte(a, .036, -.009, zt, .0075, M)
    def arvore(viva):
        t = .021; a.tubo('madeira', 0xf4f2ea if viva else 0xaaa598, [(.046, .009, zt), (.0465, .0088, zt + t * .3), (.0455, .0094, zt + t * .6), (.046, .009, zt + t * .85)], .0011, 6, .0004)
        for k in range(9): b = k * 2.4; h0 = t * (.3 + .06 * k); L = t * (.42 - .025 * k); p = [(.046, .009, zt + h0), (.046 + L * .5 * math.cos(b), .009 + L * .5 * math.sin(b), zt + h0 + t * .13), (.046 + L * math.cos(b + .3), .009 + L * math.sin(b + .3), zt + h0 + t * .3)]; a.tubo('madeira', 0xf4f2ea if viva else 0xaaa598, p, .0005, 4, .00012); a.esfera('folhagem', 0xf3f6f4 if k % 3 else 0xdce8d8, *p[2], t * .16, t * .16, t * .12, 8) if viva else None
        if viva: a.esfera('folhagem', 0xffffff, .046, .009, zt + t * .95, t * .22, t * .22, t * .17, 8)
    with a.grupo('se:arvore-viva'): arvore(True)
    with a.grupo('se:arvore-morta'): arvore(False)
    # Rath Dínen, no ombro
    for k in range(10): x = -.27 - .07 * k; y = (.045 if k % 2 else -.045); zz = float(fz(np.array(x), np.array(y))); a.caixa('cantaria', B, x, y, zz - .01, .032, .024, .026); a.cupula('cantaria', 0xe3dfd3, x, y, zz + .016, .0125, .009, 16, 6, lanterna=False); a.colunata(M, x - .012, y - math.copysign(.0135, y), x + .012, y - math.copysign(.0135, y), zz, .0145, .001, 5)
    rampa(a, [(x, .0, float(fz(np.array(x), np.array(0.))) + .002) for x in np.linspace(-.2, -.95, 24)], .016, 0xcfcabc); a.arvores([(x, y, float(fz(np.array(x), np.array(y))) - .002, a.r(.016, .032)) for x, y in ((a.r(-1.2, -.25), a.r(-.5, .5)) for _ in range(260)) if float(fz(np.array(x), np.array(y))) > .02 and abs(y) > .07], 'pinheiro', (0x3f5a3a, 0x4a6440, 0x35503a)); return a


def edoras(c):
    a = c.atelie(2569); inv = 'inverno' in c.fase; TOPO, PEC, ALT, MURO = .13, .45, .08, .47; perfil = lambda r: ALT * np.where(r <= TOPO, 1, np.where(r >= PEC, 0, .5 * (1 + np.cos(np.pi * (np.clip(r, TOPO, PEC) - TOPO) / (PEC - TOPO))))); fz = lambda X, Y: perfil(np.hypot(X, Y)) + .0045 * fbm(xyz(X * 13, Y * 13, 0), 3, 4) * suave(np.hypot(X, Y), TOPO, TOPO + .05) * suave(np.abs(X), .012, .03); z = lambda x, y: float(fz(np.array(x), np.array(y)))
    NV = 0xeef1f4; rel = (lambda n: misto(NV, 0xd3dade, n)) if inv else (lambda n: misto(0x73833f, 0x9a9250, n)); PED, MAD = 0xa49c8a, 0x6d4d30
    c.fundacao(a, .56, .56, .42, relva=NV if inv else 0x7f8546, rocha=0x8d8878, rug=.02, borda=.03)
    def cor(X, Y, Z, g): b = rel(np.clip(.45 + .8 * fbm(xyz(X * 11, Y * 11, 2), 4), 0, 1)); r = np.hypot(X, Y); f = suave(np.abs(r - .507), .024, .012) * (.4 if inv else .8); return b * (1 - f[..., None]) + lin(0x6b5a3c) * f[..., None]
    a.relevo(lambda X, Y: fz(X, Y) - .012 * suave(np.abs(np.hypot(X, Y) - .507), .022, .008) * suave(np.abs(X) - 9 * (Y < 0), .018, .03), cor, .57, 144, 70, 0, 'relva')
    rochas = [(r * math.cos(q), r * math.sin(q), z(r * math.cos(q), r * math.sin(q)) - .006, a.r(.008, .024)) for q in a.rng.uniform(0, TAU, 90) for r in [a.r(.15, .42)] if abs(math.atan2(math.cos(q), math.sin(q))) > .2]; a.rochas(rochas, 0x8d8878 if not inv else 0xb9bcbc)
    g = math.pi / 2; n = 46; an = np.linspace(g + .05, g + TAU - .05, n)   # muralha de pedra com paliçada
    a.muralha([(MURO * math.cos(q), MURO * math.sin(q)) for q in an], -.003, .017, .01, PED, 'rustica', m=.004, seteiras=False, contraforte=False, talude=1.5)
    a.carimbar('estaca', lambda m: m.torno('madeira', MAD, [(.5, 0), (.45, .8), (0, 1)], 5), [mat4(MURO * math.cos(q), MURO * math.sin(q), .011, q, .0042, .0042, a.r(.014, .019)) for q in np.linspace(g + .05, g + TAU - .05, 640)]); a.carimbar('espinho', lambda m: m.torno('madeira', 0x4a3c2a, [(.5, 0), (0, 1)], 4), [mat4(.488 * math.cos(q), .488 * math.sin(q), -.004, 0) @ np.array([[.002, 0, .012 * math.cos(q), 0], [0, .002, .012 * math.sin(q), 0], [0, 0, .012, 0], [0, 0, 0, 1.]]) for q in np.linspace(g + .07, g + TAU - .07, 420)])
    for q in an[4:-3:7]: x, y = MURO * math.cos(q) * .985, MURO * math.sin(q) * .985; a.caixa('madeira', MAD, x, y, 0, .017, .017, .038, q); a.quatro_aguas('palha' if not inv else 'relva', 0xb7924e if not inv else NV, x, y, .038, .021, .021, .012, q, curva=.1)
    with a.em(0, MURO, 0, math.pi):   # portão
        for sg in (-1, 1): a.caixa('rustica', PED, sg * .026, 0, -.004, .022, .024, .032); a.caixa('madeira', MAD, sg * .026, 0, .028, .019, .021, .022); a.quatro_aguas('palha' if not inv else 'relva', 0xb7924e if not inv else NV, sg * .026, 0, .05, .025, .027, .016, curva=.1); a.caixa('madeira', 0x5a3d24, sg * .011, -.017, 0, .0025, .02, .023, sg * .5, bisel=0)
        a.caixa('madeira', MAD, 0, 0, .026, .032, .012, .006); a.duas_aguas('palha' if not inv else 'relva', 0xb7924e if not inv else NV, 0, 0, .032, .034, .02, .012, parede='madeira', cor_parede=MAD); [a.bandeira(sg * .026, 0, .06, .034, 0x3f6b34) for sg in (-1, 1)]
    # caminho calçado com o canal de água, escada e terraço
    ys = np.linspace(.76, TOPO + .03, 44); rampa(a, [(0, y, max(z(0, y), 0) + .0016) for y in ys], .016, 0xb7ae9b if not inv else 0xc9cccb, 'calcamento'); i = np.arange(43); W = np.array([(x, y, max(z(0, y), 0) + .0022) for x in (-.013, -.0095) for y in ys]); a.add('agua', W, np.c_[i, i + 1, i + 45, i + 44], 0x79b0bc if not inv else 0xc3d9e0); [a.caixa('rustica', PED, x, (ys[k] + ys[k + 1]) / 2, max(z(0, ys[k]), z(0, ys[k + 1]), 0) - .003, .0016, .0148, .0062, bisel=0) for k in range(43) for x in (-.0142, -.0083)]
    zt = ALT + .012; a.torno('rustica', PED, [(.118, ALT - .004), (.113, zt - .001), (.1145, zt)], 48, tampa=False); piso(a, 'relva', NV if inv else 0x73833f, .113, .113, zt, .0004, 48); a.escada(0, .172, ALT + .001, 0, .108, zt, .034, 0xb7ae9b, n=12); [a.caixa('rustica', PED, sg * .023, .112, ALT, .008, .01, .02) for sg in (-1, 1)]
    a.torno('cantaria', PED, [(.007, 0), (.0072, .004), (.0055, .004)], 12, -.026, .098, zt, tampa=False)   # nascente
    # Meduseld
    OU, PF = (0xe3b545, 'metal') if not inv else (0xefe6c9, 'telha'); L, D, H = .150, .052, .026
    with a.em(0, -.012, zt, math.pi / 2):
        a.caixa('rustica', PED, 0, 0, 0, L * 1.08, D * 1.16, .006); a.caixa('madeira', 0x7a5836, 0, 0, .006, L, D, H, bisel=0); lado = np.linspace(-L / 2, L / 2, 11)
        for sg in (-1, 1):
            for x in lado: a.caixa('madeira', 0x4c3420, x, sg * D * .51, .006, .0042, .0042, H, bisel=.0004); a.tubo('madeira', 0x4c3420, [(x, sg * D * .72, .004), (x, sg * D * .53, .006 + H * .9)], .0014, 4)
            for x0, x1 in zip(lado[:-1], lado[1:]): a.caixa('vao', 0x201a14, (x0 + x1) / 2, sg * D * .502, .006 + H * .55, .0055, .001, H * .2, bisel=0); a.caixa('metal', 0xc79b46, (x0 + x1) / 2, sg * D * .505, .006 + H * .34, .009, .001, .0016, bisel=0)
        a.duas_aguas('palha' if not inv else 'relva', OU if inv else 0xe0aa3a, 0, 0, .006 + H, L, D, .043, parede='madeira', cor_parede=0x7a5836, beiral=.3, curva=.16)
        a.caixa('madeira', 0x4c3420, 0, 0, .006 + H + .036, L * .5, D * .24, .012, bisel=0); a.duas_aguas('palha' if not inv else 'relva', OU if inv else 0xe9b645, 0, 0, .006 + H + .048, L * .5, D * .26, .012, parede='madeira', cor_parede=0x7a5836, beiral=.35, curva=.1)   # lanternim da fumaça
        for x in (-L * .56, L * .56):   # cavalos cruzados nas empenas
            for sg in (-1, 1): a.tubo('metal', 0xd9a92e, [(x, -sg * .004, .068), (x, sg * .008, .083), (x, sg * .0145, .087), (x, sg * .018, .083)], .0016, 5, .0009)
        with a.em(L / 2, 0, 0, math.pi / 2):   # alpendre das portas, a norte
            a.caixa('rustica', PED, 0, -.014, 0, .044, .03, .006); [a.torno('madeira', 0xc79b46, [(.0026, 0), (.0021, .002), (.0021, .02), (.003, .023)], 8, x, -.025, .006) for x in (-.017, -.006, .006, .017)]; a.duas_aguas('palha' if not inv else 'relva', OU if inv else 0xe0aa3a, 0, -.013, .029, .032, .044, .02, math.pi / 2, parede='madeira', cor_parede=0x7a5836, beiral=.2); a.caixa('madeira', 0x4a2f1a, 0, -.0005, .006, .015, .002, .019, bisel=0); a.caixa('metal', 0xd9a92e, 0, -.002, .014, .011, .001, .0014, bisel=0)
        [a.bandeira(x, sg * .036, 0, .036, 0x3f6b34) for x in (-.05, .05) for sg in (-1, 1)]
    # casas pelas curvas de nível
    tel = dict(telha=NV, mat_teto='relva') if inv else {}; L_ = [p for r, t in ((.178, .021), (.215, .023), (.255, .024), (.295, .024), (.335, .024), (.375, .023), (.415, .022)) for p in anel_de_casas(a, r, lambda x, y: z(x * 1.03, y * 1.03) - .0005, t, folga=1.72, livre=lambda x, y: not (abs(x) < .034 and y > 0) and a.r() < .82)]; casas(a, L_, 'rohan', (1, 1, 1, 2), prop=(1.2, 1.9), **tel)
    a.arvores([(x, y, z(x, y) - .001, a.r(.016, .03)) for x, y in ((r * math.cos(q), r * math.sin(q)) for q in a.rng.uniform(0, TAU, 60) for r in [a.r(.19, .44)]) if abs(x) > .04 or y < 0], 'folhosa' if not inv else 'morta'); a.arvores([(r * math.cos(q), r * math.sin(q), -.004, a.r(.03, .05)) for q in a.rng.uniform(0, TAU, 34) for r in [a.r(.56, .7)] if abs(r * math.cos(q)) > .09 or math.sin(q) < 0], 'folhosa' if not inv else 'morta')
    # currais e cavalos
    for q in (3.4, 5.6):
        x0, y0 = .62 * math.cos(q), .62 * math.sin(q); zz = float(c.terreno(x0, y0)) * 0; pts = elipse(.045, .034, 15, cx=x0, cy=y0)
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]): a.tubo('madeira', MAD, [(xa, ya, -.004), (xa, ya, .008)], .0009, 4); [a.tubo('madeira', MAD, [(xa, ya, h), (xb, yb, h)], .0006, 3) for h in (.0035, .0065)]
        def cavalo(m): m.esfera('polido', 0x7a5232, 0, 0, .62, .46, .19, .22, 8); m.tubo('polido', 0x7a5232, [(.34, 0, .7), (.6, 0, 1.02), (.66, 0, 1.08), (.9, 0, .92)], .15, 6, .07); m.tubo('polido', 0x3b2a1c, [(-.44, 0, .72), (-.6, 0, .5), (-.6, 0, .25)], .05, 4, .02); [m.tubo('polido', 0x5f3f26, [(x, y, .55), (x + .02, y, .25), (x, y, 0)], .06, 4, .045) for x in (-.3, .32) for y in (-.1, .1)]
        a.carimbar('cavalo', cavalo, [mat4(x0 + a.r(-.028, .028), y0 + a.r(-.02, .02), 0, a.r(0, 6), .0085) for _ in range(9)], [np.array([1., 1., 1.]) * a.r(.55, 1.9) for _ in range(9)])
    def tumulo(x, y):
        a.relevo(lambda X, Y: .0105 * np.sqrt(np.clip(1 - ((X - x) ** 2 + (Y - y) ** 2) / .0125 ** 2, 0, 1)) - .0005, lambda X, Y, Z, k: rel(np.clip(.3 + fbm(xyz(X * 60, Y * 60, 2), 2), 0, 1)), .0125, 20, 7, 0, 'relva', 1, x, y); s = 1 if x < 0 else -1; a.caixa('cantaria', PED, x + s * .0118, y, -.001, .003, .0052, .0062, bisel=0); a.caixa('vao', 0x26241f, x + s * .0134, y, 0, .0005, .003, .0042, bisel=0)
        for _ in range(26): q, r = a.r(0, TAU), a.r(.2, .95) * .0125; zz = .0105 * math.sqrt(1 - (r / .0125) ** 2); a.torno('folhagem', 0xffffff, [(.0006, 0), (0, .0007)], 4, x + r * math.cos(q), y + r * math.sin(q), zz, tampa=False)
    for lado, x, n_ in (('oeste', -.031, 9), ('leste', .031, 8)):
        for k in range(n_):
            with a.grupo(f'{lado}:{k + 1}'): tumulo(x, MURO + .07 + k * .0262)
    return a
