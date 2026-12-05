# Marea · Reels automáticos

Instagram (directo) + TikTok y YouTube Shorts (por Buffer) + reporte de los viernes. Publica solo ~30 reels por día en el Instagram de Marea: 6 nuevos (guiones de Claude, voz de ElevenLabs) + reciclados (versiones nuevas de videos anteriores: otro color, otro ritmo, otro gancho y otro texto).

## Qué pasa cada día (hora Argentina)
| hora | qué | archivo |
|---|---|---|
| 04:00 | Trae las vistas de los últimos 10 días | `metricas` → `state/metrics.json` |
| ~04:40 | Claude escribe los 6 guiones del día en `specs/<fecha>/` | tarea programada de Claude |
| 05:00 | Genera las voces y arma la cola de 30 con horarios | `plan-diario` → `state/queue/<fecha>.json` |
| 08:00–22:30 | Cada 30 min: arma el video y lo publica | `publicar-reel` |

Los nuevos salen a las 9, 11, 13, 16, 19 y 21 h. Los reciclados priorizan los videos con más vistas y cada video se recicla como máximo 1 vez por día y recién 5 días después de publicado (con pocos videos en la biblioteca salen menos de 30; sube solo a medida que crece).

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
- Topes por día: TikTok 5 (10:00 · 12:30 · 15:00 · 18:30 · 21:00), YouTube Shorts 3 (lo que permite Buffer: 12:30 · 17:30 · 20:30). Desde enero, 2 por día.
- Qué sale: reparte por rol (alcance / confianza / conversión, 30/30/40 en diciembre). Primero los videos que nunca salieron en ese canal; después reciclados (otro gancho, color y ritmo) de los que mejor rinden, con 4 días de espacio. El mismo video sin cambios no vuelve al canal antes de 14 días.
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
| `ELEVEN_API_KEY` | ElevenLabs → Developers → API Keys. Podés poner varias separadas por coma (una por cuenta): usa la primera que tenga créditos. En cada cuenta, agregá a Sofía (Argentino) a "Mis voces". |
| `ELEVEN_VOICE_ID` | ElevenLabs → Voces → Sofía (Argentino) → Copiar ID de voz |
| `STATE_KEY` | Cualquier contraseña larga inventada: encripta las métricas (el repo es público) |
| `BUFFER_API_KEY` | Buffer → Settings → API → clave personal con permisos de assets (lectura y escritura) |
| `ML_CLIENT_ID`, `ML_CLIENT_SECRET` | Mercado Libre Developers → tu aplicación |
| `ML_REFRESH_TOKEN` | El refresh token de la autorización de tu cuenta vendedora (una sola vez: después se renueva solo, encriptado en el repo) |
| `SHOPIFY_STORE`, `SHOPIFY_TOKEN` | `tutienda.myshopify.com` y un token de Admin API con `read_orders` (app personalizada) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Opcional: para recibir el reporte por Telegram |
| `REPORT_EMAIL_USER`, `REPORT_EMAIL_PASS`, `REPORT_EMAIL_TO` | Opcional: Gmail + contraseña de aplicación, para recibirlo por mail |

Cuando una cuenta de ElevenLabs se queda sin créditos: cambiar `ELEVEN_API_KEY` (y `ELEVEN_VOICE_ID` si la voz tiene otro ID en esa cuenta). Mientras tanto siguen saliendo los reciclados; el aviso queda en `alerts` de la cola del día.

## Probar sin publicar
Actions → **publicar-reel** → Run workflow → `dry_run = 1`: arma el próximo video y lo deja para descargar en la ejecución.

## Pausar todo
Actions → **reloj** → **⋯ → Disable workflow** y cancelá el turno que esté corriendo: sin reloj no se dispara nada.
