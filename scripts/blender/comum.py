"""Contexto de cada sítio e conjuntos que se repetem: fundação sobre o relevo, bairros, recintos."""
import math
import numpy as np
from atelie import Atelie, lin, misto, suave, fbm, ruido, xyz, mat4, TAU

RELVA, RELVA_SECA, TERRA, ROCHA = 0x6d8040, 0x8a8a4c, 0x6d5c41, 0x7b7568


# Encostas das fundações: (espécies, plantas por km²), de acordo com src/core/entornos.ts.
MATA = {
    'minas-anor': (('pinheiro', 'carvalho', 'arbusto', 'arbusto'), 420), 'minas-ithil': (('cedro', 'cipreste', 'oliveira', 'arbusto'), 480), ('minas-ithil', 'morgul'): (('morta', 'arbusto'), 70), 'osgiliath': (('carvalho', 'salgueiro', 'arbusto'), 160),
    'annuminas': (('pinheiro', 'betula', 'arbusto'), 420), 'fornost': (('arbusto', 'arbusto', 'carvalho', 'betula'), 170), 'ost-in-edhil': (('azevinho',), 420), 'carn-dum': (('morta',), 30), 'barad-dur': (('arbusto',), 0), 'angband': (('morta',), 0), 'edoras': (('arbusto', 'carvalho'), 60),
    'erebor': (('pinheiro', 'pinheiro', 'abeto', 'arbusto'), 420), ('erebor', 'smaug'): (('morta',), 40), ('erebor', 'abandonado'): (('morta',), 40), 'saloes-thranduil': (('faia', 'faia', 'carvalho', 'abeto'), 1000), 'abismo-de-helm': (('pinheiro', 'abeto', 'arbusto'), 300),
    'tirion': (('nevada', 'faia', 'cipreste', 'perene'), 300), 'valmar': (('laburno', 'faia', 'perene'), 220), 'caras-galadhon': (('arbusto',), 25), 'mithlond': (('betula', 'arbusto'), 300),
    'imladris': (('pinheiro', 'faia', 'carvalho', 'pinheiro'), 900), 'vila-dos-hobbits': (('carvalho', 'pomar', 'arbusto'), 120), 'isengard': (('arbusto', 'carvalho'), 60), ('isengard', 'saruman'): (('morta', 'arbusto'), 40), 'bri': (('carvalho', 'arbusto', 'faia'), 150),
    'valle': (('arbusto', 'carvalho', 'betula'), 160), ('valle', 'ruina'): (('morta', 'arbusto'), 70), 'amon-sul': (('arbusto', 'arbusto', 'betula'), 200), 'dol-guldur': (('morta',), 110), ('dol-guldur', 'ruina'): (('morta', 'arbusto'), 110), 'vinyamar': (('betula', 'pinheiro', 'arbusto'), 220), 'himring': (('arbusto',), 40)}


class Contexto:
    def __init__(s, d, b, chao, dump, sitio):
        s.d, s.b, s.dump, s.sitio, s.fase, s.id = d, b, dump, sitio, sitio.fase, d['id']; s.Z, s.R = chao; s.h = d['h']; s.folga = sitio.folga

    def terreno(s, x, y):
        """Relevo relativo ao assentamento, sem exagero (bilinear)."""
        L = len(s.Z); u = np.clip((np.asarray(x, float) / s.R + 1) / 2 * (L - 1), 0, L - 1.001); v = np.clip((np.asarray(y, float) / s.R + 1) / 2 * (L - 1), 0, L - 1.001); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
        return (s.Z[j, i] * (1 - u) + s.Z[j, i + 1] * u) * (1 - v) + (s.Z[j + 1, i] * (1 - u) + s.Z[j + 1, i + 1] * u) * v

    def atelie(s, semente=1):
        a = Atelie(semente, s.sitio.escala); a.sitio = s.id; return a

    def fundacao(s, a, rx, ry=None, larg=.4, relva=RELVA, rocha=ROCHA, nome='Base', na=112, nr=22, rug=.035, borda=.06, cx=0., cy=0., topo=None, planta=None):
        """Platô que desce até o relevo do atlas e some nele por transparência. Estica com o exagero (nó Base)."""
        ry = ry or rx
        with a.grupo(nome):
            an = np.arange(na) * TAU / na; ca, sa = np.cos(an), np.sin(an); lob = 1 + borda * fbm(xyz(ca * 1.6, sa * 1.6, 3.1), 3, 5)
            R0 = (rx * ry / np.hypot(ry * ca, rx * sa) if planta is None else planta(an)) * lob; t = np.linspace(0, 1, nr + 1); r = R0 * .55 + np.where(t[:, None] < .2, t[:, None] / .2 * R0 * .45, R0 * .45 + (t[:, None] - .2) / .8 * larg * (1 + .25 * fbm(xyz(ca * 2, sa * 2, 9), 2, 8)))
            X, Y = cx + r * ca, cy + r * sa; T = s.terreno(X, Y); q = suave(np.broadcast_to(t[:, None], X.shape), .2, .82)
            fr = fbm(xyz(X * 5.5, Y * 5.5, 0), 5, 21, crista=True) - .9; meio = np.sin(np.pi * np.clip((t[:, None] - .2) / .75, 0, 1)); Z = (T + .0025) * q - .002 * (1 - q) + rug * meio * fr * np.clip(np.abs(T) * 9 + .12, 0, 1); Z = np.where(t[:, None] > .22, np.maximum(Z, T + .003), Z); Z[-1] = T[-1] - .012; Z[-2] = T[-2] - .001
            dz = np.abs(np.gradient(Z, axis=0)) * 2.2 / np.maximum(np.abs(np.gradient(r, axis=0)), 1e-6); pe = suave(dz + .1 * fr, .45, 1.0); n = fbm(xyz(X * 9, Y * 9, 4), 3, 2)
            C = misto(relva, TERRA, np.clip(.22 + .3 * n, 0, .6)) * (1 - pe[..., None]) + misto(rocha, 0x57524a, np.clip(.4 + .5 * n, 0, 1)) * pe[..., None]; tt = np.broadcast_to(t[:, None], X.shape); A = np.maximum(1 - suave(tt, .26, .9), pe * (1 - suave(tt, .82, .97)))
            i, j = (g.ravel() for g in np.meshgrid(np.arange(nr), np.arange(na), indexing='ij')); k = (j + 1) % na
            a.add('solo', np.stack([X, Y, Z], -1).reshape(-1, 3), np.c_[i * na + j, i * na + na + j, i * na + na + k, i * na + k], np.c_[C.reshape(-1, 3), A.ravel()], organico=True)

            # vegetação da encosta: densa nos trechos suaves, rala na rocha
            esp, dens = MATA.get((s.id, s.fase), MATA.get(s.id, (('arbusto', 'carvalho'), 90))); area = float(np.sum(np.hypot(*np.diff(np.stack([X, Y]), axis=1)) * np.hypot(*(np.roll(np.stack([X, Y]), -1, 2) - np.stack([X, Y])))[:-1])); ps = []
            for _ in range(int(dens * area * 1.6)):
                f, g = 4.6 + a.rng.random() ** .8 * (nr - 5.7), a.rng.random() * na; i0, j0 = int(f), int(g); u, w = f - i0, g - j0; b = lambda Q: (Q[i0, j0] * (1 - w) + Q[i0, (j0 + 1) % na] * w) * (1 - u) + (Q[i0 + 1, j0] * (1 - w) + Q[i0 + 1, (j0 + 1) % na] * w) * u
                if a.rng.random() < 1 - .85 * b(pe) and math.sin(b(n) * 5 + f * .4) > -.45: ps.append((b(X), b(Y), b(Z) - .0015, a.r(.024, .045)))
            a.arvores(ps, esp)

    def pontos(s, nome):
        """Matriz do nó de mesmo nome na planta original."""
        n = next(n for n in s.d['nos'] if n['nome'] == nome); return np.array(n['matriz']).reshape(4, 4).T

    def malha(s, no):
        g = s.d['geos'][no['geo']]; f = lambda r, t='<f4': np.frombuffer(s.b, t, r[1], r[0])
        return f(g['pos']).reshape(-1, 3).astype(float), (f(g['idx'], '<u4').reshape(-1, 3).astype(int) if g.get('idx') else None)


def elipse(rx, ry, n, a0=0., a1=TAU, cx=0., cy=0., fecha=False):
    t = np.linspace(a0, a1, n, endpoint=fecha); return [(cx + rx * math.cos(q), cy + ry * math.sin(q)) for q in t]


def piso(a, mat, cor, rx, ry, z, esp=.004, n=64, cx=0., cy=0., var=.12):
    """Chão com manchas; malha densa o bastante para receber a oclusão dos edifícios."""
    a.relevo(lambda X, Y: np.full(X.shape, z), lambda X, Y, Z, g: lin(cor) * (1 + var * fbm(xyz(X * 14 / a.escala, Y * 14 / a.escala, 1), 3, 3))[..., None], rx, n, 18, 0, mat, 1, cx, cy, ry / rx)
    a.torno(mat, lin(cor) * .8, [(rx, z - esp), (rx, z)], n, cx, cy, 0, tampa=False, sy=ry / rx)


def patamar(a, x, y, rx, ry, z0, z1, cor=0xcfc6b3, mat='cantaria', cor_piso=0xb7ad97, mat_piso='calcamento', n=56, contra=24, talude=1.05):
    a.torno(mat, cor, [(rx * talude, z0), (rx, z1 - (z1 - z0) * .1), (rx * 1.012, z1 - (z1 - z0) * .08), (rx * 1.012, z1)], n, x, y, 0, tampa=False, sy=ry / rx); piso(a, mat_piso, cor_piso, rx * 1.012, ry * 1.012, z1, .0005, n, x, y)
    if contra:
        for i in range(contra): q = (i + .5) * TAU / contra; a.caixa(mat, cor, x + rx * math.cos(q) * 1.01, y + ry * math.sin(q) * 1.01, z0, (z1 - z0) * .22, (z1 - z0) * .34, (z1 - z0) * .86, math.atan2(math.sin(q) / ry, math.cos(q) / rx) + math.pi / 2, afina=.8)


ESTILOS = dict(
    gondor=dict(parede=0xe6dec9, telha=0x5b6870, soco=0xa59d8c, estilo='arco', alt=.5, moldura=0xd2c7ae),
    norte=dict(parede=0xc9c0ab, telha=0x4e5a60, soco=0x7f7869, estilo='reta', alt=.62, mat='rustica', moldura=0xb9ae96),
    elfos=dict(parede=0xefe8d6, telha=0x557a72, soco=0xc4bba5, estilo='ogiva', alt=.72, curva=.32, chamine=False, moldura=0xf5efdf),
    cinza=dict(parede=0xd9d9d2, telha=0x566a75, soco=0xa3a49d, estilo='ogiva', alt=.72, curva=.3, chamine=False, moldura=0xe8e8e0),
    aman=dict(parede=0xf6f2e6, telha=0xb9c4bf, soco=0xdcd6c6, estilo='ogiva', alt=.62, curva=.3, chamine=False, moldura=0xffffff),
    valmar=dict(parede=0xf3ead2, telha=0xc09a4e, soco=0xd9cdb0, estilo='arco', alt=.55, curva=.22, chamine=False, moldura=0xfff6df),
    rohan=dict(parede=0x7a5836, telha=0xb7924e, soco=0x8a8272, estilo='reta', alt=.95, mat='madeira', mat_teto='palha', curva=.12, moldura=0x5a3d24, enxaimel=0x4c3420),
    sombrio=dict(parede=0x6a6a72, telha=0x474952, soco=0x55555c, estilo='ogiva', alt=.8, mat='rustica', moldura=0x5a5a60, chamine=False))


def casas(a, lista, estilo='gondor', andares=(1, 2, 3), prop=(1.0, 1.75), **extra):
    """lista: (x, y, z, ang, tamanho). Doze variações do estilo, repetidas com tons próprios."""
    g = {}
    for p in lista: g.setdefault(int(a.rng.integers(0, 12)), []).append(p)
    for k, ps in g.items():
        def f(m, k=k):
            e = dict(ESTILOS[estilo]); e.update(extra); w = prop[0] + (prop[1] - prop[0]) * ((k * 5) % 12) / 11; an = andares[k % len(andares)]; dd = .82 + .04 * (k % 4)
            m.casa(0, 0, 0, w, dd, .42 * an, teto=e.pop('teto', 'duas' if k % 3 else 'quatro'), andar=.42, **e)
            if k % 4 == 1 and estilo != 'rohan':   # ala lateral mais baixa
                e2 = dict(ESTILOS[estilo]); e2.update(extra); e2.update(chamine=False); m.casa(w * .5, dd * .42, 0, .7, .8, .36 * max(1, an - 1), math.pi / 2, teto=e2.pop('teto', 'duas'), andar=.42, **e2)
        a.carimbar(('casa', estilo, k, str(sorted(extra.items()))), f, [mat4(p[0], p[1], p[2], p[3], p[4]) for p in ps], [np.full(3, a.r(.88, 1.1)) * [a.r(.97, 1.03), 1, a.r(.95, 1.03)] for _ in ps])


def anel_de_casas(a, r, z, tam, sy=1., cx=0., cy=0., livre=lambda x, y: True, folga=1.5, dentro=1, a0=0., a1=TAU):
    """Casas ao longo de um anel, de fachada para a rua."""
    L = (a1 - a0) * r * (1 + sy) / 2; n = max(1, int(L / (tam * folga))); out = []
    for i in range(n):
        q = a0 + (i + a.r(.3, .7)) * (a1 - a0) / n; rr = r + a.r(-.12, .12) * tam; x, y = cx + rr * math.cos(q), cy + rr * sy * math.sin(q)
        if a.r() < .07 or not livre(x, y): continue
        out.append((x, y, z(x, y) if callable(z) else z, math.atan2(math.sin(q) / sy, math.cos(q)) - math.pi / 2 * dentro + a.r(-.07, .07), tam * a.r(.82, 1.12)))
    return out


def recinto(a, rx, ry, z, h, esp, cor, n=20, portas=(), torres=None, tr=2.0, th=1.45, cx=0., cy=0., queda=None, vao=None, a0=0., **k):
    """Muralha elíptica com torres nos vértices; portas: ângulos (rad) deixados livres para portais."""
    kt = {q: k.pop(q) for q in ('teto', 'telha', 'luz', 'janela', 'mat_teto', 'altura_teto', 'ouro') if q in k}; vao = vao or h * 1.6; P = []; torres = n if torres is None else torres
    dif = lambda x, y: abs(math.atan2(math.sin(x - y), math.cos(x - y)))
    lim = sorted((p % TAU) for p in portas); trechos = [(a0, a0 + TAU)] if not lim else [(lim[i], lim[(i + 1) % len(lim)] + (TAU if i == len(lim) - 1 else 0)) for i in range(len(lim))]
    for b, e in trechos:
        g = vao / ((rx + ry) / 2) if lim else 0; m = max(2, round(n * (e - b) / TAU)); pts = [(cx + rx * math.cos(q), cy + ry * math.sin(q)) for q in np.linspace(b + g, e - g, m + 1)]
        # exterior à direita do sentido: percorre o anel em sentido anti-horário
        a.muralha(pts, z, h, esp, cor, queda=queda, **k)
        passo = max(1, round(m / max(1, torres * (e - b) / TAU)))
        for i in range(0, m if not lim else m + 1, passo):
            q = 1. if queda is None else max(.25, queda(i)); mk = dict(kt)
            if q < .98: mk['teto'] = 'nada'
            a.torre(*pts[i], z - h * .04, esp * tr / 2, h * th * q, cor, mat=k.get('mat', 'cantaria'), **mk)


def rampa(a, pts, larg, cor=0x9c9078, mat='calcamento', lados=None):
    """Caminho por pontos (x, y, z), com bordas."""
    P = np.asarray(pts, float); d = np.gradient(P[:, :2], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.c_[-d[:, 1], d[:, 0]] * larg / 2; k = len(P); i = np.arange(k - 1); e = np.zeros(k)
    a.add(mat, np.r_[np.c_[P[:, :2] - n, P[:, 2]], np.c_[P[:, :2] + n, P[:, 2]]], np.c_[i, i + 1, i + 1 + k, i + k], cor)
    if lados:
        for sg in (-1, 1): Q = P[:, :2] + sg * n; a.muralha([(x, y, z - lados * .6) for (x, y), z in zip(Q[::1] if sg < 0 else Q[::-1], P[:, 2] if sg < 0 else P[::-1, 2])], 0, lados * 1.3, larg * .07, np.clip(lin(cor) * 1.15, 0, 1), m=lados * .3, seteiras=False, contraforte=False, talude=1.05) if False else [a.caixa('rustica', np.clip(lin(cor) * 1.1, 0, 1), *(Q[j] + Q[j + 1]) / 2, min(P[j, 2], P[j + 1, 2]) - lados * .5, np.linalg.norm(Q[j + 1] - Q[j]) * 1.04, larg * .07, lados * 1.2 + abs(P[j + 1, 2] - P[j, 2]), math.atan2(*(Q[j + 1] - Q[j])[::-1]), bisel=0) for j in range(k - 1)]


def penhascos(a, pts, esc, cor=ROCHA, n=3):
    """Agulhas e lajes de rocha em volta de pontos (x, y, z, tamanho)."""
    a.rochas([(x + a.r(-.4, .4) * t, y + a.r(-.4, .4) * t, z - t * .15, t * a.r(.35, .6), t * a.r(.3, .55), t * a.r(.6, 1.25) * esc, a.r(0, TAU)) for x, y, z, t in pts for _ in range(n)], cor)
