"""Annúminas, Fornost, Ost-in-Edhil, Osgiliath, Tirion, Valmar, Mithlond, Calmindon e a Grande Armada."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, mat4, TAU
from comum import *

S = -math.pi / 2


def salao(a, x, y, z, w, d, h, ang, cor, telha, mat_teto='telha', estilo='arco', portico=0, curva=.15, luz=None, alt=.55, moldura=0xe9e0cb, contra=True, teto='duas', andar=None):
    """Salão nobre: soco, contrafortes, janelas altas, cornija, telhado e pórtico de colunas em −Y."""
    with a.em(x, y, z, ang):
        a.caixa('cantaria', np.clip(lin(cor) * .85, 0, 1), 0, 0, -.004 * a.escala, w * 1.06, d * 1.08, h * .1 + .004 * a.escala); a.caixa('cantaria', cor, 0, 0, 0, w, d, h); a.caixa('cantaria', moldura, 0, 0, h * .93, w * 1.045, d * 1.06, h * .07)
        an = andar or h * .8; a.fachadas(0, 0, h * .12, w, d, h * .8, 0, an, an * .42, an * .15, estilo=estilo, cor=moldura if isinstance(moldura, int) else 0xe9e0cb, luz=luz)
        if contra:
            n = max(2, int(w / (h * .5)))
            for i in range(n + 1):
                for sg in (-1, 1): a.caixa('cantaria', moldura, -w / 2 + w * i / n, sg * d * .515, 0, h * .07, h * .1, h * .92, afina=.85)
        if teto == 'duas': a.duas_aguas(mat_teto, telha, 0, 0, h, w, d, d * alt, parede='cantaria', cor_parede=cor, curva=curva)
        else: a.quatro_aguas(mat_teto, telha, 0, 0, h, w, d, d * alt, curva=curva, beiral=.08)
        if portico:
            pw = w * .42; a.caixa('cantaria', cor, 0, -d * .5 - portico * .5, 0, pw * 1.12, portico * 1.1, h * .07, bisel=0); a.colunata(moldura, -pw / 2, -d / 2 - portico * .85, pw / 2, -d / 2 - portico * .85, h * .07, h * .68, h * .045, 6); a.caixa('cantaria', moldura, 0, -d / 2 - portico * .5, h * .75, pw * 1.12, portico * 1.1, h * .07)
            a.duas_aguas(mat_teto, telha, 0, -d / 2 - portico * .45, h * .82, portico * 1.2, pw * 1.1, h * .3, math.pi / 2, parede='cantaria', cor_parede=cor); a.caixa('madeira', 0x5b4129, 0, -d * .503, h * .07, w * .09, d * .01, h * .5, bisel=0)


def rotunda(a, x, y, z, r, h, cor, telha, mat_teto='metal', colunas=16, estilo='arco', moldura=0xf0e8d4, tambor=True, luz=None):
    """Templo circular: degraus, peristilo, tambor com janelas e cúpula."""
    for i in range(3): a.torno('cantaria', moldura, [(r * (1.22 - .05 * i), h * .035 * i), (r * (1.22 - .05 * i), h * .035 * (i + 1))], 32, x, y, z)
    z0 = z + h * .1; a.cilindro('cantaria', cor, x, y, z0, r * .78, h * .62, 32)
    for i in range(colunas): q = i * TAU / colunas; a.colunata(moldura, x + r * math.cos(q), y + r * math.sin(q), 0, 0, z0, h * .58, h * .035, 1) if False else a.torno('cantaria', moldura, [(h * .05, 0), (h * .042, h * .03), (h * .034, h * .52), (h * .055, h * .58)], 8, x + r * math.cos(q), y + r * math.sin(q), z0, tampa=False)
    a.torno('cantaria', moldura, [(r * .78, h * .575), (r * 1.08, h * .58), (r * 1.1, h * .66), (r * 1.04, h * .68), (r * .74, h * .7)], 40, x, y, z0, tampa=False)
    for i in range(colunas // 2): q = (i + .5) * TAU * 2 / colunas; t = r * .1; a.janelas(x + .785 * r * math.cos(q) + t * math.sin(q), y + .785 * r * math.sin(q) - t * math.cos(q), x + .785 * r * math.cos(q) - t * math.sin(q), y + .785 * r * math.sin(q) + t * math.cos(q), z0 + h * .1, h * .32, t * 2, h * .09, estilo=estilo, cor=0xe9e0cb, luz=luz)
    z1 = z0 + h * .68
    if tambor:
        a.cilindro('cantaria', cor, x, y, z1, r * .7, h * .24, 32); a.torno('cantaria', moldura, [(r * .7, 0), (r * .76, h * .02), (r * .76, h * .05)], 32, x, y, z1 + h * .22)
        for i in range(colunas): q = (i + .5) * TAU / colunas; t = r * .05; a.janelas(x + .705 * r * math.cos(q) + t * math.sin(q), y + .705 * r * math.sin(q) - t * math.cos(q), x + .705 * r * math.cos(q) - t * math.sin(q), y + .705 * r * math.sin(q) + t * math.cos(q), z1 + h * .05, h * .13, t * 2, h * .045, estilo=estilo, cor=0xe9e0cb, luz=luz)
        z1 += h * .27
    a.cupula(mat_teto, telha, x, y, z1, r * .74, r * .7, 32, 12)


def fonte(a, x, y, z, r, cor=0xe9e0cb):
    a.torno('cantaria', cor, [(r, 0), (r * 1.03, r * .16), (r * .9, r * .16), (r * .88, r * .08)], 20, x, y, z, tampa=False); a.torno('agua', 0x5f97a3, [(r * .9, r * .11), (0, r * .115)], 20, x, y, z, tampa=False)
    a.torno('cantaria', cor, [(r * .12, 0), (r * .08, r * .4), (r * .36, r * .5), (r * .38, r * .55)], 12, x, y, z); a.torno('cantaria', cor, [(r * .05, 0), (r * .04, r * .25), (r * .16, r * .32)], 10, x, y, z + r * .55)


def lampiao(a, x, y, z, h, mat='luz'):
    a.tubo('metal', 0x3b3a38, [(x, y, z), (x, y, z + h)], h * .03, 4); a.torno(mat, (1, .8, .5), [(0, 0), (h * .07, h * .06), (0, h * .16)], 6, x, y, z + h, tampa=False)


def dock(a, x, y, w, L, z, cor, ang=0., mat='cantaria', fundo=-.03):
    """Molhe em −Y→+Y com cabeços e degraus."""
    with a.em(x, y, 0, ang):
        a.caixa(mat, cor, 0, L / 2, fundo, w, L, z - fundo, bisel=w * .02); a.caixa('calcamento', np.clip(lin(cor) * .92, 0, 1), 0, L / 2, z, w * .9, L * .98, w * .012, bisel=0)
        for i in range(int(L / (w * .8)) + 1):
            for sg in (-1, 1): a.torno('madeira', 0x4c3a28, [(w * .035, 0), (w * .03, w * .1), (w * .045, w * .12), (w * .04, w * .15)], 6, sg * w * .43, (i + .5) * w * .8 if (i + .5) * w * .8 < L else L * .97, z)


def ruina_de_salao(a, x, y, z, w, d, h, ang, cor):
    a.casa_ruina(x, y, z, w, d, h, ang, cor)
    with a.em(x, y, z, ang):
        for i in range(5):
            for sg in (-1, 1):
                if a.r() < .75: a.torno('cantaria', cor, [(h * .07, 0), (h * .055, h * .05), (h * .05, h * a.r(.2, .95))], 8, -w * .4 + w * .2 * i, sg * d * .22, 0)


# ------------------------------------------------------------------ Arnor
def annuminas(c):
    a = c.atelie(609); ruina = c.fase != 'ativo'; P, M, T = (0xb3ab98, 0xbfb7a5, 0x586872) if ruina else (0xd9d2c0, 0xece5d3, 0x4c6474)
    c.fundacao(a, .57, .43, .34, relva=0x66763f, rug=.03, borda=.07); piso(a, 'relva' if ruina else 'calcamento', 0x6f7748 if ruina else 0xa79f8c, .53, .39, .001)
    q = (lambda i: a.r(.05, 1.1)) if ruina else None; g = .42   # portão do cais, a nordeste
    recinto(a, .51, .37, 0, .06, .024, P, 24, (g, math.pi + .5), 12, tr=2., th=1.6, queda=q, teto='cone', telha=T)
    if not ruina:
        a.portal(.51 * math.cos(g), .37 * math.sin(g), 0, .05, .06, .035, math.pi / 2 + g - .1, M, teto='cone', telha=T, ouro=0xd9b35a); a.portal(.51 * math.cos(math.pi + .5), .37 * math.sin(math.pi + .5), 0, .045, .055, .035, math.pi / 2 + math.pi + .6, M, teto='cone', telha=T)
    # cais e barcos do Nenuial: nó próprio, na altura da margem, sem esticar com o relevo
    an = np.linspace(-.6, 1.6, 45); ra = np.linspace(.6, 1.35, 60); A, R = np.meshgrid(an, ra); Tz = c.terreno(R * np.cos(A), R * np.sin(A)); lago = Tz < Tz.min() + .004; custo = np.where(lago, R + .25 * np.abs(A - g), 9.); k = np.unravel_index(custo.argmin(), custo.shape); an, ra = A[k], R[k] - .02; zl = float(Tz.min())
    with a.grupo('Pontos no relevo'): pass
    M4 = mat4((ra + .05) * math.cos(an), (ra + .05) * math.sin(an), zl + .014, an)
    with a.grupo('Cais do Nenuial', 'Pontos no relevo', M4):
        a.caixa('cantaria', P, 0, 0, -.03, .1, .34, .046); a.caixa('calcamento', 0xb5ac97, 0, 0, .016, .094, .334, .0015, bisel=0)
        for y in (-.13, .0, .13): dock(a, .045, y, .034, .17, .012, P, -math.pi / 2, fundo=-.04)
        if not ruina:
            salao(a, -.02, .06, .017, .09, .04, .03, math.pi / 2, M, T, contra=False, alt=.6); a.torre(-.02, -.12, .016, .016, .09, M, teto='cone', telha=T); a.navio(.14, -.065, 0, 0, .11, 'numenor', 0xf0ead8); a.navio(.13, .065, 0, .1, .11, 'numenor', velas=False); a.navio(.33, .02, 0, .5, .11, 'numenor', 0xf0ead8)
    if ruina:
        for r, t in ((.86, .042), (.68, .045), (.5, .045)):
            for x, y, z, ang, s in anel_de_casas(a, .51 * r, 0, t, .73, folga=1.8): a.casa_ruina(x, y, z, s * 1.4, s, s * .85, ang, 0xb0a894) if a.r() < .75 else None
        ruina_de_salao(a, .1, -.02, .012, .2, .11, .07, .2, 0xbab29f)
        a.torno('cantaria', M, [(.075, 0), (.066, .02), (.062, .1)], 8, -.12, .05, 0, facetado=True, tampa=False); a.torno('cantaria', 0x6d6759, [(.05, .1), (.05, .01), (0, .008)], 8, -.12, .05, 0, facetado=True, tampa=False)
        for i in range(8): k = i * TAU / 8 + .39; a.caixa('cantaria', M, -.12 + .057 * math.cos(k), .05 + .057 * math.sin(k), .09, .012, .04, a.r(.01, .12), k)
        a.entulho(-.12, .05, 0, .13, 60, .018, 0xb0a894); a.entulho(0, 0, 0, .42, 70, .012, 0xa49c89); a.arvores([(a.r(-.44, .44), a.r(-.3, .3), 0, a.r(.035, .07)) for _ in range(46)], 'folhosa')
        return a
    casas(a, [p for r, t in ((.87, .036), (.70, .037), (.55, .036)) for p in anel_de_casas(a, .51 * r, 0, t, .73, livre=lambda x, y: math.hypot(x + .12, y - .05) > .13 and math.hypot(x - .12, y + .03) > .13)], 'norte', telha=T, parede=0xd5ccb6)
    # paço de Elendil, torre de Amon Sûl… e a torre da palantír
    patamar(a, -.12, .05, .105, .1, 0, .018, M, n=40, contra=0); a.torre(-.12, .05, .018, .066, .28, M, teto='cone', telha=T, lados=8, altura_teto=2.4, cor_det=0xf3eddc, andares=5)
    for i in range(4): k = i * TAU / 4 + .785; a.torre(-.12 + .075 * math.cos(k), .05 + .075 * math.sin(k), .012, .018, .17, P, teto='cone', telha=T, altura_teto=3)
    patamar(a, .12, -.03, .12, .1, 0, .014, M, n=40, contra=0); salao(a, .12, -.03, .014, .17, .09, .07, .15, 0xe4dcc8, T, portico=.03); rotunda(a, .11, .105, .0, .045, .075, 0xe4dcc8, 0x6f8d92, 'telha', 12)
    fonte(a, .0, -.06, .002, .022); a.arvores([(a.r(-.3, .3), a.r(-.2, .24), 0, a.r(.03, .05)) for _ in range(26)] + [(.6 * math.cos(k), .46 * math.sin(k), -.004, a.r(.035, .06)) for k in a.rng.uniform(1.2, 5.9, 40)], 'folhosa')
    for k in range(8): b = TAU * k / 8; a.bandeira(.51 * math.cos(b), .37 * math.sin(b), .055, .06, 0x2f4f7d) if k % 2 else None
    return a


def fornost(c):
    a = c.atelie(784); ruina = c.fase != 'ativo'; P, M, T = (0x9d978a, 0xaaa496, 0x4c545a) if ruina else (0xb9b2a2, 0xcfc8b8, 0x505a63)
    c.fundacao(a, .56, .43, .36, relva=0x717a45, rocha=0x7f796d, rug=.05, borda=.1)
    def fz(X, Y): q = np.hypot(X / .56, Y / .43); d = fbm(xyz(X * 7, Y * 7, 2), 4, 9, crista=True) - .9; return .001 + .07 * suave(q, .58, .46) + .012 * d * suave(q, .46, .55) * suave(q, .66, .55)
    a.relevo(fz, lambda X, Y, Z, g: misto(misto(0x7a7a4c, 0x9a917c, np.clip(.45 + .5 * fbm(xyz(X * 10, Y * 10, 1), 3), 0, 1)), 0x857e72, suave(g, .3, .8)), .54, 112, 40, sy=.77)
    q = (lambda i: a.r(.05, 1.05)) if ruina else None; kw = dict(mat='rustica'); kt = dict(teto='cone' if not ruina else 'nada', telha=T, janela='reta')
    recinto(a, .51, .37, 0, .07, .03, P, 22, (S,), 11, tr=2., th=1.55, queda=q, **kw, **kt); recinto(a, .25, .19, .068, .07, .026, M, 14, (S,), 7, tr=2.1, th=1.7, queda=q, **kw, **kt)
    if ruina:
        for r in (.86, .72): [a.casa_ruina(x, y, z, s * 1.4, s, s * .8, g, 0x9a9384) for x, y, z, g, s in anel_de_casas(a, .51 * r, .001, .042, .73, folga=1.7) if a.r() < .75]
        ruina_de_salao(a, 0, .06, .07, .19, .13, .1, 0, 0xa8a193); a.torno('rustica', M, [(.04, 0), (.034, .08), (.03, .11)], 10, -.13, .09, .07, tampa=False); a.torno('rustica', M, [(.04, 0), (.036, .05)], 10, .13, .09, .07)
        a.entulho(0, .05, .07, .18, 60, .02, 0x9a9384); a.entulho(0, -.28, .001, .22, 40, .014, 0x9a9384); a.arvores([(x, y, 0, a.r(.03, .06)) for x, y in ((a.r(-.46, .46), a.r(-.34, .3)) for _ in range(30)) if math.hypot(x / .3, y / .23) > 1], 'morta'); return a
    a.portal(0, -.372, 0, .055, .065, .045, 0, M, 'rustica', teto='cone', telha=T, janela='reta'); a.portal(0, -.192, .066, .045, .055, .035, 0, M, 'rustica', teto='cone', telha=T, janela='reta')
    rampa(a, [(0, -.38, .002), (0, -.33, .003), (.07, -.29, .012), (.1, -.262, .028), (.05, -.235, .05), (0, -.2, .069)], .035, 0xa79e8a, 'calcamento', .01)
    casas(a, [p for r, t in ((.88, .036), (.74, .038), (.62, .034)) for p in anel_de_casas(a, .51 * r, .001, t, .74, livre=lambda x, y: not (abs(x) < .13 and y < -.17) and math.hypot(x / .29, y / .225) > 1)], 'norte')
    casas(a, anel_de_casas(a, .205, .07, .028, .74, a0=-.9, a1=4.0, livre=lambda x, y: y < .02), 'norte')
    # paço dos reis de Arthedain
    salao(a, 0, .06, .07, .19, .1, .1, 0, 0xc9c1b0, T, estilo='arco', portico=.025, alt=.6, andar=.05); a.torre_quadrada(0, .125, .07, .075, .27, 0, M, 'rustica', teto='piramide', telha=T, janela='arco', altura_teto=1.2)
    for x, y in ((-.115, .02), (.115, .02), (-.1, .13), (.1, .13)): a.torre(x, y, .07, .024, .18, P, 'rustica', teto='cone', telha=T)
    for i in range(6): b = S + TAU * (i + .5) / 6; a.bandeira(.51 * math.cos(b), .37 * math.sin(b), .06, .07, 0x33557f)
    a.arvores([(x, y, 0, a.r(.03, .055)) for b in a.rng.uniform(0, TAU, 60) for x, y in [(a.r(.56, .66) * math.cos(b), a.r(.44, .54) * math.sin(b))] if not (abs(x) < .1 and y < 0)], 'pinheiro', (0x3f5a3a, 0x4a6440, 0x35503a)); return a


# ------------------------------------------------------------------ Eregion
def ost_in_edhil(c):
    a = c.atelie(218); ruina = c.fase != 'ativo'; P, M, T = (0xb0a893, 0xbdb5a0, 0x5d7069) if ruina else (0xeae2cd, 0xf7f0de, 0x4f7f75); rr = lambda r: (.53 * r, .39 * r)
    c.fundacao(a, .6, .46, .34, relva=0x687a3c, rug=.03); piso(a, 'relva', 0x6d7d42, .55, .41, .001); piso(a, 'calcamento', 0xc7bca2 if not ruina else 0x918a74, .31, .2, .003, .003)
    recinto(a, .53, .39, 0, .05, .02, P, 28, (S, math.pi / 2), 14, tr=1.9, th=1.75, queda=(lambda i: a.r(-.1, 1.)) if ruina else None, teto='cone', telha=T, janela='ogiva', altura_teto=3.0)
    lado = [(x, y, g) for x, y, g in ((-.25, .165, 0), (0, .215, 0), (.25, .165, 0), (-.25, -.165, math.pi), (.25, -.165, math.pi))]
    if ruina:
        for x, y, g in lado: ruina_de_salao(a, x, y, .004, .17, .09, .07, g, M)
        ruina_de_salao(a, 0, 0, .004, .13, .13, .06, .2, M); [a.casa_ruina(x, y, z, s * 1.4, s, s * .8, g, 0xaaa28d) for r in (.87, .73) for x, y, z, g, s in anel_de_casas(a, .53 * r, .001, .042, .735, folga=1.8) if a.r() < .7]
        a.entulho(0, 0, .003, .4, 110, .013, 0xaaa28d); a.arvores([(a.r(-.5, .5), a.r(-.36, .36), 0, a.r(.03, .065)) for _ in range(36)], ('azevinho', 'azevinho', 'carvalho')); a.arvores([(a.r(-.4, .4), a.r(-.3, .3), 0, a.r(.04, .06)) for _ in range(10)], 'morta')
        for x, y in ((-.18, -.05), (.12, .09), (.2, -.08)): a.torno('rocha', 0x2f2a27, [(.03, 0), (.02, .002), (0, .003)], 10, x, y, .006, tampa=False)
        return a
    for g, y in ((0, -.39), (math.pi, .39)): a.portal(0, y, 0, .045, .06, .028, g, M, ogiva=True, teto='cone', telha=T, janela='ogiva', altura_teto=3.2, folhas=0x6b5138)
    for i, (x, y, g) in enumerate(lado):   # casas da irmandade: forjas com chaminés altas
        salao(a, x, y, .004, .17, .082, .062, g, P, T, estilo='ogiva', portico=.022, curva=.35, alt=.75, moldura=M, luz='luz' if i % 2 else None)
        with a.em(x, y, .004, g):
            for sx in (-.052, .052): a.torno('cantaria', 0xcfc4ab, [(.0125, 0), (.0095, .1), (.012, .104), (.0115, .118), (.008, .121)], 8, sx, .03, .03); a.torno('luz', (1, .6, .3), [(.007, 0), (0, .004)], 6, sx, .03, .151, tampa=False)
            a.caixa('rustica', 0x8c8374, .06, -.075, 0, .034, .026, .012); a.torno('luz', (1, .55, .2), [(.009, 0), (.006, .004), (0, .005)], 8, .06, -.075, .012, tampa=False); a.caixa('metal', 0x4a4a50, .03, -.078, 0, .012, .006, .009)   # forja ao ar livre e bigorna
    rotunda(a, 0, 0, .004, .068, .085, P, T, 'telha', 16, 'ogiva', M, luz='luz'); fonte(a, -.16, 0, .004, .021, M); fonte(a, .16, 0, .004, .021, M)
    for x in (-.1, .1): a.torre(x, .235, .002, .017, .2, M, teto='lanterna', telha=T, janela='ogiva', altura_teto=3.4)
    casas(a, [p for r, t in ((.88, .034), (.74, .035)) for p in anel_de_casas(a, .53 * r, .001, t, .735, livre=lambda x, y: abs(x) > .045)], 'elfos', telha=T)
    a.arvores([(x, y, 0, a.r(.035, .06)) for x, y in ((a.r(-.5, .5), a.r(-.36, .36)) for _ in range(120)) if math.hypot(x / .5, y / .36) < 1 and all(math.hypot(x - p, y - q) > .1 for p, q, _ in lado) and math.hypot(x, y) > .1], ('azevinho', 'azevinho', 'carvalho'), (0x2f5534, 0x3a6238, 0x2c4b30))
    a.arvores([(.6 * math.cos(b), .46 * math.sin(b), -.003, a.r(.045, .075)) for b in a.rng.uniform(0, TAU, 70) if abs(math.cos(b)) > .15], ('azevinho', 'azevinho', 'carvalho'), (0x2f5534, 0x47703c, 0x5a7a3e)); return a


# ------------------------------------------------------------------ Gondor
def osgiliath(c):
    a = c.atelie(418); f = c.fase; integra, fogo, partida = f == 'integra', f == 'incendiada', f == 'ponte-partida'; P, M, T = (0xe3dac4, 0xf0e8d5, 0x586873) if integra else (0xb1a894, 0xbdb4a0, 0x51555a); Q = .034
    with a.em(ang=-math.atan2(3, 10)):
        c_ = math.atan2(3, 10); cs, sn = math.cos(c_), math.sin(c_)
        for sg in (-1, 1):   # margens: cais com escadarias, muro e chão
            a.caixa('cantaria', P, sg * .35, 0, -.05, .03, 2.34, Q + .053)
            for y in np.arange(-1.05, 1.1, .3): a.escada(sg * .315, y, .0, sg * .355, y, Q, .05, M, guarda=False); a.torno('cantaria', M, [(.012, 0), (.009, .03), (.013, .034), (.01, .045)], 8, sg * .35, y + .15, Q)
            a.grade(lambda X, Y: np.full(X.shape, Q - .001) - .045 * suave(np.maximum(np.abs(X - sg * .8) / .5, np.abs(Y) / 1.2), .93, 1.), lambda X, Y, Z, g: misto(0x9b917c if integra else 0x7f7762, 0x6f7547, suave(np.maximum(np.abs(X - sg * .8) / .5, np.abs(Y) / 1.2) + .12 * fbm(xyz(X * 5, Y * 5, 1), 3), .72, .95) if integra else np.clip(.45 + .7 * fbm(xyz(X * 5, Y * 5, 1), 3), 0, 1)), sg * .8 - .5 if sg > 0 else -1.3, -1.2, 1.3 if sg > 0 else -.3, 1.2, 34, 80, 'calcamento', dentro=lambda X, Y: np.maximum(np.abs(X) - .4, 0) / .92 + np.maximum(np.abs(Y) - .55, 0) / .66 < 1.42)
            a.caixa('calcamento', 0xcfc5ae if integra else 0x958c77, sg * .83, 0, Q, .95, .085, .0025, bisel=0); a.caixa('calcamento', 0xcfc5ae if integra else 0x958c77, sg * .43, 0, Q, .06, 2.24, .0025, bisel=0)
            # muralha de terra com portão no fim da avenida
            pts = [(sg * x, sg * y) for x, y in ((.4, -1.17), (.75, -1.18), (1.1, -1.1), (1.27, -.8), (1.3, -.4), (1.3, -.06))]; q = None if integra else (lambda i: a.r(.05, 1.))
            for lado in (pts, [(x, -y) for x, y in pts][::-1]): a.muralha(lado, Q - .004, .06, .024, P, queda=q); [a.torre(x, y, Q - .006, .024, .1 * (1 if integra else a.r(.3, 1)), P, teto='cone' if integra else 'nada', telha=T) for x, y in lado[::2]]
            if integra: a.portal(sg * 1.3, 0, Q - .004, .05, .06, .035, sg * math.pi / 2, M, teto='ameias')
        livre = lambda x, y: abs(y) > .075 and not (abs(abs(x) - .72) < .13 and abs(abs(y) - .45) < .1)
        lista = []
        for sg in (-1, 1):
            for x, g in ((.49, 1), (.565, -1), (.64, 1), (.715, -1), (.80, 1), (.875, -1), (.97, 1), (1.045, -1), (1.15, 1)):
                for y in np.arange(-1.06, 1.08, .056):
                    X, Y = sg * (x + a.r(-.006, .006)), y + a.r(-.008, .008)
                    if a.r() < .1 or not livre(X, Y) or (abs(X) > 1.0 and abs(Y) > .95): continue
                    lista.append((X, Y, Q, math.pi / 2 * g * sg + a.r(-.05, .05), .036 * a.r(.85, 1.15)))
        if integra: casas(a, lista, 'gondor', (1, 2, 2), telha=T, leve=True)
        else:
            inteiras = [p for p in lista if a.r() < (.42 if fogo else 0)]; casas(a, inteiras, 'gondor', (1, 2), telha=0x3f3f42, parede=0x9a9080, leve=True)
            for p in lista:
                if p not in inteiras and a.r() < .62: a.casa_ruina(*p[:3], p[4] * 1.4, p[4], p[4] * a.r(.6, 1.1), p[3], 0x8d8474 if not fogo else 0x6e665c)
            a.entulho(.8, 0, Q, .7, 60, .012); a.entulho(-.8, 0, Q, .7, 60, .012)
            if fogo: [a.chama(x + a.r(-.01, .01), y, z + s * .5, s * a.r(.7, 1.4)) for x, y, z, g, s in inteiras if a.r() < .33]
            else: a.arvores([(sg * a.r(.45, 1.2), a.r(-1.08, 1.08), Q, a.r(.03, .06)) for sg in (-1, 1) for _ in range(45)], 'folhosa'); a.arvores([(sg * a.r(.45, 1.2), a.r(-1.08, 1.08), Q, a.r(.03, .06)) for sg in (-1, 1) for _ in range(10)], 'morta')
        for sg in (-1, 1):
            for y in (-.45, .45):   # praças com palácios
                x = sg * .72
                if integra: salao(a, x, y, Q, .15, .085, .07, math.pi / 2 * (1 if (sg > 0) else -1), P, T, portico=.022); fonte(a, x - sg * .085, y, Q, .018, M)
                else: ruina_de_salao(a, x, y, Q, .16, .09, .07, math.pi / 2, M)
            a.torre(sg * .40, .11, Q - .02, .03, .16 if integra else .16 * a.r(.45, .8), M, teto='cone' if integra else 'nada', telha=T, altura_teto=2.2); a.torre(sg * .40, -.11, Q - .02, .03, .16 if integra else .16 * a.r(.4, .8), M, teto='cone' if integra else 'nada', telha=T, altura_teto=2.2)
            if integra: a.torre(sg * .92, .6 * sg, Q, .03, .24, M, teto='cupula', telha=0x5f8f88, mat_teto='metal')
        # Grande ponte, com a Cúpula das Estrelas sobre o rio
        zb = Q + .035
        for sg in (-1, 1): a.escada(sg * .43, 0, Q, sg * .345, 0, zb, .1, M, guarda=False)
        a.ponte(-.345, 0, .345, 0, zb, .1, 7, .075, P, faltando=(3,) if partida else ())
        a.prisma('cantaria', P, [(.15 * math.cos(k), .15 * math.sin(k) * .92) for k in np.arange(16) * TAU / 16] if not partida else [(-.19, -.08), (-.1, -.1), (-.075, -.02), (-.09, .07), (-.19, .09)], -.05, zb - .004)
        if integra:
            rotunda(a, 0, 0, zb - .004, .112, .125, M, 0x4f7fa0, 'telha', 20, 'arco', 0xfaf4e4, luz='luz')
            for k in range(40): b, e = a.r(0, TAU), math.asin(a.r(.15, .95)); r = .112 * .745; a.caixa('metal', 0xf3dc9a, r * math.cos(b) * math.cos(e), r * math.sin(b) * math.cos(e), zb + .125 * 1.05 - .004 + .112 * .705 * math.sin(e), .0035, .0035, .0035, b, bisel=0)
            for sg in (-1, 1): casas(a, [(sg * x, s2 * .034, zb, math.pi * (s2 > 0) + 0, .021) for x in (.2, .235, .27, .305) for s2 in (-1, 1)], 'gondor', (2,), prop=(.9, 1.1), telha=T)
            for y in (-.8, -.5, .5, .8): a.navio(.05 * (1 if y > 0 else -1), y, .001, math.pi / 2 + a.r(-.2, .2), .1, 'numenor', velas=abs(y) < .7)
        else:
            if not partida:
                for i in range(14): k = i * TAU / 14; a.torno('cantaria', M, [(.008, 0), (.006, .006), (.005, a.r(.015, .075))], 8, .11 * math.cos(k), .11 * math.sin(k), zb)
                a.torno('cantaria', P, [(.088, 0), (.088, .03)], 24, 0, 0, zb - .004, tampa=False, arco=3.6)
            a.entulho(-.1 if partida else 0, 0, zb - .004 if not partida else zb - .004, .06 if partida else .12, 26, .02, 0xb1a894); a.entulho(.0, .02, -.004, .14, 24, .03, 0xa49b87)
        # rio
        a.grade(lambda X, Y: .0015 + .0006 * np.sin(X * 60 + Y * 25), lambda X, Y, Z, g: misto(0x3d6a72, 0x284d58, suave(np.abs(X), .34, .1)), -.345, -1.2, .345, 1.2, 12, 40, 'agua')
        a.arvores([(sg * a.r(1.02, 1.24), s2 * a.r(.85, 1.1), Q - .02, a.r(.04, .065)) for sg in (-1, 1) for s2 in (-1, 1) for _ in range(8)] + [(sg * a.r(1.36, 1.5), a.r(-1.1, 1.1), -.002, a.r(.04, .07)) for sg in (-1, 1) for _ in range(26)], 'folhosa') if not fogo else None
    return a


# ------------------------------------------------------------------ Aman
def tirion(c):
    a = c.atelie(626); P, M, T = 0xf4f0e4, 0xffffff, 0xaebdb9; N = [(.80, .55, 0.), (.59, .405, .10), (.395, .275, .20), (.215, .16, .30)]
    c.fundacao(a, .9, .63, .4, relva=0x5f8238, rug=.02, borda=.08)
    def fz(X, Y): return .001 + 0 * X
    a.relevo(fz, lambda X, Y, Z, g: misto(0x5f8238, 0x86a052, np.clip(.4 + .6 * fbm(xyz(X * 9, Y * 9, 1), 3), 0, 1)), .88, 96, 24, 0, 'relva', sy=.7)
    for i, (rx, ry, z) in enumerate(N):   # a colina verde de Túna entre muros brancos
        if i:
            z0 = N[i - 1][2]; k = 1.13; a.relevo(lambda X, Y, rx=rx, ry=ry, z=z, z0=z0: z0 + (z - z0) * suave(np.hypot(X / rx, Y / ry), 1.12, 1.0), lambda X, Y, Z, g: misto(0x577a35, 0x86a052, np.clip(.4 + .7 * fbm(xyz(X * 11, Y * 11, 1), 3), 0, 1)), rx * 1.12, 96, 12, rx * .96, 'relva', sy=ry / rx)
            piso(a, 'calcamento', 0xe6dfcd, rx, ry, z + .001, .012)
        recinto(a, rx * .985, ry * .985, z, .036, .016, P, 30 - 5 * i, (0,), 12 - 2 * i, tr=2., th=2.1, teto='cone' if i % 2 else 'lanterna', telha=T, janela='ogiva', altura_teto=3.2, m=.006, talude=1.05)
        a.portal(rx * .985, 0, z, .05, .055, .026, math.pi / 2, M, ogiva=True, teto='cone', telha=T, janela='ogiva', altura_teto=3.6, folhas=0xc9d4d6, mat_folhas='metal')
        if i: a.escada(rx + .12, 0, N[i - 1][2], rx * .985, 0, z, .075, 0xeaf2f4, 'polido', n=22)   # escadas de cristal
        if i < 3:
            nx, ny, _ = N[i + 1]; casas(a, [p for r in ((.92, .855), (.915, .845, .775), (.89, .79, .69, .615))[i] for p in anel_de_casas(a, rx * r, z + .001, .037 - .002 * i, ry / rx, livre=lambda x, y: not (x > 0 and abs(y) < .06) and math.hypot(x / (nx * 1.13), y / (ny * 1.13)) > 1)], 'aman', leve=True)
    z = .301; patamar(a, -.02, 0, .13, .11, z, z + .02, M, cor_piso=0xf0ebdc, contra=0); z += .02
    salao(a, -.05, .062, z, .09, .05, .05, 0, P, T, estilo='ogiva', portico=.0, curva=.35, alt=.8, moldura=M); salao(a, -.05, -.062, z, .09, .05, .05, math.pi, P, T, estilo='ogiva', curva=.35, alt=.8, moldura=M)
    # Mindon Eldaliéva, com a lâmpada de prata
    H = .5; a.torno('cantaria', M, [(.058, 0), (.05, .02), (.036, .05), (.028, H * .5), (.024, H * .86), (.036, H * .92), (.038, H * .95)], 16, -.03, 0, z, liso=False)
    for k in range(8): b = k * TAU / 8; a.tubo('cantaria', P, [(-.03 + r * math.cos(b), r * math.sin(b), z + h) for r, h in ((.062, 0), (.041, .05), (.031, H * .5), (.027, H * .86), (.041, H * .95))], .0035, 4)
    for f_ in range(8):
        for k in range(4): b = k * TAU / 4 + f_ * .4; r = .0345 - .0012 * f_; t = .004; a.janelas(-.03 + r * math.cos(b) + t * math.sin(b), r * math.sin(b) - t * math.cos(b), -.03 + r * math.cos(b) - t * math.sin(b), r * math.sin(b) + t * math.cos(b), z + .07 + f_ * .044, .02, .008, .006, estilo='ogiva', cor=M)
    for k in range(8): b = k * TAU / 8; a.cilindro('cantaria', M, -.03 + .031 * math.cos(b), .031 * math.sin(b), z + H * .95, .0028, .05, 6)
    a.torno('luzfria', (.85, .94, 1), [(0, 0), (.013, .014), (.013, .026), (0, .042)], 14, -.03, 0, z + H * .95 + .004, liso=True, tampa=False); a.torno('cantaria', M, [(.036, 0), (.038, .006), (.03, .01)], 16, -.03, 0, z + H * .95 + .05); a.coruchéu('metal', 0xdfe7ea, -.03, 0, z + H * .95 + .06, .032, .085, 16, ouro=0xffffff)
    # Galathilion
    a.arvores([(.085, 0, z, .085)], 'nevada', (0xdfe8e6,)); a.torno('cantaria', M, [(.022, 0), (.023, .005), (.019, .005)], 20, .085, 0, z, tampa=False)
    a.arvores([(rx * r * math.cos(b), ry * r * math.sin(b), z0 + .001, a.r(.035, .055)) for (rx, ry, z0) in N[:3] for b in a.rng.uniform(.15, TAU - .15, 34) for r in [a.r(.9, .955)]], 'cipreste', (0x3f6a3c, 0x4c7a42)); a.arvores([(1.0 * r * math.cos(b), .7 * r * math.sin(b), -.003, a.r(.045, .08)) for b in a.rng.uniform(.2, TAU - .2, 90) for r in [a.r(.92, 1.1)]], ('nevada', 'faia', 'perene'), (0x5f8a3c, 0x78a04a, 0x4c7a3a)); return a


def valmar(c):
    a = c.atelie(73); P, M, O, B = 0xf6eeda, 0xfffaeb, 0xd9b25a, 0xb98a4a; W = math.pi
    c.fundacao(a, .8, .57, .36, relva=0x5f8238, rug=.02, borda=.07); piso(a, 'relva', 0x6f9046, .75, .52, .001); piso(a, 'calcamento', 0xe2d7bd, .5, .33, .002, .002)
    recinto(a, .72, .49, 0, .055, .022, P, 34, (W,), 17, tr=1.9, th=1.8, teto='cupula', telha=O, mat_teto='metal', janela='arco'); a.portal(-.72, 0, 0, .075, .1, .04, -math.pi / 2, M, teto='cupula', telha=O, mat_teto='metal', folhas=0xe3bb5c, mat_folhas='metal')
    for y0, y1 in ((-.045, -.045), (.045, .045)): a.colunata(M, -.62, y0, .26, y1, .003, .034, .0042, 24)
    a.caixa('calcamento', 0xf0e6cf, -.17, 0, .002, .98, .07, .0025, bisel=0); rotunda(a, .42, 0, .003, .115, .15, P, O, 'metal', 24, 'arco', M, luz='luz')
    for k in range(12): b = k * TAU / 12; a.torno('cantaria', P, [(.02, 0), (.02, .014), (.012, .016), (.013, .042), (.009, .045)], 10, .42 + .175 * math.cos(b), .175 * math.sin(b), .003); a.esfera('metal', O, .42 + .175 * math.cos(b), .175 * math.sin(b), .055, .008, n=8)
    for x in (-.46, -.2, .06, .3):   # campanários
        for sg in (-1, 1):
            y = sg * (.2 if x < .2 else .27); h = .17 + .05 * ((x > -.1) + (sg > 0) * .4); a.torre_quadrada(x, y, .002, .058, h, 0, P, teto='nada', janela='arco', det=M)
            for dx in (-1, 1):
                for dy in (-1, 1): a.caixa('cantaria', M, x + dx * .024, y + dy * .024, h + .002, .011, .011, .042)
            a.caixa('cantaria', M, x, y, h + .044, .066, .066, .008); a.cupula('metal', O if sg > 0 else 0xc9cfd2, x, y, h + .052, .03, .036, 16, 8); a.torno('metal', B, [(.0165, 0), (.0135, .004), (.01, .018), (.004, .023), (.002, .03)], 14, x, y, h + .011)
    casas(a, [p for r, t in ((.89, .04), (.79, .042), (.69, .04)) for p in anel_de_casas(a, .72 * r, .001, t, .68, livre=lambda x, y: not (abs(y) < .09 and x < 0) and math.hypot(x - .42, y) > .215 and all(math.hypot(x - q, abs(y) - (.2 if q < .2 else .27)) > .065 for q in (-.46, -.2, .06, .3)))], 'valmar')
    casas(a, [(x, sg * .115, .003, math.pi * (sg > 0), .042) for sg in (-1, 1) for x in np.arange(-.58, .2, .07)], 'valmar', (2,)); [fonte(a, x, 0, .005, .022, M) for x in (-.4, -.07, .18)]
    a.arvores([(x, sg * .078, .003, a.r(.03, .042)) for sg in (-1, 1) for x in np.arange(-.6, .25, .036)], 'cipreste', (0x4c7a42, 0x5f8a3c)); a.arvores([(r * .72 * math.cos(b), r * .49 * math.sin(b), 0, a.r(.035, .055)) for b in a.rng.uniform(0, TAU, 60) for r in [a.r(.92, .96)] if abs(math.sin(b)) > .2] + [(.88 * r * math.cos(b), .63 * r * math.sin(b), -.003, a.r(.05, .085)) for b in a.rng.uniform(0, TAU, 90) for r in [a.r(.93, 1.08)] if not (math.cos(b) < 0 and abs(math.sin(b)) < .2)], ('laburno', 'faia', 'perene'), (0x6f9a44, 0x8fae52, 0xc9b65a)); return a


# ------------------------------------------------------------------ Portos
def mithlond(c):
    a = c.atelie(425); P, M, T = 0xc3c6c2, 0xdfe1db, 0x54707c; Z = .03
    with a.em(ang=.33):
        a.grade(lambda X, Y: Z + .0 * X + .10 * suave(Y, -.42, -.75) * 1 - .06 * suave(np.maximum(np.abs(X) / .82, 0), .9, 1.) * 1 - .1 * suave(Y, -.72, -.86), lambda X, Y, Z_, g: misto(misto(0xa9aaa2, 0x6f7f4a, suave(Y + .1 * fbm(xyz(X * 6, Y * 6, 1), 3), -.22, -.33)), 0x8a8a80, suave(g, .5, 1)), -.84, -.88, .84, -.05, 70, 44, 'relva')
        a.caixa('cantaria', P, 0, -.12, -.06, 1.5, .18, Z + .062); a.caixa('calcamento', 0xb9bab3, 0, -.12, Z + .002, 1.49, .172, .0015, bisel=0); a.parede_arcos('cantaria', P, -.75, -.031, .75, -.031, -.02, Z + .02, .012, 40, fundo=0x20282b)
        for x in np.arange(-.72, .73, .12): lampiao(a, x, -.042, Z + .003, .03, 'luzfria')
        for i, x in enumerate((-.45, -.01, .38)):
            dock(a, x, -.03, .06, .32, .016, P, fundo=-.05); a.torre(x, .3, -.045, .024, .125, M, teto='lanterna', telha=T, janela='ogiva', altura_teto=3.); a.torno('luzfria', (.8, .92, 1), [(0, 0), (.009, .012), (0, .026)], 8, x, .3, .084)
            salao(a, x, -.28, Z + .001, .18, .08, .062, math.pi, P, T, estilo='ogiva', curva=.35, alt=.8, moldura=M, portico=.022); a.torre(x + .11, -.27, Z, .02, .16, M, teto='cone', telha=T, janela='ogiva', altura_teto=3.4)
            a.navio(x + .082, .13, .0, math.pi / 2, .2, 'elfico', 0xf3f1ea, 0xd9d6cc, 1, i != 1, friso=0xb9c4c8)
        a.navio(-.2, .52, .0, 1.15, .22, 'elfico', 0xfaf8f0, 0xe2dfd5, 1, True, friso=0xb9c4c8); a.navio(.62, .42, .0, 1.5, .16, 'elfico', 0xf3f1ea, 0xd9d6cc, 1, True, friso=0xb9c4c8)
        # estaleiro: carreira com cavername em construção
        a.add('madeira', [(.55, -.15, Z + .004), (.71, -.15, Z + .004), (.71, .09, -.01), (.55, .09, -.01)], [(0, 1, 2, 3)], 0x8a6a48)
        for i in range(9): y = -.13 + .02 * i; b = .034 * math.sin(math.pi * (i + 1.2) / 10.5); a.tubo('madeira', 0xb08a5c, [(.63 + b * math.sin(k) * 1.0, y, Z + .02 - .12 * max(0, y + .15) + .04 * (1 - math.cos(k)) * .9) for k in np.linspace(-1.75, 1.75, 9)], .0022, 4)
        a.tubo('madeira', 0x8a6a48, [(.63, -.16, Z + .045), (.63, -.14, Z + .017), (.63, .05, Z - .004), (.63, .075, Z + .03)], .004, 5)
        for x in (.56, .70):
            for y in (-.14, .03): a.tubo('madeira', 0x5d4630, [(x, y, -.02), (x, y, .11)], .003, 4)
            a.tubo('madeira', 0x5d4630, [(x, -.14, .1), (x, .03, .1)], .0025, 4)
        a.portal(-.68, -.14, Z, .05, .065, .05, math.pi / 2, M, ogiva=True, aberto=True, teto='cone', telha=T, janela='ogiva', altura_teto=3.2)
        gz = lambda y: Z + .1 * float(suave(y, -.42, -.75)); casas(a, [(x + a.r(-.012, .012), y, gz(y - .02), math.pi + a.r(-.1, .1), .042 * a.r(.85, 1.15)) for y in (-.385, -.455, -.53, -.61) for x in np.arange(-.66, .68, .075) if a.r() < .86], 'cinza')
        for x, y, h in ((-.3, -.5, .24), (.2, -.57, .28), (.55, -.42, .2)): a.torre(x, y, gz(y) - .01, .022, h, M, teto='cone', telha=T, janela='ogiva', altura_teto=3.6)
        a.arvores([(x, y, gz(y), a.r(.035, .065)) for x, y in ((a.r(-.76, .76), a.r(-.76, -.33)) for _ in range(120))], ('betula', 'betula', 'faia'), (0x4f6f45, 0x64804c, 0x7f9460)); a.rochas([(sg * a.r(.74, .84), a.r(-.2, -.02), -.02, a.r(.02, .05)) for sg in (-1, 1) for _ in range(12)], 0x8b8d87)
    return a


def calmindon(c):
    a = c.atelie(32); P = 0xe9e2cf
    def fz(X, Y): r = np.hypot(X / .15, Y / .115); d = fbm(xyz(X * 22, Y * 22, 2), 4, 4, crista=True) - .9; return -.03 + .082 * suave(r, 1.02, .55) + .02 * d * suave(r, .55, .8)
    a.relevo(fz, lambda X, Y, Z, g: misto(misto(0x9a917e, 0x5f5a50, np.clip(g * .5, 0, 1)), 0x74854a, suave(Z, .03, .045) * suave(g, 1.0, .4)), .155, 96, 34, sy=.78)
    a.rochas([(.15 * math.cos(b), .115 * math.sin(b), -.012, a.r(.012, .035)) for b in a.rng.uniform(0, TAU, 46)], 0x857d6d); z = .05
    for i in range(3): a.torno('cantaria', P, [(.062 - .006 * i, .006 * i - .006), (.061 - .006 * i, .006 * i + .006)], 8, 0, 0, z, facetado=True, a0=.39)
    z += .018; H = .17; a.torre(0, 0, z, .034, H, P, teto='nada', lados=None, cor_det=0xf7f0de, andares=4); a.torno('cantaria', 0xf7f0de, [(.042, 0), (.043, .004), (.037, .006)], 20, 0, 0, z + H)
    for k in range(8): b = k * TAU / 8; a.torno('cantaria', P, [(.0042, 0), (.0032, .004), (.003, .028), (.0045, .032)], 8, .029 * math.cos(b), .029 * math.sin(b), z + H + .006)
    a.torno('metal', 0x8c6a3c, [(.006, 0), (.015, .009), (.016, .013)], 12, 0, 0, z + H + .006); a.chama(0, 0, z + H + .018, .024); a.torno('cantaria', 0xf7f0de, [(.034, 0), (.036, .004), (.03, .007)], 20, 0, 0, z + H + .038); a.cupula('telha', 0x5f8a86, 0, 0, z + H + .045, .03, .024, 24, 8)
    salao(a, .062, .012, z - .02, .05, .028, .022, 1.2, P, 0x9a6a50, alt=.6, contra=False, andar=.02); a.casa(-.052, .038, z - .016, .034, .024, .018, 2.4, P, 0x9a6a50, estilo='arco')
    rampa(a, [(-.05, -.03, z - .01), (-.08, -.05, .035), (-.105, -.055, .02), (-.125, -.062, .008)], .012, 0xb8ad95); dock(a, -.115, -.062, .024, .1, .008, 0x9c7d58, math.pi / 2, 'madeira'); a.navio(-.17, -.092, 0, math.pi, .07, 'pesca', 0xe9dcc0, velas=False); a.navio(-.27, .06, 0, 2.7, .1, 'numenor', 0xf3ead2)
    a.arvores([(r * .15 * math.cos(b), r * .115 * math.sin(b), .042, a.r(.018, .032)) for b in a.rng.uniform(0, TAU, 26) for r in [a.r(.42, .6)]], 'folhosa'); return a


def armada(c):
    a = c.atelie(3310); rumo = 2.08
    for i in range(33):
        cx, cy = (i % 11 - 5) * .155, (i // 11 - 1) * .3; x, y = cx + a.r(-.035, .035), cy + a.r(-.05, .05) + (.06 if i % 2 else -.06); nau = i == 16
        a.navio(x, y, .002, rumo + a.r(-.05, .05), .36 if nau else .2 * a.r(.88, 1.12), 'armada', 0xb8862f if nau else (0xa8382f if i % 3 else 0x3a3336), 0x3f2f26 if nau else 0x5a3f2b, 3 if nau else 2, True, 0 if nau else 9, 0xe0b04a)
    for _ in range(14): a.navio(a.r(-1, 1), a.r(-.62, .62), .001, rumo + a.r(-.3, .3), .06, 'pesca', 0xe6d8b8, velas=a.r() < .6)
    return a
