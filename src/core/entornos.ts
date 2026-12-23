// Entornos dos sítios em 3D: vegetação, lavouras, riachos e chão em volta das maquetes, conforme os textos.
// `texto` resume o que a obra descreve; `ressalva` diz o que é interpretação do atlas (posições, densidades, espécies).
// As coordenadas são locais: km a partir do centro da maquete, x para leste e y para norte.
import { smoothstep } from '../terrain/noise';
import { ativo } from './data';
import type { Pt } from './types';

/** A ordem é a das faixas do atlas de vistas feito no Blender (scripts/blender/arvores.py). */
export const ESPECIES = ['carvalho', 'faia', 'betula', 'salgueiro', 'pinheiro', 'abeto', 'cipreste', 'cedro', 'azevinho', 'mallorn', 'oliveira', 'pomar', 'laburno', 'perene', 'nevada', 'morta', 'arbusto', 'junco', 'tufo'] as const;
export type Especie = (typeof ESPECIES)[number];

/** O que se sabe de um ponto do chão ao decidir se algo cresce ali. */
export interface Ponto {
  x: number; y: number;
  /** Distância ao centro (km). */
  r: number;
  /** Altitude em relação ao centro, sem exagero (km). */
  h: number;
  /** Inclinação (tangente, sem exagero). */
  dec: number;
  /** Distância à margem do curso d'água mais próximo (km). */
  rio: number;
  /** Distância aproximada à margem do mar ou do lago (km); infinita sem água por perto. */
  praia: number;
  floresta: number; especie: number; pantano: number;
  /** Manchas suaves entre 0 e 1, com `escala` em km. */
  mancha: (escala: number) => number;
}
export type Forma = (p: Ponto) => number;
export type Plantas = Partial<Record<Especie, number>>;
export interface Mata { onde: Forma; plantas: Plantas; dens: number; alt?: [min: number, max: number]; tom?: number; fases?: RegExp }
export type Solo = 'cultivo' | 'flores' | 'queimado' | 'relva';
export interface Entorno {
  raio: number;
  /** Centro da área em relação à maquete (km), quando ela não fica no meio. As formas são medidas a partir dele. */
  centro?: Pt;
  /** Distância entre as árvores mais densas (km). */
  passo?: number;
  matas: Mata[];
  solo?: { canal: Solo; onde: Forma; fases?: RegExp }[];
  /** Cor das flores do prado. */
  flor?: number;
  texto: string;
  ressalva: string;
}

// ---------------------------------------------------------------- formas
const anel = (r0: number, r1: number, b = 0.15): Forma => (p) => smoothstep(r0 - b, r0 + b, p.r) * (1 - smoothstep(r1 - b, r1 + b, p.r));
const disco = (x: number, y: number, r: number, b = 0.12): Forma => (p) => 1 - smoothstep(r - b, r + b, Math.hypot(p.x - x, p.y - y));
const faixa = (pts: Pt[], larg: number): Forma => (p) => {
  let d = Infinity;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, ay] = pts[i], dx = pts[i + 1][0] - ax, dy = pts[i + 1][1] - ay, t = Math.max(0, Math.min(1, ((p.x - ax) * dx + (p.y - ay) * dy) / (dx * dx + dy * dy)));
    d = Math.min(d, Math.hypot(p.x - ax - t * dx, p.y - ay - t * dy));
  }
  return 1 - smoothstep(larg * 0.7, larg * 1.2, d);
};
const e = (...f: Forma[]): Forma => (p) => f.reduce((v, g) => (v > 0 ? v * g(p) : 0), 1);
const ou = (...f: Forma[]): Forma => (p) => Math.max(...f.map((g) => g(p)));
const nao = (f: Forma): Forma => (p) => 1 - f(p);
const capoes = (limiar = 0.62, escala = 0.7): Forma => (p) => smoothstep(limiar, limiar + 0.1, p.mancha(escala));
const margem = (km: number): Forma => (p) => 1 - smoothstep(km * 0.4, km, p.rio);
const praia = (km: number): Forma => (p) => 1 - smoothstep(km * 0.4, km, p.praia);
const encosta = (a: number, b: number): Forma => (p) => smoothstep(a, b, p.dec);
const plano = (a = 0.05, b = 0.14): Forma => (p) => 1 - smoothstep(a, b, p.dec);
const acima = (a: number, b: number): Forma => (p) => smoothstep(a, b, p.h);
const abaixo = (a: number, b: number): Forma => (p) => 1 - smoothstep(a, b, p.h);
const leste: Forma = (p) => smoothstep(-0.1, 0.2, p.x), oeste: Forma = (p) => smoothstep(-0.1, 0.2, -p.x);
const norte: Forma = (p) => smoothstep(-0.1, 0.2, p.y), sul: Forma = (p) => smoothstep(-0.1, 0.2, -p.y);
const tudo: Forma = () => 1;

/** Talhões das lavouras; a mesma conta está no shader do terreno, para as sebes caírem nas divisas. */
export function divisa(x: number, y: number): number {
  const u = x * 0.94 + y * 0.342, v = -x * 0.342 + y * 0.94, fila = Math.floor(v / 0.19), des = fila * 0.618034;
  const a = (v / 0.19 - fila) * 0.19, uu = u + (des - Math.floor(des)) * 0.27, b = (uu / 0.27 - Math.floor(uu / 0.27)) * 0.27;
  return Math.min(a, 0.19 - a, b, 0.27 - b);
}
const sebes: Forma = (p) => (divisa(p.x, p.y) < 0.011 ? 1 : 0);
const pomarEm = (onde: Forma): Forma => (p) => onde(p) * ((Math.floor(p.x / 0.27 + 40) * 7 + Math.floor(p.y / 0.19 + 40) * 5) % 9 === 0 ? 1 : 0);

// ---------------------------------------------------------------- conjuntos que se repetem
const RIPARIA: Mata = { onde: margem(0.13), plantas: { salgueiro: 5, betula: 1, arbusto: 3, junco: 4 }, dens: 0.34, alt: [0.012, 0.024] };
const juncal = (dens = 0.6): Mata => ({ onde: ou(praia(0.09), margem(0.05)), plantas: { junco: 6, arbusto: 1 }, dens, alt: [0.007, 0.012] });
const campoAberto = (plantas: Plantas, dens = 0.5, limiar = 0.66): Mata[] => [
  { onde: capoes(limiar), plantas, dens }, { onde: tudo, plantas: { arbusto: 3, ...plantas }, dens: 0.014 },
];
const lavoura = (onde: Forma, arvores: Plantas = { carvalho: 3, faia: 1, arbusto: 5 }): Mata[] => [
  { onde: pomarEm(onde), plantas: { pomar: 1 }, dens: 0.55, alt: [0.012, 0.018] }, { onde: e(onde, sebes), plantas: arvores, dens: 0.34, alt: [0.012, 0.026] },
];
const lavrado = (onde: Forma): Forma => e(onde, plano(0.05, 0.11), (p) => smoothstep(0.05, 0.12, Math.min(p.rio, p.praia)));

const pelennor = lavrado(tudo);
/** Dentro do traçado oval do muro (o mesmo de `rammas` em scripts/blender/ermos.py). */
const noMuro: Forma = (p) => 1 - smoothstep(0.93, 0.975, Math.hypot(p.x / 11, p.y / (8 + p.x / 11)));
const NO_PASTO = /^(?!.*(ruina|abandon|incend|sem-arvore|morgul|smaug)).*$/;
const mallorns: Plantas = { mallorn: 1 };

export const ENTORNOS: Record<string, Entorno> = {
  // ------------------------------------------------ Beleriand
  gondolin: {
    raio: 16, passo: 0.085, flor: 0xffffff,
    matas: [
      { ...RIPARIA, dens: 0.2 }, { onde: e(anel(5, 16, 0.6), encosta(0.05, 0.14)), plantas: { pinheiro: 3, abeto: 2 }, dens: 0.62, alt: [0.03, 0.05] },
      { onde: e(anel(2.6, 16, 0.4), capoes(0.66, 1.6)), plantas: { faia: 2, betula: 2, carvalho: 1 }, dens: 0.55, alt: [0.026, 0.044] }, { onde: tudo, plantas: { carvalho: 1, arbusto: 2 }, dens: 0.006 },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: e(anel(1.2, 5), capoes(0.5, 0.6)) }, { canal: 'queimado', onde: capoes(0.45, 1.1), fases: /ruina/ }],
    texto: 'Tumladen é uma planície verde e lisa, leito de um antigo lago, cercada pelas Echoriath. Relva e uilos, flores brancas de sempre, cobrem o caminho até a cidade.',
    ressalva: 'Os bosques ralos ao pé das montanhas e a extensão das flores são interpretações.',
  },
  'orfalch-echor': {
    raio: 13, passo: 0.07, flor: 0xffffff,
    matas: [
      { onde: e((p) => smoothstep(0.3, 0.6, p.floresta), abaixo(1.1, 1.6)), plantas: { pinheiro: 3, abeto: 2, faia: 1 }, dens: 0.7, alt: [0.03, 0.05] },
      { onde: e(encosta(0.12, 0.3), capoes(0.5, 1), abaixo(1.1, 1.6)), plantas: { pinheiro: 4, abeto: 2 }, dens: 0.4 },
    ],
    texto: 'A ravina corta as montanhas entre paredes altas até a planície de Tumladen.',
    ressalva: 'Os pinheiros nas encostas externas são interpretação.',
  },
  menegroth: {
    raio: 3.4, passo: 0.021, flor: 0xf6fbef,
    matas: [
      { ...RIPARIA, dens: 0.4 }, { onde: e(norte, anel(0.35, 9)), plantas: { faia: 12, betula: 1, arbusto: 1 }, dens: 0.8, alt: [0.024, 0.04] },
      { onde: e(sul, anel(0.35, 9)), plantas: { azevinho: 6, carvalho: 5, arbusto: 2 }, dens: 0.86, alt: [0.015, 0.03] },
      { onde: anel(0.25, 0.8), plantas: { faia: 6, azevinho: 2 }, dens: 0.35, alt: [0.02, 0.034] },
    ],
    solo: [{ canal: 'relva', onde: tudo, fases: /integra/ }, { canal: 'flores', onde: e(anel(0, 1.6), capoes(0.6, 0.2)), fases: /integra/ }],
    texto: 'O Esgalduin separa as faias de Neldoreth, ao norte, da mata densa de Region, ao sul, onde crescem azevinhos. Niphredil floresceu ali no nascimento de Lúthien.',
    ressalva: 'A densidade das matas, as clareiras e a posição das flores são interpretações.',
  },
  'cinturao-melian': { raio: 0, matas: [], texto: 'As florestas de Doriath já estão no relevo do atlas.', ressalva: 'O Cinturão era invisível; a camada só marca o limite.' },
  nargothrond: {
    raio: 3.6, passo: 0.022,
    matas: [
      { ...RIPARIA, dens: 0.4 }, { onde: e(oeste, ou(encosta(0.06, 0.14), acima(0.04, 0.09))), plantas: { carvalho: 5, faia: 3, pinheiro: 2, arbusto: 1 }, dens: 0.78, alt: [0.02, 0.034] },
      { onde: e(oeste, anel(0.8, 9)), plantas: { carvalho: 4, faia: 2, betula: 1, arbusto: 2 }, dens: 0.42 }, ...campoAberto({ carvalho: 2, arbusto: 2 }, 0.4, 0.74),
    ],
    solo: [{ canal: 'relva', onde: leste, fases: /integra|ponte/ }, { canal: 'queimado', onde: e(leste, disco(1.4, 0.4, 2.4, 1)), fases: /glaurung|abandonada/ }],
    texto: 'As portas ficam na garganta do Narog, sob as colinas cobertas de mata de Taur-en-Faroth. O Ringwil despenca das alturas e entra no rio. A leste estende-se a planície guardada.',
    ressalva: 'O traçado do Ringwil, as espécies da mata e a área queimada por Glaurung são interpretações.',
  },
  angband: {
    raio: 24, passo: 0.16, matas: [{ onde: e(anel(1, 24), capoes(0.6)), plantas: { morta: 1 }, dens: 0.12 }], solo: [{ canal: 'queimado', onde: tudo }],
    texto: 'Diante das portas há um deserto de poeira, escória e covas, sob as fumaças das Thangorodrim.', ressalva: 'O desenho do ermo é interpretação.',
  },
  // ------------------------------------------------ Aman
  tirion: {
    raio: 3.6, passo: 0.026, flor: 0xfff3c0,
    matas: [
      { onde: e(anel(1.1, 3.6), capoes(0.56, 0.6), abaixo(0.05, 0.12)), plantas: { nevada: 2, faia: 3, betula: 2, perene: 1 }, dens: 0.5 },
      { onde: e(anel(1.0, 1.5, 0.08), capoes(0.4, 0.3)), plantas: { cipreste: 2, nevada: 2 }, dens: 0.35 }, { onde: encosta(0.1, 0.2), plantas: { pinheiro: 3, perene: 2 }, dens: 0.3 }, { onde: tudo, plantas: { faia: 1, nevada: 1 }, dens: 0.012 },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.45, 0.5) }],
    texto: 'Túna é uma colina verde no Calacirya, aberta para o mar e para a luz das Árvores. Galathilion crescia na cidade.', ressalva: 'Os bosques e os jardins em volta da colina são interpretações.',
  },
  valmar: {
    raio: 4, passo: 0.026, flor: 0xffe27a,
    matas: [
      { onde: e(anel(1.15, 4), capoes(0.57, 0.6)), plantas: { laburno: 2, perene: 2, faia: 2, nevada: 1 }, dens: 0.55 },
      { onde: e(anel(1, 1.3, 0.05)), plantas: { cipreste: 1 }, dens: 0.25 }, { onde: tudo, plantas: { faia: 1, laburno: 1 }, dens: 0.012 },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.45, 0.5) }],
    texto: 'Valmar fica na planície verde de Valinor, com o monte Ezellohar e as Duas Árvores diante do portão ocidental.', ressalva: 'No atlas, Ezellohar aparece mais a oeste, em lugar próprio. As espécies e os prados são interpretações.',
  },
  avallone: {
    raio: 3.8, passo: 0.024, flor: 0xffffff,
    matas: [
      { onde: e(ou(encosta(0.02, 0.06), capoes(0.5, 0.5)), nao(praia(0.12))), plantas: { mallorn: 1, nevada: 3, perene: 3, faia: 2, cipreste: 1 }, dens: 0.55 }, { onde: tudo, plantas: { perene: 1, nevada: 1 }, dens: 0.03 },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.48, 0.4) }],
    texto: 'Tol Eressëa é uma terra de jardins e flores; dela vieram as árvores perfumadas e os mallorns de Númenor.', ressalva: 'A distribuição dos jardins é interpretação.',
  },
  // ------------------------------------------------ Númenor
  armenelos: {
    raio: 4, passo: 0.026, flor: 0xf4e3a0,
    matas: [
      ...lavoura(e(lavrado(anel(1.2, 3.2, 0.2)), capoes(0.42, 1.3)), { carvalho: 3, laburno: 2, arbusto: 4 }), RIPARIA,
      { onde: e(anel(1.15, 4), capoes(0.68, 0.6)), plantas: { carvalho: 3, faia: 2, laburno: 1 }, dens: 0.5 }, { onde: tudo, plantas: { carvalho: 2, arbusto: 2 }, dens: 0.01 },
    ],
    solo: [{ canal: 'cultivo', onde: e(lavrado(anel(1.2, 3.2, 0.2)), capoes(0.42, 1.3)) }, { canal: 'relva', onde: tudo }],
    texto: 'O Mittalmar é uma terra alta de pastagens e baixas colinas, com poucas árvores. Armenelos fica perto do Meneltarma.', ressalva: 'As lavouras e os pomares junto à cidade são interpretações.',
  },
  romenna: {
    raio: 3.4, passo: 0.024,
    matas: [...lavoura(e(lavrado(tudo), capoes(0.55, 1))), { onde: e(encosta(0.03, 0.09), nao(praia(0.05))), plantas: { pinheiro: 3, carvalho: 3, arbusto: 2 }, dens: 0.4 }, ...campoAberto({ carvalho: 2, pinheiro: 2 }, 0.45, 0.62)],
    solo: [{ canal: 'cultivo', onde: e(lavrado(tudo), capoes(0.55, 1)) }],
    texto: 'O porto do leste abre-se no fim do braço de mar, com as casas e os estaleiros junto à água.', ressalva: 'Os pinhais e as lavouras são interpretações, ligadas à fome de madeira dos estaleiros.',
  },
  'tol-uinen': { raio: 0, matas: [], texto: 'Ilhota no meio da baía de Rómenna, que Uinen teria posto ali.', ressalva: 'A vegetação em volta da baía é a de Rómenna.' },
  meneltarma: {
    raio: 13, passo: 0.075, flor: 0xf4e3a0,
    matas: [{ onde: e(anel(6, 13, 0.8), capoes(0.62, 1.6), abaixo(-1.7, -1.3)), plantas: { carvalho: 3, faia: 2, laburno: 1, arbusto: 2 }, dens: 0.45 }, { onde: e(anel(5, 13), abaixo(-1.7, -1.3)), plantas: { arbusto: 2, carvalho: 1 }, dens: 0.012 }],
    solo: [{ canal: 'relva', onde: tudo }],
    texto: 'As encostas baixas sobem suaves e cobertas de relva; mais acima a montanha fica íngreme. No cume não havia construção alguma.', ressalva: 'Os bosques ao pé da montanha são interpretação; o cume fica sem árvores.',
  },
  noirinan: {
    raio: 3.6, passo: 0.026,
    matas: [{ ...RIPARIA }, { onde: e(anel(0.9, 3.6), encosta(0.05, 0.12)), plantas: { cipreste: 1, carvalho: 2, arbusto: 3 }, dens: 0.2 }, { onde: faixa([[-0.2, -0.5], [0.1, -1.6], [0.4, -3]], 0.09), plantas: { cipreste: 1 }, dens: 0.4 }, ...campoAberto({ carvalho: 1, arbusto: 2 }, 0.4, 0.72)],
    solo: [{ canal: 'relva', onde: tudo }],
    texto: 'O Vale das Tumbas fica entre as raízes do sul do Meneltarma; perto dali nasce o Siril.', ressalva: 'Os ciprestes ao longo do vale são uma escolha artística.',
  },
  emerie: {
    raio: 3.4, passo: 0.024, flor: 0xffffff,
    matas: [{ onde: e(anel(0.5, 3.4), capoes(0.74, 0.5)), plantas: { carvalho: 2, faia: 2, arbusto: 2 }, dens: 0.5 }, { onde: tudo, plantas: { arbusto: 3, carvalho: 1 }, dens: 0.008 }, RIPARIA],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.62, 0.35) }],
    texto: 'Emerië é uma terra de relva e rebanhos; Erendis ouvia ali apenas os balidos das ovelhas, longe das árvores e do mar.', ressalva: 'Os poucos capões são interpretação.',
  },
  hyarastorni: {
    raio: 3.4, passo: 0.024, flor: 0xffe27a,
    matas: [{ onde: e(anel(0.45, 3.4), capoes(0.56, 0.8)), plantas: { laburno: 7, carvalho: 1, arbusto: 1 }, dens: 0.6, alt: [0.012, 0.02] }, ...lavoura(e(lavrado(anel(0.4, 1.5)), nao(capoes(0.54, 0.8)))), { onde: tudo, plantas: { laburno: 1, arbusto: 1 }, dens: 0.012 }],
    solo: [{ canal: 'cultivo', onde: e(lavrado(anel(0.4, 1.5)), nao(capoes(0.54, 0.8))) }, { canal: 'relva', onde: tudo }],
    texto: 'O laurinquë, de longos cachos de flores amarelas, crescia no Hyarrostar e era plantado pela beleza e pela madeira.', ressalva: 'A presença de laurinquë junto a esta casa e as roças em volta são interpretações.',
  },
  andunie: {
    raio: 3.4, passo: 0.022,
    matas: [
      { onde: e(acima(0.012, 0.03), nao(praia(0.2))), plantas: { betula: 5, faia: 5, arbusto: 1 }, dens: 0.7 }, { onde: e(capoes(0.45, 0.5), nao(praia(0.08))), plantas: { carvalho: 6, faia: 1, arbusto: 1 }, dens: 0.55 }, { onde: nao(praia(0.05)), plantas: { arbusto: 3, carvalho: 1 }, dens: 0.06 },
    ],
    texto: 'No oeste e no norte da ilha as matas eram de faias e bétulas nas alturas, e de carvalhos e olmos nos vales mais baixos.', ressalva: 'A distância entre a mata e o porto é interpretação.',
  },
  'grande-armada': { raio: 0, matas: [], texto: 'A frota se reuniu ao largo da costa oeste, diante de Andúnië.', ressalva: 'A mata da costa é interpretação.' },
  eldalonde: {
    raio: 3.6, passo: 0.021, flor: 0xffffff,
    matas: [
      { ...RIPARIA, plantas: { nevada: 2, perene: 3, junco: 3 }, dens: 0.3 }, { onde: e(nao(praia(0.09)), capoes(0.62, 0.7)), plantas: mallorns, dens: 0.42, alt: [0.04, 0.062] },
      { onde: nao(praia(0.08)), plantas: { perene: 6, nevada: 4, laburno: 1, azevinho: 1 }, dens: 0.6, alt: [0.015, 0.028] },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.4, 0.4) }],
    texto: 'Nísimaldar, a terra das Árvores Perfumadas trazidas de Eressëa: oiolairë, lairelossë, nessamelda, vardarianna, taniquelassë, yavannamírë. Só ali, em Númenor, o malinornë chegava à sua altura.',
    ressalva: 'As formas das árvores são recriações: o texto dá poucos traços de cada uma, e o mallorn segue a descrição do conto.',
  },
  nindamos: {
    raio: 3.4, passo: 0.017,
    matas: [{ onde: e(ou(praia(0.5), margem(0.45)), capoes(0.4, 0.22)), plantas: { junco: 14, arbusto: 1 }, dens: 0.75, alt: [0.006, 0.011] }, { onde: e(nao(praia(0.4)), capoes(0.6, 0.5)), plantas: { salgueiro: 4, arbusto: 3 }, dens: 0.4, alt: [0.012, 0.02] }, { onde: tudo, plantas: { junco: 5, arbusto: 2 }, dens: 0.05, alt: [0.006, 0.012] }],
    texto: 'Junto à foz, o Siril corre lento entre charcos e juncais, e seus braços mudam de lugar nas areias. As praias do sul são brancas e extensas.', ressalva: 'O desenho dos charcos é interpretação.',
  },
  // ------------------------------------------------ Eriador
  annuminas: {
    raio: 3.6, passo: 0.023,
    matas: [juncal(0.45), { onde: e(ou(encosta(0.03, 0.07), acima(0.03, 0.08)), nao(praia(0.12))), plantas: { pinheiro: 4, betula: 3, carvalho: 2, arbusto: 2 }, dens: 0.55 }, ...lavoura(e(lavrado(anel(0.9, 2.6)), capoes(0.5, 0.9))).map((m) => ({ ...m, fases: /ativo/ })), { onde: anel(0.4, 1.4), plantas: { betula: 3, arbusto: 4, carvalho: 1 }, dens: 0.25, fases: /abandonado/ }, ...campoAberto({ betula: 2, carvalho: 2 }, 0.45, 0.62)],
    solo: [{ canal: 'cultivo', onde: e(lavrado(anel(0.9, 2.6)), capoes(0.5, 0.9)), fases: /ativo/ }],
    texto: 'A cidade ficava à beira do Nenuial, o Lago do Crepúsculo, sob as Colinas de Evendim.', ressalva: 'As matas, os juncais e os campos são interpretações. No abandono, o mato avança até os muros.',
  },
  fornost: {
    raio: 3.6, passo: 0.025,
    matas: [{ onde: e(anel(0.9, 3.6), capoes(0.68, 0.7)), plantas: { carvalho: 2, betula: 2, pinheiro: 1, arbusto: 3 }, dens: 0.42 }, ...lavoura(e(lavrado(anel(0.8, 2.4)), sul)).map((m) => ({ ...m, fases: /ativo/ })), { onde: anel(0.4, 3.6), plantas: { arbusto: 5, betula: 1, morta: 1 }, dens: 0.05, fases: /ruina/ }, { onde: tudo, plantas: { arbusto: 4, carvalho: 1 }, dens: 0.015 }],
    solo: [{ canal: 'cultivo', onde: e(lavrado(anel(0.8, 2.4)), sul), fases: /ativo/ }],
    texto: 'A fortaleza do norte ficava nas Colinas do Norte, terras abertas; as ruínas ganharam o nome de Fosso dos Mortos e a relva as cobriu.', ressalva: 'A roça ao sul e os poucos bosques são interpretações.',
  },
  mithlond: {
    raio: 3.6, passo: 0.023,
    matas: [{ onde: e(capoes(0.45, 0.6), nao(praia(0.1))), plantas: { betula: 5, faia: 2, salgueiro: 1, arbusto: 1 }, dens: 0.55 }, { onde: nao(praia(0.05)), plantas: { betula: 2, arbusto: 3 }, dens: 0.05 }, juncal(0.3)],
    solo: [{ canal: 'relva', onde: tudo }],
    texto: 'Os Portos Cinzentos ficam na foz do Lhûn, no fundo do golfo, entre as margens do rio e as colinas de Lindon.', ressalva: 'Os bosques de bétulas são interpretação.',
  },
  'ost-in-edhil': {
    raio: 3.6, passo: 0.021,
    matas: [RIPARIA, { onde: capoes(0.42, 0.7), plantas: { azevinho: 10, carvalho: 1, arbusto: 1 }, dens: 0.66, alt: [0.013, 0.024] }, { onde: tudo, plantas: { azevinho: 4, arbusto: 1 }, dens: 0.045, alt: [0.012, 0.022] }],
    solo: [{ canal: 'relva', onde: tudo, fases: /ativo/ }, { canal: 'queimado', onde: anel(0, 1.6, 0.5), fases: /destruido/ }],
    texto: 'Eregion é Azevim: a terra dos Elfos-ferreiros tinha o azevinho por sinal, e as árvores ainda marcavam seus limites na Terceira Era.', ressalva: 'A densidade dos bosques é interpretação.',
  },
  'carn-dum': {
    raio: 3.2, passo: 0.03, matas: [{ onde: capoes(0.6, 0.5), plantas: { morta: 3, abeto: 1 }, dens: 0.09 }], solo: [{ canal: 'queimado', onde: anel(0, 2.6, 0.8) }],
    texto: 'A fortaleza do Rei-bruxo fica no extremo norte das Montanhas da Névoa, em Angmar.', ressalva: 'O ermo ao redor é interpretação; o texto quase não descreve o lugar.',
  },
  // ------------------------------------------------ Rhovanion
  'khazad-dum': {
    raio: 3.8, passo: 0.023, flor: 0xf4f0d8,
    matas: [
      { onde: ou(disco(-1.03, 0.06, 0.03, 0.01), disco(-1.03, -0.1, 0.03, 0.01)), plantas: { azevinho: 1 }, dens: 0.8, alt: [0.03, 0.036] },
      { onde: e(leste, encosta(0.08, 0.2), abaixo(0.5, 0.8)), plantas: { pinheiro: 5, abeto: 3 }, dens: 0.6 }, { onde: e(leste, margem(0.2)), plantas: { abeto: 3, betula: 1, arbusto: 2 }, dens: 0.35 },
      { onde: e(oeste, margem(0.12)), plantas: { azevinho: 2, arbusto: 4, morta: 1 }, dens: 0.16 }, { onde: abaixo(0.4, 0.7), plantas: { arbusto: 4, pinheiro: 1 }, dens: 0.04 },
    ],
    solo: [{ canal: 'relva', onde: e(leste, abaixo(0.12, 0.35)) }],
    texto: 'A oeste, o Sirannon e dois grandes azevinhos guardam as portas de Durin. A leste, no Vale do Riacho Escuro, ficam o Kheled-zâram, comprido e oval, a Pedra de Durin e as nascentes do Veio-de-Prata, abaixo de encostas com abetos.',
    ressalva: 'As distâncias foram encurtadas na maquete. O tamanho e a posição do lago são aproximados.',
  },
  'caras-galadhon': {
    raio: 3.6, passo: 0.026, flor: 0xffe98a,
    matas: [{ onde: e(anel(1.0, 9, 0.05), margem(0.1)), plantas: { mallorn: 2, faia: 1, arbusto: 2 }, dens: 0.4 }, { onde: anel(1.02, 9, 0.05), plantas: { mallorn: 14, faia: 1, betula: 1 }, dens: 0.72, alt: [0.036, 0.062] }],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: ou(anel(0.55, 1.05, 0.08), capoes(0.5, 0.3)) }],
    texto: 'Antes da cidade há um largo espaço sem árvores, em círculo, até o fosso. Em volta cresce a mata dourada de mallorns, com elanor e niphredil na relva.',
    ressalva: 'A largura do espaço aberto e a altura das árvores são aproximadas.',
  },
  'saloes-thranduil': {
    raio: 3.4, passo: 0.02,
    matas: [{ onde: margem(0.03), plantas: { faia: 3, junco: 2 }, dens: 0.5 }, { onde: anel(0.4, 9), plantas: { faia: 7, carvalho: 3, abeto: 2, arbusto: 1 }, dens: 0.86, alt: [0.022, 0.038] }, { onde: tudo, plantas: { faia: 3, abeto: 1 }, dens: 0.4 }],
    texto: 'As faias descem até a beira do Rio da Floresta, diante dos portões do rei. Perto dos Elfos a mata é menos escura.', ressalva: 'A mistura de carvalhos e abetos é interpretação.',
  },
  erebor: {
    raio: 4, passo: 0.024,
    matas: [
      { ...RIPARIA, fases: /thrain|integra|restaurada/ }, { onde: e(encosta(0.06, 0.16), abaixo(0.35, 0.6)), plantas: { pinheiro: 6, abeto: 2 }, dens: 0.6, fases: /thrain|integra|restaurada/ },
      ...lavoura(e(lavrado(sul), abaixo(-0.15, -0.05))).map((m) => ({ ...m, fases: /thrain|integra|restaurada/ })), { onde: e(sul, capoes(0.6, 0.7)), plantas: { carvalho: 3, faia: 1, betula: 1 }, dens: 0.45, fases: /thrain|integra|restaurada/ },
      { onde: abaixo(0.3, 0.6), plantas: { morta: 6, arbusto: 1 }, dens: 0.03, tom: 0x4a4038, fases: /smaug|abandonado/ },
    ],
    solo: [{ canal: 'cultivo', onde: e(lavrado(sul), abaixo(-0.15, -0.05)), fases: /thrain|integra|restaurada/ }, { canal: 'queimado', onde: e(tudo, (p) => 1 - smoothstep(3, 4, p.r)), fases: /smaug|abandonado/ }],
    texto: 'O Celduin sai pelo Portão da Frente e contorna o vale de Valle. Havia pinheiros nas encostas e campos férteis; com Smaug, a terra ficou nua, só com tocos enegrecidos, até a restauração.',
    ressalva: 'A extensão dos campos e dos pinhais em cada fase é interpretação.',
  },
  // ------------------------------------------------ Rohan
  edoras: {
    raio: 4, passo: 0.024, flor: 0xffffff,
    matas: [{ onde: margem(0.16), plantas: { salgueiro: 9, arbusto: 2, junco: 2 }, dens: 0.6, alt: [0.012, 0.022] }, { onde: e(sul, encosta(0.05, 0.12)), plantas: { pinheiro: 3, abeto: 2 }, dens: 0.5 }, { onde: e(anel(1, 4), capoes(0.76, 0.5)), plantas: { carvalho: 1, salgueiro: 1, arbusto: 2 }, dens: 0.4 }, { onde: tudo, plantas: { arbusto: 1 }, dens: 0.006 }],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: e(faixa([[0, 0.8], [0, 1.25]], 0.09)) }],
    texto: 'O Snowbourn desce do vale, passa ao pé da colina e segue para as planícies verdes, com muitos salgueiros nas margens. Simbelmynë, branca, cobre os túmulos dos reis.',
    ressalva: 'O curso junto à colina e os pinhais das encostas de Ered Nimrais são aproximações.',
  },
  'abismo-de-helm': {
    raio: 3.4, passo: 0.023,
    matas: [RIPARIA, { onde: e(encosta(0.05, 0.12), nao(faixa([[0, 0], [0.4, 3.4]], 0.35))), plantas: { pinheiro: 4, abeto: 2, arbusto: 2 }, dens: 0.45 }, { onde: e(anel(0.9, 3.4), capoes(0.72, 0.5)), plantas: { carvalho: 1, arbusto: 3 }, dens: 0.35 }, { onde: tudo, plantas: { arbusto: 1 }, dens: 0.02 }],
    solo: [{ canal: 'relva', onde: tudo }],
    texto: 'Um riacho sai do desfiladeiro, passa sob o muro, contorna a Rocha da Trombeta e corta o vale verde até o Westfold, através do Dique de Helm.', ressalva: 'A mata das encostas é interpretação.',
  },
  // ------------------------------------------------ Gondor e Mordor
  'minas-anor': {
    raio: 4.6, passo: 0.025,
    matas: [{ onde: e(oeste, encosta(0.05, 0.12), abaixo(0.35, 0.6)), plantas: { pinheiro: 4, carvalho: 2, arbusto: 2 }, dens: 0.55 }, RIPARIA, ...lavoura(e(pelennor, leste, anel(1.45, 9))), { onde: e(anel(1.35, 4.6), capoes(0.72, 0.5)), plantas: { carvalho: 3, faia: 1, cipreste: 1 }, dens: 0.35 }, { onde: tudo, plantas: { arbusto: 2, carvalho: 1 }, dens: 0.01 }],
    solo: [{ canal: 'cultivo', onde: e(pelennor, leste, anel(1.45, 9)) }],
    texto: 'O Mindolluin se ergue a oeste. A leste, o Pelennor é rico, com campos arados, pomares, casas com celeiros e currais, e riachos que descem das alturas para o Anduin.',
    ressalva: 'O desenho dos talhões, das sebes e das matas da encosta é interpretação.',
  },
  'rammas-echor': {
    raio: 15.5, centro: [-11, 0], passo: 0.062,
    matas: [...lavoura(e(pelennor, noMuro)), { onde: margem(0.18), plantas: { salgueiro: 5, arbusto: 3 }, dens: 0.4 }, { onde: capoes(0.72, 0.9), plantas: { carvalho: 3, faia: 1 }, dens: 0.4 }],
    solo: [{ canal: 'cultivo', onde: e(pelennor, noMuro) }],
    texto: 'O muro cerca as terras férteis do Pelennor, cultivadas até perto do Anduin.', ressalva: 'O desenho das propriedades é interpretação.',
  },
  osgiliath: {
    raio: 4.4, passo: 0.024,
    matas: [
      { ...RIPARIA, onde: e(margem(0.2), anel(1.3, 9)), dens: 0.3 }, ...lavoura(e(oeste, pelennor, anel(1.6, 9))),
      { onde: e(leste, anel(1.75, 9), nao(margem(0.15))), plantas: { cedro: 3, cipreste: 3, oliveira: 3, pinheiro: 3, carvalho: 3, arbusto: 4 }, dens: 0.6 }, { onde: e(anel(1.6, 9), capoes(0.72, 0.5)), plantas: { carvalho: 2, salgueiro: 1 }, dens: 0.4 },
    ],
    solo: [{ canal: 'cultivo', onde: e(oeste, pelennor, anel(1.6, 9)), fases: NO_PASTO }],
    texto: 'O Anduin divide a cidade. A oeste começam os campos do Pelennor; a leste, Ithilien, o jardim de Gondor, com cedros, ciprestes, abetos, oliveiras, louros, freixos e carvalhos.',
    ressalva: 'A passagem entre os campos e a mata e a mistura das espécies são interpretações.',
  },
  'minas-ithil': {
    raio: 3.4, passo: 0.023, flor: 0xe9fff0,
    matas: [
      { onde: ou(capoes(0.5, 0.6), encosta(0.05, 0.12)), plantas: { cedro: 3, cipreste: 2, oliveira: 2, carvalho: 2, arbusto: 3 }, dens: 0.5, fases: /ithil|ruinas/ }, { ...RIPARIA, fases: /ithil|ruinas/ },
      { onde: ou(capoes(0.55, 0.4), encosta(0.08, 0.2)), plantas: { morta: 6, arbusto: 1 }, dens: 0.14, tom: 0x5c5f56, fases: /morgul/ },
    ],
    solo: [{ canal: 'flores', onde: e(ou(margem(0.35), capoes(0.5, 0.4)), plano(0.08, 0.2)), fases: /morgul/ }, { canal: 'queimado', onde: encosta(0.05, 0.15), fases: /morgul/ }, { canal: 'relva', onde: tudo, fases: /ithil/ }],
    texto: 'O Morgulduin corre pelo vale. No tempo de Minas Morgul, prados de flores brancas e pálidas, belas e horríveis, ladeavam a água fumegante.',
    ressalva: 'A mata do tempo de Minas Ithil segue a de Ithilien e é interpretação.',
  },
  'barad-dur': {
    raio: 4, passo: 0.04, matas: [{ onde: capoes(0.62, 0.4), plantas: { arbusto: 1 }, dens: 0.02, alt: [0.004, 0.008], tom: 0x4a4038 }], solo: [{ canal: 'queimado', onde: tudo }],
    texto: 'O platô de Gorgoroth é árido, cheio de cinza, fendas e covas.', ressalva: 'O desenho das fendas é interpretação.',
  },
  // ------------------------------------------------ sítios do relevo novo
  imladris: {
    raio: 3.2, passo: 0.02, flor: 0xf3e9ff,
    matas: [
      { ...RIPARIA, plantas: { salgueiro: 2, betula: 3, arbusto: 3, junco: 1 }, dens: 0.4 },
      { onde: e(anel(0.24, 9, 0.03), acima(0.02, 0.05)), plantas: { pinheiro: 8, abeto: 2, betula: 1 }, dens: 0.72, alt: [0.022, 0.036] },
      { onde: e(anel(0.24, 1.6, 0.03), abaixo(0.02, 0.05)), plantas: { faia: 6, carvalho: 5, betula: 1 }, dens: 0.6, alt: [0.02, 0.034] },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: e(disco(0, 0, 0.9, 0.3), capoes(0.45, 0.2)) }],
    texto: 'Quem desce para Valfenda passa dos pinheiros, no alto das encostas, para as faias e os carvalhos no fundo do vale. O ar é morno e a água corre sobre pedras.',
    ressalva: 'As flores e a densidade da mata são interpretações.',
  },
  'vila-dos-hobbits': {
    raio: 3.4, passo: 0.024, flor: 0xffe08a,
    matas: [
      { ...RIPARIA, dens: 0.42 }, ...lavoura(e(anel(0.62, 3.4), plano(0.06, 0.14)), { carvalho: 3, faia: 2, arbusto: 6 }),
      { onde: e(anel(0.6, 3.4), capoes(0.7, 0.8)), plantas: { carvalho: 3, faia: 3, betula: 1 }, dens: 0.6, alt: [0.022, 0.036] }, { onde: anel(0.1, 0.62), plantas: { pomar: 2, arbusto: 2, carvalho: 1 }, dens: 0.05 },
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'cultivo', onde: e(lavrado(anel(0.62, 3.4)), nao(capoes(0.68, 0.8))) }, { canal: 'flores', onde: e(disco(0.05, 0.25, 0.5, 0.2), capoes(0.42, 0.12)) }],
    texto: 'O Condado é uma terra bem cuidada, de campos, sebes, pomares e pequenos bosques. Em volta da Colina há jardins, hortas e prados floridos até o Água.',
    ressalva: 'O desenho dos campos e a posição dos pomares e bosques são interpretações.',
  },
  bri: {
    raio: 3.2, passo: 0.024,
    matas: [
      ...lavoura(e(anel(0.68, 2.2), oeste)), { onde: e(anel(0.9, 3.2), leste, capoes(0.45, 1)), plantas: { carvalho: 4, faia: 2, betula: 2, arbusto: 2 }, dens: 0.6, alt: [0.022, 0.036] }, ...campoAberto({ carvalho: 2, arbusto: 3 }, 0.45),
    ],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'cultivo', onde: e(lavrado(anel(0.68, 2.2)), oeste) }],
    texto: 'Bri fica numa pequena região de campos e matas tratadas, com terras ermas em volta e a Floresta de Chet a leste.', ressalva: 'A divisão entre lavouras e mata é interpretação.',
  },
  isengard: {
    raio: 3.8, passo: 0.028,
    matas: [
      { ...RIPARIA, dens: 0.3 }, { onde: e(anel(0.8, 3.8), encosta(0.08, 0.2)), plantas: { pinheiro: 5, abeto: 3 }, dens: 0.6, alt: [0.026, 0.04] },
      { onde: e(anel(0.75, 3), capoes(0.5, 0.6)), plantas: { carvalho: 3, faia: 2, pomar: 1 }, dens: 0.55, fases: /jardim/ }, { onde: e(anel(0.75, 3), capoes(0.6, 0.6)), plantas: { morta: 3, arbusto: 2 }, dens: 0.2, tom: 0x6b6250, fases: /saruman/ },
      { onde: anel(0.7, 2, 0.1), plantas: { carvalho: 3, faia: 3, betula: 1 }, dens: 0.5, fases: /inundada/ },
    ],
    solo: [{ canal: 'relva', onde: tudo, fases: /jardim/ }, { canal: 'queimado', onde: anel(0, 1.9, 0.5), fases: /saruman/ }, { canal: 'cultivo', onde: lavrado(anel(1.6, 3.2)), fases: /jardim/ }],
    texto: 'Nan Curunír foi um vale fértil e verde. Com Saruman, restam espinheiros, tocos e fumaça perto dos muros. Depois, Barbárvore e os Ents trazem de volta as árvores.', ressalva: 'A extensão dos campos e da devastação é interpretação.',
  },
  esgaroth: {
    raio: 3, passo: 0.024, matas: [juncal(0.5), { onde: e(anel(0.7, 3), capoes(0.5, 0.6), nao(praia(0.05))), plantas: { pinheiro: 2, betula: 3, carvalho: 2, salgueiro: 1 }, dens: 0.55 }], solo: [{ canal: 'relva', onde: tudo }],
    texto: 'O Lago Longo é largo e frio, com margens baixas perto da foz do Rio da Floresta.', ressalva: 'A mata das margens é interpretação.',
  },
  valle: {
    raio: 3, passo: 0.024, flor: 0xffffff,
    matas: [
      { ...RIPARIA, fases: /ativo/ }, { onde: e(anel(0.55, 3), encosta(0.08, 0.2)), plantas: { pinheiro: 4, betula: 2 }, dens: 0.4, fases: /ativo/ }, ...lavoura(e(anel(0.55, 2), sul, plano(0.06, 0.14))).map((m) => ({ ...m, fases: /ativo/ })),
      { onde: capoes(0.6, 0.5), plantas: { morta: 3, arbusto: 2 }, dens: 0.16, fases: /ruina/ },
    ],
    solo: [{ canal: 'relva', onde: tudo, fases: /ativo/ }, { canal: 'cultivo', onde: e(lavrado(anel(0.55, 2)), sul), fases: /ativo/ }, { canal: 'queimado', onde: anel(0, 2.2, 0.6), fases: /ruina/ }],
    texto: 'O vale era verde e rico antes de Smaug. Bilbo encontra a Desolação do Dragão, com tocos negros e pouca relva. Com Bard, as encostas voltam a florescer.', ressalva: 'A posição das lavouras é interpretação.',
  },
  'amon-sul': {
    raio: 3, passo: 0.024, matas: [{ onde: e(anel(0.6, 3), abaixo(-0.2, -0.1), capoes(0.6, 0.6)), plantas: { arbusto: 6, betula: 1, carvalho: 1 }, dens: 0.4 }, { onde: anel(0.2, 3), plantas: { arbusto: 1 }, dens: 0.02 }], solo: [{ canal: 'relva', onde: tudo }],
    texto: 'O Topo do Vento é a mais alta das colinas, um pouco afastada, com cume achatado, capim curto e encostas quase nuas.', ressalva: 'Os arbustos do vale ao pé da colina são interpretação.',
  },
  'dol-guldur': {
    raio: 4, passo: 0.026, matas: [{ onde: anel(1.3, 4, 0.2), plantas: { abeto: 6, pinheiro: 3, morta: 1 }, dens: 0.8, alt: [0.028, 0.044], tom: 0xa3ad9a }, { onde: e(anel(0.6, 1.5, 0.1), capoes(0.5, 0.3)), plantas: { morta: 1 }, dens: 0.18 }], solo: [{ canal: 'queimado', onde: disco(0, 0, 1.3, 0.4) }],
    texto: 'Amon Lanc quer dizer "colina nua": nada crescia no alto. Em volta, a floresta de abetos escuros parecia doente e podre, vista de Cerin Amroth.', ressalva: 'O anel de árvores mortas é interpretação.',
  },
  argonath: {
    raio: 3, passo: 0.024, matas: [{ onde: e(anel(0.45, 3, 0.05), acima(0.01, 0.05)), plantas: { pinheiro: 3, betula: 2, arbusto: 3 }, dens: 0.42 }, { onde: margem(0.1), plantas: { arbusto: 1 }, dens: 0.1 }],
    texto: 'O Anduin se aperta entre penhascos escuros e altos; no alto há bétulas e abetos ralos.', ressalva: 'A mata sobre os penhascos é interpretação.',
  },
  'dol-amroth': {
    raio: 3.4, passo: 0.024, flor: 0xffffff,
    matas: [{ onde: e(anel(0.6, 3.4), capoes(0.55, 0.6), nao(praia(0.1))), plantas: { oliveira: 3, cipreste: 2, cedro: 1, pinheiro: 2 }, dens: 0.5 }, { onde: tudo, plantas: { oliveira: 1, arbusto: 2 }, dens: 0.02 }],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'cultivo', onde: lavrado(e(anel(0.9, 3), norte)) }],
    texto: 'Belfalas é uma terra costeira de clima ameno, voltada para a baía.', ressalva: 'Oliveiras, ciprestes e campos são interpretações, apoiadas na vegetação descrita em Ithilien.',
  },
  alqualonde: {
    raio: 3.8, passo: 0.026, flor: 0xffffff,
    matas: [{ onde: e(anel(0.6, 3.8), capoes(0.52, 0.6), nao(praia(0.1))), plantas: { nevada: 3, faia: 2, betula: 2, perene: 1 }, dens: 0.55 }, { onde: tudo, plantas: { nevada: 1, betula: 1 }, dens: 0.012 }],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'flores', onde: capoes(0.5, 0.5) }],
    texto: 'As praias de Eldamar são cobertas das joias que os Noldor deram aos Teleri; ao fundo, os prados sobem para as Pelóri.', ressalva: 'Os bosques são interpretação.',
  },
  vinyamar: {
    raio: 3.6, passo: 0.024,
    matas: [{ onde: e(oeste, anel(0.55, 3.6), encosta(0.05, 0.14)), plantas: { pinheiro: 4, betula: 1 }, dens: 0.55 }, ...campoAberto({ betula: 1, carvalho: 1, arbusto: 3 }, 0.4, 0.7)], solo: [{ canal: 'relva', onde: tudo }],
    texto: 'Nevrast é uma terra de relva, charcos e muitas aves, abrigada pelas montanhas e aberta para o mar.', ressalva: 'Os pinheiros da encosta são interpretação.',
  },
  morannon: {
    raio: 4.4, passo: 0.05, matas: [{ onde: capoes(0.66, 0.5), plantas: { morta: 2, arbusto: 1 }, dens: 0.03, tom: 0x4a4038 }], solo: [{ canal: 'queimado', onde: tudo }],
    texto: 'Diante do portão há montes de escória, terra rachada e poças venenosas; nada cresce ali, nem na primavera.', ressalva: 'O desenho dos montes de escória é interpretação. A terra aparece morta também no tempo de Gondor.',
  },
  himring: {
    raio: 3.6, passo: 0.028, matas: [{ onde: e(anel(1.4, 3.6), abaixo(-0.2, -0.06), capoes(0.6, 0.7)), plantas: { pinheiro: 3, arbusto: 3 }, dens: 0.35 }], solo: [{ canal: 'relva', onde: tudo, fases: /ativo/ }, { canal: 'queimado', onde: capoes(0.4, 0.8), fases: /abandonado/ }],
    texto: 'Himring, a Sempre-fria, é larga, sem árvores e de topo achatado, rodeada de colinas menores.', ressalva: 'A mata nas encostas mais baixas é interpretação.',
  },
  'tol-sirion': {
    raio: 3, passo: 0.024,
    matas: [{ ...RIPARIA, fases: /ativo/ }, ...campoAberto({ faia: 2, betula: 2, carvalho: 1 }, 0.5, 0.6).map((m) => ({ ...m, fases: /ativo/ })), { onde: capoes(0.5, 0.4), plantas: { morta: 5, arbusto: 1 }, dens: 0.2, fases: /ruina/ }],
    solo: [{ canal: 'relva', onde: tudo, fases: /ativo/ }, { canal: 'queimado', onde: capoes(0.35, 0.6), fases: /ruina/ }],
    texto: 'A ilha era verde e bela no meio do Sirion. Com Sauron, virou a Ilha dos Lobisomens, um lugar de medo.', ressalva: 'As árvores do vale e as mortas são interpretações.',
  },
  pelargir: {
    raio: 3.6, passo: 0.026,
    matas: [{ ...RIPARIA, dens: 0.3 }, ...lavoura(e(anel(0.85, 3.6), plano(0.06, 0.14)), { oliveira: 3, cipreste: 1, arbusto: 4 }), ...campoAberto({ oliveira: 2, carvalho: 1 }, 0.4)],
    solo: [{ canal: 'relva', onde: tudo }, { canal: 'cultivo', onde: lavrado(anel(0.85, 3.6)) }],
    texto: 'Lebennin, a terra de campos verdes e muitos rios, desce até o Anduin.', ressalva: 'Os olivais e os talhões são interpretações.',
  },
};

// ---------------------------------------------------------------- riachos locais (coordenadas do mapa)
export interface Riacho { id: string; pts: Pt[]; largura: number; de?: string; ate?: string }
/** Águas pequenas demais para o mapa: "many rills" do Pelennor, braços da foz do Siril. */
export const RIACHOS: Riacho[] = [
  { id: 'pelennor-1', pts: [[1733.1, -1339.4], [1735, -1338.7], [1737.4, -1339.6], [1740.5, -1338.6], [1745, -1340.4], [1751, -1339.6], [1758.6, -1341.2]], largura: 0.018 },
  { id: 'pelennor-2', pts: [[1732.6, -1345.4], [1734.6, -1346.4], [1737.2, -1346], [1741, -1348.2], [1747, -1347.6], [1753, -1350.6]], largura: 0.018 },
  { id: 'siril-oeste', pts: [[-2208.1, -929.6], [-2209.0, -930.8], [-2209.3, -931.8], [-2210.2, -932.9]], largura: 0.07, de: 'SE:1', ate: 'SE:3319' },
  { id: 'siril-leste', pts: [[-2208.0, -930.2], [-2207.0, -931.0], [-2206.6, -932.0], [-2205.7, -932.8]], largura: 0.06, de: 'SE:1', ate: 'SE:3319' },
  ...([[-2206.9, -931.6, 0.2, 0.05], [-2206.2, -931.2, 0.14, -0.06], [-2207.4, -930.7, 0.12, 0.1], [-2209.7, -930.2, 0.2, 0.08], [-2210.4, -931.4, 0.16, -0.05], [-2208.9, -929.4, 0.14, 0.03], [-2205.8, -930.4, 0.18, 0.09], [-2207.1, -929.7, 0.1, -0.07]] as const)
    .map(([x, y, l, q], i) => ({ id: `charco-${i}`, pts: [[x, y], [x + l * 0.5, y + q], [x + l, y + q * 0.4]], largura: 0.1 + 0.05 * (i % 3), de: 'SE:1', ate: 'SE:3319' })),
].map((r) => ({ ...r, pts: suavizar(r.pts as Pt[]) }));

function suavizar(p: Pt[]): Pt[] {
  let q = p;
  for (let k = 0; k < 3; k++) q = [q[0], ...q.slice(0, -1).flatMap((a, i): Pt[] => { const b = q[i + 1]; return [[a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]]; }), q[q.length - 1]];
  return q;
}
export const riachosAtivos = (t: number) => RIACHOS.filter((r) => ativo(`riacho-${r.id}`, r.de, r.ate, t));
