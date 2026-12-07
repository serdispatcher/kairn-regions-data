"""Declarative catalog of all 15 countries and 52 regions in kairn-regions-data."""

GEOFABRIK_BASE = "https://download.geofabrik.de"


def rect_tiles(lat_range, lon_range):
    return [(la, lo) for la in lat_range for lo in lon_range]


def format_hgt_name(la, lo, with_gz=False):
    ns = "N" if la >= 0 else "S"
    ew = "E" if lo >= 0 else "W"
    base = f"{ns}{abs(la):02d}{ew}{abs(lo):03d}.hgt"
    return f"{base}.gz" if with_gz else base


def parse_hgt_coords(tile_names):
    coords = []
    for name in tile_names:
        stem = name[:-4] if name.endswith(".hgt") else name
        ns = 1 if stem[0] == "N" else -1
        la = ns * int(stem[1:3])
        ew = 1 if stem[3] == "E" else -1
        lo = ew * int(stem[4:7])
        coords.append((la, lo))
    return coords


COUNTRIES = [
    "turkey",
    "georgia",
    "russia_south",
    "russia_west",
    "russia_east",
    "armenia",
    "kyrgyzstan",
    "greece",
    "alps",
    "kazakhstan",
    "nepal",
    "balkans",
    "norway",
    "azerbaijan",
    "central_asia",
    "tatras",
    "austria",
    "spain",
    "scotland",
    "iceland",
    "morocco",
    "romania",
    "usa",
]

TURKEY_PBF = f"{GEOFABRIK_BASE}/europe/turkey-latest.osm.pbf"
GEORGIA_PBF = f"{GEOFABRIK_BASE}/europe/georgia-latest.osm.pbf"
ARMENIA_PBF = f"{GEOFABRIK_BASE}/asia/armenia-latest.osm.pbf"
KYRGYZSTAN_PBF = f"{GEOFABRIK_BASE}/asia/kyrgyzstan-latest.osm.pbf"
GREECE_PBF = f"{GEOFABRIK_BASE}/europe/greece-latest.osm.pbf"
CYPRUS_PBF = f"{GEOFABRIK_BASE}/europe/cyprus-latest.osm.pbf"
FR_RHONE_ALPES_PBF = f"{GEOFABRIK_BASE}/europe/france/rhone-alpes-latest.osm.pbf"
SWITZERLAND_PBF = f"{GEOFABRIK_BASE}/europe/switzerland-latest.osm.pbf"
ITALY_NORD_EST_PBF = f"{GEOFABRIK_BASE}/europe/italy/nord-est-latest.osm.pbf"
KAZAKHSTAN_PBF = f"{GEOFABRIK_BASE}/asia/kazakhstan-latest.osm.pbf"
NEPAL_PBF = f"{GEOFABRIK_BASE}/asia/nepal-latest.osm.pbf"
MONTENEGRO_PBF = f"{GEOFABRIK_BASE}/europe/montenegro-latest.osm.pbf"
BULGARIA_PBF = f"{GEOFABRIK_BASE}/europe/bulgaria-latest.osm.pbf"
NORWAY_PBF = f"{GEOFABRIK_BASE}/europe/norway-latest.osm.pbf"
AZERBAIJAN_PBF = f"{GEOFABRIK_BASE}/asia/azerbaijan-latest.osm.pbf"
TAJIKISTAN_PBF = f"{GEOFABRIK_BASE}/asia/tajikistan-latest.osm.pbf"
UZBEKISTAN_PBF = f"{GEOFABRIK_BASE}/asia/uzbekistan-latest.osm.pbf"
SLOVAKIA_PBF = f"{GEOFABRIK_BASE}/europe/slovakia-latest.osm.pbf"
PL_MALOPOLSKIE_PBF = f"{GEOFABRIK_BASE}/europe/poland/malopolskie-latest.osm.pbf"
AUSTRIA_PBF = f"{GEOFABRIK_BASE}/europe/austria-latest.osm.pbf"
SPAIN_PBF = f"{GEOFABRIK_BASE}/europe/spain-latest.osm.pbf"
ANDORRA_PBF = f"{GEOFABRIK_BASE}/europe/andorra-latest.osm.pbf"
SCOTLAND_PBF = f"{GEOFABRIK_BASE}/europe/united-kingdom/scotland-latest.osm.pbf"
ICELAND_PBF = f"{GEOFABRIK_BASE}/europe/iceland-latest.osm.pbf"
MOROCCO_PBF = f"{GEOFABRIK_BASE}/africa/morocco-latest.osm.pbf"
ROMANIA_PBF = f"{GEOFABRIK_BASE}/europe/romania-latest.osm.pbf"
US_CALIFORNIA_PBF = f"{GEOFABRIK_BASE}/north-america/us/california-latest.osm.pbf"
US_COLORADO_PBF = f"{GEOFABRIK_BASE}/north-america/us/colorado-latest.osm.pbf"


def ru_pbf(fd):
    return f"{GEOFABRIK_BASE}/russia/{fd}-latest.osm.pbf"


REGIONS = [
    # --- Turkey (10) ---
    {
        "id": "antalya_taurus",
        "country": "turkey",
        "name_en": "Antalya & Western Taurus",
        "name_ru": "Анталья и Западный Тавр",
        "name_tr": "Antalya ve Batı Toroslar",
        "tiles": rect_tiles(range(36, 38), range(30, 32)),
        "horizon_tiles": [(36, 29), (36, 32), (37, 29), (37, 32), (38, 29), (38, 30), (38, 31), (38, 32)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "lycia_mugla",
        "country": "turkey",
        "name_en": "Lycia, Fethiye & Muğla",
        "name_ru": "Ликия, Фетхие и Мугла",
        "name_tr": "Likya, Fethiye ve Muğla",
        "tiles": rect_tiles(range(36, 38), range(27, 30)),
        "horizon_tiles": [(35, 27), (35, 28), (36, 26), (36, 30), (37, 26), (37, 30), (38, 26), (38, 27), (38, 28), (38, 29), (38, 30)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "aegean_izmir",
        "country": "turkey",
        "name_en": "Aegean Coast & İzmir",
        "name_ru": "Эгейское побережье и Измир",
        "name_tr": "Ege Kıyıları ve İzmir",
        "tiles": rect_tiles(range(38, 40), range(26, 30)),
        "horizon_tiles": [(37, 26), (37, 27), (37, 28), (37, 29), (37, 30), (38, 30), (39, 30), (40, 25), (40, 26), (40, 27), (40, 28), (40, 29), (40, 30)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "marmara_uludag",
        "country": "turkey",
        "name_en": "Istanbul, Marmara & Uludağ",
        "name_ru": "Стамбул, Мраморное море и Улудаг",
        "name_tr": "İstanbul, Marmara ve Uludağ",
        "tiles": rect_tiles(range(40, 42), range(25, 31)),
        "horizon_tiles": [(39, 26), (39, 27), (39, 28), (39, 29), (39, 30), (39, 31), (40, 31), (41, 31), (42, 26), (42, 27), (42, 28)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "phrygia_ankara",
        "country": "turkey",
        "name_en": "Ankara, Phrygia & Eskişehir",
        "name_ru": "Анкара, Фригия и Эскишехир",
        "name_tr": "Ankara, Frigya ve Eskişehir",
        "tiles": rect_tiles(range(38, 40), range(30, 32)),
        "horizon_tiles": [(37, 29), (37, 30), (37, 31), (37, 32), (38, 29), (38, 32), (39, 29), (39, 32), (40, 29), (40, 30), (40, 31), (40, 32)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "cilicia_central_taurus",
        "country": "turkey",
        "name_en": "Konya, Cilician Taurus & Mersin",
        "name_ru": "Конья, Киликийский Тавр и Мерсин",
        "name_tr": "Konya, Kilikya Torosları ve Mersin",
        "tiles": rect_tiles(range(36, 40), range(32, 34)),
        "horizon_tiles": [(35, 34), (36, 31), (36, 34), (37, 31), (37, 34), (38, 31), (38, 34), (39, 31), (39, 34), (40, 31), (40, 32), (40, 33), (40, 34)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "cappadocia_aladaglar",
        "country": "turkey",
        "name_en": "Cappadocia, Erciyes & Aladağlar",
        "name_ru": "Каппадокия, Эрджиес и Аладаглар",
        "name_tr": "Kapadokya, Erciyes ve Aladağlar",
        "tiles": rect_tiles(range(35, 40), range(34, 37)),
        "horizon_tiles": [(36, 33), (36, 37), (37, 33), (37, 37), (38, 33), (38, 37), (39, 33), (39, 37), (40, 33), (40, 34), (40, 35), (40, 36), (40, 37)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "western_black_sea",
        "country": "turkey",
        "name_en": "Western Black Sea & Ilgaz",
        "name_ru": "Западное Причерноморье и Илгаз",
        "name_tr": "Batı Karadeniz ve Ilgaz",
        "tiles": rect_tiles(range(40, 42), range(31, 37)),
        "horizon_tiles": [(39, 30), (39, 31), (39, 32), (39, 33), (39, 34), (39, 35), (39, 36), (39, 37), (40, 30), (40, 37), (41, 30), (41, 37)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "kackar_black_sea",
        "country": "turkey",
        "name_en": "Kaçkar, Pontic Alps & Kars",
        "name_ru": "Качкар, Понтийские горы и Карс",
        "name_tr": "Kaçkar, Pontus Alpleri ve Kars",
        "tiles": rect_tiles(range(40, 42), range(37, 45)),
        "horizon_tiles": [(39, 36), (39, 37), (39, 38), (39, 39), (39, 40), (39, 41), (39, 42), (39, 43), (39, 44), (40, 36), (40, 45), (41, 36), (41, 45)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    {
        "id": "eastern_anatolia_ararat",
        "country": "turkey",
        "name_en": "Eastern Anatolia, Van, Ararat & Cilo",
        "name_ru": "Восточная Анатолия, Ван, Арарат и Джило",
        "name_tr": "Doğu Anadolu, Van, Ağrı Dağı ve Cilo",
        "tiles": rect_tiles(range(36, 40), range(37, 45)),
        "horizon_tiles": [(35, 36), (35, 43), (35, 44), (36, 36), (37, 36), (38, 36), (39, 36), (39, 45), (40, 36), (40, 37), (40, 38), (40, 39), (40, 40), (40, 41), (40, 42), (40, 43), (40, 44), (40, 45)],
        "pbf_urls": [TURKEY_PBF],
        "geonames": ["TR"],
    },
    # --- Georgia & Caucasus (3) ---
    {
        "id": "svaneti_racha_abkhazia",
        "country": "georgia",
        "name_ru": "Сванетия, Рача и Западный Кавказ",
        "name_en": "Svaneti, Racha & Western Caucasus",
        "name_tr": "Svaneti, Raça ve Batı Kafkasya",
        "tiles": rect_tiles(range(42, 44), range(40, 44)),
        "horizon_tiles": [(41, 40), (41, 41), (41, 42), (41, 43), (42, 39), (42, 44), (43, 39), (43, 44), (44, 40), (44, 41), (44, 42), (44, 43)],
        "pbf_urls": [GEORGIA_PBF],
        "geonames": ["GE"],
    },
    {
        "id": "adjara_batumi_borjomi",
        "country": "georgia",
        "name_ru": "Аджария, Батуми и Боржоми",
        "name_en": "Adjara, Batumi & Borjomi",
        "name_tr": "Acara, Batum ve Borjomi",
        "tiles": rect_tiles(range(41, 42), range(41, 44)),
        "horizon_tiles": [(40, 41), (40, 42), (40, 43), (41, 40), (41, 44), (42, 40), (42, 41), (42, 42), (42, 43), (42, 44)],
        "pbf_urls": [GEORGIA_PBF],
        "geonames": ["GE"],
    },
    {
        "id": "kazbegi_tbilisi_kakheti",
        "country": "georgia",
        "name_ru": "Казбеги, Тбилиси и Кахетия",
        "name_en": "Kazbegi, Tbilisi & Kakheti",
        "name_tr": "Kazbegi, Tiflis ve Kaheti",
        "tiles": rect_tiles(range(41, 43), range(44, 47)),
        "horizon_tiles": [(40, 44), (40, 45), (40, 46), (41, 43), (41, 47), (42, 43), (42, 47), (43, 43), (43, 44), (43, 45), (43, 46)],
        "pbf_urls": [GEORGIA_PBF],
        "geonames": ["GE"],
    },
    # --- Russia (16) ---
    {
        "id": "ru_sochi_western_caucasus",
        "country": "russia_south",
        "name_ru": "Сочи, Красная Поляна и Западный Кавказ",
        "name_en": "Sochi, Krasnaya Polyana & Western Caucasus",
        "name_tr": "Soçi, Krasnaya Polyana ve Batı Kafkasya",
        "tiles": rect_tiles(range(43, 45), range(38, 41)),
        "horizon_tiles": [(42, 39), (42, 40), (42, 41), (43, 37), (43, 41), (44, 37), (44, 41), (45, 38), (45, 39), (45, 40)],
        "pbf_urls": [ru_pbf("south-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_elbrus_central_caucasus",
        "country": "russia_south",
        "name_ru": "Приэльбрусье, Домбай и Центральный Кавказ",
        "name_en": "Elbrus, Dombay & Central Caucasus",
        "name_tr": "Elbruz, Dombay ve Orta Kafkasya",
        "tiles": rect_tiles(range(43, 45), range(41, 45)),
        "horizon_tiles": [(42, 41), (42, 42), (42, 43), (42, 44), (43, 40), (43, 45), (44, 40), (44, 45), (45, 41), (45, 42), (45, 43), (45, 44)],
        "pbf_urls": [ru_pbf("north-caucasus-fed-district"), ru_pbf("south-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_dagestan_eastern_caucasus",
        "country": "russia_south",
        "name_ru": "Дагестан, Чечня и Восточный Кавказ",
        "name_en": "Dagestan, Chechnya & Eastern Caucasus",
        "name_tr": "Dağıstan, Çeçenistan ve Doğu Kafkasya",
        "tiles": rect_tiles(range(41, 44), range(45, 49)),
        "horizon_tiles": [(40, 46), (40, 47), (40, 48), (41, 44), (42, 44), (43, 44), (44, 45), (44, 46), (44, 47), (44, 48)],
        "pbf_urls": [ru_pbf("north-caucasus-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_crimea",
        "country": "russia_south",
        "name_ru": "Крым и Крымские горы",
        "name_en": "Crimea & Crimean Mountains",
        "name_tr": "Kırım ve Kırım Dağları",
        "tiles": rect_tiles(range(44, 46), range(32, 37)),
        "horizon_tiles": [(43, 33), (43, 34), (43, 35), (44, 37), (45, 37), (46, 33), (46, 34), (46, 35), (46, 36)],
        "pbf_urls": [ru_pbf("crimean-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_khibiny_kola",
        "country": "russia_west",
        "name_ru": "Хибины, Ловозёры и Кольский п-ов",
        "name_en": "Khibiny, Lovozero & Kola Peninsula",
        "name_tr": "Hibini, Lovozero ve Kola Yarımadası",
        "tiles": rect_tiles(range(67, 70), range(31, 37)),
        "horizon_tiles": [(66, 32), (66, 33), (66, 34), (66, 35), (67, 30), (68, 30), (69, 30), (67, 37), (68, 37), (69, 37)],
        "pbf_urls": [ru_pbf("northwestern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_karelia_ladoga",
        "country": "russia_west",
        "name_ru": "Карелия, Ладога и Валаам",
        "name_en": "Karelia, Lake Ladoga & Valaam",
        "name_tr": "Karelya, Ladoga Gölü ve Valaam",
        "tiles": rect_tiles(range(60, 64), range(30, 36)),
        "horizon_tiles": [(59, 30), (59, 31), (59, 32), (59, 33), (59, 34), (60, 29), (61, 29), (62, 29), (63, 29), (60, 36), (61, 36), (62, 36), (63, 36), (64, 30), (64, 31), (64, 32), (64, 33), (64, 34), (64, 35)],
        "pbf_urls": [ru_pbf("northwestern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_spb_leningrad",
        "country": "russia_west",
        "name_ru": "Санкт-Петербург и Ленобласть",
        "name_en": "Saint Petersburg & Leningrad Region",
        "name_tr": "Sankt-Peterburg ve Leningrad Bölgesi",
        "tiles": rect_tiles(range(58, 61), range(28, 32)),
        "horizon_tiles": [(57, 28), (57, 29), (57, 30), (57, 31), (58, 27), (59, 27), (60, 27), (58, 32), (59, 32), (60, 32), (61, 28), (61, 29), (61, 30), (61, 31)],
        "pbf_urls": [ru_pbf("northwestern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_moscow_central",
        "country": "russia_west",
        "name_ru": "Москва, Подмосковье и Золотое кольцо",
        "name_en": "Moscow & Golden Ring",
        "name_tr": "Moskova ve Altın Halka",
        "tiles": rect_tiles(range(54, 58), range(35, 41)),
        "horizon_tiles": [(53, 36), (53, 37), (53, 38), (53, 39), (54, 34), (55, 34), (56, 34), (57, 34), (54, 41), (55, 41), (56, 41), (57, 41), (58, 35), (58, 36), (58, 37), (58, 38), (58, 39), (58, 40)],
        "pbf_urls": [ru_pbf("central-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_southern_ural",
        "country": "russia_west",
        "name_ru": "Южный Урал, Таганай и Иремель",
        "name_en": "Southern Urals, Taganay & Iremel",
        "name_tr": "Güney Ural, Taganay ve İremel",
        "tiles": rect_tiles(range(53, 56), range(57, 61)),
        "horizon_tiles": [(52, 57), (52, 58), (52, 59), (52, 60), (53, 56), (54, 56), (55, 56), (53, 61), (54, 61), (55, 61), (56, 57), (56, 58), (56, 59), (56, 60)],
        "pbf_urls": [ru_pbf("volga-fed-district"), ru_pbf("ural-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_polar_northern_ural",
        "country": "russia_west",
        "name_ru": "Приполярный и Полярный Урал",
        "name_en": "Subpolar & Polar Urals",
        "name_tr": "Kutup Altı ve Kutup Uralları",
        "tiles": rect_tiles(range(63, 67), range(58, 64)),
        "horizon_tiles": [(62, 58), (62, 59), (62, 60), (62, 61), (62, 62), (63, 57), (64, 57), (65, 57), (66, 57), (63, 64), (64, 64), (65, 64), (66, 64), (67, 59), (67, 60), (67, 61), (67, 62), (67, 63), (67, 64)],
        "pbf_urls": [ru_pbf("northwestern-fed-district"), ru_pbf("ural-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_altai_belukha",
        "country": "russia_east",
        "name_ru": "Алтай, Белуха и Телецкое озеро",
        "name_en": "Altai, Mount Belukha & Teletskoye",
        "name_tr": "Altay, Beluha Dağı ve Teletskoye",
        "tiles": rect_tiles(range(49, 52), range(84, 90)),
        "horizon_tiles": [(48, 85), (48, 86), (48, 87), (48, 88), (49, 83), (50, 83), (51, 83), (49, 90), (50, 90), (51, 90), (52, 84), (52, 85), (52, 86), (52, 87), (52, 88), (52, 89)],
        "pbf_urls": [ru_pbf("siberian-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_sayans_ergaki",
        "country": "russia_east",
        "name_ru": "Западные Саяны и Ергаки",
        "name_en": "Western Sayan & Ergaki",
        "name_tr": "Batı Sayan ve Ergaki",
        "tiles": rect_tiles(range(52, 54), range(91, 96)),
        "horizon_tiles": [(51, 91), (51, 92), (51, 93), (51, 94), (51, 95), (52, 90), (53, 90), (52, 96), (53, 96), (54, 91), (54, 92), (54, 93), (54, 94), (54, 95)],
        "pbf_urls": [ru_pbf("siberian-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_baikal_khamar_daban",
        "country": "russia_east",
        "name_ru": "Байкал, Хамар-Дабан и Ольхон",
        "name_en": "Lake Baikal, Khamar-Daban & Olkhon",
        "name_tr": "Baykal Gölü, Hamar-Daban ve Olhon",
        "tiles": rect_tiles(range(51, 55), range(102, 110)),
        "horizon_tiles": [(50, 103), (50, 104), (50, 105), (50, 106), (50, 107), (50, 108), (51, 101), (52, 101), (53, 101), (54, 101), (51, 110), (52, 110), (53, 110), (54, 110), (55, 103), (55, 104), (55, 105), (55, 106), (55, 107), (55, 108), (55, 109)],
        "pbf_urls": [ru_pbf("siberian-fed-district"), ru_pbf("far-eastern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_kamchatka",
        "country": "russia_east",
        "name_ru": "Камчатка и вулканы",
        "name_en": "Kamchatka & Volcanoes",
        "name_tr": "Kamçatka ve Yanardağlar",
        "tiles": rect_tiles(range(52, 57), range(157, 163)),
        "horizon_tiles": [(51, 157), (51, 158), (51, 159), (51, 160), (52, 156), (53, 156), (54, 156), (55, 156), (56, 156), (52, 163), (53, 163), (54, 163), (55, 163), (56, 163), (57, 158), (57, 159), (57, 160), (57, 161), (57, 162)],
        "pbf_urls": [ru_pbf("far-eastern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_primorye",
        "country": "russia_east",
        "name_ru": "Приморье и Сихотэ-Алинь",
        "name_en": "Primorye & Sikhote-Alin",
        "name_tr": "Primorye ve Sihote-Alin",
        "tiles": rect_tiles(range(42, 45), range(131, 136)),
        "horizon_tiles": [(41, 131), (41, 132), (41, 133), (42, 130), (43, 130), (44, 130), (42, 136), (43, 136), (44, 136), (45, 131), (45, 132), (45, 133), (45, 134), (45, 135)],
        "pbf_urls": [ru_pbf("far-eastern-fed-district")],
        "geonames": ["RU"],
    },
    {
        "id": "ru_sakhalin",
        "country": "russia_east",
        "name_ru": "Сахалин и южные Курилы",
        "name_en": "Sakhalin",
        "name_tr": "Sahalin",
        "tiles": rect_tiles(range(46, 49), range(141, 144)),
        "horizon_tiles": [(45, 141), (45, 142), (45, 143), (46, 140), (47, 140), (48, 140), (46, 144), (47, 144), (48, 144), (49, 141), (49, 142), (49, 143)],
        "pbf_urls": [ru_pbf("far-eastern-fed-district")],
        "geonames": ["RU"],
    },
    # --- Armenia (2) ---
    {
        "id": "am_yerevan_aragats_sevan",
        "country": "armenia",
        "name_ru": "Ереван, Арагац и озеро Севан",
        "name_en": "Yerevan, Mount Aragats & Lake Sevan",
        "name_tr": "Erivan, Alagöz ve Sevan Gölü",
        "tiles": rect_tiles(range(40, 42), range(43, 46)),
        "horizon_tiles": [(39, 43), (39, 44), (39, 45), (40, 42), (40, 46), (41, 42), (41, 46), (42, 43), (42, 44), (42, 45)],
        "pbf_urls": [ARMENIA_PBF],
        "geonames": ["AM"],
    },
    {
        "id": "am_syunik_zangezur",
        "country": "armenia",
        "name_ru": "Сюник, Татев и Зангезур",
        "name_en": "Syunik, Tatev & Zangezur",
        "name_tr": "Sünik, Tatev ve Zengezur",
        "tiles": rect_tiles(range(38, 40), range(45, 47)),
        "horizon_tiles": [(37, 45), (37, 46), (38, 44), (38, 47), (39, 44), (39, 47), (40, 45), (40, 46)],
        "pbf_urls": [ARMENIA_PBF],
        "geonames": ["AM"],
    },
    # --- Kyrgyzstan (2) ---
    {
        "id": "kg_issyk_kul_tian_shan",
        "country": "kyrgyzstan",
        "name_ru": "Иссык-Куль, Терскей и Хан-Тенгри",
        "name_en": "Issyk-Kul, Terskey & Khan Tengri",
        "name_tr": "Issık Göl, Terskey ve Han Tengri",
        "tiles": rect_tiles(range(41, 43), range(76, 81)),
        "horizon_tiles": [(40, 76), (40, 77), (40, 78), (40, 79), (40, 80), (41, 75), (41, 81), (42, 75), (42, 81), (43, 76), (43, 77), (43, 78), (43, 79), (43, 80)],
        "pbf_urls": [KYRGYZSTAN_PBF],
        "geonames": ["KG"],
    },
    {
        "id": "kg_bishkek_ala_archa_pamir_alai",
        "country": "kyrgyzstan",
        "name_ru": "Ала-Арча, Суусамыр и Памиро-Алай",
        "name_en": "Ala-Archa, Suusamyr & Pamir-Alay",
        "name_tr": "Ala-Arça, Suusamır ve Pamir-Alay",
        "tiles": rect_tiles(range(39, 43), range(71, 76)),
        "horizon_tiles": [(38, 71), (38, 72), (38, 73), (38, 74), (39, 70), (40, 70), (41, 70), (42, 70), (39, 76), (40, 76), (41, 76), (42, 76), (43, 71), (43, 72), (43, 73), (43, 74), (43, 75)],
        "pbf_urls": [KYRGYZSTAN_PBF],
        "geonames": ["KG"],
    },
    # --- Greece & Cyprus (3) ---
    {
        "id": "gr_olympus_pindus",
        "country": "greece",
        "name_ru": "Олимп, Метеоры и горы Пиндос",
        "name_en": "Mount Olympus, Meteora & Pindus",
        "name_tr": "Olimpos, Meteora ve Pindus Dağları",
        "tiles": rect_tiles(range(39, 41), range(20, 24)),
        "horizon_tiles": [(38, 20), (38, 21), (38, 22), (38, 23), (39, 19), (40, 19), (39, 24), (40, 24), (41, 20), (41, 21), (41, 22), (41, 23)],
        "pbf_urls": [GREECE_PBF],
        "geonames": ["GR"],
    },
    {
        "id": "gr_crete",
        "country": "greece",
        "name_ru": "Крит — Лефка-Ори и Самария",
        "name_en": "Crete — Lefka Ori & Samaria",
        "name_tr": "Girit — Lefka Ori ve Samaria",
        "tiles": rect_tiles(range(34, 36), range(23, 27)),
        "horizon_tiles": [(34, 22), (35, 22), (34, 27), (35, 27), (36, 23), (36, 24), (36, 25), (36, 26)],
        "pbf_urls": [GREECE_PBF],
        "geonames": ["GR"],
    },
    {
        "id": "cy_cyprus_troodos",
        "country": "greece",
        "name_ru": "Кипр — Троодос и Акамас",
        "name_en": "Cyprus — Troodos & Akamas",
        "name_tr": "Kıbrıs — Trodos ve Akamas",
        "tiles": rect_tiles(range(34, 36), range(32, 35)),
        "horizon_tiles": [(34, 31), (35, 31), (34, 35), (35, 35), (36, 32), (36, 33), (36, 34)],
        "pbf_urls": [CYPRUS_PBF],
        "geonames": ["CY"],
    },
    # --- European Alps (3) ---
    {
        "id": "alps_mont_blanc_chamonix",
        "country": "alps",
        "name_ru": "Монблан, Шамони и Церматт",
        "name_en": "Mont Blanc, Chamonix & Zermatt",
        "name_tr": "Mont Blanc, Chamonix ve Zermatt",
        "tiles": rect_tiles(range(45, 47), range(6, 9)),
        "horizon_tiles": [(44, 6), (44, 7), (44, 8), (45, 5), (46, 5), (45, 9), (46, 9), (47, 6), (47, 7), (47, 8)],
        "pbf_urls": [FR_RHONE_ALPES_PBF, SWITZERLAND_PBF],
        "geonames": ["FR", "CH", "IT"],
    },
    {
        "id": "alps_bernese_oberland",
        "country": "alps",
        "name_ru": "Бернские Альпы — Юнгфрау и Эйгер",
        "name_en": "Bernese Alps — Jungfrau & Eiger",
        "name_tr": "Bern Alpleri — Jungfrau ve Eiger",
        "tiles": rect_tiles(range(46, 47), range(7, 9)),
        "horizon_tiles": [(45, 7), (45, 8), (45, 9), (46, 6), (46, 9), (47, 6), (47, 7), (47, 8), (47, 9)],
        "pbf_urls": [SWITZERLAND_PBF],
        "geonames": ["CH"],
    },
    {
        "id": "alps_dolomites",
        "country": "alps",
        "name_ru": "Доломитовые Альпы",
        "name_en": "Dolomites",
        "name_tr": "Dolomitler",
        "tiles": rect_tiles(range(46, 47), range(11, 13)),
        "horizon_tiles": [(45, 11), (45, 12), (46, 10), (46, 13), (47, 10), (47, 11), (47, 12), (47, 13)],
        "pbf_urls": [ITALY_NORD_EST_PBF],
        "geonames": ["IT", "AT"],
    },
    # --- Kazakhstan (2) ---
    {
        "id": "kz_almaty_ile_alatau",
        "country": "kazakhstan",
        "name_ru": "Алматы, Заилийский Алатау и Чарын",
        "name_en": "Almaty, Ile-Alatau & Charyn",
        "name_tr": "Almatı, İle-Alatau ve Çarın",
        "tiles": rect_tiles(range(42, 44), range(76, 80)),
        "horizon_tiles": [(41, 76), (41, 77), (41, 78), (41, 79), (42, 75), (43, 75), (42, 80), (43, 80), (44, 76), (44, 77), (44, 78), (44, 79)],
        "pbf_urls": [KAZAKHSTAN_PBF],
        "geonames": ["KZ"],
    },
    {
        "id": "kz_east_altai_kaltai",
        "country": "kazakhstan",
        "name_ru": "Восточный Казахстан и Катон-Карагай",
        "name_en": "East Kazakhstan & Katon-Karagay",
        "name_tr": "Doğu Kazakistan ve Katon-Karagay",
        "tiles": rect_tiles(range(48, 50), range(83, 87)),
        "horizon_tiles": [(47, 83), (47, 84), (47, 85), (47, 86), (48, 82), (49, 82), (48, 87), (49, 87), (50, 83), (50, 84), (50, 85), (50, 86)],
        "pbf_urls": [KAZAKHSTAN_PBF],
        "geonames": ["KZ"],
    },
    # --- Nepal / Himalayas (2) ---
    {
        "id": "np_everest_khumbu",
        "country": "nepal",
        "name_ru": "Эверест, Кхумбу и Макалу",
        "name_en": "Everest, Khumbu & Makalu",
        "name_tr": "Everest, Khumbu ve Makalu",
        "tiles": rect_tiles(range(27, 29), range(86, 88)),
        "horizon_tiles": [(26, 86), (26, 87), (27, 85), (28, 85), (27, 88), (28, 88), (29, 86), (29, 87)],
        "pbf_urls": [NEPAL_PBF],
        "geonames": ["NP"],
    },
    {
        "id": "np_annapurna_pokhara",
        "country": "nepal",
        "name_ru": "Аннапурна, Мустанг и Покхара",
        "name_en": "Annapurna, Mustang & Pokhara",
        "name_tr": "Annapurna, Mustang ve Pokhara",
        "tiles": rect_tiles(range(28, 30), range(83, 85)),
        "horizon_tiles": [(27, 83), (27, 84), (28, 82), (29, 82), (28, 85), (29, 85), (30, 83), (30, 84)],
        "pbf_urls": [NEPAL_PBF],
        "geonames": ["NP"],
    },
    # --- Balkans (2) ---
    {
        "id": "me_montenegro_durmitor",
        "country": "balkans",
        "name_ru": "Черногория — Дурмитор и Котор",
        "name_en": "Montenegro — Durmitor & Kotor",
        "name_tr": "Karadağ — Durmitor ve Kotor",
        "tiles": rect_tiles(range(42, 44), range(18, 20)),
        "horizon_tiles": [(41, 18), (41, 19), (42, 17), (43, 17), (42, 20), (43, 20), (44, 18), (44, 19)],
        "pbf_urls": [MONTENEGRO_PBF],
        "geonames": ["ME"],
    },
    {
        "id": "bg_bulgaria_rila_pirin",
        "country": "balkans",
        "name_ru": "Болгария — Рила, Пирин и Витоша",
        "name_en": "Bulgaria — Rila, Pirin & Vitosha",
        "name_tr": "Bulgaristan — Rila, Pirin ve Vitoşa",
        "tiles": rect_tiles(range(41, 43), range(23, 25)),
        "horizon_tiles": [(40, 23), (40, 24), (41, 22), (42, 22), (41, 25), (42, 25), (43, 23), (43, 24)],
        "pbf_urls": [BULGARIA_PBF],
        "geonames": ["BG"],
    },
    # --- Norway (2) ---
    {
        "id": "no_western_fjords_jotunheimen",
        "country": "norway",
        "name_ru": "Фьорды, Ютунхеймен и Язык Тролля",
        "name_en": "Western Fjords, Jotunheimen & Trolltunga",
        "name_tr": "Batı Fiyortları, Jotunheimen ve Trolltunga",
        "tiles": rect_tiles(range(60, 62), range(5, 9)),
        "horizon_tiles": [(59, 5), (59, 6), (59, 7), (59, 8), (60, 4), (61, 4), (60, 9), (61, 9), (62, 5), (62, 6), (62, 7), (62, 8)],
        "pbf_urls": [NORWAY_PBF],
        "geonames": ["NO"],
    },
    {
        "id": "no_lofoten",
        "country": "norway",
        "name_ru": "Лофотенские острова и Сенья",
        "name_en": "Lofoten Islands & Senja",
        "name_tr": "Lofoten Adaları ve Senja",
        "tiles": rect_tiles(range(67, 70), range(13, 18)),
        "horizon_tiles": [(66, 13), (66, 14), (66, 15), (67, 12), (68, 12), (67, 18), (68, 18), (69, 18), (70, 15), (70, 16), (70, 17)],
        "pbf_urls": [NORWAY_PBF],
        "geonames": ["NO"],
    },
    # --- Azerbaijan (1) ---
    {
        "id": "az_baku_caucasus_shahdag",
        "country": "azerbaijan",
        "name_ru": "Баку, Шахдаг и Большой Кавказ",
        "name_en": "Baku, Shahdag & Greater Caucasus",
        "name_tr": "Bakü, Şahdağ ve Büyük Kafkasya",
        "tiles": rect_tiles(range(40, 42), range(47, 51)),
        "horizon_tiles": [(39, 47), (39, 48), (39, 49), (40, 46), (41, 46), (42, 47), (42, 48), (42, 49)],
        "pbf_urls": [AZERBAIJAN_PBF],
        "geonames": ["AZ"],
    },
    # --- Central Asia (2) ---
    {
        "id": "tj_fann_mountains_samarkand",
        "country": "central_asia",
        "name_ru": "Фанские горы, Искандеркуль и Самарканд",
        "name_en": "Fann Mountains, Iskanderkul & Samarkand",
        "name_tr": "Fan Dağları, İskenderkul ve Semerkant",
        "tiles": rect_tiles(range(38, 40), range(66, 70)),
        "horizon_tiles": [(37, 66), (37, 67), (37, 68), (37, 69), (38, 65), (39, 65), (38, 70), (39, 70), (40, 66), (40, 67), (40, 68), (40, 69)],
        "pbf_urls": [TAJIKISTAN_PBF, UZBEKISTAN_PBF],
        "geonames": ["TJ", "UZ"],
    },
    {
        "id": "tj_pamir_highway",
        "country": "central_asia",
        "name_ru": "Памир, пик Исмоила Сомони и Хорог",
        "name_en": "Pamir Mountains & Pamir Highway",
        "name_tr": "Pamir Dağları ve Pamir Otoyolu",
        "tiles": rect_tiles(range(37, 40), range(71, 74)),
        "horizon_tiles": [(36, 71), (36, 72), (36, 73), (37, 70), (38, 70), (39, 70), (37, 74), (38, 74), (39, 74), (40, 71), (40, 72), (40, 73)],
        "pbf_urls": [TAJIKISTAN_PBF],
        "geonames": ["TJ"],
    },
    # --- Tatras (1) ---
    {
        "id": "sk_pl_high_tatras",
        "country": "tatras",
        "name_ru": "Высокие и Низкие Татры",
        "name_en": "High & Low Tatras",
        "name_tr": "Yüksek ve Alçak Tatralar",
        "tiles": rect_tiles(range(49, 50), range(19, 22)),
        "horizon_tiles": [(48, 19), (48, 20), (48, 21), (49, 18), (49, 22), (50, 19), (50, 20), (50, 21)],
        "pbf_urls": [SLOVAKIA_PBF, PL_MALOPOLSKIE_PBF],
        "geonames": ["SK", "PL"],
    },
    # --- Austria (1) ---
    {
        "id": "at_tyrol_grossglockner",
        "country": "austria",
        "name_ru": "Тироль, Гросглокнер и Инсбрук",
        "name_en": "Tyrol, Großglockner & Innsbruck",
        "name_tr": "Tirol, Großglockner ve İnnsbruck",
        "tiles": rect_tiles(range(46, 48), range(10, 14)),
        "horizon_tiles": [(45, 10), (45, 11), (45, 12), (45, 13), (46, 9), (47, 9), (46, 14), (47, 14), (48, 10), (48, 11), (48, 12), (48, 13)],
        "pbf_urls": [AUSTRIA_PBF],
        "geonames": ["AT"],
    },
    # --- Spain & Pyrenees (1) ---
    {
        "id": "es_pyrenees",
        "country": "spain",
        "name_ru": "Пиренеи, Андорра и Ането",
        "name_en": "Pyrenees, Andorra & Aneto",
        "name_tr": "Pireneler, Andorra ve Aneto",
        "tiles": rect_tiles(range(42, 43), range(-1, 3)),
        "horizon_tiles": [(41, -1), (41, 0), (41, 1), (41, 2), (42, -2), (42, 3), (43, -1), (43, 0), (43, 1), (43, 2)],
        "pbf_urls": [SPAIN_PBF, ANDORRA_PBF],
        "geonames": ["ES", "AD"],
    },
    # --- Scotland (1) ---
    {
        "id": "uk_scottish_highlands",
        "country": "scotland",
        "name_ru": "Шотландское нагорье и Бен-Невис",
        "name_en": "Scottish Highlands & Ben Nevis",
        "name_tr": "İskoç Yaylaları ve Ben Nevis",
        "tiles": rect_tiles(range(56, 58), range(-6, -3)),
        "horizon_tiles": [(55, -6), (55, -5), (55, -4), (56, -7), (57, -7), (56, -3), (57, -3), (58, -6), (58, -5), (58, -4)],
        "pbf_urls": [SCOTLAND_PBF],
        "geonames": ["GB"],
    },
    # --- Iceland (1) ---
    {
        "id": "is_iceland_highlands",
        "country": "iceland",
        "name_ru": "Исландия — Ландманналойгар и Рейкьявик",
        "name_en": "Iceland — Landmannalaugar & Reykjavik",
        "name_tr": "İzlanda — Landmannalaugar ve Reykjavik",
        "tiles": rect_tiles(range(63, 65), range(-22, -16)),
        "horizon_tiles": [(63, -23), (64, -23), (63, -16), (64, -16), (65, -22), (65, -21), (65, -20), (65, -19), (65, -18), (65, -17)],
        "pbf_urls": [ICELAND_PBF],
        "geonames": ["IS"],
    },
    # --- Morocco (1) ---
    {
        "id": "ma_high_atlas_toubkal",
        "country": "morocco",
        "name_ru": "Высокий Атлас, Тубкаль и Марракеш",
        "name_en": "High Atlas, Toubkal & Marrakech",
        "name_tr": "Yüksek Atlas, Toubkal ve Marakeş",
        "tiles": rect_tiles(range(30, 32), range(-9, -6)),
        "horizon_tiles": [(29, -9), (29, -8), (29, -7), (30, -10), (31, -10), (30, -6), (31, -6), (32, -9), (32, -8), (32, -7)],
        "pbf_urls": [MOROCCO_PBF],
        "geonames": ["MA"],
    },
    # --- Romania / Carpathians (1) ---
    {
        "id": "ro_carpathians_fagaras",
        "country": "romania",
        "name_ru": "Карпаты — Фэгэраш, Брашов и Сибиу",
        "name_en": "Carpathians — Făgăraș, Brașov & Sibiu",
        "name_tr": "Karpatlar — Făgăraș, Brașov ve Sibiu",
        "tiles": rect_tiles(range(45, 47), range(23, 26)),
        "horizon_tiles": [(44, 23), (44, 24), (44, 25), (45, 22), (46, 22), (45, 26), (46, 26), (47, 23), (47, 24), (47, 25)],
        "pbf_urls": [ROMANIA_PBF],
        "geonames": ["RO"],
    },
    # --- USA (2) ---
    {
        "id": "us_sierra_nevada_yosemite",
        "country": "usa",
        "name_ru": "Сьерра-Невада, Йосемити и Уитни",
        "name_en": "Sierra Nevada, Yosemite & Whitney",
        "name_tr": "Sierra Nevada, Yosemite ve Whitney",
        "tiles": rect_tiles(range(36, 39), range(-120, -117)),
        "horizon_tiles": [(35, -120), (35, -119), (35, -118), (36, -121), (37, -121), (38, -121), (36, -117), (37, -117), (38, -117), (39, -120), (39, -119), (39, -118)],
        "pbf_urls": [US_CALIFORNIA_PBF],
        "geonames": ["US"],
    },
    {
        "id": "us_colorado_rockies",
        "country": "usa",
        "name_ru": "Скалистые горы — Колорадо и Элберт",
        "name_en": "Colorado Rockies & Mount Elbert",
        "name_tr": "Colorado Kayalık Dağları ve Elbert",
        "tiles": rect_tiles(range(38, 41), range(-107, -104)),
        "horizon_tiles": [(37, -107), (37, -106), (37, -105), (38, -108), (39, -108), (40, -108), (38, -104), (39, -104), (40, -104), (41, -107), (41, -106), (41, -105)],
        "pbf_urls": [US_COLORADO_PBF],
        "geonames": ["US"],
    },
]

REGIONS_BY_ID = {r["id"]: r for r in REGIONS}

CURATED_PEAKS = [
    # Turkey
    ("tr_ararat", "Ağrı Dağı (Ararat)", 39.7022, 44.2981, 5137.0, "PEAK", 1.00),
    ("tr_uludoruk", "Uludoruk (Cilo Dağı)", 37.4864, 44.0061, 4135.0, "PEAK", 0.99),
    ("tr_suphan", "Süphan Dağı", 38.9314, 42.8339, 4058.0, "PEAK", 0.98),
    ("tr_kackar", "Kaçkar Dağı", 40.8358, 41.1608, 3937.0, "PEAK", 0.98),
    ("tr_erciyes", "Erciyes Dağı", 38.5317, 35.4467, 3917.0, "PEAK", 0.98),
    ("tr_kucuk_agri", "Küçük Ağrı Dağı", 39.6508, 44.4086, 3896.0, "PEAK", 0.94),
    ("tr_demirkazik", "Demirkazık Dağı", 37.8364, 35.1517, 3756.0, "PEAK", 0.96),
    ("tr_kizilkaya", "Kızılkaya (Aladağlar)", 37.8075, 35.1597, 3771.0, "PEAK", 0.97),
    ("tr_medetsiz", "Medetsiz Tepe (Bolkar)", 37.3922, 34.5969, 3524.0, "PEAK", 0.95),
    ("tr_hasan", "Hasan Dağı", 38.1272, 34.1656, 3268.0, "PEAK", 0.95),
    ("tr_kizlar_sivrisi", "Kızlar Sivrisi", 36.6033, 30.1208, 3070.0, "PEAK", 0.96),
    ("tr_uludag", "Uludağ", 40.0706, 29.2219, 2543.0, "PEAK", 0.96),
    ("tr_babadag", "Babadağ (Fethiye)", 36.5289, 29.1850, 1969.0, "PEAK", 0.95),
    ("tr_tahtali", "Tahtalı Dağı", 36.5361, 30.4422, 2366.0, "PEAK", 0.96),
    # Georgia & Caucasus
    ("ge_peak_elbrus", "Elbrus", 43.3525, 42.4392, 5642.0, "PEAK", 0.99),
    ("ge_peak_dykhtau", "Dykh-Tau", 43.0525, 43.1319, 5204.0, "PEAK", 0.96),
    ("ge_peak_shkhara", "Shkhara", 43.0006, 43.1122, 5193.0, "PEAK", 0.96),
    ("ge_peak_koshtantau", "Koshtan-Tau", 43.0500, 43.2128, 5152.0, "PEAK", 0.95),
    ("ge_peak_jangha", "Janga (Dzhangi-Tau)", 43.0189, 43.0569, 5058.0, "PEAK", 0.94),
    ("ge_peak_kazbek", "Mount Kazbek", 42.6967, 44.5186, 5054.0, "PEAK", 0.97),
    ("ge_peak_pushkin", "Pushkin Peak", 43.0469, 43.0706, 5100.0, "PEAK", 0.92),
    ("ge_peak_katyntau", "Katyn-Tau", 43.0303, 43.0358, 4979.0, "PEAK", 0.91),
    ("ge_peak_shota_rustaveli", "Shota Rustaveli Peak", 43.0253, 43.0439, 4860.0, "PEAK", 0.90),
    ("ge_peak_tetnuldi", "Tetnuldi", 43.0314, 42.9922, 4858.0, "PEAK", 0.94),
    ("ge_peak_ushba", "Ushba", 43.1244, 42.6589, 4710.0, "PEAK", 0.96),
    ("ge_peak_tebulosmta", "Tebulosmta", 42.5736, 45.3175, 4493.0, "PEAK", 0.92),
    ("ge_peak_ailama", "Ailama", 42.9575, 43.1778, 4547.0, "PEAK", 0.89),
    ("ge_peak_diklosmta", "Diklosmta", 42.4906, 45.7764, 4285.0, "PEAK", 0.90),
    ("ge_peak_chaukhi", "Chaukhi (Asatiani)", 42.5419, 44.7169, 3842.0, "PEAK", 0.88),
    # Russia
    ("ru_pk_elbrus", "Elbrus", 43.3525, 42.4392, 5642.0, "PEAK", 0.99),
    ("ru_pk_dykhtau", "Dykh-Tau", 43.0525, 43.1319, 5204.0, "PEAK", 0.96),
    ("ru_pk_shkhara", "Shkhara", 43.0006, 43.1122, 5193.0, "PEAK", 0.96),
    ("ru_pk_koshtantau", "Koshtan-Tau", 43.0500, 43.2128, 5152.0, "PEAK", 0.95),
    ("ru_pk_kazbek", "Kazbek", 42.6967, 44.5186, 5054.0, "PEAK", 0.97),
    ("ru_pk_kluchevskaya", "Klyuchevskaya Sopka", 56.0567, 160.6422, 4750.0, "PEAK", 0.98),
    ("ru_pk_belukha", "Belukha", 49.8069, 86.5897, 4506.0, "PEAK", 0.97),
    ("ru_pk_bazarduzu", "Bazardüzü", 41.2206, 47.8583, 4466.0, "PEAK", 0.95),
    ("ru_pk_dombai", "Dombai-Ulgen", 43.2439, 41.7253, 4046.0, "PEAK", 0.91),
    ("ru_pk_koryaksky", "Koryaksky", 53.3211, 158.7122, 3456.0, "PEAK", 0.93),
    ("ru_pk_avachinsky", "Avachinsky", 53.2550, 158.8300, 2741.0, "PEAK", 0.89),
    ("ru_pk_fisht", "Fisht", 43.9539, 39.9033, 2867.0, "PEAK", 0.90),
    ("ru_pk_narodnaya", "Narodnaya", 65.0361, 60.1125, 1895.0, "PEAK", 0.94),
    ("ru_pk_manaraga", "Manaraga", 65.0439, 59.7667, 1662.0, "PEAK", 0.88),
    ("ru_pk_yamantau", "Yamantau", 54.2550, 58.1022, 1640.0, "PEAK", 0.90),
    ("ru_pk_iremel", "Bolshoy Iremel", 54.5200, 58.8439, 1582.0, "PEAK", 0.89),
    ("ru_pk_romankosh", "Roman-Kosh", 44.6128, 34.2422, 1545.0, "PEAK", 0.89),
    ("ru_pk_aipetri", "Ai-Petri", 44.4508, 34.0581, 1234.0, "PEAK", 0.86),
    ("ru_pk_yudyvumchorr", "Yudyvumchorr", 67.7219, 33.4375, 1200.0, "PEAK", 0.88),
    ("ru_pk_pidan", "Livadiyskaya (Pidan)", 43.0739, 132.6889, 1332.0, "PEAK", 0.86),
    # Armenia, Kyrgyzstan, Greece, Cyprus, Alps
    ("am_aragats", "Mount Aragats", 40.5236, 44.1944, 4090.0, "PEAK", 0.96),
    ("am_kaputjugh", "Kaputjugh", 39.1583, 46.0044, 3905.0, "PEAK", 0.91),
    ("kg_pobeda", "Jengish Chokusu (Pobeda Peak)", 42.0350, 80.1292, 7439.0, "PEAK", 0.99),
    ("kg_lenin", "Lenin Peak", 39.3436, 72.8775, 7134.0, "PEAK", 0.98),
    ("kg_khantengri", "Khan Tengri", 42.2108, 80.1753, 7010.0, "PEAK", 0.98),
    ("gr_olympus", "Mount Olympus (Mytikas)", 40.0856, 22.3586, 2917.0, "PEAK", 0.96),
    ("gr_psiloritis", "Psiloritis (Mount Ida)", 35.2264, 24.7706, 2456.0, "PEAK", 0.94),
    ("cy_olympos", "Mount Olympus (Chionistra)", 34.9367, 32.8639, 1952.0, "PEAK", 0.93),
    ("alps_mont_blanc", "Mont Blanc", 45.8326, 6.8652, 4808.0, "PEAK", 0.99),
    ("alps_monte_rosa", "Dufourspitze (Monte Rosa)", 45.9369, 7.8669, 4634.0, "PEAK", 0.97),
    ("alps_matterhorn", "Matterhorn", 45.9766, 7.6585, 4478.0, "PEAK", 0.97),
    ("alps_jungfrau", "Jungfrau", 46.5369, 7.9625, 4158.0, "PEAK", 0.95),
    ("alps_eiger", "Eiger", 46.5775, 8.0053, 3967.0, "PEAK", 0.93),
    ("alps_marmolada", "Marmolada", 46.4344, 11.8508, 3343.0, "PEAK", 0.94),
    # Kazakhstan, Nepal, Balkans, Norway
    ("kz_talgar", "Talgar Peak", 43.1181, 77.3408, 4973.0, "PEAK", 0.96),
    ("kz_belukha", "Belukha", 49.8069, 86.5897, 4506.0, "PEAK", 0.97),
    ("np_everest", "Mount Everest", 27.9881, 86.9250, 8848.0, "PEAK", 1.00),
    ("np_lhotse", "Lhotse", 27.9617, 86.9333, 8516.0, "PEAK", 0.99),
    ("np_makalu", "Makalu", 27.8897, 87.0889, 8485.0, "PEAK", 0.99),
    ("np_cho_oyu", "Cho Oyu", 28.0942, 86.6608, 8188.0, "PEAK", 0.98),
    ("np_manaslu", "Manaslu", 28.5497, 84.5597, 8163.0, "PEAK", 0.98),
    ("np_dhaulagiri", "Dhaulagiri", 28.6983, 83.4875, 8167.0, "PEAK", 0.98),
    ("np_annapurna", "Annapurna I", 28.5961, 83.8203, 8091.0, "PEAK", 0.98),
    ("np_machapuchare", "Machapuchare", 28.4950, 83.9492, 6993.0, "PEAK", 0.95),
    ("np_ama_dablam", "Ama Dablam", 27.8611, 86.8614, 6812.0, "PEAK", 0.95),
    ("me_bobotov_kuk", "Bobotov Kuk", 43.1278, 19.0339, 2523.0, "PEAK", 0.93),
    ("bg_musala", "Musala", 42.1792, 23.5853, 2925.0, "PEAK", 0.95),
    ("bg_vihren", "Vihren", 41.7667, 23.3989, 2914.0, "PEAK", 0.94),
    ("no_galdhopiggen", "Galdhøpiggen", 61.6364, 8.3125, 2469.0, "PEAK", 0.96),
    ("no_glittertind", "Glittertind", 61.6514, 8.5575, 2465.0, "PEAK", 0.94),
    # Azerbaijan, Tajikistan, Tatras, Austria
    ("az_shahdag", "Shahdag", 41.2711, 48.0114, 4243.0, "PEAK", 0.94),
    ("az_bazarduzu", "Bazardüzü", 41.2206, 47.8583, 4466.0, "PEAK", 0.96),
    ("tj_somoni", "Ismoil Somoni Peak", 38.9436, 72.0158, 7495.0, "PEAK", 0.99),
    ("tj_korzhenevskaya", "Korzhenevskaya Peak", 39.0575, 72.0097, 7105.0, "PEAK", 0.97),
    ("tj_chimtarga", "Chimtarga", 39.1983, 68.1939, 5489.0, "PEAK", 0.96),
    ("sk_gerlachovsky", "Gerlachovský štít", 49.1642, 20.1339, 2655.0, "PEAK", 0.94),
    ("sk_rysy", "Rysy", 49.1794, 20.0881, 2499.0, "PEAK", 0.91),
    ("at_grossglockner", "Großglockner", 47.0744, 12.6942, 3798.0, "PEAK", 0.97),
    ("at_wildspitze", "Wildspitze", 46.8853, 10.8672, 3768.0, "PEAK", 0.95),
    # Spain, Scotland, Iceland, Morocco, Romania, USA
    ("es_aneto", "Pico de Aneto", 42.6317, 0.6567, 3404.0, "PEAK", 0.96),
    ("es_monte_perdido", "Monte Perdido", 42.6750, 0.0342, 3355.0, "PEAK", 0.94),
    ("uk_ben_nevis", "Ben Nevis", 56.7969, -5.0036, 1345.0, "PEAK", 0.94),
    ("uk_buachaille", "Buachaille Etive Mòr", 56.6475, -4.9006, 1022.0, "PEAK", 0.87),
    ("is_hvannadalshnukur", "Hvannadalshnúkur", 64.0144, -16.6753, 2110.0, "PEAK", 0.96),
    ("ma_toubkal", "Jbel Toubkal", 31.0592, -7.9158, 4167.0, "PEAK", 0.98),
    ("ro_moldoveanu", "Moldoveanu", 45.5994, 24.7364, 2544.0, "PEAK", 0.95),
    ("ro_omu", "Vârful Omu", 45.4458, 25.4567, 2505.0, "PEAK", 0.91),
    ("us_whitney", "Mount Whitney", 36.5786, -118.2920, 4421.0, "PEAK", 0.98),
    ("us_half_dome", "Half Dome", 37.7459, -119.5332, 2694.0, "PEAK", 0.94),
    ("us_elbert", "Mount Elbert", 39.1178, -106.4453, 4401.0, "PEAK", 0.98),
    ("us_longs_peak", "Longs Peak", 40.2550, -105.6151, 4346.0, "PEAK", 0.95),
]


# --- Batch 4-6 countries & regions (auto-synced) ---
COUNTRIES.extend([
    "canada",
    "patagonia",
    "peru",
    "japan",
    "new_zealand",
    "sweden",
    "pakistan",
    "india",
    "china",
    "east_africa",
    "south_africa",
    "portugal",
    "taiwan",
    "south_korea",
    "indonesia",
    "bolivia",
    "mexico",
    "ecuador",
    "colombia",
    "finland",
    "ireland",
    "iran",
    "ethiopia",
    "sri_lanka",
    "vietnam"
])

REGIONS.extend([
    {
        "id": "ca_banff_jasper",
        "country": "canada",
        "name_en": "Canadian Rockies — Banff & Jasper",
        "name_ru": "Канадские Скалистые горы — Банф и Джаспер",
        "name_tr": "Kanada Kayalık Dağları — Banff ve Jasper",
        "tiles": [
            [
                51,
                -118
            ],
            [
                51,
                -117
            ],
            [
                51,
                -116
            ],
            [
                52,
                -118
            ],
            [
                52,
                -117
            ],
            [
                52,
                -116
            ]
        ],
        "horizon_tiles": [
            [
                50,
                -118
            ],
            [
                50,
                -117
            ],
            [
                50,
                -116
            ],
            [
                51,
                -119
            ],
            [
                52,
                -119
            ],
            [
                51,
                -115
            ],
            [
                52,
                -115
            ],
            [
                53,
                -118
            ],
            [
                53,
                -117
            ],
            [
                53,
                -116
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/north-america/canada/alberta-latest.osm.pbf",
            "https://download.geofabrik.de/north-america/canada/british-columbia-latest.osm.pbf"
        ],
        "geonames": [
            "CA"
        ]
    },
    {
        "id": "patagonia_fitz_roy",
        "country": "patagonia",
        "name_en": "Patagonia — El Chaltén & Fitz Roy",
        "name_ru": "Патагония — Эль-Чальтен и Фиц-Рой",
        "name_tr": "Patagonya — El Chaltén ve Fitz Roy",
        "tiles": [
            [
                -50,
                -74
            ],
            [
                -50,
                -73
            ],
            [
                -49,
                -74
            ],
            [
                -49,
                -73
            ]
        ],
        "horizon_tiles": [
            [
                -51,
                -74
            ],
            [
                -51,
                -73
            ],
            [
                -50,
                -75
            ],
            [
                -49,
                -75
            ],
            [
                -50,
                -72
            ],
            [
                -49,
                -72
            ],
            [
                -48,
                -74
            ],
            [
                -48,
                -73
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/argentina-latest.osm.pbf",
            "https://download.geofabrik.de/south-america/chile-latest.osm.pbf"
        ],
        "geonames": [
            "AR",
            "CL"
        ]
    },
    {
        "id": "patagonia_torres_del_paine",
        "country": "patagonia",
        "name_en": "Patagonia — Torres del Paine",
        "name_ru": "Патагония — Торрес-дель-Пайне",
        "name_tr": "Patagonya — Torres del Paine",
        "tiles": [
            [
                -52,
                -74
            ],
            [
                -52,
                -73
            ],
            [
                -51,
                -74
            ],
            [
                -51,
                -73
            ]
        ],
        "horizon_tiles": [
            [
                -53,
                -74
            ],
            [
                -53,
                -73
            ],
            [
                -52,
                -75
            ],
            [
                -51,
                -75
            ],
            [
                -52,
                -72
            ],
            [
                -51,
                -72
            ],
            [
                -50,
                -74
            ],
            [
                -50,
                -73
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/chile-latest.osm.pbf",
            "https://download.geofabrik.de/south-america/argentina-latest.osm.pbf"
        ],
        "geonames": [
            "CL",
            "AR"
        ]
    },
    {
        "id": "pe_cordillera_blanca",
        "country": "peru",
        "name_en": "Cordillera Blanca — Huascarán & Huaraz",
        "name_ru": "Кордильера-Бланка — Уаскаран и Уарас",
        "name_tr": "Cordillera Blanca — Huascarán ve Huaraz",
        "tiles": [
            [
                -10,
                -78
            ],
            [
                -10,
                -77
            ],
            [
                -9,
                -78
            ],
            [
                -9,
                -77
            ]
        ],
        "horizon_tiles": [
            [
                -11,
                -78
            ],
            [
                -11,
                -77
            ],
            [
                -10,
                -79
            ],
            [
                -9,
                -79
            ],
            [
                -10,
                -76
            ],
            [
                -9,
                -76
            ],
            [
                -8,
                -78
            ],
            [
                -8,
                -77
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/peru-latest.osm.pbf"
        ],
        "geonames": [
            "PE"
        ]
    },
    {
        "id": "pe_cusco_machu_picchu",
        "country": "peru",
        "name_en": "Cusco, Salkantay & Machu Picchu",
        "name_ru": "Куско, Салкантай и Мачу-Пикчу",
        "name_tr": "Cusco, Salkantay ve Machu Picchu",
        "tiles": [
            [
                -14,
                -73
            ],
            [
                -14,
                -72
            ],
            [
                -13,
                -73
            ],
            [
                -13,
                -72
            ]
        ],
        "horizon_tiles": [
            [
                -15,
                -73
            ],
            [
                -15,
                -72
            ],
            [
                -14,
                -74
            ],
            [
                -13,
                -74
            ],
            [
                -14,
                -71
            ],
            [
                -13,
                -71
            ],
            [
                -12,
                -73
            ],
            [
                -12,
                -72
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/peru-latest.osm.pbf"
        ],
        "geonames": [
            "PE"
        ]
    },
    {
        "id": "jp_fuji_hakone",
        "country": "japan",
        "name_en": "Mount Fuji, Hakone & Izu",
        "name_ru": "Фудзияма, Хаконе и Идзу",
        "name_tr": "Fuji Dağı, Hakone ve Izu",
        "tiles": [
            [
                35,
                138
            ],
            [
                35,
                139
            ]
        ],
        "horizon_tiles": [
            [
                34,
                138
            ],
            [
                34,
                139
            ],
            [
                35,
                137
            ],
            [
                35,
                140
            ],
            [
                36,
                138
            ],
            [
                36,
                139
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/japan/chubu-latest.osm.pbf",
            "https://download.geofabrik.de/asia/japan/kanto-latest.osm.pbf"
        ],
        "geonames": [
            "JP"
        ]
    },
    {
        "id": "jp_northern_alps",
        "country": "japan",
        "name_en": "Japanese Northern Alps (Kamikōchi)",
        "name_ru": "Северные Японские Альпы (Камикоти)",
        "name_tr": "Kuzey Japon Alpleri (Kamikōchi)",
        "tiles": [
            [
                36,
                137
            ],
            [
                36,
                138
            ]
        ],
        "horizon_tiles": [
            [
                35,
                137
            ],
            [
                35,
                138
            ],
            [
                36,
                136
            ],
            [
                36,
                139
            ],
            [
                37,
                137
            ],
            [
                37,
                138
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/japan/chubu-latest.osm.pbf"
        ],
        "geonames": [
            "JP"
        ]
    },
    {
        "id": "nz_aoraki_southern_alps",
        "country": "new_zealand",
        "name_en": "Southern Alps — Aoraki / Mount Cook",
        "name_ru": "Южные Альпы — Аораки (Маунт-Кук)",
        "name_tr": "Güney Alpleri — Aoraki / Mount Cook",
        "tiles": [
            [
                -45,
                169
            ],
            [
                -45,
                170
            ],
            [
                -44,
                169
            ],
            [
                -44,
                170
            ]
        ],
        "horizon_tiles": [
            [
                -46,
                169
            ],
            [
                -46,
                170
            ],
            [
                -45,
                168
            ],
            [
                -44,
                168
            ],
            [
                -45,
                171
            ],
            [
                -44,
                171
            ],
            [
                -43,
                169
            ],
            [
                -43,
                170
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/australia-oceania/new-zealand-latest.osm.pbf"
        ],
        "geonames": [
            "NZ"
        ]
    },
    {
        "id": "nz_fiordland_milford",
        "country": "new_zealand",
        "name_en": "Fiordland — Milford Track & Queenstown",
        "name_ru": "Фьордленд — Милфорд-Трек и Куинстаун",
        "name_tr": "Fiordland — Milford Yolu ve Queenstown",
        "tiles": [
            [
                -46,
                167
            ],
            [
                -46,
                168
            ],
            [
                -45,
                167
            ],
            [
                -45,
                168
            ]
        ],
        "horizon_tiles": [
            [
                -47,
                167
            ],
            [
                -47,
                168
            ],
            [
                -46,
                166
            ],
            [
                -45,
                166
            ],
            [
                -46,
                169
            ],
            [
                -45,
                169
            ],
            [
                -44,
                167
            ],
            [
                -44,
                168
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/australia-oceania/new-zealand-latest.osm.pbf"
        ],
        "geonames": [
            "NZ"
        ]
    },
    {
        "id": "se_kungsleden_abisko",
        "country": "sweden",
        "name_en": "Kungsleden, Abisko & Kebnekaise",
        "name_ru": "Кунгследен, Абиску и Кебнекайсе",
        "name_tr": "Kungsleden, Abisko ve Kebnekaise",
        "tiles": [
            [
                67,
                17
            ],
            [
                67,
                18
            ],
            [
                68,
                17
            ],
            [
                68,
                18
            ]
        ],
        "horizon_tiles": [
            [
                66,
                17
            ],
            [
                66,
                18
            ],
            [
                67,
                16
            ],
            [
                68,
                16
            ],
            [
                67,
                19
            ],
            [
                68,
                19
            ],
            [
                69,
                17
            ],
            [
                69,
                18
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/europe/sweden-latest.osm.pbf"
        ],
        "geonames": [
            "SE"
        ]
    },
    {
        "id": "pk_karakoram_baltoro",
        "country": "pakistan",
        "name_en": "Karakoram — K2, Baltoro & Concordia",
        "name_ru": "Каракорум — К2, Балторо и Конкордия",
        "name_tr": "Karakurum — K2, Baltoro ve Concordia",
        "tiles": [
            [
                35,
                75
            ],
            [
                35,
                76
            ]
        ],
        "horizon_tiles": [
            [
                34,
                75
            ],
            [
                34,
                76
            ],
            [
                35,
                74
            ],
            [
                35,
                77
            ],
            [
                36,
                75
            ],
            [
                36,
                76
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/pakistan-latest.osm.pbf"
        ],
        "geonames": [
            "PK"
        ]
    },
    {
        "id": "in_ladakh_leh",
        "country": "india",
        "name_en": "Ladakh — Leh, Markha Valley & Zanskar",
        "name_ru": "Ладакх — Лех, долина Маркха и Занскар",
        "name_tr": "Ladakh — Leh, Markha Vadisi ve Zanskar",
        "tiles": [
            [
                33,
                77
            ],
            [
                33,
                78
            ],
            [
                34,
                77
            ],
            [
                34,
                78
            ]
        ],
        "horizon_tiles": [
            [
                32,
                77
            ],
            [
                32,
                78
            ],
            [
                33,
                76
            ],
            [
                34,
                76
            ],
            [
                33,
                79
            ],
            [
                34,
                79
            ],
            [
                35,
                77
            ],
            [
                35,
                78
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/india/northern-zone-latest.osm.pbf"
        ],
        "geonames": [
            "IN"
        ]
    },
    {
        "id": "cn_siguniang_gongga",
        "country": "china",
        "name_en": "Sichuan — Minya Konka & Siguniang",
        "name_ru": "Сычуань — Гунгашань и Сыгунян",
        "name_tr": "Sichuan — Gongga ve Siguniang",
        "tiles": [
            [
                29,
                101
            ],
            [
                29,
                102
            ],
            [
                30,
                101
            ],
            [
                30,
                102
            ]
        ],
        "horizon_tiles": [
            [
                28,
                101
            ],
            [
                28,
                102
            ],
            [
                29,
                100
            ],
            [
                30,
                100
            ],
            [
                29,
                103
            ],
            [
                30,
                103
            ],
            [
                31,
                101
            ],
            [
                31,
                102
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/china-latest.osm.pbf"
        ],
        "geonames": [
            "CN"
        ]
    },
    {
        "id": "cn_yunnan_tiger_leaping",
        "country": "china",
        "name_en": "Yunnan — Tiger Leaping Gorge & Yulong",
        "name_ru": "Юньнань — Ущелье Прыгающего Тигра",
        "name_tr": "Yunnan — Kaplan Sıçrayışı Kanyonu",
        "tiles": [
            [
                26,
                99
            ],
            [
                26,
                100
            ],
            [
                27,
                99
            ],
            [
                27,
                100
            ]
        ],
        "horizon_tiles": [
            [
                25,
                99
            ],
            [
                25,
                100
            ],
            [
                26,
                98
            ],
            [
                27,
                98
            ],
            [
                26,
                101
            ],
            [
                27,
                101
            ],
            [
                28,
                99
            ],
            [
                28,
                100
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/china-latest.osm.pbf"
        ],
        "geonames": [
            "CN"
        ]
    },
    {
        "id": "tz_kilimanjaro_meru",
        "country": "east_africa",
        "name_en": "Kilimanjaro & Mount Meru",
        "name_ru": "Килиманджаро и гора Меру",
        "name_tr": "Kilimanjaro ve Meru Dağı",
        "tiles": [
            [
                -4,
                36
            ],
            [
                -4,
                37
            ],
            [
                -3,
                36
            ],
            [
                -3,
                37
            ]
        ],
        "horizon_tiles": [
            [
                -5,
                36
            ],
            [
                -5,
                37
            ],
            [
                -4,
                35
            ],
            [
                -3,
                35
            ],
            [
                -4,
                38
            ],
            [
                -3,
                38
            ],
            [
                -2,
                36
            ],
            [
                -2,
                37
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/africa/tanzania-latest.osm.pbf"
        ],
        "geonames": [
            "TZ"
        ]
    },
    {
        "id": "ke_mount_kenya",
        "country": "east_africa",
        "name_en": "Mount Kenya & Aberdare Range",
        "name_ru": "Гора Кения и хребет Абердэр",
        "name_tr": "Kenya Dağı ve Aberdare Sıradağları",
        "tiles": [
            [
                -1,
                36
            ],
            [
                -1,
                37
            ],
            [
                0,
                36
            ],
            [
                0,
                37
            ]
        ],
        "horizon_tiles": [
            [
                -2,
                36
            ],
            [
                -2,
                37
            ],
            [
                -1,
                35
            ],
            [
                0,
                35
            ],
            [
                -1,
                38
            ],
            [
                0,
                38
            ],
            [
                1,
                36
            ],
            [
                1,
                37
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/africa/kenya-latest.osm.pbf"
        ],
        "geonames": [
            "KE"
        ]
    },
    {
        "id": "za_drakensberg",
        "country": "south_africa",
        "name_en": "Drakensberg Mountains (uKhahlamba)",
        "name_ru": "Драконовы горы (Дракенсберг)",
        "name_tr": "Drakensberg Dağları",
        "tiles": [
            [
                -30,
                28
            ],
            [
                -30,
                29
            ],
            [
                -29,
                28
            ],
            [
                -29,
                29
            ]
        ],
        "horizon_tiles": [
            [
                -31,
                28
            ],
            [
                -31,
                29
            ],
            [
                -30,
                27
            ],
            [
                -29,
                27
            ],
            [
                -30,
                30
            ],
            [
                -29,
                30
            ],
            [
                -28,
                28
            ],
            [
                -28,
                29
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/africa/south-africa-latest.osm.pbf",
            "https://download.geofabrik.de/africa/lesotho-latest.osm.pbf"
        ],
        "geonames": [
            "ZA",
            "LS"
        ]
    },
    {
        "id": "pt_madeira_peaks",
        "country": "portugal",
        "name_en": "Madeira — Pico Ruivo & Levadas",
        "name_ru": "Мадейра — Пику-Руйву и левады",
        "name_tr": "Madeira — Pico Ruivo ve Levadalar",
        "tiles": [
            [
                32,
                -18
            ],
            [
                32,
                -17
            ]
        ],
        "horizon_tiles": [
            [
                31,
                -18
            ],
            [
                31,
                -17
            ],
            [
                32,
                -19
            ],
            [
                32,
                -16
            ],
            [
                33,
                -18
            ],
            [
                33,
                -17
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/europe/portugal-latest.osm.pbf"
        ],
        "geonames": [
            "PT"
        ]
    },
    {
        "id": "pt_serra_da_estrela",
        "country": "portugal",
        "name_en": "Serra da Estrela (Portugal)",
        "name_ru": "Серра-да-Эштрела (Португалия)",
        "name_tr": "Serra da Estrela (Portekiz)",
        "tiles": [
            [
                40,
                -8
            ]
        ],
        "horizon_tiles": [
            [
                39,
                -8
            ],
            [
                39,
                -7
            ],
            [
                40,
                -9
            ],
            [
                40,
                -7
            ],
            [
                41,
                -8
            ],
            [
                41,
                -7
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/europe/portugal-latest.osm.pbf"
        ],
        "geonames": [
            "PT"
        ]
    },
    {
        "id": "tw_yushan_taroko",
        "country": "taiwan",
        "name_en": "Taiwan — Yushan & Taroko Gorge",
        "name_ru": "Тайвань — Юйшань и ущелье Тароко",
        "name_tr": "Tayvan — Yushan ve Taroko Kanyonu",
        "tiles": [
            [
                23,
                120
            ],
            [
                23,
                121
            ],
            [
                24,
                120
            ],
            [
                24,
                121
            ]
        ],
        "horizon_tiles": [
            [
                22,
                120
            ],
            [
                22,
                121
            ],
            [
                23,
                119
            ],
            [
                24,
                119
            ],
            [
                23,
                122
            ],
            [
                24,
                122
            ],
            [
                25,
                120
            ],
            [
                25,
                121
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/taiwan-latest.osm.pbf"
        ],
        "geonames": [
            "TW"
        ]
    },
    {
        "id": "kr_seoraksan_taebaek",
        "country": "south_korea",
        "name_en": "South Korea — Seoraksan & Taebaek",
        "name_ru": "Южная Корея — Сораксан и Тхэбэк",
        "name_tr": "Güney Kore — Seoraksan ve Taebaek",
        "tiles": [
            [
                37,
                128
            ],
            [
                38,
                128
            ]
        ],
        "horizon_tiles": [
            [
                36,
                128
            ],
            [
                37,
                127
            ],
            [
                38,
                127
            ],
            [
                37,
                129
            ],
            [
                38,
                129
            ],
            [
                39,
                128
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/south-korea-latest.osm.pbf"
        ],
        "geonames": [
            "KR"
        ]
    },
    {
        "id": "id_java_bromo_semeru",
        "country": "indonesia",
        "name_en": "Java — Bromo, Semeru & Ijen",
        "name_ru": "Ява — Бромо, Семеру и Иджен",
        "name_tr": "Java — Bromo, Semeru ve Ijen",
        "tiles": [
            [
                -9,
                112
            ],
            [
                -9,
                113
            ],
            [
                -8,
                112
            ],
            [
                -8,
                113
            ]
        ],
        "horizon_tiles": [
            [
                -10,
                112
            ],
            [
                -10,
                113
            ],
            [
                -9,
                111
            ],
            [
                -8,
                111
            ],
            [
                -9,
                114
            ],
            [
                -8,
                114
            ],
            [
                -7,
                112
            ],
            [
                -7,
                113
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/indonesia-latest.osm.pbf"
        ],
        "geonames": [
            "ID"
        ]
    },
    {
        "id": "id_bali_lombok_rinjani",
        "country": "indonesia",
        "name_en": "Bali & Lombok — Agung & Rinjani",
        "name_ru": "Бали и Ломбок — Агунг и Ринджани",
        "name_tr": "Bali ve Lombok — Agung ve Rinjani",
        "tiles": [
            [
                -9,
                115
            ],
            [
                -9,
                116
            ]
        ],
        "horizon_tiles": [
            [
                -10,
                115
            ],
            [
                -10,
                116
            ],
            [
                -9,
                114
            ],
            [
                -9,
                117
            ],
            [
                -8,
                115
            ],
            [
                -8,
                116
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/indonesia-latest.osm.pbf"
        ],
        "geonames": [
            "ID"
        ]
    },
    {
        "id": "bo_cordillera_real",
        "country": "bolivia",
        "name_en": "Bolivia — Cordillera Real & Huayna Potosí",
        "name_ru": "Боливия — Кордильера-Реаль и Уайна-Потоси",
        "name_tr": "Bolivya — Cordillera Real ve Huayna Potosí",
        "tiles": [
            [
                -17,
                -69
            ],
            [
                -17,
                -68
            ],
            [
                -16,
                -69
            ],
            [
                -16,
                -68
            ]
        ],
        "horizon_tiles": [
            [
                -18,
                -69
            ],
            [
                -18,
                -68
            ],
            [
                -17,
                -70
            ],
            [
                -16,
                -70
            ],
            [
                -17,
                -67
            ],
            [
                -16,
                -67
            ],
            [
                -15,
                -69
            ],
            [
                -15,
                -68
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/bolivia-latest.osm.pbf"
        ],
        "geonames": [
            "BO"
        ]
    },
    {
        "id": "mx_volcanoes_orizaba",
        "country": "mexico",
        "name_en": "Mexico — Pico de Orizaba & Popocatépetl",
        "name_ru": "Мексика — Пик Орисаба и Попокатепетль",
        "name_tr": "Meksika — Pico de Orizaba ve Popocatépetl",
        "tiles": [
            [
                18,
                -99
            ],
            [
                18,
                -98
            ],
            [
                19,
                -99
            ],
            [
                19,
                -98
            ]
        ],
        "horizon_tiles": [
            [
                17,
                -99
            ],
            [
                17,
                -98
            ],
            [
                18,
                -100
            ],
            [
                19,
                -100
            ],
            [
                18,
                -97
            ],
            [
                19,
                -97
            ],
            [
                20,
                -99
            ],
            [
                20,
                -98
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/north-america/mexico-latest.osm.pbf"
        ],
        "geonames": [
            "MX"
        ]
    },
    {
        "id": "ec_avenue_of_volcanoes",
        "country": "ecuador",
        "name_en": "Ecuador — Avenue of the Volcanoes",
        "name_ru": "Эквадор — Аллея вулканов (Котопахи и Чимборасо)",
        "name_tr": "Ekvador — Yanardağlar Bulvarı",
        "tiles": [
            [
                -2,
                -79
            ],
            [
                -2,
                -78
            ],
            [
                -1,
                -79
            ],
            [
                -1,
                -78
            ]
        ],
        "horizon_tiles": [
            [
                -3,
                -79
            ],
            [
                -3,
                -78
            ],
            [
                -2,
                -80
            ],
            [
                -1,
                -80
            ],
            [
                -2,
                -77
            ],
            [
                -1,
                -77
            ],
            [
                0,
                -79
            ],
            [
                0,
                -78
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/ecuador-latest.osm.pbf"
        ],
        "geonames": [
            "EC"
        ]
    },
    {
        "id": "co_santa_marta_lost_city",
        "country": "colombia",
        "name_en": "Colombia — Sierra Nevada de Santa Marta",
        "name_ru": "Колумбия — Сьерра-Невада-де-Санта-Марта",
        "name_tr": "Kolombiya — Sierra Nevada de Santa Marta",
        "tiles": [
            [
                10,
                -74
            ],
            [
                11,
                -74
            ]
        ],
        "horizon_tiles": [
            [
                9,
                -74
            ],
            [
                10,
                -75
            ],
            [
                11,
                -75
            ],
            [
                10,
                -73
            ],
            [
                11,
                -73
            ],
            [
                12,
                -74
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/south-america/colombia-latest.osm.pbf"
        ],
        "geonames": [
            "CO"
        ]
    },
    {
        "id": "fi_lapland_pallas_yllas",
        "country": "finland",
        "name_en": "Finland — Lapland (Pallas-Yllästunturi)",
        "name_ru": "Финляндия — Лапландия (Паллас-Юллястунтури)",
        "name_tr": "Finlandiya — Laponya (Pallas-Yllästunturi)",
        "tiles": [
            [
                67,
                23
            ],
            [
                67,
                24
            ],
            [
                68,
                23
            ],
            [
                68,
                24
            ]
        ],
        "horizon_tiles": [
            [
                66,
                23
            ],
            [
                66,
                24
            ],
            [
                67,
                22
            ],
            [
                68,
                22
            ],
            [
                67,
                25
            ],
            [
                68,
                25
            ],
            [
                69,
                23
            ],
            [
                69,
                24
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/europe/finland-latest.osm.pbf"
        ],
        "geonames": [
            "FI"
        ]
    },
    {
        "id": "ie_kerry_carrauntoohil",
        "country": "ireland",
        "name_en": "Ireland — Kerry & Carrauntoohil",
        "name_ru": "Ирландия — Керри и Каррантуил",
        "name_tr": "İrlanda — Kerry ve Carrauntoohil",
        "tiles": [
            [
                51,
                -11
            ],
            [
                51,
                -10
            ],
            [
                52,
                -11
            ],
            [
                52,
                -10
            ]
        ],
        "horizon_tiles": [
            [
                50,
                -11
            ],
            [
                50,
                -10
            ],
            [
                51,
                -12
            ],
            [
                52,
                -12
            ],
            [
                51,
                -9
            ],
            [
                52,
                -9
            ],
            [
                53,
                -11
            ],
            [
                53,
                -10
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/europe/ireland-and-northern-ireland-latest.osm.pbf"
        ],
        "geonames": [
            "IE"
        ]
    },
    {
        "id": "ir_alborz_damavand",
        "country": "iran",
        "name_en": "Iran — Alborz & Mount Damavand",
        "name_ru": "Иран — Эльбурс и Демавенд",
        "name_tr": "İran — Elburz ve Demavend",
        "tiles": [
            [
                35,
                50
            ],
            [
                35,
                51
            ],
            [
                35,
                52
            ],
            [
                36,
                50
            ],
            [
                36,
                51
            ],
            [
                36,
                52
            ]
        ],
        "horizon_tiles": [
            [
                34,
                50
            ],
            [
                34,
                51
            ],
            [
                34,
                52
            ],
            [
                35,
                49
            ],
            [
                36,
                49
            ],
            [
                35,
                53
            ],
            [
                36,
                53
            ],
            [
                37,
                50
            ],
            [
                37,
                51
            ],
            [
                37,
                52
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/iran-latest.osm.pbf"
        ],
        "geonames": [
            "IR"
        ]
    },
    {
        "id": "et_simien_mountains",
        "country": "ethiopia",
        "name_en": "Ethiopia — Simien Mountains (Ras Dashen)",
        "name_ru": "Эфиопия — горы Сымен (Рас-Дашэн)",
        "name_tr": "Etiyopya — Simien Dağları (Ras Dashen)",
        "tiles": [
            [
                13,
                37
            ],
            [
                13,
                38
            ]
        ],
        "horizon_tiles": [
            [
                12,
                37
            ],
            [
                12,
                38
            ],
            [
                13,
                36
            ],
            [
                13,
                39
            ],
            [
                14,
                37
            ],
            [
                14,
                38
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/africa/ethiopia-latest.osm.pbf"
        ],
        "geonames": [
            "ET"
        ]
    },
    {
        "id": "lk_knuckles_adams_peak",
        "country": "sri_lanka",
        "name_en": "Sri Lanka — Adam's Peak & Knuckles Range",
        "name_ru": "Шри-Ланка — Пик Адама и Наклс",
        "name_tr": "Sri Lanka — Adem Tepesi ve Knuckles",
        "tiles": [
            [
                6,
                80
            ],
            [
                6,
                81
            ],
            [
                7,
                80
            ],
            [
                7,
                81
            ]
        ],
        "horizon_tiles": [
            [
                5,
                80
            ],
            [
                5,
                81
            ],
            [
                6,
                79
            ],
            [
                7,
                79
            ],
            [
                6,
                82
            ],
            [
                7,
                82
            ],
            [
                8,
                80
            ],
            [
                8,
                81
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/sri-lanka-latest.osm.pbf"
        ],
        "geonames": [
            "LK"
        ]
    },
    {
        "id": "vn_sapa_fansipan",
        "country": "vietnam",
        "name_en": "Vietnam — Sapa & Fansipan",
        "name_ru": "Вьетнам — Сапа и Фансипан",
        "name_tr": "Vietnam — Sapa ve Fansipan",
        "tiles": [
            [
                22,
                103
            ],
            [
                22,
                104
            ]
        ],
        "horizon_tiles": [
            [
                21,
                103
            ],
            [
                21,
                104
            ],
            [
                22,
                102
            ],
            [
                22,
                105
            ],
            [
                23,
                103
            ],
            [
                23,
                104
            ]
        ],
        "pbf_urls": [
            "https://download.geofabrik.de/asia/vietnam-latest.osm.pbf"
        ],
        "geonames": [
            "VN"
        ]
    }
])

CURATED_PEAKS.extend([
    [
        "ca_robson",
        "Mount Robson",
        53.1106,
        -119.1564,
        3954.0,
        "PEAK",
        0.96
    ],
    [
        "ca_temple",
        "Mount Temple",
        51.3511,
        -116.2064,
        3544.0,
        "PEAK",
        0.9
    ],
    [
        "ar_fitz_roy",
        "Monte Fitz Roy",
        -49.2714,
        -73.0432,
        3405.0,
        "PEAK",
        0.97
    ],
    [
        "ar_cerro_torre",
        "Cerro Torre",
        -49.2931,
        -73.0986,
        3128.0,
        "PEAK",
        0.95
    ],
    [
        "cl_paine_grande",
        "Paine Grande",
        -51.0003,
        -73.0956,
        2884.0,
        "PEAK",
        0.94
    ],
    [
        "pe_huascaran",
        "Huascarán",
        -9.1211,
        -77.6042,
        6768.0,
        "PEAK",
        0.99
    ],
    [
        "pe_alpamayo",
        "Alpamayo",
        -8.8794,
        -77.6531,
        5947.0,
        "PEAK",
        0.95
    ],
    [
        "pe_ausangate",
        "Ausangate",
        -13.7883,
        -71.2283,
        6384.0,
        "PEAK",
        0.98
    ],
    [
        "pe_salkantay",
        "Salkantay",
        -13.3339,
        -72.5444,
        6271.0,
        "PEAK",
        0.96
    ],
    [
        "jp_fuji",
        "Mount Fuji",
        35.3606,
        138.7274,
        3776.0,
        "PEAK",
        0.99
    ],
    [
        "jp_yarigatake",
        "Yarigatake",
        36.3419,
        137.6476,
        3180.0,
        "PEAK",
        0.94
    ],
    [
        "jp_okuhotaka",
        "Okuhotaka",
        36.2892,
        137.6481,
        3190.0,
        "PEAK",
        0.95
    ],
    [
        "nz_aoraki",
        "Aoraki / Mount Cook",
        -43.595,
        170.1417,
        3724.0,
        "PEAK",
        0.98
    ],
    [
        "se_kebnekaise",
        "Kebnekaise",
        67.9006,
        18.5167,
        2096.0,
        "PEAK",
        0.94
    ],
    [
        "pk_k2",
        "K2",
        35.8825,
        76.5133,
        8611.0,
        "PEAK",
        1.0
    ],
    [
        "pk_broad_peak",
        "Broad Peak",
        35.8117,
        76.565,
        8051.0,
        "PEAK",
        0.97
    ],
    [
        "in_stok_kangri",
        "Stok Kangri",
        33.9869,
        77.4425,
        6153.0,
        "PEAK",
        0.93
    ],
    [
        "cn_gongga",
        "Minya Konka (Gongga)",
        29.5958,
        101.8792,
        7556.0,
        "PEAK",
        0.99
    ],
    [
        "cn_yulong",
        "Jade Dragon Snow Mountain",
        27.0992,
        100.1753,
        5596.0,
        "PEAK",
        0.95
    ],
    [
        "tz_kilimanjaro",
        "Kilimanjaro (Uhuru)",
        -3.0674,
        37.3556,
        5895.0,
        "PEAK",
        1.0
    ],
    [
        "tz_meru",
        "Mount Meru",
        -3.2467,
        36.7489,
        4562.0,
        "PEAK",
        0.92
    ],
    [
        "ke_kenya",
        "Mount Kenya (Batian)",
        -0.1522,
        37.3083,
        5199.0,
        "PEAK",
        0.97
    ],
    [
        "za_thabana",
        "Thabana Ntlenyana",
        -29.4675,
        29.2692,
        3482.0,
        "PEAK",
        0.94
    ],
    [
        "pt_pico_ruivo",
        "Pico Ruivo",
        32.7586,
        -16.9425,
        1862.0,
        "PEAK",
        0.94
    ],
    [
        "pt_torre",
        "Torre (Serra da Estrela)",
        40.3219,
        -7.6131,
        1993.0,
        "PEAK",
        0.91
    ],
    [
        "tw_yushan",
        "Yushan",
        23.47,
        120.9573,
        3952.0,
        "PEAK",
        0.99
    ],
    [
        "tw_xueshan",
        "Xueshan",
        24.3833,
        121.2317,
        3886.0,
        "PEAK",
        0.96
    ],
    [
        "kr_seoraksan",
        "Daecheongbong (Seoraksan)",
        38.1194,
        128.4656,
        1708.0,
        "PEAK",
        0.93
    ],
    [
        "id_semeru",
        "Mount Semeru",
        -8.1078,
        112.9225,
        3676.0,
        "PEAK",
        0.97
    ],
    [
        "id_rinjani",
        "Mount Rinjani",
        -8.4114,
        116.4572,
        3726.0,
        "PEAK",
        0.98
    ],
    [
        "id_agung",
        "Mount Agung",
        -8.3433,
        115.5072,
        3031.0,
        "PEAK",
        0.95
    ],
    [
        "bo_illimani",
        "Nevado Illimani",
        -16.6542,
        -67.785,
        6438.0,
        "PEAK",
        0.99
    ],
    [
        "bo_huayna_potosi",
        "Huayna Potosí",
        -16.2625,
        -68.1536,
        6088.0,
        "PEAK",
        0.96
    ],
    [
        "mx_orizaba",
        "Pico de Orizaba",
        19.0303,
        -97.2681,
        5636.0,
        "PEAK",
        0.99
    ],
    [
        "mx_popocatepetl",
        "Popocatépetl",
        19.0225,
        -98.6278,
        5426.0,
        "PEAK",
        0.98
    ],
    [
        "mx_iztaccihuatl",
        "Iztaccíhuatl",
        19.1783,
        -98.6417,
        5230.0,
        "PEAK",
        0.95
    ],
    [
        "ec_chimborazo",
        "Chimborazo",
        -1.4692,
        -78.8175,
        6263.0,
        "PEAK",
        0.99
    ],
    [
        "ec_cotopaxi",
        "Cotopaxi",
        -0.6836,
        -78.4367,
        5897.0,
        "PEAK",
        0.99
    ],
    [
        "ec_antisana",
        "Antisana",
        -0.4814,
        -78.1408,
        5753.0,
        "PEAK",
        0.94
    ],
    [
        "co_cristobal_colon",
        "Pico Cristóbal Colón",
        10.8383,
        -73.6861,
        5775.0,
        "PEAK",
        0.99
    ],
    [
        "fi_yllas",
        "Yllästunturi",
        67.5644,
        24.2219,
        718.0,
        "PEAK",
        0.88
    ],
    [
        "fi_taivaskero",
        "Taivaskero (Pallastunturi)",
        68.0717,
        24.0531,
        809.0,
        "PEAK",
        0.9
    ],
    [
        "ie_carrauntoohil",
        "Carrauntoohil",
        51.9994,
        -9.7428,
        1038.0,
        "PEAK",
        0.96
    ],
    [
        "ie_brandon",
        "Mount Brandon",
        52.235,
        -10.2544,
        952.0,
        "PEAK",
        0.9
    ],
    [
        "ir_damavand",
        "Mount Damavand",
        35.9519,
        52.1092,
        5610.0,
        "PEAK",
        0.99
    ],
    [
        "ir_alam_kuh",
        "Alam-Kuh",
        36.3758,
        50.9628,
        4850.0,
        "PEAK",
        0.96
    ],
    [
        "ir_tochal",
        "Tochal",
        35.8842,
        51.4167,
        3964.0,
        "PEAK",
        0.92
    ],
    [
        "et_ras_dashen",
        "Ras Dashen",
        13.2364,
        38.3728,
        4550.0,
        "PEAK",
        0.98
    ],
    [
        "lk_pidurutalagala",
        "Pidurutalagala",
        7.0008,
        80.7733,
        2524.0,
        "PEAK",
        0.95
    ],
    [
        "lk_adams_peak",
        "Adam's Peak (Sri Pada)",
        6.8096,
        80.4994,
        2243.0,
        "PEAK",
        0.97
    ],
    [
        "vn_fansipan",
        "Fansipan",
        22.3033,
        103.775,
        3143.0,
        "PEAK",
        0.98
    ]
])


CURATED_PEAK_LOCALIZED_NAMES = {
    # Turkey
    "tr_ararat": {"name_en": "Mount Ararat", "name_ru": "Арарат", "name_tr": "Ağrı Dağı", "name_local": "Ağrı Dağı"},
    "tr_uludoruk": {"name_en": "Uludoruk (Mount Cilo)", "name_ru": "Улудорук (Джило)", "name_tr": "Uludoruk (Cilo Dağı)", "name_local": "Uludoruk (Cilo Dağı)"},
    "tr_suphan": {"name_en": "Mount Süphan", "name_ru": "Сюпхан", "name_tr": "Süphan Dağı", "name_local": "Süphan Dağı"},
    "tr_kackar": {"name_en": "Kaçkar Dağı", "name_ru": "Качкар", "name_tr": "Kaçkar Dağı", "name_local": "Kaçkar Dağı"},
    "tr_erciyes": {"name_en": "Mount Erciyes", "name_ru": "Эрджияс", "name_tr": "Erciyes Dağı", "name_local": "Erciyes Dağı"},
    "tr_kucuk_agri": {"name_en": "Little Ararat", "name_ru": "Малый Арарат", "name_tr": "Küçük Ağrı Dağı", "name_local": "Küçük Ağrı Dağı"},
    "tr_demirkazik": {"name_en": "Mount Demirkazık", "name_ru": "Демирказык", "name_tr": "Demirkazık Dağı", "name_local": "Demirkazık Dağı"},
    "tr_kizilkaya": {"name_en": "Kızılkaya (Aladağlar)", "name_ru": "Кызылкая (Аладаглар)", "name_tr": "Kızılkaya (Aladağlar)", "name_local": "Kızılkaya (Aladağlar)"},
    "tr_medetsiz": {"name_en": "Medetsiz Peak", "name_ru": "Медетсиз (Болкар)", "name_tr": "Medetsiz Tepe", "name_local": "Medetsiz Tepe"},
    "tr_hasan": {"name_en": "Mount Hasan", "name_ru": "Хасандаг", "name_tr": "Hasan Dağı", "name_local": "Hasan Dağı"},
    "tr_kizlar_sivrisi": {"name_en": "Kızlar Sivrisi", "name_ru": "Кызларсивриси", "name_tr": "Kızlar Sivrisi", "name_local": "Kızlar Sivrisi"},
    "tr_uludag": {"name_en": "Mount Uludağ", "name_ru": "Улудаг", "name_tr": "Uludağ", "name_local": "Uludağ"},
    "tr_babadag": {"name_en": "Babadağ (Fethiye)", "name_ru": "Бабадаг (Фетхие)", "name_tr": "Babadağ", "name_local": "Babadağ"},
    "tr_tahtali": {"name_en": "Mount Tahtalı", "name_ru": "Тахталы", "name_tr": "Tahtalı Dağı", "name_local": "Tahtalı Dağı"},
    # Georgia & Caucasus
    "ge_peak_elbrus": {"name_en": "Elbrus", "name_ru": "Эльбрус", "name_tr": "Elbruz Dağı", "name_local": "Эльбрус"},
    "ge_peak_dykhtau": {"name_en": "Dykh-Tau", "name_ru": "Дыхтау", "name_tr": "Dıhtau", "name_local": "Дыхтау"},
    "ge_peak_shkhara": {"name_en": "Shkhara", "name_ru": "Шхара", "name_tr": "Şhara", "name_local": "შხარა"},
    "ge_peak_koshtantau": {"name_en": "Koshtan-Tau", "name_ru": "Коштантау", "name_tr": "Koştantau", "name_local": "Коштантау"},
    "ge_peak_jangha": {"name_en": "Janga", "name_ru": "Джангитау", "name_tr": "Cangitau", "name_local": "ჯანღა"},
    "ge_peak_kazbek": {"name_en": "Mount Kazbek", "name_ru": "Казбек", "name_tr": "Kazbek Dağı", "name_local": "მყინვარწვერი"},
    "ge_peak_pushkin": {"name_en": "Pushkin Peak", "name_ru": "Пик Пушкина", "name_tr": "Puşkin Zirvesi", "name_local": "Пик Пушкина"},
    "ge_peak_katyntau": {"name_en": "Katyn-Tau", "name_ru": "Катынтау", "name_tr": "Katıntau", "name_local": "კათინთაუ"},
    "ge_peak_shota_rustaveli": {"name_en": "Shota Rustaveli Peak", "name_ru": "Пик Шота Руставели", "name_tr": "Şota Rustaveli Zirvesi", "name_local": "შოთა რუსთაველის მწვერვალი"},
    "ge_peak_tetnuldi": {"name_en": "Tetnuldi", "name_ru": "Тетнульд", "name_tr": "Tetnuldi", "name_local": "თეთნულდი"},
    "ge_peak_ushba": {"name_en": "Ushba", "name_ru": "Ушба", "name_tr": "Uşba", "name_local": "უშბა"},
    "ge_peak_tebulosmta": {"name_en": "Tebulosmta", "name_ru": "Тебулосмта", "name_tr": "Tebulosmta", "name_local": "ტებულოსმთა"},
    "ge_peak_ailama": {"name_en": "Ailama", "name_ru": "Айлама", "name_tr": "Aylama", "name_local": "აილამა"},
    "ge_peak_diklosmta": {"name_en": "Diklosmta", "name_ru": "Диклосмта", "name_tr": "Diklosmta", "name_local": "დიკლოსმთა"},
    "ge_peak_chaukhi": {"name_en": "Chaukhi", "name_ru": "Чаухи", "name_tr": "Çauhi", "name_local": "ჭაუხი"},
    # Russia
    "ru_pk_elbrus": {"name_en": "Elbrus", "name_ru": "Эльбрус", "name_tr": "Elbruz Dağı", "name_local": "Эльбрус"},
    "ru_pk_dykhtau": {"name_en": "Dykh-Tau", "name_ru": "Дыхтау", "name_tr": "Dıhtau", "name_local": "Дыхтау"},
    "ru_pk_shkhara": {"name_en": "Shkhara", "name_ru": "Шхара", "name_tr": "Şhara", "name_local": "Шхара"},
    "ru_pk_koshtantau": {"name_en": "Koshtan-Tau", "name_ru": "Коштантау", "name_tr": "Koştantau", "name_local": "Коштантау"},
    "ru_pk_kazbek": {"name_en": "Kazbek", "name_ru": "Казбек", "name_tr": "Kazbek Dağı", "name_local": "Казбек"},
    "ru_pk_kluchevskaya": {"name_en": "Klyuchevskaya Sopka", "name_ru": "Ключевская Сопка", "name_tr": "Klyuçevskaya Sopka", "name_local": "Ключевская Сопка"},
    "ru_pk_belukha": {"name_en": "Belukha", "name_ru": "Белуха", "name_tr": "Beluça", "name_local": "Белуха"},
    "ru_pk_bazarduzu": {"name_en": "Bazardüzü", "name_ru": "Базардюзю", "name_tr": "Bazardüzü", "name_local": "Базардюзю"},
    "ru_pk_dombai": {"name_en": "Dombai-Ulgen", "name_ru": "Домбай-Ульген", "name_tr": "Dombay-Ülgen", "name_local": "Домбай-Ульген"},
    "ru_pk_koryaksky": {"name_en": "Koryaksky", "name_ru": "Корякская сопка", "name_tr": "Koryak Yanardağı", "name_local": "Корякская сопка"},
    "ru_pk_avachinsky": {"name_en": "Avachinsky", "name_ru": "Авачинская сопка", "name_tr": "Avaça Yanardağı", "name_local": "Авачинская сопка"},
    "ru_pk_fisht": {"name_en": "Fisht", "name_ru": "Фишт", "name_tr": "Fişt Dağı", "name_local": "Фишт"},
    "ru_pk_narodnaya": {"name_en": "Mount Narodnaya", "name_ru": "Народная", "name_tr": "Narodnaya Dağı", "name_local": "Народная"},
    "ru_pk_manaraga": {"name_en": "Manaraga", "name_ru": "Манарага", "name_tr": "Manaraga", "name_local": "Манарага"},
    "ru_pk_yamantau": {"name_en": "Yamantau", "name_ru": "Ямантау", "name_tr": "Yamantau", "name_local": "Ямантау"},
    "ru_pk_iremel": {"name_en": "Bolshoy Iremel", "name_ru": "Большой Иремель", "name_tr": "Büyük İremel", "name_local": "Большой Иремель"},
    "ru_pk_romankosh": {"name_en": "Roman-Kosh", "name_ru": "Роман-Кош", "name_tr": "Roman-Koş", "name_local": "Роман-Кош"},
    "ru_pk_aipetri": {"name_en": "Ai-Petri", "name_ru": "Ай-Петри", "name_tr": "Ay-Petri", "name_local": "Ай-Петри"},
    "ru_pk_yudyvumchorr": {"name_en": "Yudyvumchorr", "name_ru": "Юдычвумчорр", "name_tr": "Yudıçvumçorr", "name_local": "Юдычвумчорр"},
    "ru_pk_pidan": {"name_en": "Livadiyskaya (Pidan)", "name_ru": "Ливадийская (Пидан)", "name_tr": "Livadiyskaya (Pidan)", "name_local": "Ливадийская (Пидан)"},
    # Armenia, Azerbaijan & Central Asia
    "am_aragats": {"name_en": "Mount Aragats", "name_ru": "Арагац", "name_tr": "Alagöz Dağı", "name_local": "Արագած"},
    "am_kaputjugh": {"name_en": "Kaputjugh", "name_ru": "Капутджух", "name_tr": "Kapıcık", "name_local": "Կապուտջուղ"},
    "az_shahdag": {"name_en": "Shahdag", "name_ru": "Шахдаг", "name_tr": "Şahdağ", "name_local": "Şahdağ"},
    "az_bazarduzu": {"name_en": "Bazardüzü", "name_ru": "Базардюзю", "name_tr": "Bazardüzü", "name_local": "Bazardüzü"},
    "kg_pobeda": {"name_en": "Jengish Chokusu", "name_ru": "Пик Победы", "name_tr": "Zafer Doruğu", "name_local": "Жеңиш чокусу"},
    "kg_lenin": {"name_en": "Lenin Peak", "name_ru": "Пик Ленина", "name_tr": "İbn-i Sina Zirvesi", "name_local": "Пик Ленина"},
    "kg_khantengri": {"name_en": "Khan Tengri", "name_ru": "Хан-Тенгри", "name_tr": "Han Tengri", "name_local": "Хан-Теңири"},
    "kz_talgar": {"name_en": "Talgar Peak", "name_ru": "Пик Талгар", "name_tr": "Talgar Zirvesi", "name_local": "Талғар шыңы"},
    "kz_belukha": {"name_en": "Belukha", "name_ru": "Белуха", "name_tr": "Beluça", "name_local": "Мұзтау"},
    "tj_somoni": {"name_en": "Ismoil Somoni Peak", "name_ru": "Пик Исмоила Сомони", "name_tr": "İsmail Samani Zirvesi", "name_local": "Қуллаи Исмоили Сомонӣ"},
    "tj_korzhenevskaya": {"name_en": "Korzhenevskaya Peak", "name_ru": "Пик Корженевской", "name_tr": "Korjenevskaya Zirvesi", "name_local": "Қуллаи Корженевская"},
    "tj_chimtarga": {"name_en": "Chimtarga", "name_ru": "Чимтарга", "name_tr": "Çimtarga", "name_local": "Чимтарға"},
    # Alps & Europe
    "gr_olympus": {"name_en": "Mount Olympus", "name_ru": "Олимп", "name_tr": "Olimpos Dağı", "name_local": "Όλυμπος"},
    "gr_psiloritis": {"name_en": "Psiloritis (Mount Ida)", "name_ru": "Псилоритис (Ида)", "name_tr": "İda Dağı (Girit)", "name_local": "Ψηλορείτης"},
    "cy_olympos": {"name_en": "Mount Olympus (Cyprus)", "name_ru": "Олимбос", "name_tr": "Olimpos Tepesi", "name_local": "Όλυμπος"},
    "alps_mont_blanc": {"name_en": "Mont Blanc", "name_ru": "Монблан", "name_tr": "Mont Blanc", "name_local": "Mont Blanc"},
    "alps_monte_rosa": {"name_en": "Monte Rosa (Dufourspitze)", "name_ru": "Монте-Роза (Дюфур)", "name_tr": "Monte Rosa", "name_local": "Dufourspitze"},
    "alps_matterhorn": {"name_en": "Matterhorn", "name_ru": "Маттерхорн", "name_tr": "Matterhorn", "name_local": "Matterhorn"},
    "alps_jungfrau": {"name_en": "Jungfrau", "name_ru": "Юнгфрау", "name_tr": "Jungfrau", "name_local": "Jungfrau"},
    "alps_eiger": {"name_en": "Eiger", "name_ru": "Эйгер", "name_tr": "Eiger", "name_local": "Eiger"},
    "alps_marmolada": {"name_en": "Marmolada", "name_ru": "Мармолада", "name_tr": "Marmolada", "name_local": "Marmolada"},
    "at_grossglockner": {"name_en": "Großglockner", "name_ru": "Гросглоккнер", "name_tr": "Großglockner", "name_local": "Großglockner"},
    "at_wildspitze": {"name_en": "Wildspitze", "name_ru": "Вильдшпитце", "name_tr": "Wildspitze", "name_local": "Wildspitze"},
    "me_bobotov_kuk": {"name_en": "Bobotov Kuk", "name_ru": "Боботов-Кук", "name_tr": "Bobotov Kuk", "name_local": "Bobotov Kuk"},
    "bg_musala": {"name_en": "Musala", "name_ru": "Мусала", "name_tr": "Musala", "name_local": "Мусала"},
    "bg_vihren": {"name_en": "Vihren", "name_ru": "Вихрен", "name_tr": "Vihren", "name_local": "Вихрен"},
    "no_galdhopiggen": {"name_en": "Galdhøpiggen", "name_ru": "Галлхёпигген", "name_tr": "Galdhøpiggen", "name_local": "Galdhøpiggen"},
    "no_glittertind": {"name_en": "Glittertind", "name_ru": "Глиттертинд", "name_tr": "Glittertind", "name_local": "Glittertind"},
    "se_kebnekaise": {"name_en": "Kebnekaise", "name_ru": "Кебнекайсе", "name_tr": "Kebnekaise", "name_local": "Kebnekaise"},
    "fi_yllas": {"name_en": "Yllästunturi", "name_ru": "Юллястунтури", "name_tr": "Yllästunturi", "name_local": "Yllästunturi"},
    "fi_taivaskero": {"name_en": "Taivaskero", "name_ru": "Тайваскеро", "name_tr": "Taivaskero", "name_local": "Taivaskero"},
    "sk_gerlachovsky": {"name_en": "Gerlachovský štít", "name_ru": "Герлаховски-Штит", "name_tr": "Gerlachovský štít", "name_local": "Gerlachovský štít"},
    "sk_rysy": {"name_en": "Rysy", "name_ru": "Рысы", "name_tr": "Rysy", "name_local": "Rysy"},
    "es_aneto": {"name_en": "Pico de Aneto", "name_ru": "Ането", "name_tr": "Pico de Aneto", "name_local": "Pico de Aneto"},
    "es_monte_perdido": {"name_en": "Monte Perdido", "name_ru": "Монте-Пердидо", "name_tr": "Monte Perdido", "name_local": "Monte Perdido"},
    "uk_ben_nevis": {"name_en": "Ben Nevis", "name_ru": "Бен-Невис", "name_tr": "Ben Nevis", "name_local": "Beinn Nibheis"},
    "uk_buachaille": {"name_en": "Buachaille Etive Mòr", "name_ru": "Бьюхайль-Этив-Мор", "name_tr": "Buachaille Etive Mòr"},
    "ie_carrauntoohil": {"name_en": "Carrauntoohil", "name_ru": "Каррантуилл", "name_tr": "Carrauntoohil", "name_local": "Corrán Tuathail"},
    "ie_brandon": {"name_en": "Mount Brandon", "name_ru": "Брандон", "name_tr": "Mount Brandon", "name_local": "Cnoc Bréanainn"},
    "is_hvannadalshnukur": {"name_en": "Hvannadalshnúkur", "name_ru": "Хваннадальсхнукюр", "name_tr": "Hvannadalshnúkur"},
    "ro_moldoveanu": {"name_en": "Moldoveanu", "name_ru": "Молдовяну", "name_tr": "Moldoveanu", "name_local": "Vârful Moldoveanu"},
    "ro_omu": {"name_en": "Vârful Omu", "name_ru": "Ому", "name_tr": "Omu Zirvesi", "name_local": "Vârful Omu"},
    "pt_pico_ruivo": {"name_en": "Pico Ruivo", "name_ru": "Пику-Руйву", "name_tr": "Pico Ruivo", "name_local": "Pico Ruivo"},
    "pt_torre": {"name_en": "Torre", "name_ru": "Торре", "name_tr": "Torre"},
    # Himalayas, Karakoram, China & Asia
    "np_everest": {"name_en": "Mount Everest", "name_ru": "Эверест", "name_tr": "Everest Dağı", "name_local": "Sagarmatha"},
    "np_lhotse": {"name_en": "Lhotse", "name_ru": "Лхоцзе", "name_tr": "Lhotse"},
    "np_makalu": {"name_en": "Makalu", "name_ru": "Макалу", "name_tr": "Makalu"},
    "np_cho_oyu": {"name_en": "Cho Oyu", "name_ru": "Чо-Ойю", "name_tr": "Cho Oyu"},
    "np_manaslu": {"name_en": "Manaslu", "name_ru": "Манаслу", "name_tr": "Manaslu"},
    "np_dhaulagiri": {"name_en": "Dhaulagiri", "name_ru": "Дхаулагири", "name_tr": "Dhaulagiri"},
    "np_annapurna": {"name_en": "Annapurna I", "name_ru": "Аннапурна", "name_tr": "Annapurna"},
    "np_machapuchare": {"name_en": "Machapuchare", "name_ru": "Мачапучаре", "name_tr": "Machapuchare"},
    "np_ama_dablam": {"name_en": "Ama Dablam", "name_ru": "Ама-Даблам", "name_tr": "Ama Dablam"},
    "pk_k2": {"name_en": "K2", "name_ru": "Чогори", "name_tr": "K2 Dağı"},
    "pk_broad_peak": {"name_en": "Broad Peak", "name_ru": "Броуд-Пик", "name_tr": "Broad Peak"},
    "in_stok_kangri": {"name_en": "Stok Kangri", "name_ru": "Сток-Кангри", "name_tr": "Stok Kangri"},
    "cn_gongga": {"name_en": "Mount Gongga", "name_ru": "Гунгашань", "name_tr": "Gongga Dağı", "name_local": "贡嘎山"},
    "cn_yulong": {"name_en": "Jade Dragon Snow Mountain", "name_ru": "Юйлунсюэшань", "name_tr": "Yeşim Ejderha Kar Dağı", "name_local": "玉龙雪山"},
    "ir_damavand": {"name_en": "Mount Damavand", "name_ru": "Демавенд", "name_tr": "Demavend Dağı", "name_local": "دماوند"},
    "ir_alam_kuh": {"name_en": "Alam-Kuh", "name_ru": "Алам-Кух", "name_tr": "Alemkuh", "name_local": "علم‌کوه"},
    "ir_tochal": {"name_en": "Tochal", "name_ru": "Точал", "name_tr": "Toçal", "name_local": "توچال"},
    "jp_fuji": {"name_en": "Mount Fuji", "name_ru": "Фудзияма", "name_tr": "Fuji Dağı", "name_local": "富士山"},
    "jp_yarigatake": {"name_en": "Yarigatake", "name_ru": "Яригатаке", "name_tr": "Yarigatake", "name_local": "槍ヶ岳"},
    "jp_okuhotaka": {"name_en": "Okuhotaka", "name_ru": "Окухотака", "name_tr": "Okuhotaka", "name_local": "奥穂高岳"},
    "tw_yushan": {"name_en": "Yushan", "name_ru": "Юйшань", "name_tr": "Yushan", "name_local": "玉山"},
    "tw_xueshan": {"name_en": "Xueshan", "name_ru": "Сюэшань", "name_tr": "Xueshan", "name_local": "雪山"},
    "kr_seoraksan": {"name_en": "Seoraksan", "name_ru": "Сораксан", "name_tr": "Seoraksan", "name_local": "대청봉"},
    "id_semeru": {"name_en": "Mount Semeru", "name_ru": "Семеру", "name_tr": "Semeru Dağı", "name_local": "Gunung Semeru"},
    "id_rinjani": {"name_en": "Mount Rinjani", "name_ru": "Ринджани", "name_tr": "Rinjani Dağı", "name_local": "Gunung Rinjani"},
    "id_agung": {"name_en": "Mount Agung", "name_ru": "Агунг", "name_tr": "Agung Dağı", "name_local": "Gunung Agung"},
    "lk_pidurutalagala": {"name_en": "Pidurutalagala", "name_ru": "Пидуруталагала", "name_tr": "Pidurutalagala"},
    "lk_adams_peak": {"name_en": "Adam's Peak", "name_ru": "Пик Адама", "name_tr": "Adem Tepesi", "name_local": "Sri Pada"},
    "vn_fansipan": {"name_en": "Fansipan", "name_ru": "Фаншипан", "name_tr": "Fansipan", "name_local": "Phan Xi Păng"},
    # Africa & Oceania
    "ma_toubkal": {"name_en": "Jbel Toubkal", "name_ru": "Тубкаль", "name_tr": "Tubkal Dağı", "name_local": "جبل توبقال"},
    "tz_kilimanjaro": {"name_en": "Kilimanjaro", "name_ru": "Килиманджаро", "name_tr": "Kilimanjaro Dağı"},
    "tz_meru": {"name_en": "Mount Meru", "name_ru": "Меру", "name_tr": "Meru Dağı"},
    "ke_kenya": {"name_en": "Mount Kenya", "name_ru": "Кения", "name_tr": "Kenya Dağı"},
    "za_thabana": {"name_en": "Thabana Ntlenyana", "name_ru": "Табана-Нтленьяна", "name_tr": "Thabana Ntlenyana"},
    "et_ras_dashen": {"name_en": "Ras Dashen", "name_ru": "Рас-Дашэн", "name_tr": "Ras Daşen"},
    "nz_aoraki": {"name_en": "Aoraki / Mount Cook", "name_ru": "Гора Кука (Аораки)", "name_tr": "Cook Dağı"},
    # Americas
    "us_whitney": {"name_en": "Mount Whitney", "name_ru": "Уитни", "name_tr": "Whitney Dağı"},
    "us_half_dome": {"name_en": "Half Dome", "name_ru": "Хаф-Доум", "name_tr": "Half Dome"},
    "us_elbert": {"name_en": "Mount Elbert", "name_ru": "Элберт", "name_tr": "Elbert Dağı"},
    "us_longs_peak": {"name_en": "Longs Peak", "name_ru": "Лонгс-Пик", "name_tr": "Longs Peak"},
    "ca_robson": {"name_en": "Mount Robson", "name_ru": "Робсон", "name_tr": "Robson Dağı"},
    "ca_temple": {"name_en": "Mount Temple", "name_ru": "Темпл", "name_tr": "Temple Dağı"},
    "mx_orizaba": {"name_en": "Pico de Orizaba", "name_ru": "Орисаба", "name_tr": "Orizaba Yanardağı"},
    "mx_popocatepetl": {"name_en": "Popocatépetl", "name_ru": "Попокатепетль", "name_tr": "Popocatépetl"},
    "mx_iztaccihuatl": {"name_en": "Iztaccíhuatl", "name_ru": "Истаксиуатль", "name_tr": "Iztaccíhuatl"},
    "co_cristobal_colon": {"name_en": "Pico Cristóbal Colón", "name_ru": "Пико-Кристобаль-Колон", "name_tr": "Pico Cristóbal Colón"},
    "ec_chimborazo": {"name_en": "Chimborazo", "name_ru": "Чимборасо", "name_tr": "Chimborazo"},
    "ec_cotopaxi": {"name_en": "Cotopaxi", "name_ru": "Котопахи", "name_tr": "Cotopaxi"},
    "ec_antisana": {"name_en": "Antisana", "name_ru": "Антисана", "name_tr": "Antisana"},
    "pe_huascaran": {"name_en": "Huascarán", "name_ru": "Уаскаран", "name_tr": "Huascarán"},
    "pe_alpamayo": {"name_en": "Alpamayo", "name_ru": "Альпамайо", "name_tr": "Alpamayo"},
    "pe_ausangate": {"name_en": "Ausangate", "name_ru": "Аусанграте", "name_tr": "Ausangate"},
    "pe_salkantay": {"name_en": "Salkantay", "name_ru": "Салкантай", "name_tr": "Salkantay"},
    "bo_illimani": {"name_en": "Nevado Illimani", "name_ru": "Ильимани", "name_tr": "Illimani"},
    "bo_huayna_potosi": {"name_en": "Huayna Potosí", "name_ru": "Уайна-Потоси", "name_tr": "Huayna Potosí"},
    "ar_fitz_roy": {"name_en": "Monte Fitz Roy", "name_ru": "Фицрой", "name_tr": "Fitz Roy Dağı"},
    "ar_cerro_torre": {"name_en": "Cerro Torre", "name_ru": "Серро-Торре", "name_tr": "Cerro Torre"},
    "cl_paine_grande": {"name_en": "Paine Grande", "name_ru": "Пайне-Гранде", "name_tr": "Paine Grande"},
}

