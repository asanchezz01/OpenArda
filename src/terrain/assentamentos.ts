// Zonas em que o relevo fino, as margens e os meandros não são alterados: ali as maquetes 3D já estão encaixadas no
// terreno. x, y e raio em km; tests/entornos.test.ts confere a lista com os sítios da camada 3D.
import { smoothstep } from './noise';

export const ASSENTAMENTOS: Record<string, [x: number, y: number, raio: number]> = {
  'abismo-de-helm': [1222, -1104, 1], andunie: [-2564.87, -574.77, 1.6], angband: [-258, 275, 4.6], annuminas: [609, -272, 1.1],
  armenelos: [-2178, -719, 1.3], avallone: [-3166.17, -142, 4.3], 'barad-dur': [2013, -1249, 1.4], 'caras-galadhon': [1397, -728, 0.9],
  'carn-dum': [1021, -10, 0.8], edoras: [1312, -1143, 0.9], eldalonde: [-2453.94, -771.25, 1.1], emerie: [-2308, -822, 0.8],
  erebor: [1816, -192, 0.8], fornost: [784, -247, 0.8], gondolin: [-308, -9, 5.8], 'grande-armada': [-2565, -573.7, 1.1],
  hyarastorni: [-2286, -795, 0.7], 'khazad-dum': [1237, -610, 1.2], menegroth: [-168.7, -114.42, 1.1], meneltarma: [-2250, -700, 11],
  'minas-anor': [1732, -1342, 1.5], 'minas-ithil': [1821, -1333, 1], mithlond: [373.14, -414.04, 1.3], nargothrond: [-420.893, -211.41, 1.1],
  nindamos: [-2208, -932.77, 0.8], noirinan: [-2253, -740, 1.3], 'orfalch-echor': [-343, -49, 13], osgiliath: [1761.4, -1337, 1.9],
  'ost-in-edhil': [1057, -655, 0.8], 'rammas-echor': [1749, -1349, 22.5], romenna: [-2125.15, -732, 1.3], 'saloes-thranduil': [1772, -228.55, 0.8],
  tirion: [-3528, -120, 1.3], 'tol-uinen': [-2125, -732, 0.5], valmar: [-3905, -150, 1.1],
};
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

/** Distância (km) até a maquete mais próxima. */
export function distAssentamento(x: number, y: number): number {
  let d = Infinity;
  for (const [ax, ay] of LISTA) d = Math.min(d, Math.hypot(x - ax, y - ay));
  return d;
}
