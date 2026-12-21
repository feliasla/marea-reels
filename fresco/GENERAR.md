# FRESCO · cómo se generan los reels del día

Esto lo sigue Claude en la tarea programada de cada mañana. Lo que publica es `fresco/publicar.py` (GitHub Actions, 5 turnos por día).

## Qué es FRESCO
Manta refrescante para perros y gatos (Argentina). Se siente fresca apenas se acuestan: **sin enchufe, sin agua y sin gel**. Dos tamaños: Mediana 50x40 y Grande 90x60. Envío gratis a todo el país. 30% OFF llevando 2. Se compra en frescoarg.myshopify.com (link en la bio).
No inventar otros datos (nada de "baja X grados", "dura X horas", reseñas o cifras).

## Cada día
0. **Primero** terminar lo que quedó a medias en `fresco/partes/` (cada `.json` dice qué parte falta y su guion); después de unirla, borrar esa parte de `fresco/partes/`.
   Canva gratis corta después de 1-2 videos seguidos ("uso de IA pausado"): mandá **un video por vez**, esperá ~5 min entre uno y otro, y si dice pausado sin hora, cortá por hoy y dejá guardada la parte hecha en `fresco/partes/`.
1. Leer `fresco/ideas_usadas.json` y **no repetir** gancho, personaje ni formato de los últimos 10 días.
2. Escribir **3 reels nuevos** de 30 s, cada uno con un formato distinto y **un gancho visual de la lista de abajo** (rotar):
   perro que habla (raza distinta cada vez) · gata diva / gato que habla · dato curioso "3 señales de calor" · "cómo enfría sin enchufe" · POV del perro · plastilina / claymation · mockumentary / entrevista · humor de depto sin patio · reseña escéptica ("pensé que era humo") · antes/después de la siesta.
   Gancho en el primer segundo. Lenguaje rioplatense ("vos"), simple, frases cortas. Cierre: "link en la bio".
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

## Si algo falla
- Canva sin cupo de IA o un video que no sale: seguir con los que salieron (mejor 1 bueno que 3 malos) y avisarle a Felipe.
- Un video con la manta deformada, otro producto o texto raro en pantalla: no se sube; se regenera esa parte una vez.
