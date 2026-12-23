// Curso dos rios visto de perto: a polilinha dos dados vira uma curva suave, com meandros que somem junto às maquetes.
import type { Feicao, Pt } from '../core/types';
import { afastamento } from './assentamentos';
import { Noise } from './noise';

const ruido = new Noise(211);
const PASSO = 0.16; // km entre os pontos da curva

/** Largura (km) perto da foz; os textos quase nunca dão medidas, então os valores são interpretação. */
const LARGURAS: Record<string, number> = { 'rio-anduin': 0.62, 'rio-sirion': 0.42, 'rio-gelion': 0.3, 'rio-lhun': 0.36, 'rio-gwathlo': 0.3, 'rio-narog': 0.12, 'rio-baranduin': 0.16, 'rio-celduin': 0.1, 'rio-snowbourn': 0.035, 'rio-esgalduin': 0.07 };
export const larguraRio = (f: Feicao) => LARGURAS[f.id] ?? (f.ordem === 1 ? 0.24 : f.ordem === 2 ? 0.09 : 0.05);

export interface Trecho { pts: Pt[]; larguras: number[]; bb: [number, number, number, number] }
const cache = new Map<string, Trecho>();

/** Trecho i (entre os pontos i e i+1) da curva de Catmull-Rom, calculado sob demanda. */
export function trechoRio(f: Feicao, i: number): Trecho {
  const chave = `${f.id}#${f.pts!.length}#${i}`;
  let t = cache.get(chave);
  if (t) return t;
  const p = f.pts!, q = (k: number) => p[Math.max(0, Math.min(p.length - 1, k))];
  const [p0, p1, p2, p3] = [q(i - 1), q(i), q(i + 1), q(i + 2)];
  const len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), n = Math.max(2, Math.ceil(len / PASSO));
  // Tangentes limitadas pelo próprio trecho: pontos muito desiguais não formam laços.
  const tangente = (a: Pt, b: Pt): Pt => {
    const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, k = Math.min(len, d / 2);
    return [((b[0] - a[0]) / d) * k, ((b[1] - a[1]) / d) * k];
  };
  const m1 = tangente(p0, p2), m2 = tangente(p1, p3), foz = larguraRio(f), amplitude = Math.min(0.55, 0.12 + foz);
  t = { pts: [], larguras: [], bb: [Infinity, Infinity, -Infinity, -Infinity] };
  for (let k = 0; k <= n; k++) {
    const u = k / n, u2 = u * u, u3 = u2 * u;
    const a = 2 * u3 - 3 * u2 + 1, b = u3 - 2 * u2 + u, c = -2 * u3 + 3 * u2, d = u3 - u2;
    let x = a * p1[0] + b * m1[0] + c * p2[0] + d * m2[0], y = a * p1[1] + b * m1[1] + c * p2[1] + d * m2[1];
    const q = afastamento(x, y) * amplitude, sx = x, sy = y;
    x += q * (ruido.simplex(sx / 3.2, sy / 3.2) + 0.35 * ruido.simplex(sx / 1.1 + 9, sy / 1.1));
    y += q * (ruido.simplex(sx / 3.2 + 40, sy / 3.2 - 17) + 0.35 * ruido.simplex(sx / 1.1, sy / 1.1 + 31));
    t.pts.push([x, y]);
    // estreito na nascente, com pequenas variações
    t.larguras.push(foz * Math.min(1, 0.3 + (1.4 * (i + u)) / (p.length - 1)) * (1 + 0.16 * ruido.simplex(sx / 0.9, sy / 0.9)));
    t.bb = [Math.min(t.bb[0], x), Math.min(t.bb[1], y), Math.max(t.bb[2], x), Math.max(t.bb[3], y)];
  }
  if (cache.size > 6000) cache.clear();
  cache.set(chave, t);
  return t;
}

/** Trechos do rio que podem passar a até `margem` km da caixa. */
export function* trechosNaCaixa(f: Feicao, x0: number, y0: number, x1: number, y1: number, margem: number): Generator<Trecho> {
  const p = f.pts!;
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[i], b = p[i + 1], folga = margem + 1.2 + 0.3 * Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (Math.min(a[0], b[0]) > x1 + folga || Math.max(a[0], b[0]) < x0 - folga || Math.min(a[1], b[1]) > y1 + folga || Math.max(a[1], b[1]) < y0 - folga) continue;
    const t = trechoRio(f, i);
    if (t.bb[0] > x1 + margem || t.bb[2] < x0 - margem || t.bb[1] > y1 + margem || t.bb[3] < y0 - margem) continue;
    yield t;
  }
}
