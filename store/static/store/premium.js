
(function(){var RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
document.documentElement.classList.add('js-premium');
/* page transition in */
requestAnimationFrame(function(){document.body.classList.add('page-in')});
/* scroll progress + header solid */
var bar=document.createElement('div');bar.className='scroll-progress';bar.setAttribute('aria-hidden','true');document.body.appendChild(bar);
var hdr=document.querySelector('header');
function onScroll(){var h=document.documentElement;var p=h.scrollTop/Math.max(1,h.scrollHeight-h.clientHeight);bar.style.transform='scaleX('+p+')';if(hdr)hdr.classList.toggle('scrolled',h.scrollTop>24);
 if(!RM){document.querySelectorAll('[data-parallax]').forEach(function(el){var r=el.getBoundingClientRect();el.style.setProperty('--py',((r.top-innerHeight/2)*parseFloat(el.dataset.parallax||0.06))+'px')})}}
addEventListener('scroll',onScroll,{passive:true});onScroll();
/* split hero headline into words (accessible: aria-label kept) */
document.querySelectorAll('.hero h1').forEach(function(h){if(RM)return;h.setAttribute('aria-label',h.textContent.trim());
 h.innerHTML=h.innerHTML.split(/(<br\s*\/?>)/i).map(function(part){if(/^<br/i.test(part))return part;
  return part.split(/(\s+)/).map(function(w){return w.trim()?'<span class="split-word" aria-hidden="true">'+w+'</span>':w}).join('')}).join('');
 h.querySelectorAll('.split-word').forEach(function(s,i){s.style.animationDelay=(i*0.07)+'s'})});
/* auto-tag reveal targets with stagger */
var sel='section,.card,.feature,.catcard,.trust,.offer,.resume-card,.stat,.bento-cell,.demo-box';
var els=[].slice.call(document.querySelectorAll(sel));
els.forEach(function(el,i){el.classList.add('reveal');el.style.setProperty('--d',((i%4)*0.08)+'s')});
if(RM||!('IntersectionObserver'in window)){els.forEach(function(e){e.classList.add('in')})}
else{var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.08,rootMargin:'0px 0px -40px 0px'});
 els.forEach(function(e){io.observe(e)})}
/* counters: HTML already shows final value (no-JS / screenshot safe).
   Animate from 0 only once the element is actually visible; any failure
   leaves / restores the final value, never a stuck 0. */
document.querySelectorAll('[data-count]').forEach(function(el){
 var end=parseFloat(el.dataset.count),suf=el.dataset.suffix||'';
 if(!isFinite(end))return;
 var finalText=Math.round(end).toLocaleString()+suf;
 el.textContent=finalText;
 if(RM||!('IntersectionObserver'in window))return;
 var done=false;
 function animate(){
  if(done)return;done=true;
  var t0=performance.now();
  (function tick(t){
   var p=Math.min(1,(t-t0)/1400);p=1-Math.pow(1-p,3);
   el.textContent=Math.round(end*p).toLocaleString()+suf;
   if(p<1)requestAnimationFrame(tick);else el.textContent=finalText;
  })(t0);
 }
 var io2=new IntersectionObserver(function(es){
  es.forEach(function(e){if(e.isIntersecting){io2.disconnect();animate()}})
 },{threshold:0.1,rootMargin:'0px 0px -20px 0px'});
 io2.observe(el);
 /* Fallback: if observer never fires (hidden/odd layout), final value stays. */
 setTimeout(function(){if(!done){io2.disconnect();el.textContent=finalText}},4000);
});
/* magnetic buttons + tilt cards, fine pointer only */
if(!RM&&matchMedia('(pointer:fine)').matches){
 document.querySelectorAll('.btn').forEach(function(b){b.classList.add('magnetic');
  b.addEventListener('mousemove',function(e){var r=b.getBoundingClientRect();
   b.style.transform='translate('+((e.clientX-r.left-r.width/2)*.18)+'px,'+((e.clientY-r.top-r.height/2)*.28)+'px)'});
  b.addEventListener('mouseleave',function(){b.style.transform=''})});
 document.querySelectorAll('.card,.feature,.catcard,.bento-cell').forEach(function(c){c.classList.add('tilt');
  c.addEventListener('mousemove',function(e){var r=c.getBoundingClientRect();
   var x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;
   c.style.transform='perspective(900px) rotateX('+(-y*5)+'deg) rotateY('+(x*6)+'deg) translateY(-4px)'});
  c.addEventListener('mouseleave',function(){c.style.transform=''})});
}
/* marquee pause on hover/focus handled in CSS; duplicate track for loop */
document.querySelectorAll('.marquee-track').forEach(function(t){t.innerHTML+=t.innerHTML});
})();
