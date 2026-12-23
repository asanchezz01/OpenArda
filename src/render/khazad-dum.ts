import * as THREE from 'three';
import type { Pt } from '../core/types';
import { maquete } from './arquitetura';
import { cantaria, madeira, pedraEscura } from './numenor-acabamentos';
import { cilindro, copa, cupula, material } from './oficina';

// Esboço visto enquanto o modelo do Blender não chega: a mesma planta de scripts/blender/khazad_dum.py, em volumes
// simples. A montanha é aberta ao sul. X leste, Y norte, Z acima, em quilômetros de maquete.

const penha = material(0x5b6068, { map: pedraEscura.map, bumpMap: pedraEscura.bumpMap, bumpScale: 0.002, vertexColors: true, side: THREE.DoubleSide, flatShading: true });
const rocha = pedraEscura.clone();
rocha.color.setHex(0x4a4e55);
const pedra = cantaria.clone();
pedra.color.setHex(0x565b63);
const lavrada = cantaria.clone();
lavrada.color.setHex(0x7a7e85);
const polida = material(0x23262d, { roughness: 0.4 });
const sombra = new THREE.MeshBasicMaterial({ color: 0x0b0c0f });
const dia = new THREE.MeshBasicMaterial({ color: 0xe6eefb });
const cristal = material(0xffdb9a, { emissive: 0xe5a34d, emissiveIntensity: 0.9 });
const tocha = material(0xffa949, { emissive: 0xf17d2e, emissiveIntensity: 0.85 });
const brasa = material(0x4a1606, { emissive: 0xb8360a, emissiveIntensity: 0.6 });
const ithildin = new THREE.MeshBasicMaterial({ color: 0xdcebff });
const marmore = material(0xe7e7d9, { roughness: 0.4 });
const agua = material(0x111b21, { roughness: 0.3 });
const relva = material(0x5f7038);
const azevinho = [0x1c2f1a, 0x263d22, 0x1f3520].map((cor) => material(cor, { flatShading: true }));
const luz = new THREE.MeshBasicMaterial({ color: 0xdfeaff, transparent: true, opacity: 0.2, depthWrite: false, side: THREE.DoubleSide });

/** Pisos do Vigésimo Primeiro Salão, do Segundo Salão e do Primeiro Salão. */
const ALTO = 0.43, BAIXO = 0.33, PRIMEIRO = 0.335, TETO = 0.7;
const PORTA = { x: -0.868, y: -0.12, z: -0.084 };
const LAGO = { x: -1.105, y: -0.125, rx: 0.222, ry: 0.168, z: -0.0985 };
const PONTE = { x0: 0.664, x1: 0.836, y: -0.125 };
const PORTAO = -0.175;
/** Caradhras, Celebdil e Fanuidhol: x, y, altura e raio. */
const PICOS = [[0.05, 0.5, 0.5, 0.66], [-0.4, 0.6, 0.37, 0.5], [0.62, 0.6, 0.42, 0.52]];
const { smoothstep, lerp } = THREE.MathUtils;

/** A encosta, como um manto apoiado sobre o teto dos salões. */
function encosta(): THREE.Mesh {
  const nx = 46, ny = 34, posição: number[] = [], cor: number[] = [], uv: number[] = [], faces: number[] = [];
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const x = lerp(-0.86, 1.09, i / nx), y = lerp(-0.2, 1.3, j / ny);
    const crista = Math.abs(Math.sin(x * 9 + 3 * Math.sin(y * 5))) * 0.09 + Math.abs(Math.sin(y * 11 + 2 * Math.sin(x * 7))) * 0.06;
    const pico = Math.max(...PICOS.map(([px, py, h, r]) => h * Math.max(0, 1 - Math.hypot(x - px, y - py) / r)));
    const borda = Math.min(0.4 + 0.6 * smoothstep(x, -0.86, -0.5), 1 - smoothstep(x, 0.96, 1.09) * 0.45, 1 - smoothstep(y, 0.42, 1.28));
    const z = lerp(-0.12, 0.74 + pico + crista, borda);
    posição.push(x, y, z);
    uv.push(x * 4, y * 4);
    const neve = smoothstep(z + crista, 0.95, 1.12);
    cor.push(lerp(0.85, 4.6, neve), lerp(0.87, 4.6, neve), lerp(0.92, 4.7, neve));
    if (i && j) {
      const b = j * (nx + 1) + i, c = b - nx - 1;
      faces.push(c - 1, c, b, c - 1, b, b - 1);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(posição, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cor, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(faces);
  geo.computeVertexNormals();
  const malha = new THREE.Mesh(geo, penha);
  malha.name = 'Encosta';
  return malha;
}

function quadrilátero(nome: string, pontos: number[][]): THREE.Mesh {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pontos.flat(), 3));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  const malha = new THREE.Mesh(geo, luz);
  malha.name = nome;
  return malha;
}

export function criarKhazadDum(fase: string): THREE.Group {
  const raiz = new THREE.Group();
  raiz.name = 'Khazad-dûm';
  const lago = fase.startsWith('lago');
  const partida = fase === 'lago-ponte-partida';
  const tumulo = fase === 'ruinas-de-balin' || lago;
  const ativo = fase === 'durin' || fase === 'integra';

  function setor(nome: string, semente: number, construir: (o: ReturnType<typeof maquete>) => void) {
    const o = maquete(nome, semente);
    construir(o);
    raiz.add(o.montar());
  }
  function pilar(o: ReturnType<typeof maquete>, x: number, y: number, z: number, w: number, h: number, faixas = true) {
    o.bloco(lavrada, x, y, w * 1.6, w * 1.6, h * 0.05, z);
    o.bloco(pedra, x, y, w, w, h * 0.78, z + h * 0.04);
    for (const [k, t] of [[1.3, 0.78], [1.7, 0.86]]) o.bloco(lavrada, x, y, w * k, w * k, h * 0.09, z + h * t);
    if (faixas) for (const t of [0.26, 0.6]) o.bloco(lavrada, x, y, w * 1.1, w * 1.1, h * 0.05, z + h * t);
  }

  setor('Rocha dos salões', 631, (o) => {
    // Rocha sob os salões, com o abismo e a caverna das escadas abertos até o fundo.
    o.bloco(rocha, -0.2, 0.05, 0.54, 0.62, ALTO + 0.29, -0.3);
    o.bloco(rocha, 0.17, 0.05, 0.22, 0.62, ALTO + 0.29, -0.3);
    o.bloco(rocha, 0.565, 0.05, 0.195, 0.62, BAIXO + 0.29, -0.3);
    o.bloco(rocha, 0.95, 0.05, 0.22, 0.66, PRIMEIRO + 0.29, -0.3);
    o.bloco(rocha, 0.12, 0.44, 1.86, 0.16, 1.02, -0.3);
    for (let i = 0; i < 8; i++) o.bloco(rocha, -0.77 + 0.041 * i, 0.12, 0.042, 0.5, 0.62 + 0.05 * i, -0.3);
  });

  setor('Montanha', 122, (o) => {
    o.grupo.add(encosta());
    for (const [x, w] of [[0.27, 0.05], [-0.49, 0.05]]) o.bloco(rocha, x, 0.08, w, 0.5, TETO + 0.02);
    o.bloco(rocha, 0.76, 0.12, 0.6, 0.42, 0.17, 0.54);
  });

  setor('Aproximação oeste', 712, (o) => {
    const { bloco, peca, rand } = o, { x, y, z } = PORTA;
    bloco(rocha, x + 0.046, y, 0.08, 0.72, 0.4, -0.2);
    bloco(rocha, -0.96, -0.355, 0.26, 0.09, 0.2, -0.2);
    if (fase !== 'durin') {
      const porta = new THREE.Group();
      porta.name = 'Portas de Durin';
      o.grupo.add(porta);
      porta.position.set(x - 0.01, y, z);
      porta.rotation.z = -Math.PI / 2;
      porta.scale.setScalar(1.18);
      const linhas = maquete('Ithildin', 1);
      const polilinha = (...pontos: Pt[]) => {
        for (let i = 1; i < pontos.length; i++) linhas.muro(ithildin, pontos[i - 1], pontos[i], 0.001, 0.0012, 0.0012);
      };
      polilinha([0.043, 0.009], ...Array.from({ length: 21 }, (_, i): Pt => {
        const a = Math.PI * i / 20;
        return [0.043 * Math.cos(a), 0.07 + 0.047 * Math.sin(a)];
      }), [-0.043, 0.009]);
      for (const s of [-1, 1]) {
        const u = s * 0.027;
        polilinha([u, 0.017], [u, 0.074]);
        for (let i = 0; i < 4; i++) for (const k of [-1, 1]) polilinha([u, 0.026 + i * 0.01], [u + k * 0.008, 0.03 + i * 0.01], [u + k * 0.011, 0.037 + i * 0.01]);
      }
      polilinha([-0.011, 0.088], [-0.014, 0.1], [-0.005, 0.094], [0, 0.104], [0.005, 0.094], [0.014, 0.1], [0.011, 0.088], [-0.011, 0.088]);
      polilinha([-0.009, 0.073], [0.011, 0.073], [0.003, 0.067], [0.003, 0.062], [-0.006, 0.062], [-0.005, 0.068], [-0.009, 0.073]);
      polilinha(...Array.from({ length: 17 }, (_, i): Pt => {
        const a = i * Math.PI / 8, r = i % 2 ? 0.0045 : 0.012;
        return [r * Math.sin(a), 0.043 + r * Math.cos(a)];
      }));
      linhas.grupo.rotation.x = Math.PI / 2;
      porta.add(linhas.montar());
      bloco(polida, x + 0.002, y, 0.01, 0.106, 0.146, z);
      o.arco(lavrada, x - 0.003, y, z, 0.142, 0.016, 0.165, Math.PI / 2);
      for (let i = 0; i < 5; i++) bloco(lavrada, x - 0.018 - 0.0105 * i, y, 0.0125, 0.118 + 0.01 * i, 0.016, z - 0.02 - 0.003 * i);
    }
    for (const s of [-1, 1]) {
      const px = x - 0.04, py = y + s * 0.108;
      peca(cilindro, madeira, px, py, z + 0.03, 0.009, 0.009, 0.08);
      for (let i = 0; i < 26; i++) {
        const a = i * 2.4, r = Math.sqrt(rand()) * 0.048;
        peca(copa, azevinho[i % 3], px + Math.cos(a) * r * 0.7, py + Math.sin(a) * r, z + 0.1 + (rand() - 0.5) * 0.06, 0.015, 0.014, 0.012, a);
      }
    }
    const margem = new THREE.Mesh(new THREE.CircleGeometry(1, 48), lago ? agua : relva);
    margem.name = lago ? 'Lago da Porta Oeste' : 'Prado do Sirannon';
    margem.scale.set(LAGO.rx, LAGO.ry, 1);
    margem.position.set(LAGO.x, LAGO.y, LAGO.z);
    o.grupo.add(margem);
  });

  setor('Escadaria ocidental', 284, (o) => {
    for (let i = 0; i < 60; i++) o.bloco(lavrada, -0.79 + 0.328 * (i + 0.5) / 60, -0.135, 0.0056, 0.072, 0.02, lerp(PORTA.z, ALTO, (i + 1) / 60) - 0.02);
  });

  setor('Vigésimo Primeiro Salão', 351, (o) => {
    o.bloco(polida, -0.2, 0.02, 0.52, 0.64, 0.006, ALTO - 0.006);
    const xs = Array.from({ length: 6 }, (_, i) => -0.418 + i * 0.0872), h = TETO - ALTO;
    for (let j = 0; j < 7; j++) {
      const y = -0.232 + j * 0.0883;
      xs.forEach((x, i) => {
        pilar(o, x, y, ALTO, 0.028, h * 0.8);
        if (i) o.arco(pedra, x - 0.0436, y, ALTO + h * 0.72, 0.0872, 0.04, h * 0.28);
        if (ativo || (fase === 'balin' && i > 3 && j < 2)) o.peca(copa, ativo ? cristal : tocha, x, y - 0.019, ALTO + 0.125, 0.0045, 0.0045, 0.008);
      });
    }
    if (!ativo) o.grupo.add(quadrilátero('Poço de luz', [[-0.342, -0.1, TETO], [-0.32, -0.1, TETO], [-0.265, -0.12, ALTO + 0.004], [-0.327, -0.12, ALTO + 0.004]]));
  });

  setor('Câmara de Mazarbul', 847, (o) => {
    const { bloco } = o, x = 0.178, y = -0.182;
    bloco(polida, 0.175, y, 0.15, 0.165, 0.004, ALTO);
    bloco(pedra, 0.175, -0.097, 0.15, 0.006, 0.112, ALTO);
    bloco(pedra, 0.2525, y, 0.006, 0.165, 0.076, ALTO);
    for (const px of [0.112, 0.15, 0.206, 0.24]) pilar(o, px, -0.105, ALTO, 0.01, 0.112, false);
    for (const px of [0.131, 0.178, 0.223]) bloco(sombra, px, -0.1008, 0.022, 0.001, 0.03, ALTO + 0.026);
    o.grupo.add(quadrilátero('Feixe do poço de luz oriental', [[0.252, y + 0.02, ALTO + 0.108], [0.252, y + 0.04, ALTO + 0.092], [0.15, y + 0.02, ALTO + 0.006], [0.205, y - 0.02, ALTO + 0.006]]));
    if (tumulo) {
      const túmulo = maquete('Túmulo de Balin', 1);
      túmulo.bloco(pedra, x, y, 0.052, 0.027, 0.014, ALTO + 0.004);
      túmulo.bloco(marmore, x, y, 0.058, 0.031, 0.005, ALTO + 0.018);
      o.grupo.add(túmulo.montar());
    }
  });

  setor('Segundo Salão', 447, (o) => {
    for (let i = 0; i < 40; i++) o.bloco(lavrada, 0.33 + 0.14 * (i + 0.5) / 40, -0.06 - 0.09 * i / 40, 0.004, 0.026, 0.016, lerp(ALTO, BAIXO, (i + 1) / 40) - 0.016);
    o.bloco(polida, 0.565, 0, 0.19, 0.52, 0.006, BAIXO - 0.006);
    for (const x of [0.505, 0.59]) for (let j = 0; j < 6; j++) {
      const y = -0.225 + j * 0.09;
      pilar(o, x, y, BAIXO, 0.024, 0.2);
      if (ativo) o.peca(copa, cristal, x, y - 0.017, BAIXO + 0.09, 0.0045, 0.0045, 0.008);
    }
    if (!ativo) o.bloco(brasa, 0.557, -0.09, 0.008, 0.33, 0.001, BAIXO, 0.05);
  });

  setor('Abismo oriental', 928, (o) => {
    o.bloco(ativo ? sombra : brasa, 0.75, 0.03, 0.18, 0.6, 0.02, 0.09);
    const z = (t: number) => lerp(BAIXO, PRIMEIRO, t) + 0.021 * Math.sin(Math.PI * t), vão = PONTE.x1 - PONTE.x0;
    const topo: Pt[] = Array.from({ length: partida ? 6 : 25 }, (_, i) => [i / 24, z(i / 24)]);
    const perfil = new THREE.Shape();
    topo.forEach(([t, h], i) => i ? perfil.lineTo(PONTE.x0 + t * vão, h) : perfil.moveTo(PONTE.x0, h));
    for (const [t, h] of topo.reverse()) perfil.lineTo(PONTE.x0 + t * vão, h - 0.0062 - 0.05 * Math.abs(2 * t - 1) ** 3.2);
    perfil.closePath();
    const ponte = new THREE.Mesh(new THREE.ExtrudeGeometry(perfil, { depth: 0.013, bevelEnabled: false }).rotateX(Math.PI / 2), lavrada);
    ponte.position.y = PONTE.y + 0.0065;
    ponte.name = partida ? 'Ponte de Durin desabada' : 'Ponte de Durin';
    o.grupo.add(ponte);
  });

  setor('Primeiro Salão e Grandes Portões', 115, (o) => {
    const { bloco, peca } = o;
    bloco(lavrada, 0.93, 0, 0.176, 0.6, 0.006, PRIMEIRO - 0.006);
    for (let i = 0; i < 6; i++) {
      const y = -0.096 + 0.068 * i;
      for (const x of [0.866, 1.008]) pilar(o, x, y, PRIMEIRO, 0.024, 0.192, false);
      if (i === 5) continue;
      // janelas altas a leste, com o dia caindo no lajeado
      bloco(dia, 1.05, y + 0.034, 0.004, 0.032, 0.128, 0.383);
      o.grupo.add(quadrilátero('Luz da janela', [[1.024, y + 0.034, 0.388], [1.024, y + 0.034, 0.508], [0.894, y + 0.023, PRIMEIRO + 0.003], [0.984, y + 0.031, PRIMEIRO + 0.003]]));
    }
    // os Grandes Portões, dois guardiões e a escada para o Vale do Riacho Escuro
    for (const s of [-1, 1]) {
      bloco(lavrada, 1.066, PORTAO + s * 0.0635, 0.034, 0.024, 0.143, PRIMEIRO);
      bloco(pedra, 1.075, PORTAO + s * 0.103, 0.03, 0.044, 0.105, PRIMEIRO);
      peca(cupula, lavrada, 1.075, PORTAO + s * 0.103, PRIMEIRO + 0.105, 0.014, 0.014, 0.032);
      if (ativo) bloco(madeira, 1.096, PORTAO + s * 0.05, 0.046, 0.005, 0.138, PRIMEIRO, -s * 0.15);
    }
    for (let i = 0; i < 5; i++) bloco(lavrada, 1.07, PORTAO, 0.04 + 0.004 * i, 0.15 + 0.022 * i, 0.014, PRIMEIRO + 0.143 + 0.014 * i);
    bloco(pedra, 1.098, PORTAO, 0.075, 0.215, 0.3, PRIMEIRO - 0.3);
    for (let i = 0; i < 34; i++) bloco(lavrada, 1.138 + 0.0058 * i, PORTAO, 0.0059, 0.12 + 0.0018 * i, 0.3, PRIMEIRO - 0.3 - 0.0058 * i);
  });
  return raiz;
}
