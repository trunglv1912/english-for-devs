import json, os, re, sys
D=os.path.join(os.path.dirname(__file__),'..','content')
L=lambda n: json.load(open(os.path.join(D,n),encoding='utf-8'))
levels,units,words,practice,placement=L('levels.json'),L('units.json'),L('words.json'),L('practice.json'),L('placement.json')
err=[]; LV={l['id'] for l in levels}; ids=set()
def uniq(i):
    if i in ids: err.append('duplicate id '+i)
    ids.add(i)
for u in units:
    uniq(u['id'])
    if u['level'] not in LV: err.append(u['id']+' bad level')
    if not re.fullmatch(r'(A1|A2|B1|B2|C1)-(T|PT)-\d{2}',u['id']): err.append(u['id']+' bad id format')
    for k in ['title','goal','rule_vi','form','examples','use_in_real_writing']:
        if not u.get(k): err.append(u['id']+' missing '+k)
    if not u['practice_ids']: err.append(u['id']+' has no practice')
pid={p['id'] for p in practice}; uid={u['id'] for u in units}
for p in practice:
    uniq(p['id'])
    if p['unit_id'] not in uid: err.append(p['id']+' unknown unit')
    if p['type']=='choose' and p['answer'] not in p['options']: err.append(p['id']+' answer not in options')
    if p['type']=='fill' and '___' not in p['prompt']: err.append(p['id']+' fill without blank')
    if not p.get('explain_vi'): err.append(p['id']+' missing explain_vi')
for u in units:
    for i in u['practice_ids']:
        if i not in pid: err.append(u['id']+' missing practice '+i)
for w in words:
    uniq(w['id'])
    if w['term'].lower().split()[0] not in w['example'].lower() and w['term'].lower() not in w['example'].lower():
        # allow inflected forms: check stem
        stem=w['term'].lower().split()[0][:4]
        if stem not in w['example'].lower(): err.append(w['id']+' example does not use term')
for q in placement:
    uniq(q['id'])
    if q['answer'] not in q['options']: err.append(q['id']+' answer not in options')
for l in levels:
    for k in ('tense','pattern'):
        for i in l['unit_ids'][k]:
            if i not in uid: err.append(l['id']+' unknown unit '+i)
print('OK' if not err else '\n'.join(err))
sys.exit(1 if err else 0)
