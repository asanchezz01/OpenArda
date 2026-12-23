"""Argonath: Isildur e Anárion esculpidos por volume (escultura.py), sobre pedestais que nascem da água, na garganta do Anduin.
Livro II, cap. 9: a mão esquerda erguida com a palma para fora, um machado na direita, elmo e coroa gastos pelo tempo."""
import math
import numpy as np
from atelie import lin, misto, suave, fbm, xyz, TAU
from comum import *
from escultura import Volume, pedra_antiga, reduzir, concavidade, normais

PI = math.pi
PEDRA = 0xa8a08c
# Um rei difere do outro na barba, na coroa, no manto e no joelho que avança.
REIS = dict(
    isildur=dict(sem=3, joelho=1, barba=1., pontas=9, quebradas=(2, 6), faixa=True, gola=1.),
    anarion=dict(sem=17, joelho=-1, barba=.62, pontas=7, quebradas=(5,), faixa=False, gola=1.18))


TRONCO = np.array([(.55, 0, 0, .08, .056), (.6, 0, 0, .082, .058), (.67, 0, -.003, .1, .068), (.73, 0, -.002, .112, .068), (.775, 0, .004, .092, .052), (.8, 0, .006, .05, .038)])
def pele(A, z, fora=0.):
    """Ponto na superfície do tronco: ângulo (0 = frente) e altura."""
    cx, cy, rx, ry = (np.interp(z, TRONCO[:, 0], TRONCO[:, i]) for i in (1, 2, 3, 4)); return cx + (rx + fora) * math.sin(A), cy - (ry + fora) * math.cos(A), z


def _corpo(o):
    """Altura 1 = da sola ao alto da coroa. A figura olha para −Y, e a esquerda dela fica em +X."""
    j = o['joelho']; v = Volume(((-.27, .27), (-.2, .19), (-.004, .84)), .0027); g = o['sem'] * .7
    onda = lambda n, w=0.: lambda A, Z: np.abs(np.cos(A * n / 2 + w + .55 * np.sin(Z * 8 + A * 2 + g))) ** .7
    # pernas e botas
    for s in (-1, 1):
        fr = -.022 if s == j else .006; v.osso([(s * .046, 0, .47), (s * .052, fr * 1.5 - .006, .26), (s * .056, fr * .4 + .008, .05)], [.052, .036, .025], .012); v.osso([(s * .054, fr * .6 + .012, .19), (s * .055, fr * .5 + .01, .13)], [.031, .029], .012)
        v.osso([(s * .057, fr * .4 + .016, .024), (s * .062, fr * .4 - .035, .017), (s * .066, fr * .4 - .072, .011)], [.027, .023, .016], .012)
        for z in (.075, .145): v.pano([(z, s * .055, fr * .5 + .008, .031, .031), (z + .012, s * .055, fr * .5 + .008, .032, .032)], None, .003)   # correias das botas
    # túnica de baixo, saia da cota e o joelho que a empurra
    d1 = onda(17); v.pano([(.115, 0, .004, .118, .088), (.2, 0, .002, .112, .084), (.4, 0, 0, .094, .072), (.58, 0, 0, .078, .055)], lambda A, Z: .010 * suave(Z, .56, .2) * (d1(A, Z) - .55), .008)
    v.bola((j * .05, -.058, .30), (.04, .042, .075), .05)
    d2 = onda(13, .6); v.pano([(.225, 0, .002, .131, .099), (.3, 0, .001, .122, .092), (.45, 0, 0, .098, .073), (.585, 0, 0, .08, .057)], lambda A, Z: .0125 * suave(Z, .575, .3) * (d2(A, Z) - .55) + .004 * suave(Z, .24, .226), .006, frente=lambda X, Y, Z: -np.sqrt((X - j * .012) ** 2 + (np.minimum(Y + .02, 0) * 0) ** 2) + np.where(Y < 0, .03 * np.clip((.47 - Z) / .245, 0, 1) - .004, -1.))
    v.bola((j * .05, -.066, .335), (.034, .034, .07), .045)
    # tronco, ombros e panejamento do peito
    dob = (lambda A, Z: .0034 * np.cos(165 * (Z + .05 * np.abs(A)) + 1.5 * np.sin(A * 3 + g)) * suave(Z, .61, .65) * suave(np.abs(A), 1.9, 1.2)) if o['faixa'] else (lambda A, Z: .0016 * np.cos(A * 34) * np.sign(np.cos(Z * 290)) * suave(Z, .6, .62))
    v.pano(TRONCO, dob, .012)
    v.bola((-.045, -.045, .7), (.05, .03, .045), .03); v.bola((.045, -.045, .7), (.05, .03, .045), .03)
    for s in (-1, 1): v.bola((s * .118, .004, .752), (.047, .043, .04), .025)
    # couraça de escamas no ombro direito
    for i in range(4): v.bola((-.121 - .008 * i, 0, .762 - .021 * i), (.05 - .002 * i, .047 - .001 * i, .031), .001) if i < 1 else v.pano([(.742 - .023 * i, -.129 - .009 * i, -.002 * i, .049 - .002 * i, .045 - .001 * i), (.768 - .023 * i, -.121 - .009 * i, -.002 * i, .041, .04)], None, .001)
    # cinto, fivela, pontas pendentes e a faixa de tecido abaixo dele
    v.pano([(.562, 0, 0, .089, .066), (.57, 0, 0, .092, .069), (.6, 0, 0, .092, .069), (.608, 0, 0, .089, .066)], lambda A, Z: .0016 * np.cos(A * 22) * suave(np.abs(Z - .585), .013, .008), .003); v.caixa((0, -.071, .585), (.036, .012, .04), .006, .003); v.caixa((0, -.077, .585), (.018, .008, .021), .004, .001)
    for z, q in ((.55, .012), (.541, .027), (.53, .043)): v.osso([(lambda p: (p[0], p[1], z - q * math.cos(t * 1.15) ** 2))((( .089 + .012 * q / .043) * math.sin(t), -(.068 + .014 * q / .043) * math.cos(t))) for t in np.linspace(-1.35, 1.35, 17)], .0078, .009)
    v.caixa((-j * .022, -.084, .455), (.02, .009, .17), .004, .005, _rx(-.1)); v.caixa((-j * .04, -.08, .47), (.016, .008, .14), .004, .005, _rx(-.09))
    # colar de placas e gola enrolada do manto
    if o['faixa']:   # Isildur: capa curta de pregas sobre os ombros, gola enrolada e a faixa do boldrié
        v.pano([(.66, 0, .002, .152, .088), (.7, 0, .002, .152, .086), (.75, 0, .003, .144, .078), (.785, 0, .005, .1, .062), (.815, 0, .006, .05, .04)], lambda A, Z: .0075 * suave(Z, .8, .72) * (np.abs(np.cos(A * 8 + .8 * np.sin(Z * 20) + g)) ** .7 - .5), .004, frente=lambda X, Y, Z: (.738 - .046 * np.abs(np.arctan2(X, -Y)) ** .8 * (np.abs(np.arctan2(X, -Y)) < 3.2) + .002 * np.sin(np.arctan2(X, -Y) * 8) - Z) * .8)
        for r, z, e in ((1., .803, .0125), (1.24, .793, .0115)): v.osso([(.05 * r * math.sin(t), .006 - .043 * r * math.cos(t), z - .02 * r * max(0, math.cos(t)) + .003 * math.sin(3 * t + r * 5)) for t in np.linspace(-PI, PI, 33)], e, .003)
        v.bola((.0, -.057, .772), (.0125, .008, .0125), .001); v.bola((.0, -.063, .772), (.006, .005, .006), .001)
        for k in (-1, 0, 1): v.osso([pele(t, .742 - .075 * (t + 1.05) + .0095 * k, .003) for t in np.linspace(-1.05, 1.2, 15)], .0066 if k else .0045, .001)
    else:   # Anárion: colar de placas, e no peito a Árvore Branca sob sete estrelas
        for i, (z, f, e) in enumerate(((.795, .004, .008), (.781, .005, .0085), (.766, .006, .0085))): v.osso([(lambda p: (p[0], p[1], p[2] - .016 * max(0, math.cos(t)) ** 2))(pele(t, z, f)) for t in np.linspace(-PI, PI, 41)], e, .001)
        for t in np.linspace(-1.35, 1.35, 11): x, y, z = pele(t, .766, .0135); v.bola((x, y, z - .016 * math.cos(t) ** 2), .0048, .001)
        P = lambda x, z, f=.009: pele(math.asin(x / .108), z, f + .0); v.osso([P(0, .632), P(0, .66), P(0, .7)], [.0058, .0048, .003], .002); [v.osso([P(0, .632), P(k * .012, .628)], [.0045, .002], .002) for k in (-1, 1)]
        for k in (-1, 1): [v.osso([P(0, z0), P(k * w * .55, z0 + h * .35), P(k * w, z0 + h)], [.0036, .0032, .0022], .002) for z0, w, h in ((.652, .036, .03), (.665, .027, .035), (.68, .014, .03))]; [v.bola(P(k * x, z, .01), .0046, .003) for x, z in ((.038, .684), (.029, .702), (.016, .712), (.024, .69))]
        for t in np.linspace(0, PI, 7): v.bola(P(.054 * math.cos(t), .694 + .042 * math.sin(t), .009), .0046, .001)
    # manto: cai dos ombros até o pedestal, aberto na frente
    d3 = onda(21, 1.1); v.pano([(.0, 0, .062, .15, .09), (.12, 0, .058, .147, .087), (.4, 0, .045, .138, .075), (.62, 0, .034, .13, .062), (.74, 0, .02, .133, .052), (.79, 0, .014, .09, .044)], lambda A, Z: .0165 * suave(Z, .74, .35) * (d3(A, Z) - .5) + .002 * np.sin(Z * 30 + A * 7), .006, frente=lambda X, Y, Z: -(Y + .012 - .03 * suave(np.abs(X), .07, .13) + .012 * np.sin(Z * 13 + g)))
    s = -j; v.osso([(s * .125, -.02, .75), (s * .14, -.045, .62), (s * .132, -.05, .42), (s * .14, -.044, .2), (s * .137, -.03, .05)], [.022, .02, .019, .02, .016], .012, achata=(1, 0, 0, .8)); v.osso([(s * .15, -.004, .72), (s * .16, -.02, .5), (s * .158, -.018, .25), (s * .155, -.01, .03)], [.018, .018, .02, .018], .012)
    # braço esquerdo erguido e a manga larga que pende dele
    v.osso([(.122, .002, .755), (.193, -.045, .742), (.222, -.09, .83)], [.04, .034, .026], .02)
    for i in range(6): t = i / 5; v.osso([(.15 + .064 * t, -.02 - .052 * t, .735 + .05 * t), (.158 + .07 * t, -.012 - .05 * t, .69 - .1 * math.sin(t * 2.3)), (.166 + .056 * t, -.002 - .04 * t, .655 - .17 * math.sin(t * 2.2))], [.024, .017, .011], .0085)
    v.pano([(.808, .216, -.08, .031, .031), (.822, .22, -.086, .034, .034), (.83, .222, -.09, .031, .031)], None, .003)
    # braço direito, dobrado para segurar o machado
    v.osso([(-.124, .002, .75), (-.178, -.018, .622), (-.172, -.092, .555)], [.038, .032, .023], .018); [v.osso([(-.146 - .013 * i, .002 - .005 * i, .69 - .03 * i), (-.17 - .009 * i, -.034, .676 - .03 * i), (-.143 - .013 * i, -.036, .668 - .03 * i)], .0075, .006) for i in range(3)]
    for t in (.25, .5, .75): c = np.array([-.178, -.018, .622]) * (1 - t) + np.array([-.172, -.092, .555]) * t; v.bola(c, .0305 - .006 * t, .004)
    return v


def _rx(t): c, s = math.cos(t), math.sin(t); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _cabeca(o):
    v = Volume(((-.085, .085), (-.1, .085), (.77, 1.012)), .0013); b = o['barba']; n = o['pontas']
    v.osso([(0, .012, .775), (0, .004, .84)], [.036, .031], .01); v.bola((0, -.004, .885), (.046, .056, .058), .01); v.bola((0, -.03, .85), (.035, .036, .034), .018)
    # testa, faces, nariz, olhos
    for s in (-1, 1):
        v.osso([(s * .006, -.0625, .8935), (s * .02, -.0625, .8985), (s * .036, -.05, .8945)], [.0052, .0062, .0045], .007); v.bola((s * .0275, -.046, .868), (.0135, .012, .011), .012)
    v.osso([(0, -.0615, .895), (0, -.072, .876), (0, -.0775, .8655)], [.005, .0062, .0076], .005); [v.bola((s * .0068, -.0695, .8635), (.0052, .0065, .0048), .004) for s in (-1, 1)]
    for s in (-1, 1):
        v.bola((s * .0185, -.069, .8835), (.0125, .0125, .0075), .006, corta=True); v.bola((s * .0185, -.0525, .8825), (.0098, .0095, .0078), .001)
        v.osso([(s * .009, -.0615, .8835), (s * .0185, -.0645, .8885), (s * .0285, -.057, .884)], .0021, .002); v.osso([(s * .01, -.0605, .8815), (s * .0185, -.062, .8768), (s * .0275, -.056, .88)], .0017, .002)
        v.osso([(s * .012, -.066, .868), (s * .022, -.0575, .853)], .0022, .004); v.bola((s * .047, .004, .875), (.006, .012, .017), .004)
    v.osso([(-.0135, -.0625, .8475), (0, -.0665, .8465), (.0135, -.0625, .8475)], .0034, .003); v.osso([(-.015, -.063, .8515), (0, -.068, .8528), (.015, -.063, .8515)], .0012, .002, corta=True)
    # bigode e barba em mechas
    for s in (-1, 1): [v.osso([(s * .003, -.07 + .001 * i, .858 - .0015 * i), (s * (.013 + .002 * i), -.0665, .8545 - .003 * i), (s * (.02 + .0025 * i), -.057, .84 - .006 * i)], [.0042, .0044, .002], .0025) for i in range(3)]
    for cam, m, L0, rb in ((0, 11, .062, .034), (1, 14, .084, .037)):   # duas camadas, a de cima mais curta
        for i in range(m):
            t = (i - (m - 1) / 2) / ((m - 1) / 2); a = t * (1.5 if cam else 1.05); f = .004 * (1 - cam); x, y = (rb + f) * math.sin(a), -.024 - (rb + f) * math.cos(a); L = L0 * b * (.62 + .38 * math.cos(t * 1.5) + .07 * math.sin(i * 2.4 + cam)); w = .0035 * math.sin(i * 2.1 + cam)
            v.osso([(x, y + .003, .853 + .022 * abs(t) ** 1.5 * cam - .012 * (1 - cam)), (x * 1.05 + w, y - .004, .842 - L * .32), (x * .85 - w, y - .005 + .005 * abs(t), .842 - L * .68), (x * .6 + w, y + .001, .842 - L)], [.0036, .0052, .0046, .0014], .0009)
    # cabelo até os ombros
    for s in (-1, 1): [v.osso([(s * (.04 - .003 * i), .0 + .012 * i, .895), (s * (.049 - .0015 * i), .006 + .012 * i, .855), (s * (.05 + .002 * math.sin(i * 2)), .002 + .013 * i, .815), (s * (.056 - .003 * i), -.004 + .014 * i, .785 + .003 * (i % 2))], [.007, .0085, .0085, .005], .003) for i in range(5)]
    v.bola((0, .026, .84), (.044, .03, .055), .008)
    # elmo: calota, borda, nasal curto e protetores das faces
    v.bola((0, .002, .915), (.053, .062, .056), .001)
    v.op(lambda X, Y, Z: np.maximum(np.abs(np.sqrt((X / .0525) ** 2 + ((Y - .002) / .0625) ** 2) - 1) * .056 - .0042, np.abs(Z - .907) - .0048), ((-.06, .06), (-.066, .07), (.9, .914)), .0015)
    for s in (-1, 1): v.osso([(s * .05, -.018, .905), (s * .0485, -.026, .878), (s * .042, -.036, .855)], [.0085, .0095, .005], .003, achata=(1, .25, 0, .38))
    v.osso([(0, -.0625, .908), (0, -.0685, .893)], [.0058, .0034], .002)
    # coroa: aro aberto para fora, florões e pontas, algumas partidas
    def topo(A): u = (A / TAU * n) % 1; i = np.floor(A / TAU * n).astype(int) % n; p = 1 - np.abs(u - .5) * 2; q = np.isin(i, o['quebradas']); return .943 + np.where(q, .012 + .006 * np.sin(A * 40), .048 * np.clip(p, 0, 1) ** 1.25)
    def aro(X, Y, Z):
        ab = 1 + 1.6 * np.clip(Z - .925, 0, 1); r = np.sqrt((X / (.0555 * ab)) ** 2 + ((Y - .002) / (.0655 * ab)) ** 2); A = np.arctan2(X, -(Y - .002)) + PI / n + TAU; return np.maximum(np.maximum(np.abs(r - 1) * .06 - .0036, .913 - Z), (Z - topo(A)) * .55)
    v.op(aro, ((-.075, .075), (-.085, .085), (.91, 1.)), .001)
    for z in (.918, .938): v.op(lambda X, Y, Z, z=z: np.sqrt((np.sqrt((X / .057) ** 2 + ((Y - .002) / .067) ** 2) * .062 - .063) ** 2 + (Z - z) ** 2) - .0028, ((-.066, .066), (-.075, .075), (z - .004, z + .004)), .001)
    for i in range(n): a = (i + .5) * TAU / n - PI / n - TAU / n * .5 + TAU / n * .5; v.bola((.06 * math.sin(a), .002 - .07 * math.cos(a), .928), .0052, .001)
    return v


def _mao(v, p, dedos, polegar, r, k=.0025):
    for d in dedos: v.osso(np.asarray(d) + p, np.linspace(r, r * .72, len(d)), k)
    v.osso(np.asarray(polegar) + p, np.linspace(r * 1.15, r * .8, len(polegar)), k * 1.6)


def _mao_erguida(o):
    v = Volume(((.17, .275), (-.15, -.06), (.8, .985)), .0013); p = np.array([.224, -.097, .872]); v.osso([(.221, -.088, .81), (.2235, -.094, .85)], [.0205, .0165], .006)
    v.caixa(p + [0, -.002, .012], (.04, .017, .044), .0075, .006); v.bola(p + [.012, -.009, .004], (.011, .008, .017), .006); v.bola(p + [-.013, -.008, .0], (.008, .007, .015), .006)
    ded = [[(x, -.002, .03), (x * 1.18, -.004 - c, .03 + L * .5), (x * 1.3, -.002 - 2.2 * c, .03 + L)] for x, L, c in ((-.0155, .036, .002), (-.0052, .043, .001), (.0052, .046, .0008), (.0152, .041, .0012))]
    _mao(v, p, ded, [(.016, -.004, .0), (.026, -.007, .016), (.0305, -.008, .032)], .0054)
    for s in range(3): v.osso([(.224 - .015, -.108, .876 + .007 * s), (.224 + .012, -.1085, .879 + .008 * s)], .0008, .002, corta=True)
    return v


def _machado(o):
    """Machado de guerra com o cabo apoiado no pedestal, e o punho que o segura."""
    x, y, L = -.176, -.112, .86; v = Volume(((-.275, -.115), (-.15, -.06), (-.004, .885)), .0016)
    v.osso([(x, y, 0), (x, y, L)], .0095, .001); [v.pano([(z, x, y, .0125, .0125), (z + .008, x, y, .0125, .0125)], None, .002) for z in (.02, .3, .42, .47, .64, .69, .835)]; v.bola((x, y, .012), (.016, .016, .014), .003); v.osso([(x, y, L - .01), (x, y, L + .018)], [.011, .002], .002)
    for i in range(16): z = .315 + .0068 * i; v.osso([(x - .0095, y - .003, z), (x, y - .0108, z + .003), (x + .0095, y - .003, z + .006)], .0024, .001)   # couro trançado
    zc = .765
    def lamina(X, Y, Z):
        u, w = -(X - x), Z - zc; fio = .083 - 1.9 * np.maximum(np.abs(w + .008) - .012, 0) ** 2 * 3; alt = .024 + .052 * np.clip(u / .075, 0, 1) ** 1.7; esp = .0105 * np.clip(1.12 - u / .085, .16, 1); return np.maximum(np.maximum(np.maximum(u - fio, -u), np.abs(w + .008 * np.clip(u / .08, 0, 1)) - alt) * .8, np.abs(Y - y) - esp)
    v.op(lamina, ((x - .095, x), (y - .014, y + .014), (zc - .095, zc + .085)), .003); v.osso([(x, y, zc + .002), (x + .032, y, zc + .004), (x + .052, y, zc - .004)], [.013, .0095, .002], .003)
    v.op(lambda X, Y, Z: np.abs(np.sqrt((X - x + .036) ** 2 + (Z - zc) ** 2) - .013) - .0022 + np.maximum(.0075 - np.abs(Y - y), 0) * 0, ((x - .055, x - .018), (y - .013, y - .006), (zc - .017, zc + .017)), .001, corta=True)
    p = np.array([x, y, .548]); v.bola(p + [.002, .018, 0], (.019, .013, .024), .006); v.osso([(-.172, -.082, .558), p + [.001, .02, .002]], [.0195, .016], .006)
    for i in range(4): z = .0165 - .0112 * i; v.osso(np.array([(-.012, .016, z), (-.0165, -.002, z), (-.006, -.0155, z - .001), (.0095, -.0135, z - .002), (.0155, -.002, z - .002)]) + p, [.0062, .0063, .006, .0056, .0048], .0018)
    v.osso(np.array([(.014, .014, .012), (.0165, -.006, .02), (.004, -.0165, .021)]) + p, [.0068, .0062, .005], .002); return v


_PRONTOS = {}
def rei(a, nome, x, y, z, h, ang):
    o = REIS[nome]
    with a.em(x, y, z, ang, h):
        for f, e, alvo, gasto, k in ((_corpo, .0027, 56000, .0017, 1.), (_cabeca, .0013, 27000, .00055, 1.3), (_mao_erguida, .0013, 5000, .0006, 1.3), (_machado, .0016, 8000, .0008, 1.)):
            V, F = f(o).malha(); V, C = pedra_antiga(V, F, e, PEDRA, o['sem'], gasto, .5, k); V, F, C = reduzir(V, F, C, alvo); a.add('reboco', V, F, C, organico=True)


def pedestal(a, x, y, h, sem, ang):
    """Rocha viva que sobe da água, com camadas e quinas de fratura; em cima, dois degraus lavrados."""
    v = Volume(((-.115, .115), (-.12, .12), (-.05, h)), .0021); rg = np.random.default_rng(sem)
    v.op(lambda X, Y, Z: np.maximum(np.maximum(np.abs(X) - .05 - .026 * np.clip(1 - Z / h, 0, 1) ** 1.6, np.abs(Y) - .05 - .03 * np.clip(1 - Z / h, 0, 1) ** 1.6), Z - h + .013))
    for _ in range(13):
        t = rg.uniform(0, TAU); n = np.array([math.cos(t), math.sin(t), rg.uniform(.05, .5)]); n /= np.linalg.norm(n); q = rg.uniform(.056, .072); v.op(lambda X, Y, Z, n=n, q=q: -(n[0] * X + n[1] * Y + n[2] * (Z - h * .3) - q), None, .001, corta=True)
    for _ in range(9): t = rg.uniform(0, TAU); v.caixa((.068 * math.cos(t), .068 * math.sin(t), rg.uniform(-.02, h * .45)), rg.uniform(.02, .05, 3) * [1, 1, 1.1], .003, .002, _rx(rg.uniform(-.4, .4)))
    V, F = v.malha(); N = normais(V, F); lat = suave(np.abs(N[:, 2]), .8, .4) * suave(V[:, 2], h - .013, h - .02); cr = fbm(V * 26, 4, sem, crista=True) - 1.
    V = V + N * ((.0042 * cr + .0022 * np.sign(np.sin(V[:, 2] * 420 + 4 * fbm(V * 12, 2, sem)))) * lat)[:, None]; q = concavidade(V, F, .0021); N = normais(V, F); n1 = fbm(V * 22, 3, sem + 2); C = misto(0x857d6c, 0x55504a, np.clip(.4 + .45 * n1 + .5 * suave(q, .05, .5), 0, 1)); C = misto(C, 0x5f6c34, .75 * suave(N[:, 2], .35, .85) * suave(n1, -.4, .3)); C = misto(C, 0x2f342c, .8 * suave(V[:, 2], .012, .001))   # faixa molhada
    with a.em(x, y, 0, ang): V, F, C = reduzir(V, F, C, 15000); a.add('rocha', V, F, C, organico=True)
    with a.em(x, y, h - .014, ang):
        for w, z, e, k in ((.106, 0, .0085, .92), (.096, .0085, .0065, 1.)):
            n = 6
            for i in range(n):
                for sg in (-1, 1): a.caixa('reboco', a.tom(np.clip(lin(PEDRA) * k * .9, 0, 1), .12), -w / 2 + w * (i + .5) / n, sg * (w / 2 - .007), z - .002, w / n * .985, .014 + a.r(-.0008, .0008), e + .002, bisel=.0008); a.caixa('reboco', a.tom(np.clip(lin(PEDRA) * k * .9, 0, 1), .12), sg * (w / 2 - .007), -w / 2 + .014 + (w - .028) * (i + .5) / n, z - .002, .014 + a.r(-.0008, .0008), (w - .028) / n * .985, e + .002, bisel=.0008)
            a.caixa('calcamento', np.clip(lin(PEDRA) * .8, 0, 1), 0, 0, z, w - .024, w - .024, e - .0004, bisel=0)


def garganta(a, c, s):
    """Um lado da garganta: parede em colunas e bancadas, com saliências, até o alto coberto de mata, que volta ao relevo."""
    ns, nf, nt = 300, 74, 40; Y = np.linspace(-1.5, 1.5, ns + 1)[:, None]; v = np.linspace(0, 1, nf + 1)[None]; u = np.linspace(0, 1, nt + 1)[None, 1:]; fim = suave(np.abs(Y), 1.5, .95); g = 7 if s > 0 else 23
    rio = .126 + .08 * np.exp(-(Y / .4) ** 2) + .022 * fbm(xyz(Y * 3.2, g, 1), 3, g) + .05 * (1 - fim)
    H = (.31 + .06 * fbm(xyz(Y * 2.3, g, 4), 3, g + 3) - .03 * np.exp(-(Y / .2) ** 2)) * fim ** 1.3 + .004
    # quedas verticais e ravinas
    rav = np.clip(fbm(xyz(Y * 4.5, g, 9), 3, g + 6, crista=True) - 1.15, 0, .5) * .16
    Z = -.03 + (H + .03) * v; bat = .02 + .085 * v ** 1.3; X = rio + bat * (1 + .8 * fbm(xyz(Y * 5, v * 1.2, g), 2, g + 1)) + rav * (.25 + .75 * v)
    col = fbm(xyz(Y * 17, Z * 3.2, g), 4, g + 11, crista=True) - .95; deg = Z * 24 + .9 * fbm(xyz(Y * 4, Z * 3, g + 2), 3, g + 2); ban = deg - np.floor(deg); X = X - .02 * col * suave(v, .0, .1) + .017 * (suave(ban, .0, .16) - ban) + .006 * fbm(xyz(Y * 60, Z * 45, g), 3, g + 14)
    X0, Z0 = X[:, -1:], Z[:, -1:]; lar = .85; liso = lambda q: np.convolve(np.pad(q[:, 0], 24, 'edge'), np.hanning(49) / np.hanning(49).sum(), 'valid')[:, None]; k = suave(u, 0, .22); X0, Z0 = X0 * (1 - k) + liso(X0) * k, Z0 * (1 - k) + liso(Z0) * k; XT = X0 + (u ** 1.25) * lar; q = fbm(xyz(XT * 5, Y * 5, g), 4, g + 17); al = Z0 + (.045 * u + .045 * q * suave(u, 0, .25)) * fim; rot = .26; wx = XT * s * math.cos(rot) - Y * math.sin(rot); wy = XT * s * math.sin(rot) + Y * math.cos(rot); T = 2.5 * np.maximum(c.terreno(wx, wy), 0) + .002; w = suave(u, .3, .96); ZT = al * (1 - w) + T * w - .016 * suave(u, .95, 1.)
    XX, ZZ = np.c_[X, XT], np.c_[Z, ZT]; YY = np.broadcast_to(Y, XX.shape) + np.c_[.012 * fbm(xyz(Y * 14, Z * 14, g), 2, g + 19), 0 * XT]
    P = np.stack([s * XX, YY, ZZ], -1); m = XX.shape[1]; i, j = (k.ravel() for k in np.meshgrid(np.arange(ns), np.arange(m - 1), indexing='ij')); F = np.c_[i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j]; F = F if s < 0 else F[:, ::-1]; V = P.reshape(-1, 3); N = normais(V, F); 
    if N[:, 2].mean() < 0: F = F[:, ::-1]; N = -N
    n1, n2 = fbm(V * 7, 3, g + 22), fbm(V * [30, 30, 4], 3, g + 25); q = concavidade(V, F, .008, 3); C = misto(0x77705f, 0x46433e, np.clip(.45 + .5 * n1, 0, 1)); C = misto(C, 0xa5937a, .55 * suave(n1 - .4 * n2, .25, .75)); C = misto(C, 0x2f2e2b, .55 * suave(n2, .1, .8) + .35 * suave(q, .05, .5)); rel = suave(N[:, 2], .5, .8) * suave(fbm(V * 11, 3, g + 28), -.55, .1); C = misto(C, misto(0x55652f, 0x707a3e, suave(n1, -.4, .4)), rel); C = misto(C, 0x262b25, .8 * suave(V[:, 2], .014, .002))
    a.add('rocha', V, F, np.clip(C, 0, 1), organico=True)
    # pinheiros e bétulas: densos no alto, agarrados às saliências na parede
    G = N.reshape(P.shape); ps, pb = [], []
    for _ in range(1500): i, j = int(a.r(8, ns - 8)), int(nf + 2 + a.r(0, 1) ** .8 * (nt - 5)); (ps if G[i, j, 2] > .6 else pb).append((*(P[i, j] + [a.r(-.006, .006), a.r(-.006, .006), -.002]), a.r(.026, .046)))
    par = [(i, j) for i in range(8, ns - 8) for j in range(8, nf) if G[i, j, 2] > .42]; a.rng.shuffle(par)
    a.arvores(ps, ('pinheiro', 'pinheiro', 'abeto', 'betula')); a.arvores([(*(P[i, j] - [0, 0, .002]), a.r(.012, .024)) for i, j in par[:260]], ('arbusto', 'pinheiro', 'betula', 'arbusto'))
    # blocos caídos no pé da parede
    a.rochas([(s * float(rio[k, 0] + a.r(-.012, .012)), float(Y[k, 0]), -.012, a.r(.008, .026)) for k in a.rng.integers(20, ns - 20, 70)], 0x5f5a50)


def argonath(c):
    a = c.atelie(1340); alt = .068
    with a.em(ang=.26):
        for s, nome, sem in ((-1, 'isildur', 5), (1, 'anarion', 8)):
            pedestal(a, s * .156, 0, alt, sem, s * .05); rei(a, nome, s * .156, -.002, alt, .235, PI - s * .07); garganta(a, c, s)
            a.rochas([(s * a.r(.1, .2), a.r(-.13, .13), -.008, a.r(.006, .016)) for _ in range(12)], 0x55514a)
            a.add('veu', *_espuma(s * .156, 0, .076, .094), organico=False)
        # três barcos cinzentos de Lórien descendo o rio, como os da Sociedade
        [a.navio(x, y, .0005, g, .017, 'elfico', 0xd8d2bc, 0x8f9499, velas=False) for x, y, g in ((.012, .17, -1.6), (-.016, .215, -1.5), (.014, .262, -1.62))]
    return a


def _espuma(x, y, r0, r1, n=40):
    """Anel claro onde a corrente bate no pedestal."""
    t = np.arange(n) * TAU / n; k = np.arange(n); j = (k + 1) % n; w = 1 + .1 * np.sin(t * 5) + .06 * np.sin(t * 11 + 1); V = np.r_[np.c_[x + r0 * np.cos(t) * .95, y + r0 * np.sin(t) * .95, np.full(n, .0016)], np.c_[x + r1 * w * np.cos(t), y + r1 * w * np.sin(t), np.full(n, .0014)]]
    return V, np.c_[k, k + n, j + n, j], np.r_[np.tile([.86, .92, .93, .42], (n, 1)), np.tile([.8, .9, .92, 0.], (n, 1))]
