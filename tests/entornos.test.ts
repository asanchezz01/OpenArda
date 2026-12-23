// @ts-expect-error o projeto não instala os tipos do Node; o Vitest roda nele
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { rios, tempo } from '../src/core/data';
import { ENTORNOS, ESPECIES, type Ponto } from '../src/core/entornos';
import { SITIOS } from '../src/render/detalhes';
import { ChaoAmostrado, Entornos, plantar, type ExtrasModelo } from '../src/render/entorno';
import { MODELOS } from '../src/render/modelos';
import { CampoTracados } from '../src/render/tracados';
import { ASSENTAMENTOS, afastamento } from '../src/terrain/assentamentos';
import { trechoRio } from '../src/terrain/cursos';
import type { DadosTile } from '../src/terrain/tiles';

const posicao = (s: (typeof SITIOS)[number]) => s.em ?? s.lugar.em;

/** Terreno de teste: plano, com água a leste de `costa`. */
function chaoPlano(raio: number, costa = Infinity): ChaoAmostrado {
  const n = 81, passo = (2 * raio) / (n - 1), h = new Float32Array(n * n), agua = new Float32Array(n * n);
  for (let k = 0; k < n * n; k++) h[k] = -raio + (k % n) * passo > costa ? -0.05 : 0.05;
  return new ChaoAmostrado(-raio, -raio, passo, { h, agua, bio: new Float32Array(n * n * 4), extra: new Float32Array(n * n * 4) } as unknown as DadosTile, 0);
}
function plantio(id: string, fase: string, opcoes: { costa?: number; extras?: ExtrasModelo; densidade?: number; rio?: boolean } = {}) {
  const e = { ...ENTORNOS[id], centro: undefined }, campo = new CampoTracados(-e.raio, -e.raio, 2 * e.raio);
  if (opcoes.rio) campo.linha([[0, -e.raio], [0, e.raio]], () => 0.2, 0);
  const g = plantar(e, id, fase, [0, 0], chaoPlano(e.raio * 1.05, opcoes.costa), campo, 0.01, opcoes.extras, opcoes.densidade ?? 1);
  for (;;) { const r = g.next(); if (r.done) return r.value; }
}
const pontos = (p: ReturnType<typeof plantio>) => Array.from({ length: p.plantas.n }, (_, i) => ({ x: p.plantas.a[i * 4], y: p.plantas.a[i * 4 + 1], esp: ESPECIES[p.plantas.b[i * 4 + 2]] }));

describe('entornos dos sítios 3D', () => {
  it('a lista de zonas preservadas acompanha a posição dos sítios', () => {
    for (const s of SITIOS) {
      if (s.lugar.id === 'cinturao-melian') continue;
      const z = ASSENTAMENTOS[s.lugar.id], [x, y] = posicao(s);
      expect(z, s.lugar.id).toBeDefined();
      expect(Math.hypot(z[0] - x, z[1] - y), s.lugar.id).toBeLessThan(0.05);
      expect(afastamento(x, y), s.lugar.id).toBe(0);
    }
    expect(afastamento(0, -2000)).toBe(1);
  });

  it('todo sítio tem receita, texto e ressalva', () => {
    expect(Object.keys(ENTORNOS).sort()).toEqual([...new Set(SITIOS.map((s) => s.lugar.id))].sort());
    for (const [id, e] of Object.entries(ENTORNOS)) {
      expect(e.texto.length, id).toBeGreaterThan(20);
      expect(e.ressalva.length, id).toBeGreaterThan(10);
      for (const m of e.matas) for (const k of Object.keys(m.plantas)) expect(ESPECIES, id).toContain(k);
    }
  });

  it('as espécies têm a mesma ordem no atlas do Blender', () => {
    for (const f of ['arvores.py', 'atelie.py']) {
      const lista = /^ESPECIES = \[(.*)\]/m.exec(readFileSync(`scripts/blender/${f}`, 'utf8'))![1];
      expect(lista.replace(/['\s]/g, '').split(','), f).toEqual([...ESPECIES]);
    }
  });

  it('as formas ficam entre 0 e 1', () => {
    for (const [id, e] of Object.entries(ENTORNOS)) for (let k = 0; k < 60; k++) {
      const x = Math.sin(k * 7.1) * e.raio, y = Math.cos(k * 3.3) * e.raio;
      const p: Ponto = { x, y, r: Math.hypot(x, y), h: Math.sin(k) * 0.5, dec: (k % 7) / 10, rio: (k % 5) / 10, praia: k % 3 ? Infinity : 0.05, floresta: (k % 4) / 3, especie: 1, pantano: (k % 6) / 5, mancha: () => (k % 11) / 10 };
      for (const f of [...e.matas, ...(e.solo ?? [])]) {
        const v = f.onde(p);
        expect(v >= 0 && v <= 1, `${id}: ${v}`).toBe(true);
      }
    }
  });

  it('o plantio se repete, some da água e do chão ocupado e diminui com a densidade', () => {
    const extras: ExtrasModelo = { pegada: { lado: 8, alcance: 1, bits: btoa(String.fromCharCode(...Array(8).fill(255))) } };
    const a = plantio('menegroth', 'integra', { costa: 1.5, extras, rio: true }), b = plantio('menegroth', 'integra', { costa: 1.5, extras, rio: true });
    expect(a.plantas.n).toBeGreaterThan(1000);
    expect(b.plantas.a).toEqual(a.plantas.a);
    const passo = 2 * ENTORNOS.menegroth.raio * 1.05 / 80;
    for (const p of pontos(a)) {
      expect(p.x).toBeLessThan(1.5 + passo);
      expect(Math.max(Math.abs(p.x), Math.abs(p.y))).toBeGreaterThanOrEqual(1);
      expect(Math.abs(p.x)).toBeGreaterThan(0.09);
    }
    const ralo = plantio('menegroth', 'integra', { costa: 1.5, extras, rio: true, densidade: 0.4 });
    expect(ralo.plantas.n / a.plantas.n).toBeGreaterThan(0.3);
    expect(ralo.plantas.n / a.plantas.n).toBeLessThan(0.5);
  });

  it('segue o que os textos descrevem', () => {
    // Neldoreth ao norte, com faias; Region ao sul, com azevinhos
    const men = pontos(plantio('menegroth', 'integra'));
    expect(men.filter((p) => p.y > 1 && p.esp === 'azevinho')).toEqual([]);
    expect(men.filter((p) => p.y < -1 && p.esp === 'azevinho').length).toBeGreaterThan(100);
    expect(men.filter((p) => p.y > 1 && p.esp === 'faia').length).toBeGreaterThan(100);
    // o anel relvado em volta de Caras Galadhon não tem árvores
    const lorien = pontos(plantio('caras-galadhon', 'ativo'));
    expect(lorien.some((p) => p.esp === 'mallorn')).toBe(true);
    expect(Math.min(...lorien.map((p) => Math.hypot(p.x, p.y)))).toBeGreaterThan(0.9);
    // Ithilien só a leste de Osgiliath
    expect(pontos(plantio('osgiliath', 'integra')).filter((p) => p.x < -0.5 && (p.esp === 'cedro' || p.esp === 'oliveira'))).toEqual([]);
  });

  it('os rios continuam passando pelos pontos dos dados junto às maquetes', () => {
    for (const r of rios(tempo.tAno('TE', 2000))) for (let i = 0; i < r.pts!.length - 1; i++) {
      const [x, y] = r.pts![i];
      if (afastamento(x, y) > 0) continue;
      const [a, b] = trechoRio(r, i).pts[0];
      expect(Math.hypot(a - x, b - y), r.id).toBeLessThan(1e-6);
    }
  });

  it('cada maquete publica as plantas e a pegada que o plantio espera', () => {
    for (const [chave, m] of Object.entries(MODELOS)) {
      expect(m.extras, chave).toBe(true);
      const x = JSON.parse(readFileSync(`public/modelos3d/${m.arquivo.replace('.glb', '.json')}`, 'utf8')) as ExtrasModelo;
      if (x.pegada) expect(atob(x.pegada.bits).length, chave).toBe(Math.ceil(x.pegada.lado ** 2 / 8));
      for (const g of x.plantas ?? []) {
        expect(g.dados.length % 7, chave).toBe(0);
        for (let i = 5; i < g.dados.length; i += 7) expect(ESPECIES[g.dados[i]], chave).toBeDefined();
      }
    }
  });

  it('continua a mostrar entornos novos depois de descartar os antigos', async () => {
    const cor = () => ({ value: new THREE.Color() }), dados = (res: number) => ({ h: new Float32Array(res * res).fill(0.05), agua: new Float32Array(res * res), bio: new Float32Array(res * res * 4), extra: new Float32Array(res * res * 4) }) as unknown as DadosTile;
    const camada = new Entornos(async (_a, _x, _y, _t, res) => dados(res + 1), './');
    (camada as unknown as { atlas: THREE.Texture }).atlas = new THREE.Texture();
    camada.densidade = 0.05;
    const u = { uExag: { value: 1 }, uChao: { value: null }, uChaoArea: { value: new THREE.Vector4() }, uFlor: cor(), uTreeColor: cor(), uLamp1Color: cor(), uLamp2Color: cor(), uSunColor: cor() } as unknown as Parameters<Entornos['mostrar']>[3];
    const vistos: THREE.Group[] = [];
    for (const id of ['menegroth', 'nargothrond', 'tirion', 'valmar', 'osgiliath', 'edoras', 'emerie', 'noirinan', 'erebor', 'mithlond', 'ost-in-edhil']) {
      const s = { id, fase: 'x', em: [0, 0] as [number, number], h: 0, folga: 0, t: tempo.tAno('TE', 2000), assinatura: 'a', comMaquete: true };
      let g: THREE.Group | null = null;
      for (let q = 0; q < 200; q++) {
        g = camada.mostrar(s, new THREE.Vector3(), new THREE.Vector3(0, 0, 2), u);
        if (!g) await Promise.resolve();
        camada.avancar(q ? 200 : 0);
      }
      expect(g, id).not.toBeNull();
      vistos.push(g!);
    }
    // cada cena tem seus próprios atributos: descartar uma não apaga os das outras
    const posicoes = vistos.map((g) => (g.children[0].children[0] as THREE.Mesh).geometry.getAttribute('position'));
    expect(new Set(posicoes).size).toBe(posicoes.length);
  });
});
