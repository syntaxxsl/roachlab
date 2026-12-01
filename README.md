# 🪳 RoachLab v2 — Pro Studio

Dikey (`9:16`) **böcek / mini-dünya** komedi skeçleri üreten, çoklu kanal yöneten, TikTok · Instagram Reels · YouTube Shorts'a yayınlayan ve izlenme / tutunma / yorum verisinden kendi kendine öğrenen **full-stack AI içerik fabrikası**.

Tek sunucu, tek komut. Harici API anahtarı olmadan da **tüm 8 sayfa** gerçekçi Türkçe veri ve simülasyon moduyla eksiksiz çalışır.

---

## Hızlı Başlangıç

```bash
# 1) Bağımlılıklar
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2) Ortam
cp .env.example .env               # anahtar girmek zorunlu değil

# 3) Frontend derle
cd frontend && npm ci && npm run build && cd ..

# 4) Tek sunucuda ayağa kaldır
python backend/server.py
# → http://localhost:8000        (API dokümanı: /docs)
```

> `python3 backend/server.py` **sistem Python'unda** bağımlılık yoksa çalışmaz; önce `pip install -r requirements.txt` (tercihen venv içinde) çalıştırın.

Frontend geliştirme modu (Vite HMR + `/api` proxy):

```bash
# terminal 1
python backend/server.py
# terminal 2
cd frontend && npm run dev        # → http://localhost:3000
```

---

## Mimari

| Katman | Teknoloji |
| --- | --- |
| Backend | FastAPI · Pydantic v2 · SQLAlchemy 2.0 (Async) · Alembic |
| Veritabanı | SQLite (WAL) varsayılan · `DATABASE_URL` ile PostgreSQL |
| Kuyruk / Retry | APScheduler · exponential backoff (1dk → 5dk → 15dk) · Dead-Letter |
| Canlı akış | SSE (`/api/events`) — render %, eleştirmen puanı, yayın adımları |
| Frontend | React 18 · Vite · Tailwind CSS · TanStack Query · Lucide |
| Tasarım | "Nocturnal Lab" — obsidian `#09090B`, asit yeşili `#A3E635`, amber, kızıl · Inter/Plus Jakarta Sans + JetBrains Mono |

```
backend/
  server.py            # API + statik frontend (0.0.0.0:PORT)
  config.py            # .env / ortam değişkenleri
  database.py          # async engine, WAL pragmaları, init_db
  models.py            # 13 tablo
  schemas.py           # Pydantic v2 şemaları
  routers/             # dashboard, channels, radar, universe, scripts,
                       # videos, schedule, analytics, settings, events, art
  services/            # llm, tts, video, tiktok, telegram, radar, critic,
                       # compliance, scheduler, studio, seed, json_healer, audit
  migrations/          # Alembic
frontend/
  src/pages/           # 8 sayfa
  src/components/      # Layout, SafeZonePreview, CommandPalette, ActivityDrawer, ui
data/                  # SQLite (WAL) dosyaları
```

### Veritabanı geçişi

```bash
# SQLite (varsayılan, WAL açık)
SQLITE_PATH=/var/data/roachlab.db

# PostgreSQL
DATABASE_URL=postgresql://user:pass@host:5432/roachlab
```

`postgres://` ve `postgresql://` URL'leri otomatik olarak `postgresql+asyncpg://` sürücüsüne çevrilir.

### Alembic

```bash
alembic upgrade head      # şemayı migration ile kur
alembic revision --autogenerate -m "değişiklik"
```

`init_db()` ilk açılışta `create_all` ile şemayı garanti eder; Alembic üretim ortamında sürümlü geçişler için hazırdır.

---

## Sayfalar

| Rota | Ne yapar |
| --- | --- |
| `/` **Komuta Merkezi** | Kanal seçici, günlük KPI'lar, sıradaki yayın geri sayımı, shadowban kalkanı, ROI, toplu üretim / radar taraması / metrik senkronu |
| `/radar` **Radar & Trend Hijack** | TikTok/Shorts/Reels kayıtları, trend sesler, tek tıkla "Böcek Dünyasına Uyarla" veya "Kalıba Dönüştür" |
| `/universe` **Evren & Kalıp Kasası** | 7 mizah mekaniği (ağırlık, soğuma, kara liste), karakter kasası (referans görseller + ses profili), mekanlar, mini seriler, lore |
| `/studio` **Pro Storyboard Stüdyosu** | `0–2 / 2–8 / 8–12 / 12–14s` kare editörü, Eleştirmen Ajanı, kanca skoru + A/B varyant, tempo, SFX, TikTok Safe-Zone 9:16 önizleme, compliance, render + kuyruk |
| `/media` **Medya & Derleme** | 9:16 klipler, SSE canlı render yüzdesi, yedek havuz, 60+ sn Creator Rewards derlemesi, klip başına maliyet |
| `/schedule` **Üretim Hattı** | Sürükle-bırak Kanban, günlük slot takvimi, `auto` / `approval_required`, Dead-Letter + tek tıkla Retry / Hemen Yayınla |
| `/analytics` **Algoritma & ROI** | `1h/6h/24h/72h` metrikleri, Gün × Saat ısı haritası, retention drop, A/B kanca kazananları, yorum madenciliği, Kazananı Çoğalt, 1000 izlenme maliyeti/geliri |
| `/settings` **Sistem** | Çoklu kanal CRUD, maskeli API anahtarları, servis durumu, zamanlayıcı işleri, audit log, seed / reset |

Masaüstünde `Cmd+K` / `Ctrl+K` komut paleti, sağdan açılan **Canlı Aktivite** çekmecesi; telefonda sabit alt navigasyon.

---

## Üretim & Öğrenme Motorları

- **Comedy Critic Agent** — her senaryoyu klişe, yavaş giriş ve tempo açısından `1–10` puanlar; `8.0` altındaysa revize edip nedenini yazar.
- **Kanca Skoru + A/B** — ilk 1.5 sn selamlama/yavaş giriş uyarısı; 3 keskin alternatif; tek tıkla uygula.
- **Lore & Callback** — yeni senaryoya önceki bölümlerin iç şakalarını enjekte eder.
- **Compliance Guard** — riskli/argo kelimeleri `[sfx: bip]` + sansürlü altyazıya çevirir; son 5 videoda ani düşüşte shadowban uyarısı ve hız kısıtı.
- **Batch Factory** — tek tıkla 14 bölümlük senaryo/kuyruk paketi.
- **60+ sn Derleme** — aynı serinin 5–6 klibini Creator Rewards derlemesine birleştirir.
- **Winner Multiplier** — 2x+ ivme yakalayan videodan devam bölümü / yoruma yanıt / kültürel çeviri üretir.
- **Self-Healing JSON** — bozuk LLM çıktısını onarır, olmazsa güvenli fallback döner.
- **Telegram Cep Komutanı** — hazır olduğunda bildirim; `[Onayla] / [Kancayı Değiştir] / [Yedek Havuza At]` aksiyonları. Token yoksa simülasyon logu.

## API anahtarları

`.env` ya da `/settings` → **API Köprüleri** (değerler maskeli saklanır):

| Değişken | Servis |
| --- | --- |
| `OPENAI_API_KEY`, `LLM_MODEL` | Senaryo & kanca üretimi |
| `ELEVENLABS_API_KEY` | Seslendirme |
| `VIDEO_API_KEY`, `VIDEO_PROVIDER` | Video render (`simulated`, `runway`, `veo`, `kling`) |
| `TIKTOK_ACCESS_TOKEN`, `TIKTOK_OPEN_ID` | Yayın |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Cep komutanı |

Hiçbiri girilmezse hat çökmez; tümü gerçekçi simülasyonla çalışır.

---

## Render Pro'ya Dağıtım

Kök dizindeki `render.yaml` hazırdır:

- **Build:** `pip install -r requirements.txt && cd frontend && npm ci && npm run build`
- **Start:** `python backend/server.py` (`PORT` ortamdan okunur)
- **Health:** `/api/health`
- **Disk:** `/var/data` → `SQLITE_PATH=/var/data/roachlab.db` (sıfır veri kaybı)

Render panelinden yalnızca kullanmak istediğiniz API anahtarlarını girin; gerisi simülasyon modunda kalır.

Frontend'i yeniden derledikten sonra `frontend/dist` tek sunucudan servis edilir; ayrı bir statik host gerekmez.
