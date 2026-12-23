"""Monta, no Blender, os sítios em 3D: modela, assa a oclusão (Cycles), exporta os GLB e renderiza prévias.
Uso: blender -b -P scripts/blender/montar.py -- --saida <pasta> [--dump <plantas>] [--previa <pasta>] [--sem-glb] chave…
As chaves são as de SITIOS (sitios.py): "sítio" ou "sítio--fase"."""
import argparse, importlib, json, math, os, sys, time
import bpy, numpy as np
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import atelie; importlib.reload(atelie)
TEX = os.path.join(AQUI, '..', '..', 'public', 'texturas3d')
RUG = dict(metal=.38, agua=.18, vao=.9, luz=.6, polido=.3, telha=.75, palha=1, rocha=.95, relva=1, solo=1, folhagem=.95)
ARQUIVO = dict(solo='relva', claro='reboco')
EMISSAO = dict(luz=(1, .62, .26), luzfria=(.7, .88, 1), luzmorgul=(.35, .95, .6))


def material(nome):
    m = bpy.data.materials.get(nome)
    if m: return m
    m = bpy.data.materials.new(nome); m.use_nodes = True; m.use_backface_culling = nome != 'tecido'; nt = m.node_tree; p = nt.nodes['Principled BSDF']; ln = nt.links.new
    cor = nt.nodes.new('ShaderNodeVertexColor'); cor.layer_name = 'cor'; sai = cor.outputs[0]
    p.inputs['Roughness'].default_value = RUG.get(nome, .85); p.inputs['Metallic'].default_value = .75 if nome == 'metal' else 0
    if nome in atelie.LADRILHO:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, ARQUIVO.get(nome, nome) + '.webp'), check_existing=True); x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; ln(sai, x.inputs[6]); ln(t.outputs[0], x.inputs[7]); sai = x.outputs[2]
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(TEX, ARQUIVO.get(nome, nome) + '-n.webp'), check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); ln(n.outputs[0], nm.inputs['Color']); ln(nm.outputs[0], p.inputs['Normal'])
    ln(sai, p.inputs['Base Color'])
    if nome in ('solo', 'veu'): ln(cor.outputs[1], p.inputs['Alpha']); m.surface_render_method = 'BLENDED'
    if nome in EMISSAO: p.inputs['Emission Color'].default_value = (*EMISSAO[nome], 1); p.inputs['Emission Strength'].default_value = 2.2
    return m


def objetos(a):
    """Um objeto por (nó, material), filho de um vazio com o nome do nó."""
    from mathutils import Matrix
    nos = {}
    for no, (pai, M) in a.nos.items():
        o = bpy.data.objects.new(no, None); bpy.context.scene.collection.objects.link(o); nos[no] = o
        if pai: o.parent = nos[pai]
        o.matrix_local = Matrix(M.tolist())
    out = []
    for (no, mat), (V, N, C, UV, F) in a.final().items():
        ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); F = F[ar > 1e-13]
        me = bpy.data.meshes.new(f'{no}·{mat}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype='i4') * 3)
        me.update(calc_edges=True); me.materials.append(material(mat)); me.shade_smooth()
        if mat in atelie.LADRILHO: me.uv_layers.new(name='UVMap').data.foreach_set('uv', (np.round(UV[F.ravel()] * 256) / 256).astype('f4').ravel())
        c = me.color_attributes.new('cor', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', C.astype('f4').ravel()); me.normals_split_custom_set_from_vertices(N.astype('f4')); me.validate(clean_customdata=False)
        o = bpy.data.objects.new(f'{no}·{mat}', me); bpy.context.scene.collection.objects.link(o); o.parent = nos[no]; o['no'] = no; o['mat'] = mat; out.append(o)
    bpy.context.view_layer.update(); return out


def assar(objs, dist, amostras=24, chao=None, fora=()):
    """Oclusão de ambiente por vértice (Cycles), multiplicada na cor."""
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = amostras; s.cycles.device = 'CPU'; s.render.bake.target = 'VERTEX_COLORS'
    if not s.world: s.world = bpy.data.worlds.new('w')
    s.world.light_settings.distance = dist
    al = [o for o in objs if o['mat'] not in ('agua', 'vao', 'veu', 'luz', 'luzfria', 'luzmorgul', *fora)]
    for o in bpy.data.objects: o.select_set(False)
    for o in al: o.data.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = o.data.color_attributes['ao']; o.select_set(True)
    if al: bpy.context.view_layer.objects.active = al[0]; bpy.ops.object.bake(type='AO')
    for o in al:
        n = len(o.data.vertices); q = np.empty(n * 4, 'f4'); o.data.color_attributes['ao'].data.foreach_get('color', q); q = q.reshape(-1, 4)[:, 0]; f = (.38 + .62 * np.clip(q, 0, 1) ** .9) if o['mat'] != 'folhagem' else .5 + .5 * np.clip(q, 0, 1)
        c = np.empty(n * 4, 'f4'); a = o.data.color_attributes['cor']; a.data.foreach_get('color', c); c = c.reshape(-1, 4); c[:, :3] *= f[:, None]; a.data.foreach_set('color', c.ravel()); o.data.color_attributes.remove(o.data.color_attributes['ao'])
    for o in objs: o.data.color_attributes.active_color = o.data.color_attributes['cor']; o.data.color_attributes.render_color_index = 0


# Luz do dia no aplicativo (src/render/lighting.ts, src/render/detalhes.ts), dividida por π como na reflexão difusa.
SOL, COR_SOL, CEU, SOLO = np.array([-.48, .42, .77]), np.array([1.02, .97, .9]) * 2.9 / math.pi, np.array([.5, .57, .68]) * 2.9 / math.pi, np.array([.2, .18, .14]) * 2.9 / math.pi
ESCURO = .035   # o que resta da luz do dia onde não se vê o céu


def assar_luz(objs, luzes, dist, amostras=24, fora=()):
    """Para sítios com interiores (`a.luzes`): a cor de cada vértice passa a valer a luz que chega ali, descontada a que o
    aplicativo vai somar. A luz do dia some onde o céu não alcança, e as lâmpadas iluminam com sombras (Cycles)."""
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.max_bounces = 3; s.render.bake.target = 'VERTEX_COLORS'; s.world = s.world or bpy.data.worlds.new('w'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0.
    al = [o for o in objs if o['mat'] not in ('agua', 'vao', 'veu', 'luz', 'luzfria', 'luzmorgul', *fora)]; veus = [o for o in bpy.data.objects if o.get('mat') in ('veu', 'agua') and not o.hide_render]
    if not al: return
    for o in veus: o.hide_render = True
    for o in bpy.data.objects: o.select_set(o in al)
    bpy.context.view_layer.objects.active = al[0]
    def ler(o, nome): c = np.empty(len(o.data.vertices) * 4, 'f4'); o.data.color_attributes[nome].data.foreach_get('color', c); return c.reshape(-1, 4)
    def assa(n, **k):
        s.cycles.samples = n
        for o in al: o.data.color_attributes.active_color = o.data.color_attributes.new('luz', 'FLOAT_COLOR', 'POINT')
        bpy.ops.object.bake(**k); r = [ler(o, 'luz')[:, :3].astype(float) for o in al]
        for o in al: o.data.color_attributes.remove(o.data.color_attributes['luz'])
        return r
    s.world.light_settings.distance = dist; perto = assa(amostras, type='AO'); s.world.light_settings.distance = 1.3; longe = assa(amostras, type='AO'); postas = []
    for t, pos, *r in luzes:
        d = bpy.data.lights.new('luz', dict(ponto='POINT', foco='SPOT').get(t, 'AREA')); o = bpy.data.objects.new('luz', d); s.collection.objects.link(o); o.location = pos; postas.append(o)
        if t == 'ponto': cor, d.energy, d.shadow_soft_size = r
        else: o.rotation_euler = Vector(r[0]).to_track_quat('-Z', 'Y').to_euler()
        if t == 'foco': _, d.spot_size, cor, d.energy = r; d.spot_blend = .5; d.shadow_soft_size = .004
        if t in ('area', 'feixe'): _, (d.size, d.size_y), cor, d.energy = r; d.shape = 'RECTANGLE'; d.spread = math.radians(16 if t == 'feixe' else 170)
        d.color = cor
    acesa = assa(amostras * 2, type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); [bpy.data.objects.remove(o) for o in postas]
    for o, p, l, q in zip(al, perto, longe, acesa):
        N = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3); app = COR_SOL * np.maximum(N @ SOL, 0)[:, None] + SOLO + (CEU - SOLO) * (.5 * N[:, 2:] + .5)
        dia = (.38 + .62 * np.clip(p[:, :1], 0, 1) ** .9) * (ESCURO + (1 - ESCURO) * atelie.suave(l[:, :1], .03, .55)); c = ler(o, 'cor'); c[:, :3] = np.clip(c[:, :3] * (dia + q / app), 0, 1); o.data.color_attributes['cor'].data.foreach_set('color', c.ravel())
    for o in veus: o.hide_render = False
    for o in objs: o.data.color_attributes.active_color = o.data.color_attributes['cor']; o.data.color_attributes.render_color_index = 0


def exportar(caminho):
    alfa = [m for m in map(bpy.data.materials.get, ('solo', 'veu')) if m]   # o alfa ligado ao nó faz o exportador descartar COLOR_0
    for m in alfa:
        for l in list(m.node_tree.links):
            if l.to_socket.name == 'Alpha': m.node_tree.links.remove(l)
    for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'EMPTY') and not o.get('apoio'))
    bpy.ops.export_scene.gltf(filepath=caminho, export_format='GLB', use_selection=True, export_yup=False, export_apply=False, export_image_format='NONE', export_vertex_color='NAME', export_vertex_color_name='cor', export_all_vertex_colors=False, export_tangents=False, export_animations=False, export_extras=False)
    for m in alfa: m.node_tree.links.new(m.node_tree.nodes['Color Attribute'].outputs[1], m.node_tree.nodes['Principled BSDF'].inputs['Alpha'])


ESTICAM = {'Base', 'Relevo', 'Rocha', 'Amon Gwareth', 'Escadaria'}   # acompanham o exagero do relevo no aplicativo


# Vegetação sobre a relva das próprias maquetes: (espécies, plantas por km²).
BOSQUE = {'menegroth': (('faia', 'faia', 'faia', 'azevinho', 'carvalho'), 1300), 'gondolin': (('arbusto', 'betula', 'carvalho', 'arbusto'), 110), 'nargothrond': (('carvalho', 'faia', 'pinheiro', 'arbusto'), 700), 'armenelos': (('carvalho', 'laburno', 'cipreste', 'arbusto'), 110), 'romenna': (('pinheiro', 'cipreste', 'arbusto'), 260),
          'andunie': (('betula', 'faia', 'carvalho', 'arbusto'), 500), 'eldalonde': (('perene', 'nevada', 'laburno', 'mallorn'), 600), 'hyarastorni': (('laburno', 'arbusto'), 90), 'emerie': (('arbusto',), 20), 'avallone': (('perene', 'nevada', 'cipreste', 'arbusto'), 200)}


# O Narog passa pela garganta, 200 m a nordeste do centro da maquete: ali nada cresce.
LEITO = {'nargothrond': lambda x, y: abs(.618 * x + .786 * y - .2) < .075}


def triangulos(o):
    me = o.data; me.calc_loop_triangles(); n = len(me.vertices); V = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', T); C = np.empty(n * 4, 'f4'); me.color_attributes['cor'].data.foreach_get('color', C); return V.reshape(-1, 3), T.reshape(-1, 3), C.reshape(-1, 4)


def mundo(o, V): W = np.array(o.matrix_world); return V @ W[:3, :3].T + W[:3, 3]


def bosque(a, objs):
    """Semeia a relva livre das maquetes, longe de paredes e água."""
    esp, dens = BOSQUE.get(getattr(a, 'sitio', ''), (None, 0))
    if not dens: return
    cel = .012; cheio = set()
    for o in objs:
        if o['mat'] in ('relva', 'solo', 'veu', 'rocha'): continue
        V, T, _ = triangulos(o); P = mundo(o, V)[T]; k = np.clip(np.ceil((P.max(1) - P.min(1))[:, :2].max(1) / cel).astype(int), 1, 40)
        for n in np.unique(k):
            u, v = (g.ravel() for g in np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)); d = u + v <= 1.001; X = np.einsum('bk,nkc->nbc', np.stack([1 - u[d] - v[d], u[d], v[d]], -1), P[k == n])[..., :2].reshape(-1, 2); cheio |= set(map(tuple, np.unique(np.floor(X / cel).astype(int), axis=0)))
    for o in objs:
        if o['mat'] not in ('relva', 'solo') or not (o['no'] in ESTICAM or o['no'] == 'Cidade'): continue
        V, T, C = triangulos(o); P = V[T]; nz = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(nz, axis=1) / 2; ok = (nz[:, 2] > ar * 2 * .8) & (C[T, 3].min(1) > .5); P, ar = P[ok], ar[ok]
        if not len(P): continue
        n = min(9000, int(ar.sum() * dens)); q = P[a.rng.choice(len(P), n, p=ar / ar.sum())]; u, v = a.rng.random(n), a.rng.random(n); d = u + v > 1; u[d], v[d] = 1 - u[d], 1 - v[d]; X = q[:, 0] + (q[:, 1] - q[:, 0]) * u[:, None] + (q[:, 2] - q[:, 0]) * v[:, None]; W = mundo(o, X)[:, :2]; c = np.floor(W / cel).astype(int); leito = LEITO.get(a.sitio, lambda x, y: False)
        livre = [not leito(*w) and not any((i + di, j + dj) in cheio for di in (-1, 0, 1) for dj in (-1, 0, 1)) for (i, j), w in zip(c, W)]; ant = a.no; a.no = o['no']; a.arvores([(*p, a.r(.028, .046)) for p, l in zip(X, livre) if l], esp); a.no = ant


def extras(a, objs, caminho):
    """Plantas da maquete e contorno do chão ocupado, lidos por src/render/entorno.ts."""
    def cadeia(no):
        r = []
        while no: r.append(no); no = a.nos[no][0]
        return r[::-1]
    bosque(a, objs)
    pl = []
    for no, ps in a.plantas.items():
        c = cadeia(no); M = np.eye(4); base = 0.
        for k in c: M = M @ np.asarray(a.nos[k][1], float)
        ponto = 'Pontos no relevo' in c; estica = bool(ESTICAM & set(c)); base = M[2, 3] if ponto else 0.; dados = []
        for x, y, z, alt, esp, tom in ps: q = M @ [x, y, z, 1.]; esp, tom = tinta(esp, tom) if tom and getattr(a, 'tom_absoluto', False) else (esp, tom); dados += [round(float(q[0]), 4), round(float(q[1]), 4), round(float(q[2] if estica else base), 4), round(float(0 if estica else q[2] - base), 4), round(alt, 4), esp, tom]
        pl.append(dict(no='/'.join(c), dados=dados))
    pts = []
    for o in objs:
        if o['mat'] == 'veu' or 'Relevo' in cadeia(o['no']): continue
        V, T, C = triangulos(o); V = mundo(o, V)
        if o['mat'] == 'solo': T = T[C[T, 3].min(1) > .3]
        pts.append(V[T][:, :, :2])
    if not pts: json.dump(dict(plantas=pl), open(caminho, 'w'), separators=(',', ':')); return sum(len(p['dados']) // 7 for p in pl)   # só relevo
    P = np.concatenate(pts); R = float(np.abs(P).max()) * 1.01; lado = 200; cel = 2 * R / lado; G = np.zeros((lado, lado), bool); q = np.clip(np.ceil(np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1) / cel * 1.3).astype(int), 1, 60)
    for k in np.unique(q):
        u, v = (g.ravel() for g in np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k)); d = u + v <= 1.0001; B = np.stack([1 - u[d] - v[d], u[d], v[d]], -1)
        for S in np.array_split(P[q == k], max(1, (q == k).sum() * len(B) // 4_000_000)): X = np.einsum('bk,nkc->nbc', B, S).reshape(-1, 2); i = np.clip(((X / R + 1) / 2 * lado).astype(int), 0, lado - 1); G[i[:, 1], i[:, 0]] = True
    import base64
    json.dump(dict(pegada=dict(lado=lado, alcance=round(R, 4), bits=base64.b64encode(np.packbits(G.ravel(), bitorder='little').tobytes()).decode()), plantas=pl), open(caminho, 'w'), separators=(',', ':'))
    return sum(len(p['dados']) // 7 for p in pl)


def chao_do_dump(d, b, exag=1.0, folga=.007):
    L, R = d['chao']['lado'], d['chao']['alcance']; z = np.frombuffer(b, '<f4', L * L, d['chao']['desloc']).reshape(L, L); return z, R


# Cor média (linear) de cada espécie em public/texturas3d/arvores.webp.
MEDIAS = dict(carvalho=(.039, .074, .013), faia=(.067, .141, .022), betula=(.149, .231, .043), salgueiro=(.114, .164, .046), pinheiro=(.032, .063, .023), abeto=(.015, .039, .019), cipreste=(.017, .043, .013), cedro=(.036, .067, .042), azevinho=(.015, .041, .015), mallorn=(.399, .233, .041),
              oliveira=(.116, .148, .074), pomar=(.083, .14, .025), laburno=(.158, .181, .025), perene=(.029, .08, .028), nevada=(.403, .446, .383), morta=(.1, .077, .052), arbusto=(.057, .08, .02), junco=(.094, .097, .027), tufo=(.569, .569, .569))
FOLHOSAS = ('carvalho', 'faia', 'betula', 'salgueiro', 'pomar', 'oliveira')


def tinta(esp, tom):
    """O aplicativo multiplica a textura da planta pela tinta: converte a cor desejada. Cores vivas demais para o verde da espécie passam às vistas claras (nevada, tufo)."""
    nome = atelie.ESPECIES[esp]; f = atelie.lin(tom) / MEDIAS[nome]
    if f.max() > 1.7 and (nome in FOLHOSAS or nome == 'arbusto'): nome = 'tufo' if nome == 'arbusto' else 'nevada'; f = atelie.lin(tom) / MEDIAS[nome]
    f = np.clip(f / max(1., f.max()), 0, 1); q = np.round(255 * np.where(f <= .0031308, f * 12.92, 1.055 * f ** (1 / 2.4) - .055)).astype(int); return atelie.ESPECIES.index(nome), int(q[0]) << 16 | int(q[1]) << 8 | int(q[2]) or 1


def plantas_de_previa(a):
    """Volumes simples no lugar das vistas de árvore, que só o aplicativo desenha."""
    FORMA = {**{e: 'cone' for e in ('pinheiro', 'abeto', 'cipreste', 'cedro')}, **{e: 'bola' for e in ('tufo', 'arbusto')}}; V0, F0 = atelie.ICO[1]; n = len(V0); VERDES = dict(betula=0x86a050, morta=0x4a4038, junco=0x8d8a4a, pinheiro=0x35502f, abeto=0x2f4a30)
    for no, ps in a.plantas.items():
        V, C = [], []
        for x, y, z, alt, esp, tom in ps:
            e = atelie.ESPECIES[esp]; f = FORMA.get(e, 'copa'); U = V0 * .5 + [0, 0, .5]
            if f == 'cone': U = np.c_[U[:, :2] * (1.1 - U[:, 2:]) * .75, U[:, 2]]
            elif f == 'copa': U = np.c_[U[:, :2] * .8, .25 + U[:, 2] * .75]
            V.append(U * alt + [x, y, z]); C.append(np.tile([*atelie.lin(tom or VERDES.get(e, 0x55752f)), 1.], (n, 1)) * np.c_[np.tile(.6 + .5 * U[:, 2:], (1, 3)), np.ones(n)])
        k = len(V); V, C = np.concatenate(V), np.concatenate(C); F = (F0[None] + np.arange(k)[:, None, None] * n).reshape(-1, 3); me = bpy.data.meshes.new('plantas'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype='i4') * 3); me.update(calc_edges=True); me.shade_smooth()
        c = me.color_attributes.new('cor', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', C.astype('f4').ravel()); me.materials.append(material('folhagem')); o = bpy.data.objects.new('plantas', me); o['apoio'] = 1; o['no'] = no; bpy.context.scene.collection.objects.link(o); o.parent = bpy.data.objects[no]


def exagerar(e):
    """O mesmo que DetalhesReinos faz com os nós que acompanham o relevo."""
    for o in bpy.data.objects:
        if o.name in ESTICAM or o.name == 'Pontos no relevo': o.scale.z = e
        elif o.parent and o.parent.name == 'Pontos no relevo' and o.type == 'EMPTY': o.scale.z = 1 / e
    bpy.context.view_layer.update()


def previa(png, d, chao, vista=None, sol=-50, res=(1200, 750), ocultar=(), exagero=1.):
    s = bpy.context.scene; sites = []
    for o in bpy.data.objects:
        if o.get('no') in ocultar: o.hide_render = True
    z, R = chao; L = len(z); x = np.linspace(-R, R, L); folga = d.get('folga') or .007; X, Y = np.meshgrid(x, x)
    if d['h'] == 0: z = np.where(z <= 1e-4, -.03, z)
    z = z * exagero
    def malha(n, V, F, c, r):
        me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); me.shade_smooth(); m = bpy.data.materials.new(n); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; me.materials.append(m); o = bpy.data.objects.new(n, me); o['apoio'] = 1; s.collection.objects.link(o)
    malha('chao', np.stack([X, Y, z - folga], -1).reshape(-1, 3).tolist(), [(j * L + i, j * L + i + 1, j * L + L + i + 1, j * L + L + i) for j in range(L - 1) for i in range(L - 1)], (.13, .165, .07), 1)
    q = R * 6; m = -d['h'] * exagero - folga; malha('mar', [(-q, -q, m), (q, -q, m), (q, q, m), (-q, q, m)], [(0, 1, 2, 3)], (.02, .06, .085), .2)
    v = vista or d['vista']; r, t = math.radians(v['rumo']), math.radians(v['inclinacao']); al = Vector((v['x'] - d['em'][0], v['y'] - d['em'][1], v.get('z', 0))); pos = al + Vector((-math.sin(r) * math.sin(t), -math.cos(r) * math.sin(t), math.cos(t))) * v['d']
    c = bpy.data.cameras.new('c'); c.sensor_fit = 'VERTICAL'; c.angle_y = math.radians(38); c.clip_start = v['d'] * .002; c.clip_end = 5000; co = bpy.data.objects.new('c', c); s.collection.objects.link(co); co.location = pos; co.rotation_euler = (al - pos).to_track_quat('-Z', 'Y').to_euler(); s.camera = co
    su = bpy.data.lights.new('s', 'SUN'); su.energy = 4.2; su.angle = .01; su.color = (1, .93, .82); so = bpy.data.objects.new('s', su); s.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, -r + math.radians(sol))
    w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .62, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = 24; s.eevee.use_shadows = True; s.render.resolution_x, s.render.resolution_y = res; s.render.filepath = png; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; bpy.ops.render.render(write_still=True)


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True); atelie.ICO.clear(); atelie.ROCHAS.clear(); atelie.preparar_moldes()


def principal():
    ap = argparse.ArgumentParser(); ap.add_argument('--saida'); ap.add_argument('--dump', required=True); ap.add_argument('--previa'); ap.add_argument('--vista', help='d,rumo,inclinacao[,dx,dy,dz]'); ap.add_argument('--sem-glb', action='store_true'); ap.add_argument('--sem-ao', action='store_true'); ap.add_argument('--blend'); ap.add_argument('--amostras', type=int, help='troca as amostras do sítio: poucas bastam para um rascunho'); ap.add_argument('--exagero', type=float, default=1., help='estica o relevo na prévia, como o aplicativo (2,5), e mostra as plantas'); ap.add_argument('chaves', nargs='+')
    o = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); import sitios
    if o.saida: json.dump({k: v.folga for k, v in sitios.SITIOS.items() if v.folga is not None}, open(os.path.join(o.saida, 'folgas.json'), 'w'))
    for ch in o.chaves:
        t0 = time.time(); limpar(); sit = sitios.SITIOS[ch]; d = json.load(open(f'{o.dump}/{sit.planta}.json')); b = open(f'{o.dump}/{sit.planta}.bin', 'rb').read(); d['folga'] = sit.folga; chao = chao_do_dump(d, b)
        a = sit.construir(sitios.Contexto(d, b, chao, o.dump, sit)); objs = objetos(a); tri = sum(len(q.data.polygons) for q in objs); t1 = time.time(); np_ = extras(a, objs, os.path.join(os.path.abspath(o.saida), ch + '.json')) if o.saida else 0
        if not o.sem_ao:
            for grupo in sit.grupos_de_oclusao(objs, getattr(a, 'fase_base', None)):
                for q in objs: q.hide_render = q not in grupo[1]
                if getattr(a, 'luzes', None): assar_luz(grupo[0], a.luzes, sit.ao, o.amostras or sit.amostras, fora=sit.sem_ao)
                else: assar(grupo[0], sit.ao, o.amostras or sit.amostras, fora=sit.sem_ao)
            for q in objs: q.hide_render = False
        t2 = time.time()
        if not o.sem_glb: exportar(os.path.join(os.path.abspath(o.saida), ch + '.glb'))
        if o.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o.blend), compress=True)
        if o.previa:
            v = None
            if o.vista: q = [float(x) for x in o.vista.split(',')] + [0, 0, 0]; v = dict(d=q[0], rumo=q[1], inclinacao=q[2], x=d['vista']['x'] + q[3], y=d['vista']['y'] + q[4], z=q[5])
            if o.exagero != 1: plantas_de_previa(a); exagerar(o.exagero)
            previa(os.path.join(os.path.abspath(o.previa), ch + '.png'), d, chao, v, ocultar=sit.ocultos_na_previa(a), exagero=o.exagero)
        print(f'SITIO {ch}: {tri} triângulos, {np_} plantas, {len(objs)} malhas; modelar {t1 - t0:.1f}s, oclusão {t2 - t1:.1f}s, total {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__': principal()
