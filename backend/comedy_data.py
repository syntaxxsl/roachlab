"""RoachLab v2 — Türkçe böcek/mutfak komedi içerik havuzları.

Seed ve simülasyon motoru bu gerçekçi verilerden beslenir.
"""
from __future__ import annotations

import random

PATTERNS = [
    {
        "name": "Ton Kırılması",
        "slug": "ton_kirilmasi",
        "category": "comedy_mechanic",
        "description": "Sakin, neredeyse belgesel ciddiyetinde bir giriş; sonra absürt bir kırılma. İzleyiciyi 'bu ciddi mi?' diye tutar.",
        "weight_score": 8.6,
        "cooldown_hours": 12,
    },
    {
        "name": "Ters Köşe",
        "slug": "ters_kose",
        "category": "comedy_mechanic",
        "description": "Beklenen tepkinin tam tersini yapan karakter. Korku yerine sevgi, kaçış yerine kuyruk sallama.",
        "weight_score": 8.1,
        "cooldown_hours": 10,
    },
    {
        "name": "Sert Çıkış",
        "slug": "sert_cikis",
        "category": "comedy_mechanic",
        "description": "Diyaloğun ortasında konuyu bırakıp fiziksel olarak sahneden çıkma. Kesme ile bitirilir, loop'a uygundur.",
        "weight_score": 7.4,
        "cooldown_hours": 16,
    },
    {
        "name": "Absürt İkna",
        "slug": "absurt_ikna",
        "category": "comedy_mechanic",
        "description": "Tamamen mantıksız bir iddiayı aşırı kendinden emin bir dille savunma. 'Aslında...' ile başlar.",
        "weight_score": 8.9,
        "cooldown_hours": 8,
    },
    {
        "name": "Kendi Kendini Baltalama",
        "slug": "kendi_kendini_baltalama",
        "category": "loop_pattern",
        "description": "Karakterin kendi planını kendi ağzıyla çürütmesi; son cümle ilk kareye bağlanır, izlenme döngüsü yaratır.",
        "weight_score": 9.2,
        "cooldown_hours": 14,
    },
    {
        "name": "Sahte Jargon",
        "slug": "sahte_jargon",
        "category": "comment_bait",
        "description": "Uydurma kurumsal/teknik terimlerle böcek hayatını açıklama. Yorumlarda 'bunu işyerimde duydum' patlatır.",
        "weight_score": 7.9,
        "cooldown_hours": 12,
    },
    {
        "name": "Pasif Agresif",
        "slug": "pasif_agresif",
        "category": "comment_bait",
        "description": "Kızgınlığı çay/kahve ikramı altında gizleme. 'Bir şey değil' diyen ama kırılmış böcek.",
        "weight_score": 8.4,
        "cooldown_hours": 10,
    },
    {
        "name": "Sessiz Montaj",
        "slug": "sessiz_montaj",
        "category": "loop_pattern",
        "description": "Sadece SFX ve mimiklerle anlatılan, altyazıyla taşınan 8 saniyelik montaj kurgusu.",
        "weight_score": 6.8,
        "cooldown_hours": 24,
    },
]

CHARACTERS = [
    {
        "name": "Bıyıklı Huysuz Kıdemli",
        "archetype_role": "lead",
        "tone_style": "Yorgun ama kendinden emin, eski günlerin bekçisi. Kısa, kesik cümleler.",
        "catchphrase_style": "Cümleye 'Oğlum...' diye başlar, sonunu 'ben o zamanları bilirim' diye bağlar.",
        "visual_prompt_lock": "anthropomorphic brown cockroach, thick black curly mustache, half-lidded annoyed eyes, worn leather vest, standing upright in a dark midnight kitchen, cinematic rim lighting, 9:16 macro photography",
        "voice": "Kadife kızgın, 0.9 tempo",
        "expressions": ["nötr", "sinirli", "şaşkın", "sinsi"],
    },
    {
        "name": "Şaşkın Çömez",
        "archetype_role": "foil",
        "tone_style": "Her cümle soru işaretiyle biter. Heyecanlı, aşırı naif.",
        "catchphrase_style": "'Ama abi... yani... şimdi biz kötü mü olduk?'",
        "visual_prompt_lock": "small cute borderline cartoon cockroach, oversized round eyes, tiny antennae drooping, dorsal backpack, soft blue kitchen night light, macro cinematic 9:16",
        "voice": "İnce, tiz ve hızlı, 1.15 tempo",
        "expressions": ["nötr", "sinirli", "şaşkın", "sinsi"],
    },
    {
        "name": "Gözlüklü Komplocu",
        "archetype_role": "third",
        "tone_style": "Fısıltıyla konuşur, her şeyi bir komploya bağlar. Kanıt olarak 'prizdeki o ses'i gösterir.",
        "catchphrase_style": "'Tesadüf mü? Hiç sanmam...'",
        "visual_prompt_lock": "thin cockroach with round wire glasses, tiny tin foil hat, notebook under arm, conspiratorial expression, bathroom drain background, teal-green night lighting, macro cinematic 9:16",
        "voice": "Fısıltılı, gizemli, 0.85 tempo",
        "expressions": ["nötr", "sinirli", "şaşkın", "sinsi"],
    },
    {
        "name": "Fit Mutfak Müdürü",
        "archetype_role": "foil",
        "tone_style": "Sürekli verimlilik konuşur, her şeyi KPI'ya bağlar. Spor salonundan çıkmış gibi.",
        "catchphrase_style": "'Bu bir zaman yönetimi problemi kardeşim.'",
        "visual_prompt_lock": "athletic cockroach with tiny whistle around neck, clipboard, headband, confident stance on refrigerator top, cold blue lighting, cinematic macro 9:16",
        "voice": "Enerjik, proje yöneticisi tonu",
        "expressions": ["nötr", "sinirli", "şaşkın", "sinsi"],
    },
    {
        "name": "Dramatik Nine",
        "archetype_role": "third",
        "tone_style": "Her şeyi trajediye çevirir, elinde sürekli bir mendil vardır.",
        "catchphrase_style": "'Ben bu evde kimseye yük olmadım ama...'",
        "visual_prompt_lock": "elderly cockroach with lace headscarf, holding tiny handkerchief, dramatic teary eyes, dim kitchen cabinet background, warm candle light, cinematic macro 9:16",
        "voice": "Titrek, duygusal, 0.78 tempo",
        "expressions": ["nötr", "sinirli", "şaşkın", "sinsi"],
    },
]

ENVIRONMENTS = [
    {
        "name": "Gece Yarısı Mutfak Tezgahı",
        "visual_prompt_lock": "midnight kitchen countertop, crumbs, a single warm under-cabinet light, stainless steel reflections, macro shallow depth of field, 9:16",
        "lighting_style": "Tek tezgah altı sıcak LED + mavi ay ışığı kontrastı",
        "ambient_sfx": "buzdolabı vızıltısı, uzak trafik, saat tıkırtısı",
    },
    {
        "name": "Banyo Gideri",
        "visual_prompt_lock": "bathroom drain rim, wet porcelain, green-tinted night light, steam, extreme macro, 9:16",
        "lighting_style": "Yeşil-turkuaz gece lambası, ıslak yansımalar",
        "ambient_sfx": "damlayan su, gider yankısı, havalandırma uğultusu",
    },
    {
        "name": "Buzdolabı Altı",
        "visual_prompt_lock": "under a refrigerator, dust bunnies, warm compressor glow, crumbs and lost coins, macro cinematic 9:16",
        "lighting_style": "Kompresörden gelen titreşen amber ışık",
        "ambient_sfx": "kompresör hum, uzak televizyon, düşen kırıntı sesi",
    },
    {
        "name": "Priz Dibi (Gece Yarısı)",
        "visual_prompt_lock": "below a wall power outlet at midnight, cable shadows, dust, faint green standby LED, macro thriller lighting 9:16",
        "lighting_style": "Standby LED yeşili + koridor ışığı sızıntısı",
        "ambient_sfx": "elektrik cızırtısı, duvar içi tıkırtı, uzak horlama",
    },
    {
        "name": "Kiler Rafı",
        "visual_prompt_lock": "dark pantry shelf, old jars, flour dust in a beam of light, macro cinematic 9:16",
        "lighting_style": "Kapı aralığından gelen tozlu huzme",
        "ambient_sfx": "kavanoz tıkırtısı, uzak radyo, toz hışırtısı",
    },
]

SERIES = [
    {
        "title": "Tezgah Altı Protokolü",
        "premise": "Kıdemli Bıyıklı, çömezine hayatta kalmayı öğretmeye çalışırken her ders absürt bir felakete dönüşür.",
        "target_episodes": 24,
        "current_episode": 7,
    },
    {
        "title": "Giderin Sırrı",
        "premise": "Gözlüklü Komplocu, banyo giderindeki yankının insanlardan değil 'sistemden' geldiğini kanıtlamaya çalışır.",
        "target_episodes": 16,
        "current_episode": 4,
    },
    {
        "title": "Buzdolabı Altı Sakinleri",
        "premise": "Buzdolabı altında kaybolan eşyaların peşine düşen üç böcek, her bölümde yeni bir 'medeniyet' bulur.",
        "target_episodes": 20,
        "current_episode": 3,
    },
]

IDEAS = [
    "Bıyıklı, buzdolabı altında üç yıl önce düşen cipsi bulur ve onu aile mirası ilan eder.",
    "Şaşkın Çömez, giderden gelen sesi ev sahibi sanıp kira pazarlığına oturur.",
    "Gözlüklü Komplocu, prizdeki standby ışığının böcekleri izleyen bir kamera olduğunu iddia eder.",
    "Bıyıklı, gece yarısı tezgahta bulunan tek makarna tanesiyle duygusal bir veda sahnesi çeker.",
    "Çömez, insan korkusuna çözüm bulmak için dev bir spor ayakkabısının içine girer.",
    "Terlik alarmı çalınca üç böcek, en iyi saklanma yeri için kapışır.",
    "Bıyıklı yeni yıl kararı olarak 'insanlara görünmeden yaşamak' açıklar, iki saniye sonra prizden çıkar.",
    "Komplocu, mutfaktaki sarımsağın aslında bir dinleme cihazı olduğunu 'kanıtlar'.",
    "Çömez ilk kez gündüz dışarı çıkar ve güneş diye bir şey olduğunu keşfeder.",
    "Bıyıklı, düşen kırıntıyı kurtarmak için 12 saniyelik aksiyon filmi çeker.",
    "Üç böcek, insan uyurken kumandayla kanal değiştirip kendi reklamlarını yayınlar.",
    "Bıyıklı, banyo giderindeki yankıyı 'evrenin mesajı' sanır ve cevap yazmaya karar verir.",
    "Fit Mutfak Müdürü, kırıntı toplama işini sprintboard'a taşır; ekip aç kalır.",
    "Dramatik Nine, tezgahın üstünde kalan bir çay bardağını 'terk edilmiş yuva' diye anlatır.",
    "Bıyıklı, çömeze 'insan sesi taklidi' öğretir; sonuç bir kediyi çağırır.",
    "Gözlüklü Komplocu, buzdolabı magnetlerinin bir iletişim ağı olduğunu çözer.",
]

HOOKS = {
    "ton_kirilmasi": [
        "Sakin olun. Bu gece hiçbir şey olmayacak...",
        "Belgesel sesi: Doğanın en sakin canlısı, evin en sessiz köşesinde...",
        "Her şey plana uygundu. Tam olarak iki saniye boyunca.",
    ],
    "ters_kose": [
        "İnsan bizi görünce kaçar sanıyorsanız, yanılıyorsunuz.",
        "Terlik gördüğünde kaçmayan tek böcek...",
        "Ben kalabalıktan korkmam. Sadece... kalabalık beni sevmiyor.",
    ],
    "sert_cikis": [
        "Bu iş bitti. Ben gidiyorum.",
        "Tamam. Konuşmayacağım. Ama gideceğim.",
        "Bir dakika... hayır. Hiçbir şey söylemiyorum.",
    ],
    "absurt_ikna": [
        "Aslında prizler bizi izlemiyor. Biz prizleri izliyoruz.",
        "Bak, mantıklı düşün: neden buzdolabı hep aynı sesi çıkarıyor?",
        "Yer çekimi bir yalan. Sadece zemin bize yakın.",
    ],
    "kendi_kendini_baltalama": [
        "Plan kusursuz: çık, al, dön. Tabii ki kimse beni görmezse.",
        "Bu gece kesinlikle insanlara görünmeyeceğim. Kesinlikle.",
        "Tek yapmam gereken sessiz olmak. Sessiz. SESSİZ!",
    ],
    "sahte_jargon": [
        "Bu bir kırıntı değil, optimize edilmemiş bir kaynak.",
        "Ekip olarak 'karanlıkta senkronizasyon' moduna geçiyoruz.",
        "Buradaki asıl problem, çok katmanlı tezgah mimarisi.",
    ],
    "pasif_agresif": [
        "Yok, ben bir şey demiyorum. Çayını iç.",
        "Sorun değil. Ben zaten görünmezim.",
        "Sen bilirsin. Ben sadece üç yıldır buradayım.",
    ],
    "sessiz_montaj": [
        "(sadece kirpik sesi)",
        "…",
        "(uzaktan gelen terlik sesi)",
    ],
}

CAPTIONS = [
    "Bu kadar sessiz olması normal mi? 🪳",
    "3 yıl sonra gelen kırıntı: bir aile dramı.",
    "Böceklerin de toplantısı var, sadece siz görmüyorsunuz.",
    "Terlik sesi duyan böceklerin ortak travması.",
    "Priz dibinde yaşayan komplo teorisyeni.",
    "Buzdolabı altındaki medeniyet sonunda konuştu.",
    "Gece 3'te tezgahta olanlar burada kalır.",
    "Bu video ekstra kırıntı içerir.",
]

SFX_POOL = [
    {"name": "terlik_uzaktan", "label": "Uzak terlik sesi", "icon": "footprints"},
    {"name": "buzdolabi_hum", "label": "Buzdolabı vızıltısı", "icon": "refrigerator"},
    {"name": "bip_sansur", "label": "Sansür bip", "icon": "volume-x"},
    {"name": "damla", "label": "Gider damlası", "icon": "droplets"},
    {"name": "elektrik_cizirti", "label": "Elektrik cızırtısı", "icon": "zap"},
    {"name": "kayma", "label": "Kırıntı kayması", "icon": "move"},
    {"name": "dramatik_giris", "label": "Dramatik giriş", "icon": "music"},
    {"name": "kapi_gicirti", "label": "Kapı gıcırtısı", "icon": "door-open"},
]

RADAR_SEEDS = [
    {
        "platform": "tiktok",
        "creator_handle": "@mutfakdabirisivarik",
        "caption_text": "Gece 3'te mutfakta bir şey gördüm ve asla anlatmayacağım",
        "transcript_or_hook": "Kamerayı açar açmaz 'sakin ol' diyor, 2. saniyede terlik geliyor.",
        "views": 4_820_000,
        "likes": 612_000,
        "comments": 18_400,
        "shares": 92_000,
        "velocity_score": 3.4,
        "detected_mechanic": "ton_kirilmasi",
        "is_trending_sound": True,
    },
    {
        "platform": "tiktok",
        "creator_handle": "@gecekebekcisi",
        "caption_text": "Böceklerin toplantısını basmak",
        "transcript_or_hook": "Kedi kameraya bakıp 'toplantı var' diyor, arkada üç böcek kaçıyor.",
        "views": 2_150_000,
        "likes": 280_000,
        "comments": 7_900,
        "shares": 34_000,
        "velocity_score": 2.6,
        "detected_mechanic": "ters_kose",
        "is_trending_sound": False,
    },
    {
        "platform": "instagram_reels",
        "creator_handle": "@kucukdunyam",
        "caption_text": "Prizde bir şey var diyen komplocu dayı",
        "transcript_or_hook": "Dayı fısıltıyla 'bu priz bizi dinliyor' diyor, prize takılan cihaz bip sesi çıkarıyor.",
        "views": 980_000,
        "likes": 74_000,
        "comments": 12_300,
        "shares": 15_000,
        "velocity_score": 2.1,
        "detected_mechanic": "absurt_ikna",
        "is_trending_sound": True,
    },
    {
        "platform": "youtube_shorts",
        "creator_handle": "@belgeselvari",
        "caption_text": "Doğanın en sessiz avcısı: buzdolabı altı",
        "transcript_or_hook": "Belgesel anlatıcısı tonunda açılış, sonra böcek dans ediyor.",
        "views": 1_640_000,
        "likes": 120_000,
        "comments": 4_100,
        "shares": 22_000,
        "velocity_score": 1.8,
        "detected_mechanic": "sahte_jargon",
        "is_trending_sound": False,
    },
    {
        "platform": "tiktok",
        "creator_handle": "@terlikvakasi",
        "caption_text": "Her evde olan o an",
        "transcript_or_hook": "Terlik kalkar, böcek kaçar, müzik kesilir; loop'a dönüyor.",
        "views": 7_400_000,
        "likes": 1_100_000,
        "comments": 25_000,
        "shares": 190_000,
        "velocity_score": 3.9,
        "detected_mechanic": "kendi_kendini_baltalama",
        "is_trending_sound": True,
    },
    {
        "platform": "instagram_reels",
        "creator_handle": "@pasifagresifanne",
        "caption_text": "Ben bir şey demiyorum ama...",
        "transcript_or_hook": "Anne çay koyup 'sorun değil' diyor; müzik gerilim filmi gibi.",
        "views": 3_120_000,
        "likes": 410_000,
        "comments": 31_000,
        "shares": 44_000,
        "velocity_score": 2.9,
        "detected_mechanic": "pasif_agresif",
        "is_trending_sound": False,
    },
]

COMMENTS = [
    ("@ayse_ne_yapiyor", "Bıyıklı abi resmen benim eski ev arkadaşım 😭", 1840, "funny_quote"),
    ("@gece_kusu_34", "Böcek değil o, kiracı.", 1290, "funny_quote"),
    ("@mutfakbilimci", "Hangi kırıntı markası bu? Sponsor mu?", 540, "critique"),
    ("@dizi_bagimlisi", "Giderin Sırrı serisine devam lütfen, 5. bölüm nerede?", 3100, "series_request"),
    ("@oy_veren_izleyici", "Bıyıklı mı haklı komplocu mu? Ankete oy veriyorum: K", 870, "poll_vote"),
    ("@edebiyatci_böcek", "Bu diyalog yazarlığı tiyatroda yok.", 660, "debate"),
    ("@terlik_market", "Terlik sesi tam benim alarmım.", 430, "funny_quote"),
    ("@sadece_izleyici", "3. saniyede gülmekten düştüm, komşu geldi.", 1520, "funny_quote"),
    ("@global_roach", "Wait, is this Turkish kitchen lore? Need EN version.", 390, "series_request"),
    ("@pasif_like", "Videoyu 8 kere izledim hâlâ loop'ta sanıyorum.", 980, "debate"),
]

RISKY_WORDS = {
    "salak": "mizah dozu yüksek",
    "aptal": "aşağılayıcı ton",
    "gerizekalı": "aşağılayıcı ton",
    "dangalak": "hafif argo",
    "şerefsiz": "ağır hakaret",
    "orospu": "açık küfür",
    "siktir": "açık küfür",
    "amk": "kısaltma küfür",
    "piç": "açık küfür",
    "bok": "argo",
    "lan": "argo hitap",
    "kumar": "platform riski",
    "bahis": "platform riski",
    "uyuşturucu": "platform riski",
}

BACKUP_TITLES = [
    "Terlik Alarmı: Kısa Sürüm",
    "Tezgah Diplomasisi",
    "Giderde Bir Ses Var",
    "Kırıntı Krizi",
    "Priz Dibi Toplantısı",
]


def pick_hook(pattern_slug: str, rng: random.Random | None = None) -> str:
    rng = rng or random.Random()
    pool = HOOKS.get(pattern_slug) or HOOKS["ton_kirilmasi"]
    return rng.choice(pool)


def pick_idea(rng: random.Random | None = None) -> str:
    rng = rng or random.Random()
    return rng.choice(IDEAS)
