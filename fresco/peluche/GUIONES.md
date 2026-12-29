# FRESCO · motor peluche: cómo se escriben los guiones

Desde el 29/12/2026 los reels originales de FRESCO salen con este estilo: perro peludo 2D dibujado por código, voz de hombre
gratis, subtítulos grandes, 25–45 s. **No se usa Canva.** Claude escribe los guiones; GitHub (`fresco-peluche`, 03:10) hace
los videos, los controla y los deja en `fresco/cola`; `fresco.yml` los publica solo.

## Tarea diaria de Claude (3 guiones nuevos)
1. Leer `guiones.json` entero (no repetir gancho, situación ni cierre), `usados.json`, `../reciclados.json` (`_vistas`), `../dm_por_reel.json`
   (QUIERO por reel) y las últimas entradas de `../publicados.json`.
2. Medir: para cada reel `peluche/*` con 3 días o más, anotar en `aprendizajes.md` vistas, QUIERO, gancho y **por qué** funcionó o no.
3. Escribir 3 guiones al final de `guiones.json`: 2 usan el tipo de gancho que mejor anduvo con otra situación, 1 prueba algo nuevo.
   Si un tipo de gancho queda abajo del promedio dos veces seguidas, se deja.
4. `python3 fresco/peluche/producir.py --validar` tiene que dar 0 problemas. Mirar cómo quedan:
   `python3 fresco/peluche/vista.py <ids>` → `trabajo/vista.jpg` (textos que se pisan o se cortan = corregir).
5. Commit y push a main. Tiene que haber siempre 3 o más guiones sin usar.
6. Una vez por semana, si hace falta un gancho que no existe, agregar UNA escena nueva en `scenes.js` (con sus efectos en
   `sfx_escenas.json`), con `node --check` y `vista.py`. No tocar las que ya andan.

## Lo que aprendimos de los virales del rubro (@patafrescaar, 29/12: 493 mil, 56 mil, 49 mil y 47 mil vistas)
- **El gancho decide todo.** Sus reels flojos (1.300–2.700) tienen el mismo cuerpo que los virales: solo cambia el arranque.
- Ganchos que explotaron: situación reconocible (noche de calor y el perro frente al ventilador), "¿sabías que tu perro…?",
  una pose graciosa que el dueño ya vio, y competencia "vos contra él" con puntaje.
- Se entiende **sin sonido**: rojo = calor, vuelve a su color en la manta.
- Primero enseña, después vende: la manta aparece hacia la mitad, nunca antes.
- Una sola idea por video, frases cortas, un plano por frase, cierre "Comentá QUIERO".
- No copiar sus textos, personajes ni dibujos. Se toma la estructura, nunca la pieza.

## Variar siempre (pedido de Tomi, 29/12)
Guiones y ganchos **propios y distintos cada día**. De los virales se usa el *por qué pegaron*, nunca el texto ni la situación tal cual.
- Antes de escribir cada guion, decidir qué motor viral usa: (a) escena que el dueño ya vivió, (b) dato que lo sorprende, (c) humor o pose
  graciosa, (d) competencia o puntaje, (e) culpa tierna, (f) dato útil para guardar o mandar. Anotarlo en `"porque"`.
- No repetir `formato` ni escena de arranque de los 4 guiones anteriores (el validador lo controla), y rotar también el color del perro.
- **El medio también cambia**: no usar siempre `patitas` + `mudanza`. Como mucho uno de cada dos guiones explica lo de las patitas.
- Variar el remate antes del `cta`: humor, ternura, alivio o vuelta al gancho del principio.
- Situaciones para explorar: se cortó la luz, visita que no quiere irse, perro viejito, cachorro, departamento sin patio, vuelta de la plaza,
  siesta de domingo, el dueño que duerme en el piso, el perro que te roba el lugar, mudanza, día de lluvia pegajoso, noche de asado.

## Reglas del guion
- 7 a 16 líneas, 55 a 115 palabras. Rioplatense, de vos. Números en letras.
- La línea 1 es el gancho: máximo 14 palabras, situación concreta o pregunta.
- La manta entra entre el 25 % y el 75 %. Después va `sin_sin_sin`. Última línea: escena `cta`, con "Comentá quiero, y te mando el link".
- FRESCO: se siente fresca al acostarse; sin enchufe, sin agua, sin gel; Mediana 50x40 y Grande 90x60. **No inventar** temperaturas,
  horas, cifras, estudios, reseñas ni avales. Temas de salud: general y prudente ("ante la duda, tu veterinario"); nunca que la manta
  previene o cura un golpe de calor.
- `perro`: caramelo, negro, gris, blanco o chocolate (rotar). `formato`: el tipo de gancho (sirve para medir).
- No empezar una frase con "Él": la voz se lo come (decir "tu perro").
- Evitar palabras que la voz traba (transpirás muy al principio de una frase, siglas, inglés).

## Escenas (`e`) y opciones (`p`)
Ganchos: `ventilador` · `noche` {hora:"3:14"} · `vereda` (huevo frito) · `auto` · `termica` · `heladera` · `tapado` + `no_sacar` ·
`opciones` {ops:[3 textos cortos], ok:0-2 (sin ok = todavía no revela)} · `mito` {texto, palabra:"mentira" (cuándo cae el sello), verdad:true}
Problema: `asi_vive` · `vos_transpiras` · `patitas` · `jadea` · `busca_piso` · `jadea_y_piso` · `mudanza` (cambia de lugar con la valija) ·
`senal` {n:1 jadea, 2 en el piso, 3 inquieto} · `dato` {texto ≤ 24 letras, frio:true} · `señor` {frio:true, cansado:true}
Producto: `manta` (decir "Fresco") · `sin_sin_sin` (decir enchufe, agua, gel) · `apoyala` (decir "listo") · `se_acuesta` · `siesta` · `cta`
