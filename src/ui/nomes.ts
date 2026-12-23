// Filtro por nome das telas de fotografias e de criações em 3D: aceita os outros
// nomes do lugar, o reino a que pertence e grafias aproximadas.

import { reinoPorId } from '../core/data';
import type { Lugar } from '../core/types';
import { esc, norm } from './util';

const LIGACOES = new Set(['a', 'o', 'as', 'os', 'e', 'de', 'do', 'da', 'dos', 'das']);

const semDobras = (s: string) => s.replace(/(.)\1/g, '$1');
/** Reduz grafias equivalentes à mesma forma: th/t, dh/d, kh/k/c, rh/r, y/i e letras dobradas. */
const grafia = (s: string) => semDobras(norm(s).replace(/([cdgkrt])h/g, '$1').replace(/k/g, 'c').replace(/y/g, 'i'));
const juntar = (s: string) => semDobras(s.replace(/ /g, ''));

export function nomesDoLugar(l: Lugar): string[] {
  const reino = l.reino ? reinoPorId.get(l.reino) : undefined;
  return [l.nome, ...(l.outros_nomes ?? []), ...(reino ? [reino.nome, ...(reino.outros_nomes ?? [])] : [])];
}

export const chaveNomes = (nomes: string[]) => nomes.map(grafia).join('|');

/** Prepara a busca e devolve o teste a aplicar em cada chave de `chaveNomes`. */
export function comparador(busca: string): (chave: string) => boolean {
  const q = grafia(busca);
  if (!q) return () => true;
  const palavras = q.split(' ');
  const relevantes = palavras.filter((p) => !LIGACOES.has(p));
  const termos = relevantes.length ? relevantes : palavras;
  const junto = juntar(q);
  const contem = (chave: string, termo: string) =>
    // uma ou duas letras só valem no início de uma palavra
    termo.length < 3 ? new RegExp(`(^|[ |])${termo}`).test(chave)
    // "Gondolim" também encontra "Gondolin"
    : chave.includes(termo) || (termo.length > 3 && termo.endsWith('m') && chave.includes(termo.slice(0, -1) + 'n'));
  return (chave) => termos.every((t) => contem(chave, t)) || (junto.length > 3 && juntar(chave).includes(junto));
}

export const campoNomes = (id: string, valor: string) =>
  `<label class="filtro-nomes">Buscar por nome <input type="search" id="${id}" autocomplete="off" spellcheck="false" placeholder="Valfenda, Moria, Minas Tirith…" value="${esc(valor)}"></label>`;

/** Mostra só os itens [data-nomes] que casam, esconde os [data-grupo] vazios e devolve o total. */
export function filtrarPorNome(raiz: HTMLElement, busca: string): number {
  const casa = comparador(busca);
  let total = 0;
  for (const item of raiz.querySelectorAll<HTMLElement>('[data-nomes]')) {
    item.hidden = !casa(item.dataset.nomes!);
    if (!item.hidden) total++;
  }
  for (const grupo of raiz.querySelectorAll<HTMLElement>('[data-grupo]')) grupo.hidden = !grupo.querySelector('[data-nomes]:not([hidden])');
  return total;
}
