// Rios, riachos, lagoas e estradas nos ladrilhos próximos: cada ladrilho recebe uma textura com a distância até a margem
// (r) e até a borda da estrada (g) e com o sentido da correnteza (ba). O shader do terreno desenha contornos lisos com
// ela, sem o serrilhado da pintura usada de longe.
import * as THREE from 'three';
import { rios, estradasAtivas } from '../core/data';
import { riachosAtivos } from '../core/entornos';
import type { Pt } from '../core/types';
import { trechosNaCaixa } from '../terrain/cursos';
import type { Tile } from '../terrain/tiles';

/** A partir deste nível os traçados saem da sobreposição pintada e passam para esta textura. */
export const NIVEL_TRACADO = 7;
const PX = 256;
const LONGE = 1e3;

export class CampoTracados {
  readonly dados = new Float32Array(PX * PX * 4);
  vazio = true;
  private texel: number;
  constructor(private x0: number, private y0: number, tam: number) {
    this.texel = tam / (PX - 1);
    for (let i = 0; i < this.dados.length; i += 4) this.dados[i] = this.dados[i + 1] = LONGE;
  }

  /** Grava a distância com sinal até a borda da faixa (negativa dentro). */
  linha(pts: Pt[], largura: (i: number) => number, canal: 0 | 1) {
    const { dados, texel, x0, y0 } = this, alcance = texel * 14;
    for (let k = 0; k + 1 < pts.length; k++) {
      const [ax, ay] = pts[k], [bx, by] = pts[k + 1], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      if (l2 < 1e-12) continue;
      const l = Math.sqrt(l2), wa = largura(k) / 2, wb = largura(k + 1) / 2, m = alcance + Math.max(wa, wb);
      const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - m - x0) / texel)), i1 = Math.min(PX - 1, Math.ceil((Math.max(ax, bx) + m - x0) / texel));
      const j0 = Math.max(0, Math.floor((Math.min(ay, by) - m - y0) / texel)), j1 = Math.min(PX - 1, Math.ceil((Math.max(ay, by) + m - y0) / texel));
      if (i0 > i1 || j0 > j1) continue;
      this.vazio = false;
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const px = x0 + i * texel - ax, py = y0 + j * texel - ay, t = Math.max(0, Math.min(1, (px * dx + py * dy) / l2));
        const w = Math.max(wa + (wb - wa) * t, texel * 0.55), d = Math.hypot(px - t * dx, py - t * dy) - w, o = (j * PX + i) * 4;
        if (d < dados[o + canal]) {
          dados[o + canal] = d;
          if (!canal) { dados[o + 2] = dx / l; dados[o + 3] = dy / l; }
        }
      }
    }
  }

  /** Distâncias até a margem do rio e até a borda da estrada num ponto do mapa. */
  em(x: number, y: number): [number, number] {
    const u = Math.max(0, Math.min(PX - 1.001, (x - this.x0) / this.texel)), v = Math.max(0, Math.min(PX - 1.001, (y - this.y0) / this.texel));
    const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, o = (j * PX + i) * 4, d = this.dados, f = PX * 4;
    const m = (c: number) => (d[o + c] * (1 - a) + d[o + 4 + c] * a) * (1 - b) + (d[o + f + c] * (1 - a) + d[o + f + 4 + c] * a) * b;
    return [m(0), m(1)];
  }

  textura(): THREE.DataTexture | null {
    if (this.vazio) return null;
    const meio = new Uint16Array(this.dados.length);
    for (let i = 0; i < meio.length; i++) meio[i] = THREE.DataUtils.toHalfFloat(this.dados[i]);
    const t = new THREE.DataTexture(meio, PX, PX, THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    return t;
  }
}

export class Tracados {
  private cache = new Map<string, { tex: THREE.Texture | null; usado: number }>();
  private quadro = 0;

  atualizar(tiles: Tile[], t: number, mostrar: { rios: boolean; estradas: boolean }, orcamentoMs = 4) {
    this.quadro++;
    const inicio = performance.now();
    const rs = mostrar.rios ? rios(t) : [], es = mostrar.estradas ? estradasAtivas(t) : [], locais = mostrar.rios ? riachosAtivos(t) : [];
    const sig = [...rs, ...es, ...locais].map((r) => r.id).join();
    for (const tile of tiles) {
      if (tile.nivel < NIVEL_TRACADO || !tile.material) continue;
      const chave = `${tile.nivel}/${tile.i}/${tile.j}|${sig}`, u = tile.material.uniforms;
      let e = this.cache.get(chave);
      if (!e) {
        if (performance.now() - inicio > orcamentoMs) continue;
        const { x0, y0, tam } = tile, c = new CampoTracados(x0, y0, tam), m = tam * 0.06 + 0.7;
        for (const r of rs) for (const tr of trechosNaCaixa(r, x0, y0, x0 + tam, y0 + tam, m)) c.linha(tr.pts, (i) => tr.larguras[i], 0);
        for (const r of locais) c.linha(r.pts, (i) => r.largura * (0.55 + (0.45 * i) / (r.pts.length - 1)), 0);
        for (const r of es) for (const tr of trechosNaCaixa({ ...r, id: `via-${r.id}` } as never, x0, y0, x0 + tam, y0 + tam, m)) c.linha(tr.pts, () => 0.014, 1);
        this.cache.set(chave, (e = { tex: c.textura(), usado: 0 }));
      }
      e.usado = this.quadro;
      if (u.uTracado.value !== e.tex) {
        u.uTracado.value = e.tex;
        u.uTemTracado.value = e.tex ? 1 : 0;
      }
    }
    if (this.quadro % 60 === 0 && this.cache.size > 160) {
      for (const [k, e] of [...this.cache].sort((a, b) => a[1].usado - b[1].usado).slice(0, this.cache.size - 120)) {
        if (this.quadro - e.usado < 3) continue;
        e.tex?.dispose();
        this.cache.delete(k);
      }
    }
  }
}
