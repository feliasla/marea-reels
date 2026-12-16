# Marea · Reels automáticos

Instagram (directo) + TikTok y YouTube Shorts (por Buffer) + reporte de los viernes. **30 videos nuevos por día**, sin reciclar: guiones de Claude (formatos distintos, `GUIONES.md`), voces gratis clonadas con Chatterbox (2 mujeres y 2 hombres, `voices/`) generadas de madrugada en GitHub. Lo único que se repite es lo que tuvo buen indicio de vistas, y con otra voz. El tope de publicación de cada red sube de a escalones (`engine/ramp.py`).

## Qué pasa cada día (hora Argentina)
| hora | qué | archivo |
|---|---|---|
| día anterior, ~19:40 | Claude escribe los 30 guiones de mañana en `specs/<fecha>/` | tarea programada de Claude |
| 00:40 | Voces de los 30 guiones + repeticiones de ganadores (10 máquinas en paralelo, ~30–45 min) | `voces` |
| 04:00 | Trae las vistas de los últimos 10 días | `metricas` → `state/metrics.json` |
| 05:10 | Sube/baja el tope de cada red y arma la cola con horarios | `plan-diario` → `state/queue/<fecha>.json`, `state/ramp.json` |
| 07:00–23:40 | Cada 20 min: arma el video que toca (con la herramienta que le tocó) y lo publica como reel **solo en la pestaña Reels** (`share_to_feed=false`: no aparece en la grilla del perfil) | `publicar-reel` |

Los videos se reparten parejo entre 07:00 y 23:40, intercalando voz y formato (nunca dos seguidos con la misma voz). Los ganadores repetidos van a los horarios fuertes (12–13 y 19–22).

## Tope por red (de a escalones)
`engine/ramp.py`, una vez por día. Arranca en Instagram 30 · TikTok 6 · Shorts 2. Cada 3 días sube un escalón (IG +5 hasta 50 o el cupo de la API, TikTok +2 hasta 16; Shorts queda en 2 porque el plan gratis de Buffer no deja más de 2 por canal cada 24 h: con plan pago, `RAMP_YOUTUBE="5,1,10"`) **solo si** no hubo errores de límite y las vistas no se desplomaron. Si la red rechaza por límite/spam o la mediana de vistas cae a menos de la mitad, baja un escalón y se queda quieto 7 días. Historial en `state/ramp.json`. Para cambiar los números sin tocar código: variables de Actions `RAMP_IG="30,5,50"` (inicio,escalón,máximo), `RAMP_TIKTOK`, `RAMP_YOUTUBE`.

## Estilos visuales y medición
Cada video sale con un **estilo** (`engine/estilos.py`): clásico, IA surrealista, real/UGC, animado 3D infantil, collage/glitch, premium de marca, recortes reales, todo circular, bauhaus, minimalista tipográfico, noticiero/TV, captura de pantalla, retro VHS, álbum de fotos y neón. **La pileta es siempre la foto o el video real**; lo hecho con IA (fondos y personajes de `assets/bg/`, workflow `fondos` con Pollinations, gratis) va solo de fondo o personaje. Se prenden con `config/estilos.json` → `"activo": true`.

Además del look, cada video cambia **cómo cuenta** (`engine/puesta.py`): 12 composiciones por escena (texto abajo, lateral, gigante detrás del producto, palabra por palabra, flecha y círculo sobre la toma real, pantalla partida, grilla de fotos, zoom, recuadro, sin texto, tarjetas que se deslizan, reseña real de Mercado Libre), al menos 4 distintas por video y nunca dos seguidas; 6 aperturas para el primer segundo (golpe, zoom de lejos, desenfoque, "pará", flash, escrito); 3 ritmos (rápido con saltos de cámara, medio, lento) y movimientos de cámara. Las reseñas salen solo de `state/resenas.json` (reales, workflow `resenas`, necesita los secretos de Mercado Libre).

Cada video queda etiquetado con estilo + apertura + ritmo + voz + formato + producto. `engine/mix.py` (corre con las métricas a las 04:00) reparte el lugar: parejo hasta que cada opción tenga 6 publicaciones con 2+ días; después ~70% a lo que gana (vistas, con retención y seguidores como ajuste) y ~30% parejo para seguir probando. El reporte de los viernes trae el ranking por estilo, voz, formato y producto.

## Herramientas de video (rotación)
Además del motor de siempre, cada video del día puede salir con otra herramienta (`herramientas/`, todas gratis en Actions y sin cuentas):

| herramienta | qué hace | de dónde |
|---|---|---|
| `motor` | el motor de siempre (`engine/render.py`) | este repo |
| `hyperframes` | manual de pasos: número gigante + instrucción, tomas reales en ventana con barrido, flecha que se dibuja, cierre azul | [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0), render local con `npx hyperframes render` |
| `animate-recorte` | recortes de papel: pared de ladrillos, soga con toallas, flores, globos de diálogo; las tomas reales en ventanas recortadas | [Animate](https://github.com/cth9191/animate) (MIT), copiado en `herramientas/animate/skill` |
| `animate-pixel` | pixel art arcade: HUD, puntaje, cuadro de diálogo que se escribe; si el guion es quiz muestra A/B/C y la correcta +1000 | Animate (MIT), estilo pixel |
| `ffmpeg` | POV cámara en mano: voz sin silencios (`silence.py`), cortes de ≤1,5 s, temblor, cámara lenta, interfaz REC, color cálido | [FFmpeg Skill](https://github.com/kajisho5/ffmpeg-skill) (MIT), commit fijo |
| `blender` | diorama 3D low-poly: isla de patio, sol que cruza el cielo, reloj, nube con rayo si el guion la nombra, cartel 3D por frase | Blender como módulo (`pip install bpy`, GPL), Cycles en CPU |

Reglas fijas para todas (`herramientas/comun.py`): **la pileta y los chicos son siempre la toma real** (los decorados, el papel, el pixel art y el 3D son fondo/marco; las ventanas se pintan de verde o magenta y ffmpeg pone el clip real detrás, a resolución completa); subtítulos blancos con la palabra que suena en verde sobre caja negra sutil; cierre **"Encontralo en Mercado Libre (Marea) o en la web"** (la voz lo dice igual desde ahora: `voices.py` reemplaza la última frase del guion que nombre Mercado Libre). De los clips del editor se usa solo la zona sin textos quemados (o se desenfoca la franja de subtítulos viejos, justo debajo de los nuevos).

Rotación: `plan.py` asigna `herramienta` a cada guion con `mix.asignar` (parejo hasta tener 6 publicaciones medidas por opción; después ~70% a la que gana y ~30% parejo). Queda en el spec, en la cola del día (`state/queue/<fecha>.json`) y en las métricas, y el reporte de los viernes la rankea como una dimensión más (junto a voz, formato y producto). Si una herramienta falla en el turno, `publish.py` publica con el motor y lo anota en `herramienta_fallo`. Sacar una de la rotación: `config/herramientas.json` → `"activo": false`. Probar una a mano: `bash herramientas/instalar.sh blender && python herramientas/render.py library/<id> out/x.mp4 --herramienta blender`.

Descartadas: **Blender MCP** (necesita Blender abierto con interfaz y un agente que lo maneje: en Actions no hay; se usa Blender headless directo) y **OpenMontage** (AGPL, lo maneja un agente de IA con claves pagas para correr solo, y arma con material de stock: rompe la regla de tomas reales).

## Laboratorio de formatos (`formatos/`)
Además de los 5 estilos del motor, el sistema prueba **familias de formato**. Cada formato es una **ficha** (`formatos/fichas/*.json`: gancho ≤ 1,5 s, beats con duración, planos, guion, subtítulos, sonido, cierre) que renderiza una **plantilla** (`formatos/plantillas/`):

| Familia | Plantilla | Herramienta |
|---|---|---|
| Personajes en serie | `personajes` (Gotita, 3D en Blender, sobre tomas reales) | Blender (gratis) · opcional Kling Avatar |
| Animación de personas | `animacion` (papá/mamá/abuela planos + polaroid con la toma real) | HyperFrames |
| Informativo con motion graphics | `informativo` | HyperFrames |
| Formas y tipografía animada | `tipografia` (la forma se llena y se vuelve máscara de la toma real) | HyperFrames |
| B-roll real con voz | `broll` | ffmpeg |
| Real / UGC | `ugc` | ffmpeg |
| UGC con IA realista | `ugc_ia` (image-to-video desde la foto real del producto) | Veo 3.1 Fast por API, con tope |
| ASMR y satisfactorio | `asmr` | ffmpeg |
| Memes y trends | `meme` | ffmpeg |
| Respuesta a comentarios | `comentarios` (solo comentarios reales de IG / preguntas de ML) | ffmpeg |

- **Reglas fijas** (`formatos/reglas.py`, se miden en cada render y si falla una dura se usa el motor): cortes cada 1–2 s, subtítulos de 1–2 palabras arriba del 15% inferior, 15–30 s (hasta 60 en Shorts), loop abierto, CTA a Mercado Libre (Marea) o la web, nada de testimonios inventados.
- **Probar una ficha**: `python formatos/render.py formatos/pruebas/p03-informativo out/x.mp4`.
- **Rotación**: `config/laboratorio.json` (`en_rotacion`, `parte_laboratorio`) y `activo` por familia en `formatos/familias.json`. El reparto lo hace `state/mix.json` con las dimensiones `familia` y `ficha` (~70% a lo que gana, ~30% a pruebas; el motor conserva al menos `1 - parte_laboratorio`). Cada publicación registra formato, familia, ficha, herramienta, voz y producto (IG, TikTok y Shorts).
- **Viernes**: el reporte suma el ranking por familia y por ficha; lo que queda 2 semanas seguidas debajo del 70% de la mediana se apaga solo (`state/formatos_estado.json`, encriptado).
- **Referencias**: subí videos o un `.txt` con links a `referencias/` (ver `referencias/README.md`). El workflow `formatos` mide cada una (cortes, gancho, voz, colores, texto en pantalla), y escribe una ficha `ref-…` + parámetros de plantilla. El video original se borra después de medirlo: el repo es público.
- **Generadores IA** (`formatos/generadores.py`, `config/generadores.json`): siempre image-to-video desde fotos reales del producto (la pileta nunca se inventa; sin personas generadas), con tope de gasto diario (`tope_diario_usd`, o la variable `IA_TOPE_DIARIO_USD`). Sin clave o sin presupuesto, la plantilla usa la foto real animada y lo dice en pantalla.

## "¿Por qué…?" curiosidad explicada (`formatos/plantillas/curiosidad.py`)

Formato que busca que se comparta (referencia: @vkalatol). Pregunta en el cuadro 0 sobre una toma real → historia con un dato real en animación 2D plana (escenas en SVG con cámara que hace zoom y paneo cada 1–2 s) → la respuesta en una tarjeta arriba de la toma real → "Mandáselo a alguien que no lo sabía · ¿Vos ya lo sabías? Te leo en comentarios". Subtítulos de a 1–2 palabras, la que se dice con caja amarilla.

- Ficha `curiosidad-2d` (familia `curiosidad`, prioridad 3 en `config/laboratorio.json`). Excepciones a las reglas fijas, en la ficha (`"reglas"`): 25–40 s y CTA para compartir.
- Medición: cada publicación lleva `estilo: curiosidad-2D`. El puntaje del 70/30 suma envíos (x30 vistas) y guardados (x15) para todos los formatos. El reporte de los viernes trae un bloque con las vistas, envíos y guardados medianos de este estilo contra el resto. Si gana, sube con los ganadores; si no, **no se apaga sola** (`"apagado_auto": false`) y sigue en el 30% de pruebas.
- Temas con datos ya verificados: `config/curiosidades.json`. Cómo escribir el guion: `GUIONES.md`.
- Herramientas gratis: HyperFrames (HTML/SVG + GSAP), ffmpeg y las voces Chatterbox de siempre (rotan las 4).

## Personajes animados (`formatos/titeres/`, `formatos/ia_libre/`)

Dependencias aparte: `requirements-titeres.txt` (pycairo + piper; en Ubuntu necesita `libcairo2-dev`), así los workflows de publicación no cambian.

Personajes **originales** de Marea compuestos **arriba de las tomas reales** de nuestras piletas (el producto siempre es video real). Todo gratis y con código del repo.

| estilo | personajes | cómo se hace | costo |
|---|---|---|---|
| `cubo` | Cubi, Cuqui | dibujo por código (pycairo), contorno grueso | CPU, ~2–3 min por video |
| `bola` | Burbu, Soli | idem, cuerpo circular con brillo / rayos | CPU |
| `pixel` | Pixi, Patito | pixel art real: grilla de 14 px sin suavizado, 12 cuadros/s, sonidos 8-bit | CPU |
| `animal` | Carpi (carpincho), Pingo (pingüino) | cartoon plano sin contorno | CPU |
| `bebe` | Tomi, Lola | bebés dibujito (2 años, siempre con un grande mirando) | CPU |
| `ia` | Nico, Mía (semirrealistas) · Benja, Sofi (más reales) · Lobito, Rana (3D) | FLUX schnell → Wan 2.2 imagen→video → LatentSync (boca) → rembg, en GPU gratis de Hugging Face | ver `state/gpu_gratis.json` |

- **Voz:** Piper (TTS libre, CPU) con timbre por personaje (`formatos/titeres/voz.py`); la boca sigue la vocal que suena.
- **Actúa el guion:** cambia de lado, se agacha y se tira al agua ("¡me tiro!") con salpicón y sale flotando con salvavidas y antiparras (mitad abajo del agua), se corre a la esquina y señala cuando se nombra el producto, transpira con el calor, levanta la ceja en las preguntas.
- **Formatos virales** (`"viral"` en el spec): `problema` (gancho del problema en los 2 primeros segundos: toma apagada + "EL PROBLEMA" → color + "LA SOLUCIÓN"), `pasos` (+ `"pasos": [3 textos]`, tarjetas numeradas), `reaccion` (zoom de golpe + líneas de impacto), y `"cta": "comentario"` = cierre **Comentá PILETA** (burbuja que se escribe sola + "te lo mando por DM").
- **Comentá PILETA → DM:** `engine/dm_pileta.py` corre en cada turno de publicar: a quien comenta PILETA le manda por respuesta privada el link de Mercado Libre del producto de ese reel. Se prende en `config/dm.json` (`activo: true` + los links). El token de IG tiene que tener `instagram_manage_messages`.
- **IA libre:** los movimientos de cada personaje (habla / festeja / saluda) se generan **una sola vez** y quedan en `assets/personajes_ia/`; por video solo se gasta GPU en la boca (bebés). Cuenta gratis de Hugging Face = 5 min de GPU por día → secret `HF_TOKEN`. Workflow `personajes-ia` (lo que no entra hoy sale mañana; videos en la rama `pruebas-ia`). Los fotorealistas llevan el cartel "Personaje creado con IA".
- **Sin música en Instagram:** `config/musica.json` (`ig: false`): los reels salen con voz + efectos y el tema se elige en la app. TikTok/Shorts (Buffer) mantienen la cama propia.
- Las fichas `titeres-*` arrancan `apagada`: se prenden las que se elijan después de las pruebas.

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
- Texto: el del guion, y siempre **Mercado Libre primero** ("Encontralo en Mercado Libre (MAREA) o en la web…"). Shorts lleva título propio.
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
| `HF_TOKEN` | opcional: token gratis de huggingface.co (personajes IA en ZeroGPU, 5 min/día) |
| `GEMINI_API_KEY` | Opcional (clips IA): Google AI Studio → Get API key, en un proyecto con facturación. Lo gasta con tope diario |
| `FAL_KEY` | Opcional: fal.ai → Keys (para Kling / Seedance / Kling Avatar) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Opcional: para recibir el reporte por Telegram |
| `REPORT_EMAIL_USER`, `REPORT_EMAIL_PASS`, `REPORT_EMAIL_TO` | Opcional: Gmail + contraseña de aplicación, para recibirlo por mail |


## Probar sin publicar
Actions → **publicar-reel** → Run workflow → `dry_run = 1`: arma el próximo video y lo deja para descargar en la ejecución.

## Pausar todo
Actions → **reloj** → **⋯ → Disable workflow** y cancelá el turno que esté corriendo: sin reloj no se dispara nada.

## Cruces: el guion de un formato con el visual de otro
Cada formato es un visual; el texto se puede mover. `formatos/cruces.py` arma el catálogo (hoy 253 cruces posibles: guiones de las fichas activas + los 12 formatos del motor × visuales de las fichas que dibujan cualquier guion + el motor) y cada día elige `cruces_por_dia` (config/laboratorio.json, 6): ~70% cruces que ganan, ~30% nuevos (primero los nunca probados). Los ganadores además se re-renderizan con otro visual y la misma voz (sin gastar GPU). Los viernes: ranking por cruce y por visual.

## Cierre de venta en curiosidad (y en historia en maqueta)
`"cta": "venta"`: la penúltima oración ata la respuesta al producto y la última es "Pedila hoy: buscá MAREA en Mercado Libre." (≤3 s), con placa de la pileta real + sello "PEDILA HOY". Dimensión `cierre` del reparto: compartir vs venta; venta suma visitas al perfil (×60) y seguidores (×200), porque busca ventas y no envíos.

## Tomas nítidas
`herramientas/nitidez.py` mide cada toma real (varianza del laplaciano en 8 cuadros) y marca `borrosa` las fuera de foco o movidas; `comun.indice()` las deja afuera para todos los formatos. Además `base.toma()` mide cada corte ya recortado: si sale blando o movido, prueba otro momento de la toma y después otra toma del mismo producto. Correr `nitidez.py` cada vez que se suman clips.

## Historia en maqueta 3D
Ficha `historia-3d-maqueta` (estilo `historia-3D-maqueta`, 30% de pruebas, no se apaga sola). Mundo de juguete en three.js dentro de HyperFrames (gratis), Tito como personaje fijo, portada de 2–3 palabras, cartel de lugar + fecha, lupa amarilla en el detalle, la pileta solo en video real. Historias con datos verificados en `config/curiosidades.json` → `historias`.
