// Exporta as plantas procedurais dos sítios em 3D (peças, materiais e hierarquia, por fase) para o Blender.
// Uso: npx vite-node scripts/blender/exportar-plantas.ts <pasta de saída> [sítio…]
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import * as THREE from 'three';
import { estadoTerreno, tempo, terreno } from '../../src/core/data';
import { ModeloTerreno } from '../../src/terrain/model';
import * as acabamentos from '../../src/render/numenor-acabamentos';
import * as numenor from '../../src/render/numenor';
import * as pecas from '../../src/render/oficina';
import * as vistas from '../../src/core/detalhes';
import { NOVAS_VISITAS } from '../../src/core/visitas';
import { SITIOS } from '../../src/render/detalhes';
import { ESBOCOS } from '../../src/render/paisagens-naturais';

const [saida, ...so] = process.argv.slice(2);
if (!saida) throw new Error('informe a pasta de saída');
mkdirSync(saida, { recursive: true });

const nomes = new Map<unknown, string>();
for (const modulo of [pecas, numenor, acabamentos]) {
  for (const [nome, valor] of Object.entries(modulo)) {
    if (valor instanceof THREE.BufferGeometry || valor instanceof THREE.Material) nomes.set(valor, nome);
  }
}

const terrenos = new Map<string, ModeloTerreno>();
function relevo(t: number) {
  const { assinatura, feicoes } = estadoTerreno(t);
  if (!terrenos.has(assinatura)) terrenos.set(assinatura, new ModeloTerreno(feicoes, terreno.cadeias, terreno.limites));
  return terrenos.get(assinatura)!;
}

/** Um instante de cada fase, percorrendo a linha do tempo ano a ano. */
function* fases() {
  const instantes = new Set(['AL:#al-aman', 'AA:inicio', 'AA:#aa-menegroth', 'AA:#aa-primeira-batalha', 'AA:#aa-silmarils', 'AA:#aa-helcaraxe'].map((r) => tempo.cursor(r)));
  for (const [era, fim] of [['PE', 590], ['SE', 3441], ['TE', 3021]] as const) for (let ano = 1; ano <= fim; ano++) instantes.add(tempo.tAno(era, ano));
  for (const s of SITIOS) {
    const vistas = new Set<string>();
    for (const t of instantes) {
      const fase = s.fase(t);
      if (!fase || vistas.has(fase)) continue;
      vistas.add(fase);
      yield { s, fase, t, corte: false };
      if (s.lugar.id === 'nargothrond') yield { s, fase, t, corte: true };
    }
  }
}

const VISTAS: Record<string, { d: number; rumo: number; inclinacao: number; x: number; y: number }> = {
  gondolin: vistas.VISTA_GONDOLIN, 'minas-anor': vistas.VISTA_MINAS_TIRITH, edoras: vistas.VISTA_EDORAS, armenelos: vistas.VISTA_ARMENELOS,
  menegroth: vistas.VISTA_MENEGROTH, nargothrond: vistas.VISTA_NARGOTHROND, romenna: vistas.VISTA_ROMENNA,
  ...Object.fromEntries(NOVAS_VISITAS.map((v) => [v.id, v.vista])),
};

const resumo: unknown[] = [];
for (const { s, fase: faseBase, t, corte } of fases()) {
  const id = s.lugar.id, em = s.em ?? s.lugar.em, fase = faseBase + (corte ? '-corte' : '');
  if (so.length && !so.includes(id)) continue;
  const m = relevo(t);
  let h = s.agua ? 0 : m.altura(...em);
  // Mesmo critério de DetalhesReinos: a cidade fica no ponto mais alto do entorno.
  if (s.raio > 0) for (let k = 0; k < 8; k++) h = Math.max(h, m.altura(em[0] + Math.cos(k * Math.PI / 4) * s.raio, em[1] + Math.sin(k * Math.PI / 4) * s.raio));
  const raiz = s.criar(faseBase, m, em, h, corte);
  const partes: Buffer[] = [];
  let desloc = 0;
  const gravar = (a: ArrayLike<number>, tipo: 'f' | 'u') => {
    const b = Buffer.from((tipo === 'f' ? Float32Array.from(a) : Uint32Array.from(a)).buffer);
    partes.push(b);
    const r = [desloc, a.length];
    desloc += b.length;
    return r;
  };
  const geos = new Map<THREE.BufferGeometry, number>(), listaGeos: unknown[] = [];
  const mats = new Map<THREE.Material, number>(), listaMats: unknown[] = [];
  const nos: unknown[] = [];
  const visitar = (o: THREE.Object3D, pai: number) => {
    o.updateMatrix();
    const no: Record<string, unknown> = { nome: o.name, pai, matriz: o.matrix.toArray(), visivel: o.visible };
    const indice = nos.push(no) - 1;
    if (o instanceof THREE.Mesh) {
      const g = o.geometry as THREE.BufferGeometry, mat = (Array.isArray(o.material) ? o.material[0] : o.material) as THREE.MeshStandardMaterial;
      if (!geos.has(g)) {
        const a = (n: string) => g.getAttribute(n) && [...gravar(g.getAttribute(n).array, 'f'), g.getAttribute(n).itemSize];
        const parametros = (g as { parameters?: Record<string, unknown> }).parameters;
        geos.set(g, listaGeos.push({
          nome: nomes.get(g) ?? g.name, tipo: g.type,
          param: parametros && Object.fromEntries(Object.entries(parametros).filter(([, v]) => typeof v === 'number')),
          pos: a('position'), cor: a('color'), uv: a('uv'), idx: g.index ? gravar(g.index.array, 'u') : null,
        }) - 1);
      }
      if (!mats.has(mat)) {
        mats.set(mat, listaMats.push({
          nome: nomes.get(mat) ?? mat.name, tipo: mat.type, cor: mat.color?.getHex(), rug: mat.roughness, metal: mat.metalness,
          emissao: mat.emissive?.getHex(), forca: mat.emissiveIntensity, mapa: mat.map?.name, porVertice: mat.vertexColors,
          transparente: mat.transparent, opacidade: mat.opacity, lado: mat.side,
        }) - 1);
      }
      no.geo = geos.get(g);
      no.mat = mats.get(mat);
      if (o instanceof THREE.InstancedMesh) {
        no.inst = [...gravar(o.instanceMatrix.array.slice(0, o.count * 16), 'f'), o.count];
        if (o.instanceColor) no.corInst = gravar(o.instanceColor.array.slice(0, o.count * 3), 'f');
      }
    }
    for (const c of o.children) visitar(c, indice);
  };
  visitar(raiz, -1);
  // Amostra do relevo em volta, relativa ao assentamento: serve de chão nas revisões e nos encaixes.
  // As paisagens e a montanha de Khazad-dûm modelam o próprio relevo e precisam de uma amostra mais fina, para a emenda cair no lugar.
  const lado = id in ESBOCOS || id === 'khazad-dum' ? 193 : 65, alcance = Math.max(1.5, Math.min(12, (s.alcance ?? 14) / 2.4));
  const chao: number[] = [];
  for (let j = 0; j < lado; j++) for (let i = 0; i < lado; i++) {
    chao.push(m.altura(em[0] + (i / (lado - 1) * 2 - 1) * alcance, em[1] + (j / (lado - 1) * 2 - 1) * alcance) - h);
  }
  const chave = `${id}--${fase}`;
  writeFileSync(join(saida, `${chave}.bin`), Buffer.concat([...partes, ...(chao.length ? [Buffer.from(Float32Array.from(chao).buffer)] : [])]));
  writeFileSync(join(saida, `${chave}.json`), JSON.stringify({
    id, fase, t, em, h, vista: VISTAS[id], profundos: s.profundos, geos: listaGeos, mats: listaMats, nos, chao: { desloc, lado, alcance },
  }));
  resumo.push({ id, fase, nos: nos.length, mb: +(desloc / 1e6).toFixed(2) });
}
writeFileSync(join(saida, 'resumo.json'), JSON.stringify(resumo));
console.log(`${resumo.length} plantas em ${saida}`);
