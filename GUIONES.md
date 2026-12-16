# Cómo escribir los 30 guiones del día (para la tarea programada de Claude)

Objetivo: tráfico frío en Instagram/TikTok/Shorts que termine en ventas, sobre todo en **Mercado Libre (buscá MAREA)**; la web es la segunda opción (link en el perfil). Público: mamás y papás de AMBA/Argentina con chicos de 2 a 10 años, en pleno verano.

## Antes de escribir (en este orden, leyendo poco)
1. `state/ranking.json` (arriba/medio/abajo, sin números): copiá el **mecanismo** de lo que está arriba (tipo de gancho, formato, tema), nunca el texto.
2. `HOOKS.md`: ganchos ya usados. No repetir gancho, ángulo ni cierre de los últimos 14 días.
3. `content/EDITOR.md`: lo que no se puede afirmar sin material real.

## Reparto de los 30
- Formatos: **cuántos de cada uno dice `state/mix.json` → `formatos_por_dia`** (parejo hasta que haya datos; después ~70% a los que ganan y ~30% para seguir probando). Son 12: `lista`, `mito`, `vs`, `pov`, `noticia`, `quiz`, `dato`, `chat`, `checklist`, `historia`, `ranking`, `cartel`.
- **Laboratorio de formatos** (solo si `config/laboratorio.json` → `en_rotacion: true`): `state/mix.json` → `fichas_por_dia` dice cuántos de los 30 se escriben para cada ficha de `formatos/fichas/` (`motor` = los de siempre). Un guion para una ficha lleva `"ficha": "<id>"` y sigue esa ficha: gancho ≤ 1,5 s (`gancho.texto`), beats en orden y con su duración, `guion.palabras` (rango), `guion.estructura` y `guion.prohibido`. Mirá `guion.ejemplo` para el tono, nunca lo copies. Extras por familia: `personajes` → `"capitulo": n` y cerrar con un gancho al capítulo siguiente; `comentarios` → `"comentario": {"texto": …}` copiado **tal cual** de `state/comentarios.json` (si no hay reales, no se escribe esa ficha); `meme` → frases cortas tipo "Nadie: / Absolutamente nadie: / Yo:"; `asmr` → `voice_text` = solo el CTA.
- Estilo visual y voz NO se escriben: los asigna el sistema rotando parejo (ver README).
- **Cruces (guion × visual)**: `state/mix.json` → `cruces_del_dia` trae N pares `{"guion", "visual"}` (salen del cupo de `motor`). Para cada uno, escribí el guion con las reglas de su `guion` (una ficha, o `motor:<formato>` = formato del motor) y sumale `"visual": "<id de ficha>"` (o `"motor"`). El sistema completa lo que el visual necesita (escenas, pregunta). Los que ganan vuelven más seguido; además, los ganadores se re-renderizan solos con otro visual y la misma voz.
- **Idea de cero**: de las 4 apuestas del día, al menos 1 con un `visual` distinto al de siempre.
- Rol: ~10 alcance (humor, identificación, nostalgia, compartible) · ~10 confianza (seguridad, cuidado, dudas de compra) · ~10 conversión (qué modelo elegir, regalo, envío Flex, cuotas en la web).
- Productos: rotar Jirafa, Ballena, Parque acuático (aro de básquet y arco), Rip Curve (tobogán con curva), Soak N Splash (tobogán recto, de panza), combos.
- Fechas: Navidad hasta el 24/12 (`valid_until`), Año Nuevo hasta el 31/12, Reyes hasta el 5/1.
- Al menos 4 de los 30 con una idea **totalmente nueva** (formato o tema que nunca se probó): es la apuesta del día.

## Reglas del guion
- `voice_text`: 50–70 palabras, voseo argentino, frases cortas. La primera frase es el gancho: tiene que frenar el scroll en 2 segundos (pregunta incómoda, afirmación rara, número, "POV", conflicto). Nada de "Hola" ni presentaciones.
- Cierre con CTA fijo: "Encontralo en Mercado Libre como Marea, o en la web." (voices.py lo normaliza solo: reemplaza la última frase que nombre Mercado Libre).
- Prohibido inventar: medidas, litros, tiempos de inflado, ventas, stock, testimonios o reseñas. Datos de seguridad solo los conocidos y generales. Edad recomendada: desde 2 años, siempre con un adulto. Infla con cualquier inflador (válvulas comunes). Nada de "quedan pocas" (hay stock de sobra).
- `historia`/`pov`: en segunda persona o como "imaginate"; nunca presentado como caso real de un cliente.
- Formato y guion tienen que coincidir (ver `engine/compose.py`):
  - `lista`: frases que empiezan con "Uno:", "Dos:"… (o "Primero", "Último").
  - `mito`: frases que empiezan con "Mito:" o "Verdad:" (o "Verdad, a medias:").
  - `quiz`: una frase con opciones "A) …, B) …, C) …" y otra con "La respuesta correcta es…".
  - `dato`: el número va en la primera frase (en cifras, ej. "5 centímetros").
  - `vs`: `"vs": ["jirafa","parque"]`, `"vs_labels": ["Jirafa","Parque"]`.
  - `chat`: cada oración es un mensaje, alternando; `"chat_nombres": ["Mamá","Yo"]`, `"chat_grupo": "Familia"`.
  - `checklist`: oraciones cortas de 2–5 palabras, una por renglón.
- `gancho`: texto de pantalla del principio, ≤6 palabras, en mayúsculas.
- `post`: 1 línea con gancho o pregunta para comentar + "🛒 Encontralo en Mercado Libre (MAREA) o en la web: link en el perfil" + 4–5 hashtags.
- `hipotesis`: una línea con qué se prueba.

## Formato del archivo
`specs/<fecha de mañana>/<fecha>-<n>/spec.json`, n de 1 a 30:
```json
{"id": "2026-12-08-1", "title": "…", "formato": "quiz", "producto": "jirafa", "gancho": "¿DESDE QUÉ EDAD?",
 "rol": "confianza", "cta": "ml", "hipotesis": "…", "voice_text": "…", "post": ["…"]}
```
Para una ficha del laboratorio, sumar `"ficha": "tres-antes-de-inflar"` (y `"familia"` la completa el sistema). Revisalo con `python formatos/reglas.py guion specs/<fecha>/<id>/spec.json` antes de pushear.
Después: sumar una línea a `HOOKS.md` con los 30 ganchos del día y commitear/pushear a `main` antes de las 00:30 (a las 00:40 se generan las voces).

## Personajes animados (fichas `titeres-*`)
`"ficha": "titeres-cubo"` (o `-bola`, `-pixel`, `-animal`, `-bebe`, `-ia`) + `"personaje": {"estilo": "cubo", "quien": "cubi"}`.
- Habla el personaje en primera persona (es un personaje, **nunca** dice que la compró ni opina como cliente). 40–60 palabras.
- Para que se tire al agua: una frase con "¡Me tiro!" / "al agua" / "chapuzón". Cuando nombra el producto, se corre y lo señala.
- Bebés: siempre de 2 años o más y con un grande mirando.
- `"viral"`: `problema` | `pasos` (+ `"pasos": ["…","…","…"]`, frases que empiezan con "Uno:", "Dos:", "Tres:") | `reaccion`. Cierre `"cta": "comentario"` + "Comentá PILETA y te paso el link." (solo si `config/dm.json` está activo).

## "¿Por qué…?" curiosidad explicada (ficha `curiosidad-2d`, estilo `curiosidad-2D`)
Busca **envíos**: cierra para compartir, no para vender. 25–40 s, 75–100 palabras, voz tranquila de narrador.
- Tema: el primero de `config/curiosidades.json` con `"usado": null` (y anotarle la fecha). **Solo los datos de ese tema**: nada de fechas, nombres o cifras que no estén ahí. Para sumar temas: dato real con fuente.
- Estructura: 1) la pregunta tal cual ("¿Por qué…?") 2) historia corta con el dato, contada como relato ("Hace más de setecientos años…", "En 1908…") 3) "Con la pileta pasa lo mismo" 4) la respuesta clara 5) **"Mandáselo a alguien que no lo sabía."** (sin Mercado Libre).
- Campos: `"ficha": "curiosidad-2d"`, `"cta": "compartir"`, `"pregunta"` (se ve en el cuadro 0), `"gancho"` (≤6 palabras), `"remate"` (tarjeta LA RESPUESTA, ≤12 palabras), `"escenas"`: una por oración sin contar el CTA, en orden. La primera es la pregunta (va sola sobre una toma real). Escenas dibujadas: las que lista el tema en el banco (`barco_chino`, `barco_corte`, `barco_inunda`, `anillos`, `anillos_pinchado`, `cientifico`, `experimento`, `playa`, `cantidad`, `egipto`, `egipto_pintura`, `laboratorio`, `friccion`, `friccion_seco`, `ciudad`, `microbios`, `ojo`, `cloramina`, `mezcla`, `barco_vapor`, `cielo_espejo`, `luz`, `profundidad`, `aire_calor`, `aire_frio`) o `{"e": "dato", "texto": "…"}`. Con rótulo de año: `{"e": "barco_chino", "rotulo": "AÑO 1298"}`. La pileta va **solo** en `"real"` (al menos una antes del remate y la última oración).
- `post`: la pregunta + 2 líneas del dato + "Enviáselo a ese amigo que no lo sabía 📩" + 3–4 hashtags del tema (sin la línea de Mercado Libre).
- **Cierre de venta** (variante): `state/mix.json` → `cierre_curiosidad.venta` dice qué parte de los guiones de curiosidad del día cierra vendiendo (al menos uno de cada uno). Esos llevan `"cta": "venta"`: la penúltima oración ata la respuesta al producto con un dato SEGURO ("Por eso la Jirafa de Marea trae tobogán y rociador.") y la última es **"Pedila hoy: buscá MAREA en Mercado Libre."** (≤3 s). Post: la pregunta + 2 líneas + la línea de Mercado Libre. Sumá `"real"` al final de `escenas` para esa oración.
- **El producto que aparece tiene que tener lo que se explica** (ej. rociador: Jirafa o Ballena, no Rip Curve).

## Historia en maqueta 3D (ficha `historia-3d-maqueta`, estilo `historia-3D-maqueta`)
Lo que explota es la **historia con misterio**, no el dato. 30–45 s, 95–120 palabras, narrador tipo cuento, en presente.
- Tema: `config/curiosidades.json` → `historias`, el primero con `"usado": null`. **Solo sus `datos`.** Ficción solo si el tema dice `"ficcion": true` (y el spec lleva `"ficcion": true`).
- Estructura: 1) hook con tensión ("La vez que…" / "Por qué X hizo Y") 2) fecha y lugar dichos 3) relato con detalles concretos 4) **giro** 5) remate que resuelve 6) "Mandáselo a alguien que…" (o la variante de venta, igual que en curiosidad).
- Campos: `"ficha": "historia-3d-maqueta"`, `"cta"`, `"portada": ["43,3°", "¿EN SERIO?"]` (2–3 palabras enormes, cuadro 0), `"lugar": "BUENOS AIRES · 29 de enero de 1957"`, `"remate"` (≤12 palabras), `"escenas"`: una por oración sin el CTA; la primera `"portada"`; después las del tema (`ciudad_manana`, `calle_calor`, `persianas`, `sombra`, `record`, `observatorio`, `termometro`, `costanera`, `balneario`, `reglas`, `agua_turbia`, `vacio`, `prohibido`, `parque`, `rulo`, `billete`, `bajada`, `golpe`, `abierto`, `cerrado`) o `"real"`. Lupa en el detalle clave: `{"e": "termometro", "lupa": "termometro"}` (lupas: `termometro`, `cartel`, `billete`, `nariz`, `rulo`). La pileta va **solo** en `"real"` (al menos una antes del cierre).
- Personaje fijo: Tito (nene chibi, piluso amarillo). Es testigo de la historia, nunca cliente.
- `post`: el hook + 2 líneas de la historia + "Enviáselo a ese amigo que no lo sabía 📩" + 3–4 hashtags.
- Ejemplos: `formatos/pruebas/h01`…`h03`.
- Ejemplos listos: `formatos/pruebas/c01`…`c05`.
