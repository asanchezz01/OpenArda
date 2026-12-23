// Ruído determinístico (simplex 2D + variações fractais) usado para dar textura
// natural ao relevo gerado a partir dos dados vetoriais. Implementação própria.

const F2 = 0.5 * (Math.sqrt(3) - 1);
const G2 = (3 - Math.sqrt(3)) / 6;

function buildPerm(seed: number): Uint8Array {
  const p = new Uint8Array(512);
  const base = new Uint8Array(256);
  for (let i = 0; i < 256; i++) base[i] = i;
  let s = seed >>> 0 || 1;
  for (let i = 255; i > 0; i--) {
    s = (s * 1664525 + 1013904223) >>> 0;
    const j = s % (i + 1);
    const t = base[i];
    base[i] = base[j];
    base[j] = t;
  }
  for (let i = 0; i < 512; i++) p[i] = base[i & 255];
  return p;
}

const GRAD = new Float32Array([
  1, 1, -1, 1, 1, -1, -1, -1, 1, 0, -1, 0, 0, 1, 0, -1,
  0.7071, 0.7071, -0.7071, 0.7071, 0.7071, -0.7071, -0.7071, -0.7071,
]);

const GRADIENTE = new Float64Array(3);

export class Noise {
  private perm: Uint8Array;
  constructor(seed = 1337) {
    this.perm = buildPerm(seed);
  }

  /** Simplex 2D em [-1, 1]. */
  simplex(xin: number, yin: number): number {
    const perm = this.perm;
    const s = (xin + yin) * F2;
    const i = Math.floor(xin + s);
    const j = Math.floor(yin + s);
    const t = (i + j) * G2;
    const x0 = xin - (i - t);
    const y0 = yin - (j - t);
    const i1 = x0 > y0 ? 1 : 0;
    const j1 = x0 > y0 ? 0 : 1;
    const x1 = x0 - i1 + G2;
    const y1 = y0 - j1 + G2;
    const x2 = x0 - 1 + 2 * G2;
    const y2 = y0 - 1 + 2 * G2;
    const ii = i & 255;
    const jj = j & 255;
    let n = 0;
    let t0 = 0.5 - x0 * x0 - y0 * y0;
    if (t0 > 0) {
      const g = (perm[ii + perm[jj]] % 12) * 2;
      t0 *= t0;
      n += t0 * t0 * (GRAD[g] * x0 + GRAD[g + 1] * y0);
    }
    let t1 = 0.5 - x1 * x1 - y1 * y1;
    if (t1 > 0) {
      const g = (perm[ii + i1 + perm[jj + j1]] % 12) * 2;
      t1 *= t1;
      n += t1 * t1 * (GRAD[g] * x1 + GRAD[g + 1] * y1);
    }
    let t2 = 0.5 - x2 * x2 - y2 * y2;
    if (t2 > 0) {
      const g = (perm[ii + 1 + perm[jj + 1]] % 12) * 2;
      t2 *= t2;
      n += t2 * t2 * (GRAD[g] * x2 + GRAD[g + 1] * y2);
    }
    return 70 * n;
  }

  /** Simplex 2D com as derivadas: grava em `d` o valor e o gradiente. */
  simplexD(xin: number, yin: number, d: Float64Array): void {
    const perm = this.perm;
    const s = (xin + yin) * F2, i = Math.floor(xin + s), j = Math.floor(yin + s), t = (i + j) * G2;
    const x0 = xin - (i - t), y0 = yin - (j - t), i1 = x0 > y0 ? 1 : 0, ii = i & 255, jj = j & 255;
    let n = 0, gx = 0, gy = 0;
    for (let k = 0; k < 3; k++) {
      const a = k === 0 ? 0 : k === 1 ? i1 : 1, b = k === 0 ? 0 : k === 1 ? 1 - i1 : 1;
      const x = x0 - a + k * G2, y = y0 - b + k * G2, q = 0.5 - x * x - y * y;
      if (q <= 0) continue;
      const g = (perm[ii + a + perm[jj + b]] % 12) * 2, ax = GRAD[g], ay = GRAD[g + 1], v = ax * x + ay * y, q2 = q * q, q4 = q2 * q2;
      n += q4 * v;
      gx += q4 * ax - 8 * q2 * q * x * v;
      gy += q4 * ay - 8 * q2 * q * y * v;
    }
    d[0] = 70 * n;
    d[1] = 70 * gx;
    d[2] = 70 * gy;
  }

  /**
   * Cristas de montanha com vales erodidos, em ~[0, 1]: as oitavas finas perdem força nas encostas já íngremes, como a
   * erosão faz, e somem quando não cabem na malha (`passo`), trocadas pela própria média para a altura não saltar.
   */
  serra(x: number, y: number, onda: number, passo: number): number {
    const d = GRADIENTE;
    let soma = 0, norma = 0, amp = 1, dx = 0, dy = 0, antes = 1, l = onda, px = x, py = y;
    for (let o = 0; o < 7; o++) {
      const cabe = passo > 0 ? smoothstep(1.6, 3.4, l / passo) : l > 0.25 ? 1 : 0;
      let v = 0.36;
      if (cabe > 0) {
        this.simplexD(px / l + o * 31.7, py / l + o * 11.1, d);
        const n = 1 - Math.abs(d[0]), sinal = d[0] > 0 ? -2 * n : 2 * n;
        dx += sinal * d[1] * amp;
        dy += sinal * d[2] * amp;
        const r = (n * n * antes) / (1 + 0.16 * (dx * dx + dy * dy));
        v = v * (1 - cabe) + r * cabe;
        antes = antes * (1 - cabe) + Math.min(1, n * n * 1.35) * cabe;
      }
      soma += amp * v;
      norma += amp;
      amp *= 0.52;
      l *= 0.47;
      // gira cada oitava para as cristas não se alinharem à grade
      const q = px * 0.8 - py * 0.6;
      py = px * 0.6 + py * 0.8;
      px = q;
    }
    return soma / norma;
  }

  /** Movimento browniano fracionário, retorna ~[-1, 1]. */
  fbm(x: number, y: number, octaves: number, lacunarity = 2.03, gain = 0.5): number {
    let sum = 0;
    let amp = 1;
    let norm = 0;
    let f = 1;
    for (let o = 0; o < octaves; o++) {
      sum += amp * this.simplex(x * f + o * 17.31, y * f - o * 9.73);
      norm += amp;
      amp *= gain;
      f *= lacunarity;
    }
    return sum / norm;
  }

  /** Ruído "em cristas" para cordilheiras, retorna [0, 1]. */
  ridged(x: number, y: number, octaves: number): number {
    let sum = 0;
    let amp = 0.5;
    let f = 1;
    let prev = 1;
    let norm = 0;
    for (let o = 0; o < octaves; o++) {
      let n = 1 - Math.abs(this.simplex(x * f + o * 31.7, y * f + o * 11.1));
      n *= n;
      sum += n * amp * prev;
      norm += amp;
      prev = n;
      amp *= 0.5;
      f *= 2.1;
    }
    return sum / norm;
  }
}

/** Hash determinístico de string -> inteiro de 32 bits. */
export function hashString(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/** Gerador pseudoaleatório simples (mulberry32). */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function smoothstep(a: number, b: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

export function clamp(x: number, a: number, b: number): number {
  return x < a ? a : x > b ? b : x;
}

export function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}
