"""Guiones: Gemini escribe, estas reglas revisan. Serie A "Curiosidades del verano" y serie B "La Jirafa responde".

Los datos salen de config/temas_curiosidades.json (ya revisados) y config/productos_ia.json. Cuando se terminan los temas,
Gemini propone nuevos y una segunda consulta con búsqueda los verifica antes de usarlos.
"""
import re, json, random
from motor_ia import gemini
from motor_ia.comun import J, guardar, hoy, norm, registrar, SinServicio

USADOS = 'config/guiones_usados.json'; TEMAS = 'config/temas_curiosidades.json'
HOOKS = {'pregunta': 'una pregunta corta que la gente se hizo alguna vez', 'imagen_rara': 'una afirmación que describe una imagen absurda que se ve en la primera escena',
         'dato_raro': 'el dato más increíble dicho sin vueltas', 'desafio': 'un desafío o apuesta al que mira', 'mito': 'algo que todos creen y es mentira'}
PROHIBIDO = [(r'\bdescuento|\boferta|\bpromo|\brebaj|\d+ ?% off|\bcuotas\b', 'descuentos o promociones'),
             (r'\bllega (en|hoy|mañana)|\ben \d+ d[ií]as\b|\b(24|48|72) ?h|\benv[ií]o\b', 'plazos o envíos'),
             (r'mercado ?libre', 'Mercado Libre (el CTA es la web)'),
             (r'quedan poc|últim[oa]s unidades|stock', 'urgencia falsa'),
             (r'\b(lo|la) compré\b|\bme llegó\b|\bcomo cliente\b|\brecomiendo\b', 'testimonio inventado'),
             (r'\b(vosotros|tú|tienes|puedes|quieres|piscina|alberca|ordenador|coche|césped artificial)\b', 'español que no es rioplatense'),
             (r'\bprofesional|garantizad|\bel mejor\b|\bla mejor\b', 'promesa exagerada')]
CTA = re.compile(r'web de marea|link en el perfil', re.I)
CIERRE = re.compile(r'coment|mand[aá]sel|te leo|etiquet', re.I)

ESQUEMA = '''{"titulo": "título corto", "gancho_pantalla": "2 a 6 palabras EN MAYÚSCULAS para el primer segundo", "tipo_hook": "%s",
 "escenas": [{"texto": "lo que se dice en esta escena, tal cual", "visual": "descripción EN INGLÉS de la imagen: quién, qué hace, dónde, plano", "mascota": true/false, "producto": true/false, "efecto": "splash|burbujas|sol|frio|ninguno"}],
 "caption": "1 o 2 líneas para el post, como le escribirías a un amigo, con gancho o pregunta, sin hashtags", "hashtags": ["#5", "#hashtags"]}'''

REGLAS = '''REGLAS DEL TEXTO HABLADO
- Entre 100 y 112 palabras en total, repartidas en 8 escenas. Cada escena, una o dos frases cortas (10 a 16 palabras).
- Español rioplatense con voseo, como habla la gente en Buenos Aires. Palabras simples. Nada de "piscina", "tú", ni frases de publicidad.
- La escena 1 es el gancho: una frase de menos de 9 palabras que arranca ya, sin "hola" ni "sabías que".
- Cada escena tiene que dar ganas de escuchar la siguiente: preguntas que se responden después, giros, comparaciones graciosas.
- Escribí los números en palabras en el texto hablado ("mil litros", "un metro noventa y tres"). Sin siglas, símbolos ni emojis.
- Usá SOLO los datos que te doy. No agregues cifras, estudios, medidas ni tiempos que no estén.
- Prohibido: descuentos, precios, cuotas, envíos, plazos, "Mercado Libre", urgencia, testimonios, "el mejor".
- Si aparece gente en el agua, hay un adulto mirando.

REGLAS DE LAS IMÁGENES (campo visual, en inglés)
- Cada imagen muestra literalmente lo que se dice, con una idea visual exagerada o graciosa que se entienda sin sonido. La primera tiene que ser la más rara.
- Los personajes son animales de dibujito: una familia de carpinchos (capybaras) en malla, un perro salchicha, un hornero. Nunca chicos ni personas realistas. Nunca personajes conocidos.
- Escribí siempre de qué animal se trata (capybara, dachshund, hornero). A la pileta llamala solo "the pool" y a la mascota solo "the giraffe mascot".
- Cada escena pasa en un lugar concreto y lleno de detalles (patio con parrilla y medianera, vereda, terraza, quincho, abajo del agua). Nunca fondo liso.
- Un solo foco por imagen, personaje grande y centrado, acción clara. Variá los planos: primer plano, plano general, desde arriba, desde abajo del agua.
- No pidas textos, carteles, números, relojes ni pantallas. No describas el estilo artístico (se agrega solo) ni los colores de la mascota o de la pileta (se agregan solos).
- "mascota": true solo si el personaje de la jirafa actúa en la imagen (en Curiosidades, casi nunca). "producto": true si se ve la pileta.'''


def elegir_tema(serie, rnd):
    T = J(TEMAS); L = T['temas' if serie == 'A' else 'preguntas_b']
    libres = [t for t in L if not t.get('usado')]
    if serie == 'A' and len(libres) < 4:
        try: L += proponer(L); guardar(TEMAS, T); libres = [t for t in L if not t.get('usado')]
        except SinServicio as e: registrar('temas_nuevos_fallo', detalle=str(e)[:200])
    if not libres:                                              # todas usadas: vuelve la más vieja, con otro ángulo
        libres = sorted(L, key=lambda t: t['usado'])[:3]
    ult = [u.get('producto') for u in (J(USADOS, []) or [])[-3:]]
    otros = [t for t in libres if t.get('producto') not in ult] or libres
    return rnd.choice(otros[:6])


def proponer(L):
    ya = '; '.join(t['pregunta'] for t in L)
    N = gemini.json_('Proponé 8 preguntas curiosas para videos cortos sobre verano, agua, calor, chicos, piletas y física del agua, para familias argentinas. '
                     f'No repitas ninguna de estas: {ya}. El dato tiene que ser ciencia o historia establecida, nada dudoso ni médico delicado. '
                     f'Producto, uno de: {", ".join(J("config/productos_ia.json")["productos"])}. '
                     'JSON: [{"id": "una_palabra", "pregunta": "¿...?", "dato": "3 o 4 frases con el dato exacto", "producto": "..."}]', temp=1.1, para='temas')
    ok = []
    for t in N[:8]:
        if not all(isinstance(t.get(k), str) for k in ('id', 'pregunta', 'dato', 'producto')) or t['producto'] not in J('config/productos_ia.json')['productos']: continue
        r = gemini.buscar(f'Verificá con fuentes si TODO esto es correcto: "{t["pregunta"]} {t["dato"]}". Empezá la respuesta con la palabra CORRECTO o DUDOSO y después explicá en una línea.')
        if r.strip().upper().startswith('CORRECTO'): ok.append({**t, 'verificado': hoy(), 'origen': 'gemini'})
    registrar('temas_nuevos', propuestos=len(N), aprobados=[t['id'] for t in ok]); return ok


def revisar(g, serie):
    """Fallas que obligan a reescribir."""
    f = []; E = g.get('escenas') or []
    if not 6 <= len(E) <= 10: f.append(f'{len(E)} escenas: tienen que ser 8')
    if any(not (isinstance(e.get('texto'), str) and e['texto'].strip() and isinstance(e.get('visual'), str) and e['visual'].strip()) for e in E): return f + ['escena sin texto o sin visual']
    t = ' '.join(e['texto'] for e in E); n = len(t.split())
    mn = 88 if serie == 'A' else 96                      # La Jirafa habla más rápido
    if not mn <= n <= 120: f.append(f'{n} palabras: tienen que ser entre {mn + 6} y 114')
    if E and len(E[0]['texto'].split()) > 11: f.append('el gancho es largo: menos de 9 palabras')
    if re.search(r'\d', t): f.append('hay números en cifras en el texto hablado: escribilos en palabras')
    todo = t + ' ' + g.get('caption', '') + ' ' + g.get('gancho_pantalla', '')
    for rx, q in PROHIBIDO:
        m = re.search(rx, todo, re.I)
        if m: f.append(f'{q}: "{m.group(0)}"')
    if not CTA.search(t): f.append('falta el CTA hablado: "Encontrala en la web de Marea" o "link en el perfil"')
    if not CIERRE.search(' '.join(e['texto'] for e in E[-2:])): f.append('falta el cierre con interacción en las últimas dos escenas')
    if not 1 <= len(g.get('gancho_pantalla', '').split()) <= 7: f.append('gancho_pantalla: 2 a 6 palabras')
    if sum(bool(e.get('producto')) for e in E) < 2: f.append('la pileta tiene que verse en al menos 2 escenas')
    if serie == 'B' and sum(bool(e.get('mascota')) for e in E) < 4: f.append('la jirafa tiene que verse en al menos 4 escenas')
    if any(re.search(r'\b(child|children|kid|kids|boy|girl|toddler|baby human)\b', e['visual'], re.I) for e in E): f.append('hay chicos en las imágenes: usá la familia de carpinchos')
    us = J(USADOS, []) or []
    if any(norm(u.get('hook', '')) == norm(E[0]['texto']) for u in us if E): f.append('ese gancho ya se usó')
    return f


def escribir(serie, tema, tipo_hook, pistas=''):
    P = J('config/productos_ia.json'); p = P['productos'][tema['producto']]
    us = [f"- {u['hook']} ({u['tema']})" for u in (J(USADOS, []) or [])[-60:]]
    if serie == 'A':
        enc = f'''Escribí el guion de un reel de la serie "Curiosidades del verano". Es entretenimiento: la gente lo mira porque quiere saber la respuesta. La pileta aparece en las escenas, pero no se vende hasta el final.
TEMA: {tema['pregunta']}
DATOS VERIFICADOS (lo único que podés afirmar): {tema['dato']}
PILETA QUE APARECE: {p['decir']} (se ve en 3 o 4 escenas como parte de la acción; no describas sus características)
CIERRE: penúltima escena, invitación suave: "{p['decir'].capitalize()} que viste está en la web de Marea" o "link en el perfil". Última escena, interacción: "¿Vos lo sabías? Te leo en los comentarios" o "Mandáselo a alguien que tenga pileta" (podés variarlo un poco).'''
    else:
        enc = f'''Escribí el guion de un reel de la serie "La Jirafa responde". Habla en primera persona La Jirafa, la mascota inflable de Marea: canchera, exagerada, un poco dramática, con humor argentino blanco. Se ríe de la situación, nunca del que pregunta. Es un personaje: no dice que compró nada.
PREGUNTA O COMENTARIO TÍPICO QUE CONTESTA: "{tema['pregunta']}" (en pantalla aparece como cartel; la escena 1 es la reacción de La Jirafa a eso, con chispa)
PRODUCTO: {p['nombre']}. DATOS (lo único que podés afirmar): {'; '.join(p['datos'] + P['comunes'])}
{('OJO: ' + tema['ojo']) if tema.get('ojo') else ''}
Acá sí se vende: la respuesta honesta, un beneficio concreto y el CTA. Al menos tres chistes o comparaciones absurdas repartidos. Elegí solo 2 o 3 datos, los que contestan la pregunta: no recites la ficha del producto. Tiene que sonar a personaje hablando, no a publicidad: que se queje, se agrande, se ofenda, cuente una anécdota de inflable.
CIERRE: "{p['encontra']} en la web de Marea" o "link en el perfil", y una interacción corta ("Mandáselo a...", "Contame en los comentarios...").'''
    base = f'''Sos guionista de videos cortos argentinos que se hacen virales. {enc}
TIPO DE GANCHO: {tipo_hook} ({HOOKS[tipo_hook]}).
{REGLAS}
GANCHOS Y TEMAS YA USADOS (no repetir ni parafrasear):
{chr(10).join(us) or '- ninguno todavía'}
{('LO QUE APRENDIMOS DE LAS MÉTRICAS: ' + pistas) if pistas else ''}
Respondé solo este JSON:
{ESQUEMA % tipo_hook}'''
    fallas = []; g = {}
    for k in range(5):
        extra = f'\n\nTu versión anterior tenía estas fallas, corregilas todas:\n- ' + '\n- '.join(fallas) + f'\nVersión anterior: {json.dumps(g, ensure_ascii=False)}' if fallas else ''
        g = gemini.json_(base + extra, temp=1.0, para='guion')
        if isinstance(g, list): g = g[0] if g else {}
        fallas = revisar(g, serie)
        if not fallas: break
        print(f'guion {k + 1}:', fallas, flush=True)
    else: raise SinServicio(f'el guion no pasó las reglas: {fallas}')
    for e in g['escenas']:
        if e.get('mascota') and 'giraffe' not in e['visual'].lower(): e['mascota'] = False
        if e.get('producto') and 'pool' not in e['visual'].lower() and 'slide' not in e['visual'].lower(): e['visual'] = e['visual'].rstrip('. ') + ', next to the pool'
    for e in g['escenas']: e['texto'] = nombres(e['texto'])
    g['caption'] = nombres(g['caption'])
    g.update(serie=serie, tema=tema['id'], pregunta=tema['pregunta'], producto=tema['producto'], tipo_hook=tipo_hook)
    return g


def nombres(t):
    """Nombres propios bien escritos en los subtítulos."""
    for a, b in (('marea', 'Marea'), ('banzai', 'Banzai'), ('lona mor', 'lona Mor'), ('soak and splash', 'Soak and Splash'), ('rip curve', 'Rip Curve'), ('parque acuático', 'Parque Acuático')): t = re.sub(rf'\b{a}\b', b, t, flags=re.I)
    return t


def anotar_uso(g, rid):
    us = J(USADOS, []) or []
    us.append({'id': rid, 'fecha': hoy(), 'serie': g['serie'], 'tema': g['tema'], 'producto': g['producto'], 'tipo_hook': g['tipo_hook'], 'hook': g['escenas'][0]['texto']})
    guardar(USADOS, us)
    T = J(TEMAS)
    for t in T['temas' if g['serie'] == 'A' else 'preguntas_b']:
        if t['id'] == g['tema']: t['usado'] = hoy()
    guardar(TEMAS, T)
