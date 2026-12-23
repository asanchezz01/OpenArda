"""Catálogo dos sítios montados no Blender: planta de origem, escala das texturas, alcance da oclusão."""
import cidades as C
import argonath as A
import enriquecer
import ermos as E
import fortalezas as F
import imladris as I
import khazad_dum as K
import natureza as N
import natureza_terceira as T
import povoados as V
import reinos as R
from comum import Contexto


class Sitio:
    def __init__(s, planta, fn, escala=1., ao=.05, folga=.007, amostras=24, fases=None, sem_ao=()):
        s.planta, s.fn, s.escala, s.ao, s.folga, s.amostras = planta, fn, escala, ao, folga, amostras; s.fase = planta.split('--')[1]; s.fases = fases; s.sem_ao = sem_ao   # materiais que a oclusão não toca
    def construir(s, ctx): return s.fn(ctx)
    def grupos_de_oclusao(s, objs, base=None):
        """Cada conjunto de fases recebe a oclusão só do que existe junto com ele; as peças fixas, a do que existe na fase `base`."""
        regra = lambda o: o['no'][3:].split('#')[0].split('|') if o['no'].startswith('se:') else None; conj = {}
        for o in objs: conj.setdefault(tuple(regra(o) or ()), []).append(o)
        return [(g, {o for o in objs if regra(o) is None or (k[-1] if k else base or s.fase) in regra(o)}) for k, g in conj.items()]
    def ocultos_na_previa(s, a): return {n for n in a.nos if n.startswith('se:') and s.fase not in n[3:].split('#')[0].split('|')}


SITIOS = {}
def sitio(id, fases, fn, **k):
    for f in fases.split(): SITIOS[f'{id}--{f}'] = Sitio(f'{id}--{f}', fn, **k)


sitio('barad-dur', 'construcao integra alicerces ruinas', F.barad_dur, escala=2., ao=.12, folga=.012)
sitio('minas-ithil', 'ithil ruinas morgul', F.minas_ithil, escala=.8, folga=.012)
sitio('carn-dum', 'ativo ruina', F.carn_dum, escala=1.)
sitio('annuminas', 'ativo abandonado', C.annuminas, escala=.9, folga=.01)
sitio('fornost', 'ativo ruina', C.fornost, escala=.9, folga=.012)
sitio('ost-in-edhil', 'ativo destruido', C.ost_in_edhil, escala=.8, folga=.01)
sitio('osgiliath', 'integra incendiada ruinas ponte-partida', C.osgiliath, escala=.9, folga=.014)
sitio('tirion', 'ativo', C.tirion, escala=.9, folga=.01)
sitio('valmar', 'ativo', C.valmar, escala=.9, folga=.01)
sitio('mithlond', 'ativo', C.mithlond, escala=.8, folga=0.)
sitio('tol-uinen', 'ativo', C.calmindon, escala=.35, folga=0., ao=.02)
sitio('grande-armada', 'ativo', C.armada, escala=.5, folga=0., ao=.03)
sitio('erebor', 'thrain abandonado smaug', E.saloes, escala=.8, folga=.02)
sitio('saloes-thranduil', 'ativo', E.saloes, escala=.8, folga=.016)
sitio('nargothrond', 'integra-corte glaurung-corte abandonada-corte', E.saloes, escala=.8, folga=.014)
sitio('angband', 'ativo', E.angband, escala=9., ao=.5, folga=.02)
sitio('abismo-de-helm', 'ativo ruina', E.helm, escala=.7, folga=.012)
sitio('caras-galadhon', 'ativo', E.caras_galadhon, escala=.6, folga=.016)
sitio('orfalch-echor', 'seis sete abandonado', E.orfalch, escala=.7)
sitio('rammas-echor', 'ativo ruina', E.rammas, escala=1.5)
sitio('meneltarma', 'ativo', E.meneltarma, escala=1.2)
sitio('imladris', 'ativo', I.imladris, escala=.3, ao=.03, folga=.006, sem_ao=('solo',))
# Dois arquivos: o reino com as lâmpadas acesas e Moria às escuras; empacotar.mjs liga as demais fases a eles.
SITIOS['khazad-dum--integra'] = Sitio('khazad-dum--integra', K.khazad_dum, .42, .03, .006, 24, ['durin', 'integra'], sem_ao=('solo',))
SITIOS['khazad-dum--lago'] = Sitio('khazad-dum--lago', K.khazad_dum, .42, .03, .006, 24, ['abandonado', 'balin', 'ruinas-de-balin', 'lago', 'lago-ponte-partida'], sem_ao=('solo',))
sitio('vila-dos-hobbits', 'condado mallorn', V.vila_dos_hobbits, escala=.35, ao=.02, folga=.006, sem_ao=('solo',))
sitio('isengard', 'jardim saruman inundada', V.isengard, escala=.8, folga=.01)
sitio('bri', 'ativo', V.bri, escala=.4, ao=.025, folga=.008, sem_ao=('solo',))
sitio('esgaroth', 'ativo queimada', V.esgaroth, escala=.35, ao=.02, folga=0.)
sitio('valle', 'ativo ruina', V.valle, escala=.6, ao=.03, folga=.012)
sitio('amon-sul', 'ativo ruina', V.amon_sul, escala=.25, ao=.015, folga=.01)
sitio('dol-guldur', 'ativo ruina', V.dol_guldur, escala=.8, folga=.012)
sitio('argonath', 'ativo', A.argonath, escala=.5, ao=.05, folga=0., amostras=32)
sitio('dol-amroth', 'ativo', V.dol_amroth, escala=.7, ao=.04, folga=0.)
sitio('alqualonde', 'ativo', V.alqualonde, escala=.7, ao=.04, folga=0.)
sitio('vinyamar', 'ativo abandonado', V.vinyamar, escala=.6, ao=.04, folga=.012)
sitio('morannon', 'gondor abandonado ativo destruido', V.morannon, escala=1.2, ao=.08, folga=.01)
sitio('himring', 'ativo abandonado', V.himring, escala=.7, ao=.04, folga=.012)
sitio('tol-sirion', 'ativo ruina', V.tol_sirion, escala=.5, ao=.03, folga=0.)
sitio('pelargir', 'ativo', V.pelargir, escala=.7, ao=.04, folga=0.)
SITIOS['minas-anor'] = Sitio('minas-anor--arvore-viva', R.minas_tirith, escala=.5, ao=.02, folga=.035)
SITIOS['edoras'] = Sitio('edoras--verao-9-8', R.edoras, escala=.4, ao=.02, folga=.035)
sitio('edoras', 'inverno-8-0', R.edoras, escala=.4, ao=.02, folga=.035)


# Sítios de planta já detalhada: refeitos peça a peça, com todas as fases em um arquivo.
def refeito(id, fases, padrao, escala, junto=True, **k):
    fs = fases.split()
    if junto and len(fs) > 1: SITIOS[id] = Sitio(f'{id}--{padrao}', enriquecer.refazer, escala, .05 * escala, None, 16, fs, **k)
    else:
        for f in fs: SITIOS[f'{id}--{f}'] = Sitio(f'{id}--{f}', enriquecer.refazer, escala, .05 * escala, None, 16, [f], **k)


refeito('gondolin', 'construcao integra ruinas', 'integra', 3., junto=False)
refeito('armenelos', 'nimloth templo', 'nimloth', .45)
refeito('romenna', 'barcos navios fieis', 'navios', .45)
refeito('menegroth', 'integra saqueada destruida', 'integra', .4)
refeito('nargothrond', 'integra ponte glaurung abandonada', 'ponte', .35)
refeito('andunie', 'porto senhorio', 'senhorio', .5)
refeito('avallone', 'ativo', 'ativo', .55)
refeito('eldalonde', 'eldar sombra', 'eldar', .45)
refeito('nindamos', 'ativo', 'ativo', .4)
refeito('emerie', 'ativo', 'ativo', .3)
refeito('hyarastorni', 'ativo', 'ativo', .3)
refeito('noirinan', 'ativo', 'ativo', .5)


# Paisagens das fotografias.
sitio('ezellohar', 'ativo ruina', N.ezellohar, escala=.5, ao=.03, folga=.01)
sitio('taniquetil', 'ativo', N.taniquetil, escala=2.5, ao=.12, folga=.03)
sitio('pelori', 'ativo', N.pelori, escala=3.5, ao=.3, folga=0.)
SITIOS['helcaraxe'] = Sitio('helcaraxe--travessia', N.helcaraxe, 1., .03, .008, 24, ['ativo', 'travessia'])
sitio('doriath', 'ativo', N.doriath, escala=.35, ao=.02, folga=.008)
sitio('nan-elmoth', 'ativo', N.nan_elmoth, escala=.35, ao=.02, folga=.008)
sitio('brethil', 'ativo', N.brethil, escala=.3, ao=.015, folga=.008)
sitio('cabed-en-aras', 'ativo', N.cabed_en_aras, escala=.6, ao=.04, folga=.008)
sitio('ossiriand', 'ativo', N.ossiriand, escala=.4, ao=.02, folga=.008)
sitio('hithlum', 'ativo', N.hithlum, escala=1.2, ao=.08, folga=.01)
sitio('dorthonion', 'ativo ruina', N.dorthonion, escala=.8, ao=.05, folga=.014)
sitio('anfauglith', 'ativo ruina', N.anfauglith, escala=.6, ao=.03, folga=.01)
sitio('brithombar', 'ativo destruido', N.brithombar, escala=.5, ao=.03, folga=0.)
sitio('portos-sirion', 'ativo destruido', N.portos_sirion, escala=.35, ao=.02, folga=0.)
sitio('ered-luin', 'ativo', N.ered_luin, escala=1.4, ao=.1, folga=.01)
sitio('cuivienen', 'ativo', N.cuivienen, escala=.9, ao=.06, folga=.004)
sitio('numenor', 'onda', T.numenor, escala=1.2, ao=.08, folga=0.)
sitio('emyn-beraid', 'ativo', T.emyn_beraid, escala=.6, ao=.04, folga=.008)
sitio('hithaeglir', 'ativo', T.hithaeglir, escala=2.5, ao=.12, folga=.03)
sitio('ered-nimrais', 'ativo', T.ered_nimrais, escala=1., ao=.06, folga=.01)
sitio('fangorn', 'ativo', T.fangorn, escala=.35, ao=.02, folga=.008)
sitio('floresta-trevas', 'ativo', T.floresta_trevas, escala=.35, ao=.02, folga=.008)
sitio('rio-anduin', 'ativo', T.rio_anduin, escala=.6, ao=.03, folga=.004)
sitio('campos-de-lis', 'ativo', T.campos_de_lis, escala=.4, ao=.015, folga=.006)
sitio('mar-rhun', 'ativo', T.mar_rhun, escala=.6, ao=.03, folga=.004)
sitio('rauros', 'ativo', T.rauros, escala=1., ao=.06, folga=.004)
sitio('belegaer', 'ativo', T.belegaer, escala=.7, ao=.04, folga=0.)
sitio('orodruin', 'ativo', T.orodruin, escala=1.6, ao=.1, folga=.02)
SITIOS['mordor'] = Sitio('mordor--guerra', T.mordor, 1., .05, .01, 24, ['ativo', 'guerra'])
sitio('dagorlad', 'ativo', T.dagorlad, escala=.4, ao=.02, folga=.006)
