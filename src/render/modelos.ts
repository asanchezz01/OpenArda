// Modelos feitos no Blender (scripts/blender): GLB comprimidos em public/modelos3d, um por sítio e fase ou um por
// sítio com nós por fase. Enquanto o arquivo não chega, ou se falhar, a camada mostra a versão procedural.
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { UniformesGlobais } from '../terrain/material';
import type { ExtrasModelo } from './entorno';
import manifesto from './modelos3d.json';

export interface EntradaModelo {
  arquivo: string;
  /** Resumo do conteúdo: renova o cache do navegador quando o modelo muda. */
  v: string;
  /** Altura do chão do modelo acima do terreno (km). */
  folga?: number;
  /** Há um .json ao lado, com as plantas e o contorno da maquete. */
  extras?: boolean;
}
export const MODELOS = manifesto as Record<string, EntradaModelo>;

/** Modelos prontos mantidos na memória; os vistos há mais tempo são descartados. */
const MAXIMO = 10;
const COM_TEXTURA = new Set(['cantaria', 'rustica', 'telha', 'palha', 'madeira', 'rocha', 'relva', 'solo', 'calcamento', 'reboco', 'claro']);
const CLARO = 1.5;
const EMISSAO: Record<string, [cor: number, intensidade: number]> = { luz: [0xff9a3c, 1.15], luzfria: [0xcfe4ff, 1.4], luzmorgul: [0x7fe8b0, 1.1], claro: [0xe8dcc4, 0.22] };
const ASPEREZA: Record<string, number> = { metal: 0.38, luz: 0.6, polido: 0.3, telha: 0.75, rocha: 0.95, relva: 1, solo: 1, palha: 1, folhagem: 0.95 };

/**
 * Nós "se:a|b" só aparecem nas fases a ou b. Em Edoras, a fase conta os túmulos ("verao-9-7"):
 * "oeste:3" aparece a partir de três túmulos a oeste. O que vem depois de "#" só distingue nós homônimos.
 */
export function visivelNaFase(nome: string, fase: string): boolean {
  const [regra] = nome.split('#');
  if (regra.startsWith('se:')) return regra.slice(3).split('|').includes(fase.replace(/-\d+-\d+$/, ''));
  const tumulo = /^(oeste|leste):(\d+)$/.exec(regra);
  if (tumulo) return Number(fase.split('-')[tumulo[1] === 'oeste' ? 1 : 2]) >= Number(tumulo[2]);
  return true;
}

export function entradaDe(id: string, fase: string): EntradaModelo | undefined {
  return MODELOS[`${id}--${fase}`] ?? MODELOS[id];
}

/** Água das maquetes: a mesma cor e ondulação dos rios e do mar do terreno, com a luz do lado que está sendo desenhado. */
function materialAgua(ondas: THREE.Texture) {
  return new THREE.ShaderMaterial({
    uniforms: { uOndas: { value: ondas }, uTime: { value: 0 }, uSunDir: { value: new THREE.Vector3(0, 0, 1) }, uSunColor: { value: new THREE.Color() }, uSky: { value: new THREE.Color() }, uFogColor: { value: new THREE.Color() }, uFogDensity: { value: 0 } },
    vertexShader: /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec2 vP;
varying vec3 vV;
varying float vD;
void main() {
  vP = (modelMatrix * vec4(position, 0.0)).xy;
  vec4 w = modelMatrix * vec4(position, 1.0), mv = viewMatrix * w;
  vV = cameraPosition - w.xyz;
  vD = -mv.z;
  gl_Position = projectionMatrix * mv;
  #include <logdepthbuf_vertex>
}`,
    fragmentShader: /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform sampler2D uOndas;
uniform float uTime;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform vec3 uSky;
uniform vec3 uFogColor;
uniform float uFogDensity;
varying vec2 vP;
varying vec3 vV;
varying float vD;
void main() {
  #include <logdepthbuf_fragment>
  vec3 V = normalize(vV);
  vec2 a = texture2D(uOndas, vP / 0.125 - vec2(0.05, 0.08) * uTime).xy - 0.5, b = texture2D(uOndas, vP / 0.5 + vec2(0.02, -0.03) * uTime).xy - 0.5;
  vec3 N = normalize(vec3(a * 0.30 + b * 0.42, 1.0));
  vec3 col = mix(pow(vec3(0.07, 0.18, 0.22), vec3(2.2)), pow(vec3(0.19, 0.32, 0.31), vec3(2.2)), 0.42);
  col *= uSky * 0.55 + uSunColor * 0.45 * max(dot(N, uSunDir), 0.0);
  col += uSunColor * pow(max(dot(reflect(-uSunDir, N), V), 0.0), 90.0) * 0.45 + pow(uSky, vec3(2.2)) * pow(1.0 - max(dot(N, V), 0.0), 4.0) * 0.5;
  col = mix(col, pow(uFogColor, vec3(2.2)), clamp(1.0 - exp(-pow(vD * uFogDensity, 1.25)), 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
  });
}

export class BibliotecaModelos {
  private prontos = new Map<string, THREE.Group>();
  private pedidos = new Set<string>();
  private materiais = new Map<string, THREE.Material>();
  private texturas = new THREE.TextureLoader();
  private carregador = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

  private agua?: THREE.ShaderMaterial;

  constructor(private base = './') {}

  /** Luz e hora do lado que vai ser desenhado (na comparação, cada lado tem as suas). */
  iluminar(u: UniformesGlobais) {
    if (!this.agua) return;
    const g = this.agua.uniforms;
    g.uTime.value = u.uTime.value;
    g.uFogDensity.value = u.uFogDensity.value;
    for (const k of ['uSunDir', 'uSunColor', 'uSky', 'uFogColor'] as const) g[k].value = u[k].value;
  }

  private textura(nome: string, cor: boolean) {
    const t = this.texturas.load(`${this.base}texturas3d/${nome}.webp`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.flipY = false; // convenção de UV do glTF
    t.anisotropy = 8;
    if (cor) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }

  /** As cores vêm por vértice, já com a oclusão assada; as texturas são neutras e comuns a todos os sítios. */
  private material(nome: string) {
    let m = this.materiais.get(nome);
    if (m) return m;
    const extra: THREE.MeshStandardMaterialParameters = {};
    if (COM_TEXTURA.has(nome)) {
      const arquivo = nome === 'solo' ? 'relva' : nome === 'claro' ? 'reboco' : nome;
      extra.map = this.textura(arquivo, true);
      extra.normalMap = this.textura(`${arquivo}-n`, false);
    }
    if (nome === 'agua') {
      m = this.agua = materialAgua(this.textura('ondas', false));
      m.name = nome;
      this.materiais.set(nome, m);
      return m;
    }
    if (EMISSAO[nome]) [extra.emissive, extra.emissiveIntensity] = EMISSAO[nome];
    if (nome === 'metal') extra.metalness = 0.55;
    if (nome === 'solo') Object.assign(extra, { transparent: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
    if (nome === 'tecido') extra.side = THREE.DoubleSide;
    // A média das texturas é 0,72: a compensação devolve às cores dos vértices o valor escolhido no Blender.
    if (extra.map) extra.color = new THREE.Color().setScalar(CLARO);
    m = nome === 'veu'
      ? new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide })
      : new THREE.MeshStandardMaterial({ vertexColors: true, roughness: ASPEREZA[nome] ?? 0.85, ...extra });
    m.name = nome;
    this.materiais.set(nome, m);
    return m;
  }

  /** O modelo pronto, com os nós da fase visíveis; na primeira vez dispara o carregamento e devolve undefined. */
  obter(id: string, fase: string): { grupo: THREE.Group; folga?: number; extras?: ExtrasModelo } | undefined {
    const entrada = entradaDe(id, fase);
    if (!entrada) return undefined;
    const grupo = this.prontos.get(entrada.arquivo);
    if (!grupo) {
      this.carregar(entrada);
      return undefined;
    }
    this.prontos.delete(entrada.arquivo);
    this.prontos.set(entrada.arquivo, grupo); // o mais recente vai para o fim
    grupo.traverse((o) => { o.visible = visivelNaFase(o.name, fase); });
    return { grupo, folga: entrada.folga, extras: grupo.userData.extras as ExtrasModelo | undefined };
  }

  /** Começa a baixar antes de a câmera chegar. */
  adiantar(id: string, fase: string) {
    const entrada = entradaDe(id, fase);
    if (entrada && !this.prontos.has(entrada.arquivo)) this.carregar(entrada);
  }

  private carregar({ arquivo, v, extras }: EntradaModelo) {
    if (this.pedidos.has(arquivo)) return;
    this.pedidos.add(arquivo);
    const url = `${this.base}modelos3d/${arquivo}?v=${v}`;
    const plantas = extras ? fetch(url.replace('.glb', '.json')).then((r) => (r.ok ? r.json() : undefined)).catch(() => undefined) : undefined;
    Promise.all([this.carregador.loadAsync(url), plantas]).then(([{ scene }, dados]) => {
      scene.name = arquivo;
      scene.traverse((o) => {
        // O GLTFLoader troca espaços e sinais dos nomes; a camada procura os nós pelo nome original.
        if (typeof o.userData.name === 'string') o.name = o.userData.name;
        if (!(o instanceof THREE.Mesh)) return;
        const original = o.material as THREE.Material;
        o.material = this.material(original.name);
        original.dispose();
      });
      scene.userData.extras = dados;
      this.prontos.set(arquivo, scene);
      this.pedidos.delete(arquivo);
      for (const [antigo, grupo] of this.prontos) {
        if (this.prontos.size <= MAXIMO) break;
        this.prontos.delete(antigo);
        grupo.removeFromParent();
        grupo.traverse((o) => { if (o instanceof THREE.Mesh) o.geometry.dispose(); });
      }
    }, () => {
      // Fica em `pedidos`: sem rede, a versão procedural permanece e não há novas tentativas a cada quadro.
      console.warn(`Modelo 3D indisponível: ${arquivo}`);
    });
  }
}
