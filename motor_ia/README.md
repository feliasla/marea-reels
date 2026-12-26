# Motor IA de reels

Guion y voz con Gemini, imágenes con FLUX.2 en Cloudflare, animación con código. Corre en GitHub Actions y no usa nada pago.

## Cómo sale un reel
1. **Guion** (`guion.py`): Gemini escribe con los datos de `config/temas_curiosidades.json` y `config/productos_ia.json`. Si rompe una regla (descuentos, plazos, números en cifras, largo, gancho repetido), lo reescribe.
2. **Voz** (`voz.py`): Gemini TTS. faster-whisper la escucha, comprueba que diga el guion y saca el tiempo de cada palabra. Si falla o no hay cupo, ese reel no sale: no hay voz de repuesto.
3. **Imágenes** (`imagenes.py`): una por escena, con el estilo del reel y la foto de referencia de la mascota y de la pileta. Gemini las revisa y rehace las malas hasta 2 veces.
4. **Armado** (`armado.py`): cámara, profundidad, agua que ondula, salpicaduras, transiciones, subtítulos, efectos y música.
5. **Cola** (`cola.py`): el video queda como artifact 14 días. `engine/publish.py` lo sube a su hora con la etiqueta de contenido hecho con IA (`is_ai_generated`).

## Interruptores
| qué | dónde |
|---|---|
| Publicar o no | variable de Actions `PUBLISH`: solo publica si vale `true`. Si falta, modo prueba |
| Motor nuevo o viejo | `config/motor.json`: `"ia"` o `"viejo"` |
| Reels por día y horarios | `config/volumen.json` |
| Voz de cada serie | `config/voces_ia.json` → `elegida` |
| Estilos visuales | `config/estilos_ia.json` |
| La Jirafa | `config/mascota.json` y `assets/mascota/hoja.png` |

## Secrets
| nombre | para qué | obligatorio |
|---|---|---|
| `GEMINI_API_KEY` | guiones, voz y control de calidad. Proyecto de AI Studio **sin facturación** | sí |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | imágenes (token con la plantilla Workers AI) | sí |
| `HF_TOKEN` | respaldo de imágenes con más cupo | no |
| `POLLINATIONS_TOKEN` | segundo respaldo de imágenes | no |

## Cupo gratis
- **Cloudflare:** 10.000 neuronas por día. Una imagen gasta entre 104 y 147, así que entran unas 68 por día. Un reel usa 8, más las que se rehacen (24 en el peor caso).
- **Gemini:** medido el 26/12/2026: cada modelo Flash de texto da 20 consultas por día, y el motor pasa al siguiente cuando uno se agota. Las voces también tienen tope por modelo: una se cortó después de unas 12 consultas (Google no publica el número exacto). Se renueva a las 5:00 de Argentina. Un reel gasta 1 consulta de voz (hasta 3 si sale mal), unas 3 de guion y las de revisar imágenes. Antes de subir `config/volumen.json`, mirar AI Studio → Rate limits.
- **GitHub Actions:** sin tope de minutos, porque el repo es público.

## Correrlo a mano
Actions → **motor-ia** → Run workflow: `muestra` (3 de prueba), `dia`, `voces` (audición), `mascota` o `estilos`.

## Métricas
`metricas-semana` corre los viernes. Los números quedan cifrados en `state/metricas.json.enc`, porque el repo es público. El informe de `reportes/` compara contra el promedio sin mostrar números.
