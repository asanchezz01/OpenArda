"""Refaz em alta definição os sítios cuja planta já era boa: lê a planta exportada do aplicativo e troca cada
peça simples por outra modelada (cantaria chanfrada, colunas, cúpulas com nervuras, copas, rochas, ciprestes).
As fases são fundidas em um só arquivo; o que muda entre elas vai para nós "se:fase|fase"."""
import colorsys, hashlib, json, math
import numpy as np
from atelie import ICO, ROCHAS, _CH, _CX_F, _CX_V, lin, misto, suave, fbm, xyz, mat4, TAU
from comum import Contexto

GUARDADOS = {'Base', 'Mar', 'Relevo', 'Pontos no relevo', 'Fecho da colina', 'Amon Gwareth', 'Escadaria'}
MAPA = dict(pedra='cantaria', cal='reboco', telha='telha', madeira='madeira', rocha='rocha')
srgb = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)


def material_de(m, forma):
    """Material do ateliê pela textura, pelo nome ou pela cor do original."""
    if m.get('emissao') and m.get('forca', 1) > .05 and m.get('mapa') not in MAPA: return 'luz' if ((m['emissao'] >> 16) & 255) > (m['emissao'] & 255) + 20 else 'luzfria'
    if m.get('emissao') and m.get('mapa') in ('cal', 'pedra'): return 'claro'
    if m.get('transparente') and m.get('porVertice') and m['tipo'] == 'MeshStandardMaterial': return 'solo'
    if m.get('transparente') or m.get('tipo') == 'MeshBasicMaterial' and m.get('opacidade', 1) < 1: return 'veu'
    if m.get('mapa') in MAPA: return MAPA[m['mapa']]
    n = m.get('nome') or ''; r, g, b = ((m.get('cor') or 0) >> k & 255 for k in (16, 8, 0)); h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255); h *= 360
    if n == 'sombra': return 'vao'
    if n == 'bronze': return 'metal'
    if n in ('moldura', 'azul'): return 'cantaria'
    if m.get('lado') == 2 and l > .5: return 'tecido'
    if m.get('porVertice'): return 'terreno'
    if 62 < h < 160 and s > .12 and l < .6: return 'relva'
    if 34 < h < 50 and s > .45 and .3 < l < .75: return 'metal'
    if l < .22: return 'vao' if forma == 'caixa' or l < .11 else 'polido'
    if 170 < h < 205 and s > .15: return 'agua'
    if 205 <= h < 235 and s > .3: return 'telha'
    if 15 < h < 42 and l < .5 and s > .22: return 'madeira'
    if .3 < l < .55 and .1 < s <= .22 and 15 < h < 50 and forma == 'outra': return 'rocha'
    return 'cantaria' if l > .7 or s < .12 else 'reboco'


def plantar(a, cen, nome, m):
    """Copa esférica da planta original: vira uma árvore da biblioteca, com o pé onde estaria o do tronco."""
    r = np.linalg.norm(cen[:, :3, 0], axis=1); rz = np.linalg.norm(cen[:, :3, 2], axis=1); clara = min((m.get('cor') or 0) >> 16 & 255, (m.get('cor') or 0) & 255) > 200
    a.arvores([(*C[:2, 3], C[2, 3] - 1.45 * z, 2.7 * max(z, q * .8) / .74) for C, q, z in zip(cen, r, rz)], ('nevada',) if clara else ESPECIES_DO_SITIO.get(a.sitio, 'folhosa'))


ESPECIES_DO_SITIO = {'menegroth': ('faia', 'faia', 'azevinho', 'carvalho'), 'eldalonde': ('perene', 'nevada', 'perene', 'laburno'), 'hyarastorni': ('laburno', 'laburno', 'carvalho'), 'andunie': ('betula', 'carvalho', 'faia'), 'avallone': ('perene', 'cipreste', 'nevada'),
                     'khazad-dum': ('azevinho',), 'nargothrond': ('carvalho', 'faia', 'pinheiro'), 'armenelos': ('carvalho', 'faia', 'cipreste', 'laburno'), 'romenna': ('pinheiro', 'carvalho', 'cipreste'), 'nindamos': ('salgueiro', 'arbusto'), 'noirinan': ('cipreste',), 'emerie': ('carvalho', 'faia')}


def _rocha(k):
    def f(a):
        V, F = ROCHAS[k]; V = (V - (V.max(0) + V.min(0)) / 2) / ((V.max(0) - V.min(0)) / 2) * 1.04; a.add('rocha', V, F, (1., 1., 1.), organico=True)
    return f


def _coluna(m): m.torno('cantaria', (1., 1., 1.), [(1.28, 0), (1.28, .035), (1.1, .05), (1.0, .08), (.98, .4), (.86, .885), (1.02, .9), (.95, .915), (1.28, .955), (1.28, 1)], 14)
def _cilindro(mat, n): return lambda m: m.torno(mat, (1., 1., 1.), [(1, 0), (1, 1)], n)
def _tambor(mat, n): return lambda m: m.torno(mat, (1., 1., 1.), [(1.012, 0), (1.012, .06), (.992, .07), (.992, .9), (1.018, .91), (1.018, .985), (1.008, 1)], n)
def _cone(mat, n): return lambda m: m.torno(mat, (1., 1., 1.), [(.96, -.02), (1.05, 0), (.7, .23), (.34, .6), (.04, 1)], n, liso=True)
def _cupula(mat): return lambda m: (m.torno(mat, (1., 1., 1.), [(math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi / 2, 10)], 28, liso=True, tampa=False), m.torno(mat, (.9, .9, .9), [(1.06, -.03), (1.06, .05), (1., .05)], 28, tampa=False), [m.tubo(mat, (.74, .74, .74), [(1.006 * math.cos(t) * math.cos(q), 1.006 * math.cos(t) * math.sin(q), 1.006 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 6)], .02, 4) for q in np.arange(10) * TAU / 10])


def caixas(a, mat, G, C, limite=2600):
    """Muitas caixas de uma vez: chanfro constante nas maiores, arestas vivas nas miúdas. G: n×4×4 (cubo unitário centrado)."""
    A = G[:, :3, :3]; dim = np.linalg.norm(A, axis=1); R = A / np.maximum(dim, 1e-9)[:, None, :]; R[np.linalg.det(R) < 0, :, 0] *= -1; ordem = np.argsort(-np.sort(dim, 1)[:, 1]); fino = dim.min(1); alvo = np.zeros(len(G), bool); alvo[ordem[:limite]] = True; alvo &= (fino > .0012 * a.escala) & (mat not in ('vao', 'agua', 'luz', 'luzfria', 'veu'))
    sg, rc, Q, T = _CH; o = G[:, :3, 3]
    if alvo.any():
        i = np.flatnonzero(alvo); b = np.minimum(fino[i] * .16, .0042 * a.escala)[:, None, None]; V = sg[None] * (dim[i][:, None] / 2 - rc[None] * b); V = np.einsum('nij,nvj->nvi', R[i], V) + o[i][:, None]; k = np.arange(len(i))[:, None, None] * V.shape[1]; c = np.repeat(C[i], V.shape[1], 0)
        a.add(mat, V.reshape(-1, 3), (Q[None] + k).reshape(-1, 4), c); a.add(mat, V.reshape(-1, 3), (T[None] + k).reshape(-1, 3), c)
    if (~alvo).any():
        i = np.flatnonzero(~alvo); V = (_CX_V - [0, 0, .5])[None] * dim[i][:, None]; V = np.einsum('nij,nvj->nvi', R[i], V) + o[i][:, None]; F = np.r_[_CX_F, [[3, 2, 1, 0]]] if len(i) < 1500 else _CX_F; a.add(mat, V.reshape(-1, 3), (F[None] + np.arange(len(i))[:, None, None] * 8).reshape(-1, 4), np.repeat(C[i], 8, 0))


def peca(a, geo, V, Fi, cv, m, Ms, C, c, no):
    """Emite as instâncias de uma geometria com um material. Ms: matrizes no espaço do nó; C: cor linear de cada uma."""
    t, nome = geo['tipo'][:-8], geo.get('nome') or ''; lo, hi = V.min(0), V.max(0); dim = hi - lo; n = len(Ms); forma = {'Box': 'caixa', 'Cylinder': 'cilindro', 'Cone': 'cone', 'Icosahedron': 'copa', 'Dodecahedron': 'copa', 'Sphere': 'cupula'}.get(t, 'outra'); mat = material_de(m, forma); un = Ms @ mat4_t((lo + hi) / 2) @ np.diag([*np.where(dim > 1e-9, dim, 1), 1.]); esc = np.linalg.norm(un[:, :3, :3], axis=1); tons = C * a.rng.uniform(.93, 1.07, (n, 1))
    if mat == 'veu':
        cor = np.c_[np.ones((len(V), 3)) if cv is None else cv[:, :3], np.full(len(V), m.get('opacidade', 1) * .5)]; return [a.add('veu', V @ M[:3, :3].T + M[:3, 3], Fi, cor * [*k, 1], np.zeros((len(V), 2))) for M, k in zip(Ms, C)]
    if mat == 'solo':
        cor = np.c_[cv[:, :3] * lin(m.get('cor') or 0xffffff), cv[:, 3] if cv.shape[1] > 3 else np.ones(len(cv))]; cor[:, :3] *= 1 + .2 * fbm(V * 9 / a.escala, 4)[:, None]; return [a.add('solo', V @ M[:3, :3].T + M[:3, 3], Fi, np.clip(cor, 0, 1), organico=True) for M in Ms]
    if forma == 'caixa' and nome != 'Contraventamento': return caixas(a, mat if mat != 'terreno' else 'rocha', un, tons)
    base = Ms @ mat4_t([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) @ np.diag([dim[0] / 2, dim[1] / 2, dim[2], 1.])
    if t == 'Cylinder' and abs(dim[0] - 2) < .06 and abs(dim[1] - 2) < .06 and nome != 'casco':
        r, h = esc[:, 0] / 2, esc[:, 2]; fina = (h > 3.2 * r) & (h > .004 * a.escala)
        for sel, tipo in ((fina, 1), (~fina, 0)):
            if not sel.any(): continue
            if tipo and mat in ('cantaria', 'claro'): a.carimbar('coluna', _coluna, base[sel], tons[sel]); continue
            grande = r > .02 * a.escala
            for s2, g in ((sel & grande, True), (sel & ~grande, False)):
                if s2.any(): q = (64 if s2.sum() < 60 else 28) if g else 16 if s2.sum() < 900 and not tipo else 9; a.carimbar((mat, 'cil', g, q), _tambor(mat, q) if g and mat == 'cantaria' else _cilindro(mat, q), base[s2], tons[s2])
        return
    if t == 'Cylinder' and no == 'Base' and dim[0] > 2.5:   # chão redondo da maquete: platô que se funde ao relevo
        R = dim[0] / 2; topo = float((Ms[0] @ [0, 0, hi[2], 1])[2]); cx, cy = Ms[0][:2, 3]; cor = m.get('cor') or 0x6d7f45
        s = c.fundacao; s(a, R * .8, R * .8, R * .3, relva=cor, rug=.012, borda=.04, cx=cx, cy=cy)
        return a.relevo(lambda X, Y: np.full(X.shape, topo - .0004), lambda X, Y, Z, g: lin(cor) * (1 + .16 * fbm(xyz(X * 7, Y * 7, 1), 4))[..., None] * np.array([1, .98, .9]), R * .62, 96, 26, 0, 'relva', 1, cx, cy)
    if t == 'Cone' and dim[2] > .9:
        if mat == 'relva' or (mat == 'polido' and (m.get('cor') or 0) >> 8 & 255 > (m.get('cor') or 0) >> 16 & 255):
            fino = np.median(esc[:, 2] / esc[:, 0]) > 1.6; tipo, raio = ('cipreste', .15) if fino else ('pinheiro', .25)
            return a.arvores([(*B[:3, 3], np.linalg.norm(B[:3, 2])) for B in base], tipo)
        return a.carimbar((mat, 'cone'), _cone('telha' if mat in ('cantaria', 'reboco') else mat, 18), base, tons)
    if t == 'Sphere' and abs(dim[2] - 1) < .02: return a.carimbar((mat, 'cupula'), _cupula(mat), base, tons)
    if forma == 'copa':
        cor = m.get('cor') or 0; r, g, b = (cor >> 16 & 255, cor >> 8 & 255, cor & 255); verde = mat == 'relva' or (g > r and g > b + 12); cen = un @ np.diag([.5, .5, .5, 1.])
        if mat in ('luz', 'luzfria', 'metal', 'agua'): return a.carimbar((mat, 'esf'), lambda k: k.esfera(mat, (1., 1., 1.), 0, 0, 0, 1, 1, 1, 10), cen, tons)
        if verde or min(r, g, b) > 232 or nome == 'copa' and mat == 'reboco' and m.get('mapa') == 'cal': return plantar(a, cen, nome, m)
        for k in range(6):
            s = np.arange(n) % 6 == k; s.any() and a.carimbar(('rocha*', k), _rocha(k), cen[s], tons[s])
        return
    # peças próprias: a malha original, com as quinas e as cores que tinha
    liso = Fi_liso(geo, t)
    for M, k in zip(Ms, tons):
        P = V @ M[:3, :3].T + M[:3, 3]; F = Fi if np.linalg.det(M[:3, :3]) > 0 else Fi[:, ::-1]; cor = np.broadcast_to(k, P.shape) if cv is None else np.clip(cv[:, :3] * lin(m.get('cor') or 0xffffff) * (1.45 if c.id == 'khazad-dum' else 1), 0, 1)
        if cv is not None:
            f = cor[F].mean(1); v = f[:, 1] > f[:, 0] * 1.06; [a.add(q, P, F[s], np.clip(cor * (1 + .22 * fbm(P * 9 / a.escala, 4)[:, None]), 0, 1), organico=True) for q, s in (('relva', v), ('rocha', ~v)) if s.any()]
        elif mat == 'relva' and t == 'Extrude':   # topo relvado, flancos de rocha
            q = P[F]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); alto = fn[:, 2] > .5 * np.linalg.norm(fn, axis=1); a.add('relva', P, F[alto], np.array(cor)); a.add('rocha', P, F[~alto], 0x8f7f62)
        else: a.add(mat if mat != 'terreno' else 'rocha', P, F, np.array(cor), organico=liso)


def Fi_liso(geo, t): return t in ('Lathe', 'Torus', 'Plane') or (t == 'Cylinder' and bool(geo.get('idx')))
def mat4_t(p): M = np.eye(4); M[:3, 3] = p; return M


def refazer(c):
    """Funde as fases do sítio e refaz todas as peças."""
    fases = c.sitio.fases; a = c.atelie(4321); nos, itens = {}, {}
    for f in fases:
        d = json.load(open(f'{c.dump}/{c.id}--{f}.json')); q = Contexto(d, open(f'{c.dump}/{c.id}--{f}.bin', 'rb').read(), (c.Z, c.R), c.dump, c.sitio); q.d = d; mundo, dono = [], []
        for i, n in enumerate(d['nos']):
            L = np.array(n['matriz'], float).reshape(4, 4).T; p = n['pai']; Mp, dp = (mundo[p], dono[p]) if p >= 0 else (np.eye(4), None); pai_ponto = p >= 0 and d['nos'][p]['nome'] == 'Pontos no relevo'
            if n['nome'] in GUARDADOS or pai_ponto and n.get('geo') is None:
                nome = n['nome'] or f'Ponto {i}'; M = Mp @ L
                if nome == 'Mar': M = M.copy(); M[2, 3] = -c.h
                nos.setdefault(nome, (dp, M)); mundo.append(np.eye(4)); dono.append(nome)
            else: mundo.append(Mp @ L); dono.append(dp)
            if n.get('geo') is None: continue
            g, m = d['geos'][n['geo']], d['mats'][n['mat']]; V, F = q.malha(n); fl = lambda r: np.frombuffer(q.b, '<f4', r[1], r[0]).astype(float); cv = fl(g['cor']).reshape(-1, g['cor'][2]) if g.get('cor') and m.get('porVertice') else None; F = np.arange(len(V)).reshape(-1, 3) if F is None else F
            Ms = fl(n['inst'][:2]).reshape(-1, 4, 4).transpose(0, 2, 1) if n.get('inst') else np.eye(4)[None]; Ci = fl(n['corInst']).reshape(-1, 3) if n.get('corInst') else np.ones((len(Ms), 3)); Ms = mundo[i] @ Ms; Ms = Ms[:, :, :]; hg = hashlib.md5(V.tobytes() + (cv.tobytes() if cv is not None else b'')).hexdigest(); hm = json.dumps(m, sort_keys=True)
            for M, k in zip(Ms, Ci):
                if abs(np.linalg.det(M[:3, :3])) < 1e-16 and g['tipo'][:-8] not in ('Shape', 'Plane'): continue
                e = itens.setdefault((dono[i], hg, hm, tuple(np.round(M[:3].ravel(), 5)), tuple(np.round(k, 3))), [set(), M, k, g, m, V, F, cv]); e[0].add(f)
    # O sorteio das plantas anda diferente em cada fase: conjuntos grandes com quase a mesma contagem são o mesmo conjunto.
    conta = {}; tipos = {ch[1]: e[3]['tipo'][:-8] for ch, e in itens.items()}
    for ch, e in itens.items():
        for f in e[0]: conta.setdefault(ch[:3], {}).setdefault(f, set()).add(ch)
    for (_, hg, _), q in conta.items():
        natureza = tipos[hg] in ('Icosahedron', 'Cone'); ns = [len(x) for x in q.values()]
        if len(q) == len(fases) > 1 and max(ns) <= min(ns) * (1.35 if natureza else 1.06) and min(ns) > 40:
            for ch in set().union(*q.values()) - q[c.fase]: itens.pop(ch, None)
            for ch in q[c.fase]: itens[ch][0] = set(fases)
    for nome, (pai, M) in nos.items():
        with a.grupo(nome, pai, M): pass
    grupos = {}
    for (no, hg, hm, _, _), e in itens.items(): grupos.setdefault((no, tuple(f for f in fases if f in e[0])), {}).setdefault((hg, hm), []).append(e)
    raiz = c.d['nos'][0]['nome'].split(':')[0]
    for (no, fs), pecas in grupos.items():
        nome = no or raiz
        if len(fs) < len(fases): pai = no; nome = f"se:{'|'.join(fs)}#{no or raiz}"; ctx = a.grupo(nome, pai, None if pai is None else np.eye(4))
        else: ctx = a.grupo(nome)
        with ctx:
            for es in pecas.values(): _, _, _, g, m, V, F, cv = es[0]; peca(a, g, V, F, cv, m, np.array([e[1] for e in es]), np.array([e[2] for e in es]) * lin(m.get('cor') if m.get('cor') is not None else 0xffffff), c, no)
    return a
