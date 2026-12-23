// Vegetação e chão em volta das maquetes 3D (receitas em core/entornos.ts). As árvores são modeladas no Blender e
// vistas em 8 direções × 4 elevações (texturas3d/arvores.webp); cada uma é um quadrado voltado para a câmera, o que
// permite dezenas de milhares por cena. As plantas de dentro das maquetes vêm com o modelo e usam o mesmo desenho.
import * as THREE from 'three';
import { terreno as dadosTerreno, rios, estradasAtivas } from '../core/data';
import { ENTORNOS, ESPECIES, riachosAtivos, type Entorno, type Ponto } from '../core/entornos';
import { trechosNaCaixa } from '../terrain/cursos';
import type { UniformesGlobais } from '../terrain/material';
import { Noise, hashString, rng, smoothstep } from '../terrain/noise';
import type { DadosTile } from '../terrain/tiles';
import { visivelNaFase } from './modelos';
import { CampoTracados } from './tracados';

/** Plantas e contorno que o Blender grava ao lado de cada maquete. */
export interface ExtrasModelo {
  /** Grade de bits (base64) do chão ocupado; `alcance` é a meia largura em km. */
  pegada?: { lado: number; alcance: number; bits: string };
  /** Por planta: x, y, z que estica com o relevo, z fixo, altura, espécie, cor. */
  plantas?: { no: string; dados: number[] }[];
}
export type Amostrador = (assinatura: string, x0: number, y0: number, tamanho: number, res: number) => Promise<DadosTile | null>;

/** Malha dos ladrilhos mais finos (2500 km / 2⁹ / 48): a mesma grade faz as árvores tocarem o chão desenhado. */
const PASSO_MALHA = 2500 / 512 / 48;
const MAXIMO = 60000;
const LADO_CHAO = 256;

const vert = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
uniform float uExag;
uniform float uFracao;
uniform vec3 uCentro;
attribute vec4 iA; // x, y, z que estica com o exagero, z fixo
attribute vec4 iB; // altura, giro, espécie, posição no sorteio (0..1)
attribute vec3 iCor;
varying vec2 vAtlas;
varying vec2 vQ;
varying vec3 vCor;
varying vec3 vDir;
varying vec3 vCima;
varying vec3 vVista;
varying float vDist;
void main() {
  float alt = iB.x * (1.0 - smoothstep(uFracao * 0.85, uFracao, iB.w));
  vec3 base = uCentro + vec3(iA.xy, iA.z * uExag + iA.w), c = base + vec3(0.0, 0.0, alt * 0.5);
  vec3 v = normalize(cameraPosition - c);
  vec3 d = normalize(vec3(-v.y, v.x, 0.0)), u = cross(v, d);
  vec2 q = position.xy * 1.16;
  vec4 mv = viewMatrix * vec4(c + (d * q.x + u * q.y) * alt, 1.0);
  vDist = -mv.z;
  gl_Position = projectionMatrix * mv;
  // célula do atlas: coluna pela direção de onde se olha, linha pela elevação
  float az = -1.5707963 - atan(v.y, v.x) + iB.y;
  float col = mod(floor(az / 6.2831853 * 8.0 + 0.5), 8.0);
  float el = asin(clamp(v.z, 0.0, 1.0)) * 57.29578;
  float lin = el < 16.0 ? 0.0 : el < 40.0 ? 1.0 : el < 65.0 ? 2.0 : 3.0;
  vec2 esp = vec2(mod(iB.z, 3.0), floor(iB.z / 3.0));
  vAtlas = vec2((esp.x * 8.0 + col + position.x + 0.5) / 24.0, 1.0 - (esp.y * 4.0 + lin + 0.5 - position.y) / 28.0);
  vQ = position.xy * 2.0;
  vCor = iCor;
  vDir = d; vCima = u; vVista = v;
  #include <logdepthbuf_vertex>
}`;
const frag = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform sampler2D uAtlas;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform vec3 uSky;
uniform vec3 uGround;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform vec3 uLuzExtra;
varying vec2 vAtlas;
varying vec2 vQ;
varying vec3 vCor;
varying vec3 vDir;
varying vec3 vCima;
varying vec3 vVista;
varying float vDist;
void main() {
  #include <logdepthbuf_fragment>
  vec2 dx = dFdx(vAtlas) * vec2(2304.0, 2688.0), dy = dFdy(vAtlas) * vec2(2304.0, 2688.0);
  float nivel = clamp(0.5 * log2(max(dot(dx, dx), dot(dy, dy))) - 0.4, 0.0, 3.0);
  vec4 t = textureLod(uAtlas, vAtlas, nivel);
  // os mipmaps afinam a folhagem: o limite acompanha o nível para a copa não sumir de longe
  if (t.a < mix(0.42, 0.2, nivel / 3.0)) discard;
  float r2 = min(dot(vQ, vQ), 0.96);
  vec3 N = normalize(vDir * vQ.x + vCima * vQ.y + vVista * sqrt(1.0 - r2) + vec3(0.0, 0.0, 0.35));
  float sol = max(dot(N, uSunDir) * 0.72 + 0.28, 0.0);
  float atras = pow(max(dot(-vVista, uSunDir), 0.0), 3.0) * 0.35;
  vec3 luz = uSunColor * (sol + atras) + uSky * (0.36 + 0.22 * N.z) + uGround * (0.5 - 0.5 * N.z) * 0.4 + uLuzExtra;
  vec3 col = t.rgb * vCor * luz;
  float fog = 1.0 - exp(-pow(vDist * uFogDensity, 1.25));
  col = mix(col, pow(uFogColor, vec3(2.2)), clamp(fog, 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
// sombra de contato: elipse no plano do chão, puxada para o lado oposto ao sol
const vertSombra = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
uniform float uExag;
uniform float uFracao;
uniform vec3 uCentro;
uniform vec3 uSunDir;
attribute vec4 iA;
attribute vec4 iB;
attribute vec2 iInc;
varying vec2 vQ;
void main() {
  float alt = iB.x * (1.0 - smoothstep(uFracao * 0.85, uFracao, iB.w));
  vec2 s = -uSunDir.xy / max(uSunDir.z, 0.35) * 0.42 * alt;
  float l = length(s);
  vec2 e = l > 1e-7 ? s / l : vec2(1.0, 0.0);
  float estreita = iB.z == 6.0 ? 0.17 : 0.36;
  vec2 p = position.xy * 2.0, d = s * 0.55 + e * p.x * (estreita * alt + l * 0.6) + vec2(-e.y, e.x) * p.y * estreita * alt;
  vec3 w = uCentro + vec3(iA.xy + d, iA.z * uExag + iA.w + dot(iInc, d) * uExag + 0.0012);
  vQ = p;
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
  #include <logdepthbuf_vertex>
}`;
const fragSombra = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform float uForca;
varying vec2 vQ;
void main() {
  #include <logdepthbuf_fragment>
  float a = (1.0 - smoothstep(0.25, 1.0, length(vQ))) * uForca;
  if (a < 0.01) discard;
  gl_FragColor = vec4(0.012, 0.02, 0.012, a);
}`;

export interface Plantio { n: number; a: Float32Array; b: Float32Array; cor: Float32Array; inc: Float32Array }

/** Altura e inclinação na malha triangular do terreno (mesma diagonal dos ladrilhos). */
export class ChaoAmostrado {
  readonly n: number;
  constructor(readonly x0: number, readonly y0: number, readonly passo: number, readonly d: DadosTile, private h0: number) {
    this.n = Math.round(Math.sqrt(d.h.length));
  }
  /** Posição na grade: [k do canto, fração x, fração y] ou null fora dela. */
  private celula(x: number, y: number): [number, number, number] | null {
    const u = (x - this.x0) / this.passo, v = (y - this.y0) / this.passo, i = Math.floor(u), j = Math.floor(v);
    return i < 0 || j < 0 || i >= this.n - 1 || j >= this.n - 1 ? null : [j * this.n + i, u - i, v - j];
  }
  private mistura(a: Float32Array, k: number, u: number, v: number, comp = 1, c = 0) {
    const g = (q: number) => a[q * comp + c];
    return (g(k) * (1 - u) + g(k + 1) * u) * (1 - v) + (g(k + this.n) * (1 - u) + g(k + this.n + 1) * u) * v;
  }
  em(x: number, y: number) {
    const q = this.celula(x, y);
    if (!q) return null;
    const [k, u, v] = q, h = this.d.h, a = h[k], b = h[k + 1], c = h[k + this.n], d = h[k + this.n + 1];
    const gx = u >= v ? b - a : d - c, gy = u >= v ? d - b : c - a;
    return {
      h: a + gx * u + gy * v - this.h0, dx: gx / this.passo, dy: gy / this.passo, agua: this.mistura(this.d.agua, k, u, v) - this.h0,
      floresta: this.mistura(this.d.bio, k, u, v, 4), pantano: this.mistura(this.d.bio, k, u, v, 4, 1), especie: this.d.extra[k * 4 + 1],
    };
  }
}

/** Distância aproximada até a água parada, por varredura na grade (km). */
function distanciaDaAgua(d: DadosTile, n: number, passo: number): Float32Array {
  const o = new Float32Array(n * n);
  for (let k = 0; k < o.length; k++) o[k] = d.h[k] < d.agua[k] - 4e-4 ? 0 : 1e3;
  const cede = (k: number, q: number, c: number) => { if (o[q] + c < o[k]) o[k] = o[q] + c; };
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const k = j * n + i;
    if (i) cede(k, k - 1, passo);
    if (j) { cede(k, k - n, passo); if (i) cede(k, k - n - 1, passo * 1.414); if (i < n - 1) cede(k, k - n + 1, passo * 1.414); }
  }
  for (let j = n - 1; j >= 0; j--) for (let i = n - 1; i >= 0; i--) {
    const k = j * n + i;
    if (i < n - 1) cede(k, k + 1, passo);
    if (j < n - 1) { cede(k, k + n, passo); if (i < n - 1) cede(k, k + n + 1, passo * 1.414); if (i) cede(k, k + n - 1, passo * 1.414); }
  }
  return o;
}

const naFase = (f: { fases?: RegExp }, fase: string) => !f.fases || f.fases.test(fase);
const corLinear = new THREE.Color();

/** Sorteia as plantas em volta da maquete. É um gerador: cede a vez a cada fileira para não travar o quadro. */
export function* plantar(e: Entorno, id: string, fase: string, em: [number, number], chao: ChaoAmostrado, tracados: CampoTracados, folga: number, extras: ExtrasModelo | undefined, densidade: number): Generator<void, { plantas: Plantio; solo: Uint8Array }> {
  const sorte = rng(hashString(`${id}/${fase}`)), ruido = new Noise(hashString(id)), semente = hashString(id) % 97;
  const matas = e.matas.filter((m) => naFase(m, fase)).map((m) => ({ ...m, lista: Object.entries(m.plantas).map(([k, w]) => [ESPECIES.indexOf(k as never), w!] as const) }));
  const cap = MAXIMO, a = new Float32Array(cap * 4), b = new Float32Array(cap * 4), cor = new Float32Array(cap * 3), inc = new Float32Array(cap * 2);
  let n = 0;
  const por = (x: number, y: number, zt: number, zf: number, alt: number, esp: number, tom: number | undefined, ix: number, iy: number) => {
    if (n >= cap) return;
    a.set([x, y, zt, zf], n * 4);
    b.set([alt, sorte() * Math.PI * 2, esp, sorte()], n * 4);
    const v = 0.82 + 0.34 * sorte(), q = 0.94 + 0.12 * sorte();
    corLinear.set(tom ?? 0xffffff);
    cor.set([corLinear.r * v * q, corLinear.g * v, corLinear.b * v * (2 - q)], n * 3);
    inc.set([ix, iy], n * 2);
    n++;
  };
  // plantas que vêm com a maquete
  for (const g of extras?.plantas ?? []) {
    if (!g.no.split('/').every((nome) => visivelNaFase(nome, fase))) continue;
    for (let i = 0; i + 6 < g.dados.length; i += 7) por(g.dados[i], g.dados[i + 1], g.dados[i + 2], g.dados[i + 3], g.dados[i + 4], g.dados[i + 5], g.dados[i + 6] || undefined, 0, 0);
  }
  yield;
  const pg = extras?.pegada, bits = pg && Uint8Array.from(atob(pg.bits), (c) => c.charCodeAt(0));
  const ocupado = (x: number, y: number) => {
    if (!pg || !bits) return false;
    const i = Math.floor((x / pg.alcance + 1) / 2 * pg.lado), j = Math.floor((y / pg.alcance + 1) / 2 * pg.lado);
    if (i < 0 || j < 0 || i >= pg.lado || j >= pg.lado) return false;
    const k = j * pg.lado + i;
    return (bits[k >> 3] >> (k & 7) & 1) === 1;
  };
  const agua = distanciaDaAgua(chao.d, chao.n, chao.passo), [ox, oy] = e.centro ?? [0, 0], cx = em[0] + ox, cy = em[1] + oy;
  const p: Ponto = { x: 0, y: 0, r: 0, h: 0, dec: 0, rio: 0, praia: 0, floresta: 0, especie: 0, pantano: 0, mancha: (esc) => ruido.fbm(p.x / esc + semente, p.y / esc, 2) * 0.62 + 0.5 };
  const ler = (x: number, y: number) => {
    const c = chao.em(cx + x, cy + y);
    if (!c) return null;
    const [r, g] = tracados.em(cx + x, cy + y);
    p.x = x; p.y = y; p.r = Math.hypot(x, y); p.h = c.h; p.dec = Math.hypot(c.dx, c.dy); p.rio = r; p.floresta = c.floresta; p.especie = c.especie; p.pantano = c.pantano;
    const i = Math.min(chao.n - 1, Math.round((cx + x - chao.x0) / chao.passo)), j = Math.min(chao.n - 1, Math.round((cy + y - chao.y0) / chao.passo));
    p.praia = agua[j * chao.n + i];
    return { ...c, via: g };
  };
  // chão: uma textura com as manchas de cada canal
  const solo = new Uint8Array(LADO_CHAO * LADO_CHAO * 4), canais = (e.solo ?? []).filter((s) => naFase(s, fase)).map((s) => ({ ...s, k: ['cultivo', 'flores', 'queimado', 'relva'].indexOf(s.canal) }));
  for (let j = 0; j < LADO_CHAO && canais.length; j++) {
    for (let i = 0; i < LADO_CHAO; i++) {
      const x = ((i + 0.5) / LADO_CHAO * 2 - 1) * e.raio, y = ((j + 0.5) / LADO_CHAO * 2 - 1) * e.raio;
      if (!ler(x, y)) continue;
      const borda = 1 - smoothstep(0.78, 0.98, p.r / e.raio), o = (j * LADO_CHAO + i) * 4;
      for (const s of canais) solo[o + s.k] = Math.max(solo[o + s.k], Math.round(255 * borda * Math.max(0, Math.min(1, s.onde(p)))));
    }
    yield;
  }
  const passo = (e.passo ?? 0.024) / Math.sqrt(densidade), lado = Math.ceil(e.raio / passo);
  // fileiras em ordem espalhada: se o limite for atingido, falta um pouco em todo lugar, e não um lado inteiro
  const total = 2 * lado + 1;
  for (let q = 0; q < total && n < cap; q++) {
    const j = (q * 7919) % total - lado;
    for (let i = -lado; i <= lado; i++) {
      const x = (i + sorte() * 0.95 - 0.475) * passo, y = (j + sorte() * 0.95 - 0.475) * passo, r = Math.hypot(x, y);
      if (r > e.raio || sorte() < smoothstep(0.72, 1, r / e.raio) || ocupado(x + ox, y + oy)) continue;
      const c = ler(x, y);
      if (!c || c.h < c.agua + 6e-4 || p.rio < 0.004 || c.via < 0.008 || p.dec > 0.75) continue;
      for (const m of matas) {
        const w = m.dens * m.onde(p);
        if (w <= 0 || sorte() >= w) continue;
        let s = sorte() * m.lista.reduce((v, [, k]) => v + k, 0), esp = m.lista[0][0];
        for (const [k, peso] of m.lista) { esp = k; if ((s -= peso) <= 0) break; }
        const nome = ESPECIES[esp], [mn, mx] = m.alt ?? [0.018, 0.032], f = nome === 'arbusto' ? 0.34 : nome === 'junco' && !m.alt ? 0.4 : 1;
        por(x + ox, y + oy, c.h, -folga, (mn + (mx - mn) * sorte()) * f, esp, m.tom, c.dx, c.dy);
        break;
      }
    }
    yield;
  }
  return { plantas: { n, a: a.slice(0, n * 4), b: b.slice(0, n * 4), cor: cor.slice(0, n * 3), inc: inc.slice(0, n * 2) }, solo };
}

interface Cena {
  grupo: THREE.Group;
  solo: THREE.DataTexture | null;
  n: number;
  geometria: THREE.InstancedBufferGeometry;
  inicio: number;
  usado: number;
}
type Trabalho = { gerador: Generator<void, { plantas: Plantio; solo: Uint8Array }>; e: Entorno };

export class Entornos {
  private cenas = new Map<string, Cena>();
  private trabalhos = new Map<string, Trabalho | 'esperando'>();
  private atlas: THREE.Texture | null = null;
  private quadro = 0;
  private quad = new THREE.PlaneGeometry(1, 1);
  /** Menos plantas em telas pequenas. */
  densidade = typeof innerWidth === 'number' && Math.min(innerWidth, innerHeight) < 600 ? 0.4 : 1;

  constructor(private amostrar: Amostrador, private base = './') {}

  private textura() {
    if (!this.atlas) {
      this.atlas = new THREE.TextureLoader().load(`${this.base}texturas3d/arvores.webp`);
      this.atlas.colorSpace = THREE.SRGBColorSpace;
      this.atlas.premultiplyAlpha = false;
    }
    return this.atlas;
  }

  private pedir(chave: string, id: string, fase: string, em: [number, number], h: number, folga: number, t: number, assinatura: string, extras?: ExtrasModelo) {
    const e = ENTORNOS[id];
    this.trabalhos.set(chave, 'esperando');
    const raio = Math.max(e.raio, 0.3), passo = PASSO_MALHA * (raio > 14 ? 4 : raio > 6 ? 2 : 1), cx = em[0] + (e.centro?.[0] ?? 0), cy = em[1] + (e.centro?.[1] ?? 0), [lx, ly] = dadosTerreno.limites;
    const i0 = Math.floor((cx - raio - lx) / passo), j0 = Math.floor((cy - raio - ly) / passo), res = Math.ceil((2 * raio) / passo) + 2;
    const x0 = lx + i0 * passo, y0 = ly + j0 * passo;
    this.amostrar(assinatura, x0, y0, res * passo, res).then((d) => {
      if (!d) { this.trabalhos.delete(chave); return; }
      const lado = raio * 2, campo = new CampoTracados(cx - raio, cy - raio, lado), caixa = [cx - raio, cy - raio, cx + raio, cy + raio] as const;
      for (const r of rios(t)) for (const tr of trechosNaCaixa(r, ...caixa, 0.8)) campo.linha(tr.pts, (i) => tr.larguras[i], 0);
      for (const r of riachosAtivos(t)) campo.linha(r.pts, () => r.largura, 0);
      for (const r of estradasAtivas(t)) for (const tr of trechosNaCaixa({ ...r, id: `via-${r.id}` } as never, ...caixa, 0.8)) campo.linha(tr.pts, () => 0.014, 1);
      this.trabalhos.set(chave, { e, gerador: plantar(e, id, fase, em, new ChaoAmostrado(x0, y0, passo, d, h), campo, folga, extras, this.densidade) });
    });
  }

  private montar(e: Entorno, { plantas, solo }: { plantas: Plantio; solo: Uint8Array }): Cena {
    const g = new THREE.InstancedBufferGeometry();
    // Cópias: descartar uma cena apaga da placa também os atributos que ela divide com as outras.
    g.setIndex(this.quad.index!.clone());
    g.setAttribute('position', this.quad.getAttribute('position').clone());
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(plantas.a, 4));
    g.setAttribute('iB', new THREE.InstancedBufferAttribute(plantas.b, 4));
    g.setAttribute('iCor', new THREE.InstancedBufferAttribute(plantas.cor, 3));
    g.setAttribute('iInc', new THREE.InstancedBufferAttribute(plantas.inc, 2));
    g.instanceCount = plantas.n;
    const grupo = new THREE.Group();
    grupo.name = 'Entorno';
    let tex: THREE.DataTexture | null = null;
    if (e.solo?.length) {
      tex = new THREE.DataTexture(solo, LADO_CHAO, LADO_CHAO, THREE.RGBAFormat);
      tex.minFilter = tex.magFilter = THREE.LinearFilter;
      tex.needsUpdate = true;
    }
    return { grupo, solo: tex, n: plantas.n, geometria: g, inicio: performance.now(), usado: this.quadro };
  }

  private malhas(c: Cena, u: UniformesGlobais) {
    // Os uniformes são os do lado (A ou B) que está sendo desenhado.
    const comuns = { uExag: u.uExag, uSunDir: u.uSunDir, uFracao: { value: 1 }, uCentro: { value: new THREE.Vector3() } };
    const arvores = new THREE.Mesh(c.geometria, new THREE.ShaderMaterial({
      vertexShader: vert, fragmentShader: frag,
      uniforms: { ...comuns, uAtlas: { value: this.textura() }, uSunColor: u.uSunColor, uSky: u.uSky, uGround: u.uGround, uFogColor: u.uFogColor, uFogDensity: u.uFogDensity, uLuzExtra: { value: new THREE.Color(0, 0, 0) } },
    }));
    const sombras = new THREE.Mesh(c.geometria, new THREE.ShaderMaterial({
      vertexShader: vertSombra, fragmentShader: fragSombra, transparent: true, depthWrite: false, uniforms: { ...comuns, uForca: { value: 0.4 } },
    }));
    arvores.frustumCulled = sombras.frustumCulled = false;
    sombras.renderOrder = -1;
    const g = new THREE.Group();
    g.add(sombras, arvores);
    g.userData.uniformes = u;
    return g;
  }

  /** Mostra o entorno do sítio; na primeira vez, encomenda o plantio e devolve null até ficar pronto. */
  mostrar(s: { id: string; fase: string; em: [number, number]; h: number; folga: number; t: number; assinatura: string; extras?: ExtrasModelo; comMaquete: boolean }, centro: THREE.Vector3, camera: THREE.Vector3, u: UniformesGlobais): THREE.Group | null {
    const e = ENTORNOS[s.id];
    if (!e) return null;
    // Em Edoras a fase conta os túmulos, que não mudam a vegetação.
    const chave = `${s.id}:${s.fase.replace(/-\d+-\d+$/, '')}:${s.assinatura}:${s.comMaquete}`, c = this.cenas.get(chave);
    if (!c) {
      if (!this.trabalhos.has(chave)) this.pedir(chave, s.id, s.fase, s.em, s.h, s.folga, s.t, s.assinatura, s.extras);
      return null;
    }
    c.usado = this.quadro;
    let g = c.grupo.children.find((x) => x.userData.uniformes === u) as THREE.Group | undefined;
    if (!g) c.grupo.add((g = this.malhas(c, u)));
    for (const x of c.grupo.children) x.visible = x === g;
    const d = camera.distanceTo(centro), entrada = Math.min(1, (performance.now() - c.inicio) / 900);
    for (const m of g.children as THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>[]) {
      m.material.uniforms.uCentro.value.copy(centro);
      // De longe cada árvore tem menos de um pixel: basta uma parte delas.
      m.material.uniforms.uFracao.value = 1.18 * entrada * THREE.MathUtils.clamp(14 / Math.max(d - e.raio, 1), 0.12, 1);
      if (m.material.uniforms.uLuzExtra) m.material.uniforms.uLuzExtra.value.copy(u.uTreeColor.value).multiplyScalar(0.45).add(corLinear.copy(u.uLamp1Color.value).add(u.uLamp2Color.value).multiplyScalar(0.3));
      if (m.material.uniforms.uForca) m.material.uniforms.uForca.value = 0.42 * Math.min(1, u.uSunColor.value.g * 1.2);
    }
    if (c.solo && u.uChaoArea.value.w === 0) {
      u.uChao.value = c.solo;
      u.uChaoArea.value.set(s.em[0] + (e.centro?.[0] ?? 0), s.em[1] + (e.centro?.[1] ?? 0), e.raio, entrada);
      u.uFlor.value.set(e.flor ?? 0xffffff).convertLinearToSRGB(); // o shader do terreno mistura em sRGB
    }
    c.grupo.visible = d < 60;
    return c.grupo;
  }

  /** Avança os plantios pendentes dentro do orçamento do quadro. */
  avancar(orcamentoMs = 5) {
    this.quadro++;
    const fim = performance.now() + orcamentoMs;
    for (const [chave, w] of this.trabalhos) {
      if (w === 'esperando') continue;
      while (performance.now() < fim) {
        const r = w.gerador.next();
        if (!r.done) continue;
        this.cenas.set(chave, this.montar(w.e, r.value));
        this.trabalhos.delete(chave);
        break;
      }
      if (performance.now() >= fim) break;
    }
    if (this.cenas.size > 8) {
      const [chave, c] = [...this.cenas].reduce((m, x) => (x[1].usado < m[1].usado ? x : m));
      if (this.quadro - c.usado > 120) {
        c.grupo.removeFromParent();
        c.grupo.traverse((o) => { if (o instanceof THREE.Mesh) (o.material as THREE.Material).dispose(); });
        c.geometria.dispose();
        c.solo?.dispose();
        this.cenas.delete(chave);
      }
    }
  }
  get ocupado() { return this.trabalhos.size > 0; }
}
