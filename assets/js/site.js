
(function(){
  var LANGS = [{"key": "chinese", "label": "中文", "order": 1, "count": 37317}, {"key": "english", "label": "英文", "order": 2, "count": 16286}, {"key": "russian", "label": "俄文", "order": 3, "count": 234845}, {"key": "japanese", "label": "日文", "order": 4, "count": 75}, {"key": "korean", "label": "韩文", "order": 5, "count": 1}, {"key": "german", "label": "德文", "order": 6, "count": 285}, {"key": "french", "label": "法文", "order": 7, "count": 783}, {"key": "spanish", "label": "西班牙文", "order": 8, "count": 1566}, {"key": "italian", "label": "意大利文", "order": 9, "count": 339}, {"key": "portuguese", "label": "葡萄牙文", "order": 10, "count": 52}, {"key": "polish", "label": "波兰文", "order": 11, "count": 856}, {"key": "romanian", "label": "罗马尼亚文", "order": 12, "count": 83}, {"key": "danish", "label": "丹麦文", "order": 13, "count": 1}, {"key": "arabic", "label": "阿拉伯文", "order": 14, "count": 1}, {"key": "hindi", "label": "印地文", "order": 15, "count": 1}, {"key": "persian", "label": "波斯文", "order": 16, "count": 1}, {"key": "unknown", "label": "未分类", "order": 90, "count": 22}, {"key": "other", "label": "其他", "order": 95, "count": 27}], PAGE = 60, rows = [], shown = 0;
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
      +'</dd></dl><p class="desc">'+d+'</p><p class="note">本仓库只保存书目信息，没有书籍文件，因此不提供在线阅读与下载。</p>'+"<aside class=\"qr\"><p class=\"qr-title\">扫码找书（备注：找书）</p><img src=\"resources/wechat.png\" alt=\"微信二维码\" width=\"132\" height=\"132\"><p class=\"qr-note\">微信扫一扫 · 长按识别</p></aside>"+"</div>";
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
