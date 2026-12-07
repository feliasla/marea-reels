# Cómo escribir un guion nuevo (spec)

Cada video nuevo es una carpeta `specs/AAAA-MM-DD/<id>/spec.json` (30 por día). El workflow `voces` (00:40) le genera la voz con Chatterbox y el plan de las 05:10 lo pasa a `library/<id>/` y lo pone en la cola. **Cómo escribir los guiones: `GUIONES.md`.**

## Forma corta (recomendada): formato + guion, sin escenas
Si el spec no trae `scenes`, `engine/compose.py` las arma solas según el `formato` (ver la lista en `GUIONES.md`):
```json
{"id": "2026-12-08-3", "title": "…", "formato": "mito", "producto": "ballena", "gancho": "¿MITO O VERDAD?",
 "rol": "confianza", "cta": "ml", "hipotesis": "…", "voice_text": "…", "post": ["…"]}
```
Opcionales: `pantalla` ({"palabra del guion": "texto que aparece"}), `vs` + `vs_labels`, `chat_nombres` + `chat_grupo`, `voz` (`mujer`, `mujer-E`, `hombre-A`, `hombre-C`; si no está, rota sola), `valid_until`.

## Forma larga: escenas a mano

```json
{
  "id": "2026-12-01-1",
  "title": "Nombre corto",
  "voice_text": "Guion completo para la voz, 65–80 palabras, voseo.",
  "post": ["Texto de la publicación (puede haber varios: los reciclados rotan)"],
  "end": {"sub": "Buscá MAREA en Mercado Libre"},
  "scenes": [
    {"at": 0, "bg": "navy", "items": [ ... ]},
    {"at": "Jirafa", "bg": "cover:par_life.jpg", "items": [ ... ]}
  ]
}
```

- `end: false` = sin placa final (para videos en loop).
- `hipotesis`: una línea con qué se prueba y por qué (se usa para aprender del ranking).
- `cta`: `ml` (buscá MAREA en Mercado Libre), `web` o `comentario` (pide comentar una palabra = lead caliente).
- `rol`: `alcance`, `confianza` o `conversion` (rol en el funnel; TikTok/Shorts reparten la cola por rol: 30/30/40 en diciembre, 50/30/20 desde enero).
- `valid_from` / `valid_until`: `AAAA-MM-DD`. Fuera de esas fechas no se programa en TikTok/Shorts (ej.: Navidad hasta el 24, Reyes hasta el 5/1).
- `post_tiktok`, `post_youtube`, `yt_title`: textos propios por plataforma (opcionales; si no están, se arman del primer `post` con Mercado Libre primero).
- `scenes[].at`: palabra del guion donde arranca la escena (primera aparición después de la escena anterior). La primera es `0`.
- `bg`: `navy` (cambia de color en los reciclados), `dark`, `red`, `yellow`, `cover:<img>` (foto desenfocada), `photo:<img>` (foto nítida con viñeta). `crop: [x0,y0,x1,y1]` opcional.
- Cada item puede tener `at` (palabra donde aparece), `until` (palabra donde se va) o `keep: true` (queda hasta el final).

## Items

| type | campos |
|---|---|
| `photo` | `img`, `crop`, `h` (900), `w` (940), `cy` (820), `from` (`right`/`zoom`) |
| `cutout` | `img` (png recortado), `h` (520), `cy` (820) — sobre panel celeste |
| `text` | `text`, `y`, `size`, `color` (white/yellow/navy/red/green), `box` (fondo amarillo), `pulse` |
| `pill` | `text`, `y`, `size`, `fg`, `bg`, `icon` (emoji), `pulse` |
| `stamp` | `text`, `color` (red/green), `y`, `size`, `rot` — sello + temblor |
| `counter` | `to`, `from`, `y`, `size`, `dur`, `suffix` |
| `big_reveal` | `text`, `size`, `y`, `sub` — número/palabra gigante con explosión |
| `emoji` | `char`, `x`, `y`, `size`, `bounce` |
| `badge` | `n` — número en círculo amarillo arriba a la izquierda |
| `mlweb` | — carteles "Mercado Libre → buscá MAREA" y "Web → link en el perfil" (aparecen con las palabras "Mercado" y "web") |
| `slot` | `imgs`, `labels`, `y` — tarjetas que cambian rápido |
| `confetti`, `ring` | — |

Los subtítulos karaoke salen solos (zona y≈1500–1650: no poner nada ahí).

## Fotos disponibles (`assets/`)
`jir.png`, `jir_top.png` (Jirafa recortada) · `bal.png`, `bal2.png` (Ballena recortada) · `bal_box.jpg` (usar `crop: [190,128,628,370]`) · `par_front.png` (Parque recortado) · `par_life.jpg` (Parque con chicos) · `par_box.jpg` (caja; aro y arco: `crop: [225,120,630,330]`; logo Banzai: `crop: [5,25,235,100]`) · `rip_life.jpg`, `rip_box.jpg` (Rip Curve) · `soak_life.jpg`, `soak_cut.png` (Soak N Splash).
Para sumar fotos o clips reales: agregarlos a `assets/`.

## Reglas de contenido
- 50–70 palabras (Chatterbox habla ~2,7 palabras/s: ≈20–27 s). Si pasa de 31 s se acelera sola.
- Bg extra: `clip:<archivo>@<seg>` (toma real de `assets/clips/`). Items extra: `bubble` (chat), `ticker` (zócalo), `headline`, `check`, `vs`, `bars` (franjas de cine).
- Nada de datos inventados (durabilidad, tiempos de inflado, ventas). Si se sugiere comprar: Mercado Libre (buscá MAREA) o la web (link en el perfil).
- No repetir ganchos: ver `HOOKS.md`.
- Probar en local: `python engine/render.py specs/<fecha>/<id>/spec.json /tmp/x.jpg --stills 0.5,5,10,15,20` (requiere voice.mp3 + words.json).
