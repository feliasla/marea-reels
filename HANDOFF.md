# HANDOFF · Marea Reels → plataforma multi-marca

Documento técnico para integrar este sistema en un centro de monitoreo multi-marca. Resume **qué hace, cómo corre, con qué servicios habla, qué secretos usa (solo nombres), qué es de Marea y qué es genérico, y dónde se rompe**.

> Este repo no tiene tokens, claves, mails ni datos de clientes. Los secretos viven en *GitHub → Settings → Secrets and variables → Actions*. Los datos privados (métricas, ventas, reportes) se guardan **cifrados** (`*.enc`, ver `engine/vault.py`).

Otros documentos del repo: `README.md` (operación día a día), `SPEC.md` (formato de un guion), `GUIONES.md` (reglas para escribir guiones), `HOOKS.md` (aperturas).

---

## 1. Qué hace, en simple

Es una **fábrica de videos cortos para una marca de ecommerce**. Corre sola en GitHub Actions y sigue este ciclo:

1. **Guiones.** Una tarea programada de Claude (fuera del repo) escribe los guiones del día siguiente. Son 30 por día, en JSON, en `specs/<fecha>/<id>/spec.json`. Sigue las reglas de `GUIONES.md` y el reparto de `state/mix.json`.
2. **Voces.** A la madrugada, `voces` genera la locución de cada guion con voces clonadas gratis (Chatterbox, CPU, repartido en 10 máquinas). Deja `voice.mp3` y `words.json` (tiempos por palabra para los subtítulos).
3. **Plan del día.** `plan-diario` pasa los guiones con voz a `library/`. Les asigna formato visual, herramienta de render, estilo y voz con un reparto 70/30 (70% a lo que gana, 30% a probar). Después arma la cola de Instagram con horarios.
4. **Render y publicación.**
   - Instagram: cada 20 minutos, `publicar-reel` renderiza el video que toca y lo sube por la **Graph API**.
   - TikTok y YouTube Shorts: se programan por **Buffer** (`buffer-tiktok-shorts`).
5. **Métricas.** Todas las mañanas, `metricas` trae los insights de Instagram de los últimos 10 días. Con eso `engine/mix.py` recalcula el 70/30 en cada dimensión: estilo, voz, formato, herramienta, producto, cierre y cruce guion × visual.
6. **Reporte.** Los viernes, `reporte-viernes` cruza las métricas (IG + Buffer) con las ventas de **Mercado Libre** y **Shopify**. Clasifica cada video en ganador, neutro o flojo y manda el reporte por **Telegram** y/o **mail**.
7. **Extras.**
   - Respuesta automática "Comentá PILETA → link por DM" (apagada por config).
   - Lectura de comentarios reales de IG y de preguntas y reseñas de ML, como material para formatos.
   - Banco de tomas reales desde Google Drive.
   - Personajes por código y con IA gratis.

**Regla de negocio central:** el producto se muestra **siempre con tomas reales** (`assets/clips/`). Lo generado (3D, dibujos, IA) solo sirve de fondo, personaje o relato.

---

## 2. Flujo

```mermaid
flowchart TD
    subgraph DISP["Disparadores"]
        CRON["cron GitHub<br/>reloj: :17 cada hora (respaldo)<br/>resenas: lunes 13:17 UTC<br/>personajes-ia: 15:23 UTC"]
        RELOJ["workflow reloj<br/>engine/reloj.py<br/>corre ~5h50 y se relanza solo"]
        CLAUDE["Tarea programada de Claude<br/>(externa, ~19:40 ART)"]
        PUSH["push a paths<br/>formatos/pruebas/** · referencias/**<br/>rescate/pedido.txt · ia_libre/pedido.txt"]
        MANUAL["workflow_dispatch manual<br/>tomas · fondos · conectar-ml"]
    end

    CRON --> RELOJ
    CLAUDE -->|"git push specs/&lt;fecha&gt;/*/spec.json"| SPECS[("specs/&lt;fecha&gt;")]

    RELOJ -->|"00:40"| VOCES["voces<br/>engine/voices.py prep/gen<br/>Chatterbox CPU × 10 shards"]
    RELOJ -->|"04:00"| MET["metricas<br/>engine/metrics.py + mix.py"]
    RELOJ -->|"05:10"| PLAN["plan-diario<br/>engine/plan.py + ramp.py"]
    RELOJ -->|"07:01–23:41 c/20 min"| PUB["publicar-reel<br/>engine/publish.py check/run<br/>+ dm_pileta.py"]
    RELOJ -->|"06:10 09:40 13:10 16:40 19:40"| BUF["buffer-tiktok-shorts<br/>engine/buffer_feed.py"]
    RELOJ -->|"viernes 08:40"| REP["reporte-viernes<br/>engine/report.py + sales.py"]

    SPECS --> VOCES --> SPECS
    SPECS --> PLAN
    PLAN --> LIB[("library/&lt;id&gt;<br/>state/queue/&lt;fecha&gt;.json")]
    LIB --> PUB
    LIB --> BUF

    PUB -->|"render: motor · hyperframes · animate · ffmpeg · blender · formatos/"| MP4["video 1080×1920"]
    MP4 -->|"Graph API resumable upload"| IG[("Instagram Reels")]
    PUB -->|"comments + private replies"| IG
    BUF -->|"GraphQL + uploads"| BUFFER[("Buffer")]
    BUFFER --> TT[("TikTok")]
    BUFFER --> YT[("YouTube Shorts")]

    IG -->|"insights"| MET
    MET --> MIX[("state/mix.json<br/>pesos 70/30 · cruces_del_dia")]
    MIX --> CLAUDE
    MIX --> PLAN

    ML[("Mercado Libre API")] --> REP
    SHOP[("Shopify Admin API")] --> REP
    BUFFER -->|"métricas"| REP
    IG --> REP
    REP --> TG[("Telegram")]
    REP --> MAIL[("SMTP mail")]
    REP --> ENC[("reports/*.md.enc")]

    PUSH --> FMT["formatos<br/>voces de pruebas + referencias<br/>+ comentarios.py"]
    ML -->|"preguntas / reseñas"| FMT
    MANUAL --> TOMAS["banco-de-tomas<br/>gdown de Google Drive → clips.py"]
    TOMAS --> CLIPS[("assets/clips/index.json")]
    CLIPS --> PUB

    subgraph GIT["Estado = el propio repo"]
        G1["vault.py unlock → trabajo → guardar.py<br/>(cifra solo lo cambiado, rebase + push con reintentos)"]
    end
    VOCES & MET & PLAN & PUB & BUF & REP & FMT -.-> G1
```

**Horarios.** Están en hora Argentina (UTC−3), fijos en `engine/reloj.py`, que es la fuente de verdad. La tabla del README quedó vieja en ese punto.

**Concurrencia.** Todo workflow que escribe `state/` va en el grupo `marea-state` y corre de a uno.

**Mapa de workflows**

| workflow | archivo | qué corre | escribe |
|---|---|---|---|
| reloj | `reloj.yml` | `engine/reloj.py` (dispara los demás por `gh workflow run`) | — |
| voces | `voces.yml` | `voices.py prep` → `gen` (matriz) → guardar | `specs/<fecha>` |
| metricas | `metrics.yml` | `metrics.py` (+ `mix.update`) | `state/` |
| plan-diario | `plan.yml` | `plan.py` (inputs `add`, `force`) | `state/`, `library/` |
| publicar-reel | `publish.yml` | `publish.py check` → `instalar.sh <herramienta>` → `publish.py run` → `dm_pileta.py` | `state/` |
| buffer-tiktok-shorts | `buffer.yml` | `buffer_feed.py` | `state/buffer` |
| reporte-viernes | `report.yml` | `report.py` | `state/`, `reports/` (cifrado) |
| formatos | `formatos.yml` | voces de `formatos/pruebas`, `referencias.py`, `comentarios.py` | `formatos/`, `referencias/`, `state/` |
| resenas | `resenas.yml` | `resenas.py` | `state/resenas.json` |
| banco-de-tomas | `tomas.yml` | `gdown` + `clips.py` | `assets/clips` |
| fondos | `fondos.yml` | `fondos.py` (Pollinations) | `assets/bg` |
| personajes-ia | `personajes-ia.yml` | `formatos/ia_libre/pruebas.py` (HF Spaces) | `assets/personajes_ia` |
| rescate | `rescate.yml` | voces de hoy + `plan.py --add` | `specs/`, `state/` |
| conectar-mercado-libre | `conectar-ml.yml` | `conectar_ml.py` (canjea el code OAuth) | `state/ml_token.json` (cifrado) |

---

## 3. Servicios externos

Todo se llama con `urllib` (sin SDKs), salvo donde se indica.

| servicio | para qué | endpoints / librería | permisos / notas | código |
|---|---|---|---|---|
| **Meta · Instagram Graph API** (v25.0, Instagram API con Facebook Login) | Publicar reels, leer insights, leer comentarios, responder por DM | `GET /me/accounts` (encuentra la cuenta IG por la página) · `POST /{ig_id}/media` (media_type=REELS, upload_type=resumable, `share_to_feed=false`) · `POST rupload.facebook.com/ig-api-upload/{v}/{container}` · `GET /{container}?fields=status_code` · `POST /{ig_id}/media_publish` · `GET /{media}/insights?metric=views,reach,likes,comments,shares,saved` (+ `ig_reels_avg_watch_time,follows,profile_visits` si los da) · `GET /{media}/comments` · `POST /{page}/messages` (recipient.comment_id = respuesta privada) · `POST /{comment}/replies` | `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`, `pages_show_list`, `pages_read_engagement`. Para DM y comentarios: `instagram_manage_comments`, `instagram_manage_messages`. Conviene un token de usuario del sistema del Business Manager | `engine/ig.py`, `metrics.py`, `dm_pileta.py`, `comentarios.py` |
| **Facebook** | Solo como puente: la página conectada a IG entrega el token de página para los DMs. **No publica en Facebook** | ver arriba | — | `dm_pileta.py` |
| **Buffer** (GraphQL) | Programar TikTok y YouTube Shorts; leer métricas de esos posts | `POST https://api.buffer.com` (GraphQL: `account.organizations`, canales, `createPost`, posts programados) · `POST https://uploads.buffer.com/uploads` (subida del mp4) | Clave personal con `assets:read` + `assets:write`. Plan gratis: 150 req/15 min, 600/día, 1.000 por canal/30 días; Shorts máx. 2 por canal cada 24 h | `engine/buffer.py`, `buffer_feed.py` |
| **TikTok** | Publicación **solo vía Buffer**. No hay integración directa (la IP de los runners está bloqueada; no intentar esquivarlo) | — | — | — |
| **YouTube** | Shorts **solo vía Buffer**. No hay integración directa con la YouTube Data API | — | — | — |
| **Mercado Libre** | Ventas del reporte, preguntas reales y reseñas reales como material de video | `POST /oauth/token` (authorization_code y refresh_token) · `GET /users/me` · `GET /orders/search?seller=…` · `GET /questions/search?seller_id=…` · `GET /users/{seller}/items/search?status=active` · `GET /items/{id}?attributes=title` · `GET /reviews/item/{id}` | App de ML Developers con lectura y `offline_access` (para tener refresh token). **El refresh token rota en cada uso**: el nuevo se guarda cifrado en `state/ml_token.json`. Autorización inicial: workflow `conectar-mercado-libre` (redirect URI en la variable `ML_REDIRECT_URI`) | `engine/sales.py`, `conectar_ml.py`, `comentarios.py`, `resenas.py` |
| **Shopify** (Admin REST 2025-10) | Ventas de la web para el reporte | `GET https://{store}/admin/api/2025-10/orders.json` (paginado por header `Link`), header `X-Shopify-Access-Token` | App personalizada con `read_orders` | `engine/sales.py` |
| **Telegram Bot API** | Envío del reporte de los viernes | `POST https://api.telegram.org/bot{token}/sendMessage` | Bot + chat id | `engine/report.py` |
| **SMTP (mail)** | Envío del reporte por mail | `smtplib.SMTP_SSL` a `REPORT_SMTP` (por defecto `smtp.gmail.com:465`) | Contraseña de aplicación | `engine/report.py` |
| **Voces: Chatterbox** (Resemble AI, open source) | Locución con voces clonadas de `voices/*.wav` (2 mujeres, 2 hombres) | `pip install chatterbox-tts` + torch CPU, en el runner | Sin cuenta ni API | `engine/voices.py` |
| **Voces: Piper** | Voces rápidas provisorias (títeres y pruebas) | Modelos bajados de `huggingface.co/rhasspy/piper-voices` | Sin cuenta | `formatos/titeres/voz.py` |
| **faster-whisper** | Transcribir referencias (videos de otras cuentas) para sacar su estructura | `pip install faster-whisper` + `yt-dlp` | — | `formatos/referencias.py` |
| **Hugging Face Spaces (ZeroGPU)** | Personajes IA gratis: `black-forest-labs/FLUX.1-schnell` (imagen), `Saravutw/WAN2.2_I2V_LIGHTNING…` (imagen → video), `fffiloni/LatentSync` (labios) | `gradio_client` | `HF_TOKEN` read gratis: 5 min de GPU por día | `formatos/ia_libre/` |
| **Pollinations** | Fondos IA gratis (nunca el producto) | `GET https://image.pollinations.ai/prompt/{q}` | Sin cuenta; poco confiable | `engine/fondos.py` |
| **Google Drive** | Bajar filmaciones del editor para el banco de tomas | `gdown` sobre links públicos de carpeta/archivo | Links compartidos "cualquiera con el link" | `tomas.yml` → `engine/clips.py` |
| **Google Gemini API (Veo)** y **fal.ai (Kling, Seedance)** | Image-to-video pago desde fotos reales del producto. **Hoy apagado** (decisión: todo gratis) | `generativelanguage.googleapis.com/v1beta/models/…` · fal.ai | Tope de gasto diario `IA_TOPE_DIARIO_USD` | `formatos/generadores.py`, `config/generadores.json` |
| **GitHub API** | El reloj dispara workflows; el estado se guarda con `git push` | `gh workflow run`, `gh run list` con `GITHUB_TOKEN` | Los workflows que guardan usan `contents: write`; el reloj, `actions: write` | `engine/reloj.py`, `guardar.py` |
| **Render local en el runner** | HyperFrames (HTML + GSAP + three.js → video, Chromium headless), Animate (Playwright), FFmpeg Skill, Blender (`bpy`), ffmpeg | npm / pip / git en un commit fijo | Todo gratis, sin cuentas (`DO_NOT_TRACK=1`) | `herramientas/`, `formatos/plantillas/` |

**Lo que NO está integrado** (por si la plataforma lo espera):
- MiCorreo / Correo Argentino y cualquier logística.
- Publicación en Facebook.
- API directa de TikTok o YouTube.
- WhatsApp.
- Pagos.

---

## 4. Secretos y variables

Solo los nombres. Los valores están en GitHub Secrets. Nunca van al repo ni a los logs.

### Secrets de Actions

| nombre | obligatorio | para qué |
|---|---|---|
| `STATE_KEY` | **sí** | Contraseña AES-256 (openssl) que cifra y descifra el estado privado (`*.enc`). Sin ella no corre ningún workflow que guarde |
| `IG_TOKEN` | **sí** | Token de Meta con los permisos de la sección 3: publicar, insights, comentarios y DM |
| `IG_USER_ID` | recomendado | ID numérico de la cuenta de Instagram. Si falta, se busca por `/me/accounts` |
| `BUFFER_API_KEY` | para TikTok/Shorts | Clave personal de Buffer |
| `ML_CLIENT_ID`, `ML_CLIENT_SECRET` | para ventas ML | App de Mercado Libre |
| `ML_REFRESH_TOKEN` | para ventas ML | Refresh token inicial. Después rota solo, cifrado en `state/ml_token.json` |
| `SHOPIFY_STORE`, `SHOPIFY_TOKEN` | para ventas web | Dominio `*.myshopify.com` y token de Admin API (`read_orders`) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | opcional | Reporte por Telegram |
| `REPORT_EMAIL_USER`, `REPORT_EMAIL_PASS`, `REPORT_EMAIL_TO` | opcional | Reporte por mail (SMTP) |
| `HF_TOKEN` | opcional | Personajes IA en ZeroGPU |
| `GEMINI_API_KEY`, `FAL_KEY` | opcional (apagado) | Generadores pagos |

### Variables de Actions (`vars.*`)

| nombre | para qué |
|---|---|
| `RAMP_IG`, `RAMP_TIKTOK`, `RAMP_YOUTUBE` | Escalones de publicación por red, `"inicio,escalón,máximo"` |
| `ML_REDIRECT_URI` | Redirect URI registrada en la app de ML (para `conectar-mercado-libre`) |

### Variables de entorno de ajuste (todas con default en el código)

| grupo | nombres |
|---|---|
| publicación | `DRY_RUN` (publish: renderiza sin publicar), `MAREA_RED` (red destino del render), `GH_TOKEN` (reloj) |
| reloj | `RELOJ_DRY`, `RELOJ_MINUTOS`, `RELOJ_REF` |
| Buffer | `BUFFER_DRY_RUN`, `BUFFER_QUEUE_MAX`, `BUFFER_PER_DAY`, `BUFFER_MAX_RENDERS`, `BUFFER_SLOTS_TIKTOK`, `BUFFER_SLOTS_YOUTUBE`, `BUFFER_AI_LABEL`, `BUFFER_ORG_ID`, `STOCK_OK` |
| rampa | `RAMP_STEP_DAYS`, `RAMP_HOLD_DAYS` |
| reparto 70/30 | `MIX_MIN_N`, `MIX_EXPLORE`, `LAB_MIN_N`, `CRUCE_MIN_N` |
| repetición de ganadores | `WIN_MIN_VIEWS`, `WIN_MAX_REPEATS`, `WIN_MAX_PER_DAY`, `WIN_GAP_DAYS` |
| reporte | `REPORT_END`, `REPORT_FORCE`, `REPORT_SMTP` |
| guardado | `GUARDAR_INTENTOS`, `GUARDAR_BRANCH` |
| calidad de tomas | `NITIDEZ_MIN`, `NITIDEZ_PEOR`, `NITIDEZ_TOMA`, `CLIPS_MAX_POR_VIDEO` |
| IA | `IA_TOPE_DIARIO_USD`, `WHISPER_MODEL`, `PJ_RES`, `PJ_SAMPLES` |
| rutas y caché | `FMT_TMP`, `HERR_CACHE`, `HERR_QA`, `PIPER_DIR`, `FFMPEG_SKILL`, `BPY_PYTHON`, `ESTILOS` |

---

## 5. Qué es de Marea y qué es genérico

### Genérico (sirve tal cual para cualquier marca)
- **Orquestación:** reloj, workflows, concurrencia, `guardar.py` (estado en git sin choques) y `vault.py` (cifrado).
- **Pipeline:** spec → voz → plan → render → publicación → métricas → reparto 70/30 (`mix.py`, `ramp.py`, `rr.py`).
- **Clientes de API:** `ig.py`, `buffer.py`, la parte ML/Shopify de `sales.py`, Telegram/SMTP de `report.py`.
- **Motores de render:**
  - `engine/render.py`, `compose.py`, `puesta.py`, `motion.py`
  - `herramientas/*`
  - `formatos/base.py`, `formatos/plantillas/*` (estructura)
  - `formatos/reglas.py`, `cruces.py`, `rotacion.py`
- **Banco de tomas:** `clips.py` y `herramientas/nitidez.py` (descarta tomas borradas).
- **Reglas de formato:** cortes cada 1–2 s, subtítulos de 1–2 palabras, 15–30 s (60 s en Shorts), cierre ≤3 s, open loop.

### Específico de Marea (hoy está en el código o en config)

| qué | dónde está hoy |
|---|---|
| **Productos** (ids `jirafa`, `ballena`, `parque`, `rip`, `soak`, `combo`) y sus nombres para mostrar ("la Jirafa", "el Soak N Splash", "Rip Curve") | Repetido en varios lugares, por ejemplo `engine/sales.py` (`PRODUCTS`), `engine/dm_pileta.py` (`NOMBRE`), `engine/clips.py` (tags), `herramientas/comun.py`, `formatos/base.py`, plantillas (`curiosidad.py`, `maqueta.py`, `informativo.py`, `personajes.py`), `formatos/titeres/motor.py`, `engine/compose.py`, `engine/remix.py`, `engine/report.py` |
| **Hechos del producto** (qué trae cada uno: tobogán, rociador, aro, válvulas, edad desde 2 años con adulto) | `GUIONES.md`, fichas, `formatos/reglas.py` (la regla "el producto que aparece tiene que tener lo que se explica") |
| **Fotos y tomas** | `assets/*.png/jpg` (recortes), `assets/clips/` + `index.json` (tags por producto, `cara`, `sinproducto`, `borrosa`) |
| **Nombre de marca y CTA** ("Buscá MAREA en Mercado Libre", "Encontralo en Mercado Libre (MAREA) o en la web", "Pedila hoy", "Mandáselo a alguien") | `herramientas/comun.py` (`cta_voz`), `engine/voices.py`, `engine/buffer_feed.py` (captions), `formatos/plantillas/*` (cierres), `formatos/fichas/*.json` (`cierres`), `engine/render.py` |
| **Búsqueda de la cuenta IG por nombre "marea"** | `engine/ig.py: find_ig_id` |
| **Canales de venta** (ML primero, web segunda) | `sales.py`, captions, cierres |
| **Palabra clave del DM** (`pileta`) y links de producto | `config/dm.json` |
| **Voces** (4 wav clonados) | `voices/` |
| **Identidad visual:** paleta (azul, amarillo, naranja, crema; valores en cada plantilla), tipografías (`fonts/`), personaje fijo "Tito" (chibi con piluso amarillo) | `formatos/plantillas/*.py`, `formatos/plantillas/maqueta_js/mundo.js`, `engine/estilos.py`, `config/estilos.json` |
| **Idioma y voseo rioplatense**, temporada (verano, Navidad/Reyes), zona horaria **UTC−3** fija (`ART`) | Textos en código; `ART = timezone(-3)` repetido en `engine/*.py` |
| **Temas verificados** para curiosidades e historias | `config/curiosidades.json` |
| **Formatos y familias** (fichas, prioridades, cupos) | `formatos/fichas/*.json`, `formatos/familias.json`, `config/laboratorio.json`, `config/herramientas.json`, `config/musica.json` |
| **Etiquetas de medición** (nombres usados en `mix.json` y en el reporte) | dimensiones `estilo`, `voz`, `formato`, `herramienta`, `producto`, `familia`, `ficha`, `cierre` (`compartir`/`venta`), `guion`, `visual`, `cruce`; estilos de laboratorio como `curiosidad-2D`, `historia-3D-maqueta`, `titeres-*` |
| **Topes por red** | `engine/ramp.py` + `RAMP_*` |
| **Horarios** | `engine/reloj.py`, `engine/buffer_feed.py` |

### Propuesta: `config/marca.json` por marca

Hoy no existe. Lo que sigue es el esquema sugerido para parametrizar:

```jsonc
{
  "id": "marea",
  "nombre": "MAREA",
  "zona_horaria": "America/Argentina/Buenos_Aires",
  "idioma": "es-AR",
  "voseo": true,
  "redes": {
    "instagram": { "activo": true, "secret_token": "IG_TOKEN", "secret_user_id": "IG_USER_ID", "share_to_feed": false },
    "buffer": { "activo": true, "secret": "BUFFER_API_KEY", "canales": ["tiktok", "youtube"] }
  },
  "ventas": {
    "mercadolibre": { "activo": true, "prefijo_secret": "ML_" },
    "shopify": { "activo": true, "prefijo_secret": "SHOPIFY_" }
  },
  "productos": [
    { "id": "jirafa", "nombre": "Jirafa", "articulo": "la", "alias": ["jirafa"],
      "tiene": ["tobogan", "rociador"], "edad_min": 2, "link_ml": "", "link_web": "", "fotos": ["assets/jir.png"] }
  ],
  "cta": {
    "compartir": "Mandáselo a alguien que no lo sabía",
    "venta": "Pedila hoy: buscá {MARCA} en Mercado Libre.",
    "caption": "Encontralo en Mercado Libre ({MARCA}) o en la web"
  },
  "dm": { "activo": false, "palabra": "pileta" },
  "marca_visual": { "colores": { "primario": "#…", "acento": "#…" }, "fuentes": ["Montserrat", "Anton"], "personaje": "tito" },
  "voces": ["voices/mujer.wav", "voices/mujer-E.wav", "voices/hombre-A.wav", "voices/hombre-C.wav"],
  "horarios": { "ig": { "desde": "07:01", "hasta": "23:41", "cada_min": 20 }, "buffer": ["06:10", "13:10", "19:40"] },
  "rampa": { "ig": "30,5,50", "tiktok": "6,2,16", "youtube": "2,1,2" },
  "reporte": { "dia": "viernes", "hora": "08:40", "telegram": true, "mail": false }
}
```

**Pasos sugeridos para volverlo multi-marca**

1. Un módulo `engine/marca.py` que cargue `config/marca.json` (o `MARCA_CONFIG`) y exponga `productos()`, `nombre()`, `cta()`, `tz()`. Reemplazar `PRODUCTS`, `NOMBRE`, `ART` y los textos de CTA por esas llamadas (son unos 30 archivos, ver la tabla).
2. Que los secretos se resuelvan **por marca**: prefijo `MARCA_<ID>_IG_TOKEN`, o el vault de la plataforma, en vez de nombres fijos.
3. Que `state/`, `specs/`, `library/`, `assets/clips/` y `voices/` cuelguen de `marcas/<id>/`, o un repo por marca, que es lo más simple para arrancar.
4. Que el reloj y los workflows reciban `marca` como input, con el grupo de concurrencia `estado-<marca>` en vez de `marea-state`.
5. Las métricas y ventas que hoy van a `state/*.json.enc` pueden salir a la base de la plataforma: los dicts que arman `metrics.py`, `sales.py` y `buffer_feed.py` ya son JSON planos.

---

## 6. Cómo correrlo local y testearlo

### Requisitos
- Linux o macOS.
- Python 3.11 (en Actions es 3.11; localmente anda con 3.13).
- `ffmpeg`.
- Node 20+ y Chromium para HyperFrames y Animate.
- `openssl` para el vault.

```bash
git clone <este-repo> && cd marea-reels
```

```bash
pip install -r requirements.txt
```

```bash
bash herramientas/instalar.sh hyperframes
```

Lo demás según lo que quieras probar:
- Voces Chatterbox: `pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu && pip install chatterbox-tts num2words "setuptools<81"`
- Títeres: `pip install -r requirements-titeres.txt` (necesita `libcairo2-dev`)
- Blender: `bash herramientas/instalar.sh blender`

### Leer el estado privado (solo si tenés la `STATE_KEY`)

```bash
STATE_KEY=*** python3 engine/vault.py unlock
```

No commitees los archivos en claro: `.gitignore` los excluye y `guardar.py` vuelve a cifrar.

### Pruebas que no publican nada

Validar todas las fichas de formato:

```bash
python3 formatos/reglas.py fichas
```

Validar un guion contra sus reglas:

```bash
python3 formatos/reglas.py guion specs/<fecha>/<id>/spec.json
```

Ver el catálogo de cruces guion × visual y los elegidos para un día:

```bash
python3 formatos/cruces.py dia 1
```

Renderizar un formato de prueba (el spec necesita `voice.mp3` + `words.json`; los de `formatos/pruebas/` ya los traen):

```bash
FMT_TMP=/tmp/fmt python3 formatos/render.py formatos/pruebas/c01 out/c01.mp4
```

Al lado del mp4 queda `out/c01.mp4.reglas.json` con duración, planos, fallas y avisos.

Renderizar con una herramienta del motor:

```bash
python3 herramientas/render.py library/<id> out/x.mp4 --herramienta hyperframes
```

Voz rápida provisoria con Piper:

```bash
python3 formatos/titeres/voz.py "<texto>" <voz> <carpeta>
```

Medir nitidez de las tomas del banco:

```bash
python3 herramientas/nitidez.py --ver
```

Ver qué dispararía el reloj, sin disparar:

```bash
RELOJ_DRY=1 RELOJ_MINUTOS=0 python3 engine/reloj.py
```

Publicación en seco (arma el video que toca y no lo sube; sin `IG_TOKEN` también queda en seco):

```bash
DRY_RUN=1 python3 engine/publish.py run
```

Plan de Buffer sin programar nada (necesita `BUFFER_API_KEY` de lectura):

```bash
BUFFER_DRY_RUN=1 python3 engine/buffer_feed.py
```

En Actions también hay modo seco:
- `publicar-reel` → Run workflow con `dry_run = 1`: deja el mp4 como artefacto.
- `buffer-tiktok-shorts` con `dry_run = 1`.

### Tests
**No hay suite automatizada** (ni pytest ni CI de tests). La verificación es:
1. `formatos/reglas.py`: valida fichas y guiones, y cada render deja `*.reglas.json` con `fallas`; si hay fallas, no se publica.
2. Los modos secos de arriba.
3. Revisión visual con hojas de contacto:

```bash
ffmpeg -i out/x.mp4 -vf "fps=1,scale=216:-1,tile=8x2" -frames:v 1 hoja.png
```

Sería bueno sumar tests unitarios para `mix.py`, `ramp.py`, `cruces.py`, `reglas.py`, `sales.product_of` y `vault.py`. Son funciones puras y fáciles de cubrir.

---

## 7. Partes frágiles y mejoras pendientes

### Frágiles
1. **El repo es la base de datos.** Cada workflow descifra, trabaja, re-cifra y pushea. `guardar.py` reintenta hasta 6 veces si otro pusheó en el medio. Funciona, pero cuando hay mucha actividad aparecen esperas y commits de estado cada pocos minutos. *Mejora:* mover `state/` a una base (Postgres, Supabase, la de la plataforma).
2. **El reloj es un job largo** (~5 h 50 min) que se relanza a sí mismo, con un cron de respaldo cada hora. Si GitHub cancela el job o se demora el cron, se saltean turnos; el plan se recupera hasta las 22:00, pero las publicaciones no. *Mejora:* un scheduler externo (el de la plataforma) que llame a `workflow_dispatch`, o sacar el pipeline de Actions.
3. **Los guiones dependen de una tarea externa de Claude** que escribe `specs/<fecha>` el día anterior. Si no corre, al otro día no hay material nuevo: solo sale lo que ya estaba (está el workflow `rescate`). Además, los guiones se escriben con uno o dos días de anticipación, así que un cambio de reglas tarda en verse.
4. **Voces en CPU.** Chatterbox tarda 30–45 min con 10 shards. Si falla, se pierde el día (rescate lo recupera a mano). Las voces de pruebas se regeneran solo si el spec no tiene `voice.mp3`.
5. **Renders pesados dentro del turno de publicación.** El timeout es de 35 min. Blender tarda 8–10 min y la maqueta 3D (three.js con GL por software) 12–15 min; si se pasa, `publish.py` cae al motor clásico y lo anota en `herramienta_fallo`/`ficha_fallo`. HyperFrames usa un lock, así que los renders van de a uno.
6. **Mercado Libre rota el refresh token en cada uso.** Si dos procesos lo usan a la vez, o se pierde el `state/ml_token.json.enc`, hay que re-autorizar con `conectar-mercado-libre`.
7. **Token de Instagram.** Si vence o le falta un permiso, se cae todo IG. Los insights extra (`follows`, `profile_visits`, `ig_reels_avg_watch_time`) se descartan solos si la API no los da.
8. **Buffer plan gratis.** Shorts máximo 2 por día, con límites de requests. TikTok no tiene alternativa directa.
9. **Servicios gratis no garantizados:** Pollinations, HF ZeroGPU (5 min/día), `gdown` (Drive cambia y rompe la descarga), Piper desde HF.
10. **Valores de Marea repetidos en muchos archivos** (productos, CTA, `ART`, "marea" en `find_ig_id`). Es el principal trabajo para multi-marca (sección 5).
11. **Una sola `STATE_KEY` para todo.** Rotarla implica re-cifrar todos los `.enc`.
12. **El repo es público.** Cualquier archivo nuevo de `state/` con métricas o ventas tiene que sumarse a `FILES`/`GLOBS` de `vault.py` y al `.gitignore`. Si no, se publica en claro.
13. **README desactualizado en horarios** (dice "cada 30 min, 08:01–22:31"). Lo real está en `engine/reloj.py`: cada 20 min, 07:01–23:41.
14. **Sin tests automáticos** (ver sección 6).

### Pendientes de negocio y config
- `config/dm.json`: cargar los links de ML por producto y pasar `activo: true`. El token necesita `instagram_manage_messages`.
- Cargar `ML_CLIENT_ID`/`ML_CLIENT_SECRET` y correr `conectar-mercado-libre`, si todavía no está.
- `HF_TOKEN` para personajes IA.
- Las fichas `titeres-*` están en `apagada` hasta elegir estilos.
- ASMR apagado, generadores pagos apagados (decisión: todo gratis).
- Formato "Historia en maqueta 3D" (`historia-3D-maqueta`) en el 30% de pruebas. El tema de ficción del vecino está en reserva (va con cartel "FICCIÓN").

### Mejoras sugeridas para la integración
- Exponer un **webhook o evento por paso** (spec creado, voz lista, video publicado con `media_id`, métricas, ventas) hacia el centro de monitoreo, en vez de que la plataforma lea el repo.
- Unificar el **etiquetado por video** (`engine/metrics.py` → `tags`) como esquema común multi-marca. Ya trae estilo, voz, formato, herramienta, producto, familia, ficha, cierre, guion, visual y cruce.
- Pasar de tz fija a `zoneinfo` por marca.
- Separar textos (CTA, captions, DMs) en archivos i18n por marca.
