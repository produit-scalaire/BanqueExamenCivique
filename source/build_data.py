# Fusionne les listes officielles (questions) et les fichiers de réponses proposées (non officielles)
# en un seul questions.json à la racine du dépôt, et écrit source/ecarts.md (écarts relevés).
#
#   python source/build_data.py
#
# Entrées (source/donnees/) :
#   officiel.json                       listes du ministère extraites par source/outils/ (csp, cr : pages web ; nat : PDF)
#   admin-civique-csp.json              réponses proposées CSP (data.gouv.fr, compte « admin-civique »)
#   admin-civique-cr.json               réponses proposées CR  (data.gouv.fr, compte « admin-civique »)
#   leqcmcivique-cr.json                réponses proposées CR  (data.gouv.fr, leqcmcivique.fr)
#   leqcmcivique-naturalisation.json    réponses proposées NAT (data.gouv.fr, leqcmcivique.fr)
#   contexte-officiel.json              contexte affiché après la réponse : fiche formation-civique (lien seulement)
#                                       et extrait mot pour mot de vie-publique.fr / service-public.gouv.fr (Etalab 2.0)
import json, os, re, unicodedata, hashlib, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DON = os.path.join(HERE, 'donnees')
ROOT = os.path.dirname(HERE)

def load(n): return json.load(open(os.path.join(DON, n), encoding='utf-8'))

def norm(s):
    s = s.lower().replace('’', "'").replace('œ', 'oe').replace('\xa0', ' ')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

def akey(s):  # clé de dédoublonnage des réponses : « À 3 ans. » = « 3 ans »
    return re.sub(r'^(a|au|aux|en|le|la|les|l|un|une|des|de|du|d)\s+', '', norm(s))

def clean(s): return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()

THEMES = ["Principes et valeurs de la République", "Système institutionnel et politique", "Droits et devoirs",
          "Histoire, géographie et culture", "Vivre dans la société française"]
THEME_ID = dict(zip(THEMES, ['principes', 'institutions', 'droits', 'histoire', 'societe']))
FC = 'https://formation-civique.interieur.gouv.fr/fiches-par-thematiques/'
THEME_URL = {'principes': FC + 'principes-et-valeurs-de-la-republique/', 'institutions': FC + 'systeme-institutionnel-et-politique/',
             'droits': FC + 'droits-et-devoirs/', 'histoire': FC + 'histoire-geographie-et-culture/',
             'societe': FC + 'vivre-dans-la-societe-fran%C3%A7aise/'}
def theme_of(t):
    for T in THEMES:
        if norm(T) == norm(t): return THEME_ID[T]
    raise ValueError(t)

OFFICIEL = {
    'csp': 'https://formation-civique.interieur.gouv.fr/examen-civique/liste-officielle-des-questions-de-connaissance-csp/',
    'cr': 'https://formation-civique.interieur.gouv.fr/examen-civique/liste-officielle-des-questions-de-connaissance-cr/',
    'nat': 'https://www.immigration.interieur.gouv.fr/documentation/guides-textes-et-brochures/questions-de-connaissance-pour-lexamen-civique-nationalite-francaise.html',
}
REPONSES = {  # fichier -> (niveau, auteur, page data.gouv.fr)
    'admin-civique-csp.json': ('csp', 'admin-civique (data.gouv.fr)', 'https://www.data.gouv.fr/datasets/examen-civique-csp'),
    'admin-civique-cr.json': ('cr', 'admin-civique (data.gouv.fr)', 'https://www.data.gouv.fr/datasets/examen-civique-cr'),
    'leqcmcivique-cr.json': ('cr', 'leqcmcivique.fr', 'https://www.data.gouv.fr/datasets/examen-civique-carte-de-resident-questions-de-connaissances-officielles-et-propositions-de-reponses'),
    'leqcmcivique-naturalisation.json': ('nat', 'leqcmcivique.fr', 'https://www.data.gouv.fr/datasets/examen-civique-naturalisation-questions-de-connaissances-officielles-et-propositions-de-reponses'),
}
# Questions reformulées dans un fichier de réponses : (fichier, id) -> intitulé officiel correspondant.
# Seulement quand le sens est le même ; sinon la réponse n'est pas reprise (voir IGNORE).
ALIAS = {
    ('admin-civique-csp.json', 24): "Quelle proposition est correcte ? La liberté d'expression :",
    ('admin-civique-csp.json', 78): "Quelle condition est nécessaire pour voter aux élections européennes ?",
    ('admin-civique-csp.json', 99): "En France, est-ce légal d'être marié à plusieurs personnes en même temps ?",
    ('admin-civique-csp.json', 180): "Dans quelles situations doit-on se rendre aux urgences de l'hôpital ?",
    ('leqcmcivique-cr.json', 48): "À la fin de son mandat, le président de la République peut-il décider de rester au pouvoir ?",
}
# Réponses non reprises : la question du fichier ne correspond à aucune question officielle de même sens.
IGNORE = {('admin-civique-csp.json', 85)}

off = load('officiel.json')
ecarts = []

# 1) Questions officielles : une fiche par intitulé (normalisé), avec un badge par liste où il figure.
recs, by_norm = [], {}
for lvl in ['csp', 'cr', 'nat']:
    seen_here = set()
    for i, (th, q) in enumerate(off[lvl], 1):
        n = norm(q)
        if n in seen_here:
            ecarts.append(f"[{lvl.upper()}] Question en double dans la liste officielle (gardée une fois) : « {clean(q)} »")
            continue
        seen_here.add(n)
        r = by_norm.get(n)
        if r is None:
            r = {'id': 'q' + hashlib.sha1(n.encode()).hexdigest()[:7], 'niveaux': [], 'theme': theme_of(th),
                 'question': clean(q), 'reponses': [], 'sources': []}
            by_norm[n] = r; recs.append(r)
        elif r['theme'] != theme_of(th):
            ecarts.append(f"[{lvl.upper()}] « {clean(q)} » est classée en « {th} » ici, mais dans un autre thème ailleurs (premier thème gardé).")
        r['niveaux'].append(lvl)
        r['sources'].append({'niveau': lvl, 'rang': i, 'url': OFFICIEL[lvl]})

# 2) Réponses proposées (non officielles), rattachées par intitulé.
for f, (lvl, auteur, page) in REPONSES.items():
    d = load(f); n_ok = 0
    for t in d['data']:
        for q in t['questions']:
            key = (f, q['id'])
            if key in IGNORE:
                ecarts.append(f"[{lvl.upper()}] {f} n° {q['id']} : « {clean(q['question'])} » ne correspond à aucune question officielle de même sens ; réponse non reprise.")
                continue
            target = ALIAS.get(key, q['question'])
            r = by_norm.get(norm(target))
            if r is None:
                ecarts.append(f"[{lvl.upper()}] {f} n° {q['id']} : « {clean(q['question'])} » absente de la liste officielle ; écartée.")
                continue
            if key in ALIAS:
                ecarts.append(f"[{lvl.upper()}] {f} n° {q['id']} reformule la question officielle : « {clean(q['question'])} » → officiel : « {clean(target)} ». Intitulé officiel gardé.")
            if lvl not in r['niveaux']:
                ecarts.append(f"[{lvl.upper()}] {f} n° {q['id']} : « {clean(q['question'])} » absente de la liste officielle {lvl.upper()} (elle figure dans une autre liste) ; ses réponses sont ajoutées, sans badge {lvl.upper()}.")
            if theme_of(t['theme']) != r['theme'] and lvl in r['niveaux']:
                pass
            grp = next((g for g in r['reponses'] if g['auteur'] == auteur), None)
            if grp is None:
                grp = {'auteur': auteur, 'page': page, 'liste': []}; r['reponses'].append(grp)
            for a in q['suggested_answers']:
                a = clean(a)
                if a and akey(a) not in {akey(x) for g in r['reponses'] for x in g['liste']}:
                    grp['liste'].append(a)
            n_ok += 1
    print(f'{f}: {n_ok} questions rattachées')
for r in recs:
    r['reponses'] = [g for g in r['reponses'] if g['liste']]

for lvl in ['csp', 'cr', 'nat']:
    for r in recs:
        if lvl in r['niveaux'] and not r['reponses']:
            ecarts.append(f"[{lvl.upper()}] Aucune réponse proposée dans les fichiers pour : « {r['question']} »")

# 3) Contexte officiel : fiche formation-civique (citée par lien) et extrait officiel mot pour mot.
CTX = load('contexte-officiel.json')
for r in recs:
    c = CTX['questions'].get(r['id'])
    if c is None:
        ecarts.append(f"Pas de contexte officiel pour « {r['question']} »")
        c = {'fiche': None, 'extraits': []}
    r['contexte'] = c
    if not c['extraits']:
        ecarts.append(f"[contexte] Aucun extrait officiel retenu pour : « {r['question']} » (fiche formation-civique seulement)")

# 4) Questions qui dépendent des choix du QCM. À l'examen, chaque question a 4 choix ; ni les listes officielles
#    ni les fichiers de réponses ne les publient. Ces intitulés n'ont pas de sens complet sans eux : la page le signale.
QCM = re.compile(r"(:\s*$|proposition|parmi|lequel|laquelle|lesquels|lesquelles|\bde ces\b|n'est pas|complétez|\[…\]|\.\.\.|"
                 r"^quel(le)?s? (texte|pays|ville|île|symbole|exemple|plat|peintre|musée|monument|personnage|fête|mer|château|région|"
                 r"département|musicien|écrivain|cathédrale|roi|mariage|action|situation|motif|droit|liberté|organisation|continent|"
                 r"chaîne|obligation|condition|aide)\b)", re.I)
for r in recs:
    r['qcm'] = bool(QCM.search(r['question']))

# 5) Difficulté estimée. Aucune source (listes officielles, jeux data.gouv.fr) ne donne de niveau de difficulté par
#    question : c'est une estimation, signalée comme telle dans la page. Règle : la liste officielle la plus accessible
#    où figure la question (CSP → facile, CR → moyen, naturalisation seule → difficile).
DIFF = {'csp': 'facile', 'cr': 'moyen', 'nat': 'difficile'}
for r in recs:
    r['difficulte'] = DIFF[next(l for l in ['csp', 'cr', 'nat'] if l in r['niveaux'])]

out = {
    'version': datetime.date.today().isoformat(),
    'themes': {THEME_ID[T]: T for T in THEMES},
    'niveaux': {'csp': 'Carte de séjour pluriannuelle', 'cr': 'Carte de résident', 'nat': 'Naturalisation'},
    'sources_officielles': OFFICIEL,
    'avertissement_reponses': "Les intitulés des questions sont ceux des listes officielles du ministère de l'Intérieur. Les réponses proposées ne sont pas officielles : elles viennent de jeux de données publiés sur data.gouv.fr par des tiers (Licence Ouverte 2.0).",
    'themes_url': THEME_URL,
    'contexte_licence': CTX['meta']['licence'],
    'difficultes': {'facile': 'Facile', 'moyen': 'Moyen', 'difficile': 'Difficile'},
    'difficulte_methode': "Estimation, pas une donnée officielle : aucune source ne publie de niveau de difficulté par question. "
                          "Facile = la question figure dans la liste CSP ; moyen = dans la liste CR mais pas CSP ; "
                          "difficile = seulement dans la liste naturalisation.",
    'questions': recs,
}
json.dump(out, open(os.path.join(ROOT, 'questions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'ecarts.md'), 'w', encoding='utf-8').write('# Écarts relevés par build_data.py\n\n' + '\n'.join('- ' + e for e in ecarts) + '\n')
from collections import Counter
print(len(recs), 'questions ;', {l: sum(l in r['niveaux'] for r in recs) for l in ['csp', 'cr', 'nat']},
      '; multi-niveaux :', Counter(len(r['niveaux']) for r in recs), '; sans réponse :', sum(not r['reponses'] for r in recs),
      '; choix QCM signalés :', sum(r['qcm'] for r in recs), '; avec extrait officiel :', sum(bool(r['contexte']['extraits']) for r in recs), '; difficulté estimée :', Counter(r['difficulte'] for r in recs), '; écarts :', len(ecarts))
