import { describe, expect, it } from 'vitest';
import { estadoTerreno, rios, tempo, terreno } from '../src/core/data';
import type { Pt } from '../src/core/types';
import { ASSENTAMENTOS, heranca, PRIMEIRAS } from '../src/terrain/assentamentos';
import { curvaRio, pontosRio, trechosNaCaixa } from '../src/terrain/cursos';
import { ModeloTerreno } from '../src/terrain/model';

const te = tempo.cursor('TE:3018'), pe = tempo.cursor('PE:400');
const [mTe, mPe] = [te, pe].map((t) => new ModeloTerreno(estadoTerreno(t).feicoes, terreno.cadeias, terreno.limites));
const dentro = (m: ModeloTerreno, [x, y]: Pt) => m.lagos.some((l) => {
  let c = false;
  for (let i = 0, j = l.n - 1; i < l.n; j = i++) {
    const [xi, yi, xj, yj] = [l.pts[2 * i], l.pts[2 * i + 1], l.pts[2 * j], l.pts[2 * j + 1]];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
});

describe('rios e lagos no relevo', () => {
  it.each([['Terceira Era', te, mTe], ['Primeira Era', pe, mPe]] as const)('na %s, os rios descem da nascente à foz', (_, t, m) => {
    const subidas: string[] = [];
    for (const r of rios(t)) {
      let menor = Infinity;
      const [nx, ny] = pontosRio(r)[0];
      for (const p of curvaRio(pontosRio(r), 2)) {
        // dentro de um lago vale o nível da água; sob as primeiras maquetes, o relevo antigo; e a nascente brota na encosta
        if (dentro(m, p) || heranca(...p) > 0 || Math.hypot(p[0] - nx, p[1] - ny) < 5) continue;
        const h = m.altura(...p);
        if (h > menor + 0.06) { subidas.push(`${r.id} em ${p.map((v) => v.toFixed(0))}: ${(h - menor).toFixed(3)} km`); break; }
        menor = Math.min(menor, h);
      }
    }
    expect(subidas).toEqual([]);
  });

  it('a margem dos lagos não tem degraus nem diques', () => {
    const o = { h: 0, agua: 0, floresta: 0, especie: 0, pantano: 0, arido: 0, cinzas: 0, neve: 0, exuberante: 0, cert: 0 };
    let testados = 0;
    for (const l of mTe.lagos) for (let i = 0; i < l.n; i += 7) {
      const j = (i + 1) % l.n, ax = l.pts[2 * i], ay = l.pts[2 * i + 1], dx = l.pts[2 * j] - ax, dy = l.pts[2 * j + 1] - ay, L = Math.hypot(dx, dy);
      if (L < 0.05) continue;
      const x = ax + dx / 2, y = ay + dy / 2, e = 0.004;
      const [a, b] = [1, -1].map((s) => mTe.amostrar(x - (s * e * dy) / L, y + (s * e * dx) / L, o, 0.1).h);
      expect(Math.abs(a - b), `lago de nível ${l.nivel} em ${x.toFixed(1)}, ${y.toFixed(1)}`).toBeLessThan(0.004);
      testados++;
    }
    expect(testados).toBeGreaterThan(50);
  });

  it('o relevo antigo continua sob as primeiras maquetes, e só sob elas', () => {
    for (const [id, [x, y]] of Object.entries(PRIMEIRAS)) expect(heranca(x, y), id).toBeCloseTo(1, 5);
    for (const [id, [x, y]] of Object.entries(ASSENTAMENTOS)) if (!(id in PRIMEIRAS)) expect(heranca(x, y), id).toBeLessThan(1);
  });

  it.each([['imladris', 'rio-bruinen', 1267.055, -378.268], ['vila-dos-hobbits', 'rio-agua', 661.9, -393.593], ['tol-sirion', 'rio-sirion', -357, 26], ['argonath', 'rio-anduin', 1582.52, -1087.5]])('a ponte ou o canal de %s fica sobre o %s', (_, id, x, y) => {
    const r = rios(id === 'rio-sirion' ? pe : te).find((f) => f.id === id)!;
    let d = Infinity;
    for (const t of trechosNaCaixa(r, x - 1, y - 1, x + 1, y + 1, 0.5)) t.pts.forEach((p, i) => {
      const q = t.pts[i + 1];
      if (!q) return;
      const dx = q[0] - p[0], dy = q[1] - p[1], u = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy || 1)));
      d = Math.min(d, Math.hypot(p[0] + u * dx - x, p[1] + u * dy - y));
    });
    expect(d).toBeLessThan(0.02);
  });
});
