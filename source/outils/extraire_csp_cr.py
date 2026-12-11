# Extrait les listes officielles CSP/CR des pages formation-civique.interieur.gouv.fr enregistrées (W/csp.html, W/cr.html) vers W/official.json.
# Usage : python extraire_csp_cr.py DOSSIER   (puis copier official.json vers source/donnees/officiel.json)
# Parse the ministry's official CSP/CR pages into {level:[(theme,question)]}
import re,html,sys,json
W=sys.argv[1]
THEMES=["Principes et valeurs de la République","Système institutionnel et politique","Droits et devoirs","Histoire, géographie et culture","Vivre dans la société française"]
out={}
for k in ['csp','cr']:
    t=open(f'{W}/{k}.html',encoding='utf-8').read(); t=re.search(r'<main.*?</main>',t,re.S).group(0)
    t=re.sub(r'<(script|style).*?</\1>','',t,flags=re.S); t=re.sub(r'<(h\d|li|p|tr|br)[^>]*>',r'\n',t)
    lines=[re.sub(r'\s+',' ',l).strip() for l in html.unescape(re.sub(r'<[^>]+>','',t)).split('\n')]
    lines=[l for l in lines if l]
    cur=None; L=[]
    for l in lines:
        h=l.rstrip(' :').strip()
        m=[T for T in THEMES if h.replace(',','')==T.replace(',','') or h==T]
        if l.endswith(':') and m and len(l)<60: cur=m[0]; continue
        if cur and ('?' in l or l.endswith(':') or l.endswith('…') or l.endswith('...') or True):
            if l.startswith('Partager') or l.startswith('Haut de page'): cur=None; continue
            L.append((cur,l))
    out[k]=L
    print(k,len(L),{T:sum(1 for x in L if x[0]==T) for T in THEMES},file=sys.stderr)
    print(' last lines:',L[-3:],file=sys.stderr)
json.dump(out,open(f'{W}/official.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
