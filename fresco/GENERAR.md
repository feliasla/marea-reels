# FRESCO · cómo se generan los reels del día

Esto lo sigue Claude en la tarea programada de cada mañana. Lo que publica es `fresco/publicar.py` (GitHub Actions, 9 turnos por día). Los reels que pasan 1000 vistas los recicla solo `fresco/reciclar.py` (otro gancho y caption) y arma 1 mezcla diaria: vos solo generás originales nuevos. Los comentarios "QUIERO" los contesta solo `fresco/dm.py` por DM.

> **29/12/2026: los reels originales ya NO se hacen con Canva.** Seguir `fresco/peluche/GUIONES.md`. Lo de abajo queda como referencia del sistema anterior.

## Qué es FRESCO
Manta refrescante para perros y gatos (Argentina). Se siente fresca apenas se acuestan: **sin enchufe, sin agua y sin gel**. Dos tamaños: Mediana 50x40 y Grande 90x60. Envío gratis a todo el país. 30% OFF llevando 2. Se compra en frescoarg.myshopify.com (link en la bio).
No inventar otros datos (nada de "baja X grados", "dura X horas", reseñas o cifras).

## Cada día
0. **Primero** terminar lo que quedó a medias en `fresco/partes/` (cada `.json` dice qué parte falta y su guion); después de unirla, borrar esa parte de `fresco/partes/`.
   Canva gratis corta después de 1-2 videos seguidos ("uso de IA pausado"): mandá **un video por vez**, esperá ~5 min entre uno y otro, y si dice pausado sin hora, cortá por hoy y dejá guardada la parte hecha en `fresco/partes/`.
1. **Explotar lo que funciona**: leer `fresco/reciclados.json` (`_vistas`: vistas de cada reel) y `fresco/dm_por_reel.json` (cuánta gente comentó QUIERO por reel = interés de compra). De los 3 reels del día, **2 son variaciones de los formatos/ganchos que más vistas y más QUIERO tuvieron** (mismo formato, otro personaje/escena/gancho) y 1 es prueba nueva. Los formatos que quedan abajo del promedio 2 tandas seguidas se dejan de hacer. Anotar en el commit qué formato se está explotando.
1a. **Motor propio (barato, siempre, aunque Canva falle)**: agregá 4 guiones nuevos al final de `fresco/motor/guiones.json` (mismo formato: id siguiente, gancho ≤ 45 caracteres, 5–7 `lineas` cortas que dice la voz, `prueba`, `caption`). La primera mitad habla del problema (calor, animal sufriendo) y la palabra **FRESCO** aparece recién en el giro (ahí el motor pasa a mostrar la manta). Cerrar con "Comentá QUIERO y te mando el precio". Números escritos en letras. Sin datos inventados. **Cada guion es una idea nueva**: prohibido repetir gancho, ángulo, situación o cierre de cualquier guion que ya esté en `guiones.json` (leelo entero antes); si 2 se parecen, reescribí uno. Variá situaciones reales (la siesta, el auto al sol, la vuelta del paseo, la visita al veterinario, el gato en la pileta del baño, la mudanza, el cachorro nuevo, el perro viejito, la noche que no duerme…). Del ranking se toma el **formato** que funcionó (ej. pregunta de culpa, señales, humor de dueño), nunca el mismo texto. Cada guion sale una sola vez, **salvo los ganadores** (1000+ vistas o 3+ QUIERO): esos se pueden rehacer, pero **siempre en otro estilo visual** (si salió real, ahora 3D o animado 2D; si salió 3D, ahora real o animado). El motor ya lo hace solo con sus guiones; en Canva, igual: un reel ganador se puede volver a generar con el mismo guion en otro `render`.
   En `ideas_usadas.json` poné SIEMPRE `"render": "real" | "3d" | "animado"` (el motor lo usa para no mezclar estilos en un mismo video). El motor (`fresco/motor/motor.py`, GitHub, 03:10) los arma solo con tomas de los reels de Canva y voz gratis.
1b. Leer `fresco/ideas_usadas.json` y **no repetir** gancho, personaje ni formato de los últimos 10 días.
2. Escribir **3 reels nuevos** de 30 s, cada uno con un formato distinto y **un gancho visual de la lista de abajo** (rotar):
   perro que habla (raza distinta cada vez) · gata diva / gato que habla · dato curioso "3 señales de calor" · "cómo enfría sin enchufe" · POV del perro · plastilina / claymation · mockumentary / entrevista · humor de depto sin patio · reseña escéptica ("pensé que era humo") · antes/después de la siesta.
   Gancho en el primer segundo. Lenguaje rioplatense ("vos"), simple, frases cortas. Cierre: "link en la bio".
2b. **Coherencia voz–imagen (obligatorio, desde 25/12)**. Cada reel elige UNO de estos dos modos y lo respeta en las 2 partes:
   - **Modo PERSONAJE**: el animal habla a cámara, mueve la boca y la voz ES la suya, en **primera persona** ("tengo calor", "humano, tenemos que hablar"). Nunca un narrador hablando de él en tercera persona mientras él mueve la boca.
   - **Modo NARRADOR**: voz en off (dueño o narrador) en tercera persona o hablándole al espectador ("tu perro…", "mirá cómo respira"). En el prompt de Canva poné explícito: *"el animal NO habla, boca cerrada, sin movimiento de labios; solo se escucha una voz en off"*.
   - Antes de dar por bueno un reel, mirá la transcripción (qa.py) y 6 cuadros: si el animal mueve la boca y la voz es de narrador (o al revés), se descarta y se rehace.
   - En `ideas_usadas.json` poné SIEMPRE `"habla": true` (modo personaje) o `"habla": false` (modo narrador). El motor solo recicla tomas de reels con `"habla": false`, así su voz nueva nunca queda sobre una boca que se mueve. **Hacé al menos 2 de los 3 reels del día en modo NARRADOR** para que el motor tenga tomas.
2c. **Laboratorio de virales (meta: 1 reel de 1 millón de vistas)**. No se copia el ganador tal cual: se entiende por qué funcionó y se cambia UNA sola cosa por vez.
   - Antes de generar, leé `fresco/laboratorio.md` (la tabla de ganadores con su "por qué funcionó") y actualizala con las vistas nuevas de `reciclados.json` → `_vistas`.
   - Por cada ganador (1000+ vistas) anotá en una línea **por qué funcionó**: gancho de los primeros 2 s (qué se ve y qué se dice), emoción (culpa, ternura, humor, sorpresa), personaje y render.
   - De cada ganador salen **2 hijos**: (a) **mismo guion, otro formato** (otro render u otro personaje), y (b) **mismo formato, otro guion** (otro gancho con la misma emoción). Registrá `"padre": "<id>"` y `"cambio": "formato" | "guion"` en `ideas_usadas.json`.
   - El hijo que supera al padre pasa a ser el nuevo padre. Una rama que baja 2 veces seguidas se corta.
   - De los 3 reels del día: 2 son hijos de ganadores (uno de cada tipo) y 1 es idea totalmente nueva, para no quedar encerrados.
3. Cada reel = 2 partes de 15 s en Canva (`create-video`, engine **h3max**, 9:16, 768p, 15 s), mismo personaje, misma escena y misma voz en las dos (la parte B continúa la A).
   - Producto: referencia `product`, asset de Canva **MAHeTiy3enk** (foto real de la manta FRESCO azul con dibujo de agua). Preservar: color azul, dibujo de agua, forma rectangular plana, sin gel visible.
   - Diálogo ≤ 3 palabras por segundo y ≤ 40 palabras por parte; la última frase termina ≥ 3 s antes del final.
   - Música alegre y arriba (nunca triste/lenta). Voz: acento argentino, español.
   - Palabras que la IA pronuncia mal: evitar "pileta", "pilea", siglas y números largos.
4. Esperar cada video (`get-video-generation-status`), bajar el mp4 de la URL que devuelve (media.canva.com) y unir:
   `python fresco/armar.py <id-corto> "<título>" <formato> A.mp4 B.mp4 --lineas "frase 1|frase 2|..." --caption "<texto del post, 1-2 líneas + 3-5 hashtags>"`
   (`--lineas` = el guion exacto, en orden: se usa para los subtítulos.)
4b. **Control de calidad (obligatorio)** antes de dejarlo en la cola:
   - `python fresco/qa.py fresco/cola/<archivo>.mp4` → si dice REVISAR (frase mal dicha, cortada o que no se entiende), regenerar esa parte una vez; si vuelve a fallar, cambiar la frase por una más simple y regenerar.
   - Mirar 6 cuadros del video (`ffmpeg ... select ... tile=6x1`): mismo personaje, misma escena y misma manta azul en las dos partes; si la parte B no continúa la A (otro perro, otro lugar, otra manta), regenerar la B.
   - Al publicar, `subs.py` corta sola la música muerta del final (1,5 s después de la última palabra).
5. Sumar cada reel a `fresco/ideas_usadas.json` (fecha, formato, personaje, gancho) y hacer commit + push a `main`.
   Los subtítulos (blanco con la palabra activa en verde) los pone `publicar.py` al publicar.

## Guion: reglas que ya aprendimos
- **El producto aparece recién en el giro** (inicio de la parte B o fin de la A). En la parte A se muestra el problema (calor, perro sufriendo) sin la manta a la vista; si la manta está desde el principio, el "¿qué es esto?" pierde sorpresa.
- Una sola idea por reel, exagerada y entendible sin sonido.

## Ganchos visuales (el primer segundo manda)
El primer plano tiene que ser una **imagen que frena el scroll sin sonido**: movimiento fuerte, exageración y el contraste **rojo/naranja = calor → azul = FRESCO**. Nada de arrancar con el perro quieto o con una intro. Rotá estos (y sumá nuevos del mismo estilo):
- **Perro derretido**: el perro se derrite como un helado sobre el piso caliente; al subirse a la manta vuelve a su forma.
- **Cámara térmica**: el perro se ve rojo/amarillo en visión térmica; se acuesta en FRESCO y la manta lo vuelve azul.
- **Huevo frito en la vereda**: un huevo se fríe en la baldosa al sol, la cámara gira y el perro jadea al lado.
- **Escarcha que se expande**: el gato se acuesta y una escarcha mágica sale de la manta por todo el piso.
- **Noticiero**: "ALERTA: ola de calor perruna", presentador perro con micrófono, termómetro gigante que explota.
- **Ventilador que se rinde**: el ventilador tira aire caliente, se cansa y se apaga; el perro lo mira y se va a la manta.
- **Pelea por el lugar**: perro y gato se disputan la manta en cámara lenta épica, tipo película de acción.
- **Cae del cielo**: la manta baja flotando como un paracaídas en un living que es un horno; música épica.
- **Entrevista callejera a perros** (mockumentary): "¿Qué hacés cuando hace 38 grados?", micrófono a cada perro.
- **Antes/después en pantalla partida**: izquierda perro sufriendo en rojo, derecha el mismo perro dormido en FRESCO en azul.
- **POV desde el piso**: cámara a la altura del perro, el piso humea, ondas de calor; aparece la manta como un oasis.
- **Escala imposible**: el perro chiquito en una manta gigante como pista de patinaje, o el perro gigante en un depto mini.
Ideas nuevas bienvenidas: siempre una sola idea clara por reel, exagerada y entendible sin audio, con la manta real (asset MAHeTiy3enk) en el centro de la resolución.

## Mezcla de formatos (desde 23/12): mitad "estilo referencia", mitad nuestro
Referencia: la cuenta homess.pe (Perú, misma manta) hace reels de 60k–125k likes y 30–50k compartidos. Copiamos el FORMATO, nunca sus videos ni su marca. De cada tanda, la mitad va en este estilo y la otra mitad en nuestros formatos de siempre (ganchos de arriba); anotar en `ideas_usadas.json` el campo `"estilo": "referencia"` o `"propio"` para comparar cuál rinde más.

Estilo referencia:
- **Animación 3D tipo Pixar** (personaje tierno, luz cálida, look de película), no dibujo plano.
- **El calor se ve**: perro o gato rojo/naranja brillante con ondas de calor, babeando, sobre cerámica al sol. Se entiende en el primer segundo sin audio.
- **Historia con voz en off y preguntas** ("¿y si te digo que puede ser mucho peor?"), tono identificable tipo "mi perro duerme en el piso y yo con ventilador".
- **Subtítulos palabra por palabra** con la palabra activa resaltada en un recuadro.
- **El producto solo en el giro final**; el reel que arrancó mostrando la manta ("El secreto") tuvo 663 likes contra 125.000 del que arrancó con el gato rojo.
- **CTA de comentario**: cerrar con "Comentá QUIERO y te mando el precio con envío gratis" (en el video y en la descripción). Los otros dos formatos que rinden en esa cuenta: educativo "qué hacer si tu perro tiene golpe de calor — guardalo" y escenas identificables de dueño + perro.

## Plan de prueba (desde 24/12, 7 días; después se compara y se ajusta)
Sin dejar nuestros formatos: se suman estas pruebas a la tanda diaria.
- **2 por día: hook "animal rojo de calor" + pregunta de culpa** ("¿sabías que tu perro…?", "puede ser mucho peor… y ese es tu perrito"). Es el patrón de los reels de 1M+ de homess.pe (el contenido de mascotas sin calor ahí no pasa de 10k).
  - **Rotar el estilo visual del MISMO hook** para ver cuál pega más: día a día alternar **3D tipo Pixar**, **animado 2D/cartoon** y **realista** (perro real con filtro térmico rojo y ondas de calor). Registrar en `ideas_usadas.json` `"render": "3d" | "animado" | "real"`.
- **1 por día de humor/tendencia identificable**: ej. el dueño acostado en la manta del perro ("yo usando la manta de mi perro cuando lo sacan al parque"), "imaginate vos con un abrigo de piel a 38°".
- **1 por semana educativo**: "qué hacer si tu perro sufre un golpe de calor — guardalo" (salud, guardados, autoridad).
- **El resto**: nuestros formatos de siempre (ganchos de arriba).
- **Todos** cierran con "Comentá QUIERO y te mando el precio con envío gratis" (video + descripción).
- En `ideas_usadas.json` agregar `"prueba": "rojo" | "humor" | "educativo" | "propio"` para comparar vistas, compartidos y comentarios al día 7.

## Si algo falla
- Canva sin cupo de IA o un video que no sale: seguir con los que salieron (mejor 1 bueno que 3 malos) y avisarle a Felipe.
- Un video con la manta deformada, otro producto o texto raro en pantalla: no se sube; se regenera esa parte una vez.
