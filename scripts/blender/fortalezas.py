"""Barad-dûr, Minas Ithil/Morgul e Carn Dûm."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, TAU
from comum import *


def espigao(a, x, y, z, r, h, cor, n=6, luz=None, garras=0, mat='rustica'):
    """Agulha de ferro e pedra: fuste facetado, anéis e ponta."""
    a.torno(mat, cor, [(r * 1.25, 0), (r, h * .08), (r * .82, h * .6), (r * 1.06, h * .64), (r * 1.06, h * .68), (r * .62, h * .7), (r * .3, h * .86), (0, h)], n, x, y, z, facetado=True)
    if luz: a.janelas(x - r * .7, y - r * .82, x + r * .7, y - r * .82, z + h * .4, h * .09, r * .8, r * .22, estilo='ogiva', cor=cor, luz=luz)
    for i in range(garras): q = i * TAU / garras + .4; a.tubo('metal', 0x2b2a2e, [(x + math.cos(q) * r * u, y + math.sin(q) * r * u, z + h * v) for u, v in ((.9, .62), (1.7, .68), (1.75, .78), (1.3, .86))], r * .13, 4, r * .01)


def barad_dur(c):
    a = c.atelie(1000); f = c.fase; P, P2, F = 0x5e5c66, 0x47464f, 0x3d3c42; R = 1.02
    c.fundacao(a, R, .84, .62, relva=0x4d4236, rocha=0x5a5250, rug=.09, borda=.14)
    alto = lambda X, Y: np.clip(1.08 - np.hypot(X, Y / .82) / R, 0, 1)
    esp = {'alicerces': .13, 'ruinas': .1}.get(f, .25)
    def fz(X, Y):   # esporão de rocha das Ered Lithui, em degraus
        q = alto(X, Y); d = fbm(xyz(X * 3.4, Y * 3.4, 2), 5, 9, crista=True) - .9; return -.004 + esp * (.55 * suave(q, .1, .28) + .45 * suave(q, .42, .58)) + .05 * d * suave(q, .05, .2) * (1 - suave(q, .62, .7))
    a.relevo(fz, lambda X, Y, Z, g: misto(0x6a605e, 0x474246, np.clip(g * .7 + .25 * fbm(xyz(X * 8, Y * 8, 1), 3), 0, 1)), R, 144, 52)
    for i in range(46):
        q = a.r(0, TAU); r = a.r(.72, 1.12) * R; penhascos(a, [(r * math.cos(q), r * .82 * math.sin(q), -.03, a.r(.05, .16))], 1.5, 0x5a5355, 2)
    integra, obra = f == 'integra', f == 'construcao'
    if f in ('alicerces', 'ruinas'):
        z1 = esp * .55
        if f == 'alicerces':
            for rx, h, k in ((.86, .05, 22), (.6, .06, 16)): recinto(a, rx, rx * .8, z1 * (0 if rx > .8 else 1), h, .05, P, k, (-math.pi / 2,), k // 2, queda=lambda i: a.r(.25, .75), mat='rustica')
            for i in range(9):
                q = i * TAU / 9; a.torno('rustica', P2, [(.075, 0), (.06, .03), (.055, .06 + a.r(0, .05))], 7, .3 * math.cos(q), .26 * math.sin(q), esp, facetado=True)
            for w, h in ((.46, .05), (.36, .1)): a.caixa('rustica', P, 0, .04, esp - .01, w, w * .9, h, afina=.94)
            for x0, y0, x1, y1 in ((-.16, -.12, .16, -.12), (.16, -.12, .16, .2), (.16, .2, -.16, .2), (-.16, .2, -.16, -.12)): a.muralha([(x0, y0), (x1, y1)], esp + .09, .1, .03, P2, 'rustica', queda=lambda i: a.r(.3, .8))
            a.entulho(0, 0, esp * .9, .5, 70, .035, 0x3a383d)
        else:
            for i in range(120): q, r = a.r(0, TAU), abs(a.rng.normal(0, .42)); penhascos(a, [(r * math.cos(q), r * .82 * math.sin(q), float(fz(np.array(r * math.cos(q)), np.array(r * .82 * math.sin(q)))) - .01, a.r(.04, .13))], .8, 0x353338, 1)
            for i in range(11): q = a.r(0, TAU); r = a.r(.25, .8); a.torno('rustica', P, [(.06, 0), (.05, .05), (.045, a.r(.05, .13))], 7, r * math.cos(q), r * .8 * math.sin(q), .03, facetado=True)
            for i in range(9): x, y = a.r(-.7, .7), a.r(-.55, .55); a.tubo('rustica', P2, [(x, y, .1), (x + a.r(-.22, .22), y + a.r(-.22, .22), a.r(.08, .2))], .035, 6, .02)   # fustes tombados
            a.muralha([(-.86, -.1), (-.7, -.42), (-.4, -.6)], 0, .06, .05, P, 'rustica', queda=lambda i: a.r(.3, .7)); a.muralha([(.3, -.62), (.66, -.44), (.84, -.12)], 0, .06, .05, P, 'rustica', queda=lambda i: a.r(.2, .6))
        return a
    # Muralha sobre muralha: três cinturas de ameias pontudas, portão a sul
    kw = dict(mat='rustica', forma='ponta'); luz = 'luz' if integra else None
    recinto(a, .93, .76, -.005, .11, .055, P, 26, (-math.pi / 2,), 13, tr=2.3, th=1.6, teto='cone', telha=P2, altura_teto=3.2, ouro=None, janela='ogiva', luz=luz, **kw)
    a.portal(0, -.77, -.005, .11, .13, .09, 0, P, 'rustica', 0x17161a, 'metal', True, teto='cone', telha=P2, altura_teto=3.6, ouro=None, forma='ponta', janela='ogiva', luz=luz)
    z1 = esp * .55
    recinto(a, .66, .54, z1 - .01, .13, .05, P2, 20, (-math.pi / 2,), 10 if integra else 5, tr=2.4, th=1.9, teto='cone' if integra else 'ameias', telha=P2, altura_teto=3.4, ouro=None, janela='ogiva', luz=luz, **kw)
    a.portal(0, -.55, z1 - .01, .08, .1, .07, 0, P, 'rustica', 0x17161a, 'metal', True, teto='ameias', forma='ponta', ouro=None, luz=luz)
    rampa(a, [(x, y, z) for x, y, z in ((0, -.8, .002), (.12, -.72, .02), (.2, -.66, .06), (.12, -.62, .1), (0, -.56, z1))], .06, 0x4a4648)
    recinto(a, .42, .36, esp - .012, .14, .045, P, 14, (), 7, tr=2.4, th=2.2 if integra else 1.2, teto='cone' if integra else 'ameias', telha=P2, altura_teto=3.6, ouro=None, janela='ogiva', luz=luz, **kw)
    # quartéis e forjas entre as cinturas
    casas(a, [q for r, z in ((.78, .0), (.55, z1)) for q in anel_de_casas(a, r, lambda x, y: float(fz(np.array(x), np.array(y))) - .004, .05, .8, livre=lambda x, y: not (abs(x) < .16 and y < 0), folga=2.1)], 'sombrio')
    # corpo central: prismas facetados que se afinam, com costelas verticais
    H = 1.02 if integra else .5; secs = [(.30, 0), (.27, .16), (.29, .17), (.29, .19), (.225, .2), (.2, .42), (.225, .435), (.225, .455), (.17, .47), (.15, .72), (.175, .735), (.175, .755), (.125, .77), (.11, 1.)]
    pf = [(r, z * 1.02) for r, z in secs if z * 1.02 <= H + 1e-6]; pf += [(pf[-1][0] * .97, H)] if pf[-1][1] < H else []
    a.torno('rustica', P, pf, 8, 0, .04, esp - .03, facetado=True, a0=math.pi / 8)
    for i in range(16):
        q = i * TAU / 16 + math.pi / 16
        for (r0, z0), (r1, zz) in (((.29, .0), (.27, .17)), ((.225, .2), (.2, .43)), ((.17, .48), (.15, .73)), ((.125, .79), (.11, 1.0))):
            if z0 > H: continue
            zz = min(zz, H); a.tubo('rustica', P2, [(r * math.cos(q), .04 + r * math.sin(q), esp - .03 + z) for r, z in ((r0 * .99, z0), (r1 * 1.02, zz - .03), (r1 * 1.1, zz), (r1 * 1.12, zz + .055))], .013, 4, .002)
    for z, r in ((.07, .277), (.23, .214), (.31, .205), (.39, .197), (.54, .161), (.64, .154), (.83, .118), (.92, .113)):
        if z < H - .1:
            for i in range(8): q = i * TAU / 8 + math.pi / 4 * 0; x, y = r * math.cos(q), .04 + r * math.sin(q); t = r * .3; a.janelas(x + math.sin(q) * t * -1, y + math.cos(q) * t, x + math.sin(q) * t, y - math.cos(q) * t, esp - .03 + z, .06, r * .2, .012, estilo='ogiva', cor=P2, luz=luz) if False else a.janelas(x - math.sin(q) * -t, y - math.cos(q) * t, x - math.sin(q) * t, y + math.cos(q) * t, esp - .03 + z, .055, r * .19, .011, estilo='ogiva', cor=P2, luz=luz)
    # torreões colados ao corpo e arcobotantes
    for i in range(8):
        q = i * TAU / 8 + math.pi / 8; h = (.44 + .16 * (i % 2)) if integra else .3 + .1 * (i % 3); x, y = .3 * math.cos(q), .04 + .29 * math.sin(q); espigao(a, x, y, esp - .03, .042, h, P2 if i % 2 else P, 6, luz, 3 if integra else 0)
        a.tubo('rustica', P, [(.42 * math.cos(q), .04 + .37 * math.sin(q), esp + .06), (.36 * math.cos(q), .04 + .33 * math.sin(q), esp + .2), (.24 * math.cos(q), .04 + .23 * math.sin(q), esp + .3)], .016, 5, .012)
    if integra:
        for i in range(4): q = i * TAU / 4 + math.pi / 4; espigao(a, .185 * math.cos(q), .04 + .185 * math.sin(q), esp + .47, .026, .38, P, 6, None, 3)
        zt = esp - .03 + H   # coroa de chifres e o Olho entre eles
        a.torno('rustica', P2, [(.11, 0), (.155, .05), (.155, .075), (.12, .08)], 8, 0, .04, zt, facetado=True, a0=math.pi / 8)
        for i in range(8): q = i * TAU / 8; a.tubo('metal', F, [(r * math.cos(q), .04 + r * math.sin(q), zt + z) for r, z in ((.14, .05), (.19, .12), (.18, .2), (.14, .27))], .012, 4, .001)
        for sg in (-1, 1): a.tubo('rustica', P, [(sg * x, .04, zt + z) for x, z in ((.075, .05), (.125, .14), (.13, .25), (.095, .36), (.055, .43))], .036, 6, .002)
        a.torno('luz', (1, .5, .12), [(0, -.075), (.028, -.045), (.042, 0), (.028, .045), (0, .075)], 14, 0, .04, zt + .23, liso=True, tampa=False, sy=.6); a.torno('vao', 0x080606, [(0, -.055), (.009, 0), (0, .055)], 8, 0, .04 - .024, zt + .23, tampa=False, sy=.5)
        for i in range(26): q = i * TAU / 26; a.chama(.86 * math.cos(q), .69 * math.sin(q), .002, .022) if i % 2 else None
    else:   # obra: andaimes, guindastes e blocos no canteiro
        for i in range(8):
            q = i * TAU / 8; r = .27; x, y = r * math.cos(q), .04 + r * math.sin(q); a.tubo('madeira', 0x5d4630, [(x, y, esp), (x, y, esp + H * 1.06)], .005, 4)
            for z in np.arange(.12, H, .11): q2 = q + TAU / 8; a.tubo('madeira', 0x5d4630, [(x, y, esp + z), (r * math.cos(q2), .04 + r * math.sin(q2), esp + z)], .004, 4)
        for x, y, z in ((-.12, -.02, esp + H), (.5, -.3, z1), (-.58, .22, z1)): a.tubo('madeira', 0x5d4630, [(x, y, z - .04), (x, y, z + .17)], .008, 5); a.tubo('madeira', 0x5d4630, [(x - .05, y, z + .12), (x + .16, y - .05, z + .21)], .006, 4); a.tubo('madeira', 0x2b241c, [(x + .16, y - .05, z + .21), (x + .16, y - .05, z + .07)], .0016, 3); a.caixa('rustica', P, x + .16, y - .05, z + .04, .03, .03, .03)
        for i in range(60): q = a.r(0, TAU); r = a.r(.46, .88); x, y = r * math.cos(q), r * .8 * math.sin(q); a.caixa('rustica', P, x, y, float(fz(np.array(x), np.array(y))), .025, .018, .015, a.r(0, 3))
    return a


def minas_ithil(c):
    a = c.atelie(2002); f = c.fase; morgul, ruina = f == 'morgul', f == 'ruinas'; B = 0x93a596 if morgul else 0xa8a193 if ruina else 0xe9e6dc; P = 0x7a8d80 if morgul else 0x98917f if ruina else 0xd6d2c6; T = 0x42564e if morgul else 0x60788a; luz = 'luzmorgul' if morgul else None
    c.fundacao(a, .56, .47, .42, relva=0x565f44 if morgul else RELVA, rocha=0x5d605c if morgul else ROCHA, rug=.05, borda=.1)
    N = [(.53, .44, 0.), (.385, .315, .085), (.24, .2, .175)]; cx = .05
    def fz(X, Y): q = np.hypot(X / .56, Y / .47); d = fbm(xyz(X * 6, Y * 6, 2), 4, 4, crista=True) - .9; return -.006 + .02 * d * suave(q, 1.02, .85)
    a.relevo(fz, lambda X, Y, Z, g: misto(0x646a4c if not morgul else 0x4a5344, 0x7d7768 if not morgul else 0x5a605a, np.clip(.5 + .5 * fbm(xyz(X * 9, Y * 9, 1), 3), 0, 1)), .55, 96, 22, sy=.85)
    q = lambda lo: (lambda i: a.r(lo, 1.1)) if ruina else None
    kt = dict(teto='cone' if not ruina else 'nada', telha=T, janela='ogiva', luz=luz, altura_teto=2.8, ouro=0xcfd8dc if not morgul else None)
    W = math.pi   # portões voltados a oeste, para o vale e a ponte
    for i, (rx, ry, z) in enumerate(N):
        if i: patamar(a, cx * i, 0, rx, ry, N[i - 1][2] - .01, z, P, 'cantaria' if not morgul else 'rustica', 0xb9b3a3 if not morgul else 0x6d776e)
        recinto(a, rx * .985, ry * .985, z, .062 - .006 * i, .024, B, 22 - 5 * i, (W,), 11 - 3 * i, cx=cx * i, tr=2.1, th=1.7, queda=q(.2), forma='ponta' if morgul else 'reta', **kt)
        if not ruina: a.portal(cx * i - rx * .985, 0, z, .04, .05, .034, -math.pi / 2, B, folhas=0x3d4a45 if morgul else 0x6a5236, ogiva=True, teto='cone', telha=T, luz=luz, altura_teto=2.8, ouro=kt['ouro'])
        if i: a.escada(cx * i - rx - .13, .0, N[i - 1][2], cx * i - rx + .004, 0, z, .05, P)
    lista = [p for (rx, ry, z), i in zip(N, range(3)) for k in range(2 if i < 2 else 1) for p in anel_de_casas(a, rx * (.9 - .15 * k), z, .032, ry / rx, cx * i, livre=lambda x, y, i=i: not (x < 0 and abs(y) < .045) and (i == 2 or math.hypot((x - cx * (i + 1)) / N[i + 1][0], y / N[i + 1][1]) > 1.09))]
    if ruina:
        for x, y, z, g, t in lista: a.casa_ruina(x, y, z, t * 1.3, t, t * .8, g, 0xa39b88)
    else: casas(a, lista, 'cinza' if not morgul else 'sombrio', luz=luz if morgul else None, **(dict(parede=0x74857a, telha=0x33443e, moldura=0x93a596) if morgul else dict(telha=T)))
    # Torre da Lua
    x, z = cx * 2 + .03, .175; H = .37
    if ruina:
        a.torno('cantaria', P, [(.09, 0), (.075, .03), (.068, .16), (.066, .2)], 12, x, 0, z, facetado=True, tampa=False)
        for i in range(12): q0 = i * TAU / 12 + .26; a.caixa('cantaria', P, x + .064 * math.cos(q0), .064 * math.sin(q0), z + .19, .012, .03, a.r(.01, .12), q0, bisel=0)
        a.entulho(x, 0, z, .16, 60, .022, 0xa39b88); a.entulho(0, 0, .0, .45, 90, .016, 0x9a9282)
        a.arvores([(a.r(-.45, .45), a.r(-.36, .36), 0, a.r(.03, .05)) for _ in range(16)], 'morta')
        return a
    a.torre_quadrada(x + .02, 0, z, .19, .1, 0, P, teto='ameias', telha=T, janela='ogiva', luz=luz, andar=.045)
    for sx in (-1, 1):
        for sy in (-1, 1): a.torre(x + .02 + sx * .095, sy * .095, z, .024, .2, B, teto='cone', telha=T, janela='ogiva', luz=luz, altura_teto=3, ouro=kt['ouro'])
    a.torno('cantaria', B, [(.074, 0), (.066, .03), (.058, H * .3), (.064, H * .31), (.064, H * .33), (.052, H * .35), (.045, H * .78), (.066, H * .86), (.07, H * .88), (.07, H * .93)], 16, x + .02, 0, z + .09, facetado=False)
    for i in range(8): g = i * TAU / 8; a.tubo('cantaria', P, [(x + .02 + r * math.cos(g), r * math.sin(g), z + .09 + h) for r, h in ((.082, 0), (.066, H * .12), (.06, H * .33), (.05, H * .75), (.072, H * .88), (.075, H * .99))], .006, 4, .003)
    for f_ in range(9):
        r = .06 - .0015 * f_
        for i in range(8): g = (i + .5) * TAU / 8 ; X, Y = x + .02 + r * math.cos(g), r * math.sin(g); a.janelas(X + math.sin(g) * .006, Y - math.cos(g) * .006, X - math.sin(g) * .006, Y + math.cos(g) * .006, z + .1 + H * (.05 + .08 * f_), .017, .012, .0062, estilo='ogiva', cor=B, luz=luz)
    zt = z + .09 + H * .93
    a.parede_arcos  # galeria do alto
    for i in range(12): g = i * TAU / 12; a.cilindro('cantaria', B, x + .02 + .06 * math.cos(g), .06 * math.sin(g), zt, .0045, .045, 6)
    if morgul:
        a.torno('luzmorgul', (.5, .9, .65), [(.043, 0), (.043, .044)], 14, x + .02, 0, zt, tampa=False); a.torno('rustica', P, [(.072, 0), (.075, .012), (.06, .016)], 16, x + .02, 0, zt + .045)
        for i in range(12): g = i * TAU / 12; a.tubo('rustica', 0x51635a, [(x + .02 + r * math.cos(g), r * math.sin(g), zt + h) for r, h in ((.068, .05), (.082, .075), (.066, .12))], .0055, 4, .0005)
        for i in range(12):   # flores pálidas nos prados do Morgulduin
            for _ in range(12): X, Y = -.62 + a.r(-.16, .1), a.r(-.34, .34); a.caixa('luzmorgul', (.75, .95, .8), X, Y, float(c.terreno(X, Y)) * .0 + .003, .004, .004, .003, a.r(0, 3), bisel=0) if abs(Y) > .06 and False else None
    else:
        a.torno('cantaria', B, [(.072, 0), (.075, .012), (.062, .016)], 16, x + .02, 0, zt + .045); a.coruchéu('telha', 0x9fb4bf, x + .02, 0, zt + .06, .062, .15, 16, ouro=0xe6edf0); a.torno('luzfria', (.8, .9, 1), [(0, -.02), (.02, 0), (0, .02)], 10, x + .02, 0, zt + .022, liso=True)
    # ponte sobre o Morgulduin, a oeste
    a.ponte(-.80, 0, -.52, 0, .004, .055, 4, .07, B, guarda=True, ogiva=True)
    for sg in (-1, 1): a.torre(-.80, sg * .04, -.05, .014, .1, B, teto='cone', telha=T, luz=luz, janela='ogiva', ouro=kt['ouro'])
    if morgul:
        for i in range(7):
            for sg in (-1, 1): a.chama(-.78 + i * .042, sg * .026, .012, .012, 'luzmorgul')
    a.arvores([(r * math.cos(g), r * .85 * math.sin(g), 0, a.r(.03, .05)) for g in a.rng.uniform(0, TAU, 40) for r in [a.r(.47, .5)]] if not morgul else [(-.6 + a.r(-.1, .1), sg * a.r(.1, .32), -.004, a.r(.035, .055)) for sg in (-1, 1) for _ in range(9)], 'folhosa' if not morgul else 'morta')
    return a


def carn_dum(c):
    a = c.atelie(27); ruina = c.fase == 'ruina'; P, P2, T = 0x85858d, 0x6a6a73, 0x4c505b
    c.fundacao(a, .5, .42, .5, relva=0x74775a, rocha=0x7d797a, rug=.08, borda=.18)
    def fz(X, Y):
        d = fbm(xyz(X * 5, Y * 5, 2), 5, 14, crista=True) - .9; g = suave(1.05 - np.hypot(X / .52, (Y - .02) / .44), 0, .3); fundo = suave(Y, .1, .42)
        return -.005 + .12 * suave(Y - .25 * np.abs(X), -.12, .05) * g + (.34 * fundo * suave(np.abs(X + .05 * np.sin(Y * 20)), .62, .1) + .07 * d) * g * suave(Y, -.05, .3) + .035 * d * g * suave(np.hypot(X, Y - .05), .2, .34)
    a.relevo(fz, lambda X, Y, Z, g: misto(misto(0x82807a, 0x625f62, np.clip(g * .55, 0, 1)), 0xdfe3e6, suave(Z + .05 * fbm(xyz(X * 9, Y * 9, 3), 3), .3, .4)), .52, 144, 48, sy=.86)
    for i in range(34): g = a.r(.25, 2.9); r = a.r(.3, .5); x, y = r * math.cos(g), r * .8 * math.sin(g); penhascos(a, [(x, y, float(fz(np.array(x), np.array(y))) - .02, a.r(.05, .13))], 1.7, 0x7a7679, 2)
    q = (lambda i: a.r(.15, 1.05)) if ruina else None; kt = dict(teto='cone' if not ruina else 'nada', telha=T, janela='ogiva', luz=None if ruina else 'luz', altura_teto=3.2, ouro=None); S = -math.pi / 2; kw = dict(mat='rustica', forma='ponta')
    lo = [(.44 * math.cos(g), .36 * math.sin(g)) for g in np.linspace(math.pi * 1.02, math.pi * 1.985, 13)]
    a.muralha(lo[:7], -.004, .075, .03, P, queda=q, **kw); a.muralha(lo[6:], -.004, .075, .03, P, queda=q, **kw)
    for i in (0, 2, 4, 8, 10, 12): a.torre(*lo[i], -.01, .032, .13 * (a.r(.4, .9) if ruina else 1), P2, 'rustica', **kt)
    if not ruina: a.portal(0, -.362, -.004, .055, .07, .05, 0, P, 'rustica', 0x232126, 'metal', True, teto='cone', telha=T, altura_teto=3.4, ouro=None, luz='luz', janela='ogiva')
    up = [(.27 * math.cos(g), .02 + .13 * math.sin(g)) for g in np.linspace(math.pi, TAU, 9)]
    a.muralha([(x, y) for x, y in up], .07, .1, .028, P2, queda=q, **kw)
    for i in (0, 2, 4, 6, 8): a.torre(*up[i], .05, .027, .17 * (a.r(.4, .85) if ruina else 1), P, 'rustica', **kt)
    zig = [(0, -.36, .001), (.17, -.3, .006), (.23, -.26, .014), (.1, -.22, .03), (-.14, -.19, .055), (-.2, -.165, .07), (-.08, -.135, .095), (.0, -.11, .118)]; rampa(a, np.array([np.interp(np.linspace(0, 7, 36), range(8), [p[k] for p in zig]) for k in range(3)]).T, .034, 0x77736c, 'calcamento', .012)
    casas_l = [p for r in (.8, .62) for p in anel_de_casas(a, .44 * r, -.003, .034, .82, a0=math.pi * 1.06, a1=math.pi * 1.94, livre=lambda x, y: abs(x) > .05 and y < -.18)]
    if ruina:
        for x, y, z, g, t in casas_l: a.casa_ruina(x, y, z, t * 1.3, t, t * .7, g, 0x6d6a6a)
        a.torno('rustica', P, [(.13, 0), (.105, .04), (.1, .17), (.09, .2)], 8, 0, .13, .1, facetado=True); a.entulho(0, .05, .11, .22, 80, .025, 0x5f5c5e); a.entulho(0, -.25, 0, .3, 60, .016, 0x6d6a6a)
        for x, h in ((-.12, .16), (.12, .1), (.19, .19)): a.torno('rustica', P2, [(.035, 0), (.03, h * .8), (.022, h)], 7, x, .12, .1, facetado=True, tampa=False)
        return a
    casas(a, casas_l, 'sombrio')
    # paço do Rei-bruxo, encravado na montanha
    a.torre_quadrada(0, .13, .1, .26, .2, 0, P, 'rustica', teto='ameias', janela='ogiva', luz='luz', andar=.055, forma='ponta', d=.18, moldura=0x6d6d75)
    a.portal(0, .035, .11, .045, .06, .03, 0, P2, 'rustica', 0x232126, 'metal', True, teto='cone', telha=T, altura_teto=3, ouro=None)
    for x, y, r, h in ((-.13, .06, .036, .34), (.13, .06, .036, .34), (-.1, .2, .04, .42), (.1, .2, .04, .42)): a.torre(x, y, .1, r, h, P2, 'rustica', teto='cone', telha=T, altura_teto=3.4, janela='ogiva', luz='luz', ouro=None, lados=8)
    a.torre(0, .16, .28, .062, .4, P, 'rustica', teto='cone', telha=T, altura_teto=2.6, janela='ogiva', luz='luz', ouro=None, lados=8, forma='ponta')
    for i in range(8): g = i * TAU / 8 + .39; a.tubo('metal', 0x2b2a2e, [(r * math.cos(g), .16 + r * math.sin(g), .28 + z) for r, z in ((.064, .33), (.095, .38), (.09, .46), (.07, .5))], .007, 4, .0005)
    for i in range(10): g = math.pi * (1.05 + .1 * i); a.bandeira(.44 * math.cos(g), .36 * math.sin(g), .07, .07, 0x5a1f24) if i % 2 else None
    return a
