// Material do terreno: cor por bioma, relevo sombreado, água, neve, luz das
// Duas Árvores (com visibilidade calculada pelo relevo), Lâmpadas, Sol e névoa.

import * as THREE from 'three';
import { CENTRO } from '../render/globo';

export interface UniformesGlobais {
  uExag: { value: number };
  uSunDir: { value: THREE.Vector3 };
  uSunColor: { value: THREE.Color };
  uSky: { value: THREE.Color };
  uGround: { value: THREE.Color };
  uTreeColor: { value: THREE.Color };
  uTreePos: { value: THREE.Vector3 };
  uTreeRadius: { value: number };
  uLamp1Pos: { value: THREE.Vector3 };
  uLamp1Color: { value: THREE.Color };
  uLamp2Pos: { value: THREE.Vector3 };
  uLamp2Color: { value: THREE.Color };
  uFogColor: { value: THREE.Color };
  uFogDensity: { value: number };
  uTime: { value: number };
  uCurv: { value: THREE.Vector3 };
  uGlobo: { value: THREE.Vector4 }; // alvo x, y, raio, ativo (ver render/globo.ts)
  uGloboC: { value: THREE.Vector2 };
  uGloboN: { value: THREE.Vector3 };
  uGloboQ: { value: THREE.Matrix3 };
  uVeil: { value: number };
  uCertShow: { value: number };
  uSnowLine: { value: number };
  uWarmth: { value: number };
  uOverlayLight: { value: number };
  /** Texturas do chão visto de perto; nulas até carregarem (uTemChaoFino = 0). */
  uRelva: { value: THREE.Texture | null };
  uRocha: { value: THREE.Texture | null };
  uOndas: { value: THREE.Texture | null };
  uTemChaoFino: { value: number };
  /** Entorno do sítio 3D mais próximo: r lavoura, g flores, b queimado, a relva viva. */
  uChao: { value: THREE.Texture | null };
  uChaoArea: { value: THREE.Vector4 }; // centro x, y, meia largura (km), opacidade
  uFlor: { value: THREE.Color };
}

export function criarUniformesGlobais(): UniformesGlobais {
  return {
    uExag: { value: 2.5 },
    uSunDir: { value: new THREE.Vector3(-0.5, 0.45, 0.74).normalize() },
    uSunColor: { value: new THREE.Color(1, 0.96, 0.9) },
    uSky: { value: new THREE.Color(0.45, 0.55, 0.7) },
    uGround: { value: new THREE.Color(0.18, 0.16, 0.12) },
    uTreeColor: { value: new THREE.Color(0, 0, 0) },
    uTreePos: { value: new THREE.Vector3(-3960, -150, 1.6) },
    uTreeRadius: { value: 1700 },
    uLamp1Pos: { value: new THREE.Vector3(3450, 1250, 6) },
    uLamp1Color: { value: new THREE.Color(0, 0, 0) },
    uLamp2Pos: { value: new THREE.Vector3(3450, -1550, 6) },
    uLamp2Color: { value: new THREE.Color(0, 0, 0) },
    uFogColor: { value: new THREE.Color(0.62, 0.7, 0.8) },
    uFogDensity: { value: 0.00035 },
    uTime: { value: 0 },
    uCurv: { value: new THREE.Vector3(0, 0, 0) },
    uGlobo: { value: new THREE.Vector4(0, 0, 1, 0) },
    uGloboC: { value: CENTRO.clone() },
    uGloboN: { value: new THREE.Vector3(0, 0, 1) },
    uGloboQ: { value: new THREE.Matrix3() },
    uVeil: { value: 0 },
    uCertShow: { value: 0 },
    uSnowLine: { value: 2.6 },
    uWarmth: { value: 0 },
    uOverlayLight: { value: 1 },
    uRelva: { value: null },
    uRocha: { value: null },
    uOndas: { value: null },
    uTemChaoFino: { value: 0 },
    uChao: { value: null },
    uChaoArea: { value: new THREE.Vector4(0, 0, 1, 0) },
    uFlor: { value: new THREE.Color(1, 1, 1) },
  };
}

const vert = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
uniform vec2 uOrigin;
uniform float uSize;
uniform float uExag;
uniform float uMorph;
uniform float uSkirt;
uniform vec3 uCurv;
uniform vec4 uGlobo;
uniform vec2 uGloboC;
uniform vec3 uGloboN;
uniform mat3 uGloboQ;
attribute vec2 aH;
attribute vec2 aW;
attribute vec2 aG;
attribute vec4 aB;
attribute vec4 aE;
attribute float aSkirt;
attribute float aV;
varying float vV;
varying vec2 vUv;
varying vec3 vWorld;
varying float vH;
varying float vW;
varying vec2 vG;
varying vec4 vB;
varying vec4 vE;
varying vec3 vMata;
varying float vDist;
// cor de cada espécie: calculada por vértice, para matas vizinhas se misturarem sem franjas de uma terceira cor
vec3 especieCor(float e) {
  if (e < 0.5) return vec3(0.17, 0.29, 0.11);
  if (e < 1.5) return vec3(0.10, 0.22, 0.14);
  if (e < 2.5) return vec3(0.58, 0.50, 0.17);
  if (e < 3.5) return vec3(0.26, 0.50, 0.22);
  return vec3(0.17, 0.225, 0.13);
}
// mundo redondo: mesma conta de Globo.paraMundo
vec3 globo(vec2 xy, float h) {
  if (uGlobo.w < 0.5) return vec3(xy, h);
  float R = uGlobo.z;
  vec2 d = xy - uGloboC;
  float s = length(d);
  vec2 u = s > 1e-6 ? d / s : vec2(1.0, 0.0);
  float th = s / R;
  vec3 m = vec3(sin(th) * u, cos(th));
  return uGloboQ * (R * (m - uGloboN) + h * m) + vec3(uGlobo.xy, 0.0);
}
void main() {
  float h = mix(aH.y, aH.x, uMorph);
  float w = mix(aW.y, aW.x, uMorph);
  float surf = w > -50.0 ? max(h, w) : h;
  vec2 xy = uOrigin + position.xy * uSize;
  float z = surf > 0.0 ? surf * uExag : surf * 0.02;
  z -= aSkirt * uSkirt;
  vec2 d = xy - uCurv.xy;
  z -= dot(d, d) * uCurv.z * 0.5;
  vec3 p = globo(xy, z);
  vUv = position.xy;
  vWorld = vec3(xy, surf * uExag);
  vH = h;
  vW = w;
  vG = aG;
  vB = aB;
  vE = aE;
  vMata = especieCor(aE.y);
  vV = aV;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  vDist = -mv.z;
  gl_Position = projectionMatrix * mv;
  #include <logdepthbuf_vertex>
}
`;

const frag = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform float uExag;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform vec3 uSky;
uniform vec3 uGround;
uniform vec3 uTreeColor;
uniform vec3 uTreePos;
uniform float uTreeRadius;
uniform vec3 uLamp1Pos;
uniform vec3 uLamp1Color;
uniform vec3 uLamp2Pos;
uniform vec3 uLamp2Color;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform float uTime;
uniform float uVeil;
uniform float uCertShow;
uniform float uSnowLine;
uniform float uWarmth;
uniform float uOverlayLight;
uniform sampler2D uOverlay;
uniform float uHasOverlay;
uniform vec2 uOrigin;
uniform float uSize;
varying vec3 vWorld;
varying float vH;
varying float vW;
varying vec2 vG;
varying vec4 vB;
varying vec4 vE;
varying vec3 vMata;
varying float vDist;
varying float vV;
varying vec2 vUv;
uniform vec4 uFase; // origem do ladrilho dentro dos períodos das texturas (precisão)
uniform sampler2D uTracado;
uniform float uTemTracado;
uniform sampler2D uRelva;
uniform sampler2D uRocha;
uniform sampler2D uOndas;
uniform float uTemChaoFino;
uniform sampler2D uChao;
uniform vec4 uChaoArea;
uniform vec3 uFlor;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
  vec2 i = floor(p); vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
// ruído com atenuação por distância (evita serrilhado de longe); w = mundo por pixel
float detalheW(vec2 p, float escala, float w) {
  float a = 1.0 - smoothstep(0.3 * escala, 1.3 * escala, w);
  if (a <= 0.0) return 0.5;
  return mix(0.5, vnoise(p / escala), a);
}
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
// Lavouras: talhões de 270 × 190 m em filas desencontradas (a mesma conta de divisa() em core/entornos.ts).
vec3 talhao(vec2 q, float W, out float sebe) {
  float u = q.x * 0.94 + q.y * 0.342, v = -q.x * 0.342 + q.y * 0.94;
  float fila = floor(v / 0.19), uu = u + fract(fila * 0.618034) * 0.27, col = floor(uu / 0.27);
  float a = fract(v / 0.19) * 0.19, b = fract(uu / 0.27) * 0.27;
  float d = min(min(a, 0.19 - a), min(b, 0.27 - b));
  sebe = 1.0 - smoothstep(0.004, 0.009 + W, d);
  float k = hash(vec2(fila, col) + 7.0), dir = hash(vec2(col, fila) + 3.0);
  vec3 c = k < 0.22 ? vec3(0.42, 0.31, 0.20) : k < 0.46 ? vec3(0.70, 0.60, 0.29) : k < 0.66 ? vec3(0.36, 0.48, 0.19) : k < 0.82 ? vec3(0.46, 0.52, 0.24) : vec3(0.30, 0.43, 0.18);
  float sulco = sin((dir < 0.5 ? a : b) * 700.0) * (1.0 - smoothstep(0.0015, 0.0045, W));
  return c * (1.0 + (k < 0.66 ? 0.10 : 0.02) * sulco);
}
// Ruído em gradiente com derivadas: serve às rochas (relevo menor que a malha) e às manchas largas das planícies.
vec2 grad2(vec2 p) { float a = 6.2831853 * hash(p); return vec2(cos(a), sin(a)); }
vec3 gnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  vec2 ga = grad2(i), gb = grad2(i + vec2(1.0, 0.0)), gc = grad2(i + vec2(0.0, 1.0)), gd = grad2(i + vec2(1.0, 1.0));
  float a = dot(ga, f), b = dot(gb, f - vec2(1.0, 0.0)), c = dot(gc, f - vec2(0.0, 1.0)), d = dot(gd, f - vec2(1.0, 1.0));
  return vec3(a + u.x * (b - a) + u.y * (c - a) + u.x * u.y * (a - b - c + d),
    ga + u.x * (gb - ga) + u.y * (gc - ga) + u.x * u.y * (ga - gb - gc + gd) + du * (u.yx * (a - b - c + d) + vec2(b, c) - a));
}
// manchas naturais: três oitavas giradas, em ~[0, 1], que somem quando não cabem no pixel
float manchas(vec2 p, float escala, float w) {
  float s = 0.5, a = 0.52;
  for (int k = 0; k < 3; k++) {
    s += a * gnoise(p / escala).x * (1.0 - smoothstep(0.25 * escala, escala, w));
    p = mat2(0.8, 0.6, -0.6, 0.8) * p + 13.7;
    escala *= 0.43;
    a *= 0.6;
  }
  return clamp(s, 0.0, 1.0);
}

void main() {
  #include <logdepthbuf_fragment>
  vec3 V = normalize(cameraPosition - vWorld);
  float cert = vE.z;
  bool agua = vW > -20.0 && vH < vW - 0.0004;
  float treeVis = vV;
  vec3 col;
  vec3 N;
  float rough = 1.0;
  vec3 luz;
  vec3 corAgua = vec3(0.0);

  // luz das Duas Árvores
  vec2 dT = uTreePos.xy - vWorld.xy;
  float distT = length(dT);
  float fallT = 1.0 / (1.0 + pow(distT / (uTreeRadius * 0.42), 2.0));
  fallT *= 1.0 - smoothstep(uTreeRadius * 0.8, uTreeRadius, distT);
  vec3 LT = normalize(vec3(dT, (uTreePos.z * uExag - vWorld.z) * 1.0 + distT * 0.04));

  vec2 local = vUv * uSize, P1 = (local + uFase.xy) / 0.0625, P2 = (local + uFase.zw) / 0.5;
  float Wp = fwidth(local.x) + fwidth(local.y);
  vec4 tr = uTemTracado > 0.5 ? texture2D(uTracado, vUv * (255.0 / 256.0) + 0.5 / 256.0) : vec4(1000.0, 1000.0, 0.0, 0.0);
  // de longe o fio d'água engrossa até ficar visível, em vez de sumir entre os pixels
  float fino = min(Wp * 0.9, 0.14) * smoothstep(0.004, 0.03, Wp);
  float rio = agua ? 0.0 : 1.0 - smoothstep(-max(Wp, 0.002), max(Wp, 0.002), tr.x - fino);
  if (agua || rio > 0.0) {
    float prof = agua ? vW - vH : 0.02 + clamp(-tr.x, 0.0, 0.2) * 0.9;
    vec2 wp = vWorld.xy;
    float t = uTime;
    float nA = vnoise(wp * 0.9 + vec2(t * 0.05, t * 0.03)) - 0.5;
    float nB = vnoise(wp * 2.3 - vec2(t * 0.04, -t * 0.06)) - 0.5;
    float wav = 1.0 - smoothstep(30.0, 400.0, vDist);
    N = normalize(vec3(nA * 0.12 * wav + nB * 0.06 * wav, nB * 0.12 * wav - nA * 0.05 * wav, 1.0));
    float brilho = 260.0;
    if (uTemChaoFino > 0.5) {
      // ondulação de perto, levada pela correnteza nos rios
      vec2 corr = agua ? vec2(0.35, 0.2) : tr.ba * 1.1;
      vec2 o1 = texture2D(uOndas, P1 * 0.5 - corr * t * 0.11).xy - 0.5, o2 = texture2D(uOndas, P2 * 1.0 + vec2(-corr.y, corr.x) * t * 0.012 - corr * t * 0.03).xy - 0.5;
      float perto = 1.0 - smoothstep(0.004, 0.05, Wp);
      N = normalize(N + vec3((o1 * 0.30 + o2 * 0.42) * perto * (agua ? 1.0 : 0.55), 0.0));
      brilho = mix(260.0, 90.0, perto);
    }
    vec3 raso = lin(vec3(0.16, 0.42, 0.48));
    vec3 fundo = lin(vec3(0.03, 0.10, 0.20));
    if (!agua) { raso = lin(vec3(0.34, 0.50, 0.49)); fundo = lin(vec3(0.14, 0.33, 0.41)); }
    float k = exp(-prof * (agua ? 6.0 : 14.0));
    vec3 ca = mix(fundo, raso, k * 0.85);
    ca = mix(ca, lin(vec3(0.04, 0.11, 0.22)), smoothstep(0.5, 3.5, prof) * 0.6);
    if (agua) ca += smoothstep(0.0022, 0.0, prof) * 0.10 * (0.6 + 0.8 * vnoise(vWorld.xy * 22.0 + t * 0.4));
    if (!agua) ca = mix(ca, lin(vec3(0.27, 0.51, 0.66)), smoothstep(0.02, 0.12, Wp) * 0.8);
    float fres = pow(1.0 - max(dot(N, V), 0.0), 4.0);
    float dif = max(dot(N, uSunDir), 0.0);
    vec3 R = reflect(-uSunDir, N);
    float spec = pow(max(dot(R, V), 0.0), brilho) * 0.45 * wav;
    luz = uSky * 0.55 + uSunColor * (0.45 * dif);
    ca = ca * luz + uSunColor * spec + lin(uSky) * fres * 0.5;
    if (treeVis > 0.001) {
      vec3 RT = reflect(-LT, N);
      float sT = pow(max(dot(RT, V), 0.0), 40.0);
      ca += uTreeColor * treeVis * fallT * (0.35 + sT * 1.6);
    }
    vec3 dL1 = uLamp1Pos - vWorld; float f1 = 1.0 / (1.0 + pow(length(dL1.xy) / 1300.0, 2.0));
    vec3 dL2 = uLamp2Pos - vWorld; float f2 = 1.0 / (1.0 + pow(length(dL2.xy) / 1300.0, 2.0));
    vec3 Rl1 = reflect(-normalize(dL1 + vec3(0.0, 0.0, length(dL1.xy) * 0.25)), N);
    vec3 Rl2 = reflect(-normalize(dL2 + vec3(0.0, 0.0, length(dL2.xy) * 0.25)), N);
    corAgua = ca * (1.0 + (uLamp1Color * f1 + uLamp2Color * f2) * 0.35) + (uLamp1Color * f1 * pow(max(dot(Rl1, V), 0.0), 60.0) + uLamp2Color * f2 * pow(max(dot(Rl2, V), 0.0), 60.0)) * 0.6;
  }
  if (agua) {
    col = corAgua;
  } else {
    float h = vH;
    vec2 P = vWorld.xy;
    float W = fwidth(P.x) + fwidth(P.y);
    // nas serras, cristas e ravinas menores que os triângulos da malha entram só no sombreado
    float ingreme = length(vG), serra = smoothstep(0.02, 0.10, ingreme) * smoothstep(0.25, 0.9, h);
    vec2 G = vG;
    if (serra > 0.01) {
      float malha = uSize / 48.0, e = max(min(malha * 1.6, 9.0), 0.5), a = 0.55;
      vec2 q = P;
      for (int k = 0; k < 3; k++) {
        float cabe = 1.0 - smoothstep(0.2 * e, 0.7 * e, W);
        if (cabe > 0.0) { vec3 g = gnoise(q / e + float(k) * 7.3); G += serra * cabe * a * ingreme * -sign(g.x) * g.yz * 1.1; }
        e *= 0.46;
        a *= 0.8;
      }
    }
    N = normalize(vec3(-G * uExag, 1.0));
    float slope = 1.0 - N.z;
    float d1 = detalheW(P, 1.6, W) * 0.7 + detalheW(P + 3.3, 0.55, W) * 0.3;
    float d2 = detalheW(P, 9.0, W);
    float d3 = manchas(P, 60.0, W);
    // planícies e colinas
    float umid = manchas(P + 91.0, 190.0, W);
    vec3 planicie = mix(vec3(0.31, 0.43, 0.19), vec3(0.47, 0.47, 0.27), d3);
    planicie = mix(planicie, vec3(0.26, 0.38, 0.17), smoothstep(0.5, 0.8, umid) * 0.65);
    planicie = mix(planicie, vec3(0.52, 0.49, 0.32), smoothstep(0.46, 0.18, umid) * 0.45);
    // capões e sebes: manchas pequenas de árvores que quebram as planícies à meia distância
    float capao = smoothstep(0.60, 0.67, manchas(P + 50.0, 3.4, W) * 0.62 + manchas(P * 1.0 + 170.0, 24.0, W) * 0.38) * (1.0 - smoothstep(0.35, 0.8, h)) * (1.0 - smoothstep(0.5, 2.0, W));
    // charnecas de altitude: urze e capim seco
    planicie = mix(planicie, mix(vec3(0.40, 0.40, 0.25), vec3(0.37, 0.33, 0.24), d3), smoothstep(0.28, 0.85, h));
    vec3 exub = mix(vec3(0.27, 0.52, 0.20), vec3(0.40, 0.60, 0.26), d2);
    planicie = mix(planicie, exub, vE.w);
    col = planicie * (0.86 + 0.28 * d1);
    col = mix(col, vec3(0.19, 0.30, 0.12) * (0.8 + 0.4 * d1), capao * 0.62 * smoothstep(0.012, 0.05, W));
    // biomas
    float pont = detalheW(P + 17.0, 2.4, W) * 0.6 + d1 * 0.4;
    float borda = (pont - 0.5) * 0.9 + (manchas(P + 3.0, 26.0, W) - 0.5) * 0.45;
    float arido = smoothstep(0.25, 0.75, vB.z + borda);
    float pant = smoothstep(0.25, 0.75, vB.y + borda);
    float cinza = smoothstep(0.25, 0.75, vB.w + borda);
    col = mix(col, mix(vec3(0.66, 0.58, 0.40), vec3(0.76, 0.67, 0.48), d2) * (0.9 + 0.2 * d1), arido * 0.85);
    col = mix(col, mix(vec3(0.20, 0.27, 0.20), vec3(0.28, 0.33, 0.22), d1), pant * 0.85);
    col = mix(col, mix(vec3(0.17, 0.15, 0.14), vec3(0.26, 0.22, 0.19), d1), cinza);
    // entorno do sítio 3D: relva viva, lavouras, flores, terra queimada
    vec4 en = vec4(0.0);
    vec2 qe = P - uChaoArea.xy;
    if (uChaoArea.w > 0.0 && max(abs(qe.x), abs(qe.y)) < uChaoArea.z) en = texture2D(uChao, qe / uChaoArea.z * 0.5 + 0.5) * uChaoArea.w;
    col = mix(col, mix(vec3(0.27, 0.35, 0.17), vec3(0.37, 0.42, 0.23), d1), en.a * 0.75 * (1.0 - cinza));
    if (en.r > 0.01) {
      float sebe;
      vec3 ct = talhao(qe, W, sebe) * (0.92 + 0.16 * d1);
      col = mix(col, mix(ct, vec3(0.23, 0.31, 0.13), sebe * 0.8), smoothstep(0.25, 0.6, en.r));
    }
    // margens dos rios: relva mais escura e úmida, com cascalho na beira
    float umidade = (1.0 - smoothstep(0.0, 0.22, tr.x)) * (1.0 - cinza) * uTemTracado;
    col = mix(col, vec3(0.27, 0.38, 0.16), umidade * 0.5);
    col = mix(col, vec3(0.55, 0.50, 0.39), (1.0 - smoothstep(0.0, 0.012 + Wp, tr.x)) * 0.65 * uTemTracado);
    // areia junto ao mar
    float areia = (1.0 - smoothstep(0.0022, 0.0048, h + (pont - 0.5) * 0.002)) * (1.0 - smoothstep(0.02, 0.06, length(vG))) * (1.0 - pant);
    col = mix(col, vec3(0.74, 0.67, 0.50) * (0.92 + 0.14 * d1), areia * 0.8);
    // florestas
    float fdens = smoothstep(0.2, 0.7, vB.x + borda) * (0.8 + 0.4 * d1);
    vec3 fc = vMata * (0.8 + 0.4 * detalheW(P - 7.0, 0.7, W));
    col = mix(col, fc, clamp(fdens, 0.0, 1.0) * (1.0 - max(0.65 * en.a, en.r)));
    // rocha nas encostas e nas alturas
    float veio = manchas(P + 7.0, 7.0, W);
    vec3 rocha = mix(vec3(0.33, 0.31, 0.29), vec3(0.53, 0.50, 0.46), veio) * (0.85 + 0.3 * d1);
    rocha = mix(rocha, vec3(0.46, 0.40, 0.31), smoothstep(0.55, 0.8, d2) * 0.35);
    rocha = mix(rocha, vec3(0.20, 0.17, 0.16) * (0.8 + 0.5 * veio), cinza * 0.85); // escória e lava velha
    // a íngreme mostra a pedra; acima da linha das árvores a relva rareia de vez
    float pedra = smoothstep(0.30, 0.62, slope * uExag * 0.42 + smoothstep(0.7, 1.9, h + (veio - 0.5) * 0.7) * 0.62);
    pedra = max(pedra, smoothstep(0.10, 0.22, ingreme) * 0.55);
    col = mix(col, rocha, pedra);
    if (en.g > 0.01) {
      // tufos pequenos de perto; de longe, só um véu da cor das flores
      float tufo = smoothstep(0.62, 0.82, vnoise(qe / 0.009)) * smoothstep(0.35, 0.75, vnoise(qe / 0.07 + 5.0)) * (1.0 - smoothstep(0.003, 0.012, Wp));
      col = mix(col, uFlor, en.g * (0.09 + 0.6 * tufo) * (1.0 - pedra));
    }
    if (en.b > 0.01) {
      float cha = vnoise(qe / 0.29) * 0.6 + d1 * 0.4;
      col = mix(col, mix(vec3(0.13, 0.115, 0.105), vec3(0.31, 0.265, 0.22), cha), en.b * (0.88 - 0.3 * pedra));
      float fenda = smoothstep(0.045, 0.012, abs(vnoise(qe / 0.9 + 31.0) - 0.5)) * step(0.55, vnoise(qe / 3.8 + 9.0));
      col *= 1.0 - 0.65 * fenda * en.b * cinza;
    }
    // trilha de terra batida
    col = mix(col, vec3(0.56, 0.47, 0.34) * (0.9 + 0.2 * d1), (1.0 - smoothstep(-0.003, 0.004 + Wp, tr.y)) * 0.85 * uTemTracado);
    // grão das texturas de perto (média 0,72)
    if (uTemChaoFino > 0.5) {
      float perto = 1.0 - smoothstep(0.02, 0.12, Wp);
      if (perto > 0.0) {
        vec3 g1 = mix(texture2D(uRelva, P1).rgb, texture2D(uRocha, P1 * 0.5).rgb, pedra) / 0.72, g2 = mix(texture2D(uRelva, P2 * 1.0 + 0.37).rgb, texture2D(uRocha, P2 + 0.21).rgb, pedra) / 0.72;
        col *= mix(vec3(1.0), pow(g1 * g2, vec3(0.9)) * vec3(0.80, 0.80, 0.78), perto);
      }
    }
    // neve
    float linhaNeve = uSnowLine + 0.4 - 0.00012 * clamp(vWorld.y + 700.0, -900.0, 1300.0) + (veio - 0.5) * 1.7 + vE.w * 2.3; // em Númenor e Aman, só os cumes mais altos
    float neve = smoothstep(linhaNeve - 0.6, linhaNeve + 0.45, h - 0.55 * max(dot(normalize(vec2(-G) + 1e-5), vec2(0.0, -1.0)), 0.0) * slope) * (1.0 - smoothstep(0.42, 0.8, slope * uExag * 0.5) * 0.9);
    neve = max(neve * (1.0 - 0.95 * cinza), vE.x);
    col = mix(col, vec3(0.92, 0.94, 0.97) * (0.92 + 0.1 * d1), clamp(neve, 0.0, 1.0));
    // reconstrução artística: menos saturação
    float lum = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(col, vec3(lum) * vec3(1.0, 0.98, 0.94), (1.0 - cert) * (0.22 + 0.5 * uCertShow));
    col = lin(col);
    // iluminação
    float dif = max(dot(N, uSunDir), 0.0);
    // sombreamento cartográfico fixo (luz do noroeste) para manter o relevo legível
    float hs = dot(N, normalize(vec3(-0.55, 0.55, 0.62)));
    col *= mix(1.0, clamp(0.25 + hs * 1.05, 0.18, 1.45), 0.58);
    float amb = 0.55 + 0.45 * N.z;
    luz = uSunColor * dif + uSky * amb * 0.55 + uGround * (1.0 - N.z) * 0.4;
    // oclusão aproximada nos vales
    luz *= 0.82 + 0.18 * smoothstep(-0.2, 0.2, vG.x * 0.0 + N.z - 0.6);
    if (treeVis > 0.001) {
      float dT2 = max(dot(N, LT), 0.0);
      luz += uTreeColor * treeVis * fallT * (0.30 + 0.85 * dT2);
    }
    vec3 dL1 = uLamp1Pos - vWorld; float f1 = 1.0 / (1.0 + pow(length(dL1.xy) / 1300.0, 2.0));
    vec3 dL2 = uLamp2Pos - vWorld; float f2 = 1.0 / (1.0 + pow(length(dL2.xy) / 1300.0, 2.0));
    vec3 L1 = normalize(dL1 + vec3(0.0, 0.0, length(dL1.xy) * 0.3));
    vec3 L2 = normalize(dL2 + vec3(0.0, 0.0, length(dL2.xy) * 0.3));
    luz += uLamp1Color * f1 * (0.3 + 0.7 * max(dot(N, L1), 0.0)) + uLamp2Color * f2 * (0.3 + 0.7 * max(dot(N, L2), 0.0));
    col *= luz;
    col = mix(col, corAgua, rio);
    // brilho próprio de Aman em modo velado
    col = mix(col, col * 0.8 + lin(vec3(0.95, 0.85, 0.55)) * 0.12, uVeil);
  }
  // sobreposição vetorial (rios, estradas, fronteiras)
  if (uHasOverlay > 0.5) {
    vec2 uv = (vWorld.xy - uOrigin) / uSize;
    vec4 ov = texture2D(uOverlay, uv);
    // de perto a paisagem fala mais alto que as cores dos reinos
    col = mix(col, ov.rgb * uOverlayLight, ov.a * mix(1.0, 0.22, (1.0 - smoothstep(12.0, 70.0, vDist)) * uTemChaoFino));
  }
  // névoa atmosférica
  float fog = 1.0 - exp(-pow(vDist * uFogDensity, 1.25));
  col = mix(col, lin(uFogColor), clamp(fog, 0.0, 1.0));
  if (uVeil > 0.5 && agua) discard;
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

/** Texturas do chão próximo, comuns a todos os ladrilhos. */
export function carregarChaoFino(us: UniformesGlobais[], base = './') {
  const carregador = new THREE.TextureLoader();
  Promise.all((['relva', 'rocha', 'ondas'] as const).map((n) => carregador.loadAsync(`${base}texturas3d/${n}.webp`))).then(([relva, rocha, ondas]) => {
    for (const t of [relva, rocha, ondas]) {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = 4;
    }
    for (const u of us) {
      u.uRelva.value = relva;
      u.uRocha.value = rocha;
      u.uOndas.value = ondas;
      u.uTemChaoFino.value = 1;
    }
  }, () => { /* sem as texturas, o chão continua só com as cores do atlas */ });
}

export function criarMaterialTile(g: UniformesGlobais): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      ...g,
      uOrigin: { value: new THREE.Vector2() },
      uSize: { value: 1 },
      uMorph: { value: 1 },
      uSkirt: { value: 1 },
      uOverlay: { value: null },
      uHasOverlay: { value: 0 },
      uTracado: { value: null },
      uTemTracado: { value: 0 },
      uFase: { value: new THREE.Vector4() },
    },
    vertexShader: vert,
    fragmentShader: frag,
    extensions: { derivatives: true } as unknown as THREE.ShaderMaterial['extensions'],
  });
}
