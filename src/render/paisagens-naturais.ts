// Esboços das paisagens das fotografias (scripts/blender/natureza.py): poucas peças, só enquanto o modelo carrega.
import * as THREE from 'three';
import { lugarPorId } from '../core/data';
import { maquete } from './arquitetura';
import { casco, cilindro, cone, copa, cupula, material } from './oficina';

const CORES = { relva: 0x6f8a41, rocha: 0x77716a, neve: 0xe6ebee, cinza: 0x4a443e, gelo: 0xc4dbe4, agua: 0x3a6a78, onda: 0x2f6f62, claro: 0xefe8d6, madeira: 0x6b4a2e, mata: 0x4a6a36, escura: 0x2c3a28, ouro: 0xd9b34a, prata: 0xd5dcdf, brasa: 0xe0672a, junco: 0x9a9550 };
type Cor = keyof typeof CORES;
type Ponto = [x: number, y: number];

interface Esboco {
  /** Colinas e montanhas: posição, raio e altura (km). */
  morros?: [x: number, y: number, r: number, h: number, cor: Cor, ponta?: boolean][];
  /** Lagos, canais e placas: posição e meios-eixos. */
  placas?: [x: number, y: number, rx: number, ry: number, cor: Cor][];
  /** Árvores: posição, altura e cor da copa. */
  arvores?: [x: number, y: number, h: number, cor: Cor][];
  torres?: [x: number, y: number, r: number, h: number, z?: number][];
  casas?: Ponto[];
  navios?: Ponto[];
}

/** Árvores em volta de uma clareira de raio `r0`. */
const mata = (n: number, r0: number, r1: number, h: number, cor: Cor): Esboco['arvores'] => Array.from({ length: n }, (_, i) => {
  const a = i * 2.39996, r = r0 + (r1 - r0) * Math.sqrt((i + 0.5) / n);
  return [r * Math.cos(a), r * Math.sin(a), h * (0.8 + 0.4 * ((i * 7) % 5) / 5), cor];
});

export const ESBOCOS: Record<string, Esboco | ((fase: string) => Esboco)> = {
  ezellohar: (f) => ({ morros: [[0, 0, 0.42, 0.05, f === 'ruina' ? 'cinza' : 'relva']], arvores: f === 'ruina' ? [] : [[0, 0.16, 0.36, 'prata'], [0, -0.16, 0.36, 'ouro']], torres: f === 'ruina' ? [[0, 0.16, 0.02, 0.24], [0, -0.16, 0.02, 0.24]] : [] }),
  taniquetil: { morros: [[0, 0, 1.6, 0.9, 'neve', true]], torres: [[0, 0, 0.1, 0.5, 0.8], [0.16, 0.1, 0.06, 0.3, 0.7], [-0.16, 0.1, 0.06, 0.3, 0.7]] },
  pelori: { morros: [[-0.9, 1.6, 1.5, 2.2, 'rocha', true], [-0.9, -1.6, 1.5, 2.3, 'rocha', true], [-1.1, 3.6, 1.4, 1.7, 'rocha', true], [-1.1, -3.6, 1.4, 1.6, 'rocha', true]] },
  helcaraxe: { placas: [[-0.5, 0.3, 0.6, 0.4, 'gelo'], [0.5, -0.4, 0.6, 0.4, 'gelo'], [0.3, 0.7, 0.4, 0.3, 'gelo']], morros: [[-0.7, 0.7, 0.2, 0.08, 'gelo', true], [0.8, 0.4, 0.2, 0.07, 'gelo', true]] },
  numenor: { morros: [[0, 0, 0.9, 0.06, 'relva'], [-0.5, 1.3, 0.8, 1.1, 'cinza', true], [-1.7, -0.6, 0.7, 1, 'onda', true]], casas: [[0.2, 0], [0.3, 0.2], [0.35, -0.2], [0.1, -0.35], [0.15, 0.3]] },
  doriath: { placas: [[0, 0, 0.03, 0.5, 'agua']], arvores: mata(26, 0.1, 0.5, 0.2, 'mata') },
  'nan-elmoth': { arvores: mata(24, 0.08, 0.45, 0.28, 'escura') },
  brethil: { placas: [[0.12, 0, 0.03, 0.4, 'agua']], casas: [[0, 0.12], [0.06, 0.16]], arvores: mata(26, 0.2, 0.5, 0.07, 'relva') },
  'cabed-en-aras': { morros: [[-0.35, -0.1, 0.33, 0.16, 'rocha'], [0.35, 0.1, 0.33, 0.16, 'rocha']] },
  ossiriand: { placas: [[0, 0, 0.5, 0.04, 'agua']], arvores: mata(18, 0.16, 0.55, 0.06, 'mata') },
  hithlum: { morros: [[0.2, 1.3, 0.8, 0.3, 'rocha', true], [-0.2, -1.4, 0.8, 0.3, 'rocha', true]], placas: [[0.5, 0, 0.45, 0.22, 'agua'], [-0.4, 0.1, 0.35, 0.16, 'agua'], [-1.1, 0, 0.3, 0.14, 'agua']] },
  dorthonion: (f) => ({ morros: [[0.2, 1.2, 0.5, 0.2, 'rocha']], placas: [[0, 0.1, 0.24, 0.13, 'agua'], [0.1, 0.55, 0.18, 0.1, 'agua']], arvores: mata(24, 0.4, 1, 0.06, f === 'ruina' ? 'escura' : 'mata') }),
  anfauglith: (f) => ({ placas: [[0, 0, 1, 1, f === 'ruina' ? 'cinza' : 'relva']], morros: [[0.4, 0.7, 0.25, 0.05, f === 'ruina' ? 'cinza' : 'relva']] }),
  brithombar: (f) => ({ morros: [[-0.42, 0.1, 0.2, 0.05, 'rocha'], [0.42, 0.12, 0.2, 0.05, 'rocha']], torres: f === 'destruido' ? [[-0.2, -0.2, 0.02, 0.03]] : [[-0.2, -0.2, 0.02, 0.09]], casas: f === 'destruido' ? [] : [[0, 0.16], [0.1, 0.16], [-0.1, 0.16], [0.2, 0.1]], navios: f === 'destruido' ? [] : [[0, -0.05]] }),
  'portos-sirion': (f) => ({ placas: [[-0.2, 0.05, 0.16, 0.12, 'junco'], [0.15, 0.2, 0.2, 0.08, 'junco'], [0.35, -0.1, 0.16, 0.07, 'junco']], casas: f === 'destruido' ? [] : [[-0.2, 0.05], [-0.12, 0.08], [0.1, 0.2]], navios: f === 'destruido' ? [] : [[0.02, 0], [0.08, -0.06]] }),
  'ered-luin': { morros: [[-1.6, 1.4, 1.2, 0.8, 'rocha', true], [-1.6, -1.4, 1.2, 0.8, 'rocha', true]], placas: [[0, 0, 1.6, 0.07, 'agua']], arvores: mata(24, 0.4, 1.6, 0.05, 'mata') },
  'emyn-beraid': { morros: [[0, 0, 0.5, 0.1, 'relva'], [0.1, 0.55, 0.35, 0.06, 'relva'], [-0.1, -0.55, 0.35, 0.06, 'relva']], torres: [[0, 0, 0.026, 0.36, 0.09], [0.06, 0.4, 0.02, 0.2, 0.05], [-0.04, -0.4, 0.02, 0.2, 0.05]] },
  hithaeglir: { morros: [[0, 0, 1.7, 1.4, 'rocha', true], [0, 0, 0.6, 1.6, 'neve', true]] },
  'floresta-trevas': { placas: [[0, 0, 0.5, 0.012, 'madeira']], arvores: mata(26, 0.06, 0.45, 0.2, 'escura') },
  'rio-anduin': { morros: [[0, 0.3, 0.1, 0.012, 'junco'], [-0.05, -0.2, 0.08, 0.01, 'junco'], [0.06, 0.6, 0.07, 0.01, 'junco']], navios: [[-0.1, 0.05]] },
  'campos-de-lis': { placas: [[0, 0, 0.6, 0.05, 'agua'], [0.1, 0.2, 0.3, 0.12, 'junco'], [-0.1, -0.22, 0.3, 0.12, 'junco']] },
  'mar-rhun': { morros: [[0.7, 0.4, 0.2, 0.015, 'junco'], [0.9, -0.3, 0.26, 0.015, 'junco']], arvores: [[0.7, 0.4, 0.04, 'mata'], [0.9, -0.3, 0.04, 'mata']] },
  cuivienen: { morros: [[0.3, 0.95, 0.5, 0.24, 'escura'], [0.3, -0.95, 0.5, 0.24, 'escura'], [0.95, 0, 0.5, 0.2, 'escura']] },
  fangorn: { placas: [[0, 0, 0.4, 0.02, 'agua']], arvores: mata(24, 0.07, 0.42, 0.18, 'mata') },
  rauros: { morros: [[-0.9, 0.3, 0.6, 0.32, 'relva'], [0.9, 0.3, 0.6, 0.32, 'relva'], [0, 0.75, 0.11, 0.42, 'rocha']], placas: [[0, 0.8, 0.5, 0.75, 'agua']] },
  'ered-nimrais': { morros: [[0, 0, 0.5, 0.12, 'relva'], [-0.9, -0.5, 0.4, 0.09, 'relva'], [0.9, -0.6, 0.4, 0.09, 'relva']], torres: [[0, 0, 0.02, 0.04, 0.12]] },
  orodruin: { morros: [[0, 0, 1.7, 0.6, 'cinza', true], [0, 0, 0.14, 0.62, 'brasa']] },
  mordor: { morros: [[-1, 0.9, 0.5, 0.2, 'cinza', true], [1, 0.9, 0.5, 0.2, 'cinza', true]], placas: [[0, 0, 0.14, 0.1, 'rocha'], [0.4, 0.3, 0.12, 0.09, 'rocha'], [-0.4, 0.2, 0.12, 0.09, 'rocha']] },
  dagorlad: { placas: [[0, 0, 0.3, 0.18, 'agua'], [0.4, 0.2, 0.16, 0.1, 'agua'], [-0.35, -0.2, 0.18, 0.1, 'agua']] },
  belegaer: { morros: [[0.35, 0.35, 0.5, 0.16, 'rocha'], [0.5, -0.1, 0.4, 0.14, 'rocha']], navios: [[-0.7, -0.6]] },
};

function criar(id: string, fase: string) {
  const receita = ESBOCOS[id], e = typeof receita === 'function' ? receita(fase) : receita;
  const o = maquete(lugarPorId.get(id)!.nome, 3019), m = (c: Cor) => (mats[c] ??= material(CORES[c], c === 'agua' || c === 'onda' ? { roughness: 0.3 } : {}));
  for (const [x, y, r, h, cor, ponta] of e.morros ?? []) if (ponta) o.peca(cone, m(cor), x, y, h / 2 - 0.004, r, r, h); else o.peca(cupula, m(cor), x, y, -0.004, r, r, h);
  for (const [x, y, rx, ry, cor] of e.placas ?? []) o.peca(cilindro, m(cor), x, y, 0.002, rx, ry, 0.004);
  for (const [x, y, h, cor] of e.arvores ?? []) {
    o.peca(cilindro, m('madeira'), x, y, h * 0.3, h * 0.035, h * 0.035, h * 0.6);
    o.peca(copa, m(cor), x, y, h * 0.72, h * 0.24, h * 0.24, h * 0.28);
  }
  for (const [x, y, r, h, z = 0] of e.torres ?? []) o.torre(m('claro'), x, y, r, h, z, m('claro'));
  for (const [x, y] of e.casas ?? []) o.casa(m('claro'), m('junco'), x, y, 0.004, 0.036, 0.026, 0.02, 0.2);
  for (const [x, y] of e.navios ?? []) o.peca(casco, m('claro'), x, y, 0, 0.05, 0.014, 0.01, 0.6);
  return o.montar();
}
const mats: Partial<Record<Cor, THREE.Material>> = {};

export const PAISAGENS: Record<string, (fase: string) => THREE.Group> = Object.fromEntries(Object.keys(ESBOCOS).map((id) => [id, (fase: string) => criar(id, fase)]));
