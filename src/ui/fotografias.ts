// Painel de fotografias: destaque nas fichas, grade em tela cheia e visualizador.

import type { App } from '../app';
import { lugarPorId, tempo } from '../core/data';
import { fotos, fotosEm, momento, validade, type Foto, type FotosDoLugar } from '../core/fotografias';
import { campoNomes, chaveNomes, comparador, filtrarPorNome, nomesDoLugar } from './nomes';
import { esc, listaFontes, miniatura } from './util';

const SELO = 'Imagem gerada por IA · interpretação a partir de Tolkien';
const quando = (f: Foto) => tempo.rotulo(momento(f)).principal;
const irEpoca = (f: Foto, rotulo = `Ir a ${quando(f)}`) => `<button type="button" data-acao="tempo" data-t="${momento(f)}">${esc(rotulo)}</button>`;

/** Foto de destaque no topo da ficha de um lugar ou reino. */
export function blocoFotoFicha(info: FotosDoLugar): string {
  const f = info.destaque;
  if (!f) return '';
  const outras = info.todas.filter((x) => x !== f);
  return `<section class="foto-ficha">
    <button type="button" class="foto-abrir" data-acao="foto" data-id="${esc(f.id)}" aria-label="Ampliar: ${esc(f.titulo)}">
      <img src="${esc(miniatura(f.imagem!))}" alt="${esc(f.alt)}" width="1536" height="1024" loading="lazy" decoding="async">
    </button>
    <p class="foto-legenda"><strong>${esc(f.titulo)}</strong> · ${esc(quando(f))}<span class="selo-ia">${SELO}</span></p>
    ${info.outraEpoca ? `<p class="nota">Ainda não há foto desta época. <button type="button" class="link" data-acao="tempo" data-t="${momento(f)}">Ver em ${esc(quando(f))}</button></p>` : ''}
    ${outras.length ? `<div class="foto-epocas">${outras.map((x) => {
      const data = quando(x);
      const legenda = esc(`${x.titulo} · ${data}`);
      return `<button type="button" data-acao="foto" data-id="${esc(x.id)}" title="${legenda}" aria-label="${legenda}"><img src="${esc(miniatura(x.imagem!))}" alt="" width="96" height="64" loading="lazy" decoding="async"><span>${esc(data === quando(f) ? x.titulo : data)}</span></button>`;
    }).join('')}</div>` : ''}
  </section>`;
}

const chaveFoto = (f: Foto) => {
  const lugar = lugarPorId.get(f.lugar);
  return chaveNomes([f.titulo, ...(lugar ? nomesDoLugar(lugar) : [])]);
};

const cartaoGrade = (f: Foto) =>
  `<li data-nomes="${esc(chaveFoto(f))}"><button type="button" data-acao="foto" data-id="${esc(f.id)}"><img src="${esc(miniatura(f.imagem!))}" alt="${esc(f.alt)}" width="1536" height="1024" loading="lazy" decoding="async"><span class="fotos-nome">${esc(lugarPorId.get(f.lugar)?.nome ?? f.lugar)}</span><span class="nota">${esc(f.titulo)} · ${esc(quando(f))}</span></button></li>`;

/** Agrupa por era, na ordem da linha do tempo. */
function porEra(lista: Foto[]): [string, Foto[]][] {
  const grupos = new Map<string, Foto[]>();
  for (const f of lista) {
    const era = tempo.eraDe(momento(f)).nome;
    if (!grupos.has(era)) grupos.set(era, []);
    grupos.get(era)!.push(f);
  }
  return [...grupos];
}

/** Grade do painel: os lugares fotografados que existem na época atual (ou todas as épocas). */
export function htmlPainelFotos(app: App, todas: boolean, filtro = ''): string {
  const lista = fotosEm(todas ? null : app.t);
  const epoca = tempo.rotulo(app.t).principal;
  return `<header class="tela-cab">
      <div class="tela-titulo"><p class="tipo">Fotografias · ${esc(todas ? 'todas as épocas' : epoca)}</p><h2 id="fotos-tela-titulo">Reinos e lugares</h2></div>
      <label class="fotos-todas"><input type="checkbox" id="fotos-todas" ${todas ? 'checked' : ''}> Todas as épocas</label>
      <button type="button" class="fechar" data-fechar-fotos aria-label="Fechar fotografias (Esc)">×</button>
    </header>
    ${campoNomes('fotos-busca', filtro)}
    <p class="nota"><span id="fotos-contagem" role="status"></span> <button type="button" class="link" data-fotos-todas hidden></button></p>
    <p class="nota">${SELO}. Cada foto vale para a época do lugar. Marque <strong>Todas as épocas</strong> para ver o acervo completo.</p>
    ${
      lista.length
        ? porEra(lista)
            .map(([era, fs]) => `<section data-grupo>${todas ? `<h3 class="fotos-era">${esc(era)}</h3>` : ''}<ul class="fotos-grade">${fs.map(cartaoGrade).join('')}</ul></section>`)
            .join('')
        : `<p class="fotos-vazio">Nenhum lugar fotografado existe em ${esc(epoca)}. Marque <strong>Todas as épocas</strong> ou mova a linha do tempo.</p>`
    }`;
}

/** Aplica a busca à grade e oferece as fotos de outras épocas que têm o nome procurado. */
export function filtrarFotos(raiz: HTMLElement, filtro: string) {
  const total = filtrarPorNome(raiz, filtro);
  const buscando = !!filtro.trim();
  raiz.querySelector('#fotos-contagem')!.textContent = total ? `${total} ${total === 1 ? 'foto' : 'fotos'}` : buscando ? 'Nenhuma foto encontrada' : '';
  const fora = buscando ? fotos.map(chaveFoto).filter(comparador(filtro)).length - total : 0;
  const outras = raiz.querySelector<HTMLButtonElement>('[data-fotos-todas]')!;
  outras.hidden = !fora;
  outras.textContent = `Ver ${total ? `mais ${fora}` : fora} de outras épocas`;
}

/** Visualizador de uma foto, com o que é descrito por Tolkien e o que é interpretação. `dados3d` dá os atributos do botão da visita em 3D. */
export function htmlVisualizador(app: App, id: string, dados3d: (f: Foto) => string = () => ''): string {
  const f = fotos.find((x) => x.id === id);
  if (!f) return '';
  const lista = fotosEm(null);
  const i = lista.indexOf(f);
  const ant = lista[(i - 1 + lista.length) % lista.length];
  const prox = lista[(i + 1) % lista.length];
  const lugar = lugarPorId.get(f.lugar);
  const [a, b] = validade(f);
  const naEpoca = app.t >= a && app.t < b;
  const visita = dados3d(f);
  const itens = (titulo: string, xs: string[]) => (xs.length ? `<h3>${titulo}</h3><ul>${xs.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '');
  return `<header class="tela-cab">
      <div class="tela-titulo"><p class="tipo">${esc(lugar?.nome ?? f.lugar)} · ${esc(quando(f))}</p><h2 id="fotos-tela-titulo">${esc(f.titulo)}</h2></div>
      <button type="button" data-acao="fotografias">Todas as fotos</button>
      <button type="button" class="fechar" data-fechar-fotos aria-label="Fechar fotografias (Esc)">×</button>
    </header>
    <div class="foto-palco">
      ${lista.length > 1 ? `<button type="button" class="foto-nav" data-acao="foto" data-id="${esc(ant.id)}" aria-label="Foto anterior">‹</button>` : ''}
      <figure><img src="${esc(f.imagem!)}" alt="${esc(f.alt)}" width="1536" height="1024"><figcaption class="selo-ia">${SELO}</figcaption></figure>
      ${lista.length > 1 ? `<button type="button" class="foto-nav" data-acao="foto" data-id="${esc(prox.id)}" aria-label="Próxima foto">›</button>` : ''}
    </div>
    <div class="foto-info">
      <div>${itens('Descrito por Tolkien', f.documentado)}${itens('Inferido', f.inferido)}${itens('Interpretação artística', f.artistico)}</div>
      <div><h3>Fontes</h3>${listaFontes(f.fontes)}
        <div class="acoes">
          <button type="button" class="primario" data-acao="ver-no-mapa" data-id="${esc(f.lugar)}" data-t="${momento(f)}">Ver no mapa</button>
          ${visita ? `<button type="button" ${visita} data-t="${momento(f)}" aria-label="Ver em 3D no mapa: ${esc(f.titulo)}">3D</button>` : ''}
          ${naEpoca ? '' : irEpoca(f)}
        </div>
      </div>
    </div>`;
}
