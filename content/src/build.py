import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import lib, a1_a2, b1, b2_c1  # noqa: registers content
from rules_en import RULE_EN
missing=[u['id'] for u in lib.UNITS if u['id'] not in RULE_EN]
assert not missing, missing
for u in lib.UNITS: u['rule_en']=RULE_EN[u['id']]
for p in lib.PRACTICE:
    p['grading']='ai_rubric' if p['type']=='rewrite' else 'exact_normalised'
lib.UNITS.sort(key=lambda u:(u['level'],u['kind']!='tense',u['order']))
OUT = os.path.join(os.path.dirname(__file__), '..', 'content')
os.makedirs(OUT, exist_ok=True)
VERSION = "0.1.0"
LEVELS = [
 ("A1","Starter","Introduce yourself, your role and simple daily tasks."),
 ("A2","Elementary","Give short updates, report a bug, ask simple questions."),
 ("B1","Intermediate","Write clear status updates, bug reports and polite requests."),
 ("B2","Upper intermediate","Explain trade-offs, push back, write neutral incident notes."),
 ("C1","Advanced","Lead meetings, write postmortems and diplomatic emails."),
]
levels=[]
for i,(code,name,cando) in enumerate(LEVELS,1):
    us=[u for u in lib.UNITS if u['level']==code]
    levels.append({"id":code,"order":i,"name":name,"cando":cando,
      "unit_ids":{"tense":[u['id'] for u in us if u['kind']=='tense'],"pattern":[u['id'] for u in us if u['kind']=='pattern']},
      "word_topics":sorted({w['topic'] for w in lib.WORDS if w['level']==code}),
      "level_up":{"core_units_done":True,"practice_accuracy_min":0.8,"real_uses_min":5}})
P=lambda id,lv,q,opts,a,vi:{"id":id,"level":lv,"type":"choose","prompt":q,"options":opts,"answer":a,"explain_vi":vi,"status":"draft","version":1}
placement=[
 P("PL-01","A1","My manager ___ in Singapore this week.",["is","are","be"],"is","My manager = he/she → is."),
 P("PL-02","A1","___ you share your screen?",["Can","Do","Are"],"Can","Nhờ/xin phép: Can you…?"),
 P("PL-03","A1","Our designer ___ from home on Tuesdays.",["works","work","working"],"works","Thói quen, ngôi she → works."),
 P("PL-04","A2","The client ___ the contract two weeks ago.",["signed","has signed","signs"],"signed","two weeks ago là mốc đã qua → Past Simple."),
 P("PL-05","A2","We ___ lunch when the alert went off.",["were having","had had","are having"],"were having","Đang diễn ra thì bị chen ngang → Past Continuous."),
 P("PL-06","A2","Have you sent the invoice ___?",["yet","since","ago"],"yet","Câu hỏi Present Perfect với yet."),
 P("PL-07","B1","She's been leading the team ___ 2023.",["since","for","from"],"since","Mốc bắt đầu → since."),
 P("PL-08","B1","If the vendor ___ late again, we'll switch providers.",["is","will be","was"],"is","Mệnh đề If loại 1 dùng Present."),
 P("PL-09","B1","All passwords ___ before they are stored.",["are hashed","hash","have hash"],"are hashed","Bị động hiện tại: are + V3."),
 P("PL-10","B2","When I joined the call, they ___ the main decision.",["had already made","already made","have already made"],"had already made","Việc xảy ra trước một việc khác trong quá khứ → Past Perfect."),
 P("PL-11","B2","Sarah asked ___ we could add SSO.",["if","that","do"],"if","Câu hỏi tường thuật dùng if + trật tự câu kể."),
 P("PL-12","B2","The package ___ lost — the tracking stopped in Hanoi.",["must have been","must be","should have"],"must have been","Suy đoán chắc chắn về quá khứ, bị động."),
 P("PL-13","C1","If I ___ that job offer, I would be living in Berlin now.",["had accepted","accepted","have accepted"],"had accepted","Điều kiện trộn: quá khứ → hiện tại."),
 P("PL-14","C1","Not only ___ the release on time, but it also came in under budget.",["did it ship","it shipped","shipped it"],"did it ship","Đảo ngữ sau Not only."),
 P("PL-15","C1","___ the team been told earlier, they could have prepared.",["Had","If","Have"],"Had","Đảo ngữ điều kiện loại 3."),
]
manifest={"pack":"software","version":VERSION,"status":"draft","language":"en","explain_language":"vi",
 "counts":{"levels":len(levels),"units":len(lib.UNITS),"tense_units":sum(u['kind']=='tense' for u in lib.UNITS),
  "pattern_units":sum(u['kind']=='pattern' for u in lib.UNITS),"words":len(lib.WORDS),"practice_items":len(lib.PRACTICE),"placement_items":len(placement)},
 "files":["levels.json","units.json","words.json","practice.json","placement.json"],
 "review":{"required_before":"production","roles":["ESL teacher (CEFR)","software-team English reviewer"],"statuses":["draft","in_review","approved","needs_changes","retired"]}}
def dump(name,obj):
    with open(os.path.join(OUT,name),'w',encoding='utf-8') as f: json.dump(obj,f,ensure_ascii=False,indent=2)
dump('manifest.json',manifest); dump('levels.json',levels); dump('units.json',lib.UNITS)
dump('words.json',lib.WORDS); dump('practice.json',lib.PRACTICE); dump('placement.json',placement)
print(json.dumps(manifest['counts']))
