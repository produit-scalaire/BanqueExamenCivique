# Assemble index.html (une seule page, utilisable hors connexion) depuis template.html + ../questions.json.
#   python source/build_data.py   # (re)génère questions.json
#   python source/build.py        # génère index.html
import json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# ADRESSES : à changer ici seulement si le dépôt déménage
REPO_URL = 'https://github.com/produit-scalaire/BanqueExamenCivique'
PAGE_URL = 'https://produit-scalaire.github.io/BanqueExamenCivique/'
DESC = "Outil personnel et non officiel pour réviser les questions de connaissance de l'examen civique (CSP, CR, naturalisation) : cartes, historique et examen blanc."
FAV = "data:image/svg+xml," + __import__('urllib.parse').parse.quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 30"><rect width="30" height="30" rx="5" fill="#000091"/>'
    '<path d="M8 15.5l4.5 4.5L22 10" stroke="#fff" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
META = f'''<meta name="description" content="{html.escape(DESC)}">
<meta name="theme-color" content="#000091">
<link rel="icon" href="{FAV}">
<meta property="og:type" content="website">
<meta property="og:title" content="Examen civique · révision (non officiel)">
<meta property="og:description" content="{html.escape(DESC)}">
<meta property="og:url" content="{PAGE_URL}">'''

t = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
d = json.load(open(os.path.join(ROOT, 'questions.json'), encoding='utf-8'))
data = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
for k, v in {'__META__': META, '__REPO__': REPO_URL}.items():
    assert k in t, k
    t = t.replace(k, v)
t = t.replace('__DATA__', data)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='\n').write(t)
print('index.html :', len(t.encode()) // 1024, 'Ko,', len(d['questions']), 'questions')
