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
#   glossaire-notions-civiques.json     glossaire (examenciviquenaturalisation.fr) : panneau « En savoir plus »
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
                 'question': clean(q), 'reponses': [], 'sources': [], 'glossaire': []}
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

# 3) Glossaire : jusqu'à 2 notions dont le terme apparaît dans l'intitulé.
G = load('glossaire-notions-civiques.json')
EXTRA = {  # formulations courantes -> slug
    'laicite': ['laic'], 'marseillaise': ['hymne national'], 'drapeau': ['drapeau', 'tricolore', 'bleu blanc rouge'],
    'fete-nationale': ['14 juillet', 'fete nationale'], 'parlement': ['parlement'], 'assemblee-nationale': ['depute'],
    'senat': ['senat'], 'maire': ['maire', 'conseil municipal', 'municipales'], 'prefet': ['prefet'],
    'union-europeenne': ['union europeenne', 'europeen'], 'suffrage-universel': ['suffrage universel'],
    'droit-de-vote': ['voter', 'electeur', 'listes electorales'], 'premier-ministre': ['premier ministre'],
    'president-de-la-republique': ['president de la republique', 'presidentielle', 'elysee'],
    'separation-des-pouvoirs': ['trois pouvoirs', 'separation des pouvoirs', 'pouvoir executif', 'pouvoir legislatif'],
    'autorite-judiciaire': ['judiciaire', 'juge', 'tribunal'], 'ivg': ['avort', 'ivg', 'interruption volontaire'],
    'abolition-peine-de-mort': ['peine de mort'], 'loi-1905': ['1905', 'separation des eglises'],
    'lois-jules-ferry': ['jules ferry', 'gratuite laique et obligatoire'], 'scolarite-obligatoire': ['ecole est elle obligatoire', 'instruction obligatoire', 'obligation d instruction'],
    'mariage': ['marie', 'mariage'], 'pacs': ['pacs'], 'securite-sociale': ['securite sociale'],
    'assurance-maladie': ['carte vitale', 'assurance maladie'], 'numeros-urgence': ['urgence', 'samu', 'pompiers', 'police secours'],
    'euro': ['monnaie'], 'outre-mer': ['outre mer'], 'naturalisation': ['naturalis'],
    'egalite-femmes-hommes': ['femmes et les hommes', 'egalite entre les femmes', 'reserves aux hommes'],
    'association-1901': ['association'], 'droit-de-greve-syndicat': ['greve', 'syndica'], 'impot': ['impot'],
    'ddhc': ['declaration des droits de l homme'], 'revolution-francaise': ['revolution francaise', '1789'],
    'marianne': ['marianne'], 'devise': ['devise'], 'fraternite': ['fraternite'], 'droit-de-vote-des-femmes': ['vote des femmes', 'droit de vote aux femmes'],
    'cinquieme-republique': ['ve republique', '1958'], 'constitution-1958': ['constitution'], 'conseil-constitutionnel': ['conseil constitutionnel'],
    'liberte-d-expression': ['liberte d expression'], 'liberte-de-conscience': ['religion', 'croire'],
    'non-discrimination': ['discrimin', 'insulter'], 'autorite-parentale': ['autorite parentale'],
    'presomption-d-innocence': ['presomption d innocence'], 'defenseur-des-droits': ['defenseur des droits'],
    'referendum': ['referendum'], 'collectivites-territoriales': ['collectivite', 'region'], 'departement': ['departement'],
    'commune': ['commune'], 'service-public': ['service public', 'services publics'], 'etat-civil': ['etat civil'],
    'nationalite-francaise': ['nationalite francaise'], 'citoyennete': ['citoyen'], 'souverainete-nationale': ['souverainete'],
    'construction-europeenne': ['traite de rome', 'pays fondateur', 'construction de l union'],
    'abolition-esclavage': ['abolition-esclavage'], 'guerres-mondiales': ['11 novembre', '8 mai'], 'dissimulation-visage': ['dissimul', 'visage'],
    'laicite-ecole': ['laicite a l ecole', 'charte de la laicite'], 'egalite-professionnelle': ['egalite salariale', 'meme salaire'],
}
slugs = {e['slug'] for e in G['entrees']}
assert not set(EXTRA) - slugs, set(EXTRA) - slugs
pat = {}
for e in G['entrees']:
    base = re.sub(r'\(.*?\)', '', e['terme'])
    ps = {norm(base)} | {norm(x) for x in re.findall(r'\((.*?)\)', e['terme'])}
    for k, v in EXTRA.items():
        if k == e['slug']: ps |= {norm(x) for x in v}
    pat[e['slug']] = [p for p in ps if p]
def matches(text, p):
    return re.search(r'(?<![a-z0-9])' + re.escape(p) + (r'(?![a-z0-9])' if p.isdigit() or len(p) < 5 else ''), text)
for r in recs:
    t = norm(r['question'])
    hits = []
    for e in G['entrees']:
        best = max((len(p) for p in pat[e['slug']] if matches(t, p)), default=0)
        if best: hits.append((best, e['slug']))
    r['glossaire'] = [s for _, s in sorted(hits, reverse=True)[:2]]

glossaire = {e['slug']: {'terme': e['terme'], 'definition': e['definition'], 'reference': e.get('reference')} for e in G['entrees']}
used = {s for r in recs for s in r['glossaire']}
out = {
    'version': datetime.date.today().isoformat(),
    'themes': {THEME_ID[T]: T for T in THEMES},
    'niveaux': {'csp': 'Carte de séjour pluriannuelle', 'cr': 'Carte de résident', 'nat': 'Naturalisation'},
    'sources_officielles': OFFICIEL,
    'avertissement_reponses': "Les intitulés des questions sont ceux des listes officielles du ministère de l'Intérieur. Les réponses proposées ne sont pas officielles : elles viennent de jeux de données publiés sur data.gouv.fr par des tiers (Licence Ouverte 2.0).",
    'glossaire_source': {'producteur': G['metadata']['producteur'], 'url': G['metadata']['url_producteur'],
                         'licence': G['metadata']['licence'], 'page': 'https://www.data.gouv.fr/datasets/examen-civique-naturalisation-preparation-a-lexamen-civique-francais'},
    'glossaire': {k: v for k, v in glossaire.items() if k in used},
    'questions': recs,
}
json.dump(out, open(os.path.join(ROOT, 'questions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'ecarts.md'), 'w', encoding='utf-8').write('# Écarts relevés par build_data.py\n\n' + '\n'.join('- ' + e for e in ecarts) + '\n')
from collections import Counter
print(len(recs), 'questions ;', {l: sum(l in r['niveaux'] for r in recs) for l in ['csp', 'cr', 'nat']},
      '; multi-niveaux :', Counter(len(r['niveaux']) for r in recs), '; sans réponse :', sum(not r['reponses'] for r in recs),
      '; avec glossaire :', sum(bool(r['glossaire']) for r in recs), '; écarts :', len(ecarts))
