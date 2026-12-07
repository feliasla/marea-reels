# Marea · Reels automáticos

Instagram (directo) + TikTok y YouTube Shorts (por Buffer) + reporte de los viernes. **30 videos nuevos por día**, sin reciclar: guiones de Claude (formatos distintos, `GUIONES.md`), voces gratis clonadas con Chatterbox (2 mujeres y 2 hombres, `voices/`) generadas de madrugada en GitHub. Lo único que se repite es lo que tuvo buen indicio de vistas, y con otra voz. El tope de publicación de cada red sube de a escalones (`engine/ramp.py`).

## Qué pasa cada día (hora Argentina)
| hora | qué | archivo |
|---|---|---|
| día anterior, ~19:40 | Claude escribe los 30 guiones de mañana en `specs/<fecha>/` | tarea programada de Claude |
| 00:40 | Voces de los 30 guiones + repeticiones de ganadores (10 máquinas en paralelo, ~30–45 min) | `voces` |
| 04:00 | Trae las vistas de los últimos 10 días | `metricas` → `state/metrics.json` |
| 05:10 | Sube/baja el tope de cada red y arma la cola con horarios | `plan-diario` → `state/queue/<fecha>.json`, `state/ramp.json` |
| 07:00–23:40 | Cada 20 min: arma el video que toca y lo publica | `publicar-reel` |

Los videos se reparten parejo entre 07:00 y 23:40, intercalando voz y formato (nunca dos seguidos con la misma voz). Los ganadores repetidos van a los horarios fuertes (12–13 y 19–22).

## Tope por red (de a escalones)
`engine/ramp.py`, una vez por día. Arranca en Instagram 30 · TikTok 6 · Shorts 3. Cada 3 días sube un escalón (IG +5 hasta 50 o el cupo de la API, TikTok +2 hasta 16, Shorts +1 hasta 6) **solo si** no hubo errores de límite y las vistas no se desplomaron. Si la red rechaza por límite/spam o la mediana de vistas cae a menos de la mitad, baja un escalón y se queda quieto 7 días. Historial en `state/ramp.json`. Para cambiar los números sin tocar código: variables de Actions `RAMP_IG="30,5,50"` (inicio,escalón,máximo), `RAMP_TIKTOK`, `RAMP_YOUTUBE`.

## Estilos visuales y medición
Cada video sale con un **estilo** (`engine/estilos.py`): clásico, IA surrealista, real/UGC, animado 3D infantil, collage/glitch, premium de marca, recortes reales, todo circular, bauhaus, minimalista tipográfico, noticiero/TV, captura de pantalla, retro VHS, álbum de fotos y neón. **La pileta es siempre la foto o el video real**; lo hecho con IA (fondos y personajes de `assets/bg/`, workflow `fondos` con Pollinations, gratis) va solo de fondo o personaje. Se prenden con `config/estilos.json` → `"activo": true`.

Además del look, cada video cambia **cómo cuenta** (`engine/puesta.py`): 12 composiciones por escena (texto abajo, lateral, gigante detrás del producto, palabra por palabra, flecha y círculo sobre la toma real, pantalla partida, grilla de fotos, zoom, recuadro, sin texto, tarjetas que se deslizan, reseña real de Mercado Libre), al menos 4 distintas por video y nunca dos seguidas; 6 aperturas para el primer segundo (golpe, zoom de lejos, desenfoque, "pará", flash, escrito); 3 ritmos (rápido con saltos de cámara, medio, lento) y movimientos de cámara. Las reseñas salen solo de `state/resenas.json` (reales, workflow `resenas`, necesita los secretos de Mercado Libre).

Cada video queda etiquetado con estilo + apertura + ritmo + voz + formato + producto. `engine/mix.py` (corre con las métricas a las 04:00) reparte el lugar: parejo hasta que cada opción tenga 6 publicaciones con 2+ días; después ~70% a lo que gana (vistas, con retención y seguidores como ajuste) y ~30% parejo para seguir probando. El reporte de los viernes trae el ranking por estilo, voz, formato y producto.

## Banco de tomas reales
`python engine/clips.py <carpeta>` corta los videos del editor y las filmaciones crudas en tomas de 1,5–6 s (720x1280, sin audio) a `assets/clips/` y las etiqueta por el nombre del archivo (`jirafa`, `ballena`, `parque`, `rip`, `soak`, `combo`, `chicos`, `caja`, `inflado`). Desde ahí las escenas "reales" de cada formato usan esas tomas de fondo en lugar de fotos. Mejor sin subtítulos quemados.

## Quién dispara todo: el reloj
El cron de GitHub se atrasa o no corre (el 5/12 no corrieron ni el plan ni Buffer). Por eso ningún workflow tiene cron: los dispara **`reloj`** por API (`workflow_dispatch`) a su hora (`engine/reloj.py`):

| hora (Argentina) | workflow |
|---|---|
| 04:00 | metricas |
| 05:00 | plan-diario (si no corrió, lo recupera hasta las 22:00) |
| 06:10 · 13:10 · 19:40 | buffer-tiktok-shorts |
| 08:01 a 22:31, cada 30 min | publicar-reel |
| viernes 08:40 | reporte-viernes |

- **De a uno:** todos los workflows que escriben `state/` están en el mismo grupo de concurrencia (`marea-state`). GitHub deja un solo run en espera por grupo, así que el reloj no dispara mientras otro esté corriendo o en cola: espera y lo manda apenas se libera.
- **Guardado sin choques** (`engine/guardar.py`): cada workflow trae lo último de main, aplica encima solo lo que cambió él y pushea. Si otro guardó en el medio, reintenta (hasta 6 veces). `vault.py` vuelve a cifrar solo los archivos que cambiaron, así los `.enc` que nadie tocó no generan conflictos.
- Cada turno del reloj dura ~5 h 50 min y al terminar se relanza solo. Si la cadena se corta, la revive su cron de respaldo (cada hora). Antes de disparar mira la última corrida: no duplica.
- **Para arrancarlo (una vez):** Actions → reloj → Run workflow.
- Respaldo externo opcional (recomendado): un cron en [cron-job.org](https://cron-job.org) cada hora que haga `POST https://api.github.com/repos/feliasla/marea-reels/actions/workflows/reloj.yml/dispatches` con el cuerpo `{"ref":"main"}` y los encabezados `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`. El token: GitHub → Settings → Developer settings → Fine-grained token, solo este repo, permiso **Actions: Read and write**. Si el reloj ya está corriendo, el pedido queda en espera y no duplica nada.
- Pausar todo: Actions → reloj → ⋯ → Disable workflow (y cancelar el turno en curso).

## TikTok y YouTube Shorts (por Buffer)
`buffer-tiktok-shorts` corre a las 06:10, 13:10 y 19:40 (lo dispara el reloj) y completa la cola de cada canal hasta **10 posts programados** (`engine/buffer_feed.py`).
- Topes por día: los de `state/ramp.json` (suben de a escalones; Buffer además respeta el tope de cada red). Corre 5 veces por día (06:10 · 09:40 · 13:10 · 16:40 · 19:40) para mantener la cola llena.
- Qué sale: reparte por rol (alcance / confianza / conversión, 30/30/40 en diciembre). Solo videos que nunca salieron en ese canal; se repite únicamente un ganador (buen indicio de vistas), con 4 días de espacio.
- Texto: el del guion, y siempre **Mercado Libre primero** ("Buscá MAREA en Mercado Libre…"), la web como segunda opción. Shorts lleva título propio.
- Se marcan como contenido hecho con IA (la voz es sintética). Para no marcarlo: variable `BUFFER_AI_LABEL=0`.
- Registro de lo programado: `state/buffer/log.json`. Errores: `state/buffer/alerts.json`.
- Probar sin programar: Actions → buffer-tiktok-shorts → Run workflow → `dry_run = 1`.

## Reporte de los viernes
`reporte-viernes` corre los viernes 08:40 (lo dispara el reloj; si ya salió, no se repite) y cubre viernes a jueves (`engine/report.py`): ventas de Mercado Libre y la web por día y producto, métricas de Instagram (Meta) y de TikTok/Shorts (Buffer), y el cruce: qué videos mostraron cada producto antes de cada venta. Clasifica cada video en ganador / neutro / flojo y propone qué pautar, repetir y cortar.
- Llega por Telegram y/o mail (secretos abajo). En el repo queda **encriptado** en `reports/<fecha>.md.enc` (el repo es público). Para leerlo en tu compu: `STATE_KEY=... python3 engine/vault.py unlock` y abrir `reports/<fecha>.md`.
- Sin los secretos de ventas, el reporte sale igual y dice qué falta: no inventa números.
- `state/ranking_semana.json` (sin números) sirve para escribir el próximo lote de guiones.

## Guiones nuevos
Van en `specs/<fecha>/<id>/spec.json` (ver `SPEC.md`). El lote 1 de Navidad/Año Nuevo/Reyes está en `content/lote1_specs.py`; los guiones que necesitan clips reales o datos de ML están en `content/EDITOR.md`.

## Configuración (una sola vez)
En el repo: **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | De dónde sale |
|---|---|
| `IG_TOKEN` | Token de un usuario del sistema del Business Manager con acceso a la cuenta de Instagram de Marea y permisos `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, `pages_show_list`, `instagram_manage_insights` |
| `IG_USER_ID` | ID de la cuenta de Instagram (no el @) |
| `STATE_KEY` | Cualquier contraseña larga inventada: encripta las métricas (el repo es público) |
| `BUFFER_API_KEY` | Buffer → Settings → API → clave personal con permisos de assets (lectura y escritura) |
| `ML_CLIENT_ID`, `ML_CLIENT_SECRET` | Mercado Libre Developers → tu aplicación |
| `ML_REFRESH_TOKEN` | El refresh token de la autorización de tu cuenta vendedora (una sola vez: después se renueva solo, encriptado en el repo) |
| `SHOPIFY_STORE`, `SHOPIFY_TOKEN` | `tutienda.myshopify.com` y un token de Admin API con `read_orders` (app personalizada) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Opcional: para recibir el reporte por Telegram |
| `REPORT_EMAIL_USER`, `REPORT_EMAIL_PASS`, `REPORT_EMAIL_TO` | Opcional: Gmail + contraseña de aplicación, para recibirlo por mail |


## Probar sin publicar
Actions → **publicar-reel** → Run workflow → `dry_run = 1`: arma el próximo video y lo deja para descargar en la ejecución.

## Pausar todo
Actions → **reloj** → **⋯ → Disable workflow** y cancelá el turno que esté corriendo: sin reloj no se dispara nada.
