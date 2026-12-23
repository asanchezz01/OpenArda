// Liga cada fotografia à maquete 3D que mostra o mesmo assunto.

import type { Foto } from './fotografias';

/** Uma visita do catálogo 3D, com o enquadramento e o corte que correspondem à foto. */
export interface Visita3dDaFoto {
  id: string;
  /** Nome de um dos `pontos` da visita. */
  ponto?: string;
  corte?: 'aberto' | 'fechado';
  /** Enquadramento só desta foto, quando nenhum ponto da visita serve; dx e dy em km a partir da mira da visita. */
  quadro?: { dx: number; dy: number; d: number; rumo: number; inclinacao: number; alto?: number };
}

/** Lugares cuja maquete tem outro nome no catálogo. */
const DO_LUGAR: Record<string, string> = {
  'minas-anor': 'minas-tirith', lothlorien: 'caras-galadhon', condado: 'vila-dos-hobbits', 'tol-eressea': 'avallone',
};
/** Fotos de uma parte da maquete, ou do lado de dentro. */
const DA_FOTO: Record<string, Omit<Visita3dDaFoto, 'id'>> = {
  'menegroth-pe400': { corte: 'fechado', quadro: { dx: -0.18, dy: 0.21, d: 0.55, rumo: 144, inclinacao: 66, alto: 0.02 } },
  'menegroth-salao-pe400': { corte: 'aberto', quadro: { dx: 0.175, dy: -0.004, d: 0.26, rumo: 250, inclinacao: 50 } },
  'nargothrond-pe400': { corte: 'fechado' },
  'khazad-dum-te3019': { ponto: 'Entrada oeste' },
  'khazad-dum-primeiro-salao-te3019': { ponto: 'Primeiro Salão' },
  'abismo-de-helm-aglarond-te3019': { ponto: 'Aglarond' },
};

export const visitaDaFoto = (f: Foto): Visita3dDaFoto => ({ id: DO_LUGAR[f.lugar] ?? f.lugar, ...DA_FOTO[f.id] });
