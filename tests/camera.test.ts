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

describe('gestos que começam sobre um rótulo', () => {
  const evento = (tipo: string, x: number, y: number) => Object.assign(new MouseEvent(tipo, { bubbles: true, cancelable: true, clientX: x, clientY: y }), { pointerId: 1, pointerType: 'touch' });
  const comRotulo = () => {
    const mapa = document.createElement('div'), camada = document.createElement('div'), rotulo = document.createElement('button');
    mapa.setPointerCapture = () => {};
    camada.append(rotulo);
    document.body.replaceChildren(mapa, camada);
    const c = new Camera(mapa, 1.6);
    c.reduzirMovimento = true;
    c.viewport = () => new DOMRect(0, 0, 900, 600);
    c.acompanhar(camada);
    let cliques = 0;
    rotulo.addEventListener('click', () => cliques++);
    return { c, mapa, rotulo, cliques: () => cliques };
  };

  it('a roda aproxima o mapa', () => {
    const { c, rotulo } = comRotulo();
    const d = c.estado.d;
    rotulo.dispatchEvent(new WheelEvent('wheel', { deltaY: -240, clientX: 450, clientY: 300, bubbles: true, cancelable: true }));
    expect(c.estado.d).toBeLessThan(d);
  });

  it('o arrasto move o mapa e não abre a ficha; o toque simples abre', () => {
    const { c, mapa, rotulo, cliques } = comRotulo();
    c.aplicar();
    const { x, y } = c.estado;
    rotulo.dispatchEvent(evento('pointerdown', 450, 300));
    rotulo.dispatchEvent(evento('pointermove', 520, 340));
    mapa.dispatchEvent(evento('pointerup', 520, 340));
    rotulo.click();
    expect(Math.hypot(c.estado.x - x, c.estado.y - y)).toBeGreaterThan(1);
    expect(cliques()).toBe(0);
    rotulo.dispatchEvent(evento('pointerdown', 450, 300));
    rotulo.dispatchEvent(evento('pointerup', 451, 300));
    rotulo.click();
    expect(cliques()).toBe(1);
  });
});
