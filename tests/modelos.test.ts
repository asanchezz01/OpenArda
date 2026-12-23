// @ts-expect-error o projeto não instala os tipos do Node; o Vitest roda nele
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { tempo } from '../src/core/data';
import { DetalhesReinos, SITIOS } from '../src/render/detalhes';
import { MODELOS, entradaDe, visivelNaFase, type BibliotecaModelos } from '../src/render/modelos';
import { ModeloTerreno } from '../src/terrain/model';

const PASTA = 'public/modelos3d/';
/** A névoa do Cinturão é um efeito de shader, sem maquete. */
const SEM_MAQUETE = new Set(['cinturao-melian']);

/** Todas as fases que a linha do tempo mostra, ano a ano. */
const fases = new Map<string, Set<string>>();
const instantes = ['AL:#al-aman', 'AA:inicio', 'AA:#aa-menegroth', 'AA:#aa-primeira-batalha', 'AA:#aa-silmarils', 'AA:#aa-helcaraxe'].map((r) => tempo.cursor(r));
for (const [era, fim] of [['PE', 590], ['SE', 3441], ['TE', 3021]] as const) for (let ano = 1; ano <= fim; ano++) instantes.push(tempo.tAno(era, ano));
for (const s of SITIOS) {
  const vistas = new Set<string>();
  for (const t of instantes) {
    const f = s.fase(t);
    if (!f) continue;
    vistas.add(f);
    if (s.lugar.id === 'nargothrond') vistas.add(`${f}-corte`);
  }
  fases.set(s.lugar.id, vistas);
}

function nos(arquivo: string): string[] {
  const b = readFileSync(PASTA + arquivo);
  expect(b.toString('latin1', 0, 4)).toBe('glTF');
  return (JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12))).nodes as { name?: string }[]).map((n) => n.name ?? '');
}

describe('modelos do Blender', () => {
  it('há um arquivo para cada sítio em cada fase da linha do tempo', () => {
    const faltam = [...fases].flatMap(([id, fs]) => SEM_MAQUETE.has(id) ? [] : [...fs].filter((f) => {
      const e = entradaDe(id, f);
      return !e || !existsSync(PASTA + e.arquivo);
    }).map((f) => `${id}--${f}`));
    expect(faltam).toEqual([]);
  });

  it('não publica arquivo sem uso', () => {
    const usados = new Set([...fases].flatMap(([id, fs]) => [...fs].map((f) => entradaDe(id, f)?.arquivo)));
    expect(readdirSync(PASTA).filter((f: string) => !usados.has(f.replace(/\.json$/, '.glb')))).toEqual([]);
    expect(Object.values(MODELOS).filter((e) => !usados.has(e.arquivo))).toEqual([]);
  });

  it('os nós por fase citam fases existentes e os nós que a camada move foram preservados', () => {
    for (const [chave, { arquivo }] of Object.entries(MODELOS)) {
      const id = chave.split('--')[0], conhecidas = new Set([...fases.get(id)!].map((f) => f.replace(/-\d+-\d+$/, '')));
      for (const n of nos(arquivo)) {
        if (n.startsWith('se:') && !n.includes('·')) for (const f of n.slice(3).split('#')[0].split('|')) expect(conhecidas, `${arquivo}: ${n}`).toContain(f);
      }
    }
    expect(nos(entradaDe('menegroth', 'integra')!.arquivo)).toContain('Fecho da colina');
    expect(nos(entradaDe('romenna', 'navios')!.arquivo)).toContain('Mar');
    expect(nos(entradaDe('gondolin', 'integra')!.arquivo)).toEqual(expect.arrayContaining(['Amon Gwareth', 'Escadaria']));
    for (const id of ['orfalch-echor', 'rammas-echor', 'emerie', 'hyarastorni', 'noirinan']) expect(nos(entradaDe(id, [...fases.get(id)!][0])!.arquivo)).toContain('Pontos no relevo');
  });

  it('escolhe os nós de cada fase', () => {
    expect(visivelNaFase('se:lago#Khazad-dûm', 'lago')).toBe(true);
    expect(visivelNaFase('se:lago#Khazad-dûm', 'lago-ponte-partida')).toBe(false);
    expect(visivelNaFase('se:integra|ponte', 'ponte')).toBe(true);
    expect(visivelNaFase('se:verao', 'verao-9-7')).toBe(true);
    expect(visivelNaFase('se:verao', 'inverno-8-0')).toBe(false);
    expect(['oeste:9', 'leste:7', 'leste:8'].map((n) => visivelNaFase(n, 'verao-9-7'))).toEqual([true, true, false]);
    expect(visivelNaFase('Base', 'qualquer')).toBe(true);
  });

  it('mostra a versão procedural até o modelo chegar e depois o troca', () => {
    const pronto = new THREE.Group();
    pronto.name = 'modelo.glb';
    const obter = vi.fn<BibliotecaModelos['obter']>().mockReturnValue(undefined);
    const camada = new DetalhesReinos({ obter, adiantar: vi.fn(), iluminar: vi.fn() } as unknown as BibliotecaModelos);
    const sitio = SITIOS.find((s) => s.lugar.id === 'emerie')!, tn = tempo.tAno('SE', 1000), camera = new THREE.PerspectiveCamera();
    const [x, y] = sitio.em ?? sitio.lugar.em;
    camera.position.set(x, y, 2);
    const cor = { value: new THREE.Color() }, u = { uExag: { value: 1 }, uSunDir: { value: new THREE.Vector3(0, 0, 1) }, uSunColor: cor, uSky: cor, uGround: cor, uChaoArea: { value: new THREE.Vector4() } } as unknown as Parameters<DetalhesReinos['atualizar']>[3];
    const visiveis = () => camada.grupo.children.filter((c) => c.visible && !(c instanceof THREE.Light)).map((c) => c.name);
    const seco = { altura: () => 0.5 } as unknown as ModeloTerreno;
    camada.atualizar(tn, camera, seco, u, true);
    expect(visiveis()).toContain('Emerië');
    obter.mockImplementation((id) => id === 'emerie' ? { grupo: pronto } : undefined);
    camada.atualizar(tn, camera, seco, u, true);
    expect(visiveis()).toContain('modelo.glb');
    expect(visiveis()).not.toContain('Emerië');
  });
});
