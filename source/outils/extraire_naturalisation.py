# Extrait la liste officielle de naturalisation du PDF DGEF : pdftotext -enc UTF-8 -layout fichier.pdf W/dl/nat.txt
# puis : python extraire_naturalisation.py W   (ajoute la clé "nat" à W/web/official.json)
import json,sys,re
sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
W=sys.argv[1]
THEMES=["Principes et valeurs de la République","Système institutionnel et politique","Droits et devoirs","Histoire, géographie et culture","Vivre dans la société française"]
cur=None;L=[]
for raw in open(W+'/dl/nat.txt',encoding='utf-8'):
    l=re.sub(r'\s+',' ',raw).strip()
    if not l or l.startswith('Examen civique - Naturalisation') or l.startswith('Questions de connaissance à choix') or l=='Intitulé de la question' or re.fullmatch(r'\d+( / \d+)?',l): continue
    if l in THEMES or l.replace(',','') in [t.replace(',','') for t in THEMES]: cur=[t for t in THEMES if t.replace(',','')==l.replace(',','')][0]; continue
    if l=='?': continue  # cellule vide du PDF (page 9)
    if L and (l.startswith('Parmi ces propositions laquelle est correcte ? Pendant') or l[0].islower() or not re.search(r'[?:.…»"]$',L[-1][1])): L[-1]=(L[-1][0],L[-1][1]+' '+l); continue
    L.append((cur,l))
from collections import Counter
print(len(L),Counter(t for t,_ in L),file=sys.stderr)
print('suspicious',[q for _,q in L if not re.search(r'[?:.…»"]$',q)],file=sys.stderr)
d=Counter(q for _,q in L); print('dups',[k for k,v in d.items() if v>1],file=sys.stderr)
o=json.load(open(W+'/web/official.json',encoding='utf-8')); o['nat']=L
json.dump(o,open(W+'/web/official.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
