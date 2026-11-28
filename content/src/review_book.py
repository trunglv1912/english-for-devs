import json, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
D=os.path.join(os.path.dirname(__file__),'..','content')
L=lambda n: json.load(open(os.path.join(D,n),encoding='utf-8'))
units,practice,words,placement,man=L('units.json'),L('practice.json'),L('words.json'),L('placement.json'),L('manifest.json')
wb=Workbook()
HEAD=PatternFill('solid',fgColor='15173D'); REV=PatternFill('solid',fgColor='FFF7ED')
def sheet(title, cols, rows, widths):
    ws=wb.create_sheet(title)
    allcols=cols+['Review status','Reviewer','Comment / suggested fix']
    ws.append(allcols)
    for c in ws[1]:
        c.font=Font(bold=True,color='FFFFFF'); c.fill=HEAD; c.alignment=Alignment(wrap_text=True,vertical='top')
    for r in rows: ws.append(r+['','',''])
    n=len(cols)
    dv=DataValidation(type='list',formula1='"approved,needs_changes,retired"',allow_blank=True)
    ws.add_data_validation(dv); col=chr(ord('A')+n); dv.add(f'{col}2:{col}{len(rows)+1}')
    for i,w in enumerate(widths+[16,16,40],1):
        ws.column_dimensions[chr(64+i)].width=w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment=Alignment(wrap_text=True,vertical='top')
        for c in row[n:]: c.fill=REV
    ws.freeze_panes='C2'
    return ws
J=lambda x:'\n'.join(x) if isinstance(x,list) else (x or '')
sheet('Units',['ID','Level','Kind','Title','Goal','Rule (EN)','Rule (VI)','Form','Examples','Common mistakes','Use in real writing'],
 [[u['id'],u['level'],u['kind'],u['title'],u['goal'],u['rule_en'],u['rule_vi'],J(u['form']),J(u['examples']),
   '\n'.join(f"✗ {m['wrong']} → ✓ {m['right']} ({m['why_vi']})" for m in u['common_mistakes']),u['use_in_real_writing']] for u in units],
 [11,6,8,26,28,34,40,30,40,46,30])
sheet('Practice',['ID','Unit','Level','Type','Prompt','Source','Options','Answer','Also accept','Explain (VI)','Grading'],
 [[p['id'],p['unit_id'],p['level'],p['type'],p['prompt'],p.get('source',''),J(p.get('options',[])),p['answer'],J(p.get('accept',[])),p['explain_vi'],p['grading']] for p in practice],
 [14,11,6,8,38,30,22,30,30,36,14])
sheet('Words',['ID','Level','Topic','Term','POS','Meaning (VI)','Example','Collocations','Register'],
 [[w['id'],w['level'],w['topic'],w['term'],w['pos'],w['meaning_vi'],w['example'],J(w['collocations']),w['register']] for w in words],
 [15,6,22,18,10,34,40,26,10])
sheet('Placement',['ID','Level','Prompt','Options','Answer','Explain (VI)'],
 [[q['id'],q['level'],q['prompt'],J(q['options']),q['answer'],q['explain_vi']] for q in placement],
 [8,6,44,24,16,36])
ws=wb['Sheet']; ws.title='Read me'
lines=[f"Content pack {man['pack']} v{man['version']} — status: {man['status']}",'',
 'How to review',
 '1. Each sheet has three orange columns at the right: Review status, Reviewer, Comment / suggested fix.',
 '2. Status: approved · needs_changes · retired. Leave blank if not reviewed yet.',
 '3. For needs_changes, write the exact replacement text in Comment.',
 '4. Do not edit IDs. Editing other cells is fine; we merge changes back into the JSON files.',
 '',
 'Reviewer roles: ESL teacher who knows CEFR; a software-team English reviewer for workplace realism.',
 'Explanations are in Vietnamese; lessons, examples and answers stay in English.','',
 'Counts: '+', '.join(f'{k}={v}' for k,v in man['counts'].items())]
for l in lines: ws.append([l])
ws.column_dimensions['A'].width=110; ws['A1'].font=Font(bold=True,size=14)
os.makedirs(os.path.join(os.path.dirname(__file__),'..','review'),exist_ok=True)
out=os.path.join(os.path.dirname(__file__),'..','review','content-pack-v0.1-review.xlsx')
wb.save(out); print(out)
