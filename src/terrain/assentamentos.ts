// Zonas em que o relevo fino, as margens e os meandros não são alterados: ali as maquetes 3D já estão encaixadas no
// terreno. x, y e raio em km; tests/entornos.test.ts confere a lista com os sítios da camada 3D.
import { smoothstep } from './noise';

type Zona = [x: number, y: number, raio: number];
/** Maquetes encaixadas no relevo da primeira versão, que continua valendo sob elas (ver heranca). */
export const PRIMEIRAS: Record<string, Zona> = {
  'abismo-de-helm': [1222, -1104, 1], andunie: [-2564.87, -574.77, 1.6], angband: [-258, 275, 4.6], annuminas: [609, -272, 1.1],
  armenelos: [-2178, -719, 1.3], avallone: [-3166.17, -142, 4.3], 'barad-dur': [2013, -1249, 1.4], 'caras-galadhon': [1397, -728, 0.9],
  'carn-dum': [1021, -10, 0.8], edoras: [1312, -1143, 0.9], eldalonde: [-2453.94, -771.25, 1.1], emerie: [-2308, -822, 0.8],
  erebor: [1816, -192, 0.8], fornost: [784, -247, 0.8], gondolin: [-308, -9, 5.8], 'grande-armada': [-2565, -573.7, 1.1],
  hyarastorni: [-2286, -795, 0.7], 'khazad-dum': [1237, -610, 1.2], menegroth: [-168.7, -114.42, 1.1], meneltarma: [-2250, -700, 11],
  'minas-anor': [1732, -1342, 1.5], 'minas-ithil': [1821, -1333, 1], mithlond: [373.14, -414.04, 1.3], nargothrond: [-420.893, -211.41, 1.1],
  nindamos: [-2208, -932.77, 0.8], numenor: [-2250, -700, 3], noirinan: [-2253, -740, 1.3], 'orfalch-echor': [-343, -49, 13], osgiliath: [1761.4, -1337, 1.9],
  'ost-in-edhil': [1057, -655, 0.8], 'rammas-echor': [1749, -1349, 22.5], romenna: [-2125.15, -732, 1.3], 'saloes-thranduil': [1772, -228.55, 0.8],
  tirion: [-3528, -120, 1.3], 'tol-uinen': [-2125, -732, 0.5], valmar: [-3905, -150, 1.1],
};
/** Maquetes feitas já sobre o relevo atual. */
const RECENTES: Record<string, Zona> = {
  alqualonde: [-3430.6, 67.5, 1.2], 'amon-sul': [931, -396, 0.7], argonath: [1582.52, -1087.5, 1], bri: [825, -400, 1], 'dol-amroth': [1257.65, -1503.25, 1.1], 'dol-guldur': [1569, -698, 1],
  esgaroth: [1807.4, -234.6, 0.9], himring: [0, 0, 0.9], imladris: [1267, -378, 0.8], isengard: [1156, -981, 1.1], morannon: [1822, -1147, 1.4], pelargir: [1660.4, -1546.4, 1.2],
  'tol-sirion': [-357, 26, 0.7], valle: [1815.7, -197.3, 0.8], 'vila-dos-hobbits': [662, -393.3, 1.1], vinyamar: [-694, -74, 1],
  // paisagens das fotografias
  ezellohar: [-3960, -150, 0.9], taniquetil: [-3560, -330, 4.3], pelori: [-3456, -118, 5.5], helcaraxe: [-1980, 1820, 1.8], doriath: [-194, -141, 0.8], 'nan-elmoth': [-40, -97, 0.7],
  brethil: [-316, -89, 0.8], 'cabed-en-aras': [-359.7, -112.72, 1], ossiriand: [178, -346, 0.9], hithlum: [-505, 101, 2.4], dorthonion: [-212.5, 18, 1.8], anfauglith: [-167, 143, 1.8], brithombar: [-653, -228.95, 0.9],
  'portos-sirion': [-353.4, -442, 0.9], 'ered-luin': [245, -160, 3], 'emyn-beraid': [459, -449, 1.2], hithaeglir: [1267, -597, 3], 'floresta-trevas': [1690, -374, 0.7], 'rio-anduin': [1504.5, -518.35, 1.6],
  'campos-de-lis': [1476, -529, 1], 'mar-rhun': [2378.8, -721, 1.6], cuivienen: [4127.3, 1260, 1.7], fangorn: [1295, -891, 0.7], rauros: [1599, -1143.4, 2], 'ered-nimrais': [1416, -1212, 2.6], orodruin: [1945, -1267, 2.6],
  mordor: [2095, -1374, 2], dagorlad: [1832, -1104, 1], belegaer: [226.4, -710.1, 1.3],
};
export const ASSENTAMENTOS: Record<string, Zona> = { ...PRIMEIRAS, ...RECENTES };
const HERDADOS = Object.values(PRIMEIRAS);
const LISTA = Object.values(ASSENTAMENTOS);

/** 0 sob as maquetes, 1 longe delas. */
export function afastamento(x: number, y: number): number {
  let q = 1;
  for (const [ax, ay, r] of LISTA) {
    const dx = Math.abs(x - ax), fim = r * 1.6 + 0.8;
    if (dx >= fim || Math.abs(y - ay) >= fim) continue;
    q = Math.min(q, smoothstep(r, fim, Math.hypot(dx, y - ay)));
  }
  return q;
}

/** Peso do relevo antigo: 1 sob as maquetes encaixadas nele, 0 a alguns quilômetros dali. */
export function heranca(x: number, y: number): number {
  let q = 0;
  for (const [ax, ay, r] of HERDADOS) {
    const dx = Math.abs(x - ax), fim = r * 1.5 + 6;
    if (dx >= fim || Math.abs(y - ay) >= fim) continue;
    q = Math.max(q, 1 - smoothstep(r * 1.15 + 0.5, fim, Math.hypot(dx, y - ay)));
  }
  return q;
}

/** Distância (km) até a maquete mais próxima. */
export function distAssentamento(x: number, y: number): number {
  let d = Infinity;
  for (const [ax, ay] of LISTA) d = Math.min(d, Math.hypot(x - ax, y - ay));
  return d;
}
