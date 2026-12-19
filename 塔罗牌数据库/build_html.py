# -*- coding: utf-8 -*-
"""将 tarot_db.json + card_images_rws（1909 版韦特塔罗）内嵌生成两个单文件离线查询页：
  ../塔罗牌查询.html            完整版（朵朵窝 Polly 主数据 + 两本参考书）
  ../塔罗牌查询_参考资料版.html  仅两本参考书（不含朵朵窝文本）
"""
import os, json, base64, io, copy

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
db = json.load(open(os.path.join(BASE, "tarot_db.json"), encoding="utf-8"))

# ---------- 读取韦特塔罗牌面图（card_images_rws），统一缩到 300px 宽再内嵌 ----------
idx = json.load(open(os.path.join(BASE, "card_images_rws", "index.json"), encoding="utf-8"))
IMG_W = 300   # 详情页展示宽 222px，300px 足够清晰且控制单文件体积
IMG = {}      # id -> data URI（详情 / 图鉴用）
THUMB = {}    # id -> 小图 data URI（侧栏列表用）
try:
    from PIL import Image
    has_pil = True
except Exception:
    has_pil = False

for r in idx:
    cid = r["id"]
    if has_pil:
        im = Image.open(r["out"]).convert("RGB")
        if im.width > IMG_W:
            im = im.resize((IMG_W, round(im.height * IMG_W / im.width)), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=84, optimize=True)
        IMG[cid] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        im.thumbnail((56, 84), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=78, optimize=True)
        THUMB[cid] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    else:
        raw = open(r["out"], "rb").read()
        IMG[cid] = "data:image/jpeg;base64," + base64.b64encode(raw).decode()
        THUMB[cid] = IMG[cid]

data_js = json.dumps(db, ensure_ascii=False).replace("</", "<\\/")
img_js = json.dumps(IMG, ensure_ascii=False).replace("</", "<\\/")
thumb_js = json.dumps(THUMB, ensure_ascii=False).replace("</", "<\\/")
missing = [c["id"] for c in db["cards"] if c["id"] not in IMG]
assert not missing, missing

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__PAGE_TITLE__</title>
<style>
:root{
  --bg:#faf6ee; --panel:#fffdf8; --paper:#fffaf0; --ink:#2d2823; --muted:#7c7165;
  --line:#e8dccd; --line-strong:#d8c7b1; --accent:#9a5f3c; --accent-soft:#f4e6da;
  --major:#a8791f; --wands:#c05f3c; --cups:#3f78a8; --swords:#666793; --pentacles:#4d8459;
  --radius:14px;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--ink);
  font-family:"PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif;font-size:15px;line-height:1.75;}
.serif{font-family:"Songti SC","STSong","Noto Serif SC","SimSun",serif;}
header.top{max-width:1240px;margin:0 auto;padding:26px 22px 10px;display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap}
header.top h1{font-size:24px;margin:0;letter-spacing:.5px;font-weight:700}
header.top h1 small{font-size:13px;font-weight:400;color:var(--muted);margin-left:10px;letter-spacing:0}
header.top .meta{font-size:12.5px;color:var(--muted);text-align:right;line-height:1.9}
header.top .meta b{color:var(--accent);font-weight:600}
.layout{max-width:1240px;margin:0 auto;padding:10px 22px 34px;display:grid;grid-template-columns:320px 1fr;gap:18px;align-items:start}
@media(max-width:900px){.layout{grid-template-columns:1fr}}
.sidebar{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px;position:sticky;top:14px;max-height:calc(100vh - 28px);display:flex;flex-direction:column;gap:10px}
@media(max-width:900px){.sidebar{position:static;max-height:440px}}
.searchbox{position:relative}
.searchbox input{width:100%;padding:10px 12px 10px 34px;border:1px solid var(--line-strong);border-radius:10px;background:var(--paper);font-size:14px;outline:none;color:var(--ink)}
.searchbox input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.searchbox .icon{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--muted);font-size:14px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{border:1px solid var(--line-strong);background:var(--paper);color:var(--muted);border-radius:999px;padding:3px 11px;font-size:12.5px;cursor:pointer;transition:.15s}
.chip:hover{border-color:var(--accent);color:var(--accent)}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff}
.toolrow{display:flex;align-items:center;justify-content:space-between;gap:8px}
.count{font-size:12px;color:var(--muted);padding:0 2px}
.viewtog{display:flex;border:1px solid var(--line-strong);border-radius:8px;overflow:hidden;font-size:12px;flex:none}
.viewtog span{padding:3px 11px;cursor:pointer;background:var(--paper);color:var(--muted);user-select:none}
.viewtog span.on{background:var(--accent);color:#fff}
.list{overflow:auto;flex:1;min-height:120px;display:flex;flex-direction:column;gap:5px;padding-right:3px}
.item{display:flex;align-items:center;gap:9px;padding:6px 9px;border-radius:9px;cursor:pointer;border:1px solid transparent}
.item:hover{background:var(--paper);border-color:var(--line)}
.item.on{background:var(--accent-soft);border-color:#e2c9b4}
.item .no{width:22px;text-align:right;font-size:11.5px;color:var(--muted);font-variant-numeric:tabular-nums;flex:none}
.item .dot{width:7px;height:7px;border-radius:50%;flex:none;background:var(--major)}
.item .th{width:24px;height:35px;object-fit:cover;border-radius:3px;flex:none;border:1px solid var(--line);background:#fff}
.item[data-suit="wands"] .dot{background:var(--wands)}
.item[data-suit="cups"] .dot{background:var(--cups)}
.item[data-suit="swords"] .dot{background:var(--swords)}
.item[data-suit="pentacles"] .dot{background:var(--pentacles)}
.item .nm{font-size:14px;font-weight:600;white-space:nowrap}
.item .en{font-size:11px;color:var(--muted);margin-left:auto;max-width:110px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:none}
.detail{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:24px 28px 28px;min-height:60vh}
@media(max-width:900px){.detail{padding:18px 16px 22px}}
.dhead{padding-bottom:14px;border-bottom:1px solid var(--line);margin-bottom:16px}
.dtop{display:flex;gap:22px;align-items:flex-start}
.dinfo{flex:1;min-width:0}
.cardpic{flex:none;margin:0;width:222px}
.cardpic.wide{width:336px}
.cardpic img{width:100%;display:block;border-radius:10px;border:1px solid var(--line);box-shadow:0 8px 20px rgba(90,60,30,.13);background:#fff}
.cardpic figcaption{font-size:11.5px;color:var(--muted);text-align:center;margin-top:7px;line-height:1.5}
@media(max-width:640px){.dtop{flex-direction:column;gap:12px}.cardpic{width:180px}.cardpic.wide{width:270px}}
.dnav{display:flex;align-items:center;gap:8px;margin-top:16px;flex-wrap:wrap}
.dnav button{font:inherit;font-size:12.5px;border:1px solid var(--line-strong);background:var(--paper);color:var(--accent);border-radius:8px;padding:3px 12px;cursor:pointer}
.dnav button:hover:not(:disabled){border-color:var(--accent);background:var(--accent-soft)}
.dnav button:disabled{opacity:.35;cursor:default}
.dnav .pos{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.dtitle{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.dtitle h2{margin:0;font-size:27px;letter-spacing:1px}
.dtitle .en{font-size:14px;color:var(--muted);font-style:italic}
.dtitle .id{font-size:11.5px;color:var(--muted);background:var(--paper);border:1px solid var(--line);padding:1px 7px;border-radius:6px}
.dmeta{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12.5px}
.badge{padding:2px 9px;border-radius:999px;font-size:12px;background:var(--paper);border:1px solid var(--line);color:var(--muted)}
.badge.major{color:var(--major);border-color:#e6d5ae;background:#fbf4e4}
.alias{margin-top:10px;font-size:12.5px;color:var(--muted);line-height:1.8}
.alias span{display:inline-block;background:var(--paper);border:1px solid var(--line);border-radius:5px;padding:0 6px;margin:2px 4px 2px 0}
.sec{margin-top:18px}
.sec-h{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:700;letter-spacing:.5px;color:var(--accent);margin-bottom:8px}
.sec-h .bar{width:3px;height:15px;background:var(--accent);border-radius:2px}
.sec-h .sub{font-weight:400;color:var(--muted);font-size:12px;letter-spacing:0}
.field{margin:10px 0 0}
.field .lab{display:inline-block;font-size:12px;color:#fff;background:var(--accent);border-radius:4px;padding:1px 7px;margin-bottom:4px;font-weight:600}
.field .lab.ko{background:#6f7d8c}
.field .lab.img{background:#8f7a5a}
.field p{margin:4px 0 0;text-align:justify}
.kws{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
.kw{background:var(--paper);border:1px solid var(--line-strong);color:#6a4a32;border-radius:999px;padding:2px 11px;font-size:13px}
.note{font-size:12.5px;color:#8a5a3a;background:#fbf0e4;border:1px dashed #e2c4a6;border-radius:8px;padding:8px 11px;margin-top:14px}
details.aux{border:1px solid var(--line);border-radius:10px;padding:0 14px;margin-top:12px;background:var(--paper)}
details.aux>summary{cursor:pointer;padding:10px 0;font-size:13px;font-weight:700;color:#5d5348;list-style:none;display:flex;align-items:center;gap:8px}
details.aux>summary::-webkit-details-marker{display:none}
details.aux>summary::before{content:"+";width:16px;height:16px;border:1px solid var(--line-strong);border-radius:4px;display:inline-flex;align-items:center;justify-content:center;font-size:12px;color:var(--accent);flex:none}
details.aux[open]>summary::before{content:"−"}
details.aux .inner{padding:0 0 12px}
.ref01text{white-space:pre-wrap;font-size:13.5px;line-height:1.9;color:#4a423a;max-height:320px;overflow:auto;background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 12px}
.partial{display:inline-block;font-size:11px;color:#9a5f3c;background:#f8ebdf;border:1px solid #e7ccb4;border-radius:5px;padding:0 6px;margin-left:6px;font-weight:400}
.gwraphead{display:flex;align-items:baseline;gap:10px;margin-bottom:12px;flex-wrap:wrap}
.gwraphead b{font-size:17px}
.gwraphead span{font-size:12px;color:var(--muted)}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:12px}
@media(max-width:520px){.gallery{grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:9px}}
.gitem{appearance:none;font:inherit;color:inherit;display:flex;flex-direction:column;align-items:center;background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:9px 8px 8px;cursor:pointer;transition:.15s;text-align:center}
.gitem:hover{border-color:var(--accent);box-shadow:0 5px 14px rgba(90,60,30,.12);transform:translateY(-2px)}
.gitem.on{border-color:var(--accent);background:var(--accent-soft)}
.gthumb{width:100%;aspect-ratio:191/280;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:6px;overflow:hidden;border:1px solid var(--line)}
.gthumb img{max-width:100%;max-height:100%;display:block}
.gno{font-size:11px;color:var(--muted);margin-top:6px;font-variant-numeric:tabular-nums}
.gname{font-size:13.5px;font-weight:600;line-height:1.5}
.gen{font-size:10.5px;color:var(--muted);max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gitem[data-suit="major"] .gname{color:var(--major)}
.gitem[data-suit="wands"] .gname{color:var(--wands)}
.gitem[data-suit="cups"] .gname{color:var(--cups)}
.gitem[data-suit="swords"] .gname{color:var(--swords)}
.gitem[data-suit="pentacles"] .gname{color:var(--pentacles)}
footer{max-width:1240px;margin:0 auto;padding:0 22px 30px;color:var(--muted);font-size:12px;line-height:1.9}
footer b{color:#5d5348}
.empty{padding:60px 20px;text-align:center;color:var(--muted)}
mark{background:#f6e3b4;color:inherit;padding:0 1px;border-radius:2px}
.vswitch{display:inline-block;margin-top:6px;font-size:12.5px;color:var(--accent);text-decoration:none;border-bottom:1px dashed var(--line-strong)}
.vswitch:hover{border-bottom-color:var(--accent)}
.puretag{display:inline-block;font-size:11.5px;color:#8a5a3a;background:#f8ebdf;border:1px solid #e7ccb4;border-radius:5px;padding:0 7px;margin-left:8px;vertical-align:middle;letter-spacing:0}
</style>
</head>
<body>
<header class="top">
  <h1 class="serif">__H1__ <small>__H1SMALL__</small></h1>
  <div class="meta">__META__<br><a class="vswitch" href="__SWITCH_HREF__">__SWITCH_TEXT__</a></div>
</header>
<div class="layout">
  <aside class="sidebar">
    <div class="searchbox"><span class="icon">⌕</span><input id="q" type="search" placeholder="搜索牌名 / 别名 / 牌义关键词…" autocomplete="off"></div>
    <div class="chips" id="filters">
      <span class="chip on" data-f="all">全部</span>
      <span class="chip" data-f="major">大阿卡纳</span>
      <span class="chip" data-f="wands">权杖</span>
      <span class="chip" data-f="cups">圣杯</span>
      <span class="chip" data-f="swords">宝剑</span>
      <span class="chip" data-f="pentacles">星币</span>
    </div>
    <div class="toolrow">
      <div class="count" id="count"></div>
      <div class="viewtog" id="viewtog"><span class="on" data-v="detail">阅读</span><span data-v="grid">图鉴</span></div>
    </div>
    <div class="list" id="list"></div>
  </aside>
  <main class="detail" id="detail"></main>
</div>
<footer>
__FOOTER__
</footer>
<script>
const DB = __DATA__;
const IMG = __IMG__;
const THUMB = __THUMB__;
const CARDS = DB.cards;
const SUIT_NAME = {wands:'权杖', cups:'圣杯', swords:'宝剑', pentacles:'星币'};
let curId = 'major_00', curFilter = 'all', curQ = '', view = 'detail';
const $ = s => document.querySelector(s);
const esc = s => String(s==null?'':s).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
const pad2 = n => String(n).padStart(2,'0');
const IMG_CAPTION = '韦特塔罗牌面 · 1909（公有领域）';

function fullText(c){
  const p = c.polly || {};
  return [c.name_cn,c.name_en,c.polly_title||'',(c.aliases||[]).join(' '),p.keywords||'',p.image_meaning||'',p.upright||'',p.reversed||'',
    c.ref02.image_meaning,c.ref02.upright_general,c.ref02.upright_relationships,c.ref02.reversed,c.ref01.text,(c.ref03&&c.ref03.text)||''].join('\n').toLowerCase();
}
function matchFilter(c,f){ if(f==='all') return true; if(f==='major') return c.arcana==='major'; return c.suit===f; }
function visible(){
  const q = curQ.trim().toLowerCase();
  return CARDS.filter(c => matchFilter(c,curFilter) && (!q || fullText(c).includes(q) || (c.aliases||[]).some(a=>a.toLowerCase().includes(q))));
}
function selectCard(id, opts){
  curId = id; view = 'detail';
  document.querySelectorAll('#viewtog span').forEach(x=>x.classList.toggle('on', x.dataset.v==='detail'));
  renderList(); renderDetail();
  if(opts && opts.scroll) window.scrollTo({top:0, behavior:'smooth'});
  if(window.innerWidth<=900 && !(opts && opts.scroll)) $('#detail').scrollIntoView({behavior:'smooth', block:'start'});
}
function renderList(){
  const arr = visible();
  $('#count').textContent = '显示 ' + arr.length + ' / ' + CARDS.length + ' 张';
  const list = $('#list');
  if(!arr.length){ list.innerHTML = '<div class="count" style="padding:14px 6px">没有匹配的牌，换个关键词试试</div>'; return; }
  list.innerHTML = arr.map(c=>`<div class="item ${c.id===curId?'on':''}" data-id="${c.id}" data-suit="${c.suit||''}">
    <span class="no">${c.order}</span>${THUMB[c.id]?`<img class="th" src="${THUMB[c.id]}" alt="">`:'<span class="dot"></span>'}<span class="nm">${esc(c.name_cn)}</span><span class="en">${esc(c.name_en)}</span></div>`).join('');
  list.querySelectorAll('.item').forEach(el=>el.onclick=()=>selectCard(el.dataset.id));
  const on = list.querySelector('.item.on');
  if(on){ const lr = list.getBoundingClientRect(), or = on.getBoundingClientRect();
    if(or.top < lr.top) list.scrollTop += or.top - lr.top - 4;
    else if(or.bottom > lr.bottom) list.scrollTop += or.bottom - lr.bottom + 4; }
}
function kws(s){
  return (s||'').replace(/^关键词[:：]\s*/,'').split(/[、，,;；]/).map(x=>x.trim()).filter(Boolean);
}
function fld(lab, text, cls){
  if(!text) return '';
  return `<div class="field"><span class="lab ${cls||''}">${lab}</span><p>${esc(text)}</p></div>`;
}
function renderDetail(){
  const c = CARDS.find(x=>x.id===curId); if(!c) return;
  const el = $('#detail'); el.classList.remove('gridmode');
  const p = c.polly || null, r2 = c.ref02, r1 = c.ref01, r3 = c.ref03 || {text:''};
  const r3sub = esc((r3.chapter||'') + (r3.page ? (r3.chapter?' · ':'') + 'p.' + r3.page : ''));
  const r3box = (r3.text) ? `<details class="aux"><summary>辅助 · 《78度的智慧》${r3sub?`<span class="sub">${r3sub}</span>`:''}</summary><div class="inner"><div class="ref01text">${esc(r3.text)}</div></div></details>` : '';
  const kw = p ? kws(p.keywords) : [];
  const arr = visible();
  const navArr = arr.length ? arr : CARDS;
  const navPos = navArr.findIndex(x=>x.id===c.id);
  const meta = c.arcana==='major'
    ? `<span class="badge major">大阿卡纳 · ${esc(String(c.number))}</span>`
    : `<span class="badge">小阿卡纳 · ${esc(c.suit_cn)} · ${esc(c.element)}</span><span class="badge">${esc(c.rank)}</span>`;
  const pic = IMG[c.id] ? `<figure class="cardpic"><img src="${IMG[c.id]}" alt="${esc(c.name_cn)} 韦特塔罗牌面"><figcaption>${IMG_CAPTION}</figcaption></figure>` : '';
  let h = `<div class="dhead"><div class="dtop">${pic}<div class="dinfo">
    <div class="dtitle"><h2 class="serif">${esc(c.name_cn)}</h2><span class="en">${esc(c.name_en)}</span><span class="id">${esc(c.id)}</span></div>
    <div class="dmeta">${meta}${p && c.polly_title ? `<span class="badge">${esc(c.polly_title)}</span>` : ''}</div>
    <div class="alias">别名：${(c.aliases||[]).map(a=>`<span>${esc(a)}</span>`).join('')}</div>
    <div class="dnav"><button id="prev" ${navPos<=0?'disabled':''}>← 上一张</button><span class="pos">${navPos+1} / ${navArr.length}</span><button id="next" ${navPos>=navArr.length-1?'disabled':''}>下一张 →</button></div>
  </div></div></div>`;
  if(p){
    h += `<div class="sec"><div class="sec-h"><span class="bar"></span>主数据 · dodowo 朵朵窝《用户手册》<span class="sub">（正位 / 逆位；大牌含牌面意象与关键词）</span></div>`;
    if(kw.length) h += `<div class="field"><span class="lab img">关键词</span><div class="kws">${kw.map(k=>`<span class="kw">${esc(k)}</span>`).join('')}</div></div>`;
    h += fld('牌面意象', p.image_meaning, 'img');
    h += fld('正位', p.upright);
    h += fld('逆位', p.reversed, 'ko');
    h += `</div>`;
    h += `<details class="aux"><summary>辅助 · 《其实你已经很塔罗了》（更细：意象 / 大体意义 / 两性关系 / 倒立）</summary><div class="inner">`;
    h += fld('牌面意象', r2.image_meaning, 'img');
    h += fld('大体意义', r2.upright_general);
    h += fld('两性关系', r2.upright_relationships);
    h += fld('倒立的牌', r2.reversed, 'ko');
    h += `</div></details>`;
    h += `<details class="aux"><summary>辅助 · 《塔罗葵花宝典》${r1.partial?'<span class="partial">原书标注：部分</span>':''}</summary><div class="inner"><div class="ref01text">${esc(r1.text)}</div></div></details>`;
    h += r3box;
  } else {
    h += `<div class="sec"><div class="sec-h"><span class="bar"></span>《其实你已经很塔罗了》<span class="sub">Paul Fenton-Smith（牌面意象 / 大体意义 / 两性关系 / 倒立）</span></div>`;
    h += fld('牌面意象', r2.image_meaning, 'img');
    h += fld('大体上的意义', r2.upright_general);
    h += fld('两性关系上的意义', r2.upright_relationships);
    h += fld('倒立的牌', r2.reversed, 'ko');
    h += `</div>`;
    h += `<details class="aux"><summary>《塔罗葵花宝典》（简体转写${r1.partial?' · <span class="partial">原书标注：部分</span>':''}）</summary><div class="inner"><div class="ref01text">${esc(r1.text)}</div></div></details>`;
    h += r3box;
  }
  if(c.data_notes) h += `<div class="note">数据备注：${esc(c.data_notes)}</div>`;
  el.innerHTML = h;
  const prev = $('#prev'), next = $('#next');
  if(prev) prev.onclick = ()=>{ if(navPos>0) selectCard(navArr[navPos-1].id, {scroll:false}); };
  if(next) next.onclick = ()=>{ if(navPos<navArr.length-1) selectCard(navArr[navPos+1].id, {scroll:false}); };
}
function renderGallery(){
  const arr = visible();
  const el = $('#detail'); el.classList.add('gridmode');
  if(!arr.length){ el.innerHTML = '<div class="empty">没有找到匹配的牌</div>'; return; }
  let h = `<div class="gwraphead"><b class="serif">牌面图鉴</b><span>共 ${arr.length} 张 · 点击任意牌面查看完整牌义</span></div><div class="gallery">`;
  h += arr.map(c=>`<button class="gitem ${c.id===curId?'on':''}" data-id="${c.id}" data-suit="${c.arcana==='major'?'major':c.suit}">
      <span class="gthumb">${IMG[c.id]?`<img src="${IMG[c.id]}" alt="${esc(c.name_cn)} 牌面" loading="lazy">`:''}</span>
      <span class="gno">${c.order}</span><span class="gname">${esc(c.name_cn)}</span><span class="gen">${esc(c.name_en)}</span></button>`).join('');
  h += `</div>`;
  el.innerHTML = h;
  el.querySelectorAll('.gitem').forEach(b=>b.onclick=()=>selectCard(b.dataset.id, {scroll:true}));
}
function renderMain(){ if(view==='grid') renderGallery(); else renderDetail(); }
$('#q').addEventListener('input', e=>{ curQ = e.target.value; const arr = visible(); if(arr.length && !arr.some(c=>c.id===curId)){ curId = arr[0].id; } renderList(); if(arr.length) renderMain(); else { $('#detail').classList.remove('gridmode'); $('#detail').innerHTML = '<div class="empty">没有找到匹配的牌</div>'; } });
document.querySelectorAll('#filters .chip').forEach(ch=>ch.onclick=()=>{
  document.querySelectorAll('#filters .chip').forEach(x=>x.classList.remove('on')); ch.classList.add('on');
  curFilter = ch.dataset.f; const arr = visible(); if(arr.length && !arr.some(c=>c.id===curId)){ curId = arr[0].id; }
  renderList(); renderMain();
});
document.querySelectorAll('#viewtog span').forEach(v=>v.onclick=()=>{
  if(view===v.dataset.v) return;
  view = v.dataset.v;
  document.querySelectorAll('#viewtog span').forEach(x=>x.classList.toggle('on', x.dataset.v===view));
  renderMain();
});
renderList(); renderDetail();
</script>
</body>
</html>
"""
def safe_json(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def render_html(db_obj, page):
    html = (HTML
            .replace("__PAGE_TITLE__", page["title"])
            .replace("__H1__", page["h1"])
            .replace("__H1SMALL__", page["h1small"])
            .replace("__META__", page["meta"])
            .replace("__SWITCH_HREF__", page["switch_href"])
            .replace("__SWITCH_TEXT__", page["switch_text"])
            .replace("__FOOTER__", page["footer"])
            .replace("__DATA__", safe_json(db_obj))
            .replace("__IMG__", img_js)
            .replace("__THUMB__", thumb_js))
    out = os.path.join(ROOT, page["file"])
    open(out, "w", encoding="utf-8").write(html)
    print(out, os.path.getsize(out), "bytes  cards", len(db_obj["cards"]))


# ---------- 仅参考资料版（去掉朵朵窝的牌义内容，保留两本参考书） ----------
def make_ref_only_db(src):
    d = copy.deepcopy(src)
    for c in d["cards"]:
        c["polly"] = None
        c["polly_title"] = ""
        note = c.get("data_notes") or ""
        if note:
            parts = [p for p in note.split("；")
                     if p and not any(k in p for k in ("Polly", "dodowo", "朵朵窝", "手册"))]
            c["data_notes"] = "；".join(parts)
    d["meta"] = {
        "title": "塔罗牌 · 78 张牌义查询库（参考资料版，不含朵朵窝）",
        "sources": [
            {"key": "ref02", "name": "《其实你已经很塔罗了》", "author": "Paul Fenton-Smith",
             "note": "文字层提取，78 张全；20 审判缺两性小节，权杖三/圣杯三缺「大体上的意义」标题（已归入 upright_general）。"},
            {"key": "ref01", "name": "《塔罗葵花宝典》", "author": "向日葵",
             "note": "简体文字版，78 张全，无节选标注；ref01.text 为整段，未拆分正逆位。"},
            {"key": "ref03", "name": "《78度的智慧》", "author": "Rachel Pollack",
             "note": "中文珍藏版扫描版（422 页）全本 OCR，已统一转为简体；按牌名逐段切分，章名与起始页码见 ref03.chapter / ref03.page；扫描识别可能有形近字。"},
        ],
        "generated_at": d["meta"].get("generated_at", ""),
        "card_count": len(d["cards"]),
        "field_guide": {
            "ref02": "image_meaning 牌面意象、upright_general 大体意义、upright_relationships 两性关系、reversed 倒立",
            "ref01": "text 为原书整段（简体，含牌面/正逆位/占星实例），partial=true 表示原书即标注节选",
            "ref03": "text 为《78度的智慧》对应牌整段（简体转写，含章名 chapter 与起始页码 page）；扫描版 OCR，个别形近字可能残留误差",
            "image": "牌面插画：1909 版韦特塔罗（Rider-Waite-Smith，公有领域，Wikimedia Commons），仅作认牌用；image_source 为图源说明",
        },
        "license": "仅供个人学习、查询参考；三本参考书版权归各自作者/出版方，请勿公开再分发全文。",
    }
    return d


PAGES = [
    dict(
        file="塔罗牌查询.html",
        title="Polly的奇幻世界塔罗牌 · 牌义查询库",
        h1="Polly的奇幻世界塔罗牌",
        h1small="78 张牌义查询库 · 含牌面图",
        meta="主数据：<b>dodowo 朵朵窝《用户手册》</b>（文字）<br>牌面图：<b>1909 版韦特塔罗</b>（公有领域）<br>辅助：《其实你已经很塔罗了》 · 《塔罗葵花宝典》 · 《78度的智慧》<br>整理日期 2026-12-20 · 仅供个人学习",
        switch_href="塔罗牌查询_参考资料版.html",
        switch_text="→ 切到参考资料版（不含朵朵窝）",
        footer='''  <b>牌面图</b>：1909 版韦特塔罗（Rider-Waite-Smith，Pamela Colman Smith 绘，公有领域），取自 Wikimedia Commons，统一缩至 300px 宽并内嵌于本页，离线可用；牌义文字仍按朵朵窝手册整理，配图为经典韦特牌面，与原手册插画构图细节可能不同。<br>
  <b>来源说明</b>：Polly 主数据来自朵朵窝官网用户手册（2025-07-02，图片长文经 OCR 识别整理，个别形近字可能残留识别误差，引用前可对照原手册 PDF）；《其实你已经很塔罗了》为文字层提取，完整 78 张；《塔罗葵花宝典》为简体文字版（101 页），完整 78 张；《78度的智慧》为扫描版全本 OCR（422 页），已统一转为简体，个别形近字可能残留识别误差。<br>
  版权归原作者 / dodowo 朵朵窝所有，请勿公开再分发全文。''',
        data=db,
    ),
    dict(
        file="塔罗牌查询_参考资料版.html",
        title="塔罗牌义查询 · 参考资料版（不含朵朵窝）",
        h1="塔罗牌义查询库",
        h1small="参考资料版 · 仅三本塔罗书",
        meta="来源：<b>《其实你已经很塔罗了》</b> Paul Fenton-Smith<br>《塔罗葵花宝典》 向日葵（简体文字版）<br>《78度的智慧》 Rachel Pollack（OCR 转写）<br>整理日期 2026-12-20 · 仅供个人学习",
        switch_href="塔罗牌查询.html",
        switch_text="→ 切到完整版（含朵朵窝）",
        footer='''  <b>来源说明</b>：《其实你已经很塔罗了》为文字层提取，完整 78 张（20 审判缺两性小节；权杖三/圣杯三缺「大体上的意义」标题）；《塔罗葵花宝典》为简体文字版，完整 78 张；《78度的智慧》为扫描版全本 OCR（422 页），已统一转为简体，个别形近字可能残留识别误差。<br>
  <b>本页不含朵朵窝《Polly 用户手册》的牌义文本</b>；牌面图为 1909 版韦特塔罗（Rider-Waite-Smith，公有领域），仅作认牌用。<br>
  版权归原作者 / 出版方所有，请勿公开再分发全文。''',
        data=make_ref_only_db(db),
    ),
]

for page in PAGES:
    render_html(page["data"], page)
