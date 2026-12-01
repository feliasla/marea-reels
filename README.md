# Marea · Reels automáticos

Publica solo ~30 reels por día en el Instagram de Marea: 6 nuevos (guiones de Claude, voz de ElevenLabs) + reciclados (versiones nuevas de videos anteriores: otro color, otro ritmo, otro gancho y otro texto).

## Qué pasa cada día (hora Argentina)
| hora | qué | archivo |
|---|---|---|
| 04:00 | Trae las vistas de los últimos 10 días | `metricas` → `state/metrics.json` |
| ~04:40 | Claude escribe los 6 guiones del día en `specs/<fecha>/` | tarea programada de Claude |
| 05:00 | Genera las voces y arma la cola de 30 con horarios | `plan-diario` → `state/queue/<fecha>.json` |
| 08:00–22:30 | Cada 30 min: arma el video y lo publica | `publicar-reel` |

Los nuevos salen a las 9, 11, 13, 16, 19 y 21 h. Los reciclados priorizan los videos con más vistas y cada video se recicla como máximo 1 vez por día y recién 5 días después de publicado (con pocos videos en la biblioteca salen menos de 30; sube solo a medida que crece).

## Configuración (una sola vez)
En el repo: **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | De dónde sale |
|---|---|
| `IG_TOKEN` | Token de un usuario del sistema del Business Manager con acceso a la cuenta de Instagram de Marea y permisos `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, `pages_show_list`, `instagram_manage_insights` |
| `IG_USER_ID` | ID de la cuenta de Instagram (no el @) |
| `ELEVEN_API_KEY` | ElevenLabs → Developers → API Keys. Podés poner varias separadas por coma (una por cuenta): usa la primera que tenga créditos. En cada cuenta, agregá a Sofía (Argentino) a "Mis voces". |
| `ELEVEN_VOICE_ID` | ElevenLabs → Voces → Sofía (Argentino) → Copiar ID de voz |
| `STATE_KEY` | Cualquier contraseña larga inventada: encripta las métricas (el repo es público) |

Cuando una cuenta de ElevenLabs se queda sin créditos: cambiar `ELEVEN_API_KEY` (y `ELEVEN_VOICE_ID` si la voz tiene otro ID en esa cuenta). Mientras tanto siguen saliendo los reciclados; el aviso queda en `alerts` de la cola del día.

## Probar sin publicar
Actions → **publicar-reel** → Run workflow → `dry_run = 1`: arma el próximo video y lo deja para descargar en la ejecución.

## Pausar todo
Actions → cada workflow → **⋯ → Disable workflow**.
