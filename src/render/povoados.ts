// Plantas simples dos sítios feitos já no Blender (scripts/blender/povoados.py): aparecem enquanto o modelo carrega.
// As posições das peças principais acompanham as do modelo, para a troca não deslocar a cidade.
import * as THREE from 'three';
import { maquete } from './arquitetura';
import { casco, cilindro, cone, copa, cupula, material } from './oficina';

const claro = material(0xefe8d6), ardosia = material(0x4c6474), madeira = material(0x6b4a2e), palha = material(0xb7924e), telhaElfica = material(0x557a72);
const verde = material(0x6f8a41), folhas = material(0x4f7038), negra = material(0x34343b), rocha = material(0x77716a), mar = material(0x3a6a78, { roughness: 0.3 });
const porta = material(0x3f7a3d), dourado = material(0xd2a94f, { metalness: 0.4 });

type Oficina = ReturnType<typeof maquete>;
const roda = (n: number, r: number, f: (x: number, y: number, a: number, i: number) => void, a0 = 0) => {
  for (let i = 0; i < n; i++) { const a = a0 + (i / n) * Math.PI * 2; f(r * Math.cos(a), r * Math.sin(a), a, i); }
};
/** Colina baixa: cúpula achatada de relva, com a base um pouco enterrada. */
const morro = (o: Oficina, x: number, y: number, r: number, h: number, m = verde) => o.peca(cupula, m, x, y, -0.004, r, r, h + 0.004);

export function criarImladris() {
  const o = maquete('Imladris', 1697);
  o.aterro(0.2, 0.15, 0.03, verde);
  o.casa(claro, telhaElfica, 0, 0.05, 0, 0.13, 0.05, 0.045, 0);
  for (const s of [-1, 1]) {
    o.casa(claro, telhaElfica, s * 0.075, 0.015, 0, 0.09, 0.034, 0.03, Math.PI / 2);
    o.torre(claro, s * 0.066, 0.052, 0.012, 0.075, 0, telhaElfica);
    o.casa(claro, telhaElfica, s * 0.14, 0.08, 0, 0.05, 0.03, 0.024, s * 0.5);
  }
  o.rotunda(claro, telhaElfica, 0, 0.115, 0.024, 0, 0.05);
  for (let i = -3; i <= 3; i++) o.bloco(claro, 0.055, -0.27 + i * 0.012, 0.012, 0.0125, 0.004, 0.012 - Math.abs(i) * 0.0012);
  return o.montar();
}

export function criarVilaDosHobbits(fase: string) {
  const o = maquete('Vila dos Hobbits', 1601);
  morro(o, 0.05, 0.38, 0.3, 0.085);
  // Bolsão, no alto da Colina, e a Rua do Bolsinho logo abaixo, voltados para o sul
  o.peca(cilindro, porta, 0.05, 0.255, 0.052, 0.008, 0.008, 0.004);
  for (let i = 0; i < 14; i++) {
    const x = -0.5 + i * 0.078, y = i % 2 ? 0.1 : -0.02;
    morro(o, x, y, 0.034, 0.02);
    o.peca(cilindro, [porta, madeira, dourado][i % 3], x, y - 0.033, 0.006, 0.005, 0.005, 0.003);
  }
  for (const [x, y] of [[-0.16, -0.2], [-0.05, -0.17], [0.12, -0.18], [0.24, -0.14], [-0.3, -0.16]]) o.casa(claro, palha, x, y, 0, 0.042, 0.028, 0.016, 0.1);
  // o moinho, à beira do Água
  o.casa(claro, palha, 0.02, -0.272, 0, 0.036, 0.026, 0.034, 0);
  o.peca(cilindro, madeira, 0.02, -0.29, 0.012, 0.014, 0.004, 0.014);
  // Campo da Festa
  o.peca(cilindro, madeira, 0.27, 0.12, 0.02, 0.005, 0.005, 0.04);
  o.peca(copa, fase === 'mallorn' ? dourado : folhas, 0.27, 0.12, 0.06, 0.034, 0.034, 0.034);
  return o.montar();
}

export function criarIsengard(fase: string) {
  const o = maquete('Isengard', 2759);
  const inundada = fase === 'inundada';
  roda(28, 0.62, (x, y, a, i) => {
    if (i === 21 || (inundada && i % 4)) return;
    o.bloco(rocha, x, y, 0.142, 0.05, inundada ? 0.02 : 0.055, 0, a + Math.PI / 2);
  });
  o.peca(cilindro, inundada ? mar : fase === 'jardim' ? verde : rocha, 0, 0, 0.001, 0.6, 0.6, 0.004);
  // Orthanc: quatro pilares de pedra negra que se abrem em pontas
  for (const s of [-1, 1]) for (const q of [-1, 1]) {
    o.bloco(negra, s * 0.017, q * 0.017, 0.03, 0.03, 0.15, 0);
    o.peca(cone, negra, s * 0.026, q * 0.026, 0.17, 0.009, 0.009, 0.045);
  }
  if (fase === 'jardim') roda(16, 0.4, (x, y) => o.arvore(madeira, folhas, x, y, 0, 0.04));
  if (fase === 'saruman') roda(24, 0.38, (x, y) => o.peca(cilindro, negra, x, y, 0.008, 0.012, 0.012, 0.014));
  return o.montar();
}

export function criarBri() {
  const o = maquete('Bri', 1300);
  morro(o, 0.32, 0.18, 0.32, 0.09);
  for (let i = 0; i < 26; i++) {
    const a = 1.9 + (i / 25) * 3.3;
    o.bloco(verde, 0.12 + 0.5 * Math.cos(a), 0.05 + 0.42 * Math.sin(a), 0.066, 0.012, 0.012, 0, a + Math.PI / 2);
  }
  o.casas(claro, palha, -0.08, 0.05, 0.6, 0.5, 0, 42);
  // Pônei Empinado: três andares, com duas alas para trás
  o.casa(claro, palha, -0.02, -0.03, 0, 0.075, 0.034, 0.05, 0);
  for (const s of [-1, 1]) o.casa(claro, palha, -0.02 + s * 0.026, 0.01, 0, 0.05, 0.026, 0.036, Math.PI / 2);
  return o.montar();
}

export function criarEsgaroth(fase: string) {
  const o = maquete('Esgaroth', 2941);
  const ruina = fase === 'queimada';
  if (!ruina) o.bloco(madeira, 0, 0, 0.62, 0.5, 0.006, 0.012);
  for (let i = 0; i < 90; i++) o.peca(cilindro, madeira, (o.rand() - 0.5) * 0.62, (o.rand() - 0.5) * 0.5, 0.003, 0.003, 0.003, 0.03);
  if (!ruina) {
    for (const [x, y] of [[-0.19, 0.14], [0.18, 0.15], [-0.19, -0.14], [0.19, -0.14]]) o.casas(madeira, palha, x, y, 0.2, 0.15, 0.018, 16);
    o.casa(madeira, palha, 0, 0.13, 0.018, 0.09, 0.046, 0.045, 0);
    o.bloco(mar, 0, 0, 0.1, 0.09, 0.003, 0.0165);
  }
  o.bloco(madeira, -0.46, 0, ruina ? 0.1 : 0.32, 0.02, 0.005, 0.012);
  return o.montar();
}

export function criarValle(fase: string) {
  const o = maquete('Valle', 2770), ruina = fase !== 'ativo';
  o.aterro(0.44, 0.34, 0.08);
  o.recinto(o.pedra, 0.42, 0.32, 0, 0.045, ruina);
  o.casas(o.pedra, material(0x8d4f38), 0, 0.02, 0.62, 0.44, 0, 74, ruina);
  o.torre(o.pedra, 0, 0.05, 0.024, ruina ? 0.05 : 0.13, 0, ruina ? undefined : ardosia);
  return o.montar();
}

export function criarAmonSul(fase: string) {
  const o = maquete('Amon Sûl', 1409), ruina = fase !== 'ativo';
  o.aterro(0.16, 0.16, 0.05, verde);
  roda(18, 0.085, (x, y, a, i) => { if (!ruina || i % 3) o.bloco(o.pedra, x, y, 0.031, 0.01, ruina ? 0.006 + 0.004 * (i % 4) : 0.03, 0, a + Math.PI / 2); });
  if (!ruina) o.torre(o.pedra, 0, 0, 0.03, 0.16, 0, ardosia);
  else o.peca(cilindro, o.pedra, 0, 0, 0.004, 0.034, 0.034, 0.01);
  return o.montar();
}

export function criarDolGuldur(fase: string) {
  const o = maquete('Dol Guldur', 1050), ruina = fase !== 'ativo';
  o.aterro(0.42, 0.42, 0.09, negra);
  for (const [r, z, h] of [[0.4, 0, 0.05], [0.26, 0.03, 0.06]]) roda(14, r, (x, y, a, i) => {
    if (i === 10 || (ruina && i % 3 === 0)) return;
    o.bloco(negra, x, y, r * 0.46, 0.018, ruina ? h * 0.4 : h, z, a + Math.PI / 2);
    if (!ruina && i % 2) o.torre(negra, x, y, 0.016, h * 1.7, z, negra);
  });
  o.torre(negra, 0, 0.02, 0.055, ruina ? 0.08 : 0.27, 0.04, ruina ? undefined : negra);
  if (!ruina) for (const s of [-1, 1]) o.torre(negra, s * 0.08, 0, 0.026, 0.17, 0.04, negra);
  return o.montar();
}

export function criarArgonath() {
  const o = maquete('Argonath', 1340);
  o.grupo.rotation.z = 0.26; // o rumo do Anduin na garganta
  for (const s of [-1, 1]) {
    o.bloco(rocha, s * 0.36, 0, 0.3, 0.9, 0.09, -0.02);
    o.bloco(o.pedra, s * 0.156, 0, 0.06, 0.06, 0.05, -0.01);
    o.peca(cone, o.pedra, s * 0.156, 0, 0.1, 0.03, 0.026, 0.13);
    o.peca(copa, o.pedra, s * 0.156, 0, 0.175, 0.01, 0.01, 0.013);
    o.bloco(o.pedra, s * 0.156 + 0.018, -0.03, 0.008, 0.04, 0.008, 0.145);
  }
  return o.montar();
}

export function criarDolAmroth() {
  const o = maquete('Dol Amroth', 1981);
  o.peca(cilindro, rocha, 0, 0.05, 0.02, 0.44, 0.36, 0.1);
  o.recinto(claro, 0.4, 0.32, 0.07, 0.045);
  o.casas(claro, ardosia, 0, 0.02, 0.6, 0.4, 0.07, 60);
  o.torre(claro, -0.12, 0.05, 0.035, 0.2, 0.07, ardosia);
  o.casa(claro, ardosia, 0, 0.09, 0.07, 0.16, 0.06, 0.07, 0);
  for (const x of [-0.12, 0.05]) o.peca(casco, madeira, x, -0.5, -0.004, 0.08, 0.022, 0.014, 0.4);
  return o.montar();
}

export function criarAlqualonde() {
  const o = maquete('Alqualondë', 3000);
  // porto voltado para leste, com o arco de pedra viva sobre a entrada
  o.arco(rocha, 0.62, 0, -0.03, 0.2, 0.09, 0.17, Math.PI / 2);
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) o.bloco(rocha, 0.62 - i * i * 0.012, s * (0.14 + i * 0.06), 0.1, 0.08, 0.07 - i * 0.004, -0.03, s * i * 0.25);
  o.bloco(claro, -0.3, 0, 0.42, 1, 0.05, -0.03);
  o.casas(claro, telhaElfica, -0.34, 0, 0.3, 0.86, 0.02, 50);
  o.torre(claro, -0.28, 0.06, 0.03, 0.17, 0.02, telhaElfica);
  for (let i = 0; i < 9; i++) o.peca(casco, claro, 0.27 + (i % 3) * 0.12, -0.24 + Math.floor(i / 3) * 0.22, -0.004, 0.085, 0.022, 0.014, 0.3 * (i % 4));
  return o.montar();
}

export function criarVinyamar(fase: string) {
  const o = maquete('Vinyamar', 116), vazio = fase !== 'ativo';
  o.aterro(0.4, 0.32, 0.09);
  for (let i = 0; i < 3; i++) o.bloco(claro, 0, 0.02 + i * 0.07, 0.62 - i * 0.12, 0.42 - i * 0.12, 0.03, i * 0.025 - 0.005);
  o.casa(claro, ardosia, 0, 0.16, 0.075, 0.2, 0.08, 0.075, 0);
  for (const s of [-1, 1]) o.torre(claro, s * 0.12, 0.16, 0.02, 0.14, 0.075, vazio ? undefined : ardosia);
  o.casas(claro, ardosia, 0, -0.1, 0.5, 0.12, 0.024, 22, vazio);
  return o.montar();
}

export function criarMorannon(fase: string) {
  const o = maquete('Morannon', 3019), ruina = fase === 'destruido', portao = fase === 'ativo';
  for (const s of [-1, 1]) {
    o.bloco(rocha, s * 1.02, 0, 0.5, 0.7, ruina ? 0.12 : 0.3, -0.08);
    o.torre(negra, s * 0.86, -0.06, 0.07, ruina ? 0.12 : 0.36, 0, fase === 'gondor' ? undefined : negra);
    if (portao || ruina) o.bloco(negra, s * 0.48, 0, ruina ? 0.3 : 0.62, 0.07, ruina ? 0.04 : 0.14, -0.01);
  }
  if (portao) o.arco(negra, 0, 0, -0.01, 0.36, 0.09, 0.2);
  return o.montar();
}

export function criarHimring(fase: string) {
  const o = maquete('Himring', 455), ruina = fase !== 'ativo';
  o.aterro(0.44, 0.36, 0.14);
  o.recinto(o.pedra, 0.42, 0.34, 0, 0.07, ruina);
  o.recinto(o.pedra, 0.2, 0.17, 0.02, 0.09, ruina);
  o.casas(o.pedra, ardosia, 0, -0.17, 0.6, 0.18, 0, 26, ruina);
  o.torre(o.pedra, 0, 0.02, 0.045, ruina ? 0.09 : 0.24, 0.02, ruina ? undefined : ardosia);
  return o.montar();
}

export function criarTolSirion(fase: string) {
  const o = maquete('Tol Sirion', 457), ruina = fase !== 'ativo';
  o.grupo.rotation.z = -0.69; // a ilha acompanha a corrente
  o.peca(cilindro, ruina ? rocha : verde, 0, 0, 0.002, 0.24, 0.34, 0.03);
  o.recinto(o.pedra, 0.15, 0.2, 0.016, 0.04, ruina);
  o.torre(claro, 0, 0.03, 0.04, ruina ? 0.07 : 0.2, 0.016, ruina ? undefined : ardosia);
  o.casas(o.pedra, ardosia, 0, -0.08, 0.2, 0.12, 0.016, 12, ruina);
  return o.montar();
}

export function criarPelargir() {
  const o = maquete('Pelargir', 2350);
  o.grupo.rotation.z = 0.478; // o porto olha para o Anduin, a sudeste
  o.bloco(o.pedra, 0, 0.12, 1.1, 0.62, 0.05, -0.034);
  o.recinto(o.pedra, 0.54, 0.34, 0.016, 0.05);
  o.casas(o.pedra, ardosia, 0, 0.12, 0.86, 0.44, 0.016, 90);
  o.rotunda(claro, ardosia, 0, 0.14, 0.05, 0.016, 0.08);
  for (const x of [-0.36, -0.12, 0.12, 0.36]) {
    o.bloco(o.pedra, x, -0.27, 0.04, 0.2, 0.024, -0.012);
    o.peca(casco, madeira, x + 0.05, -0.3, -0.004, 0.1, 0.026, 0.016, Math.PI / 2);
  }
  return o.montar();
}

export const POVOADOS: Record<string, (fase: string) => THREE.Group> = {
  imladris: criarImladris, 'vila-dos-hobbits': criarVilaDosHobbits, isengard: criarIsengard, bri: criarBri, esgaroth: criarEsgaroth, valle: criarValle, 'amon-sul': criarAmonSul, 'dol-guldur': criarDolGuldur,
  argonath: criarArgonath, 'dol-amroth': criarDolAmroth, alqualonde: criarAlqualonde, vinyamar: criarVinyamar, morannon: criarMorannon, himring: criarHimring, 'tol-sirion': criarTolSirion, pelargir: criarPelargir,
};
