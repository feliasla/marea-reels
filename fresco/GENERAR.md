# FRESCO · cómo se generan los reels del día

Esto lo sigue Claude en la tarea programada de cada mañana. Lo que publica es `fresco/publicar.py` (GitHub Actions, 5 turnos por día).

## Qué es FRESCO
Manta refrescante para perros y gatos (Argentina). Se siente fresca apenas se acuestan: **sin enchufe, sin agua y sin gel**. Dos tamaños: Mediana 50x40 y Grande 90x60. Envío gratis a todo el país. 30% OFF llevando 2. Se compra en frescoarg.myshopify.com (link en la bio).
No inventar otros datos (nada de "baja X grados", "dura X horas", reseñas o cifras).

## Cada día
1. Leer `fresco/ideas_usadas.json` y **no repetir** gancho, personaje ni formato de los últimos 10 días.
2. Escribir **3 reels nuevos** de 30 s, cada uno con un formato distinto (rotar):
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
5. Sumar cada reel a `fresco/ideas_usadas.json` (fecha, formato, personaje, gancho) y hacer commit + push a `main`.
   Los subtítulos (blanco con la palabra activa en verde) los pone `publicar.py` al publicar.

## Si algo falla
- Canva sin cupo de IA o un video que no sale: seguir con los que salieron (mejor 1 bueno que 3 malos) y avisarle a Felipe.
- Un video con la manta deformada, otro producto o texto raro en pantalla: no se sube; se regenera esa parte una vez.
