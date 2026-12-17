
(function(){
var norm=function(t){return t.normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-96)})};
var list=document.getElementById('list');
document.addEventListener('contextmenu',function(e){if(e.target.tagName==='IMG')e.preventDefault()});
document.addEventListener('dragstart',function(e){if(e.target.tagName==='IMG')e.preventDefault()});
if(!list)return;
var items=[].slice.call(list.querySelectorAll('details')),secs=[].slice.call(list.querySelectorAll('section'));
items.forEach(function(d){d.q=norm(d.textContent)});
var input=document.getElementById('q'),status=document.getElementById('status'),nav=document.querySelector('nav'),season='すべて',auto=[];
var used=[];secs.forEach(function(s){used.push(s.dataset.s)});
['すべて'].concat(used).forEach(function(g,i){
  var b=document.createElement('button');b.type='button';b.textContent=g;b.setAttribute('aria-pressed',i===0);
  b.onclick=function(){season=g;[].forEach.call(nav.querySelectorAll('button'),function(x){x.setAttribute('aria-pressed',x===b)});apply()};
  nav.appendChild(b)});
function apply(){
  var toks=norm(input.value).split(/\s+/).filter(Boolean),n=0,hit=[];
  auto.forEach(function(d){d.open=false});auto=[];
  items.forEach(function(d){
    var ok=(season==='すべて'||d.parentNode.dataset.s===season)&&toks.every(function(t){return d.q.indexOf(t)>-1});
    d.hidden=!ok;if(ok){n++;hit.push(d)}});
  secs.forEach(function(s){s.hidden=!s.querySelector('details:not([hidden])')});
  if(toks.length&&n>0&&n<=5)hit.forEach(function(d){if(!d.open){d.open=true;auto.push(d)}});
  status.textContent=toks.length?(n?n+'件見つかりました':'見つかりませんでした。別の言葉（ひらがな・カタカナ・学名・場所・食べ方など）でお試しください。'):'';
}
input.addEventListener('input',apply);
input.form.addEventListener('submit',function(e){e.preventDefault()});
var qs=new URLSearchParams(location.search).get('q');if(qs){input.value=qs;apply()}
if(location.hash.length>1){try{var el=document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if(el&&el.tagName==='DETAILS'){el.open=true;setTimeout(function(){el.scrollIntoView()},50)}}catch(e){}}
})();
