import { faseAtual, feicaoPorId, lugarPorId, statusLugar, tempo } from './data';
import type { Lugar, Pt, TempoRef, Vista } from './types';

interface Destino3d {
  id: string;
  padrao: string;
  vista: [distancia: number, rumo: number, inclinacao: number];
  em?: Pt;
  raio?: number;
  agua?: boolean;
  inicio?: TempoRef;
  fases?: Record<string, string>;
  pontos?: { nome: string; dx: number; dy: number; rumo: number; inclinacao: number; d?: number; alto?: number }[];
  texto: string;
  ressalva: string;
}

const destinos: Destino3d[] = [
  { id: 'avallone', padrao: 'AA:#aa-silmarils', em: [-3166.17, -142], vista: [3.05, 249, 84], agua: true,
    texto: 'A torre branca domina o porto, acima de um cais com duas arcadas. Casas de telhados escuros e pátios sobem pela encosta de Tol Eressëa, diante dos veleiros.',
    ressalva: 'A torre e o porto voltado para leste vêm da Akallabêth. A planta, as fachadas, os patamares e os barcos foram reconstruídos a partir da fotografia do atlas.' },
  { id: 'osgiliath', padrao: 'TE:1000', em: [1761.4, -1337], vista: [3.8, 355, 64],
    fases: { 'SE:3320': 'integra', 'TE:1437': 'incendiada', 'TE:1640': 'ruinas', 'TE:3018': 'ponte-partida' },
    texto: 'Bairros nas duas margens do Anduin, uma grande ponte e a Cúpula das Estrelas. A Contenda e o abandono deixam casas queimadas e a cúpula caída. A ponte aparece partida a partir de 3018 T.E.',
    ressalva: 'A planta, a forma da cúpula e os danos de cada fase são interpretativos. A capital nas duas margens e a perda da cúpula seguem o Apêndice A.' },
  { id: 'rammas-echor', padrao: 'TE:3018', vista: [17, 270, 68],
    texto: 'Siga o muro do Pelennor até as Fortalezas da Calçada, no caminho de Osgiliath. Em 3019 T.E., abrem-se brechas no circuito.',
    ressalva: 'A forma do circuito, a data de início e a posição das brechas são aproximadas. O muro e as Fortalezas da Calçada vêm do Livro V.' },
  { id: 'minas-ithil', padrao: 'TE:3018', vista: [2.7, 85, 65], raio: 0.45,
    fases: { 'SE:3320': 'ithil', 'SE:3429': 'ruinas', 'TE:1': 'ithil', 'TE:2002': 'morgul' },
    texto: 'A mudança de Minas Ithil para Minas Morgul transforma a cidade clara na fortaleza de luz pálida, com a torre e a ponte sobre o vale.',
    ressalva: 'A planta, o desenho do vale e os danos são interpretativos. A luz e a torre de Minas Morgul são descritas no Livro IV, cap. 8.' },
  { id: 'abismo-de-helm', padrao: 'TE:3018', vista: [2.1, 205, 66], raio: 0.5,
    texto: 'O Forte da Trombeta protege a entrada do desfiladeiro. O Muro de Helm atravessa o vale diante do caminho para Aglarond e sofre uma brecha em 3019 T.E.',
    ressalva: 'A forma do forte, a data inicial e a escala do desfiladeiro são aproximadas. O forte, a entrada das cavernas, o bueiro e a brecha seguem o Livro III, cap. 7 e 8.' },
  { id: 'meneltarma', padrao: 'SE:3000', vista: [29, 310, 63],
    texto: 'A estrada sobe em espiral até o santuário de Eru, uma clareira aberta ao céu no cume.',
    ressalva: 'A estrada em espiral e o cume aberto seguem Contos Inacabados. O percurso exato, a largura da estrada e a altitude são interpretações do atlas.' },
  { id: 'andunie', padrao: 'SE:3000', em: [-2564.87, -574.77], vista: [2.65, 156, 62], agua: true,
    fases: { 'SE:32': 'porto', 'SE:630': 'senhorio' },
    texto: 'Cais e armazéns de cantaria ao pé de três terraços. A partir de 630 S.E., o solar dos Senhores de Andúnië aparece no alto da encosta.',
    ressalva: 'Contos Inacabados descreve as habitações na encosta. O solar, os cais e as fachadas foram reconstruídos artisticamente com referências das fotografias do atlas.' },
  { id: 'eldalonde', padrao: 'SE:1200', em: [-2453.94, -771.25], vista: [2.4, 245, 67], agua: true,
    fases: { 'SE:32': 'eldar', 'SE:2251': 'sombra' },
    texto: 'O porto fica na foz do Nunduinë, entre as árvores perfumadas de Nísimaldar. Na fase inicial, veleiros claros representam as visitas de Eressëa.',
    ressalva: 'O porto e as árvores vêm de Contos Inacabados. A maquete usa 2251 S.E., ano da divisão dos Númenóreanos no atlas, para representar o afastamento dos Eldar. Pórtico, cais e embarcações são interpretações.' },
  { id: 'nindamos', padrao: 'SE:3000', em: [-2208, -932.77], vista: [1.9, 23, 65], agua: true,
    texto: 'Uma aldeia de pescadores ocupa os baixios da foz do Siril, com casas baixas, passadiços e pequenas embarcações.',
    ressalva: 'Contos Inacabados situa a aldeia junto aos pântanos do Siril. As estacas, os telhados e a distribuição das casas são interpretações.' },
  { id: 'emerie', padrao: 'SE:882', inicio: 'SE:882', vista: [1.12, 15, 61],
    texto: 'A Casa Branca de Erendis fica entre pastagens. Um redil recorda os rebanhos do Mittalmar e a juventude de Ancalimë.',
    ressalva: 'A casa e os rebanhos vêm de Aldarion e Erendis. O atlas usa o ano da visita de Aldarion como primeira data da maquete. A planta e o alpendre são interpretações.' },
  { id: 'hyarastorni', padrao: 'SE:882', inicio: 'SE:882', vista: [1.5, 5, 60],
    texto: 'A propriedade de Hallatan reúne a casa principal, anexos rurais e muros baixos de pastagem no Mittalmar.',
    ressalva: 'A visita de Aldarion à casa de Hallatan é narrada em Aldarion e Erendis, em 882 S.E. A posição, a planta e os celeiros são interpretações.' },
  { id: 'noirinan', padrao: 'SE:3000', inicio: '#se-elros', vista: [2.45, 0, 66],
    texto: 'Entradas funerárias abrem-se na rocha ao pé do Meneltarma, com uma sepultura em destaque dedicada a Elros.',
    ressalva: 'Contos Inacabados situa os túmulos reais escavados na rocha. A data inicial usa a morte de Elros. A quantidade, a posição das aberturas e a cantaria são interpretações.' },
  { id: 'grande-armada', padrao: 'SE:3318', vista: [3.4, 215, 64], agua: true,
    texto: 'Navios da Grande Armada se reúnem ao largo do oeste de Númenor, antes da partida para Aman.',
    ressalva: 'A preparação da frota é descrita na Akallabêth. O ponto de reunião, os navios e sua quantidade são escolhas artísticas.' },
  { id: 'tol-uinen', padrao: 'SE:3000', vista: [1.2, 260, 66], agua: true,
    texto: 'Uma pequena ilha abriga Calmindon, a torre erguida por Aldarion na baía de Rómenna.',
    ressalva: 'A data usada no atlas, a posição da ilhota e o desenho da torre são aproximados. A construção é relatada em Aldarion e Erendis.' },
  { id: 'orfalch-echor', padrao: 'PE:495', vista: [26, 42, 72],
    fases: { 'PE:116': 'seis', 'PE:473': 'sete', 'PE:510': 'abandonado' },
    texto: 'A passagem reúne os portões de madeira, pedra, bronze, ferro torcido, prata e ouro. O de aço aparece depois da Nirnaeth Arnoediad.',
    ressalva: 'Os materiais e a ordem seguem Contos Inacabados. Posição, dimensões e datas são aproximadas. O estado pós-510 indica o abandono do acesso.' },
  { id: 'mithlond', padrao: 'TE:3021', em: [373.14, -414.04], vista: [2.7, 148, 65], agua: true,
    texto: 'Cais e estaleiros dos Portos Cinzentos, com navios de Círdan voltados para o Golfo de Lhûn.',
    ressalva: 'O porto e as partidas para o oeste são documentados. A implantação local, as oficinas e o desenho dos navios são interpretativos.' },
  { id: 'ost-in-edhil', padrao: 'SE:1590', vista: [2.3, 315, 65], raio: 0.65,
    texto: 'As oficinas dos Gwaith-i-Mírdain se agrupam em torno de um pátio, com forjas e chaminés. Em 1697 S.E., a cidade se torna ruína.',
    ressalva: 'Contos Inacabados situa os ferreiros élficos na cidade. Planta, forjas, posição e materiais do conjunto são interpretativos.' },
  { id: 'annuminas', padrao: 'TE:150', vista: [2.6, 230, 66], raio: 0.4,
    texto: 'A capital de Elendil domina a margem do Nenuial. A cidade ativa dá lugar a ruínas e volta a aparecer restaurada na Quarta Era.',
    ressalva: 'O lago, o abandono e a restauração vêm da tradição do Reino do Norte. A torre, o cais e o traçado são interpretativos.' },
  { id: 'fornost', padrao: 'TE:1400', vista: [2.5, 345, 64], raio: 0.65,
    texto: 'Fortaleza nas Colinas do Norte, com anéis de defesa e um paço. A queda de Arthedain em 1974 T.E. deixa brechas e torres truncadas.',
    ressalva: 'O sítio nas Colinas do Norte e a queda seguem o Apêndice A. O desenho das muralhas e da cidade é interpretativo.' },
  { id: 'carn-dum', padrao: 'TE:1800', vista: [3.9, 345, 67], raio: 0.5,
    texto: 'Uma estrada em zigue-zague leva à fortaleza montanhosa do Rei-bruxo. Ruínas ocupam o sítio após a derrota de Angmar.',
    ressalva: 'Tolkien dá poucos pormenores arquitetônicos. A estrada, as muralhas e as torres deste modelo são uma reconstrução artística.' },
  { id: 'barad-dur', padrao: 'TE:3018', vista: [5.8, 330, 65], raio: 0.85,
    fases: { 'SE:1000': 'construcao', 'SE:1600': 'integra', 'SE:3441': 'alicerces', 'TE:2951': 'integra', 'TE:3019': 'ruinas' },
    texto: 'A fortaleza escura cresce sobre os contrafortes das Ered Lithui. Restam os alicerces após a Última Aliança, e a destruição de 3019 T.E. atinge também a base.',
    ressalva: 'O Apêndice B dá a cronologia da torre. A altura, os contrafortes, as torres e os danos visíveis são interpretativos.' },
  { id: 'angband', padrao: 'PE:400', em: [-258, 275], vista: [34, 355, 81], raio: 0.9,
    texto: 'Os portões de ferro e o caminho fortificado ficam ao pé das três montanhas de escória de Thangorodrim.',
    ressalva: 'A relação com Thangorodrim é descrita. Esta entrada é assentada diante dos picos do relevo do atlas. A escala e as muralhas são interpretativas.' },
  { id: 'tirion', padrao: 'AA:#aa-silmarils', vista: [3.6, 265, 63], raio: 0.7,
    texto: 'Terraços brancos sobem por Túna até o Mindon Eldaliéva, com sua lâmpada de prata voltada para a Calacirya.',
    ressalva: 'A colina, os terraços, a torre e a lâmpada seguem O Silmarillion. A cidade usa a iluminação da era atual. Planta e volumes são interpretativos.' },
  { id: 'valmar', padrao: 'AA:#aa-silmarils', vista: [2.9, 100, 64], raio: 0.65,
    texto: 'Torres com sinos cercam as praças. O portão de oeste se volta para Ezellohar.',
    ressalva: 'Os sinos, o portão ocidental e a relação com o monte vêm de O Silmarillion. Planta, pórticos e torres são interpretativos.' },
  { id: 'khazad-dum', padrao: 'TE:3018', em: [1237, -610], vista: [2.16, 12, 47], raio: 0.3,
    fases: { 'PE:1': 'durin', 'SE:750': 'integra', 'TE:1981': 'abandonado', 'TE:2989': 'balin', 'TE:2994': 'ruinas-de-balin', 'TE:3018': 'lago', 'TE:3019': 'lago-ponte-partida' },
    pontos: [
      { nome: 'Entrada oeste', dx: -0.43, dy: -0.008, rumo: 74, inclinacao: 59 },
      { nome: 'Câmara de Mazarbul', dx: 0.086, dy: 0.278, rumo: 335, inclinacao: 28 },
      { nome: 'Ponte de Durin', dx: 0.53, dy: -0.05, rumo: 358, inclinacao: 54 },
    ],
    texto: 'O corte vai das Portas de Durin e da escadaria ocidental aos Grandes Portões no leste. O Vigésimo Primeiro Salão fica acima do Segundo Salão, de onde a ponte estreita cruza o abismo. Em Mazarbul, a luz entra por um poço oriental e incide sobre o túmulo de Balin. Em 3019 T.E., a ponte aparece desabada.',
    ressalva: 'A travessia e o túmulo seguem A Sociedade do Anel, Livro II, caps. 4 e 5. O corte comprime as distâncias, e a geologia, as proporções e o acabamento da cantaria são reconstruções artísticas.' },
  { id: 'erebor', padrao: 'TE:2941', em: [1816, -192], vista: [2.7, 350, 65], raio: 0.45,
    fases: { 'TE:1999': 'thrain', 'TE:2210': 'abandonado', 'TE:2590': 'integra', 'TE:2770': 'smaug', 'TE:2941': 'restaurada' },
    texto: 'A Porta Principal se abre acima do Rio Corrente. O corte distingue o salão ativo, o abandono e o tesouro acumulado na fase de Smaug.',
    ressalva: 'A porta, o rio e a ocupação de Smaug vêm de O Hobbit. Os salões, a data aproximada do primeiro abandono e a distribuição do tesouro são interpretações.' },
  { id: 'caras-galadhon', padrao: 'TE:3019', vista: [1.85, 330, 67], raio: 0.3,
    texto: 'Mallorns de casca prateada sustentam plataformas, escadas e caminhos suspensos. Um fosso e uma muralha verde protegem a entrada.',
    ressalva: 'Os mallorns, a muralha, o fosso e as plataformas seguem o Livro II. A data inicial, a planta e o início do abandono são aproximações.' },
  { id: 'saloes-thranduil', padrao: 'TE:2941', em: [1772, -228.55], vista: [1.7, 350, 65], raio: 0.15,
    texto: 'Uma ponte atravessa o Rio da Floresta até as portas de pedra. O corte revela o salão de pilares, as adegas e a saída fluvial dos barris.',
    ressalva: 'As portas, os pilares e a rota dos barris vêm de O Hobbit. A data, o corte e a planta são interpretações. A maquete fica na margem norte do rio, perto do marcador do atlas.' },
  { id: 'imladris', padrao: 'TE:3018', vista: [1.15, 24, 64],
    pontos: [
      { nome: 'Casa de Elrond', dx: 0, dy: 0.01, rumo: 14, inclinacao: 68, d: 0.42, alto: 0.06 },
      { nome: 'Pátio do Conselho', dx: 0.09, dy: -0.1, rumo: 335, inclinacao: 66, d: 0.3, alto: 0.05 },
      { nome: 'Alpendre leste', dx: 0.11, dy: 0.02, rumo: 290, inclinacao: 72, d: 0.3, alto: 0.05 },
      { nome: 'Cascatas', dx: 0.2, dy: 0.28, rumo: 22, inclinacao: 76, d: 0.42, alto: 0.1 },
      { nome: 'Ponte do Bruinen', dx: 0.055, dy: -0.26, rumo: 60, inclinacao: 70, d: 0.34, alto: 0.02 },
    ],
    texto: 'A Última Casa Amiga fica no fundo de um vale apertado, sobre um promontório cercado de penhascos e cascatas. Um caminho íngreme desce em curvas, entre pinheiros, faias e carvalhos, até a ponte de pedra sem parapeito. A casa se abre em alpendres e jardins acima do Bruinen.',
    ressalva: 'O vale escondido, a ponte estreita e os alpendres vêm de O Hobbit, cap. 3, e do Livro II, cap. 1. A planta da casa, as torres, o pátio do Conselho e o desenho dos penhascos e das cascatas são reconstruções artísticas.' },
  { id: 'vila-dos-hobbits', padrao: 'TE:3001', vista: [1.05, 8, 60],
    fases: { 'TE:1601': 'condado', 'TE:3020': 'mallorn' },
    pontos: [
      { nome: 'Bolsão', dx: 0.05, dy: 0.24, rumo: 4, inclinacao: 66 },
      { nome: 'O moinho', dx: 0.02, dy: -0.25, rumo: 25, inclinacao: 64 },
      { nome: 'Campo da Festa', dx: 0.27, dy: 0.12, rumo: 330, inclinacao: 58 },
    ],
    texto: 'A Colina domina a aldeia, com a porta verde e redonda de Bolsão voltada para o sul. Abaixo ficam a Rua do Bolsinho, as hortas, o moinho sobre o Água e o campo da festa de Bilbo. Em 3020 T.E., o mallorn de Sam floresce no lugar da árvore cortada.',
    ressalva: 'A Colina, o moinho, a porta verde, a Rua do Bolsinho e a Árvore da Festa seguem O Hobbit, cap. 1, e os Livros I e VI. A distribuição dos smials e das casas é interpretação, apoiada no desenho que Tolkien fez da Colina.' },
  { id: 'isengard', padrao: 'TE:3018', vista: [2.6, 338, 62], raio: 0.3,
    fases: { 'TE:1': 'jardim', 'TE:2953': 'saruman', 'TE:3019': 'inundada' },
    pontos: [
      { nome: 'Orthanc', dx: 0, dy: 0, rumo: 335, inclinacao: 68 },
      { nome: 'Portão sul', dx: 0, dy: -0.6, rumo: 352, inclinacao: 66 },
    ],
    texto: 'Um grande anel de pedra cerca a torre de Orthanc, com quatro pilares negros que se abrem em pontas. No tempo de Gondor há alamedas e um lago. Com Saruman, restam poços, forjas e correntes, até que os Ents derrubam o anel e soltam o Isen.',
    ressalva: 'O anel, o portão ao sul, os poços e a torre de quatro pilares seguem o Livro III, cap. 8. As medidas foram reduzidas para caber na maquete, e a distribuição das alamedas e oficinas é interpretação.' },
  { id: 'bri', padrao: 'TE:3018', vista: [1.5, 28, 60],
    pontos: [
      { nome: 'Pônei Empinado', dx: -0.02, dy: -0.02, rumo: 340, inclinacao: 64 },
      { nome: 'Portão oeste', dx: -0.38, dy: 0.04, rumo: 85, inclinacao: 68 },
    ],
    texto: 'Mais de cem casas de pedra se encostam na colina de Bri, dentro de um fosso e de uma sebe espessa. A Grande Estrada entra pelo portão oeste, passa diante da hospedaria O Pônei Empinado e sai pelo portão sul.',
    ressalva: 'O fosso, a sebe, os portões, as casas de pedra e a hospedaria de três andares, com duas alas para trás, seguem o Livro I, cap. 9. O traçado das ruas é interpretação.' },
  { id: 'esgaroth', padrao: 'TE:2940', vista: [1.25, 335, 60],
    fases: { 'TE:1980': 'ativo', 'TE:2941': 'queimada', 'TE:2944': 'ativo' },
    pontos: [
      { nome: 'Praça das águas', dx: 0, dy: -0.02, rumo: 350, inclinacao: 62 },
      { nome: 'Ponte para a margem', dx: -0.42, dy: -0.02, rumo: 60, inclinacao: 68 },
    ],
    texto: 'A Cidade do Lago se ergue sobre grandes estacas, ligada à margem por uma ponte de madeira. Em volta da praça das águas ficam o salão do Mestre, os cais e as casas. Em 2941 T.E., restam estacas queimadas na água.',
    ressalva: 'As estacas, a ponte, a praça das águas e o incêndio vêm de O Hobbit, caps. 10 e 14. A cidade foi reconstruída mais ao norte; o atlas a mantém no mesmo ponto. O casario é interpretação.' },
  { id: 'valle', padrao: 'TE:2760', vista: [1.7, 352, 62], raio: 0.3,
    texto: 'Valle ocupa o vale diante da Porta Principal de Erebor, com muralhas, mercado e torres de sinos. Smaug a deixa em ruínas em 2770 T.E., e Bard a reconstrói depois da Batalha dos Cinco Exércitos.',
    ressalva: 'O vale, os sinos, o mercado de brinquedos e a ruína seguem O Hobbit. A data de fundação é aproximada, e a planta e as fachadas são interpretações.' },
  { id: 'amon-sul', padrao: 'TE:3018', vista: [0.72, 30, 64], raio: 0.06,
    texto: 'No tempo de Arnor, uma torre alta guardava a principal palantír do Norte. Depois da queda, em 1409 T.E., resta no alto do Topo do Vento um anel de pedras partidas, onde Aragorn e os hobbits enfrentam os Nazgûl.',
    ressalva: 'A torre queimada e o anel de pedras tombadas seguem o Livro I, cap. 11, e o Apêndice A. A forma e a altura da torre são interpretações.' },
  { id: 'dol-guldur', padrao: 'TE:2850', vista: [1.9, 330, 63], raio: 0.4,
    texto: 'A fortaleza do Necromante cobre a colina calva de Amon Lanc, no sul da Floresta das Trevas. Em 3019 T.E., Galadriel derruba seus muros e abre os poços.',
    ressalva: 'A colina sem árvores, os poços e a destruição vêm do Apêndice B e de Contos Inacabados. Não há descrição da arquitetura: muros e torres são reconstrução artística.' },
  { id: 'argonath', padrao: 'TE:3019', em: [1582.52, -1087.5], vista: [1.12, 167, 77],
    pontos: [
      { nome: 'Anárion', dx: 0.151, dy: 0.04, rumo: 172, inclinacao: 84, d: 0.36, alto: 0.19 },
      { nome: 'Isildur', dx: -0.151, dy: -0.04, rumo: 158, inclinacao: 84, d: 0.36, alto: 0.19 },
    ],
    texto: 'Isildur e Anárion guardam a garganta do Anduin, talhados na rocha sobre grandes pedestais. Voltados para o Norte, cada um ergue a mão esquerda em sinal de advertência e segura um machado na direita. O tempo gastou os rostos, os elmos e as coroas.',
    ressalva: 'Os pilares, os gestos, os elmos e as coroas seguem o Livro II, cap. 9. O livro não dá a altura das estátuas nem diz qual rei fica em cada margem. Os trajes, a forma dos penhascos e a escala são interpretações.' },
  { id: 'dol-amroth', padrao: 'TE:3018', em: [1257.65, -1503.25], vista: [1.9, 28, 63], agua: true,
    texto: 'A cidade dos príncipes de Belfalas se ergue sobre um promontório diante da baía, com muralhas claras, a torre voltada para o mar e o porto dos navios-cisne.',
    ressalva: 'O castelo, o príncipe e o emblema do navio e do cisne vêm do Livro V e de Contos Inacabados. A planta, a altura do rochedo e o porto são interpretações.' },
  { id: 'alqualonde', padrao: 'AA:#aa-silmarils', vista: [2.5, 282, 64], agua: true,
    texto: 'O Porto dos Cisnes se abre para o leste, com um grande arco de pedra viva esculpido pelo mar. Os Teleri ergueram ali salões de pérola e ancoraram navios em forma de cisne, com bicos de ouro.',
    ressalva: 'O arco, as lâmpadas, as pérolas e os navios-cisne vêm de O Silmarillion, cap. 5. A posição ao norte da Calacirya é inferida, e a planta é interpretação.' },
  { id: 'vinyamar', padrao: 'PE:100', vista: [1.6, 302, 62], raio: 0.36,
    texto: 'Os salões de Turgon ocupam amplos terraços ao pé do Monte Taras, em Nevrast. Abandonados em 116 P.E., guardam as armas deixadas para Tuor.',
    ressalva: 'Os terraços, o salão, os muros claros e o emblema do cisne seguem Contos Inacabados. No texto a cidade olha para o mar; o atlas respeita a posição do mapa de referência, a cerca de 20 km da costa. A planta é interpretação.' },
  { id: 'morannon', padrao: 'TE:3018', vista: [3.3, 176, 68], raio: 0.35,
    fases: { 'TE:1': 'gondor', 'TE:1640': 'abandonado', 'TE:2951': 'ativo', 'TE:3019': 'destruido' },
    texto: 'As Torres dos Dentes vigiam a garganta de Cirith Gorgor. Gondor as constrói no início da Terceira Era. Com Sauron de volta, uma muralha de pedra com um único portão de ferro fecha a passagem, até ruir em 3019 T.E.',
    ressalva: 'As torres, a muralha entre os penhascos e o portão seguem o Livro IV, cap. 3. As datas da muralha e do abandono são aproximadas, e as proporções foram reduzidas.' },
  { id: 'himring', padrao: 'PE:400', vista: [1.9, 40, 63], raio: 0.4,
    texto: 'A grande fortaleza de Maedhros coroa uma colina larga e fria, de topo plano, voltada para as planícies do norte. Depois da Nirnaeth Arnoediad, fica abandonada.',
    ressalva: 'A colina de topo plano, sem árvores, e a cidadela seguem O Silmarillion, cap. 14. Muralhas, torres e ruínas são interpretações.' },
  { id: 'tol-sirion', padrao: 'PE:400', vista: [1.25, 325, 62],
    fases: { 'PE:50': 'ativo', 'PE:457': 'ruina' },
    texto: 'Finrod ergue Minas Tirith numa ilha verde do Sirion para guardar o passo. Sauron toma a torre em 457 P.E., e Lúthien a derruba anos depois.',
    ressalva: 'A ilha, a torre de vigia e a ocupação seguem O Silmarillion, caps. 13, 18 e 19. O atlas mostra uma só fase de ruína a partir da tomada por Sauron. A planta é interpretação.' },
  { id: 'pelargir', padrao: 'TE:1000', em: [1660.4, -1546.4], vista: [2.2, 340, 62],
    texto: 'O Pátio dos Navios Reais fica na margem norte do Anduin. Molhes, estaleiros e armazéns servem as frotas de Gondor, e as ruas sobem até uma praça com cúpula.',
    ressalva: 'O porto de 2350 S.E. e a frota de Gondor vêm dos Apêndices A e B. A posição junto à foz do Sirith segue o mapa; a planta e os edifícios são interpretações.' },
  { id: 'cinturao-melian', padrao: 'PE:400', vista: [330, 14, 48],
    texto: 'Uma faixa de névoa acompanha a borda do Cinturão até a partida de Melian.',
    ressalva: 'O Silmarillion descreve a barreira de encantamento. A névoa é uma representação artística, assentada no contorno do atlas.' },
];

export const NOVAS_VISITAS = destinos.map((d) => {
  const lugar = lugarPorId.get(d.id)!;
  const [x, y] = d.em ?? lugar.em;
  const [distancia, rumo, inclinacao] = d.vista;
  const vista: Vista = { x, y, d: distancia, rumo, inclinacao };
  const inicio = tempo.fronteira(d.inicio, -Infinity);
  return { ...d, lugar, vista, fase: (t: number) => t < inicio ? null : faseVisita(lugar, d.fases, t) };
});

/** Os sítios em 3D por região, na ordem do menu e do catálogo. */
export const GRUPOS_3D: { nome: string; ids: string[] }[] = [
  { nome: 'Aman', ids: ['avallone', 'tirion', 'valmar', 'alqualonde'] },
  { nome: 'Beleriand', ids: ['gondolin', 'tumladen', 'orfalch-echor', 'menegroth', 'cinturao-melian', 'nargothrond', 'tol-sirion', 'himring', 'vinyamar', 'angband'] },
  { nome: 'Númenor', ids: ['armenelos', 'meneltarma', 'noirinan', 'romenna', 'tol-uinen', 'andunie', 'eldalonde', 'nindamos', 'emerie', 'hyarastorni', 'grande-armada'] },
  { nome: 'Eriador e as Montanhas Nevoentas', ids: ['imladris', 'vila-dos-hobbits', 'bri', 'amon-sul', 'annuminas', 'fornost', 'mithlond', 'ost-in-edhil', 'khazad-dum', 'carn-dum'] },
  { nome: 'Rhovanion', ids: ['caras-galadhon', 'erebor', 'valle', 'esgaroth', 'saloes-thranduil', 'dol-guldur', 'argonath'] },
  { nome: 'Gondor e Rohan', ids: ['minas-tirith', 'osgiliath', 'rammas-echor', 'minas-ithil', 'pelargir', 'dol-amroth', 'edoras', 'abismo-de-helm', 'isengard'] },
  { nome: 'Mordor', ids: ['barad-dur', 'morannon'] },
];

const trecho = feicaoPorId.get('orfalch-echor')!.pts!;
export const PORTOES_ECHOR = ['Madeira', 'Pedra', 'Bronze', 'Ferro Torcido', 'Prata', 'Ouro', 'Aço'].map((nome, i) => {
  const a = trecho[i < 3 ? 2 : 1], b = trecho[i < 3 ? 1 : 0];
  const t = i < 3 ? (i + 1) / 4 : (i - 2) / 5;
  const em: Pt = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  return { nome, em, rumo: Math.atan2(b[0] - a[0], b[1] - a[1]) * 180 / Math.PI };
});

export const PONTOS_GONDOLIN = [
  { nome: 'Entrada da cidade', dx: 0, dy: -2.67, d: 2.1, nota: 'A escadaria e a entrada na muralha foram reconstruídas a partir de O Silmarillion, cap. 15 e 23.' },
  { nome: 'Praça da fonte', dx: 0, dy: -0.57, d: 3.2, nota: 'As fontes são mencionadas em O Silmarillion, cap. 15. A praça e a bacia são interpretações.' },
  { nome: 'Torre do Rei', dx: 0, dy: 0.58, d: 4.3, nota: 'A Torre do Rei aparece no relato da queda, em O Silmarillion, cap. 23.' },
];

function faseVisita(lugar: Lugar, fases: Destino3d['fases'], t: number): string | null {
  const [estado] = statusLugar(lugar, t);
  if (['futuro', 'ausente', 'removido', 'submerso'].includes(estado)) return null;
  const fase = faseAtual(lugar, t);
  return fases ? (fase ? fases[fase.de] ?? null : null) : estado;
}
