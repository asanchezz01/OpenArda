// Curso dos rios visto de perto: a polilinha dos dados vira uma curva suave, com meandros que somem junto às maquetes.
import type { Feicao, Pt } from '../core/types';
import { afastamento } from './assentamentos';
import { Noise } from './noise';

const ruido = new Noise(211);
const PASSO = 0.16; // km entre os pontos da curva

/** Largura (km) perto da foz; os textos quase nunca dão medidas, então os valores são interpretação. */
const LARGURAS: Record<string, number> = { 'rio-anduin': 0.62, 'rio-sirion': 0.42, 'rio-gelion': 0.3, 'rio-lhun': 0.36, 'rio-gwathlo': 0.3, 'rio-narog': 0.12, 'rio-baranduin': 0.16, 'rio-celduin': 0.1, 'rio-snowbourn': 0.035, 'rio-esgalduin': 0.07 };
export const larguraRio = (f: Feicao) => LARGURAS[f.id] ?? (f.ordem === 1 ? 0.24 : f.ordem === 2 ? 0.09 : 0.05);

/** Larguras locais: a garganta das Argonath, que se abre onde os pedestais pisam a água, e o Sirion que se abre em volta de Tol Sirion. */
const ALARGA: [x: number, y: number, raio: number, vezes: number][] = [[1582.4, -1087.5, 3, 0.42], [1582.52, -1087.5, 0.5, 1.5], [-357, 26, 1.7, 3.4]];
const larguraLocal = (x: number, y: number) => ALARGA.reduce((v, [ax, ay, r, k]) => {
  const d = Math.hypot(x - ax, y - ay) / r;
  return d < 2.5 ? v * (1 + (k - 1) * Math.exp(-d * d)) : v;
}, 1);

/** Pontos do rio com a foz já encostada na curva do rio que o recebe (ver ligarAfluentes). */
export const pontosRio = (f: Feicao): Pt[] => f.curso ?? f.pts!;

/**
 * Curva suave entre os pontos i e i+1, com tangentes limitadas pelo próprio trecho: pontos desiguais não formam laços.
 * `sinuoso` acrescenta as voltas largas dos rios, que somem nos pontos dos dados e junto às maquetes.
 */
function catmull(p: Pt[], i: number, sinuoso = true): (u: number) => Pt {
  const q = (k: number) => p[Math.max(0, Math.min(p.length - 1, k))];
  const [p0, p1, p2, p3] = [q(i - 1), q(i), q(i + 1), q(i + 2)], len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
  const tangente = (a: Pt, b: Pt): Pt => {
    const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, k = Math.min(len, d / 2);
    return [((b[0] - a[0]) / d) * k, ((b[1] - a[1]) / d) * k];
  };
  const m1 = tangente(p0, p2), m2 = tangente(p1, p3), volta = sinuoso ? Math.min(1, len / 14) : 0;
  const nx = -(p2[1] - p1[1]) / (len || 1), ny = (p2[0] - p1[0]) / (len || 1);
  return (u) => {
    const u2 = u * u, u3 = u2 * u, a = 2 * u3 - 3 * u2 + 1, b = u3 - 2 * u2 + u, c = -2 * u3 + 3 * u2, d = u3 - u2;
    const x = a * p1[0] + b * m1[0] + c * p2[0] + d * m2[0], y = a * p1[1] + b * m1[1] + c * p2[1] + d * m2[1];
    if (!volta || u <= 0 || u >= 1) return [x, y];
    const w = volta * Math.sin(Math.PI * u) ** 2 * afastamento(x, y) * (1.5 * ruido.simplex(x / 15, y / 15) + 0.8 * ruido.simplex(x / 5.5 + 7, y / 5.5));
    return [x + nx * w, y + ny * w];
  };
}

/** O curso inteiro, sem os meandros pequenos, com um ponto a cada `passo` km: guia os vales do relevo e o traçado de longe. */
export function curvaRio(p: Pt[], passo = 1.5, sinuoso = true): Pt[] {
  const out: Pt[] = [];
  for (let i = 0; i + 1 < p.length; i++) {
    const curva = catmull(p, i, sinuoso), n = Math.max(1, Math.ceil(Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) / passo));
    for (let k = 0; k < n; k++) out.push(curva(k / n));
  }
  out.push(p[p.length - 1]);
  return out;
}

/** Encosta a foz de cada afluente na curva do rio principal: a curva suave pode passar a 1 ou 2 km da linha dos dados. */
export function ligarAfluentes(rios: Feicao[]) {
  const curvas = new Map(rios.map((r) => [r, curvaRio(r.pts!, 1)]));
  for (const r of rios) {
    const fim = r.pts![r.pts!.length - 1];
    let menor = 3, alvo: Pt | null = null;
    for (const [q, c] of curvas) {
      if (q === r || (q.ordem ?? 2) > (r.ordem ?? 2)) continue;
      for (let k = 0; k < c.length; k++) {
        const d = Math.hypot(c[k][0] - fim[0], c[k][1] - fim[1]);
        if (d < menor && Math.hypot(q.pts![q.pts!.length - 1][0] - fim[0], q.pts![q.pts!.length - 1][1] - fim[1]) > 0.01) { menor = d; alvo = c[k]; }
      }
    }
    if (alvo && afastamento(...fim) === 1) r.curso = [...r.pts!.slice(0, -1), alvo];
  }
}

export interface Trecho { pts: Pt[]; larguras: number[]; bb: [number, number, number, number] }
const cache = new Map<string, Trecho>();

/** Trecho i (entre os pontos i e i+1) da curva de Catmull-Rom, calculado sob demanda. */
export function trechoRio(f: Feicao, i: number): Trecho {
  const p = pontosRio(f), chave = `${f.id}#${p.length}#${i}`;
  let t = cache.get(chave);
  if (t) return t;
  const len = Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]), n = Math.max(2, Math.ceil(len / PASSO));
  const curva = catmull(p, i, !f.id.startsWith('via-')), foz = larguraRio(f), amplitude = Math.min(0.55, 0.12 + foz);
  t = { pts: [], larguras: [], bb: [Infinity, Infinity, -Infinity, -Infinity] };
  for (let k = 0; k <= n; k++) {
    const u = k / n;
    let [x, y] = curva(u);
    const q = afastamento(x, y) * amplitude, sx = x, sy = y;
    x += q * (ruido.simplex(sx / 3.2, sy / 3.2) + 0.35 * ruido.simplex(sx / 1.1 + 9, sy / 1.1));
    y += q * (ruido.simplex(sx / 3.2 + 40, sy / 3.2 - 17) + 0.35 * ruido.simplex(sx / 1.1, sy / 1.1 + 31));
    t.pts.push([x, y]);
    // estreito na nascente, com pequenas variações
    t.larguras.push(foz * Math.min(1, 0.3 + (1.4 * (i + u)) / (p.length - 1)) * (1 + 0.16 * ruido.simplex(sx / 0.9, sy / 0.9)) * larguraLocal(x, y));
    t.bb = [Math.min(t.bb[0], x), Math.min(t.bb[1], y), Math.max(t.bb[2], x), Math.max(t.bb[3], y)];
  }
  if (cache.size > 6000) cache.clear();
  cache.set(chave, t);
  return t;
}

/** Trechos do rio que podem passar a até `margem` km da caixa. */
export function* trechosNaCaixa(f: Feicao, x0: number, y0: number, x1: number, y1: number, margem: number): Generator<Trecho> {
  const p = pontosRio(f);
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[i], b = p[i + 1], folga = margem + 3.5 + 0.3 * Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (Math.min(a[0], b[0]) > x1 + folga || Math.max(a[0], b[0]) < x0 - folga || Math.min(a[1], b[1]) > y1 + folga || Math.max(a[1], b[1]) < y0 - folga) continue;
    const t = trechoRio(f, i);
    if (t.bb[0] > x1 + margem || t.bb[2] < x0 - margem || t.bb[1] > y1 + margem || t.bb[3] < y0 - margem) continue;
    yield t;
  }
}
