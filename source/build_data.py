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

# 5) Difficulté estimée. Aucune source (listes officielles, jeux data.gouv.fr, livres) ne donne de niveau de difficulté
#    par question : c'est une estimation, signalée comme telle dans la page. Elle dépend du TYPE de fait demandé,
#    reconnu par mots-clés dans l'intitulé (première règle qui s'applique) : une date précise ou un chiffre est
#    difficile, un symbole ou une règle de bon sens est facile, le fonctionnement des institutions est moyen.
DIFF_REGLES = [
    # (niveau, type de question, motif) : la première règle qui reconnaît l'intitulé donne le niveau.
    ('difficile', "date ou année précise",
     r"en quelle année|quelle année|l'année \d|de quand date|depuis quand|depuis le \d|à quelle date|à quelle occasion|"
     r"quand .*(créée?|établie?|fondée?)|quand sont élus|journée de l'europe|célèbre-t-on officiellement"),
    ('difficile', "chiffre ou quantité",
     r"\bcombien\b(?! de temps)|population|classement|\d+(e|ème) département|majorité numérique|congé paternité|"
     r"(durée|temps).*sénateurs"),
    ('difficile', "texte juridique ou article précis",
     r"\barticle\b|extraite de la constitution|loi de 1905|charte de l'environnement|\bcitation|adopté sous|"
     r"qu'est-ce que l'état de droit|expression de :|droits civils et politiques|arrestation arbitraire|"
     r"organisation administrative|intérim|financer :|modifier la constitution"),
    ('difficile', "règle administrative précise (délai, condition, institution spécialisée)",
     r"déclarer son enfant|instruction (des enfants )?(est )?obligatoire de|âge commence l'instruction|"
     r"se présenter (aux élections|à l'élection)|candidat aux élections|prud'hommes|difficultés financières|"
     r"rôle principal du département|qui gère les collèges|désignés les maires|tiers payant|congé parental"),
    ('difficile', "nom propre peu connu (auteur, lieu, siège, chef-lieu)",
     r"chef-lieu|est le siège|qui a (peint|composé|aboli|rendu|écrit)|quel président|rouget de lisle|couronnés|ariane|"
     r"brésil|port .*traite|philosophe|cézanne|chagall|yourcenar|sur quel site|préhistoriques|"
     r"devise de l.union|hymne de l.union"),
    ('moyen', "symbole ou date historique à connaître en détail",
     r"complétez|symbole religieux|où peut-on voir|sur quel document|champs élysées|que porte marianne|que commémore|fondateur|"
     r"révolution française|guerre mondiale|11 novembre|8 mai|débarquement|shoah"),
    ('facile', "symbole ou fête nationale très connus",
     r"devise|drapeau|marianne|marseillaise|hymne|symbole|fête nationale|\b14 juillet\b|\bcoq\b|capitale|qu'est-ce que paris|"
     r"tour eiffel|joconde|langue (officielle|française)|monnaie utilisée|noël|1er mai|^quelle fête est"),
    ('facile', "valeur ou principe de base (liberté, égalité, démocratie)",
     r"^(qu'est-ce que|que signifie) (la |l')?(liberté|égalité)|fraternité|principe d.égalité|liberté permet à chacun|"
     r"liberté d.expression( :|\s*\?)|liberté de circulation|régime (politique )?de la france|dirigeants sont élus|droits? (individuels|fondamental)\b"),
    ('facile', "règle de vie ou bon sens",
     r"^(a-t-on|peut-on|est-ce|est-il|faut-il|une personne (a-t-elle|peut-elle)|un enfant peut-il|une femme (peut-elle|majeure)|"
     r"certains métiers|tous les citoyens|en france, (est-ce|il est))|^(jeter|déposer)|que doit faire|que doit-on faire|"
     r"qui doit respecter la loi|travail non déclaré|travailler sans être déclaré|ne respecte pas la loi|infraction la plus grave|"
     r"déchets|environnement|lave-vaisselle|machine à laver|fumer|stationnement|code de la route|réseaux sociaux|"
     r"témoin de violences|assistance à personne|maintien de l.ordre|rôle de la police|qui sanctionne|"
     r"refuse d.embaucher|devoirs principaux|constitue une (obligation|participation)|à quoi sert un titre"),
    ('facile', "vie quotidienne de base (école, santé, vote, travail)",
     r"pour qui l.école|cantine|enfant inscrit|école maternelle|fin du lycée|ne parlent pas français|parents d.élève|"
     r"interdit aux parents|motif d.absence|situation de handicap|urgences|numéro d.urgence|non urgent|vaccinations|"
     r"âge .*(voter|électeur)|droit de voter|âge de la majorité|qui peut voter|nécessaire pour voter aux élections( présidentielles)? \?|"
     r"élu lors des élections présidentielles|qui dirige la commune|aidé par france travail|mission de france travail|demander le divorce"),
    ('facile', "géographie ou culture de base",
     r"quel(le)? (ville|fleuve|océan|pays) (est|coule|borde|traverse|a une frontière)|quelle île est française|mer ou océan|"
     r"frontières? terrestres?|continent se situe|mer au sud|port maritime \?|10 plus grandes|musée est situé à paris|où se situe la corse|"
     r"(chanteuse|écrivain|plat) .*(célèbre|française?|spécialité)|qu'est-ce que le louvre|personnages? (historiques est français|a un lien)|"
     r"qui était napoléon|président de la ve république \?"),
]
DIFF_RE = [(n, t, re.compile(m, re.I)) for n, t, m in DIFF_REGLES]
DIFF_DEFAUT = ('moyen', "connaissance civique courante (institutions, droits, vie quotidienne)")
for r in recs:
    q = r['question'].replace('’', "'")
    n, t = next(((n, t) for n, t, m in DIFF_RE if m.search(q)), DIFF_DEFAUT)
    r['difficulte'] = n; r['difficulte_type'] = t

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
                          "Le niveau dépend du type de fait demandé, reconnu automatiquement dans l'intitulé : "
                          "facile pour un symbole connu ou une règle de bon sens, difficile pour une date précise, un chiffre, "
                          "un texte juridique ou un nom peu connu, moyen pour le reste.",
    'difficulte_regles': [{'niveau': n, 'type': t} for n, t, _ in DIFF_REGLES] + [{'niveau': DIFF_DEFAUT[0], 'type': DIFF_DEFAUT[1]}],
    'questions': recs,
}
json.dump(out, open(os.path.join(ROOT, 'questions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'ecarts.md'), 'w', encoding='utf-8').write('# Écarts relevés par build_data.py\n\n' + '\n'.join('- ' + e for e in ecarts) + '\n')
from collections import Counter
print(len(recs), 'questions ;', {l: sum(l in r['niveaux'] for r in recs) for l in ['csp', 'cr', 'nat']},
      '; multi-niveaux :', Counter(len(r['niveaux']) for r in recs), '; sans réponse :', sum(not r['reponses'] for r in recs),
      '; choix QCM signalés :', sum(r['qcm'] for r in recs), '; avec extrait officiel :', sum(bool(r['contexte']['extraits']) for r in recs), '; difficulté estimée :', Counter(r['difficulte'] for r in recs), '; écarts :', len(ecarts))
