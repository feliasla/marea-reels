"""Lote 1 (Navidad, Año Nuevo y Reyes) pasado a specs renderizables.

Fuente: doc "Lote 1: guiones Navidad, Año Nuevo y Reyes" + estrategia de contenido.
Cambios respecto del doc para respetar SPEC.md (nada de datos inventados) y HOOKS.md (sin repetir ganchos en 14 días):
- "Se arma en 5 minutos" y "no se rompe en una semana" no se usan: no hay dato comprobado de tiempos ni durabilidad.
- "Quedan pocas para Navidad" no se usa: hay más de 1000 unidades de cada modelo, sería falso.
- Los de medidas, edades y precios esperan datos reales de las publicaciones de ML (ver content/EDITOR.md).
Uso: python content/lote1_specs.py  -> escribe specs/2026-12-05/* y specs/2026-12-06/*
"""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ML_POST = 'Mercado Libre: buscá MAREA · Web: link en el perfil'

def T(text, y, size=96, color='white', **k): return dict(type='text', text=text, y=y, size=size, color=color, **k)
def P(text, y, size=56, **k): return dict(type='pill', text=text, y=y, size=size, **k)
def E(char, y, size=150, **k): return dict(type='emoji', char=char, y=y, size=size, **k)

SPECS = [
 # ---------------- 5/12 ----------------
 dict(id='2026-12-05-1', title='POV: Navidad con 35 grados', rol='alcance', cta='ml', guion='Lote 1 #3',
  hipotesis='Humor costumbrista de Navidad con calor: ¿retiene más que el dato útil?',
  voice_text='Navidad en Argentina. Treinta y cinco grados a la sombra. Los grandes, transpirando con el vitel toné. Los chicos, con el gorrito de Papá Noel, pero adentro de la pileta. Los primos se pelean por el tobogán, y el abuelo pregunta por qué en las películas siempre hay nieve. Nadie le contesta: están todos en el agua. Así es la Navidad acá, y está perfecta. Si querés esa foto en tu patio, buscá Marea en Mercado Libre.',
  post=[f'POV: Navidad argentina con 35° 🎅☀️ ¿Así es en tu casa?\n\n{ML_POST}\n#navidad #pileta #verano #humor #familia'],
  scenes=[
   dict(at=0, bg='navy', items=[T('POV:', 330, 110, 'navy', box=True), T('Navidad', 500, 140), dict(type='counter', to=35, suffix='°', y=900, size=260, at='Treinta'), E('🥵', 1220, 170, bounce=True, at='sombra')]),
   dict(at='grandes', bg='cover:par_life.jpg', items=[T('los grandes:', 360, 90), P('transpirando con el vitel toné', 520, 52, icon='🍽️', at='transpirando')]),
   dict(at='chicos,', bg='photo:par_life.jpg', items=[E('🎅', 380, 190, bounce=True), T('los chicos:', 600, 96, 'yellow'), T('ADENTRO DEL AGUA', 1320, 96, 'navy', box=True, at='adentro')]),
   dict(at='primos', bg='cover:rip_life.jpg', items=[dict(type='cutout', img='jir.png', h=560, cy=900), T('pelea por el tobogán', 260, 80, 'yellow', at='tobogán')]),
   dict(at='abuelo', bg='navy', items=[E('👴', 700, 240), T('"¿y la nieve?"', 820, 100, at='nieve'), E('❄️', 1080, 150, at='nieve')]),
   dict(at='Nadie', bg='photo:soak_life.jpg', items=[dict(type='stamp', text='TODOS AL AGUA', y=900, size=110, color='green', at='agua')]),
   dict(at='Así', bg='photo:par_life.jpg', items=[T('Navidad argentina', 300, 96, 'yellow'), T('perfecta', 440, 110, at='perfecta'), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-05-2', title='Cinco minutitos más', rol='alcance', cta='ml', guion='Lote 1 #15',
  hipotesis='Humor de situación reconocible para padres: compartidos y etiquetas.',
  voice_text='Cuando les decís a los chicos que salgan de la pileta en cinco minutitos. Minuto uno: no escucharon. Minuto cinco: "un ratito más". Minuto veinte: ya negociaste la merienda adentro del agua. Hora dos: tienen los dedos como pasas y vos ya te pusiste la malla. Hora tres: el que no quiere salir sos vos. Etiquetá a quien le pasa esto todos los días. Las piletas, en Mercado Libre: buscá Marea.',
  post=[f'Cinco minutitos… que duran tres horas 😅 Etiquetá a quien le pasa\n\n{ML_POST}\n#mamas #papas #humor #verano #pileta'],
  scenes=[
   dict(at=0, bg='navy', items=[T('"5 minutitos"', 420, 120, 'yellow'), T('más y salen', 570, 90), E('⏱️', 900, 220, bounce=True)]),
   dict(at='uno:', bg='cover:par_life.jpg', items=[P('minuto 1', 330, 60, icon='⏱️'), T('no escucharon', 900, 100, 'white', box=False, at='escucharon'), E('🙉', 1150, 160, at='escucharon')]),
   dict(at='cinco:', bg='cover:soak_life.jpg', items=[P('minuto 5', 330, 60, icon='⏱️'), T('"un ratito más"', 900, 100, 'yellow', at='ratito')]),
   dict(at='veinte:', bg='cover:par_life.jpg', items=[P('minuto 20', 330, 60, icon='⏱️'), T('merienda en el agua', 880, 86, at='merienda'), E('🍪', 1100, 160, bounce=True, at='merienda')]),
   dict(at='dos:', bg='photo:soak_life.jpg', items=[P('hora 2', 330, 60, icon='🕑', bg='red', fg='white'), T('dedos como pasas', 1300, 80, 'navy', box=True, at='pasas'), E('🩱', 1100, 150, at='malla')]),
   dict(at='tres:', bg='red', items=[P('hora 3', 330, 60, icon='🕒'), T('el que no quiere', 760, 90), T('salir sos vos', 900, 120, 'yellow', at='vos')]),
   dict(at='Etiquetá', bg='navy', items=[E('📲', 420, 170, bounce=True), T('etiquetá a quien', 640, 88), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-05-3', title='¿Comprar una pileta por internet?', rol='confianza', cta='ml',
  guion='Estrategia: prioridad Mercado Libre',
  hipotesis='Bajar el miedo a comprar online con la protección de Mercado Libre: ¿sube clics a ML?',
  voice_text='¿Te da miedo comprar una pileta por internet? Te entiendo. Por eso vendemos en Mercado Libre. Uno: pagás con la plata protegida, y si algo no llega como esperabas, Mercado Libre te respalda. Dos: antes de comprar, leés las opiniones de otros padres que ya la tienen en el patio. Tres: si estás en zona Flex, te llega en el día. Son piletas Banzai originales. Buscá Marea en Mercado Libre.',
  post=[f'¿Comprar una pileta por internet? Así te cuidás 🛡️\n\nPiletas Banzai originales · {ML_POST}\n#mercadolibre #pileta #compraonline #verano'],
  scenes=[
   dict(at=0, bg='navy', items=[T('¿Comprar una pileta', 420, 88), T('POR INTERNET?', 560, 110, 'navy', box=True), E('😬', 900, 200, bounce=True, at='miedo')]),
   dict(at='Por', bg='navy', items=[P('Mercado Libre', 700, 72, icon='🛒', fg='navy', bg='ml'), T('por eso', 480, 90)]),
   dict(at='Uno:', bg='cover:bal_box.jpg', items=[dict(type='badge', n=1), T('pago protegido', 600, 100, 'yellow'), E('🛡️', 900, 200, at='protegida'), P('Mercado Libre te respalda', 1250, 54, at='respalda')]),
   dict(at='Dos:', bg='cover:par_life.jpg', items=[dict(type='badge', n=2), T('leé opiniones', 600, 100, 'yellow'), E('⭐', 900, 190, bounce=True, at='opiniones'), P('de padres que ya la tienen', 1250, 52, at='padres')]),
   dict(at='Tres:', bg='cover:rip_life.jpg', items=[dict(type='badge', n=3), T('zona Flex', 600, 110, 'yellow'), T('te llega en el día', 760, 80, at='llega'), E('🛵', 1000, 190, bounce=True, at='día')]),
   dict(at='Son', bg='cover:par_box.jpg', items=[dict(type='photo', img='par_box.jpg', crop=[5, 25, 235, 100], h=290, cy=560, **{'from': 'zoom'}), T('originales', 820, 110, 'yellow'), dict(type='mlweb', y=1080)]),
  ]),
 dict(id='2026-12-05-4', title='¿Es una Banzai original?', rol='confianza', cta='ml',
  guion='Banco de tonos: verdad incómoda (adaptado)',
  hipotesis='Autenticidad de marca como razón para elegirnos frente a copias.',
  voice_text='Antes de comprar una inflable, fijate esto. Primero, la marca: en la caja de una Banzai original está el logo, así. Segundo, quién te la vende: en Mercado Libre mirá la reputación del vendedor y cuántas ventas tiene. Tercero, las fotos: si son todas dibujos y ninguna del producto real, desconfiá. Nosotros vendemos Banzai originales, con fotos reales. Guardá este video para cuando la compres. Buscá Marea en Mercado Libre.',
  post=[f'3 cosas para no comprar una copia 👀 Guardalo para cuando compres\n\nPiletas Banzai originales · {ML_POST}\n#banzai #pileta #mercadolibre #verano'],
  scenes=[
   dict(at=0, bg='navy', items=[T('Antes de comprar', 400, 90), T('FIJATE ESTO', 560, 120, 'navy', box=True), E('🔍', 900, 200, bounce=True)]),
   dict(at='Primero,', bg='cover:par_box.jpg', items=[dict(type='badge', n=1), T('la marca', 330, 100, 'yellow'), dict(type='photo', img='par_box.jpg', crop=[5, 25, 235, 100], h=300, cy=820, **{'from': 'zoom'}, at='logo')]),
   dict(at='Segundo,', bg='navy', items=[dict(type='badge', n=2), T('quién te la vende', 420, 90, 'yellow'), P('reputación del vendedor', 760, 58, icon='🟢', at='reputación'), P('cuántas ventas tiene', 920, 58, icon='📦', at='ventas')]),
   dict(at='Tercero,', bg='navy', items=[dict(type='badge', n=3), T('las fotos', 420, 100, 'yellow'), dict(type='stamp', text='DESCONFIÁ', y=900, size=110, color='red', at='desconfiá')]),
   dict(at='Nosotros', bg='photo:par_life.jpg', items=[T('Banzai originales', 360, 96, 'yellow'), P('fotos reales', 520, 58, icon='📸', at='fotos')]),
   dict(at='Guardá', bg='navy', items=[E('📌', 420, 170, bounce=True), T('guardalo', 620, 100), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-05-5', title='El regalo que se usa todo el verano', rol='conversion', cta='ml', guion='Lote 1 #5 (adaptado)',
  valid_until='2026-12-24',
  hipotesis='Regalo de Navidad con ángulo de uso largo (todo el verano) y ML como cierre.',
  voice_text='¿Qué le regalás a un chico que ya tiene todo? Algo que no se guarda en un cajón el veinticinco a la tarde. Un regalo que se estrena en Navidad y se usa todo el verano: enero, febrero, cada tarde de calor. Jirafa con tobogán y rociador. Ballena con túnel de agua. Parque con arco que tira agua y aro de básquet. Elegí la suya en Mercado Libre, buscando Marea. Y con Flex, puede llegar a tiempo.',
  post=[f'El regalo que no queda en un cajón el 25 a la tarde 🎁☀️\n\n{ML_POST}\n#regalo #navidad #pileta #verano #niños'],
  scenes=[
   dict(at=0, bg='red', items=[T('¿Qué le regalás', 400, 96), T('a un chico que', 530, 86), T('YA TIENE TODO?', 680, 110, 'navy', box=True), E('🎁', 1000, 220, bounce=True)]),
   dict(at='cajón', bg='navy', items=[E('🗄️', 640, 200), T('25 a la tarde', 900, 100, 'yellow', at='veinticinco'), dict(type='stamp', text='AL CAJÓN', y=1150, size=100, color='red', at='tarde')]),
   dict(at='estrena', bg='photo:soak_life.jpg', items=[P('se estrena en Navidad', 330, 56, icon='🎄'), T('se usa todo el verano', 1320, 76, 'navy', box=True, at='verano')]),
   dict(at='Jirafa', bg='navy', items=[dict(type='cutout', img='jir.png', h=560, cy=820), P('tobogán + rociador', 1360, 56, at='tobogán')]),
   dict(at='Ballena', bg='navy', items=[dict(type='cutout', img='bal.png', h=520, cy=820), P('túnel de agua', 1360, 56, at='túnel')]),
   dict(at='Parque', bg='navy', items=[dict(type='cutout', img='par_front.png', h=540, cy=820), P('arco de agua + aro de básquet', 1360, 50, at='aro')]),
   dict(at='Elegí', bg='navy', items=[T('elegí la suya', 380, 100, 'yellow'), dict(type='mlweb', y=760), P('con Flex puede llegar a tiempo', 1200, 50, icon='🛵', bg='red', fg='white', at='Flex')]),
  ]),
 dict(id='2026-12-05-6', title='Regalo a último momento', rol='conversion', cta='ml', guion='Lote 1 #20 (adaptado a Flex)',
  valid_until='2026-12-24',
  hipotesis='Urgencia real (envío Flex en el día) en vez de escasez falsa.',
  voice_text='¿Todavía no compraste el regalo de Navidad? Tranqui, no sos el único. Tengo una solución que no es un par de medias. Si vivís en zona Flex de Mercado Libre, la pileta te llega el mismo día que la comprás. Hoy la pedís, hoy la tenés. Y el veinticuatro a la noche, cuando todos abren regalos, los chicos ya saben qué van a hacer el veinticinco. Buscá Marea en Mercado Libre y fijate si te llega hoy.',
  post=[f'¿Sin regalo todavía? Con Flex te llega en el día 🛵🎁\n\n{ML_POST}\n#regalo #navidad #ultimomomento #mercadolibre #pileta'],
  scenes=[
   dict(at=0, bg='red', items=[T('¿Todavía', 400, 100), T('SIN REGALO?', 560, 120, 'navy', box=True), E('😱', 900, 220, bounce=True)]),
   dict(at='Tranqui,', bg='navy', items=[T('tranqui', 520, 120, 'yellow'), P('no sos el único', 720, 56, at='único')]),
   dict(at='solución', bg='navy', items=[E('🧦', 600, 220), dict(type='stamp', text='NO', y=600, size=150, color='red', at='medias'), T('no son medias', 900, 90, at='medias')]),
   dict(at='Flex', bg='cover:rip_life.jpg', items=[P('zona Flex · Mercado Libre', 330, 54, icon='🛵', fg='navy', bg='ml'), T('te llega', 700, 110), T('EL MISMO DÍA', 860, 110, 'navy', box=True, at='mismo')]),
   dict(at='Hoy', bg='photo:par_life.jpg', items=[T('hoy la pedís', 360, 90, 'yellow'), T('hoy la tenés', 500, 90, at='tenés')]),
   dict(at='veinticuatro', bg='navy', items=[E('🎄', 520, 200, bounce=True), T('el 25 ya saben', 820, 90, 'yellow', at='veinticinco'), T('qué hacer', 950, 90, at='hacer')]),
   dict(at='Buscá', bg='navy', items=[dict(type='mlweb', y=700), P('fijate si te llega hoy', 1150, 56, icon='📍', bg='red', fg='white', at='hoy')]),
  ]),
 # ---------------- 6/12 ----------------
 dict(id='2026-12-06-1', title='Papá inflando la pileta', rol='alcance', cta='ml', guion='Lote 1 #14',
  hipotesis='Humor de papá (personaje): ¿más compartidos que el humor de chicos?',
  voice_text='Papá inflando la pileta, en cuatro etapas. Etapa uno: "dejá, la inflo yo, a pulmón". Etapa dos: se pone colorado y dice que es el calor. Etapa tres: aparece el inflador que estaba en el garaje desde el verano pasado. Etapa cuatro: la pileta llena, los chicos adentro, y papá en la reposera diciendo que fue facilísimo. Mandáselo al papá que es así. Y si todavía no tiene pileta, buscá Marea en Mercado Libre.',
  post=[f'Papá inflando la pileta en 4 etapas 😅 Mandáselo al papá que es así\n\n{ML_POST}\n#papas #humor #pileta #verano'],
  scenes=[
   dict(at=0, bg='navy', items=[T('Papá inflando', 400, 110), T('la pileta', 540, 110, 'yellow'), E('👨', 880, 220, bounce=True)]),
   dict(at='uno:', bg='navy', items=[dict(type='badge', n=1), T('"la inflo yo"', 600, 110, 'yellow'), P('a pulmón', 800, 64, icon='💨', at='pulmón')]),
   dict(at='dos:', bg='red', items=[dict(type='badge', n=2), E('😤', 640, 240, bounce=True), T('"es el calor"', 960, 100, at='calor')]),
   dict(at='tres:', bg='navy', items=[dict(type='badge', n=3), T('el inflador', 560, 110, 'yellow'), P('del garaje, del verano pasado', 760, 52, icon='🧰', at='garaje')]),
   dict(at='cuatro:', bg='photo:par_life.jpg', items=[dict(type='badge', n=4), T('"fue facilísimo"', 1320, 86, 'navy', box=True, at='facilísimo')]),
   dict(at='Mandáselo', bg='navy', items=[E('📲', 420, 170, bounce=True), T('mandáselo', 620, 100), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-06-2', title='Los veranos de cuando éramos chicos', rol='alcance', cta='ml', guion='Lote 1 #17',
  hipotesis='Nostalgia de los padres: retención y guardados.',
  voice_text='¿Te acordás de los veranos de cuando eras chico? La manguera en el patio. La siesta obligatoria que nunca dormías. El helado que se derretía más rápido de lo que lo comías. Volver adentro con los pies llenos de pasto. No hacía falta irse a ningún lado: el verano estaba en el patio. Tus hijos pueden tener ese mismo verano. Contame en los comentarios cuál era el tuyo. Y las piletas, en Mercado Libre: buscá Marea.',
  post=[f'¿Cuál era tu verano de chico? Contame 👇☀️\n\n{ML_POST}\n#nostalgia #infancia #verano #mamas #papas'],
  scenes=[
   dict(at=0, bg='night', items=[T('Los veranos de', 420, 96), T('CUANDO ÉRAMOS CHICOS', 560, 84, 'navy', box=True), E('☀️', 900, 200, bounce=True)]),
   dict(at='manguera', bg='night', items=[E('🚿', 700, 220), T('la manguera', 960, 100, 'yellow')]),
   dict(at='siesta', bg='night', items=[E('😴', 700, 220), T('la siesta "obligatoria"', 960, 80, 'yellow')]),
   dict(at='helado', bg='night', items=[E('🍦', 700, 220, bounce=True), T('derretido', 960, 100, 'yellow', at='derretía')]),
   dict(at='pasto', bg='cover:soak_life.jpg', items=[T('el verano', 600, 110), T('ESTABA EN EL PATIO', 760, 90, 'navy', box=True, at='patio')]),
   dict(at='hijos', bg='photo:par_life.jpg', items=[T('ese mismo verano', 360, 90, 'yellow')]),
   dict(at='Contame', bg='navy', items=[E('💬', 420, 170, bounce=True), T('¿cuál era el tuyo?', 620, 90), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-06-3', title='Mamás y papás, esto es para ustedes', rol='confianza', cta='ml', guion='Lote 1 #11',
  hipotesis='Tono amable dirigido a padres: guardados y preguntas.',
  voice_text='Mamás y papás, esto es para ustedes. Tres cosas que hacen el verano con chicos mucho más fácil. Una: no hace falta salir. Nada de cargar el auto, ni buscar estacionamiento, ni volver con todos dormidos. Dos: los ves desde la reposera, siempre cerca y sin perderlos de vista. Tres: cuando termina la temporada, se desinfla y se guarda hasta el año que viene. Guardá este video. Y buscá Marea en Mercado Libre.',
  post=[f'Mamás y papás: 3 cosas que hacen el verano más fácil ☀️ Guardalo\n\n{ML_POST}\n#mamas #papas #verano #crianza #pileta'],
  scenes=[
   dict(at=0, bg='navy', items=[T('Mamás y papás', 420, 110, 'yellow'), T('esto es para ustedes', 570, 80), E('☀️', 900, 200, bounce=True)]),
   dict(at='Una:', bg='cover:par_life.jpg', items=[dict(type='badge', n=1), T('no hace falta salir', 600, 88, 'yellow'), P('sin auto ni estacionamiento', 800, 52, icon='🚗', at='estacionamiento')]),
   dict(at='Dos:', bg='photo:soak_life.jpg', items=[dict(type='badge', n=2), T('siempre a la vista', 1320, 80, 'navy', box=True, at='cerca')]),
   dict(at='Tres:', bg='cover:bal_box.jpg', items=[dict(type='badge', n=3), T('se desinfla', 600, 100, 'yellow', at='desinfla'), T('y se guarda', 750, 100, at='guarda'), E('📦', 1000, 180, at='guarda')]),
   dict(at='Guardá', bg='navy', items=[E('📌', 420, 170, bounce=True), T('guardalo', 620, 100), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-06-4', title='Este tobogán dobla', rol='confianza', cta='ml', guion='Matriz: producto Rip Curve',
  hipotesis='Video de un solo producto (Rip Curve) para ver si el foco en uno convierte mejor.',
  voice_text='Este tobogán no es como los demás: dobla. Se llama Rip Curve. Los chicos se tiran de panza, toman la curva y terminan en el agua. ¿Por qué con curva? Porque una bajada recta se termina enseguida, y la curva la hace más larga y más divertida. Es una Banzai original, y la tenemos en Mercado Libre. Si tu hijo es de los que se tiran de cabeza a todo, es esta. Buscá Marea en Mercado Libre.',
  post=[f'El tobogán que dobla 🌀 Rip Curve de Banzai\n\n{ML_POST}\n#banzai #tobogan #pileta #verano'],
  scenes=[
   dict(at=0, bg='cover:rip_life.jpg', items=[T('Este tobogán', 400, 110), T('DOBLA', 560, 150, 'navy', box=True, at='dobla'), E('🌀', 900, 220, bounce=True, at='dobla')]),
   dict(at='Rip', bg='photo:rip_life.jpg', items=[P('Rip Curve', 330, 70, icon='🌊')]),
   dict(at='panza,', bg='photo:rip_life.jpg', items=[T('de panza', 1320, 100, 'navy', box=True), P('curva', 330, 64, icon='↪️', at='curva')]),
   dict(at='¿Por', bg='navy', items=[T('¿por qué curva?', 420, 100, 'yellow'), T('recta = corta', 700, 90, at='recta'), T('curva = más larga', 860, 90, 'yellow', at='larga')]),
   dict(at='Banzai', bg='cover:rip_box.jpg', items=[dict(type='photo', img='rip_box.jpg', h=760, cy=860, **{'from': 'zoom'}), T('Banzai original', 300, 90, 'yellow')]),
   dict(at='cabeza', bg='navy', items=[T('¿se tira a todo?', 400, 96, 'yellow'), T('es esta', 540, 110, at='esta'), dict(type='mlweb', y=1000)]),
  ]),
 dict(id='2026-12-06-5', title='Los Reyes llegan en enero', rol='conversion', cta='ml', guion='Lote 1 #8',
  valid_until='2027-01-05',
  hipotesis='Segunda ventana de regalo (Reyes) con el verano ya en marcha.',
  voice_text='Los Reyes Magos llegan en enero. Y en enero, ¿qué hace todo el mundo? Busca una pileta. Este año los Reyes pueden dejar algo que no se queda en el zapato: una pileta inflable con tobogán, para estrenar en pleno verano. Jirafa, Ballena, Parque, Rip Curve o Soak N Splash. Y si los Reyes vienen con poco tiempo, con Flex de Mercado Libre puede llegar en el día. Buscá Marea en Mercado Libre.',
  post=[f'Los Reyes llegan en enero… y la pileta también 👑☀️\n\n{ML_POST}\n#reyesmagos #regalo #pileta #verano'],
  scenes=[
   dict(at=0, bg='plum', items=[E('👑', 380, 200, bounce=True), T('Los Reyes', 600, 120, 'yellow'), T('llegan en enero', 750, 90)]),
   dict(at='¿qué', bg='navy', items=[T('en enero todos', 500, 90), T('BUSCAN PILETA', 660, 110, 'navy', box=True, at='Busca')]),
   dict(at='zapato:', bg='navy', items=[E('👞', 600, 220), dict(type='stamp', text='NO ENTRA', y=600, size=110, color='red', at='zapato:'), T('para pleno verano', 1000, 80, 'yellow', at='pleno')]),
   dict(at='Jirafa,', bg='navy', items=[dict(type='slot', imgs=['jir.png', 'bal.png', 'par_front.png', 'soak_cut.png'], labels=['Jirafa', 'Ballena', 'Parque', 'Soak N Splash'], y=820)]),
   dict(at='poco', bg='cover:rip_life.jpg', items=[P('Flex · Mercado Libre', 330, 58, icon='🛵', fg='navy', bg='ml'), T('puede llegar', 760, 100), T('EN EL DÍA', 910, 110, 'navy', box=True, at='día')]),
   dict(at='Buscá', bg='navy', items=[dict(type='mlweb', y=800)]),
  ]),
 dict(id='2026-12-06-6', title='Tres preguntas y te digo cuál', rol='conversion', cta='ml', guion='Lote 1 #10 (sin edades: faltan datos de ML)',
  hipotesis='Guía de elección por tipo de chico: reduce la duda y empuja a la compra.',
  voice_text='Tres preguntas y te digo qué pileta llevar. Primera: ¿se tira de todos lados? Entonces tobogán: Jirafa, Ballena o el Rip Curve con curva. Segunda: ¿le encanta mojar a los demás? El Parque Acuático, con arco que tira agua y aro de básquet. Tercera: ¿no para de correr? El Soak N Splash, para correr y deslizarse. ¿Cuál te salió? Contame abajo. Están todas en Mercado Libre, buscando Marea.',
  post=[f'3 preguntas y te digo cuál llevar 👇 ¿Cuál te salió?\n\n{ML_POST}\n#pileta #verano #regalo #mamas #papas'],
  scenes=[
   dict(at=0, bg='navy', items=[T('3 preguntas', 420, 120, 'yellow'), T('y te digo cuál', 570, 90), E('🤔', 900, 200, bounce=True)]),
   dict(at='Primera:', bg='navy', items=[dict(type='badge', n=1), T('¿se tira de todos lados?', 420, 74, 'yellow'), E('🛝', 760, 170), dict(type='slot', imgs=['jir.png', 'bal.png'], labels=['Jirafa', 'Ballena'], y=900, at='tobogán'), P('o Rip Curve', 1330, 56, at='Rip')]),
   dict(at='Segunda:', bg='cover:par_life.jpg', items=[dict(type='cutout', img='par_front.png', h=500, cy=900, at='Parque'), T('¿le encanta mojar?', 260, 80, 'yellow'), P('arco + aro de básquet', 1360, 54, at='arco'), dict(type='badge', n=2, y=150)]),
   dict(at='Tercera:', bg='cover:soak_life.jpg', items=[dict(type='cutout', img='soak_cut.png', h=480, cy=900, at='Soak'), T('¿no para de correr?', 260, 80, 'yellow'), P('Soak N Splash', 1360, 56, at='Soak'), dict(type='badge', n=3, y=150)]),
   dict(at='¿Cuál', bg='navy', items=[E('👇', 420, 170, bounce=True), T('¿cuál te salió?', 620, 96), dict(type='mlweb', y=1000)]),
  ]),
]


def main():
    for s in SPECS:
        n = len(s['voice_text'].split())
        assert 60 <= n <= 85, (s['id'], n)
        d = f"{ROOT}/specs/{s['id'][:10]}/{s['id']}"
        os.makedirs(d, exist_ok=True)
        s = dict(s, end={'sub': 'Buscá MAREA en Mercado Libre'})
        json.dump(s, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
        print(s['id'], n, 'palabras', s['rol'])


if __name__ == '__main__':
    main()
