# -*- coding: utf-8 -*-
import re, json, os
SRC=r"D:/AiWork/_backup/塔罗参考资料/01-塔罗葵花宝典.md"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"ref01_sections.json")
lines=open(SRC,encoding='utf-8').read().split('\n')
i1=next(i for i,l in enumerate(lines) if l.startswith('## 一、大牌牌意'))
i2=next(i for i,l in enumerate(lines) if l.startswith('## 二、數字牌牌意'))
i3=next(i for i,l in enumerate(lines) if l.startswith('## 三、宮廷牌牌義'))
i4=next(i for i,l in enumerate(lines) if l.startswith('## 一、占卜流程'))

def clean(ls):
    out=[]
    for l in ls:
        l=l.strip()
        if not l: continue
        if l.startswith('<!--') or re.fullmatch(r'\d+',l): continue
        out.append(l)
    return '\n'.join(out)

res={}
# majors
cur=None; buf=[]
def flush():
    global cur,buf
    if cur: res[cur]={"title":title,"text":clean(buf),"partial":False}
for i in range(i1,i2):
    m=re.match(r'^### (\d+) (.+)$',lines[i])
    if m:
        flush()
        num=int(m.group(1)); cur=f"major_{num:02d}"; title=m.group(2); buf=[]
    elif cur: buf.append(lines[i])
flush()

SUITS={'WANDS':('wands','權杖'),'CUPS':('cups','聖杯'),'SWORDS':('swords','寶劍'),'PENTACLES':('pentacles','錢幣')}
RANKS={'ACE':'ace','TWO':'02','THREE':'03','FOUR':'04','FIVE':'05','SIX':'06','SEVEN':'07','EIGHT':'08','NINE':'09','TEN':'10'}
pat_en=re.compile(r'(ACE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN)\s*of\s*(WANDS|CUPS|SWORDS|PENTACLES)',re.I)
suit_chars=['權杖','聖杯','寶劍','錢幣','宝劍','宝剑']
entries=[]
for i in range(i2,i3):
    l=lines[i]
    for m in pat_en.finditer(l):
        pre=l[:m.start()]
        cut=max([pre.rfind(s) for s in suit_chars]+[0])
        # heading start: find earliest preceding rank/dash? just cut at suit token
        if cut>0 and entries:
            entries[-1]['lines'].append(pre[:cut])
        elif cut>0 and not entries:
            pass
        key=f"{SUITS[m.group(2).upper()][0]}_{RANKS[m.group(1).upper()]}"
        entries.append({'key':key,'title':l[cut:].strip()[:80],'lines':[l[cut:]]})
    if entries:
        # append line if not already consumed as new entry's line
        if not pat_en.search(l):
            entries[-1]['lines'].append(l)
        elif len(pat_en.findall(l))>1:
            pass
print('pips entries',len(entries))
seen={}
for e in entries:
    seen[e['key']]=seen.get(e['key'],0)+1
print('unique',len(seen),'dups',[k for k,v in seen.items() if v>1])
missing=[f"{s}_{r}" for s in ['wands','cups','swords','pentacles'] for r in ['ace']+[f'{n:02d}' for n in range(2,11)] if f"{s}_{r}" not in seen]
print('missing',missing)
for e in entries:
    if e['key'] not in res:
        res[e['key']]={"title":e['title'],"text":clean(e['lines']),"partial":'（部分）' in e['title'] or '部分）' in e['title']}

# court: split joined section text
court_txt='\n'.join(lines[i3+1:i4])
court_txt=re.sub(r'<!--.*?-->','',court_txt)
court_txt=re.sub(r'\n{3,}','\n\n',court_txt)
hpat=re.compile(r'(權杖|聖杯|寶劍|錢幣|宝劍|宝剑)\s*(國王|皇后|王後|王后|騎士|侍者|侍從|侍从|侍卫|待者)\s*[:：]\s*(（部分）)?')
ms=list(hpat.finditer(court_txt))
print('court headings',len(ms),[m.group(0)[:20] for m in ms])
CS={'權杖':'wands','聖杯':'cups','寶劍':'swords','寶劍':'swords','錢幣':'pentacles','宝剑':'swords','宝劍':'swords'}
CR={'國王':'king','皇后':'queen','王後':'queen','王后':'queen','騎士':'knight','侍者':'page','侍從':'page','侍从':'page','侍卫':'page','待者':'page'}
for idx,m in enumerate(ms):
    key=f"{CS[m.group(1)]}_{CR[m.group(2)]}"
    end=ms[idx+1].start() if idx+1<len(ms) else len(court_txt)
    body=court_txt[m.end():end]
    res[key]={"title":m.group(0).strip(),"text":clean(body.split('\n')),"partial":True}

json.dump(res,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total sections',len(res),'chars',sum(len(v['text']) for v in res.values()))
allkeys=[f'major_{i:02d}' for i in range(22)]
for s in ['wands','cups','swords','pentacles']:
    allkeys += [f'{s}_ace'] + [f'{s}_{n:02d}' for n in range(2,11)] + [f'{s}_{r}' for r in ['page','knight','queen','king']]
missing_all=[k for k in allkeys if k not in res]
print('missing all',missing_all)
for k in ['wands_ace','wands_10','cups_03','pentacles_04','pentacles_ace','wands_king']:
    print('---',k, res.get(k,{}).get('title',''), '|len', len(res.get(k,{}).get('text','')), '|', res.get(k,{}).get('text','')[:80].replace('\n','⏎'))
