import base64
import bisect
import gzip
import ipaddress
import json
import os
import re
import secrets
import time
import zlib
import hmac
import hashlib
import html
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler

CODE_RE = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
GET_RE = re.compile(r"^[A-Za-z0-9_-]{3,1400}$")
MAX_URL = 2000
WAIT = 5
MAX_ADS = 20
DUR_DEF = 15
DUR_MIN = 3
DUR_MAX = 120
VID_MAX = 50 * 1024 * 1024
STORE_LIMIT = 1024 * 1024 * 1024
RESERVED = {
    "admin", "api", "links", "l", "index", "assets", "static", "favicon.ico",
    "robots.txt", "manifest.json", "sw.js", "new", "www", "health", "about",
}
RATE_PER_HOUR = 30

INDEX_HTML = r'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b0b0d">
<title>الريان لينك | اختصار الروابط</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Cairo,system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:#0b0b0d;color:#f2f2f4;line-height:1.85;min-height:100vh;
background-image:radial-gradient(circle at 50% -10%,rgba(245,197,66,.18),transparent 55%)}
header{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid #1f1f25}
header b{color:#f5c542;font-size:17px}
header .sp{flex:1}
header a{color:#b9b9c4;text-decoration:none;font-size:13px;border:1px solid #35353e;padding:6px 12px;border-radius:10px}
main{max-width:620px;margin:0 auto;padding:26px 16px 40px}
h1{font-size:27px;line-height:1.4;margin:0 0 6px;color:#fff}
h1 span{color:#f5c542}
.sub{color:#9a9aa5;font-size:15px;margin:0 0 18px}
.card{background:#141418;border:1px solid #2a2a31;border-radius:18px;padding:16px;margin:12px 0;box-shadow:0 6px 24px rgba(0,0,0,.45)}
label{display:block;font-size:13px;color:#b9b9c4;margin:10px 0 4px}
input{display:block;width:100%;font:inherit;font-size:15px;padding:13px;background:#0e0e12;color:#f2f2f4;border:1px solid #35353e;border-radius:12px}
input:focus,select:focus{outline:none;border-color:#f5c542;box-shadow:0 0 0 3px rgba(245,197,66,.15)}
select{display:block;width:100%;font:inherit;font-size:15px;padding:13px;background:#0e0e12;color:#f2f2f4;border:1px solid #35353e;border-radius:12px}
.btn{display:block;width:100%;margin-top:14px;background:linear-gradient(135deg,#f5c542,#d9a520);color:#171410;font:inherit;font-weight:900;font-size:17px;padding:15px;border:0;border-radius:14px;cursor:pointer;box-shadow:0 6px 18px rgba(245,197,66,.22)}
.btn:disabled{opacity:.6;cursor:default}
.btn.g{background:#1d1d23;color:#f5c542;border:1px solid #3a3a44;box-shadow:none;font-weight:700;font-size:14px;padding:11px;margin-top:10px}
.msg{font-size:14px;margin:10px 0 0;min-height:22px}
.err{color:#ff8f8f}.ok{color:#8fe0a5}
.pfx{display:flex;align-items:center;margin-top:4px}
.pfx span{background:#0e0e12;border:1px solid #35353e;border-left:0;border-radius:0 12px 12px 0;padding:13px 10px;font-size:12px;color:#8a8a96;white-space:nowrap;direction:ltr}
.pfx input{border-radius:12px 0 0 12px;direction:ltr;text-align:left}
.res{background:#101418;border:1px solid rgba(245,197,66,.5);display:none}
.res .lbl{font-size:12px;color:#9a9aa5}
.res .lnk{display:block;direction:ltr;text-align:left;font-size:16px;color:#f5c542;word-break:break-all;text-decoration:none;margin:4px 0 10px}
.res .tgt{font-size:12px;color:#8a8a96;word-break:break-all;direction:ltr;text-align:left}
.row{display:flex;gap:8px}
.row .btn{margin-top:0;font-size:14px;padding:12px}
.item{border-top:1px solid #24242b;padding:10px 0;display:flex;gap:10px;align-items:center}
.item:first-child{border-top:0}
.item .body{flex:1;min-width:0}
.item .lnk{display:block;direction:ltr;text-align:left;color:#f5c542;font-size:14px;word-break:break-all;text-decoration:none}
.item .tgt{font-size:12px;color:#8a8a96;word-break:break-all;direction:ltr;text-align:left}
.item button{font:inherit;font-size:12px;padding:6px 12px;border-radius:9px;border:1px solid #3a3a44;background:#1d1d23;color:#cfcfd8;cursor:pointer}
.feats{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:6px}
.feat{background:#101014;border:1px solid #24242b;border-radius:14px;padding:12px;font-size:13px;color:#b9b9c4}
.feat b{display:block;color:#f5c542;font-size:14px;margin-bottom:2px}
footer{text-align:center;color:#6d6d78;font-size:12px;padding:16px}
footer a{color:#8a8a96;text-decoration:none;margin:0 6px}
.hide{display:none}
.spin{display:inline-block;width:14px;height:14px;border:2px solid rgba(0,0,0,.25);border-top-color:#171410;border-radius:50%;animation:sp .7s linear infinite;vertical-align:-2px;margin-inline-end:6px}
@keyframes sp{to{transform:rotate(360deg)}}
</style></head><body>
<header><b>الريان لينك</b><span class="sp"></span><a href="/admin">الإدارة</a></header>
<main>
<h1>اختصر أي لينك في <span>ثانية</span></h1>
<p class="sub">الصق اللينك، هتاخد لينك قصير تقدر تبعته لأي حد. ولما حد يفتحه بيشوف صفحة سريعة وبعدها بيتحول على اللينك الأصلي.</p>

<div class="card">
  <label for="u">اللينك الطويل</label>
  <input id="u" inputmode="url" dir="ltr" style="text-align:left" placeholder="https://example.com/page">
  <label for="n">اسم اللينك (اختياري)</label>
  <div class="pfx"><span>alrayan-links.vercel.app/l/</span><input id="n" dir="ltr" style="text-align:left" placeholder="اسم من اختيارك"></div>
  <button class="btn" id="mk">اعمل اللينك</button>
  <p class="msg" id="m"></p>
</div>

<div class="card res" id="res">
  <div class="lbl">اللينك القصير بتاعك</div>
  <a class="lnk" id="rl" href="#" target="_blank" rel="noopener"></a>
  <div class="tgt" id="rt"></div>
  <div class="row" style="margin-top:12px">
    <button class="btn" id="cp">📋 نسخ</button>
    <button class="btn g" id="op">فتح</button>
  </div>
</div>

<div class="card hide" id="mine">
  <b style="color:#fff">آخر اللينكات اللي عملتها</b>
  <div id="list"></div>
</div>

<div class="feats">
  <div class="feat"><b>سريع</b>صفحة خفيفة بتفتح على أي موبايل.</div>
  <div class="feat"><b>اسم على مزاجك</b>تقدر تختار اسم اللينك بنفسك.</div>
</div>
</main>
<footer><a href="/admin">لوحة الإدارة</a><a href="/">الرئيسية</a></footer>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ORIGIN="https://alrayan-links.vercel.app";
const KEY="rayanlinks_mine";
const short=c=>ORIGIN+"/l/"+c;
function mine(){try{return JSON.parse(localStorage.getItem(KEY)||"[]")}catch(e){return []}}
function saveMine(a){try{localStorage.setItem(KEY,JSON.stringify(a.slice(0,20)))}catch(e){}}
function draw(){
  const a=mine();
  $("mine").classList.toggle("hide",!a.length);
  $("list").innerHTML=a.map(it=>'<div class="item"><div class="body"><a class="lnk" href="'+esc(short(it.c))+'" target="_blank" rel="noopener">'+esc(short(it.c))+'</a>'+
    '<div class="tgt">'+esc(it.u)+'</div></div><button data-c="'+esc(it.c)+'">نسخ</button></div>').join("");
}
async function copyText(t,btn){
  try{await navigator.clipboard.writeText(t);}catch(e){
    const a=document.createElement("textarea");a.value=t;a.style.position="fixed";a.style.opacity="0";document.body.appendChild(a);a.select();
    try{document.execCommand("copy");}catch(_){}document.body.removeChild(a);
  }
  if(btn){const o=btn.textContent;btn.textContent="✅ اتنسخ";setTimeout(()=>{btn.textContent=o},1500);}
}
async function make(){
  const u=$("u").value.trim();
  if(!u){$("m").className="msg err";$("m").textContent="اكتب اللينك الأول";return;}
  $("mk").disabled=true;$("mk").innerHTML='<i class="spin"></i> بعمل اللينك…';$("m").textContent="";
  let d={};
  try{
    const r=await fetch("/api/links",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"create",url:u,name:$("n").value.trim()})});
    d=await r.json();
  }catch(e){d={error:"مش عارف أوصل للسيرفر، جرب تاني"};}
  $("mk").disabled=false;$("mk").textContent="اعمل اللينك";
  if(d.error){$("m").className="msg err";$("m").textContent="❌ "+d.error;return;}
  const s=short(d.code);
  $("res").style.display="block";
  $("rl").textContent=s;$("rl").href=s;$("rt").textContent="بيتحول إلى: "+d.u;
  $("m").className="msg ok";$("m").textContent="✅ اللينك جاهز";
  const a=mine();a.unshift({c:d.code,u:d.u,t:Date.now()});saveMine(a);draw();
  $("u").value="";$("n").value="";
  $("res").scrollIntoView({behavior:"smooth",block:"center"});
}
$("mk").onclick=make;
$("u").onkeydown=e=>{if(e.key==="Enter")make();};
$("cp").onclick=()=>copyText($("rl").textContent,$("cp"));
$("op").onclick=()=>window.open($("rl").href,"_blank");
$("list").onclick=e=>{const b=e.target.closest("button");if(b&&b.dataset.c)copyText(short(b.dataset.c),b);};
draw();
</script></body></html>
'''

ADMIN_HTML = r'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b0b0d"><meta name="robots" content="noindex">
<title>الإدارة | الريان لينك</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Cairo,system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:#0b0b0d;color:#f2f2f4;line-height:1.85;min-height:100vh;
background-image:radial-gradient(circle at 50% -10%,rgba(245,197,66,.14),transparent 55%)}
header{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid #1f1f25}
header b{color:#f5c542;font-size:17px}
header .sp{flex:1}
header a{color:#b9b9c4;text-decoration:none;font-size:13px;border:1px solid #35353e;padding:6px 12px;border-radius:10px}
main{max-width:640px;margin:0 auto;padding:22px 16px 40px}
h1{font-size:23px;margin:6px 0 10px;color:#fff}
h2{font-size:16px;margin:0 0 4px;color:#f5c542}
.card{background:#141418;border:1px solid #2a2a31;border-radius:18px;padding:16px;margin:12px 0;box-shadow:0 6px 24px rgba(0,0,0,.45)}
label{display:block;font-size:13px;color:#b9b9c4;margin:10px 0 4px}
input,textarea,select{display:block;width:100%;font:inherit;font-size:15px;padding:12px;background:#0e0e12;color:#f2f2f4;border:1px solid #35353e;border-radius:12px}
textarea{min-height:74px;resize:vertical}
input:focus,textarea:focus,select:focus{outline:none;border-color:#f5c542;box-shadow:0 0 0 3px rgba(245,197,66,.15)}
.btn{display:block;width:100%;margin-top:14px;background:linear-gradient(135deg,#f5c542,#d9a520);color:#171410;font:inherit;font-weight:900;font-size:16px;padding:14px;border:0;border-radius:14px;cursor:pointer}
.btn:disabled{opacity:.6;cursor:default}
.btn.g{background:#1d1d23;color:#f5c542;border:1px solid #3a3a44;font-weight:700;font-size:14px;padding:11px}
.msg{font-size:14px;margin:10px 0 0;min-height:22px}
.err{color:#ff8f8f}.ok{color:#8fe0a5}
.badge{display:inline-block;font-size:12px;padding:2px 10px;border-radius:999px;margin-bottom:6px}
.badge.on{background:rgba(34,197,94,.12);border:1px solid rgba(34,197,94,.45);color:#8fe0a5}
.badge.off{background:rgba(245,197,66,.12);border:1px solid rgba(245,197,66,.45);color:#f5c542}
.preview{border:1px dashed #3a3a44;border-radius:14px;padding:12px;margin-top:10px;text-align:center}
.preview img{max-width:100%;max-height:140px;border-radius:10px;display:block;margin:0 auto 8px}
.preview b{display:block;color:#fff}
.preview p{margin:2px 0;color:#bdbdc6;font-size:13px}
.adrow{display:flex;gap:10px;align-items:flex-start;border-top:1px solid #24242b;padding:12px 0}
.adrow:first-child{border-top:0;padding-top:0}
.adrow img{width:64px;height:64px;object-fit:cover;border-radius:10px;background:#1d1d23;flex:0 0 auto}
.adrow .body{flex:1;min-width:0}
.adrow .t{font-weight:700;color:#fff;font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.adrow .x{font-size:12px;color:#9a9aa5;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.adrow .ops{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.adrow .ops button{font:inherit;font-size:12px;padding:5px 10px;border-radius:9px;border:1px solid #3a3a44;background:#1d1d23;color:#cfcfd8;cursor:pointer}
.adrow .ops button.del{color:#ff9b9b;border-color:#5a2b2b}
.adrow .ops button.on{color:#8fe0a5;border-color:#2b5a3a}
.item{border-top:1px solid #24242b;padding:10px 0}
.item:first-child{border-top:0}
.item .lnk{display:block;direction:ltr;text-align:left;color:#f5c542;font-size:13px;word-break:break-all;text-decoration:none}
.item .tgt{font-size:11px;color:#8a8a96;word-break:break-all;direction:ltr;text-align:left}
.item .row2{display:flex;gap:8px;align-items:center;margin-top:6px;flex-wrap:wrap}
.item .n{background:rgba(245,197,66,.12);border:1px solid rgba(245,197,66,.4);color:#f5c542;border-radius:999px;padding:1px 9px;font-size:11px}
.item select{width:auto;font-size:12px;padding:5px 8px;border-radius:9px}
.item button.del{font:inherit;font-size:12px;padding:6px 10px;border-radius:9px;border:1px solid #5a2b2b;background:#1d1d23;color:#ff9b9b;cursor:pointer}
.hint{font-size:13px;color:#b9b9c4;background:#16130a;border:1px solid #4a3d12;border-radius:14px;padding:12px 14px;margin:12px 0}
.hide{display:none}
.spin{display:inline-block;width:14px;height:14px;border:2px solid rgba(0,0,0,.25);border-top-color:#171410;border-radius:50%;animation:sp .7s linear infinite;vertical-align:-2px;margin-inline-end:6px}
@keyframes sp{to{transform:rotate(360deg)}}
</style></head><body>
<header><b>الريان لينك</b><span class="sp"></span><a href="/">الرئيسية</a></header>
<main>
<div class="card" id="login">
  <h1>لوحة الإدارة</h1>
  <label for="pw">كلمة السر</label>
  <input id="pw" type="password" autocomplete="current-password" placeholder="كلمة سر الإدارة">
  <button class="btn" id="go">دخول</button>
  <p class="msg err" id="le"></p>
</div>

<div id="app" class="hide">
  <h1>لوحة الإدارة</h1>
  <div id="storage" class="badge on">التخزين شغال</div>

  <div class="card">
    <h2>📣 الإعلانات</h2>
    <p class="msg" style="color:#9a9aa5;margin:0 0 6px">الترتيب من فوق لتحت هو ترتيب الظهور. أي تغيير هنا بيسري على كل اللينكات على طول.</p>
    <div id="ads"><p class="msg" style="color:#9a9aa5">جاري التحميل…</p></div>
    <button class="btn g" id="newad" style="margin-top:12px">➕ إعلان جديد</button>
    <div id="editor" class="hide" style="margin-top:12px;border-top:1px solid #24242b;padding-top:10px">
      <input type="hidden" id="a_id">
      <label for="a_t">العنوان</label>
      <input id="a_t" maxlength="80" placeholder="مثال: الريان AI">
      <label for="a_x">النص</label>
      <textarea id="a_x" maxlength="300" placeholder="سطر أو سطرين عن الإعلان"></textarea>
      <label for="a_i">رابط الصورة (https) أو ارفع صورة من الموبايل</label>
      <input id="a_i" dir="ltr" style="text-align:left" placeholder="https://...">
      <label for="a_l">لينك الإعلان</label>
      <input id="a_l" dir="ltr" style="text-align:left" placeholder="https://...">
      <label for="a_dur">مدة الإعلان بالثواني (فاضي = المدة الافتراضية)</label>
      <input id="a_dur" type="number" inputmode="numeric" min="3" max="120" step="1" placeholder="15">
      <label for="a_p">رقم تليفون (اختياري)</label>
      <input id="a_p" dir="ltr" style="text-align:left" placeholder="01xxxxxxxxx">
      <label style="display:flex;align-items:center;gap:8px;margin-top:12px"><input type="checkbox" id="a_on" checked style="width:20px;height:20px"> الإعلان شغال</label>
      <label for="a_f">صورة الإعلان من الموبايل (كاميرا أو معرض)</label>
      <input id="a_f" type="file" accept="image/*">
      <label for="a_v">فيديو الإعلان من الموبايل (اختياري، أقصى ٥٠ ميجا)</label>
      <input id="a_v" type="file" accept="video/mp4,video/webm,video/*">
      <p class="msg" id="a_vm" style="color:#9a9aa5;margin:6px 0 0">لو رفعت فيديو، هيشتغل تلقائي من غير صوت في الصفحة البينية، والزرار هيفضل مقفول لحد ما المدة تخلص.</p>
      <label for="a_yt">أو لينك فيديو يوتيوب «غير مدرج»</label>
      <input id="a_yt" dir="ltr" style="text-align:left" placeholder="https://youtu.be/xxxxxxxxxxx">
      <p class="msg" style="color:#9a9aa5;margin:6px 0 0">اليوتيوب مش بياخد مساحة تخزين خالص. لو الفيديو أطول من ٣٠ ثانية، ارفعه غير مدرج وحط اللينك هنا.</p>
      <p class="msg" id="a_fm" style="color:#9a9aa5;margin:6px 0 0">الصورة بتتصغّر تلقائي قبل الرفع.</p>
      <div class="preview" id="prev"></div>
      <button class="btn" id="a_save">💾 حفظ الإعلان</button>
      <button class="btn g" id="a_cancel">إلغاء</button>
      <p class="msg" id="a_m"></p>
    </div>
  </div>

  <div class="card">
    <h2>⚙️ الإعدادات</h2>
    <label for="c_n">عدد الإعلانات الافتراضي في كل لينك (0 = من غير إعلانات)</label>
    <input id="c_n" type="number" inputmode="numeric" min="0" max="20" step="1" value="1">
    <label for="c_d">مدة الإعلان الافتراضية بالثواني</label>
    <input id="c_d" type="number" inputmode="numeric" min="3" max="120" step="1" value="15">
    <button class="btn g" id="c_save" style="margin-top:10px">حفظ الإعداد</button>
    <p class="msg" id="c_m"></p>
    <p class="msg" style="color:#9a9aa5;margin-top:8px">تقدر تغيّر العدد لكل لينك لوحده من قائمة الروابط تحت.</p>
  </div>

  <div class="card">
    <h2>💾 مساحة التخزين</h2>
    <div class="bar" style="height:10px;background:#22222a;border-radius:99px;overflow:hidden;margin:10px 0 8px"><i id="st_bar" style="display:block;height:100%;width:0;background:linear-gradient(90deg,#f5c542,#ffdf7a);transition:width .3s"></i></div>
    <p class="msg" id="st_txt" style="color:#b9b9c4;margin:0">جاري الحساب…</p>
    <button class="btn g" id="st_ref" style="margin-top:10px">تحديث</button>
  </div>

  <div class="card">
    <h2>🌐 الشبكات والزيارات</h2>
    <p class="msg" style="color:#9a9aa5;margin:0 0 6px">أي زائر داخل بـVPN أو بروكسي أو داتاسنتر بيتحجب. اللي في القائمة دي مسموح له بالدخول.</p>
    <div id="net_list"><p class="msg" style="color:#9a9aa5">جاري التحميل…</p></div>
    <label for="n_ip">أضف IP للسماح</label>
    <input id="n_ip" dir="ltr" style="text-align:left" placeholder="1.2.3.4">
    <button class="btn g" id="n_add" style="margin-top:8px">سماح للـIP</button>
    <p class="msg" id="n_m"></p>
  </div>

  <div class="card">
    <h2>💸 السحب والأرباح</h2>
    <label for="mn_cpm">سعر الألف زيارة (جنيه)</label>
    <input id="mn_cpm" type="number" inputmode="numeric" min="1" step="1" value="15">
    <label for="mn_min">أقل مبلغ سحب (جنيه)</label>
    <input id="mn_min" type="number" inputmode="numeric" min="1" step="1" value="50">
    <button class="btn g" id="mn_save" style="margin-top:10px">حفظ الأرقام</button>
    <p class="msg" id="mn_m"></p>
    <div id="wd_list" style="margin-top:6px"><p class="msg" style="color:#9a9aa5">جاري التحميل…</p></div>
  </div>

  <div class="card">
    <h2>🛡️ حجب الـVPN</h2>
    <p class="msg" style="color:#9a9aa5;margin:0 0 6px">القائمة محفوظة جوه المشروع، والمطابقة بتحصل على السيرفر من غير أي خدمة برة. حدّثها كل فترة.</p>
    <p class="msg" id="vp_txt" style="color:#b9b9c4;margin:0">جاري التحميل…</p>
    <button class="btn g" id="vp_up" style="margin-top:10px">تحديث قائمة الحجب</button>
    <p class="msg" id="vp_m"></p>
  </div>

  <div class="card">
    <h2>🛠️ أدوات</h2>
    <p class="msg" style="color:#9a9aa5;margin:0 0 6px">لو الإعلانات أو الإعدادات اختفت فجأة، اضغط إصلاح وهيرجع آخر نسخة سليمة.</p>
    <button class="btn g" id="fx_rep">إصلاح الإعدادات</button>
    <button class="btn g" id="fx_seed" style="margin-top:8px">استرجاع الإعلانات الستة</button>
    <button class="btn g" id="fx_med" style="margin-top:8px">ملفات الإعلانات</button>
    <div style="margin-top:14px;border-top:1px solid #24242b;padding-top:10px">
      <label for="pd_ph">مسح ناشر (رقم الموبايل)</label>
      <input id="pd_ph" inputmode="numeric" autocomplete="off" placeholder="01xxxxxxxxx">
      <button class="btn g" id="pd_go" style="margin-top:8px">امسح الحساب ولينكاته وطلبات سحبه</button>
      <p class="msg" id="pd_m" style="white-space:pre-line"></p>
    </div>
    <p class="msg" id="fx_m" style="white-space:pre-line;direction:ltr;text-align:left"></p>
  </div>

  <div class="card">
    <h2>🔑 كلمة السر</h2>
    <label for="p_old">كلمة السر الحالية</label>
    <input id="p_old" type="password" autocomplete="current-password" placeholder="كلمة السر الحالية">
    <label for="p_new">كلمة السر الجديدة</label>
    <input id="p_new" type="password" autocomplete="new-password" placeholder="6 حروف على الأقل">
    <button class="btn g" id="p_save" style="margin-top:10px">حفظ كلمة السر</button>
    <p class="msg" id="p_m"></p>
  </div>

  <div class="card">
    <h2>🔗 الروابط</h2>
    <div id="total" class="msg" style="color:#f5c542;margin:0 0 6px"></div>
    <div id="list"><p class="msg" style="color:#9a9aa5">جاري التحميل…</p></div>
  </div>
</div>
</main>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ORIGIN="https://alrayan-links.vercel.app";
let PW="", ADIMG="", ADVID="", ADS=[], CFG={per_link:1};
const short=c=>ORIGIN+"/l/"+c;
function wtime(w){
  if(!w||!w.t) return (w&&w.when)||"";
  const d=new Date(w.t*1000),p=n=>String(n).padStart(2,"0");
  return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())+" "+p(d.getHours())+":"+p(d.getMinutes());
}
async function api(action,extra){
  const body=Object.assign({action:action,password:PW},extra||{});
  const r=await fetch("/api/links",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  return await r.json();
}
function prev(){
  const img=ADIMG||$("a_i").value.trim();
  let h="";
  if(ADVID)h+='<video src="'+esc(ADVID)+'" muted playsinline autoplay loop style="width:100%;border-radius:12px;margin-bottom:10px;background:#000"></video>';
  else if(img)h+='<img src="'+esc(img)+'" alt="">';
  if($("a_t").value.trim())h+="<b>"+esc($("a_t").value.trim())+"</b>";
  if($("a_x").value.trim())h+="<p>"+esc($("a_x").value.trim())+"</p>";
  $("prev").innerHTML=h||'<p style="color:#8a8a96;margin:0">معاينة الإعلان</p>';
}
["a_t","a_x","a_i"].forEach(id=>$(id).addEventListener("input",prev));
function openEditor(a){
  a=a||{};
  $("a_id").value=a.id||"";
  $("a_t").value=a.title||"";$("a_x").value=a.text||"";
  $("a_i").value=(a.img&&a.img.startsWith("http"))?a.img:"";
  ADIMG=(a.img&&(a.img.startsWith("data:")||a.img.startsWith("/i/")))?a.img:"";
  ADVID=a.video||""; $("a_v").value="";
  $("a_vm").className="msg";$("a_vm").textContent=a.video?("✅ فيه فيديو محفوظ"):"لو رفعت فيديو، هيظهر مكان الصورة في الصفحة البينية وبيشتغل تلقائي من غير صوت، ومعه زرار تخطي.";
  $("a_l").value=a.link||"";$("a_p").value=a.phone||"";
  $("a_dur").value=(a.dur?a.dur:"");
  $("a_yt").value=a.yt?("https://youtu.be/"+a.yt):"";
  $("a_on").checked=a.on!==false;
  $("a_m").textContent="";
  $("editor").classList.remove("hide");prev();
  $("editor").scrollIntoView({behavior:"smooth",block:"start"});
}
function drawAds(){
  if(!ADS.length){$("ads").innerHTML='<p class="msg" style="color:#9a9aa5">مفيش إعلانات لسه. اضغط «إعلان جديد».</p>';return;}
  $("ads").innerHTML=ADS.map((a,i)=>'<div class="adrow">'+
    (a.img?'<img src="'+esc(a.img)+'" alt="">':'<img alt="">')+
    '<div class="body"><div class="t">'+esc(a.title||"(بدون عنوان)")+'</div>'+
    '<div class="x">'+esc(a.text||"")+'</div>'+
    '<div class="ops">'+
      '<button data-e="'+esc(a.id)+'">✏️ تعديل</button>'+
      '<button data-t="'+esc(a.id)+'" class="'+(a.on?"on":"")+'">'+(a.on?"⏸️ إيقاف":"▶️ تشغيل")+'</button>'+
      '<button data-u="'+esc(a.id)+'" '+(i===0?"disabled":"")+'>⬆️</button>'+
      '<button data-dn="'+esc(a.id)+'" '+(i===ADS.length-1?"disabled":"")+'>⬇️</button>'+
      '<button class="del" data-d="'+esc(a.id)+'">🗑️ حذف</button>'+
    '</div></div></div>').join("");
}
async function loadAds(){
  const d=await api("get_ad");
  if(d.error){$("ads").innerHTML='<p class="msg err">❌ '+esc(d.error)+'</p>';return;}
  ADS=d.ads||[];CFG=d.cfg||{per_link:1};
  $("c_n").value=String(CFG.per_link==null?1:CFG.per_link);
  $("c_d").value=String(CFG.dur==null?15:CFG.dur);
  drawAds();
}
$("ads").onclick=async e=>{
  const b=e.target.closest("button");if(!b)return;
  if(b.dataset.e)return openEditor(ADS.find(x=>x.id===b.dataset.e));
  if(b.dataset.t){const a=ADS.find(x=>x.id===b.dataset.t);await api("save_ad",{ad:Object.assign({},a,{on:!a.on})});return loadAds();}
  if(b.dataset.u||b.dataset.dn){await api("move_ad",{id:b.dataset.u||b.dataset.dn,dir:b.dataset.u?"up":"down"});return loadAds();}
  if(b.dataset.d){if(!confirm("تحذف الإعلان ده؟"))return;await api("del_ad",{id:b.dataset.d});return loadAds();}
};
$("newad").onclick=()=>openEditor(null);
$("a_cancel").onclick=()=>{$("editor").classList.add("hide");$("a_m").textContent="";};
$("a_save").onclick=async()=>{
  $("a_save").disabled=true;$("a_save").innerHTML='<i class="spin"></i> بحفظ…';$("a_m").textContent="";
  const ytv=$("a_yt").value.trim();
  const durv=$("a_dur").value.trim();
  const d=await api("save_ad",{ad:{id:$("a_id").value,title:$("a_t").value,text:$("a_x").value,img:ADIMG||$("a_i").value.trim(),video:ytv?"":ADVID,yt:ytv,dur:durv?parseInt(durv,10):0,link:$("a_l").value.trim(),phone:$("a_p").value.trim(),on:$("a_on").checked}});
  $("a_save").disabled=false;$("a_save").textContent="💾 حفظ الإعلان";
  if(d.error){$("a_m").className="msg err";$("a_m").textContent="❌ "+d.error;return;}
  $("a_m").className="msg ok";$("a_m").textContent="✅ الإعلان اتحفظ";
  $("editor").classList.add("hide");loadAds();
};
$("c_save").onclick=async()=>{
  const d=await api("set_cfg",{per_link:parseInt($("c_n").value||"0",10),dur:parseInt($("c_d").value||"15",10)});
  if(d.error){$("c_m").className="msg err";$("c_m").textContent="❌ "+d.error;}
  else{$("c_m").className="msg ok";$("c_m").textContent="✅ الإعداد اتحفظ";}
};
$("fx_rep").onclick=async()=>{
  $("fx_m").className="msg";$("fx_m").textContent="بصلّح…";
  const d=await api("repair");
  if(d.error){$("fx_m").className="msg err";$("fx_m").textContent="❌ "+d.error;return;}
  $("fx_m").className="msg ok";
  $("fx_m").textContent=d.restored?"✅ رجّعت نسخة فيها بيانات ("+d.score+")":"مفيش نسخة أحسن من الحالي";
  loadAds();
};
$("fx_seed").onclick=async()=>{
  $("fx_m").className="msg";$("fx_m").textContent="برجّع الإعلانات…";
  const d=await api("seed_ads");
  if(d.error){$("fx_m").className="msg err";$("fx_m").textContent="❌ "+d.error;return;}
  $("fx_m").className="msg ok";$("fx_m").textContent="✅ رجعت الإعلانات ("+d.count+")";
  loadAds();
};
$("pd_go").onclick=async()=>{
  const ph=($("pd_ph").value||"").trim();
  if(!ph){$("pd_m").className="msg err";$("pd_m").textContent="اكتب رقم الموبايل";return;}
  if(!confirm("متأكد إنك عايز تمسح حساب الناشر "+ph+" وكل لينكاته وطلبات سحبه؟"))return;
  $("pd_m").className="msg";$("pd_m").textContent="بمسح…";
  const d=await api("pub_del",{phone:ph});
  if(d.error){$("pd_m").className="msg err";$("pd_m").textContent="❌ "+d.error;return;}
  $("pd_m").className="msg ok";
  $("pd_m").textContent="✅ اتمسح: "+(d.name||"")+" · "+d.links+" لينك · "+d.wds+" طلب سحب";
  $("pd_ph").value="";
  loadMoney();
};
$("fx_med").onclick=async()=>{
  const d=await api("media");
  if(d.error){$("fx_m").className="msg err";$("fx_m").textContent="❌ "+d.error;return;}
  const F=d.files||[];
  $("fx_m").className="msg";
  if(!F.length){$("fx_m").textContent="مفيش ملفات";return;}
  $("fx_m").innerHTML=F.map(f=>'<div style="display:flex;gap:8px;align-items:center;border-top:1px solid #24242b;padding:5px 0"><span style="flex:1;font-size:12px;word-break:break-all">'+esc(f.n)+' · '+Math.round(f.s/1024)+'KB</span><button data-m="'+esc(f.n)+'" style="font:inherit;font-size:12px;padding:4px 9px;border-radius:9px;border:1px solid #5a2b2b;background:#1d1d23;color:#ff9b9b;cursor:pointer">مسح</button></div>').join("");
};
$("fx_m").onclick=async e=>{
  const b=e.target.closest("button[data-m]");if(!b)return;
  if(!confirm("تمسح الملف ده؟"))return;
  const d=await api("del_media",{n:b.dataset.m});
  if(d.error){alert(d.error);return;}
  $("fx_med").onclick();
};

async function loadNet(){
  let d={};try{d=await api("net");}catch(e){d={error:"مش عارف أجيب القائمة"};}
  if(d.error){$("net_list").innerHTML='<p class="msg err">❌ '+esc(d.error)+'</p>';return;}
  const row=(x,k)=>'<div style="display:flex;align-items:center;gap:8px;border-top:1px solid #24242b;padding:6px 0"><span style="direction:ltr;flex:1;font-size:13px;word-break:break-all">'+esc(x)+'</span><button data-kind="'+k+'" data-v="'+esc(x)+'" style="font:inherit;font-size:12px;padding:5px 10px;border-radius:9px;border:1px solid #5a2b2b;background:#1d1d23;color:#ff9b9b;cursor:pointer">شيل</button></div>';
  let h='<div style="font-size:13px;color:#f5c542;margin:6px 0 2px">مسموح بالدخول</div>';
  h+=((d.ips||[]).map(x=>row(x,"ip")).join("")||'<p class="msg" style="color:#9a9aa5;margin:0">مفيش</p>');
  h+='<p class="msg" style="color:#9a9aa5;margin:8px 0 0">السماح بالـIP بس (الـASN مش مستخدم).</p>';
  h+='<div style="font-size:13px;color:#f5c542;margin:10px 0 2px">IPs الإدارة (زياراتهم مش بتتحسب)</div>';
  h+=((d.owner||[]).map(x=>row(x,"owner")).join("")||'<p class="msg" style="color:#9a9aa5;margin:0">مفيش</p>');
  $("net_list").innerHTML=h;
}
$("net_list").onclick=async e=>{
  const b=e.target.closest("button");if(!b)return;
  const k=b.dataset.kind,v=b.dataset.v;
  let d={};
  if(k==="owner")d=await api("owner_del",{ip:v});
  else if(k==="as")d=await api("net_del",{as:v});
  else d=await api("net_del",{ip:v});
  if(d.error)alert(d.error);else loadNet();
};
$("n_add").onclick=async()=>{
  const v=$("n_ip").value.trim();
  if(!v){$("n_m").className="msg err";$("n_m").textContent="اكتب IP";return;}
  const d=await api("net_add",{ip:v});
  if(d.error){$("n_m").className="msg err";$("n_m").textContent="❌ "+d.error;return;}
  $("n_m").className="msg ok";$("n_m").textContent="✅ اتضاف";$("n_ip").value="";loadNet();
};

async function loadMoney(){
  let d={};try{d=await api("wd_list");}catch(e){d={error:"مش عارف أجيب الطلبات"};}
  if(d.error){$("wd_list").innerHTML='<p class="msg err">❌ '+esc(d.error)+'</p>';return;}
  $("mn_cpm").value=d.cpm;$("mn_min").value=d.minwd;
  const I=d.items||[];
  if(!I.length){$("wd_list").innerHTML='<p class="msg" style="color:#9a9aa5">مفيش طلبات سحب.</p>';return;}
  $("wd_list").innerHTML='<div style="font-size:13px;color:#f5c542;margin:8px 0 2px">طلبات السحب</div>'+I.map(w=>{
    const st=w.status==="paid"?'<span class="badge" style="color:#8fe0a5;border-color:rgba(143,224,165,.5)">اتحول</span>':(w.status==="rejected"?'<span class="badge" style="color:#ff8f8f">مرفوض</span>':'<span class="badge" style="color:#f5c542">قيد المراجعة</span>');
    const btns=w.status==="pending"?('<button data-wd="'+esc(w.id)+'" data-a="pay" style="font:inherit;font-size:12px;padding:5px 10px;border-radius:9px;border:1px solid #2f5a35;background:#1d1d23;color:#8fe0a5;cursor:pointer">تم التحويل</button> <button data-wd="'+esc(w.id)+'" data-a="reject" style="font:inherit;font-size:12px;padding:5px 10px;border-radius:9px;border:1px solid #5a2b2b;background:#1d1d23;color:#ff9b9b;cursor:pointer">رفض</button>'):'';
    return '<div style="border-top:1px solid #24242b;padding:8px 0"><div style="font-size:14px"><b style="color:#f5c542">'+esc(w.amount)+' جنيه</b> · '+esc(w.accname||"")+'</div><div style="font-size:12px;color:#b9b9c4;direction:ltr;text-align:left">'+esc(w.phone||"")+'</div><div style="font-size:11px;color:#8a8a96">'+esc(w.name||"")+' · '+esc(wtime(w))+'</div><div style="margin-top:6px;display:flex;gap:8px;align-items:center">'+st+btns+'</div></div>';
  }).join("");
}
$("wd_list").onclick=async e=>{
  const b=e.target.closest("button[data-wd]");if(!b)return;
  const a=b.dataset.a==="pay"?"wd_pay":"wd_reject";
  if(a==="wd_pay"&&!confirm("أكد إنك حوّلت المبلغ على فودافون كاش؟"))return;
  if(a==="wd_reject"&&!confirm("ترفض الطلب ده؟"))return;
  const d=await api(a,{id:b.dataset.wd});
  if(d.error){alert(d.error);return;}
  loadMoney();
};
$("mn_save").onclick=async()=>{
  const cpm=$("mn_cpm").value.trim(),minwd=$("mn_min").value.trim();
  const d=await api("set_money",{cpm:cpm,minwd:minwd});
  if(d.error){$("mn_m").className="msg err";$("mn_m").textContent="❌ "+d.error;return;}
  $("mn_m").className="msg ok";$("mn_m").textContent="✅ اتحفظ: "+d.cpm+" جنيه للألف · أقل سحب "+d.minwd;
};

async function loadVpn(){
  let d={};try{d=await api("vpn_status");}catch(e){d={error:"مش عارف أجيب الحالة"};}
  if(d.error){$("vp_txt").className="msg err";$("vp_txt").textContent="❌ "+d.error;return;}
  if(d.refreshed){$("vp_m").className="msg ok";$("vp_m").textContent="✅ القائمة اتحدثت لوحدها (تحديث أسبوعي)";}
  if(d.ready){
    const age=d.age_min>=0?(d.age_min<60?("من "+d.age_min+" دقيقة"):("من "+Math.round(d.age_min/60)+" ساعة")):"";
    $("vp_txt").className="msg";
    $("vp_txt").textContent="شغالة · "+d.ranges+" نطاق محجوب "+(age?("· اتحدثت "+age):"");
  }else{
    $("vp_txt").className="msg err";
    $("vp_txt").textContent="❌ القائمة مش موجودة، والحجب متوقف دلوقتي (الزيارات بتتسجل unverified). اضغط تحديث.";
  }
}
$("vp_up").onclick=async()=>{
  $("vp_up").disabled=true;$("vp_m").className="msg";$("vp_m").textContent="بننزّل القائمة…";
  let d={};try{d=await api("vpn_update");}catch(e){d={error:"مش عارف أوصل للسيرفر"};}
  $("vp_up").disabled=false;
  if(d.error){$("vp_m").className="msg err";$("vp_m").textContent="❌ "+d.error;loadVpn();return;}
  $("vp_m").className="msg ok";$("vp_m").textContent="✅ اتحدثت: "+d.ranges+" نطاق من "+d.cidrs+" شبكة";
  loadVpn();
};

async function loadStorage(force){
  $("st_txt").textContent="جاري الحساب…";
  let d={};try{d=await api("storage",force?{force:true}:{});}catch(e){d={error:"مش عارف أجيب المساحة"};}
  if(d.error){$("st_txt").className="msg err";$("st_txt").textContent="❌ "+d.error;return;}
  const mb=d.used/1048576, lim=d.limit/1048576, pct=d.pct||0;
  $("st_bar").style.width=Math.min(100,pct)+"%";
  $("st_bar").style.background=pct>85?"linear-gradient(90deg,#ff8f8f,#ff5f5f)":"linear-gradient(90deg,#f5c542,#ffdf7a)";
  let t="مستخدم "+mb.toFixed(1)+" ميجا من "+lim.toFixed(0)+" ميجا ("+pct+"%) · "+(d.count||0)+" ملف";
  $("st_txt").className=pct>85?"msg err":"msg";
  if(pct>85){t+="\nالمساحة قربت تخلص. امسح فيديوهات مش مستخدمة أو استخدم يوتيوب.";}
  else if(pct>70){t+="\nخد بالك، المساحة بتقرب من الحد.";}
  $("st_txt").textContent=t;
}
$("st_ref").onclick=()=>loadStorage(true);

async function login(){
  if(!$("pw").value){$("le").textContent="اكتب كلمة السر";return;}
  PW=$("pw").value;
  $("go").disabled=true;$("go").innerHTML='<i class="spin"></i> بنتحقق…';$("le").textContent="";
  let d={};try{d=await api("login");}catch(e){d={error:"مش عارف أوصل للسيرفر"};}
  $("go").disabled=false;$("go").textContent="دخول";
  if(d.error){PW="";$("le").textContent="❌ "+d.error;return;}
  $("login").classList.add("hide");$("app").classList.remove("hide");
  if(d.storage===false){$("storage").className="badge off";$("storage").textContent="التخزين لسه مش متظبط";}
  loadAds();load();loadStorage(false);loadNet();loadVpn();loadMoney();
}
function compress(file){
  return new Promise((res,rej)=>{
    const img=new Image(); const fr=new FileReader();
    fr.onload=()=>{img.onload=()=>{
      const max=1400; let w=img.width,h=img.height;
      if(w>h&&w>max){h=Math.round(h*max/w);w=max;}
      else if(h>=w&&h>max){w=Math.round(w*max/h);h=max;}
      const c=document.createElement("canvas");c.width=w;c.height=h;
      c.getContext("2d").drawImage(img,0,0,w,h);
      try{res(c.toDataURL("image/jpeg",0.82));}catch(e){rej(e);}
    };img.onerror=rej;img.src=fr.result;};
    fr.onerror=rej;fr.readAsDataURL(file);
  });
}
$("a_f").onchange=async e=>{
  const f=e.target.files&&e.target.files[0]; if(!f) return;
  $("a_fm").className="msg"; $("a_fm").textContent="بنصغّر الصورة وبنرفعها…";
  try{
    const data=await compress(f);
    const d=await api("upload",{data:data});
    if(d.error){$("a_fm").className="msg err";$("a_fm").textContent="❌ "+d.error;return;}
    ADIMG=d.url; prev();
    $("a_fm").className="msg ok"; $("a_fm").textContent="✅ الصورة اترفعت";
  }catch(err){
    $("a_fm").className="msg err"; $("a_fm").textContent="❌ مقدرتش أرفع الصورة، جرب تاني";
  }
};
async function vidDirect(file){
  const st=await api("vstart",{size:file.size,type:file.type||"video/mp4"});
  if(st.error)throw new Error(st.error);
  const CH=st.chunk, N=st.parts;
  let done=0, next=0;
  const one=i=>new Promise((res,rej)=>{
    const blk=file.slice(i*CH,Math.min((i+1)*CH,file.size));
    const x=new XMLHttpRequest();
    x.open("POST","/api/links",true);
    x.setRequestHeader("Content-Type","application/octet-stream");
    x.setRequestHeader("X-Adm-Pw",PW);
    x.setRequestHeader("X-Sid",st.sid);
    x.setRequestHeader("X-Part",String(i));
    x.onload=function(){
      if(x.status>=200&&x.status<300){done++;$("a_vm").textContent="بنرفع… "+Math.round(done*100/N)+"%";res();return;}
      let m="";try{m=(JSON.parse(x.responseText)||{}).error||"";}catch(e){}
      rej(new Error(m||("فشل رفع الجزء "+(i+1)+" ("+x.status+")")));
    };
    x.onerror=function(){rej(new Error("الشبكة قطعت الرفع"));};
    x.send(blk);
  });
  while(next<N){const i=next++;await one(i);}
  const d=await api("vend",{sid:st.sid,size:file.size,parts:N,ctype:st.ctype});
  if(d.error)throw new Error(d.error);
  return d.url;
}
$("a_v").onchange=async e=>{
  const f=e.target.files&&e.target.files[0]; if(!f) return;
  const MAX=50*1024*1024;
  if(f.size>MAX){
    $("a_vm").className="msg err";
    $("a_vm").textContent="❌ الفيديو "+((f.size/1048576).toFixed(1))+" ميجا، والأقصى ٥٠ ميجا. ارفعه على يوتيوب غير مدرج وحط اللينك فوق.";
    e.target.value=""; return;
  }
  $("a_vm").className="msg"; $("a_vm").textContent="بنرفع الفيديو…";
  try{
    ADVID=await vidDirect(f); prev();
    $("a_vm").className="msg ok"; $("a_vm").textContent="✅ الفيديو اترفع ("+((f.size/1048576).toFixed(1))+" ميجا)";
    loadStorage(true);
  }catch(err){
    if(f.size<=4*1024*1024){
      try{
        const r=await fetch("/api/links",{method:"POST",headers:{"Content-Type":f.type||"video/mp4","X-Adm-Pw":PW},body:f});
        const d=await r.json();
        if(d.error)throw new Error(d.error);
        ADVID=d.url; prev();
        $("a_vm").className="msg ok"; $("a_vm").textContent="✅ الفيديو اترفع";
        loadStorage(true);
        return;
      }catch(e2){ err=e2; }
    }
    $("a_vm").className="msg err"; $("a_vm").textContent="❌ "+((err&&err.message)||"مقدرتش أرفع الفيديو");
  }
};
$("p_save").onclick=async()=>{
  const old=$("p_old").value, nw=$("p_new").value;
  if(nw.length<6){$("p_m").className="msg err";$("p_m").textContent="❌ كلمة السر الجديدة لازم 6 حروف على الأقل";return;}
  $("p_save").disabled=true; $("p_m").textContent="";
  let d={};
  try{
    const r=await fetch("/api/links",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"set_pw",password:old,"new":nw})});
    d=await r.json();
  }catch(e){d={error:"مش عارف أوصل للسيرفر"};}
  $("p_save").disabled=false;
  if(d.error){$("p_m").className="msg err";$("p_m").textContent="❌ "+d.error;return;}
  PW=nw; $("p_old").value=""; $("p_new").value="";
  $("p_m").className="msg ok"; $("p_m").textContent="✅ كلمة السر اتغيرت";
};
function opts(sel){
  const o=[["","زي الافتراضي"],["0","من غير إعلانات"],["1","إعلان واحد"],["2","إعلانين"],["3","تلات إعلانات"]];
  return o.map(([v,t])=>'<option value="'+v+'"'+(String(sel==null?"":sel)===v?" selected":"")+'>'+t+'</option>').join("");
}
async function load(){
  $("list").innerHTML='<p class="msg" style="color:#9a9aa5">جاري التحميل…</p>';
  let d={};try{d=await api("list");}catch(e){d={error:"مش عارف أجيب الروابط"};}
  if(d.error){$("list").innerHTML='<p class="msg err">❌ '+esc(d.error)+'</p>';return;}
  const L=d.links||[];
  const tc=L.reduce((a,b)=>a+(b.c||0),0);
  $("total").textContent=L.length?L.length+" لينك · "+tc+" زيارة":"";
  if(!L.length){$("list").innerHTML='<p class="msg" style="color:#9a9aa5">مفيش روابط لسه.</p>';return;}
  $("list").innerHTML=L.map(it=>'<div class="item"><a class="lnk" href="'+esc(short(it.code))+'" target="_blank" rel="noopener">'+esc(short(it.code))+'</a>'+
    '<div class="tgt">'+esc(it.u)+'</div>'+
    '<div class="row2"><span class="n">'+esc(it.c||0)+' زيارة</span>'+
    '<input class="mini" type="number" inputmode="numeric" min="0" max="20" step="1" data-a="'+esc(it.code)+'" value="'+(it.a==null?"":it.a)+'" placeholder="افتراضي">'+
    '<span style="flex:1"></span><button class="del" data-d="'+esc(it.code)+'">حذف</button></div></div>').join("");
}
$("list").onchange=async e=>{
  const s=e.target.closest("input[data-a]");if(!s)return;
  const d=await api("set_link_ads",{code:s.dataset.a,ads:s.value});
  if(d.error)alert(d.error);
};
$("list").onclick=async e=>{
  const b=e.target.closest("button");if(!b||!b.dataset.d)return;
  if(!confirm("تحذف اللينك ده؟"))return;
  const d=await api("del",{code:b.dataset.d});
  if(d.error)alert(d.error);else load();
};
$("go").onclick=login;
$("pw").onkeydown=e=>{if(e.key==="Enter")login();};
</script></body></html>
'''

PUB_HTML = r'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b0b0d">
<title>حسابي | الريان لينك</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Cairo,system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:#0b0b0d;color:#f2f2f4;line-height:1.85;min-height:100vh;
background-image:radial-gradient(circle at 50% -10%,rgba(245,197,66,.18),transparent 55%)}
header{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid #1f1f25}
header b{color:#f5c542;font-size:17px}
header .sp{flex:1}
header a,header button{color:#b9b9c4;text-decoration:none;font-size:13px;border:1px solid #35353e;padding:6px 12px;border-radius:10px;background:none;font-family:inherit;cursor:pointer}
main{max-width:620px;margin:0 auto;padding:22px 16px 40px}
h1{font-size:25px;line-height:1.4;margin:0 0 6px;color:#fff}
h1 span{color:#f5c542}
.sub{color:#9a9aa5;font-size:14px;margin:0 0 16px}
.card{background:#141418;border:1px solid #2a2a31;border-radius:18px;padding:16px;margin:12px 0;box-shadow:0 6px 24px rgba(0,0,0,.45)}
label{display:block;font-size:13px;color:#b9b9c4;margin:10px 0 4px}
input{display:block;width:100%;font:inherit;font-size:15px;padding:13px;background:#0e0e12;color:#f2f2f4;border:1px solid #35353e;border-radius:12px}
input:focus{outline:none;border-color:#f5c542;box-shadow:0 0 0 3px rgba(245,197,66,.15)}
.btn{display:block;width:100%;margin-top:14px;background:linear-gradient(135deg,#f5c542,#d9a520);color:#171410;font:inherit;font-weight:900;font-size:17px;padding:15px;border:0;border-radius:14px;cursor:pointer}
.btn:disabled{opacity:.6;cursor:default}
.btn.g{background:#1d1d23;color:#f5c542;border:1px solid #3a3a44;font-weight:700;font-size:14px;padding:11px}
.msg{font-size:14px;margin:10px 0 0;min-height:22px}
.err{color:#ff8f8f}.ok{color:#8fe0a5}
.hide{display:none!important}
.bal{background:linear-gradient(135deg,#1b1b12,#141418);border:1px solid rgba(245,197,66,.45)}
.bal .n{font-size:34px;font-weight:900;color:#f5c542;line-height:1.2;direction:ltr;text-align:right}
.bal .l{font-size:12px;color:#9a9aa5}
.stats{display:flex;gap:10px;margin-top:12px}
.stats div{flex:1;background:#0e0e12;border:1px solid #2a2a31;border-radius:12px;padding:9px;text-align:center}
.stats b{display:block;font-size:19px;color:#fff;direction:ltr}
.stats span{font-size:11px;color:#9a9aa5}
.item{border-top:1px solid #24242b;padding:10px 0}
.item:first-child{border-top:0}
.item .lnk{display:block;direction:ltr;text-align:left;font-size:14px;color:#f5c542;word-break:break-all;text-decoration:none}
.item .tgt{font-size:11px;color:#8a8a96;word-break:break-all;direction:ltr;text-align:left}
.item .v{font-size:12px;color:#b9b9c4}
.badge{font-size:11px;padding:2px 8px;border-radius:99px;border:1px solid #3a3a44;color:#b9b9c4}
.badge.p{color:#f5c542;border-color:rgba(245,197,66,.5)}
.badge.ok{color:#8fe0a5;border-color:rgba(143,224,165,.5)}
.badge.no{color:#ff8f8f;border-color:rgba(255,143,143,.5)}
h2{font-size:16px;margin:0 0 8px;color:#fff}
.tip{font-size:12px;color:#9a9aa5;margin:6px 0 0}
a.big{color:#f5c542;text-decoration:none;font-weight:700}
</style></head><body>
<header><b>الريان لينك</b><span class="sp"></span>
  <a href="/">الرئيسية</a>
  <button id="out" class="hide">خروج</button>
</header>
<main>

<div id="v_join" class="hide">
  <h1>ابدأ تكسب من لينكاتك</h1>
  <p class="sub">سجّل حساب، اعمل لينك مختصر، وكل زيارة محسوبة بتتحسب في رصيدك.</p>
  <div class="card">
    <label for="j_n">الاسم</label>
    <input id="j_n" autocomplete="name" placeholder="اسمك">
    <label for="j_p">رقم الموبايل</label>
    <input id="j_p" type="tel" inputmode="numeric" dir="ltr" style="text-align:left" placeholder="01xxxxxxxxx">
    <label for="j_w">كلمة السر</label>
    <input id="j_w" type="password" autocomplete="new-password" placeholder="6 حروف على الأقل">
    <button class="btn" id="j_go">سجّل وابدأ</button>
    <p class="msg" id="j_m"></p>
    <p class="tip">عندك حساب؟ <a class="big" href="/login">دخول</a></p>
  </div>
</div>

<div id="v_login" class="hide">
  <h1>دخول حسابك</h1>
  <p class="sub">شوف زياراتك ورصيدك واطلب سحب.</p>
  <div class="card">
    <label for="l_p">رقم الموبايل</label>
    <input id="l_p" type="tel" inputmode="numeric" dir="ltr" style="text-align:left" placeholder="01xxxxxxxxx">
    <label for="l_w">كلمة السر</label>
    <input id="l_w" type="password" autocomplete="current-password">
    <button class="btn" id="l_go">دخول</button>
    <p class="msg" id="l_m"></p>
    <p class="tip">مفيش حساب؟ <a class="big" href="/join">سجّل دلوقتي</a></p>
  </div>
</div>

<div id="v_me" class="hide">
  <h1>أهلاً <span id="m_name"></span></h1>
  <p class="sub" id="m_ph" dir="ltr" style="text-align:right"></p>
  <div class="card bal">
    <div class="l">رصيدك الحالي</div>
    <div class="n"><span id="m_bal">0</span> جنيه</div>
    <div class="stats">
      <div><b id="m_vis">0</b><span>زيارة محسوبة</span></div>
      <div><b id="m_cnt">0</b><span>لينك</span></div>
      <div><b id="m_cpm">15</b><span>جنيه / 1000 زيارة</span></div>
    </div>
  </div>

  <div class="card">
    <h2>اعمل لينك جديد</h2>
    <label for="m_u">اللينك الطويل</label>
    <input id="m_u" dir="ltr" style="text-align:left" placeholder="https://example.com/page">
    <label for="m_c">اسم مختصر (اختياري)</label>
    <input id="m_c" dir="ltr" style="text-align:left" placeholder="مثال: ahmed1">
    <button class="btn g" id="m_new">اعمل اللينك</button>
    <p class="msg" id="m_nm"></p>
  </div>

  <div class="card">
    <h2>لينكاتك</h2>
    <div id="m_links"><p class="tip">جاري التحميل…</p></div>
  </div>

  <div class="card">
    <h2>طلب سحب</h2>
    <p class="tip">التحويل فودافون كاش. أقل مبلغ <span id="m_min">50</span> جنيه.</p>
    <label for="w_a">المبلغ بالجنيه</label>
    <input id="w_a" type="number" inputmode="numeric" min="0" step="1" dir="ltr" style="text-align:left">
    <label for="w_p">رقم فودافون كاش</label>
    <input id="w_p" type="tel" inputmode="numeric" dir="ltr" style="text-align:left" placeholder="01xxxxxxxxx">
    <label for="w_n">الاسم المسجل على المحفظة</label>
    <input id="w_n" placeholder="الاسم زي ما هو في المحفظة">
    <button class="btn g" id="w_go">ابعت طلب السحب</button>
    <p class="msg" id="w_m"></p>
  </div>

  <div class="card">
    <h2>طلبات السحب</h2>
    <div id="m_wds"><p class="tip">مفيش طلبات.</p></div>
  </div>
</div>

</main>
<script>
const $=id=>document.getElementById(id);
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function api(a,extra){
  const r=await fetch("/api/pub",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(Object.assign({action:a},extra||{}))});
  let d={};try{d=await r.json();}catch(e){d={error:"مش عارف أوصل للسيرفر"};}
  return d;
}
function show(v){["v_join","v_login","v_me"].forEach(x=>$(x).classList.add("hide"));$(v).classList.remove("hide");}
function money(n){const x=Number(n||0);return (Math.round(x*100)/100).toFixed(2).replace(/\.00$/,"");}
function wdBadge(s){
  if(s==="paid")return '<span class="badge ok">اتحول</span>';
  if(s==="rejected")return '<span class="badge no">مرفوض</span>';
  return '<span class="badge p">قيد المراجعة</span>';
}
function renderMe(d){
  show("v_me");$("out").classList.remove("hide");
  $("m_name").textContent=d.name||"";
  $("m_ph").textContent=d.phone||"";
  $("m_bal").textContent=money(d.balance);
  $("m_vis").textContent=d.visits||0;
  $("m_cnt").textContent=(d.links||[]).length;
  $("m_cpm").textContent=d.cpm||15;
  $("m_min").textContent=d.minwd||50;
  const L=d.links||[];
  $("m_links").innerHTML=L.length?L.map(x=>'<div class="item"><a class="lnk" href="'+esc(x.short)+'" target="_blank" rel="noopener">'+esc(x.short)+'</a><div class="tgt">'+esc(x.u)+'</div><div class="v">'+x.visits+' زيارة · '+money(x.earn)+' جنيه</div></div>').join(""):'<p class="tip">لسه مفيش لينكات. اعمل أول لينك من فوق.</p>';
  const W=d.wds||[];
  $("m_wds").innerHTML=W.length?W.map(w=>'<div class="item"><div class="v">'+money(w.amount)+' جنيه · '+esc(w.phone)+' · '+esc(w.name)+'</div><div>'+wdBadge(w.status)+' <span class="badge">'+esc(w.when)+'</span></div></div>').join(""):'<p class="tip">مفيش طلبات.</p>';
}
async function loadMe(){
  const d=await api("me");
  if(d.error){show("v_login");return;}
  renderMe(d);
}
$("j_go").onclick=async()=>{
  $("j_m").textContent="";
  const name=$("j_n").value.trim(),phone=$("j_p").value.trim(),pw=$("j_w").value;
  if(!name||!phone||!pw){$("j_m").className="msg err";$("j_m").textContent="املا كل الخانات";return;}
  $("j_go").disabled=true;
  const d=await api("signup",{name:name,phone:phone,password:pw});
  $("j_go").disabled=false;
  if(d.error){$("j_m").className="msg err";$("j_m").textContent=d.error;return;}
  location.href="/me";
};
$("l_go").onclick=async()=>{
  $("l_m").textContent="";
  const phone=$("l_p").value.trim(),pw=$("l_w").value;
  if(!phone||!pw){$("l_m").className="msg err";$("l_m").textContent="املا كل الخانات";return;}
  $("l_go").disabled=true;
  const d=await api("login",{phone:phone,password:pw});
  $("l_go").disabled=false;
  if(d.error){$("l_m").className="msg err";$("l_m").textContent=d.error;return;}
  location.href="/me";
};
$("out").onclick=async()=>{await api("logout");location.href="/login";};
$("m_new").onclick=async()=>{
  $("m_nm").textContent="";
  const u=$("m_u").value.trim(),c=$("m_c").value.trim();
  if(!u){$("m_nm").className="msg err";$("m_nm").textContent="اكتب اللينك";return;}
  $("m_new").disabled=true;
  const d=await api("link_new",{url:u,name:c});
  $("m_new").disabled=false;
  if(d.error){$("m_nm").className="msg err";$("m_nm").textContent=d.error;return;}
  $("m_nm").className="msg ok";$("m_nm").textContent="اتعمل: "+d.short;
  $("m_u").value="";$("m_c").value="";
  loadMe();
};
$("w_go").onclick=async()=>{
  $("w_m").textContent="";
  const a=$("w_a").value.trim(),p=$("w_p").value.trim(),n=$("w_n").value.trim();
  if(!a||!p||!n){$("w_m").className="msg err";$("w_m").textContent="املا كل الخانات";return;}
  $("w_go").disabled=true;
  const d=await api("wd_new",{amount:a,phone:p,name:n});
  $("w_go").disabled=false;
  if(d.error){$("w_m").className="msg err";$("w_m").textContent=d.error;return;}
  $("w_m").className="msg ok";$("w_m").textContent="وصل الطلب، هنراجعه ونحول على فودافون كاش.";
  $("w_a").value="";loadMe();
};
(async function(){
  const p=location.pathname.replace(/\/+$/,"");
  if(p==="/join"){show("v_join");return;}
  if(p==="/login"){show("v_login");return;}
  loadMe();
})();
</script>
</body></html>
'''

DEFAULT_ADS = [{
    "id": "default1",
    "title": "الريان جولد بلس",
    "text": "خدمات إعلانات وتصميم من وكالة الريان جولد بلس.",
    "img": "",
    "link": "",
    "video": "",
    "phone": "",
    "on": True,
}]


# ---------- D1 store (Cloudflare) ----------
class StoreDown(Exception):
    pass


D1_SCHEMA = [
    "CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, val TEXT NOT NULL, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS kvh (hash TEXT NOT NULL, field TEXT NOT NULL, val TEXT, updated_at INTEGER NOT NULL, PRIMARY KEY (hash, field))",
    "CREATE INDEX IF NOT EXISTS kv_updated ON kv (updated_at)",
]


def d1_env():
    return (os.environ.get("D1_API_BASE") or "https://api.cloudflare.com/client/v4",
            os.environ.get("D1_ACCOUNT_ID") or "",
            os.environ.get("D1_DATABASE_ID") or "",
            os.environ.get("D1_API_TOKEN") or "")


def has_d1():
    base, acc, db, tok = d1_env()
    return bool(acc and db and tok)


_D1 = {"init": False}


def _d1_hdr(tok):
    if tok.startswith("cfk_"):
        return {"X-Auth-Email": os.environ.get("D1_API_EMAIL") or "hdhyfhslamh480@gmail.com",
                "X-Auth-Key": tok, "Content-Type": "application/json"}
    return {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}


def _d1_run(sql, params=None):
    base, acc, db, tok = d1_env()
    url = "%s/accounts/%s/d1/database/%s/query" % (base.rstrip("/"), acc, db)
    body = json.dumps({"sql": sql, "params": params or []}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers=_d1_hdr(tok))
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            j = json.loads(r.read() or b"{}")
    except Exception:
        raise StoreDown()
    if not j.get("success", True):
        raise StoreDown()
    res = j.get("result") or []
    if isinstance(res, dict):
        res = [res]
    rows = []
    for part in res:
        for row in (part.get("results") or []):
            rows.append(row)
    return rows


def _d1_batch(queries):
    """Run several statements in ONE D1 request. queries = [(sql, params), ...]"""
    base, acc, db, tok = d1_env()
    url = "%s/accounts/%s/d1/database/%s/query" % (base.rstrip("/"), acc, db)
    body = json.dumps({"batch": [{"sql": s, "params": p or []} for s, p in queries]}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers=_d1_hdr(tok))
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            j = json.loads(r.read() or b"{}")
    except Exception:
        raise StoreDown()
    if not j.get("success", True):
        raise StoreDown()
    res = j.get("result") or []
    if isinstance(res, dict):
        res = [res]
    return [(part.get("results") or []) for part in res]


def _d1_init():
    if _D1["init"]:
        return
    for s in D1_SCHEMA:
        _d1_run(s)
    _D1["init"] = True


def _d1_plan(c, now):
    op = str(c[0]).upper()
    if op == "GET":
        return ("SELECT val FROM kv WHERE key = ?", [c[1]], "val")
    if op == "SET":
        return ("INSERT INTO kv (key, val, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET val = excluded.val, updated_at = excluded.updated_at",
                [c[1], c[2], now], "ok")
    if op == "DEL":
        return ("DELETE FROM kv WHERE key = ?", [c[1]], "ok")
    if op == "INCR":
        return ("INSERT INTO kv (key, val, updated_at) VALUES (?, '1', ?) "
                "ON CONFLICT(key) DO UPDATE SET val = CAST(CAST(kv.val AS INTEGER) + 1 AS TEXT), "
                "updated_at = excluded.updated_at RETURNING val", [c[1], now], "val")
    if op == "EXPIRE":
        return ("SELECT 1", [], "ok")
    if op == "HSET":
        return ("INSERT INTO kvh (hash, field, val, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(hash, field) DO UPDATE SET val = excluded.val, updated_at = excluded.updated_at",
                [c[1], c[2], c[3], now], "ok")
    if op == "HSETNX":
        return ("INSERT INTO kvh (hash, field, val, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(hash, field) DO NOTHING RETURNING field", [c[1], c[2], c[3], now], "nx")
    if op == "HGET":
        return ("SELECT val FROM kvh WHERE hash = ? AND field = ?", [c[1], c[2]], "val")
    if op == "HGETALL":
        return ("SELECT field, val FROM kvh WHERE hash = ?", [c[1]], "all")
    if op == "HDEL":
        return ("DELETE FROM kvh WHERE hash = ? AND field = ?", [c[1], c[2]], "ok")
    if op == "HLEN":
        return ("SELECT COUNT(*) AS n FROM kvh WHERE hash = ?", [c[1]], "cnt")
    return ("SELECT 1", [], "ok")


def _d1_val(kind, rows):
    if kind == "val":
        return rows[0].get("val") if rows else None
    if kind == "ok":
        return "OK"
    if kind == "nx":
        return 1 if rows else 0
    if kind == "all":
        flat = []
        for r in rows:
            flat += [r.get("field"), r.get("val")]
        return flat
    if kind == "cnt":
        return int(rows[0].get("n")) if rows else 0
    return None


def _d1_kv(cmds):
    _d1_init()
    now = int(time.time())
    plan = [_d1_plan(c, now) for c in cmds]
    if not plan:
        return []
    if len(plan) == 1:
        sql, params, kind = plan[0]
        return [{"result": _d1_val(kind, _d1_run(sql, params))}]
    parts = _d1_batch([(p[0], p[1]) for p in plan])
    out = []
    for i, p in enumerate(plan):
        rows = parts[i] if i < len(parts) else []
        out.append({"result": _d1_val(p[2], rows)})
    return out


def kv_env():
    url = (os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
           or os.environ.get("STORAGE_REST_API_URL") or os.environ.get("REDIS_REST_API_URL"))
    tok = (os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
           or os.environ.get("STORAGE_REST_API_TOKEN") or os.environ.get("REDIS_REST_API_TOKEN"))
    return url, tok


def has_kv():
    url, tok = kv_env()
    return bool((url and tok) or has_blob() or has_d1())


def kv(*cmds):
    if has_d1():
        return _d1_kv(cmds)
    url, tok = kv_env()
    if (not url or not tok) and has_blob():
        return _blob_kv(cmds)
    if not url or not tok:
        return None
    try:
        req = urllib.request.Request(url.rstrip("/") + "/pipeline", json.dumps(list(cmds)).encode(),
                                     {"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.load(r)
    except Exception:
        return None


def has_kv():
    url, tok = kv_env()
    if url and tok:
        return True
    return has_d1()


BLOB_PATH = "lnk/state.json"
_BLOB = {"doc": None, "dirty": False, "url": "", "ok": False}


def blob_token():
    return os.environ.get("BLOB_READ_WRITE_TOKEN") or ""


def has_blob():
    return bool(blob_token())


def _blob_base():
    return (os.environ.get("BLOB_API_BASE") or "https://blob.vercel-storage.com").rstrip("/")


def _blob_auth():
    return {"authorization": "Bearer " + blob_token()}


def _blob_find_url():
    if _BLOB["url"]:
        return _BLOB["url"]
    try:
        u = _blob_base() + "?prefix=" + urllib.parse.quote(BLOB_PATH) + "&limit=1"
        req = urllib.request.Request(u, headers=_blob_auth())
        with urllib.request.urlopen(req, timeout=6) as r:
            j = json.loads(r.read() or b"{}")
        for b in j.get("blobs") or []:
            if b.get("url"):
                _BLOB["url"] = b["url"]
                return _BLOB["url"]
    except Exception:
        pass
    return ""


STATE_PREFIX = "lnk/state"


def _state_versions():
    out = []
    for b in _blob_list(STATE_PREFIX):
        p = b.get("pathname") or ""
        if p.startswith(STATE_PREFIX) and p.endswith(".json") and b.get("url"):
            out.append(b)
    out.sort(key=lambda b: str(b.get("uploadedAt") or ""), reverse=True)
    return out


def _blob_list2(prefix, limit=1000):
    try:
        u = _blob_base() + "?prefix=" + urllib.parse.quote(prefix) + "&limit=" + str(limit)
        req = urllib.request.Request(u, headers=_blob_auth())
        with urllib.request.urlopen(req, timeout=10) as r:
            j = json.loads(r.read() or b"{}")
        return (j.get("blobs") or []), True
    except Exception:
        return [], False


def _blob_read():
    items, ok = _blob_list2(STATE_PREFIX)
    if not ok:
        time.sleep(0.3)
        items, ok = _blob_list2(STATE_PREFIX)
        if not ok:
            return None
    vs = [b for b in items if str(b.get("pathname") or "").startswith(STATE_PREFIX)
          and str(b.get("pathname") or "").endswith(".json") and b.get("url")]
    vs.sort(key=lambda b: str(b.get("uploadedAt") or ""), reverse=True)
    if not vs:
        return {"kv": {}, "hash": {}}
    for b in vs:
        d = _blob_json_of(b["url"])
        if isinstance(d, dict) and isinstance(d.get("kv"), dict) and isinstance(d.get("hash"), dict):
            return d
    return None


def _blob_write(doc):
    body = json.dumps(doc, ensure_ascii=False).encode()
    req = urllib.request.Request(_blob_base() + "/" + BLOB_PATH, data=body, method="PUT", headers={
        "authorization": "Bearer " + blob_token(),
        "x-api-version": "7",
        "x-content-type": "application/json",
        "x-add-random-suffix": "false",
        "x-allow-overwrite": "true",
    })
    with urllib.request.urlopen(req, timeout=8) as r:
        j = json.loads(r.read() or b"{}")
    if j.get("url"):
        _BLOB["url"] = j["url"]


_BLOB_VARIANT = {"i": 0, "err": ""}


def _blob_headers_v(i, ctype):
    base = {"authorization": "Bearer " + blob_token(), "x-api-version": "7",
            "x-vercel-blob-access": "private"}
    if i == 0:
        base.update({"x-content-type": ctype, "x-add-random-suffix": "false", "x-allow-overwrite": "true"})
        return base, ""
    if i == 1:
        base.update({"x-content-type": ctype, "x-add-random-suffix": "false", "x-allow-overwrite": "true"})
        return base, "?access=private"
    if i == 2:
        base.update({"content-type": ctype, "x-add-random-suffix": "0", "x-allow-overwrite": "1"})
        return base, ""
    base.update({"x-content-type": ctype})
    return base, "?access=private&addRandomSuffix=false"


def _blob_put(pathname, body, ctype):
    order = [_BLOB_VARIANT["i"]] + [i for i in range(4) if i != _BLOB_VARIANT["i"]]
    last = None
    for i in order:
        h, q = _blob_headers_v(i, ctype)
        try:
            req = urllib.request.Request(_blob_base() + "/" + pathname + q, data=body, method="PUT", headers=h)
            with urllib.request.urlopen(req, timeout=15) as r:
                out = json.loads(r.read() or b"{}")
            _BLOB_VARIANT["i"] = i
            _BLOB_VARIANT["err"] = ""
            return out, i
        except Exception as e:
            detail = str(e)[:120]
            try:
                detail += " " + e.read().decode()[:200]
            except Exception:
                pass
            last = detail
            _BLOB_VARIANT["err"] = "v%d: %s" % (i, detail)
    raise Exception(last or "blob put failed")


def _blob_delete(pathname):
    return _blob_delete2(pathname)[0]


def _blob_delete2(pathname):
    try:
        u = _blob_base() + "?prefix=" + urllib.parse.quote(pathname) + "&limit=1"
        req = urllib.request.Request(u, headers=_blob_auth())
        with urllib.request.urlopen(req, timeout=8) as r:
            j = json.loads(r.read() or b"{}")
        urls = [b["url"] for b in (j.get("blobs") or []) if b.get("url")]
        if not urls:
            return True, ""
        body = json.dumps({"urls": urls}).encode()
        h = {"authorization": "Bearer " + blob_token(), "x-api-version": "7", "content-type": "application/json"}
        req2 = urllib.request.Request(_blob_base() + "/delete", data=body, method="POST", headers=h)
        with urllib.request.urlopen(req2, timeout=10) as r2:
            r2.read()
        return True, ""
    except Exception as e:
        d = str(e)[:80]
        try:
            d += " " + e.read().decode()[:150]
        except Exception:
            pass
        return False, d


def _blob_fetch(pathname):
    try:
        u = _blob_base() + "?prefix=" + urllib.parse.quote(pathname) + "&limit=1"
        req = urllib.request.Request(u, headers=_blob_auth())
        with urllib.request.urlopen(req, timeout=8) as r:
            j = json.loads(r.read() or b"{}")
        for b in j.get("blobs") or []:
            if b.get("url"):
                req2 = urllib.request.Request(b["url"], headers=_blob_auth())
                with urllib.request.urlopen(req2, timeout=8) as r2:
                    return r2.read(), (b.get("contentType") or "image/jpeg")
    except Exception:
        pass
    return None, None


LINKS_PREFIX = "lnk/links/"


def _blob_list(prefix, limit=1000):
    out = []
    try:
        u = _blob_base() + "?prefix=" + urllib.parse.quote(prefix) + "&limit=" + str(limit)
        req = urllib.request.Request(u, headers=_blob_auth())
        with urllib.request.urlopen(req, timeout=10) as r:
            j = json.loads(r.read() or b"{}")
        out = j.get("blobs") or []
    except Exception:
        out = []
    return out


def _link_path(code):
    return LINKS_PREFIX + code + "."


def _blob_json_of(url):
    tries = [dict(_blob_auth()),
             dict(_blob_auth(), **{"x-vercel-blob-access": "private", "x-api-version": "7"}),
             {}]
    for h in tries:
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=8) as r:
                d = json.loads(r.read() or b"{}")
            if isinstance(d, dict):
                return d
        except Exception:
            continue
    return None


def _link_versions(code):
    pre = _link_path(code)
    out = []
    for b in _blob_list(pre):
        p = b.get("pathname") or ""
        if p.startswith(pre) and p.endswith(".json") and b.get("url"):
            out.append(b)
    out.sort(key=lambda b: str(b.get("uploadedAt") or ""), reverse=True)
    return out


def link_get(code):
    if not code:
        return None
    if has_d1():
        for cmd in (["GET", "link:" + code], ["HGET", "slnk", code]):
            r = kv(cmd)
            raw = r[0].get("result") if r else None
            if raw:
                try:
                    d = json.loads(raw)
                except Exception:
                    d = None
                if isinstance(d, dict) and d.get("u"):
                    d.setdefault("code", code)
                    return d
        return None
    if has_blob():
        for b in _link_versions(code):
            d = _blob_json_of(b["url"])
            if d and d.get("u"):
                d.setdefault("code", code)
                return d
        try:
            r = kv(["HGET", "slnk", code])
            raw = r[0].get("result") if r else None
            if raw:
                d = json.loads(raw)
                if isinstance(d, dict) and d.get("u"):
                    d.setdefault("code", code)
                    link_put(code, d)
                    return d
        except StoreDown:
            raise
        except Exception:
            pass
    else:
        u = unpack(code)
        if u:
            return {"u": u, "code": code}
    return None


def link_put(code, rec):
    rec = dict(rec or {})
    rec["code"] = code
    if has_d1():
        js = json.dumps(rec, ensure_ascii=False)
        kv(["SET", "link:" + code, js], ["HSET", "slnk", code, js])
        return True
    body = json.dumps(rec, ensure_ascii=False).encode()
    name = "%s%s.%d%s.json" % (LINKS_PREFIX, code, int(time.time() * 1000), secrets.token_hex(2))
    _blob_put(name, body, "application/json")
    try:
        for b in _link_versions(code):
            if b.get("pathname") != name:
                _blob_delete(b["pathname"])
    except Exception:
        pass
    return True


def link_del(code):
    if has_d1():
        kv(["DEL", "link:" + code], ["DEL", "slnkc:" + code], ["HDEL", "slnk", code])
        return True
    try:
        for b in _link_versions(code):
            _blob_delete(b["pathname"])
    except Exception:
        pass
    try:
        kv(["HDEL", "slnk", code], ["DEL", "slnkc:" + code])
    except Exception:
        pass
    return True


def link_list():
    if has_d1():
        r = kv(["HGETALL", "slnk"])
        raw = (r[0].get("result") or []) if r else []
        out = []
        for i in range(0, len(raw) - 1, 2):
            try:
                d = json.loads(raw[i + 1])
            except Exception:
                continue
            if isinstance(d, dict) and d.get("u"):
                d["code"] = raw[i]
                out.append(d)
        return out
    best = {}
    for b in _blob_list(LINKS_PREFIX):
        p = b.get("pathname") or ""
        if not p.startswith(LINKS_PREFIX) or not p.endswith(".json") or not b.get("url"):
            continue
        code = p[len(LINKS_PREFIX):].split(".")[0]
        cur = best.get(code)
        if cur is None or str(b.get("uploadedAt") or "") > str(cur.get("uploadedAt") or ""):
            best[code] = b
    out = []
    for code, b in best.items():
        d = _blob_json_of(b["url"])
        if d and d.get("u"):
            d["code"] = code
            out.append(d)
    try:
        r = kv(["HGETALL", "slnk"])
        raw = (r[0].get("result") or []) if r else []
        have = {x["code"] for x in out}
        for i in range(0, len(raw) - 1, 2):
            c = raw[i]
            if c in have:
                continue
            try:
                d = json.loads(raw[i + 1])
            except Exception:
                continue
            if isinstance(d, dict) and d.get("u"):
                d["code"] = c
                out.append(d)
    except Exception:
        pass
    return out


def _store_begin():
    _BLOB["doc"] = None
    _BLOB["dirty"] = False
    _BLOB["ok"] = False
    _BLOB["url"] = ""

BOT_RE = re.compile(r"(bot|crawl|spider|curl|wget|python|java|httpclient|headless|phantom|selenium|puppeteer|playwright|okhttp|axios|go-http|libwww|scrapy|facebookexternalhit|preview|monitor)", re.I)
VISIT_WINDOW = 86400
VLOG_MAX = 500
DV_MAX = 3000


def _ip_of(h):
    x = h.get("X-Real-Ip") or (h.get("X-Forwarded-For") or "x").split(",")[0]
    return (x or "").strip()[:45]


def _ip_tag(ip):
    return hashlib.sha256(("v1:" + ip).encode()).hexdigest()[:16]


def _cookie(h, name):
    raw = h.get("Cookie") or ""
    for part in raw.split(";"):
        k, _, v = part.strip().partition("=")
        if k == name:
            return v.strip()
    return ""


def _owner_ips():
    try:
        r = kv(["GET", "owner_ips"])
        raw = r[0].get("result") if r else None
        if raw:
            v = json.loads(raw)
            if isinstance(v, list):
                return [str(x) for x in v]
    except Exception:
        pass
    return []


def add_owner_ip(ip):
    if not ip:
        return
    try:
        lst = [x for x in _owner_ips() if x != ip]
        lst.append(ip)
        kv(["SET", "owner_ips", json.dumps(lst[-20:])])
    except Exception:
        pass


VPN_PREFIX = "meta/vpnr"
VPN_TTL = 6 * 3600
VPN_SOURCES = (
    "https://raw.githubusercontent.com/X4BNet/lists_vpn/main/output/vpn/ipv4.txt",
    "https://raw.githubusercontent.com/X4BNet/lists_vpn/main/output/datacenter/ipv4.txt",
)
_VPN = {"starts": None, "ends": None, "ts": 0.0, "count": 0, "err": ""}
VCHUNK = 3 * 1024 * 1024
VPN_REFRESH = 7 * 86400


def _tmp_purge(sid=None, older_than=7200):
    """Delete leftover upload chunks (all of them, or one session)."""
    try:
        pref = ("tmp/" + sid + "/") if sid else "tmp/"
        cutoff = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - older_than))
        for b in _blob_list(pref, 500):
            p = str(b.get("pathname") or "")
            if not p.startswith("tmp/"):
                continue
            if sid or str(b.get("uploadedAt") or "") < cutoff:
                _blob_delete(p)
    except Exception:
        pass


def _is_private_ip(ip):
    return (ip.startswith(("10.", "127.", "192.168.", "172.16.", "172.17.", "172.18.", "172.19.",
                           "172.2", "172.30.", "172.31.", "::1", "169.254.")) or ip in ("", "x"))



VCHUNK_KV = 30000


def _vpn_raw_get():
    """Read the stored list from the KV chunks (D1), falling back to the blob store."""
    try:
        r = kv(["GET", VPN_PREFIX + ".kn"])
        n = 0
        if r:
            try:
                n = int(r[0].get("result") or 0)
            except Exception:
                n = 0
        if n > 0:
            parts = []
            for i in range(0, n, 5):
                cmds = [["GET", VPN_PREFIX + ".k%d" % j] for j in range(i, min(i + 5, n))]
                rr = kv(*cmds) or []
                for x in rr:
                    parts.append((x or {}).get("result") or "")
            b = "".join(parts)
            if b:
                return base64.b64decode(b)
    except Exception:
        pass
    raw, _ct = _blob_fetch(VPN_PREFIX)
    return raw


def _vpn_raw_put(blob):
    """Store the gzipped list in the KV store as base64 chunks."""
    b = base64.b64encode(blob).decode()
    n = max(1, (len(b) + VCHUNK_KV - 1) // VCHUNK_KV)
    ok = 0
    for i in range(0, n, 5):
        cmds = [["SET", VPN_PREFIX + ".k%d" % j, b[j * VCHUNK_KV:(j + 1) * VCHUNK_KV]]
                for j in range(i, min(i + 5, n))]
        rr = kv(*cmds)
        if rr:
            ok += len(cmds)
    if ok < n:
        raise Exception("kv store failed")
    kv(["SET", VPN_PREFIX + ".kn", str(n)])
    return n


def _vpn_load(force=False):
    """Load the local VPN/datacenter ranges from the project store into memory."""
    now = time.time()
    if not force and _VPN["starts"] is not None and now - _VPN["ts"] < VPN_TTL:
        return True
    try:
        raw = _vpn_raw_get()
        if not raw:
            _VPN["err"] = "no-list"
            return _VPN["starts"] is not None
        txt = gzip.decompress(raw).decode("utf-8", "ignore")
        starts, ends = [], []
        for line in txt.splitlines():
            p = line.split()
            if len(p) != 2:
                continue
            try:
                a, b = int(p[0]), int(p[1])
            except Exception:
                continue
            if b >= a:
                starts.append(a)
                ends.append(b)
        if not starts:
            _VPN["err"] = "empty"
            return False
        pairs = sorted(zip(starts, ends))
        starts = [p[0] for p in pairs]
        ends = [p[1] for p in pairs]
        _VPN.update({"starts": starts, "ends": ends, "ts": now, "count": len(starts), "err": ""})
        return True
    except Exception as e:
        _VPN["err"] = str(e)[:80]
        return _VPN["starts"] is not None


def _vpn_hit(ip):
    """True/False when the list is known, None when it is unavailable (fail-open)."""
    if _is_private_ip(ip):
        return False
    if not _vpn_load():
        return None
    try:
        n = int(ipaddress.ip_address(ip))
    except Exception:
        return False
    starts = _VPN["starts"]
    k = bisect.bisect_right(starts, n) - 1
    return bool(k >= 0 and n <= _VPN["ends"][k])


def _vpn_update():
    """Fetch the public lists, merge them into ranges, store them in the project."""
    nets = []
    got = 0
    for u in VPN_SOURCES:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "alrayan-links/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read().decode("utf-8", "ignore")
            got += 1
        except Exception:
            continue
        for line in data.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "/" not in line:
                continue
            try:
                nets.append(ipaddress.ip_network(line, strict=False))
            except Exception:
                pass
    if not nets:
        return {"error": "مش عارف أجيب القائمة، جرّب تاني"}
    if got < len(VPN_SOURCES):
        return {"error": "نزلت %d من %d قوائم بس. جرّب تاني" % (got, len(VPN_SOURCES))}
    rs = sorted((int(n.network_address), int(n.broadcast_address)) for n in nets)
    merged = []
    for a, b in rs:
        if merged and a <= merged[-1][1] + 1:
            if b > merged[-1][1]:
                merged[-1][1] = b
        else:
            merged.append([a, b])
    txt = "\n".join("%d %d" % (a, b) for a, b in merged)
    blob = gzip.compress(txt.encode(), 9)
    try:
        _vpn_raw_put(blob)
    except Exception:
        _blob_put(VPN_PREFIX + ".gz", blob, "application/gzip")
    _VPN["starts"] = None
    _VPN["ends"] = None
    try:
        kv(["SET", "vpn_upd", str(int(time.time()))])
    except Exception:
        pass
    ok = _vpn_load(force=True)
    return {"ok": True, "cidrs": len(nets), "ranges": len(merged),
            "kb": int(len(blob) // 1024), "loaded": bool(ok)}


def _wl_ok(ip, asn):
    try:
        r = kv(["GET", "wl"])
        raw = r[0].get("result") if r else None
        d = json.loads(raw) if raw else {}
        if not isinstance(d, dict):
            return False
        if ip in [str(x) for x in (d.get("ips") or [])]:
            return True
        code_as = (asn or "").split(" ")[0].strip().upper()
        if code_as and code_as in [str(x).strip().upper() for x in (d.get("as") or [])]:
            return True
    except Exception:
        pass
    return False


def record_visit(handler, code):
    """Returns (counted: bool, reason: str, visitor_id: str)."""
    h = handler.headers
    ua = h.get("User-Agent") or ""
    ip = _ip_of(h)
    vid = _cookie(h, "vz")
    new_vid = False
    if not re.fullmatch(r"[a-f0-9]{16,32}", vid or ""):
        vid = secrets.token_hex(8)
        new_vid = True
    reason = ""
    flagged = ""
    asn_tag = ""
    if not ua or BOT_RE.search(ua):
        reason = "bot"
    elif ip in _owner_ips():
        reason = "owner"
    else:
        dk = "dv:" + hashlib.sha256((vid + "|" + ip).encode()).hexdigest()[:20]
        try:
            r = kv(["GET", dk])
            prev = num(r[0].get("result") if r else 0)
        except Exception:
            prev = 0
        now = int(time.time())
        if prev and now - prev < VISIT_WINDOW:
            reason = "dup"
        else:
            hit = _vpn_hit(ip)
            if hit is None:
                flagged = "unverified"
            elif hit and not _wl_ok(ip, ""):
                reason = "vpn"
    counted = reason == ""
    try:
        if counted:
            kv(["INCR", "vok:" + code], ["SET", dk, str(int(time.time()))], ["INCR", "vtot"])
        else:
            kv(["INCR", "vrj:" + code])
        rl = kv(["GET", "vlog"])
        raw = rl[0].get("result") if rl else None
        try:
            log = json.loads(raw) if raw else []
        except Exception:
            log = []
        if not isinstance(log, list):
            log = []
        entry = {"t": int(time.time()), "c": code, "i": _ip_tag(ip), "k": 1 if counted else 0, "r": reason}
        if asn_tag:
            entry["as"] = asn_tag
        if flagged:
            entry["f"] = flagged
        log.append(entry)
        kv(["SET", "vlog", json.dumps(log[-VLOG_MAX:], ensure_ascii=False)])
        if counted:
            rd = kv(["GET", "dvn"])
            if num(rd[0].get("result") if rd else 0) > DV_MAX:
                kv(["SET", "dvn", "0"])
            else:
                kv(["INCR", "dvn"])
    except Exception:
        pass
    return counted, reason, (vid if new_vid else "")

def pw_hash(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + "$" + hashlib.sha256((salt + ":" + pw).encode()).hexdigest()


def pw_check(pw):
    v = None
    try:
        r = kv(["GET", "pw_hash"])
        v = r[0].get("result") if r else None
    except Exception:
        v = None
    if not v or "$" not in str(v):
        return None
    salt, h = str(v).split("$", 1)
    return hmac.compare_digest(pw_hash(pw, salt).split("$", 1)[1].encode(), h.encode())


def _blob_doc():
    if _BLOB["doc"] is None:
        d = _blob_read()
        if not isinstance(d, dict):
            _BLOB["ok"] = False
            raise StoreDown()
        _BLOB["ok"] = True
        _BLOB["doc"] = d
    return _BLOB["doc"]


def flush_store():
    if not _BLOB["dirty"]:
        return
    if _BLOB["doc"] is None or not _BLOB.get("ok"):
        # we never managed to read the real state: writing now would wipe it
        _BLOB["dirty"] = False
        return
    name = "lnk/state.%d%s.json" % (int(time.time() * 1000), secrets.token_hex(2))
    try:
        _blob_put(name, json.dumps(_BLOB["doc"], ensure_ascii=False).encode(), "application/json")
        _BLOB["dirty"] = False
        try:
            now_ms = time.time() * 1000
            for b in _state_versions()[3:]:
                pn = str(b.get("pathname") or "")
                try:
                    ts = int(pn.split(".")[1])
                except Exception:
                    ts = 0
                if ts and now_ms - ts > 600000:
                    _blob_delete(pn)
        except Exception:
            pass
    except Exception:
        pass


def _blob_kv(cmds):
    doc = _blob_doc()
    kvd = doc.setdefault("kv", {})
    hd = doc.setdefault("hash", {})
    out = []
    for c in cmds:
        op = str(c[0]).upper()
        res = None
        try:
            if op == "GET":
                res = kvd.get(c[1])
            elif op == "SET":
                kvd[c[1]] = c[2]
                res = "OK"
                _BLOB["dirty"] = True
            elif op == "DEL":
                res = 1 if kvd.pop(c[1], None) is not None else 0
                _BLOB["dirty"] = True
            elif op == "INCR":
                v = int(kvd.get(c[1]) or 0) + 1
                kvd[c[1]] = str(v)
                res = v
                _BLOB["dirty"] = True
            elif op == "EXPIRE":
                res = 1
            elif op == "HSETNX":
                h = hd.setdefault(c[1], {})
                if c[2] in h:
                    res = 0
                else:
                    h[c[2]] = c[3]
                    res = 1
                    _BLOB["dirty"] = True
            elif op == "HSET":
                hd.setdefault(c[1], {})[c[2]] = c[3]
                res = 1
                _BLOB["dirty"] = True
            elif op == "HGET":
                res = hd.get(c[1], {}).get(c[2])
            elif op == "HGETALL":
                flat = []
                for k, v in hd.get(c[1], {}).items():
                    flat += [k, v]
                res = flat
            elif op == "HDEL":
                h = hd.get(c[1], {})
                res = 1 if h.pop(c[2], None) is not None else 0
                _BLOB["dirty"] = True
            elif op == "HLEN":
                res = len(hd.get(c[1], {}))
        except Exception:
            res = None
        out.append({"result": res})
    return out


def has_kv():
    url, tok = kv_env()
    return bool((url and tok) or has_blob() or has_d1())


def num(v, d=0):
    try:
        f = float(v)
    except Exception:
        return d
    try:
        return int(f) if f == int(f) else f
    except Exception:
        return f


def clean_url(u):
    u = (u or "").strip()
    if not u or len(u) > MAX_URL:
        return None
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", u):
        u = "https://" + u
    try:
        p = urllib.parse.urlparse(u)
    except Exception:
        return None
    if p.scheme not in ("http", "https") or not p.netloc or "." not in p.netloc:
        return None
    if any(c in u for c in " \t\r\n<>\"'"):
        return None
    return u


def host_of(u):
    try:
        return (urllib.parse.urlparse(u).netloc or "").replace("www.", "")
    except Exception:
        return ""


def pack(u):
    b = base64.urlsafe_b64encode(zlib.compress(u.encode(), 9)).decode()
    return "z" + b.rstrip("=")


def unpack(code):
    if not code.startswith("z"):
        return None
    b = code[1:]
    b += "=" * (-len(b) % 4)
    try:
        return zlib.decompress(base64.urlsafe_b64decode(b)).decode()
    except Exception:
        return None


def ads_all():
    raw = None
    if has_kv():
        r = kv(["GET", "ads"])
        if r:
            raw = r[0].get("result")
    if not raw:
        return [dict(a) for a in DEFAULT_ADS]
    try:
        lst = json.loads(raw)
    except Exception:
        return [dict(a) for a in DEFAULT_ADS]
    if not isinstance(lst, list):
        return [dict(a) for a in DEFAULT_ADS]
    out = []
    for a in lst:
        if isinstance(a, dict):
            out.append(a)
    return out


def cfg_get():
    out = {"per_link": 1, "dur": DUR_DEF, "cpm": 15, "minwd": 50}
    if has_kv():
        r = kv(["GET", "cfg"])
        if r and r[0].get("result"):
            try:
                c = json.loads(r[0]["result"])
            except Exception:
                c = None
            if isinstance(c, dict):
                out["per_link"] = max(0, min(MAX_ADS, num(c.get("per_link"), 1)))
                out["dur"] = max(DUR_MIN, min(DUR_MAX, num(c.get("dur"), DUR_DEF)))
                out["cpm"] = max(1, min(1000, num(c.get("cpm"), 15)))
                out["minwd"] = max(1, min(100000, num(c.get("minwd"), 50)))
    return out


def ads_for_link(link):
    n = link.get("a")
    if n is None:
        n = cfg_get().get("per_link", 1)
    n = max(0, min(MAX_ADS, num(n, 1)))
    if n == 0:
        return []
    on = [a for a in ads_all() if a.get("on")]
    return on[:n]


CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:Cairo,system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:#0b0b0d;color:#f2f2f4;line-height:1.85;min-height:100vh;
background-image:radial-gradient(circle at 50% -10%,rgba(245,197,66,.16),transparent 55%)}
.wrap{max-width:560px;margin:0 auto;padding:22px 16px 40px}
.top{display:flex;align-items:center;gap:10px;justify-content:center;margin-bottom:18px}
.top b{font-size:18px;color:#f5c542;letter-spacing:.3px}
.card{background:#141418;border:1px solid #2a2a31;border-radius:18px;padding:16px;margin:14px 0;box-shadow:0 6px 24px rgba(0,0,0,.45)}
.ad{display:block;text-decoration:none;color:inherit;position:relative;border-color:rgba(245,197,66,.45)}
.ad .tag{position:absolute;top:10px;left:10px;background:rgba(245,197,66,.15);color:#f5c542;font-size:11px;
border:1px solid rgba(245,197,66,.5);border-radius:999px;padding:1px 9px}
.ad img{width:100%;height:auto;max-height:none;object-fit:contain;border-radius:12px;display:block;margin-bottom:10px;background:#0b0b0d}
.ad video{width:100%;max-height:220px;border-radius:12px;display:block;margin-bottom:10px;background:#000}
.ad .advrow{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.skipbtn{display:inline-block;margin-top:10px;background:#1d1d23;color:#f5c542;border:1px solid #3a3a44;
font-weight:700;padding:9px 16px;border-radius:11px;font-size:14px;text-decoration:none}
.ad b{display:block;font-size:17px;color:#fff;margin:2px 0 4px}
.ad p{margin:0;color:#bdbdc6;font-size:14px}
.adbtn{display:inline-block;margin-top:10px;background:linear-gradient(135deg,#f5c542,#d9a520);color:#171410;
font-weight:800;padding:9px 16px;border-radius:11px;font-size:14px;text-decoration:none}
.callbtn{display:inline-block;margin-top:10px;background:#1d1d23;color:#f5c542;border:1px solid #3a3a44;
font-weight:700;padding:9px 16px;border-radius:11px;font-size:14px;text-decoration:none}
.go{text-align:center}
.dest{font-size:14px;color:#bdbdc6}
.dest b{color:#f5c542;word-break:break-all}
.bar{height:8px;background:#22222a;border-radius:99px;overflow:hidden;margin:12px 0 8px}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#f5c542,#ffdf7a);transition:width .95s linear}
.msg{font-size:14px;color:#9a9aa5;margin-bottom:10px}
.btn{display:block;background:linear-gradient(135deg,#f5c542,#d9a520);color:#171410;font-weight:900;font-size:17px;
padding:14px;border-radius:14px;text-decoration:none;box-shadow:0 6px 18px rgba(245,197,66,.22);text-align:center}
.foot{text-align:center;color:#6d6d78;font-size:12px;margin-top:18px}
.foot a{color:#8a8a96;text-decoration:none}
h1{font-size:22px;margin:6px 0 4px;color:#fff}
.small{font-size:13px;color:#9a9aa5}
"""


def yt_id(u):
    u = (u or "").strip()
    if not u:
        return ""
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", u):
        return u
    try:
        p = urllib.parse.urlparse(u if "//" in u else "https://" + u)
    except Exception:
        return ""
    h = (p.netloc or "").lower()
    if h.startswith("www."):
        h = h[4:]
    if h == "youtu.be":
        c = (p.path or "").strip("/").split("/")[0]
        return c if re.fullmatch(r"[A-Za-z0-9_-]{11}", c) else ""
    if h in ("youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com"):
        q = urllib.parse.parse_qs(p.query or "")
        v = (q.get("v") or [""])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", v or ""):
            return v
        m = re.match(r"^/(?:embed|shorts|live|v)/([A-Za-z0-9_-]{11})", p.path or "")
        if m:
            return m.group(1)
    return ""


def ad_dur(ad, dflt):
    d = num(ad.get("dur"), 0)
    if d <= 0:
        d = num(dflt, DUR_DEF)
    return max(DUR_MIN, min(DUR_MAX, d))


def _sig(code, i):
    secret = (os.environ.get("ADMIN_PASSWORD_V2") or os.environ.get("ADMIN_PASSWORD")
              or os.environ.get("BLOB_READ_WRITE_TOKEN") or "alrayan-links")
    return hmac.new(secret.encode(), ("%s|%d" % (code, i)).encode(), hashlib.sha256).hexdigest()[:24]


STEP_CSS = """
.steps{display:flex;align-items:center;justify-content:center;gap:10px;margin:0 0 10px;font-size:13px;color:#b9b9c4}
.steps b{color:#f5c542;font-weight:800}
.dots{display:flex;gap:5px}
.dots i{display:block;width:8px;height:8px;border-radius:99px;background:#2e2e37}
.dots i.on{background:#f5c542}
.ad .yt{position:relative;width:100%;padding-top:56.25%;border-radius:12px;overflow:hidden;background:#000;margin-bottom:10px}
.ad .yt iframe{position:absolute;top:0;left:0;width:100%;height:100%;border:0}
.ad img{max-height:44vh;object-fit:contain;margin-left:auto;margin-right:auto}
.ad video{max-height:46vh}
button.btn{width:100%;border:0;font-family:inherit;cursor:pointer;text-align:center}
button.btn[disabled]{opacity:.45;box-shadow:none;cursor:default}
.hintline{font-size:12px;color:#8a8a96;text-align:center;margin-top:10px}
"""


def ad_card(ad):
    img = str(ad.get("img") or "").strip()
    video = str(ad.get("video") or "").strip()
    yt = yt_id(str(ad.get("yt") or ""))
    link = str(ad.get("link") or "").strip()
    phone = str(ad.get("phone") or "").strip()
    title = str(ad.get("title") or "").strip()
    text = str(ad.get("text") or "").strip()
    ok_img = img.startswith(("http://", "https://", "data:image/", "/i/"))
    has_video = bool(video) and video.startswith(("http://", "https://", "/i/")) and bool(
        re.search(r"\.(mp4|webm|mov)(\?|$)", video.lower()))
    inner = '<span class="tag">إعلان</span>'
    if yt:
        inner += ('<div class="yt"><iframe src="https://www.youtube-nocookie.com/embed/%s'
                  '?autoplay=1&amp;mute=1&amp;playsinline=1&amp;rel=0&amp;loop=1&amp;playlist=%s" '
                  'allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen '
                  'title="إعلان"></iframe></div>') % (yt, yt)
    elif has_video:
        poster = ' poster="%s"' % html.escape(img, quote=True) if ok_img else ""
        inner += ('<video id="adv" src="%s"%s autoplay muted playsinline loop preload="auto" '
                  'disablepictureinpicture></video>') % (html.escape(video, quote=True), poster)
    elif ok_img:
        inner += '<img src="%s" alt="">' % html.escape(img, quote=True)
    if title:
        inner += "<b>%s</b>" % html.escape(title)
    if text:
        inner += "<p>%s</p>" % html.escape(text)
    if link.startswith(("http://", "https://")):
        inner += ('<div class="advrow"><a class="adbtn" href="%s" target="_blank" '
                  'rel="noopener noreferrer">زيارة الإعلان ←</a></div>') % html.escape(link, quote=True)
    wrap = '<div class="card ad">%s</div>' % inner
    if re.fullmatch(r"\+?[0-9][0-9\s\-]{6,19}", phone):
        wrap += ('<div style="text-align:center"><a class="callbtn" href="tel:%s">اتصل بنا</a></div>'
                 % html.escape(re.sub(r"[^0-9+]", "", phone)))
    return wrap


STEP_T = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b0b0d"><meta name="robots" content="noindex">
<title>الخطوة __I__ من __N__ | الريان لينك</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap">
<style>__CSS__</style></head><body><div class="wrap">
<div class="top"><b>الريان لينك</b></div>
<div class="steps"><b>الخطوة __I__ من __N__</b><span class="dots">__DOTS__</span></div>
__CARD__
<div class="card go">
<div class="msg" id="msg">الزرار هيفتح بعد __DUR__ ثانية</div>
<div class="bar"><i id="bar"></i></div>
<button class="btn" id="nx" disabled>__LBL__</button>
<div class="hintline">__NOTE__</div>
<noscript><a class="btn" href="__NXT__" style="margin-top:10px">__LBL__</a></noscript>
</div>
<div class="foot">لينك معمول على <a href="/">الريان لينك</a></div>
</div>
<script>
(function(){
var TOTAL=__TOTAL__,NXT=__NXTJ__,LBL=__LBLJ__,acc=0,last=performance.now(),run=!document.hidden,done=false;
var bar=document.getElementById("bar"),msg=document.getElementById("msg"),nx=document.getElementById("nx");
var v=document.getElementById("adv");
function bump(ms){if(ms>TOTAL){TOTAL=ms;}}
if(v){
  var f=function(){if(isFinite(v.duration)&&v.duration>0){bump(Math.ceil(v.duration*1000));}};
  v.addEventListener("loadedmetadata",f);v.addEventListener("durationchange",f);
  try{v.play();}catch(e){}
}
function tick(){
  var now=performance.now();
  if(run&&!done){acc+=now-last;}
  last=now;
  if(!done){
    var p=Math.min(1,acc/TOTAL);
    bar.style.width=Math.round(p*100)+"%";
    var left=Math.ceil((TOTAL-acc)/1000);
    if(left>0){msg.textContent="الزرار هيفتح بعد "+left+" ثانية";}
    if(acc>=TOTAL){done=true;nx.disabled=false;nx.textContent=LBL;msg.textContent="تقدر تكمّل دلوقتي";}
  }
  requestAnimationFrame(tick);
}
document.addEventListener("visibilitychange",function(){run=!document.hidden;last=performance.now();});
nx.addEventListener("click",function(e){e.preventDefault();if(nx.disabled)return;location.replace(NXT);});
requestAnimationFrame(tick);
})();
</script></body></html>"""


def page_step(code, ads, i):
    n = len(ads)
    ad = ads[i] if 0 <= i < n else {}
    card = ad_card(ad)
    dur = ad_dur(ad, cfg_get().get("dur", DUR_DEF))
    if i + 1 < n:
        nxt = "/l/%s/%d?s=%s" % (code, i + 1, _sig(code, i + 1))
        lbl = "الخطوة التالية ←"
        note = "بعد الخطوة دي فيه إعلان تاني، وبعد آخر إعلان هيتفتح اللينك."
    else:
        nxt = "/l/%s/go?s=%s" % (code, _sig(code, n))
        lbl = "فتح اللينك ←"
        note = "دي آخر خطوة، وبعدها هتتحول على اللينك الأصلي."
    dots = "".join('<i class="%s"></i>' % ("on" if k <= i else "") for k in range(n))
    return (STEP_T.replace("__CSS__", CSS + STEP_CSS)
            .replace("__CARD__", card)
            .replace("__DOTS__", dots)
            .replace("__I__", str(i + 1))
            .replace("__N__", str(n))
            .replace("__DUR__", str(dur))
            .replace("__LBL__", lbl)
            .replace("__NOTE__", note)
            .replace("__NXT__", html.escape(nxt, quote=True))
            .replace("__NXTJ__", json.dumps(nxt))
            .replace("__LBLJ__", json.dumps(lbl, ensure_ascii=False))
            .replace("__TOTAL__", str(dur * 1000)))


PUB_SESS_TTL = 30 * 86400


def _counter(key):
    try:
        r = kv(["GET", key])
        return num(r[0].get("result") if r else 0)
    except Exception:
        return 0


def _pub_put(rec):
    kv(["SET", "pub:" + rec["id"], json.dumps(rec, ensure_ascii=False)])


def _pub_get(pid):
    if not pid:
        return None
    try:
        r = kv(["GET", "pub:" + pid])
        raw = r[0].get("result") if r else None
        d = json.loads(raw) if raw else None
        return d if isinstance(d, dict) and d.get("id") else None
    except Exception:
        return None


def _pub_by_phone(ph):
    try:
        r = kv(["GET", "pubph:" + ph])
        pid = r[0].get("result") if r else None
        return _pub_get(str(pid)) if pid else None
    except Exception:
        return None


def _pub_pw_ok(rec, pw):
    try:
        salt, h = str(rec.get("pw") or "").split("$", 1)
    except Exception:
        return False
    return hmac.compare_digest(pw_hash(pw, salt).split("$", 1)[1].encode(), h.encode())


def _pub_of(handler):
    tok = _cookie(handler.headers, "pz")
    if not tok or not re.fullmatch(r"[a-f0-9]{16,64}", tok):
        return None
    try:
        r = kv(["GET", "psess:" + tok])
        pid = r[0].get("result") if r else None
        if not pid:
            return None
        kv(["EXPIRE", "psess:" + tok, str(PUB_SESS_TTL)])
    except Exception:
        return None
    return _pub_get(str(pid))


def _pub_new_session(handler, pid):
    tok = secrets.token_hex(16)
    kv(["SET", "psess:" + tok, pid], ["EXPIRE", "psess:" + tok, str(PUB_SESS_TTL)])
    handler._setc = getattr(handler, "_setc", [])
    handler._setc.append(("pz=%s; Max-Age=%d; Path=/; HttpOnly; SameSite=Lax" % (tok, PUB_SESS_TTL), 0))


def _pub_clear_session(handler):
    tok = _cookie(handler.headers, "pz")
    if tok:
        try:
            kv(["DEL", "psess:" + tok])
        except Exception:
            pass
    handler._setc = getattr(handler, "_setc", [])
    handler._setc.append(("pz=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax", 0))


def _wd_all():
    try:
        r = kv(["GET", "wdall"])
        raw = r[0].get("result") if r else None
        ids = json.loads(raw) if raw else []
    except Exception:
        ids = []
    if not isinstance(ids, list):
        ids = []
    out = []
    for wid in ids[-400:]:
        try:
            r2 = kv(["GET", "wd:" + str(wid)])
            raw2 = r2[0].get("result") if r2 else None
            d = json.loads(raw2) if raw2 else None
            if isinstance(d, dict) and d.get("id"):
                out.append(d)
        except Exception:
            continue
    return out


def _pub_summary(pub, host=""):
    m = cfg_get()
    links = []
    visits = 0
    for rec in link_list():
        if str(rec.get("o") or "") != str(pub.get("id")):
            continue
        code = str(rec.get("code") or "")
        v = _counter("vok:" + code)
        visits += v
        links.append({"code": code, "u": rec.get("u", ""), "visits": v,
                      "short": (host.rstrip("/") + "/l/" + code) if host else ("/l/" + code),
                      "earn": round(v * m["cpm"] / 1000.0, 2)})
    links.sort(key=lambda x: -x["visits"])
    earn = round(visits * m["cpm"] / 1000.0, 2)
    wds = [w for w in _wd_all() if str(w.get("pub")) == str(pub.get("id"))]
    held = sum(num(w.get("amount"), 0) for w in wds if str(w.get("status")) in ("pending", "paid"))
    wds.sort(key=lambda x: -num(x.get("t"), 0))
    return {"ok": True, "name": pub.get("name", ""), "phone": pub.get("ph", ""),
            "cpm": m["cpm"], "minwd": m["minwd"], "visits": visits, "links": links,
            "earn": earn, "balance": round(earn - held, 2),
            "wds": [{"amount": w.get("amount"), "status": w.get("status"),
                     "phone": w.get("phone"), "name": w.get("accname") or w.get("name"),
                     "when": time.strftime("%Y-%m-%d", time.localtime(num(w.get("t"), 0)))}
                    for w in wds[:20]]}


def _clean_phone(v):
    return re.sub(r"[^0-9]", "", str(v or ""))[:15]


def _phone_ok(ph):
    return bool(re.fullmatch(r"01[0125][0-9]{8}", ph))


def page_msg(title, text, btn="الرئيسية", href="/"):
    return """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b0b0d"><meta name="robots" content="noindex">
<title>%s | الريان لينك</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap">
<style>%s</style></head><body><div class="wrap">
<div class="top"><b>الريان لينك</b></div>
<div class="card" style="text-align:center">
<h1>%s</h1><p class="small">%s</p>
<a class="btn" href="%s">%s</a>
</div></div></body></html>""" % (html.escape(title), CSS, html.escape(title), html.escape(text), href, btn)


class handler(BaseHTTPRequestHandler):
    def _out(self, code, body, ctype="text/html; charset=utf-8"):
        try:
            flush_store()
        except Exception:
            pass
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(b)))
        for ck in (getattr(self, "_setc", None) or []):
            self.send_header("Set-Cookie", ck[0])
        self._setc = []
        self.end_headers()
        self.wfile.write(b)

    def _json(self, obj, code=200):
        self._out(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def do_GET(self):
        try:
            return self._get_impl()
        except StoreDown:
            return self._out(503, page_msg("الموقع مش قادر يوصل للبيانات دلوقتي",
                                           "في مشكلة مؤقتة في التخزين. جرّب تاني بعد دقيقة."))

    def do_POST(self):
        try:
            return self._post_impl()
        except StoreDown:
            return self._json({"error": "الخدمة مش متاحة دلوقتي، جرب تاني بعد دقيقة"}, 503)

    def _get_impl(self):
        _store_begin()
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path in ("/", "/index.html", "/links"):
            return self._out(200, INDEX_HTML)
        if path in ("/admin", "/admin.html"):
            return self._out(200, ADMIN_HTML)
        if path in ("/join", "/login", "/me"):
            return self._out(200, PUB_HTML)
        if path.startswith("/i/"):
            name = path[3:]
            if re.match(r"^ads/[a-f0-9]{6,32}\.(jpg|png|mp4|webm)$", name) and has_blob():
                data, ctype = _blob_fetch(name)
                if data:
                    b = data
                    self.send_response(200)
                    self.send_header("Content-Type", ctype or "image/jpeg")
                    self.send_header("Cache-Control", "public, max-age=31536000, immutable")
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                    return
            return self._out(404, page_msg("مفيش حاجة هنا", ""))
        q = urllib.parse.parse_qs(parsed.query)
        page = (q.get("page") or [""])[0].strip()
        if page == "admin":
            return self._out(200, ADMIN_HTML)
        if page == "home":
            return self._out(200, INDEX_HTML)
        code = (q.get("code") or [""])[0].strip()
        sub = ""
        if not code and path.startswith("/l/"):
            seg = path[3:].split("/")
            code = seg[0].strip()
            sub = seg[1].strip() if len(seg) > 1 else ""
        if not GET_RE.match(code or ""):
            return self._out(404, page_msg("اللينك ده مش موجود", "يمكن اللينك اتكتب غلط، أو صاحبه مسحه."))
        link = None
        visitor = ""
        _blocked_reason = ""
        if has_kv():
            link = link_get(code)
            if link and not sub:
                try:
                    _c, _r, visitor = record_visit(self, code)
                    if not _c:
                        _blocked_reason = _r
                except Exception:
                    pass
        else:
            u = unpack(code)
            link = {"u": u} if u else None
        if not link:
            return self._out(404, page_msg("اللينك ده مش موجود", "يمكن اللينك اتكتب غلط، أو صاحبه مسحه."))
        target = clean_url(link.get("u"))
        if not target:
            return self._out(404, page_msg("اللينك ده مش موجود", "يمكن اللينك اتكتب غلط، أو صاحبه مسحه."))
        ads = ads_for_link(link)
        if sub == "go":
            if not ads or (q.get("s") or [""])[0] != _sig(code, len(ads)):
                return self._redirect("/l/" + code)
            return self._redirect(target)
        if not ads:
            return self._redirect(target)
        if sub.isdigit():
            i = int(sub)
            if i < 1 or i >= len(ads) or (q.get("s") or [""])[0] != _sig(code, i):
                return self._redirect("/l/" + code)
        else:
            i = 0
        body = page_step(code, ads, i)
        b = body.encode("utf-8")
        flush_store()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if visitor:
            self.send_header("Set-Cookie", "vz=%s; Max-Age=31536000; Path=/; SameSite=Lax" % visitor)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _redirect(self, url, code=302):
        try:
            flush_store()
        except Exception:
            pass
        loc = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~-._")
        self.send_response(code)
        self.send_header("Location", loc)
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _upload_video(self, ctype):
        try:
            n = int(self.headers.get("Content-Length", 0))
        except Exception:
            n = 0
        if n <= 0:
            return self._json({"error": "مفيش فيديو"}, 400)
        if n > 4300000:
            return self._json({"error": "الفيديو كبير أوي، أقصى حجم ٤ ميجا"}, 413)
        pw = str(self.headers.get("X-Adm-Pw") or "")
        adm = os.environ.get("ADMIN_PASSWORD_V2") or os.environ.get("ADMIN_PASSWORD", "")
        ok = pw_check(pw)
        if ok is None:
            ok = bool(adm) and hmac.compare_digest(pw.encode(), adm.encode())
        if not ok:
            return self._json({"error": "كلمة السر غلط"}, 401)
        raw = self.rfile.read(n)
        if not raw:
            return self._json({"error": "مفيش فيديو"}, 400)
        ext = "webm" if "webm" in ctype else "mp4"
        name = "ads/%s.%s" % (secrets.token_hex(6), ext)
        try:
            _blob_put(name, raw, "video/" + ext)
        except Exception:
            return self._json({"error": "مقدرتش أرفع الفيديو، جرب تاني"}, 500)
        return self._json({"ok": True, "url": "/i/" + name})

    def _pw_ok(self, pw):
        if pw_check(pw):
            return True
        adm = os.environ.get("ADMIN_PASSWORD_V2") or os.environ.get("ADMIN_PASSWORD", "")
        return bool(adm) and hmac.compare_digest(pw.encode(), adm.encode())

    def _upload_part(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
        except Exception:
            n = 0
        if n <= 0:
            return self._json({"error": "الجزء فاضي"}, 400)
        if n > 4300000:
            return self._json({"error": "الجزء كبير أوي"}, 413)
        raw = self.rfile.read(n)
        if not self._pw_ok(str(self.headers.get("X-Adm-Pw") or "")):
            return self._json({"error": "كلمة السر غلط"}, 401)
        sid = str(self.headers.get("X-Sid") or "")
        if not re.fullmatch(r"[a-f0-9]{8,32}", sid):
            return self._json({"error": "جلسة غير صالحة"}, 400)
        try:
            idx = int(str(self.headers.get("X-Part") or ""))
        except Exception:
            return self._json({"error": "رقم جزء غلط"}, 400)
        if idx < 0 or idx > 39:
            return self._json({"error": "رقم جزء غلط"}, 400)
        if len(raw) != n:
            return self._json({"error": "الجزء مش كامل"}, 400)
        try:
            _blob_put("tmp/%s/%04d.bin" % (sid, idx), raw, "application/octet-stream")
        except Exception:
            return self._json({"error": "مقدرتش أرفع الجزء، جرب تاني"}, 500)
        return self._json({"ok": True, "n": idx})

    def _api_pub(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}") if 0 < n < 900000 else {}
            if not isinstance(body, dict):
                body = {}
        except Exception:
            return self._json({"error": "طلب غير صالح"}, 400)
        act = str(body.get("action") or "")
        if not has_kv() and not has_blob() and not has_d1():
            return self._json({"error": "الخدمة مش متظبطة دلوقتي، جرب بعد شوية"}, 503)
        host = "https://" + (self.headers.get("Host") or "alrayan-links.vercel.app")

        if act == "signup":
            name = " ".join(str(body.get("name") or "").split())[:40]
            ph = _clean_phone(body.get("phone"))
            pw = str(body.get("password") or "")
            if len(name) < 2:
                return self._json({"error": "اكتب اسمك"}, 400)
            if not _phone_ok(ph):
                return self._json({"error": "رقم الموبايل لازم يكون 11 رقم ويبدأ بـ 010 أو 011 أو 012 أو 015"}, 400)
            if len(pw) < 6:
                return self._json({"error": "كلمة السر 6 حروف على الأقل"}, 400)
            if _pub_by_phone(ph):
                return self._json({"error": "الرقم ده متسجل قبل كده، جرّب تدخل"}, 409)
            rec = {"id": secrets.token_hex(6), "name": name, "ph": ph,
                   "pw": pw_hash(pw), "t": int(time.time()), "on": True}
            _pub_put(rec)
            kv(["SET", "pubph:" + ph, rec["id"]])
            _pub_new_session(self, rec["id"])
            return self._json(_pub_summary(rec, host))

        if act == "login":
            ph = _clean_phone(body.get("phone"))
            pw = str(body.get("password") or "")
            rec = _pub_by_phone(ph)
            if not rec or not _pub_pw_ok(rec, pw):
                return self._json({"error": "الرقم أو كلمة السر غلط"}, 401)
            _pub_new_session(self, rec["id"])
            return self._json(_pub_summary(rec, host))

        if act == "logout":
            _pub_clear_session(self)
            return self._json({"ok": True})

        pub = _pub_of(self)
        if not pub:
            return self._json({"error": "مش مسجل دخول"}, 401)

        if act == "me":
            return self._json(_pub_summary(pub, host))

        if act == "link_new":
            url = clean_url(body.get("url"))
            if not url:
                return self._json({"error": "اكتب لينك صحيح يبدأ بـ http أو https"}, 400)
            want = str(body.get("name") or "").strip()
            if want and not CODE_RE.match(want):
                return self._json({"error": "الاسم المختصر من 3 لـ 40 حرف إنجليزي أو رقم"}, 400)
            if want and want.lower() in RESERVED:
                return self._json({"error": "الاسم ده محجوز، اختار اسم تاني"}, 409)
            if want and link_get(want) is not None:
                return self._json({"error": "الاسم ده مستخدم قبل كده"}, 409)
            code = want
            if not code:
                for _ in range(8):
                    c = "".join(secrets.choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(6))
                    if link_get(c) is None:
                        code = c
                        break
            if not code:
                return self._json({"error": "معرفتش أعمل لينك، جرب تاني"}, 500)
            rec = {"u": url, "t": int(time.time()), "v": 0, "o": pub["id"]}
            try:
                link_put(code, rec)
            except Exception:
                return self._json({"error": "معرفتش أعمل لينك، جرب تاني"}, 500)
            return self._json({"ok": True, "code": code, "short": host + "/l/" + code})

        if act == "wd_new":
            m = cfg_get()
            amt = round(num(body.get("amount"), 0), 2)
            ph = _clean_phone(body.get("phone"))
            nm = " ".join(str(body.get("name") or "").split())[:40]
            if amt <= 0:
                return self._json({"error": "اكتب المبلغ"}, 400)
            if amt < m["minwd"]:
                return self._json({"error": "أقل مبلغ سحب %s جنيه" % m["minwd"]}, 400)
            if not _phone_ok(ph):
                return self._json({"error": "رقم فودافون كاش لازم يكون 11 رقم ويبدأ بـ 010/011/012/015"}, 400)
            if len(nm) < 3:
                return self._json({"error": "اكتب الاسم المسجل على المحفظة"}, 400)
            if any(str(w.get("pub")) == str(pub["id"]) and str(w.get("status")) == "pending" for w in _wd_all()):
                return self._json({"error": "فيه طلب قيد المراجعة، استنى لما يتحول"}, 409)
            s = _pub_summary(pub, host)
            if amt > float(s.get("balance") or 0) + 0.001:
                return self._json({"error": "المبلغ أكبر من رصيدك (%s جنيه)" % s.get("balance")}, 400)
            wid = secrets.token_hex(5)
            wd = {"id": wid, "pub": pub["id"], "name": pub.get("name", ""), "accname": nm,
                  "amount": amt, "phone": ph, "t": int(time.time()), "status": "pending"}
            kv(["SET", "wd:" + wid, json.dumps(wd, ensure_ascii=False)])
            try:
                r = kv(["GET", "wdall"])
                raw = r[0].get("result") if r else None
                ids = json.loads(raw) if raw else []
                if not isinstance(ids, list):
                    ids = []
                ids.append(wid)
                kv(["SET", "wdall", json.dumps(ids[-400:])])
            except Exception:
                pass
            return self._json({"ok": True, "id": wid})

        return self._json({"error": "طلب غير معروف"}, 400)

    def _post_impl(self):
        _store_begin()
        if urllib.parse.urlparse(self.path).path.rstrip("/") == "/api/pub":
            return self._api_pub()
        ctype0 = (self.headers.get("Content-Type") or "").lower()
        if ctype0.startswith("application/octet-stream"):
            return self._upload_part()
        if ctype0.startswith("video/"):
            return self._upload_video(ctype0)
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}") if 0 < n < 900000 else {}
            if not isinstance(body, dict):
                body = {}
        except Exception:
            return self._json({"error": "طلب غير صالح"}, 400)
        act = str(body.get("action", "create"))
        ip = (self.headers.get("X-Real-Ip") or self.headers.get("X-Forwarded-For", "x").split(",")[0]).strip()[:45]

        if act == "create":
            url = clean_url(body.get("url"))
            if not url:
                return self._json({"error": "اكتب لينك صحيح يبدأ بـ http أو https"}, 400)
            want = str(body.get("name", "")).strip()
            if want and not CODE_RE.match(want):
                return self._json({"error": "الاسم لازم يكون من 3 لـ 40 حرف إنجليزي أو رقم"}, 400)
            if want and want.lower() in RESERVED:
                return self._json({"error": "الاسم ده محجوز، اختار اسم تاني"}, 409)
            a = None  # عدد الإعلانات لكل لينك بيتحدد من لوحة الإدارة بس
            if not has_kv():
                packed = pack(url)
                if len(packed) > 1200:
                    return self._json({"error": "اللينك ده طويل شوية، جرب لينك أقصر"}, 400)
                return self._json({"ok": True, "code": packed, "u": url, "temp": True})
            hour = time.strftime("%Y%m%d%H", time.gmtime())
            key = "rl:%s:%s" % (ip, hour)
            r = kv(["INCR", key], ["EXPIRE", key, "3700"])
            try:
                if int(r[0].get("result")) > RATE_PER_HOUR:
                    return self._json({"error": "عملت لينكات كتير في وقت قصير، استنى شوية وجرب تاني"}, 429)
            except Exception:
                pass
            rec = {"u": url, "t": int(time.time())}
            if a is not None:
                rec["a"] = a
            rec.setdefault("v", 0)
            if want:
                if link_get(want) is not None:
                    return self._json({"error": "الاسم ده مستخدم قبل كده، اختار اسم تاني"}, 409)
                try:
                    link_put(want, rec)
                except Exception:
                    return self._json({"error": "معرفتش أعمل اللينك، جرب تاني"}, 500)
                return self._json({"ok": True, "code": want, "u": url})
            for _ in range(8):
                c = "".join(secrets.choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(6))
                if link_get(c) is not None:
                    continue
                try:
                    link_put(c, rec)
                except Exception:
                    continue
                return self._json({"ok": True, "code": c, "u": url})
            return self._json({"error": "معرفتش أعمل اللينك، جرب تاني"}, 500)

        pw = str(body.get("password", ""))
        adm = os.environ.get("ADMIN_PASSWORD_V2") or os.environ.get("ADMIN_PASSWORD", "")
        ok = pw_check(pw)
        if ok is None:
            if not adm:
                return self._json({"error": "لوحة الإدارة مش متظبطة"}, 503)
            ok = hmac.compare_digest(pw.encode(), adm.encode())
        f = kv(["GET", "al:fail"])
        try:
            if f and num(f[0].get("result")) >= 10:
                return self._json({"error": "محاولات كتير، استنى ربع ساعة"}, 429)
        except Exception:
            pass
        if not ok:
            kv(["INCR", "al:fail"], ["EXPIRE", "al:fail", "900"])
            return self._json({"error": "كلمة السر غلط"}, 401)
        kv(["DEL", "al:fail"])

        if act == "login":
            add_owner_ip(_ip_of(self.headers))
            return self._json({"ok": True, "storage": has_kv(), "has_pw": pw_check(pw) is not None})

        if act == "visits":
            def g(k):
                r = kv(["GET", k])
                return num(r[0].get("result") if r else 0)
            r = kv(["GET", "vlog"])
            raw = r[0].get("result") if r else None
            try:
                log = json.loads(raw) if raw else []
            except Exception:
                log = []
            counts = {}
            for x in log:
                k = x.get("r") or ("ok" if x.get("k") else "?")
                counts[k] = counts.get(k, 0) + 1
            return self._json({"ok": True, "total": g("vtot"), "counts": counts, "log": log[-200:]})

        if act == "diag":
            info = {}
            try:
                vs = _state_versions()
                b = vs[0] if vs else {}
                info = {"found": bool(vs), "size": b.get("size"), "uploaded": b.get("uploadedAt"),
                        "versions": len(vs)}
            except Exception as e:
                info = {"error": str(e)[:150]}
            return self._json({"ok": True, "state": info, "variant": _BLOB_VARIANT})

        if act == "del_img":
            name = str(body.get("name", ""))
            if not re.match(r"^ads/[a-f0-9]{6,32}\.(jpg|png)$", name):
                return self._json({"error": "اسم غير صالح"}, 400)
            return self._json({"ok": _blob_delete(name)})

        if act == "set_pw":
            new = str(body.get("new", ""))
            if len(new) < 6:
                return self._json({"error": "كلمة السر الجديدة لازم تكون 6 حروف على الأقل"}, 400)
            if len(new) > 200:
                return self._json({"error": "كلمة السر طويلة أوي"}, 400)
            kv(["SET", "pw_hash", pw_hash(new)])
            return self._json({"ok": True})

        if act == "upload":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            data = str(body.get("data", ""))
            if not data.startswith("data:image/"):
                return self._json({"error": "صورة غير صالحة"}, 400)
            head, _, b64 = data.partition(",")
            try:
                raw = base64.b64decode(b64)
            except Exception:
                return self._json({"error": "صورة غير صالحة"}, 400)
            if len(raw) > 2500000:
                return self._json({"error": "الصورة كبيرة أوي، جرب صورة أصغر"}, 400)
            ext = "png" if "png" in head else "jpg"
            name = "ads/%s.%s" % (secrets.token_hex(6), ext)
            try:
                _o, vi = _blob_put(name, raw, "image/" + ("png" if ext == "png" else "jpeg"))
            except Exception:
                return self._json({"error": "مقدرتش أرفع الصورة، جرب تاني"}, 500)
            return self._json({"ok": True, "url": "/i/" + name})

        if act == "get_ad":
            return self._json({"ok": True, "ads": ads_all(), "cfg": cfg_get()})

        if act == "save_ad":
            if not has_kv():
                return self._json({"error": "التخزين لسه مش متظبط، الإعلانات مش هتتحفظ"}, 503)
            a = body.get("ad") or {}
            if not isinstance(a, dict):
                return self._json({"error": "بيانات غير صالحة"}, 400)
            out = {
                "id": str(a.get("id") or "")[:40],
                "title": str(a.get("title", ""))[:80],
                "text": str(a.get("text", ""))[:300],
                "img": str(a.get("img", ""))[:400000],
                "link": str(a.get("link", ""))[:400],
                "video": str(a.get("video", ""))[:400] if str(a.get("video", "")).startswith(
                    ("http://", "https://", "/i/")) else "",
                "phone": str(a.get("phone", ""))[:30],
                "on": bool(a.get("on", True)),
                "dur": max(0, min(DUR_MAX, num(a.get("dur"), 0))),
                "yt": "",
            }
            yt_raw = str(a.get("yt", "") or "").strip()[:300]
            if yt_raw:
                yid = yt_id(yt_raw)
                if not yid:
                    return self._json({"error": "لينك اليوتيوب مش مفهوم، الصق لينك الفيديو نفسه"}, 400)
                out["yt"] = yid
                out["video"] = ""
            if out["link"] and not out["link"].startswith(("http://", "https://")):
                out["link"] = "https://" + out["link"]
            if out["img"].startswith("https:///i/"):
                out["img"] = out["img"][8:]
            elif out["img"] and not out["img"].startswith(("http://", "https://", "data:image/", "/i/")):
                out["img"] = "https://" + out["img"]
            lst = ads_all()
            if not out["id"]:
                out["id"] = secrets.token_hex(4)
                lst.append(out)
            else:
                found = False
                for i, x in enumerate(lst):
                    if str(x.get("id")) == out["id"]:
                        lst[i] = out
                        found = True
                        break
                if not found:
                    lst.append(out)
            kv(["SET", "ads", json.dumps(lst, ensure_ascii=False)])
            return self._json({"ok": True, "id": out["id"]})

        if act == "del_ad":
            if not has_kv():
                return self._json({"error": "التخزين لسه مش متظبط"}, 503)
            aid = str(body.get("id", ""))
            for x in ads_all():
                if str(x.get("id")) == aid and str(x.get("img", "")).startswith("/i/ads/"):
                    _blob_delete(str(x["img"])[3:])
            lst = [x for x in ads_all() if str(x.get("id")) != aid]
            kv(["SET", "ads", json.dumps(lst, ensure_ascii=False)])
            return self._json({"ok": True})

        if act == "move_ad":
            if not has_kv():
                return self._json({"error": "التخزين لسه مش متظبط"}, 503)
            aid = str(body.get("id", ""))
            up = str(body.get("dir", "up")) == "up"
            lst = ads_all()
            idx = next((i for i, x in enumerate(lst) if str(x.get("id")) == aid), -1)
            if idx < 0:
                return self._json({"error": "الإعلان مش موجود"}, 404)
            j = idx - 1 if up else idx + 1
            if 0 <= j < len(lst):
                lst[idx], lst[j] = lst[j], lst[idx]
                kv(["SET", "ads", json.dumps(lst, ensure_ascii=False)])
            return self._json({"ok": True})

        if act == "set_cfg":
            if not has_kv():
                return self._json({"error": "التخزين لسه مش متظبط"}, 503)
            cur = cfg_get()
            per = max(0, min(MAX_ADS, num(body.get("per_link"), cur.get("per_link", 1))))
            dur = body.get("dur", cur.get("dur", DUR_DEF))
            dur = max(DUR_MIN, min(DUR_MAX, num(dur, DUR_DEF)))
            kv(["SET", "cfg", json.dumps({"per_link": per, "dur": dur,
                                          "cpm": cur.get("cpm", 15), "minwd": cur.get("minwd", 50)})])
            return self._json({"ok": True, "cfg": {"per_link": per, "dur": dur,
                                                   "cpm": cur.get("cpm", 15), "minwd": cur.get("minwd", 50)}})

        if act == "set_link_ads":
            if not has_kv():
                return self._json({"error": "التخزين لسه مش متظبط"}, 503)
            code = str(body.get("code", "")).strip()
            if not CODE_RE.match(code):
                return self._json({"error": "اسم غير صالح"}, 400)
            rec = link_get(code)
            if not rec:
                return self._json({"error": "اللينك مش موجود"}, 404)
            v = str(body.get("ads", "")).strip()
            if v == "":
                rec.pop("a", None)
            else:
                rec["a"] = max(0, min(MAX_ADS, num(v, 1)))
            try:
                link_put(code, rec)
            except Exception:
                return self._json({"error": "مقدرتش أحفظ التعديل، جرب تاني"}, 500)
            return self._json({"ok": True})

        if act == "repair":
            vs = _state_versions()
            best = None
            best_score = -1
            for b in vs:
                d = _blob_json_of(b.get("url"))
                if not isinstance(d, dict):
                    continue
                kvd = d.get("kv") or {}
                score = len(kvd)
                try:
                    score += len(json.loads(kvd.get("ads") or "[]")) * 10
                except Exception:
                    pass
                if score > best_score:
                    best_score = score
                    best = d
            cur = _blob_read()
            cur_score = -1
            if isinstance(cur, dict):
                cur_score = len(cur.get("kv") or {})
                try:
                    cur_score += len(json.loads((cur.get("kv") or {}).get("ads") or "[]")) * 10
                except Exception:
                    pass
            if best is None or best_score <= cur_score:
                return self._json({"ok": True, "restored": False, "score": cur_score,
                                   "versions": len(vs)})
            _BLOB["doc"] = best
            _BLOB["ok"] = True
            _BLOB["dirty"] = True
            flush_store()
            return self._json({"ok": True, "restored": True, "score": best_score,
                               "versions": len(vs)})

        if act == "vidtok":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            size = num(body.get("size"), 0)
            if size <= 0:
                return self._json({"error": "ملف غير صالح"}, 400)
            if size > VID_MAX:
                return self._json({"error": "الفيديو أكبر من ٥٠ ميجا. ارفعه على يوتيوب (غير مدرج) وحط اللينك هنا."}, 413)
            ct = str(body.get("type") or "video/mp4").lower().split(";")[0].strip()
            if ct not in ("video/mp4", "video/webm", "video/quicktime"):
                ct = "video/mp4"
            ext = "webm" if ct == "video/webm" else "mp4"
            path = "ads/%s.%s" % (secrets.token_hex(8), ext)
            tok = blob_token()
            parts = tok.split("_")
            store_id = parts[3] if len(parts) > 3 else ""
            if not store_id:
                return self._json({"error": "إعداد التخزين ناقص"}, 500)
            payload = {"pathname": path,
                       "validUntil": int(time.time() * 1000) + 3600000,
                       "maximumSizeInBytes": VID_MAX,
                       "allowedContentTypes": [ct],
                       "addRandomSuffix": False,
                       "allowOverwrite": False}
            pb = base64.b64encode(json.dumps(payload).encode()).decode()
            sg = hmac.new(tok.encode(), pb.encode(), hashlib.sha256).hexdigest()
            inner = base64.b64encode(("%s.%s" % (sg, pb)).encode()).decode()
            return self._json({"ok": True, "pathname": path, "ctype": ct,
                               "token": "vercel_blob_client_%s_%s" % (store_id, inner),
                               "url": "/i/" + path, "base": _blob_base()})

        if act == "seed_ads":
            if not has_kv():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            cur = ads_all()
            if len(cur) > 1:
                return self._json({"error": "فيه إعلانات موجودة بالفعل", "count": len(cur)}, 409)
            seed = [
                {"title": "الريان AI",
                 "text": "الناس كلها سابت البرامج الغالية ومسكت في الريان AI",
                 "img": "/i/ads/25102300a5cf.jpg", "link": "https://alrayan-ai.vercel.app"},
                {"title": "الريان AI — كل الأدوات.",
                 "text": "ذكاء اصطناعي بالمصري، اسأل واعمل وانشر من موبايلك.",
                 "img": "/i/ads/895f158f867d.jpg", "link": "https://alrayan-ai.vercel.app"},
                {"title": "الريان AI على موبايلك.",
                 "text": "نزّل التطبيق وابدأ من موبايلك.",
                 "img": "/i/ads/de6a274dc3cc.jpg", "link": "https://alrayan-ai.vercel.app"},
                {"title": "ريان AI ضد Meta AI.",
                 "text": "مقارنة كاملة بالحقائق.",
                 "img": "/i/ads/3661651c4d0f.jpg", "link": "https://alrayan-ai.vercel.app"},
                {"title": "صاحب القرآن",
                 "text": "رفيقك في رحلتك مع القرآن الكريم",
                 "img": "/i/ads/302792b947f9.jpg", "link": ""},
                {"title": "البوت الجديد",
                 "text": "",
                 "img": "/i/ads/533ad7d2db1f.jpg", "link": ""},
            ]
            lst = list(cur)
            for a in seed:
                lst.append({"id": secrets.token_hex(4), "title": a["title"], "text": a["text"],
                            "img": a["img"], "video": "", "yt": "", "link": a["link"],
                            "phone": "", "on": True, "dur": 0})
            kv(["SET", "ads", json.dumps(lst, ensure_ascii=False)])
            return self._json({"ok": True, "count": len(lst)})

        if act == "media":
            files = []
            for b in _blob_list("ads/"):
                files.append({"n": b.get("pathname"), "s": num(b.get("size"))})
            return self._json({"ok": True, "files": files})

        if act == "storage":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            now = int(time.time())
            cached = None
            if not body.get("force"):
                r = kv(["GET", "stm"])
                raw = r[0].get("result") if r else None
                if raw:
                    try:
                        c = json.loads(raw)
                        if isinstance(c, dict) and now - num(c.get("t")) < 300:
                            cached = c
                    except Exception:
                        cached = None
            if cached is None:
                used = 0
                count = 0
                cursor = ""
                for _ in range(8):
                    u = _blob_base() + "?limit=1000"
                    if cursor:
                        u += "&cursor=" + urllib.parse.quote(cursor)
                    try:
                        req = urllib.request.Request(u, headers=_blob_auth())
                        with urllib.request.urlopen(req, timeout=12) as rr:
                            j = json.loads(rr.read() or b"{}")
                    except Exception:
                        return self._json({"error": "مقدرتش أقرا مساحة التخزين"}, 500)
                    for b in j.get("blobs") or []:
                        used += num(b.get("size"))
                        count += 1
                    cursor = str(j.get("cursor") or "")
                    if not cursor:
                        break
                cached = {"t": now, "used": used, "count": count}
                kv(["SET", "stm", json.dumps(cached)])
            used = num(cached.get("used"))
            return self._json({"ok": True, "used": used, "count": num(cached.get("count")),
                               "limit": STORE_LIMIT,
                               "pct": round(used * 100.0 / STORE_LIMIT, 1)})

        if act == "net":
            r = kv(["GET", "wl"])
            raw = r[0].get("result") if r else None
            try:
                wl = json.loads(raw) if raw else {}
            except Exception:
                wl = {}
            if not isinstance(wl, dict):
                wl = {}
            return self._json({"ok": True,
                               "ips": [str(x) for x in (wl.get("ips") or [])],
                               "as": [str(x) for x in (wl.get("as") or [])],
                               "owner": _owner_ips()})

        if act == "net_add":
            ip = str(body.get("ip", "")).strip()
            asn = str(body.get("as", "")).strip().upper()
            if not ip and not asn:
                return self._json({"error": "اكتب IP الأول"}, 400)
            if ip and not re.fullmatch(r"[0-9a-fA-F:.]{3,45}", ip):
                return self._json({"error": "شكل الـIP غلط"}, 400)
            if asn and not re.fullmatch(r"[A-Z0-9]{2,12}", asn):
                return self._json({"error": "شكل الـASN غلط"}, 400)
            r = kv(["GET", "wl"])
            raw = r[0].get("result") if r else None
            try:
                wl = json.loads(raw) if raw else {}
            except Exception:
                wl = {}
            if not isinstance(wl, dict):
                wl = {}
            ips = [str(x) for x in (wl.get("ips") or [])]
            asl = [str(x) for x in (wl.get("as") or [])]
            if ip and ip not in ips:
                ips.append(ip)
            if asn and asn not in asl:
                asl.append(asn)
            kv(["SET", "wl", json.dumps({"ips": ips[-50:], "as": asl[-50:]})])
            return self._json({"ok": True})

        if act == "net_del":
            ip = str(body.get("ip", "")).strip()
            asn = str(body.get("as", "")).strip().upper()
            r = kv(["GET", "wl"])
            raw = r[0].get("result") if r else None
            try:
                wl = json.loads(raw) if raw else {}
            except Exception:
                wl = {}
            if not isinstance(wl, dict):
                wl = {}
            ips = [x for x in [str(y) for y in (wl.get("ips") or [])] if x != ip]
            asl = [x for x in [str(y) for y in (wl.get("as") or [])] if x.strip().upper() != asn]
            kv(["SET", "wl", json.dumps({"ips": ips, "as": asl})])
            return self._json({"ok": True})

        if act == "owner_del":
            ip = str(body.get("ip", "")).strip()
            lst = [x for x in _owner_ips() if x != ip]
            kv(["SET", "owner_ips", json.dumps(lst)])
            return self._json({"ok": True, "owner": lst})

        if act == "vpn_status":
            refreshed = False
            try:
                r = kv(["GET", "vpn_upd"])
                last = num(r[0].get("result") if r else 0)
                if (not last or time.time() - last > VPN_REFRESH) and has_blob():
                    d = _vpn_update()
                    refreshed = bool(d.get("ok"))
            except Exception:
                pass
            ok = _vpn_load()
            age = -1
            try:
                r = kv(["GET", "vpn_upd"])
                last = num(r[0].get("result") if r else 0)
                if last:
                    age = int((time.time() - last) // 60)
            except Exception:
                pass
            return self._json({"ok": True, "ready": bool(ok), "ranges": _VPN["count"],
                               "err": _VPN["err"], "refreshed": refreshed, "age_min": age})

        if act == "vpn_update":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            d = _vpn_update()
            if d.get("error"):
                return self._json(d, 502)
            return self._json(d)

        if act == "del_media":
            n = str(body.get("n") or "").strip()
            if not re.fullmatch(r"ads/[A-Za-z0-9._-]{1,80}", n):
                return self._json({"error": "اسم الملف غلط"}, 400)
            ok, err = _blob_delete2(n)
            if not ok:
                return self._json({"error": "مقدرتش أمسح الملف: " + err}, 500)
            return self._json({"ok": True})

        if act == "vstart":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            size = num(body.get("size"), 0)
            if size <= 0:
                return self._json({"error": "ملف غير صالح"}, 400)
            if size > VID_MAX:
                return self._json({"error": "الفيديو أكبر من ٥٠ ميجا. ارفعه على يوتيوب (غير مدرج) وحط اللينك هنا."}, 413)
            ct = str(body.get("type") or "video/mp4").lower().split(";")[0].strip()
            if ct not in ("video/mp4", "video/webm", "video/quicktime"):
                ct = "video/mp4"
            _tmp_purge()
            sid = secrets.token_hex(8)
            return self._json({"ok": True, "sid": sid, "chunk": VCHUNK,
                               "parts": (size + VCHUNK - 1) // VCHUNK, "ctype": ct})

        if act == "vend":
            if not has_blob():
                return self._json({"error": "التخزين مش متظبط"}, 503)
            sid = str(body.get("sid") or "")
            if not re.fullmatch(r"[a-f0-9]{8,32}", sid):
                return self._json({"error": "جلسة غير صالحة"}, 400)
            size = num(body.get("size"), 0)
            parts = int(num(body.get("parts"), 0))
            if parts < 1 or parts > 40:
                return self._json({"error": "عدد الأجزاء غلط"}, 400)
            ct = str(body.get("ctype") or "video/mp4")
            if ct not in ("video/mp4", "video/webm", "video/quicktime"):
                ct = "video/mp4"
            ext = "webm" if ct == "video/webm" else "mp4"
            buf = []
            for i in range(parts):
                raw, _c = _blob_fetch("tmp/%s/%04d.bin" % (sid, i))
                if not raw:
                    return self._json({"error": "جزء ناقص (%d)، ارفع الفيديو تاني" % (i + 1)}, 400)
                buf.append(raw)
            data = b"".join(buf)
            if size and len(data) != size:
                return self._json({"error": "حجم الفيديو مش مظبوط، جرب تاني"}, 400)
            name = "ads/%s.%s" % (secrets.token_hex(8), ext)
            try:
                _blob_put(name, data, ct)
            except Exception:
                return self._json({"error": "مقدرتش أحفظ الفيديو، جرب تاني"}, 500)
            _tmp_purge(sid)
            return self._json({"ok": True, "url": "/i/" + name})

        if act == "vabort":
            sid = str(body.get("sid") or "")
            if re.fullmatch(r"[a-f0-9]{8,32}", sid):
                _tmp_purge(sid)
            return self._json({"ok": True})

        if act == "pub_del":
            ph = _clean_phone(body.get("phone"))
            rec = _pub_by_phone(ph) if ph else None
            if not rec:
                return self._json({"error": "مفيش ناشر بالرقم ده"}, 404)
            pid = str(rec.get("id"))
            codes = [str(r.get("code")) for r in link_list() if str(r.get("o") or "") == pid]
            for c in codes:
                try:
                    link_del(c)
                except Exception:
                    pass
                try:
                    kv(["DEL", "vok:" + c], ["DEL", "vrj:" + c])
                except Exception:
                    pass
            gone = []
            try:
                gone = [str(w.get("id")) for w in _wd_all() if str(w.get("pub")) == pid]
                for wid in gone:
                    kv(["DEL", "wd:" + wid])
                if gone:
                    r = kv(["GET", "wdall"])
                    raw = r[0].get("result") if r else None
                    ids = json.loads(raw) if raw else []
                    keep = [x for x in (ids if isinstance(ids, list) else []) if str(x) not in gone]
                    kv(["SET", "wdall", json.dumps(keep)])
            except Exception:
                pass
            kv(["DEL", "pub:" + pid], ["DEL", "pubph:" + ph])
            return self._json({"ok": True, "name": rec.get("name", ""), "links": len(codes), "wds": len(gone)})

        if act == "wd_list":
            m = cfg_get()
            items = []
            for w in _wd_all():
                items.append({"id": w.get("id"), "amount": w.get("amount"), "status": w.get("status"),
                              "phone": w.get("phone"), "accname": w.get("accname"),
                              "name": w.get("name"), "t": num(w.get("t"), 0),
                              "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(num(w.get("t"), 0)))})
            items.sort(key=lambda x: (0 if x["status"] == "pending" else 1, x["when"]), reverse=False)
            return self._json({"ok": True, "items": items, "cpm": m["cpm"], "minwd": m["minwd"]})

        if act in ("wd_pay", "wd_reject"):
            wid = str(body.get("id") or "").strip()
            if not re.fullmatch(r"[a-f0-9]{6,32}", wid):
                return self._json({"error": "طلب غير صالح"}, 400)
            try:
                r = kv(["GET", "wd:" + wid])
                raw = r[0].get("result") if r else None
                w = json.loads(raw) if raw else None
            except Exception:
                w = None
            if not isinstance(w, dict):
                return self._json({"error": "الطلب مش موجود"}, 404)
            w["status"] = "paid" if act == "wd_pay" else "rejected"
            w["done"] = int(time.time())
            kv(["SET", "wd:" + wid, json.dumps(w, ensure_ascii=False)])
            return self._json({"ok": True, "status": w["status"]})

        if act == "set_money":
            cur = cfg_get()
            cpm = max(1, min(1000, num(body.get("cpm"), cur.get("cpm", 15))))
            minwd = max(1, min(100000, num(body.get("minwd"), cur.get("minwd", 50))))
            kv(["SET", "cfg", json.dumps({"per_link": cur.get("per_link", 1), "dur": cur.get("dur", DUR_DEF),
                                          "cpm": cpm, "minwd": minwd})])
            return self._json({"ok": True, "cpm": cpm, "minwd": minwd})

        if act == "list":
            items = []
            for j in link_list():
                it = {"code": str(j.get("code") or ""), "u": j.get("u", ""), "t": num(j.get("t"))}
                if "a" in j:
                    it["a"] = j.get("a")
                items.append(it)
            items.sort(key=lambda x: -x["t"])
            items = items[:300]
            if items:
                r2 = kv(*[["GET", "vok:" + it["code"]] for it in items])
                for k, it in enumerate(items):
                    try:
                        it["c"] = num(r2[k].get("result"))
                    except Exception:
                        it["c"] = 0
            return self._json({"ok": True, "links": items, "storage": has_kv()})

        if act == "del":
            code = str(body.get("code", "")).strip()
            if not CODE_RE.match(code):
                return self._json({"error": "اسم غير صالح"}, 400)
            link_del(code)
            return self._json({"ok": True})

        return self._json({"error": "إجراء غير معروف"}, 400)
