// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { NOVAS_VISITAS } from '../src/core/visitas';
import { Camera } from '../src/render/camera';

const nova = () => {
  const c = new Camera(document.createElement('div'), 1.6);
  c.reduzirMovimento = true;
  return c;
};

describe('câmera perto das maquetes', () => {
  it('chega a 300 m do alvo e não passa disso', () => {
    const c = nova();
    c.definir({ d: 0.36 });
    expect(c.estado.d).toBeCloseTo(0.36);
    c.definir({ d: 0.01 });
    expect(c.estado.d).toBeCloseTo(0.3);
  });

  it('mira acima do chão de perto e volta ao chão quando se afasta', async () => {
    const c = nova();
    await c.voar({ x: 0, y: 0, d: 0.36, inclinacao: 84, rumo: 0, alto: 0.19 });
    c.aplicar();
    expect(c.cam.position.z).toBeCloseTo(0.19 + 0.36 * Math.cos((84 * Math.PI) / 180), 3);
    c.definir({ d: 40 });
    expect(c.estado.alto).toBe(0);
  });

  it('os pontos de Imladris e das Argonath ficam mais perto do que a vista geral', () => {
    for (const id of ['imladris', 'argonath']) {
      const v = NOVAS_VISITAS.find((n) => n.id === id)!;
      expect(v.pontos!.length).toBeGreaterThan(1);
      for (const p of v.pontos!) expect(p.d ?? 1.2, `${id}: ${p.nome}`).toBeLessThan(v.vista.d);
    }
  });
});
