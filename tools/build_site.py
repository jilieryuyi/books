# -*- coding: utf-8 -*-
"""books 仓库 -> 静态书目站（分目录、可续跑版）

用法：
  python tools/build_site.py --dir "chinese books"   # 处理单个目录（写入 tools/_cache）
  python tools/build_site.py --merge                 # 合并缓存并生成站点
  python tools/build_site.py --all                   # 依次处理全部目录再合并
"""
import json
import html
import os
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / "_cache"

LANGS = {
    "chinese books": ("chinese", "中文", 1),
    "english books": ("english", "英文", 2),
    "russian books": ("russian", "俄文", 3),
    "japanese books": ("japanese", "日文", 4),
    "korean books": ("korean", "韩文", 5),
    "german books": ("german", "德文", 6),
    "french books": ("french", "法文", 7),
    "spanish books": ("spanish", "西班牙文", 8),
    "ptalian books": ("italian", "意大利文", 9),
    "italian books": ("italian", "意大利文", 9),
    "portuguese books": ("portuguese", "葡萄牙文", 10),
    "polish books": ("polish", "波兰文", 11),
    "romanian books": ("romanian", "罗马尼亚文", 12),
    "danish books": ("danish", "丹麦文", 13),
    "arabic books": ("arabic", "阿拉伯文", 14),
    "hindi books": ("hindi", "印地文", 15),
    "persian books": ("persian", "波斯文", 16),
    "unknown books": ("unknown", "未分类", 90),
}
OTHER_DIRS = ["python", "网站", "book", "UML", "MySQL", "git", "gitbook",
              "document", "Mark", "learn", "algorithm", "computer", "product", "Programm"]

FMT_MAP = {
    ".pdf": "PDF", ".epub": "EPUB", ".mobi": "MOBI", ".azw3": "AZW3", ".azw": "AZW",
    ".fb2": "FB2", ".djvu": "DJVU", ".chm": "CHM", ".chw": "CHW", ".txt": "TXT",
    ".doc": "DOC", ".docx": "DOCX", ".ppt": "PPT", ".pptx": "PPTX", ".rtf": "RTF",
    ".rar": "RAR", ".zip": "ZIP", ".7z": "7Z", ".exe": "EXE", ".html": "HTML",
    ".htm": "HTML", ".md": "MD", ".xml": "XML", ".lit": "LIT", ".prc": "PRC",
    ".pdb": "PDB", ".iso": "ISO", ".mp3": "MP3", ".m4a": "M4A", ".jpg": "JPG",
    ".png": "PNG", ".cue": "CUE", ".apk": "APK", ".tar": "TAR", ".gz": "GZ",
}

R_NAME = re.compile(r"##\s*名称[^\n]*\n+([^\n]+)")
R_LANG = re.compile(r"##\s*语言[^\n]*\n+([^\n]+)")
R_SIZE = re.compile(r"##\s*大小[^\n]*\n+([^\n]+)")
R_MD5 = re.compile(r"##\s*MD5[^\n]*\n+([^\n#]+)")
R_C_LANG = re.compile(r"- 语言：([^\n]*)")
R_C_FMT = re.compile(r"- 格式：([^\n]*)")
R_C_SIZE = re.compile(r"- 大小：([^\n]*)")
R_BR = re.compile(r"\[([^\]]+)\]")
R_PAR = re.compile(r"\(([^()]*)\)")
R_BOOK = re.compile(r"《([^》]+)》")
R_ID = re.compile(r"^[0-9]+、")


def parse_stub(text):
    d = {}
    m = R_NAME.search(text)
    if m:
        d["name"] = m.group(1).strip()
    m = R_LANG.search(text)
    if m:
        d["lang"] = m.group(1).strip()
    m = R_SIZE.search(text)
    if m:
        d["size"] = m.group(1).strip()
    m = R_MD5.search(text)
    if m:
        d["md5"] = m.group(1).strip()
    if not d.get("lang"):
        m = R_C_LANG.search(text)
        if m:
            v = m.group(1).strip()
            d["lang"] = "" if v in ("未标注", "未知", "—") else v
    if not d.get("size"):
        m = R_C_SIZE.search(text)
        if m:
            v = m.group(1).strip()
            d["size"] = "" if v in ("未标注", "未知") else v
    if not d.get("fmt"):
        m = R_C_FMT.search(text)
        if m:
            v = m.group(1).strip()
            d["fmt"] = "" if v in ("未知", "未标注") else v
    return d


YEAR_RE = re.compile(r"^((?:19|20)\d{2})(?:[\.\-_].*)?$")
PUB_RE = re.compile(r"出版社|大学出版|书局|出版公司|Press|Publishing|Verlag|Editions|Books", re.I)
VER_RE = re.compile(r"扫描版|文字版|电子版|全彩版|清晰版|高清版|完整版|典藏|修订版|插图|套装|全集")


def split_name(raw_name):
    name = html.unescape(raw_name or "").strip()
    name = R_ID.sub("", name)
    author = year = pub = fmt = ""

    ext = os.path.splitext(name)[1].lower()
    fmt = FMT_MAP.get(ext, "")

    if "_russian_" in name:
        body = name.split("_russian_", 1)[1]
        body = re.sub(r"__.*$", "", body)
        parts = [p.strip() for p in body.split("_") if p.strip()]
        if parts:
            title = parts[0]
            author = " ".join(parts[1:])
            name = title

    for b in R_BR.findall(name):
        b = b.strip()
        if YEAR_RE.match(b):
            year = year or b[:4]
        elif PUB_RE.search(b):
            pub = pub or b
    name = R_BR.sub("", name)

    for p in R_PAR.findall(name):
        p = p.strip()
        if not p or len(p) > 60:
            continue
        if VER_RE.search(p) or re.search(r"\d{4}", p):
            continue
        if re.search(r"[一-龥A-Za-z]", p):
            author = author or R_BR.sub("", p).strip()
    name = R_PAR.sub("", name)

    m = R_BOOK.search(name)
    if m:
        name = m.group(1)

    name = name.replace("_", " ")
    name = re.sub(r",\s*", " ", name)
    name = re.sub(r"[\[\]【】]", " ", name)
    for _ in range(3):
        name = re.sub(r"\.(pdf|epub|mobi|azw3|azw|fb2|djvu|chm|txt|rar|zip|docx?|pptx?|exe|html?)$",
                      "", name, flags=re.I)
    name = re.sub(r"\s{2,}", " ", name).strip(" .-_、\u3000")
    return name, author, year, pub, fmt


def clean_md(name, lang, size, fmt, md5):
    parts = ["# " + name, ""]
    parts.append("- 语言：" + (lang or "未标注"))
    parts.append("- 格式：" + (fmt or "未知"))
    parts.append("- 大小：" + (size or "未标注"))
    if md5:
        parts.append("- MD5：" + md5)
    parts += ["", "> 本站仅收录书目信息与内容概览，不提供书籍文件的在线下载。", ""]
    return "\n".join(parts)


def process_dir(folder_name, shard=None):
    key = LANGS.get(folder_name, ("other", "其他", 95))[0]
    if folder_name in LANGS:
        info = LANGS[folder_name]
    else:
        info = ("other", "其他", 95)
    folder = ROOT / folder_name
    if not folder.is_dir():
        return 0
    out = []
    done = 0
    t0 = time.time()
    entries = [e for e in os.scandir(folder) if e.is_file() and e.name.lower().endswith(".md")]
    entries.sort(key=lambda e: e.name)
    if shard:
        k, n = shard
        step = (len(entries) + n - 1) // n
        entries = entries[(k - 1) * step: k * step]
    for entry in entries:
        if not entry.is_file() or not entry.name.lower().endswith(".md"):
            continue
        done += 1
        try:
            text = open(entry.path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        f = parse_stub(text)
        raw = f.get("name") or os.path.splitext(entry.name)[0].replace(".md", "")
        name, author, year, pub, fmt = split_name(raw)
        if not fmt:
            fmt = f.get("fmt", "")
        if not fmt:
            base = entry.name.lower()
            for e, lab in FMT_MAP.items():
                if base.endswith(e + ".md"):
                    fmt = lab
                    break
        size = f.get("size", "")
        out.append([name, author, year, pub, size, fmt])
        # 内容与目标一致就不再写盘，便于续跑
        new_text = clean_md(name, f.get("lang", ""), size, fmt, f.get("md5", ""))
        if new_text != text:
            try:
                open(entry.path, "w", encoding="utf-8").write(new_text)
            except OSError:
                pass
        if done % 20000 == 0:
            print("    %s … %d (%.0fs)" % (folder_name, done, time.time() - t0), flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^0-9A-Za-z\u4e00-\u9fa5-]+", "_", folder_name)
    if shard:
        safe += "_s%dof%d" % shard
    (CACHE / ("part-%s--%s.json" % (key, safe))).write_text(
        json.dumps({"folder": folder_name, "lang": key, "rows": out}, ensure_ascii=False),
        encoding="utf-8")
    print("  %-18s %7d 册  %.0fs%s" % (folder_name, len(out), time.time() - t0,
                                      "  [shard %d/%d]" % shard if shard else ""), flush=True)
    return len(out)


CSS = r"""
:root{--bg:#fbf9f5;--panel:#fff;--ink:#24201b;--ink-soft:#6b6257;--line:#e4ddd1;
  --accent:#8a3b2e;--accent-soft:#f3e9e2;--radius:10px}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Songti SC","Noto Serif SC","Source Han Serif SC","SimSun",Georgia,serif;font-size:16px;line-height:1.75}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1280px;margin:0 auto;padding:0 20px}
.site-header{border-bottom:1px solid var(--line);background:var(--panel)}
.site-header .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:14px;padding-bottom:14px}
.brand{display:flex;align-items:center;gap:10px;color:var(--ink)}
.brand:hover{text-decoration:none}
.brand-mark{width:34px;height:34px;border-radius:6px;background:var(--accent);color:#fff;display:grid;place-items:center;font-size:18px}
.brand-text{display:flex;flex-direction:column;line-height:1.25}
.brand-text strong{font-size:17px;letter-spacing:.04em}
.brand-text em{font-style:normal;font-size:12px;color:var(--ink-soft)}
.site-nav{display:flex;gap:18px;font-size:14px}
.site-nav a{color:var(--ink-soft)}
.site-nav a:hover{color:var(--accent)}
.layout{display:flex;align-items:flex-start;gap:36px;padding:28px 0 40px}
.sidebar{flex:0 0 210px;width:210px;position:sticky;top:18px;max-height:calc(100vh - 36px);overflow:auto}
.tree{font-size:14px}
.tree>a{display:block;padding:5px 10px;border-radius:6px;color:var(--ink-soft);line-height:1.5}
.tree a:hover{background:var(--accent-soft);color:var(--accent);text-decoration:none}
.tree a.on{background:var(--accent);color:#fff}
.tree .cnt{float:right;font-size:12px;opacity:.7}
.tree-group{border-top:1px dashed var(--line);margin-top:10px;padding-top:8px}
.tree-group>summary{cursor:pointer;padding:6px 10px;font-size:13px;color:var(--ink-soft)}
.tree-group>summary::marker{content:""}
.tree-group>summary::before{content:"▾ ";color:var(--accent);font-size:11px}
.tree-group a{display:block;padding:5px 10px;border-radius:6px;color:var(--ink-soft)}
.pane{flex:1 1 auto;min-width:0}
.pane h1{font-size:28px;margin:0 0 12px;letter-spacing:.06em}
.pane h2{font-size:18px;margin:30px 0 8px}
.lead{color:var(--ink-soft);margin:0 0 22px;max-width:760px}
.qr{flex:0 0 auto;width:176px;padding:14px 12px 12px;text-align:center;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);box-shadow:0 4px 14px rgba(138,59,46,.06)}
.qr-title{font-size:14px;letter-spacing:.03em;color:var(--accent);margin:0 0 10px;white-space:nowrap}
.qr img{display:block;width:132px;height:132px;margin:0 auto 8px;border-radius:6px}
.qr-note{font-size:11px;color:var(--ink-soft);margin:0;line-height:1.5}
.hero{display:flex;align-items:flex-start;justify-content:space-between;gap:36px}
.hero-main{flex:1 1 auto;min-width:0}
.stats{display:flex;flex-wrap:wrap;gap:22px;font-size:14px;color:var(--ink-soft);margin:14px 0 0}
.stats strong{color:var(--accent);font-size:20px;margin-right:4px}
.lang-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px;margin:16px 0 0}
.lang-card{border:1px solid var(--line);border-radius:var(--radius);background:var(--panel);padding:12px 14px;display:block}
.lang-card:hover{border-color:var(--accent);text-decoration:none}
.lang-card b{display:block;font-size:16px;color:var(--ink)}
.lang-card span{font-size:12px;color:var(--ink-soft)}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 16px}
.toolbar input{flex:1 1 220px;min-width:0;padding:9px 12px;font-size:14px;font-family:inherit;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--ink)}
.toolbar .hint{font-size:12px;color:var(--ink-soft)}
.list{list-style:none;padding:0;margin:0}
.item{border-bottom:1px solid var(--line);padding:10px 2px}
.item>button{all:unset;display:block;width:100%;cursor:pointer}
.item .t{font-size:15px;line-height:1.6;color:var(--ink);display:block}
.item .t:hover{color:var(--accent)}
.item .m{font-size:12px;color:var(--ink-soft);margin-top:2px;display:block}
.badge{display:inline-block;font-size:11px;color:var(--accent);background:var(--accent-soft);border-radius:999px;padding:1px 8px;margin-right:6px}
.detail{background:var(--accent-soft);border-radius:8px;padding:12px 14px;margin:8px 0 4px;font-size:14px}
.detail dl{display:grid;grid-template-columns:78px 1fr;gap:4px 10px;margin:0}
.detail dt{color:var(--ink-soft)}
.detail dd{margin:0;word-break:break-word}
.detail .desc{margin:10px 0 0;line-height:1.8}
.detail .note{margin:10px 0 0;font-size:13px;color:var(--ink-soft);border-left:3px solid var(--line);padding-left:10px}
.detail .qr{margin:10px 0 0 auto;width:150px;padding:10px 10px 8px}
.detail .qr img{width:110px;height:110px}
.note{margin:16px 0 0;font-size:14px;color:var(--ink-soft);border-left:3px solid var(--line);padding-left:10px}
.more{display:block;width:100%;margin:18px 0 0;padding:10px;font-size:14px;font-family:inherit;border:1px solid var(--line);border-radius:8px;background:var(--panel);cursor:pointer;color:var(--accent)}
.more:hover{background:var(--accent-soft)}.more[hidden],.empty[hidden]{display:none!important}
.empty{color:var(--ink-soft);font-size:14px;padding:20px 0}
.site-footer{border-top:1px solid var(--line);background:var(--panel);padding:22px 0 40px;margin-top:36px}
.site-footer p{font-size:13px;color:var(--ink-soft);margin:0 0 4px}
.site-footer .muted{font-size:12px}
@media(max-width:900px){.layout{flex-direction:column;gap:18px;padding-top:16px}
  .sidebar{position:static;width:100%;flex:none;max-height:none;border:1px solid var(--line);border-radius:var(--radius);background:var(--panel);padding:10px 12px}
  .hero{flex-direction:column}}
"""

QR_HTML = """<aside class="qr"><p class="qr-title">扫码找书（备注：找书）</p><img src="resources/wechat.png" alt="微信二维码" width="132" height="132"><p class="qr-note">微信扫一扫 · 长按识别</p></aside>"""

HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html"><span class="brand-mark">书</span>
    <span class="brand-text"><strong>书库</strong><em>多语种电子书书目索引</em></span></a>
  <nav class="site-nav"><a href="index.html">总览</a><a href="catalog.html">全部书目</a><a href="about.html">关于</a></nav>
</div></header>
"""

FOOT = """<footer class="site-footer"><div class="wrap">
  <p>书库 · 只做书目与索引，不存放书籍文件，不提供下载。</p>
  <p class="muted">共 {count} 册书目 · 生成于 {date}</p>
</div></footer>
</body>
</html>
"""


def sidebar(langs, active):
    rows = ['<a href="index.html"%s>总览</a>' % (' class="on"' if active == "index" else ""),
            '<a href="catalog.html"%s>全部书目 <span class="cnt">%s</span></a>' % (
                ' class="on"' if active == "all" else "", format(sum(l["count"] for l in langs), ","))]
    big = [l for l in langs if l["count"] >= 20]
    small = [l for l in langs if l["count"] < 20]
    for title, items, openflag in (("按语种", big, " open"), ("零星目录", small, "")):
        if not items:
            continue
        rows.append('<details class="tree-group"%s><summary>%s</summary>' % (openflag, title))
        for l in sorted(items, key=lambda x: x["order"]):
            rows.append('<a href="catalog.html?lang=%s"%s>%s <span class="cnt">%s</span></a>' % (
                l["key"], ' class="on"' if active == l["key"] else "", l["label"], format(l["count"], ",")))
        rows.append("</details>")
    rows.append('<a href="about.html"%s>关于本站</a>' % (' class="on"' if active == "about" else ""))
    return '<nav class="tree">\n' + "\n".join(rows) + "\n</nav>"


JS = r"""
(function(){
  var LANGS = __LANGS__, PAGE = 60, rows = [], shown = 0;
  function qs(k){var m=new RegExp("[?&]"+k+"=([^&]+)").exec(location.search);return m?decodeURIComponent(m[1]):null;}
  function esc(s){return (s==null?"":String(s)).replace(/[&<>"]/g,function(c){return ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c];});}
  var listEl=document.getElementById("list"),moreEl=document.getElementById("more"),
      hintEl=document.getElementById("hint"),emptyEl=document.getElementById("empty"),
      ttlEl=document.getElementById("ttl"),qEl=document.getElementById("q");
  function meta(r){
    var b=[]; if(r[1])b.push(esc(r[1])); if(r[3])b.push(esc(r[3])); if(r[2])b.push(esc(r[2])+" 年");
    if(r[5])b.push('<span class="badge">'+esc(r[5])+"</span>"); if(r[4])b.push(esc(r[4]));
    return b.join(" · ");
  }
  function detail(r){
    var pub=[r[2]?esc(r[2])+" 年":"",r[3]?esc(r[3]):""].filter(Boolean).join(" / ")||"—";
    var d="《"+esc(r[0])+"》"+(r[1]?"，"+esc(r[1])+" 著/编":"")+"。"+"收录格式 "+(r[5]||"未知")+(r[4]?"，文件约 "+esc(r[4]):"")+"。书目信息由仓库原始索引整理，正文简介未收录。";
    return '<div class="detail"><dl><dt>书名</dt><dd>'+esc(r[0])+"</dd><dt>作者</dt><dd>"+(r[1]?esc(r[1]):"—")
      +"</dd><dt>出版信息</dt><dd>"+pub+"</dd><dt>格式</dt><dd>"+(r[5]||"未知")+"</dd><dt>大小</dt><dd>"+(r[4]?esc(r[4]):"未标注")
      +'</dd></dl><p class="desc">'+d+'</p><p class="note">本仓库只保存书目信息，没有书籍文件，因此不提供在线阅读与下载。</p>'+__QR__+"</div>";
  }
  function render(){
    var q=(qEl.value||"").trim().toLowerCase();
    var data=q?rows.filter(function(r){return (r[0]||"").toLowerCase().indexOf(q)>=0||(r[1]||"").toLowerCase().indexOf(q)>=0;}):rows;
    var slice=data.slice(0,shown);
    listEl.innerHTML=slice.map(function(r,i){return '<li class="item"><button data-i="'+data.indexOf(r)+'"><span class="t">'+esc(r[0])+'</span><span class="m">'+meta(r)+"</span></button></li>";}).join("");
    moreEl.hidden=data.length<=shown; emptyEl.hidden=data.length!==0;
    hintEl.textContent=(q?"匹配 "+data.length:"共 "+rows.length)+" 册，已显示 "+slice.length;
  }
  listEl.addEventListener("click",function(e){
    var b=e.target.closest("button"); if(!b)return;
    var li=b.parentNode, i=+b.dataset.i, had=li.querySelector(".detail");
    var all=listEl.querySelectorAll(".detail"); for(var k=0;k<all.length;k++)all[k].remove();
    var q=(qEl.value||"").trim().toLowerCase();
    var arr=q?rows.filter(function(r){return (r[0]||"").toLowerCase().indexOf(q)>=0||(r[1]||"").toLowerCase().indexOf(q)>=0;}):rows;
    if(!had) li.insertAdjacentHTML("beforeend", detail(arr[i]));
  });
  moreEl.addEventListener("click",function(){shown+=PAGE;render();});
  qEl.addEventListener("input",function(){shown=PAGE;render();});
  function load(key){
    var m=LANGS.filter(function(l){return l.key===key;})[0];
    ttlEl.textContent=(m?m.label:"书目")+" · 正在载入…"; hintEl.textContent="";
    listEl.innerHTML="";moreEl.hidden=true;emptyEl.hidden=true;
    fetch("data/books-"+key+".json").then(function(r){return r.json();}).then(function(d){
      rows=d; shown=PAGE;
      ttlEl.textContent=(m?m.label:"书目")+" · "+rows.length.toLocaleString()+" 册";
      render();
    }).catch(function(){ttlEl.textContent=m?m.label:key;emptyEl.hidden=false;emptyEl.textContent="数据载入失败。";});
  }
  var lang=qs("lang");
  if(!lang||!LANGS.some(function(l){return l.key===lang;}))
    lang=(LANGS.filter(function(l){return l.count>0;})[0]||{key:"chinese"}).key;
  load(lang);
})();
"""


def merge_and_pages():
    parts = sorted(CACHE.glob("part-*.json"))
    if not parts:
        print("没有缓存")
        return
    records, labels = {}, {}
    for p in parts:
        obj = json.loads(p.read_text(encoding="utf-8"))
        key = obj["lang"]
        records.setdefault(key, []).extend(obj["rows"])
        label, order = LANGS.get(obj["folder"], ("other", "其他", 95))[1:3] if obj["folder"] in LANGS else ("其他", 95)
        labels[key] = (label, order)
    langs = [{"key": k, "label": labels[k][0], "order": labels[k][1], "count": len(v)}
             for k, v in records.items() if v]
    langs.sort(key=lambda x: x["order"])
    total = sum(l["count"] for l in langs)

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    ext_tail = re.compile(r"[.\s]*(fb2|pdf|epub|mobi|azw3?|txt|djvu|chm|rar|zip)\b\.?$", re.I)
    for rows in records.values():
        for r in rows:
            a = (r[1] or "").strip()
            if a:
                r[1] = ext_tail.sub("", a).strip(" .,-_\u3000")
    for l in langs:
        with open(data_dir / ("books-%s.json" % l["key"]), "w", encoding="utf-8") as fh:
            json.dump(records[l["key"]], fh, ensure_ascii=False, separators=(",", ":"))
    (data_dir / "langs.json").write_text(json.dumps(langs, ensure_ascii=False, indent=1), encoding="utf-8")

    (ROOT / "assets" / "css").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "js").mkdir(parents=True, exist_ok=True)
    (ROOT / "resources").mkdir(exist_ok=True)
    (ROOT / "assets" / "css" / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    src = Path(r"C:\Users\KSO\Desktop\blog\blog\resources\wechat.png")
    if src.exists():
        shutil.copyfile(src, ROOT / "resources" / "wechat.png")

    date = time.strftime("%Y-%m-%d")
    top = sorted(langs, key=lambda x: -x["count"])[:8]
    cards = "\n".join('<a class="lang-card" href="catalog.html?lang=%s"><b>%s</b><span>%s 册</span></a>'
                      % (l["key"], l["label"], format(l["count"], ",")) for l in top)

    (ROOT / "index.html").write_text(
        HEAD.format(title="书库 · 书目总览", desc="多语种电子书书目索引")
        + '<div class="wrap"><div class="layout"><aside class="sidebar">' + sidebar(langs, "index") + '</aside>'
        + '<main class="pane"><section class="hero"><div class="hero-main"><h1>书库 · 多语种书目</h1>'
        + '<p class="lead">把仓库里散落在各语种目录下的书目，整理成能浏览、能检索的索引：每一册都能展开看书名、作者、出版信息、格式与大小。这里只做索引，不存书。</p>'
        + '<div class="stats"><span><strong>%s</strong>册书目</span><span><strong>%d</strong>个语种</span><span><strong>%s</strong></span></div></div>'
          % (format(total, ","), len(langs), date) + QR_HTML + "</section>"
        + "<h2>藏书最多的语种</h2><div class=\"lang-grid\">" + cards + "</div>"
        + '<p class="note">仓库里只有书目信息（名称、语言、大小、MD5），没有书籍文件本体；因此本站不提供在线阅读与下载。</p>'
        + "</main></div></div>\n" + FOOT.format(count=format(total, ","), date=date), encoding="utf-8")

    (ROOT / "catalog.html").write_text(
        HEAD.format(title="全部书目 · 书库", desc="按语种浏览全部书目")
        + '<div class="wrap"><div class="layout"><aside class="sidebar">' + sidebar(langs, "all") + '</aside>'
        + '<main class="pane"><h1 id="ttl">全部书目</h1>'
        + '<div class="toolbar"><input id="q" type="search" placeholder="搜索书名 / 作者…"><span class="hint" id="hint"></span></div>'
        + '<ul class="list" id="list"></ul><button class="more" id="more" hidden>加载更多</button>'
        + '<div class="empty" id="empty" hidden>没有匹配的书目。</div>'
        + "</main></div></div>\n" + FOOT.format(count=format(total, ","), date=date)
        + '<script src="assets/js/site.js"></script>', encoding="utf-8")

    (ROOT / "about.html").write_text(
        HEAD.format(title="关于 · 书库", desc="关于本站")
        + '<div class="wrap"><div class="layout"><aside class="sidebar">' + sidebar(langs, "about") + '</aside>'
        + '<main class="pane"><h1>关于本站</h1><p class="lead">这是一座图书馆的卡片柜，不是书库。</p>'
        + '<h2>收录了什么</h2><p>各语种电子书书目共 %s 册；字段有书名、语言、格式、文件大小，作者/出版年/出版社由文件名尽量解析，解析不到的留空。</p>' % format(total, ",")
        + '<h2>没有什么</h2><p>没有书籍文件，也没有任何外部下载地址与解压密码——历史上的那些链接和密码已全部从仓库删除。</p>'
        + '<h2>怎么找书</h2><p>先在「全部书目」里按语种和关键词筛，找到想要的再扫码联系。</p>'
        + QR_HTML + "</main></div></div>\n" + FOOT.format(count=format(total, ","), date=date), encoding="utf-8")

    (ROOT / "404.html").write_text(
        HEAD.format(title="404 · 书库", desc="页面不存在")
        + '<div class="wrap"><div class="layout"><aside class="sidebar">' + sidebar(langs, "") + '</aside>'
        + '<main class="pane"><h1>404</h1><p class="lead">没有这一页。<a href="index.html">回总览</a>，或去<a href="catalog.html">全部书目</a>。</p>'
        + "</main></div></div>\n" + FOOT.format(count=format(total, ","), date=date), encoding="utf-8")

    js = JS.replace("__LANGS__", json.dumps(langs, ensure_ascii=False)).replace("__QR__", json.dumps(QR_HTML, ensure_ascii=False))
    (ROOT / "assets" / "js" / "site.js").write_text(js, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    # 根目录打包清单：去掉下载地址行
    n = 0
    for fp in ROOT.glob("book-*.md"):
        text = fp.read_text(encoding="utf-8", errors="ignore")
        keep = [l for l in text.splitlines()
                if not re.match(r"^\[?下载地址", l.strip()) and "tutu365" not in l and "netlify" not in l]
        new = "\n".join(keep).strip() + "\n"
        if new != text:
            fp.write_text(new, encoding="utf-8")
            n += 1

    (ROOT / "README.md").write_text("""# books · 书库

多语种电子书**书目索引站**（静态站，`.nojekyll` 关闭 Jekyll 构建）。

- 总览 `index.html` / 全部书目 `catalog.html` / 关于 `about.html`
- 书目数据 `data/books-<语种>.json`，页面按语种懒加载
- 重新生成：`python tools/build_site.py --all`

## 说明

- 仓库里只有书目信息（书名、语言、格式、大小、MD5），没有书籍文件本体。
- 历史上所有下载地址与解压密码已全部从仓库删除，站点不做任何外链跳转。
- 因此本站不提供在线阅读与下载；找书请扫码联系。
- 收录 %s 册 / %d 个语种（打包清单清理 %d 个文件）。
""" % (format(total, ","), len(langs), n), encoding="utf-8")

    print("站点生成完成：%s 册 / %d 语种" % (format(total, ","), len(langs)))
    for l in langs:
        print("  %-10s %8s" % (l["label"], format(l["count"], ",")))


def main():
    args = sys.argv[1:]
    shard = None
    if "--shard" in args:
        raw = args[args.index("--shard") + 1]
        a, b = raw.split("/")
        shard = (int(a), int(b))
    if not args or "--all" in args:
        dirs = [d for d in sorted(os.listdir(ROOT)) if (ROOT / d).is_dir()
                and d not in ("tools", "data", "assets", "resources", ".git", ".idea")]
        for d in dirs:
            if any((ROOT / d).glob("*.md")):
                process_dir(d)
        merge_and_pages()
    elif "--merge" in args:
        merge_and_pages()
    elif "--dir" in args:
        process_dir(args[args.index("--dir") + 1], shard)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
