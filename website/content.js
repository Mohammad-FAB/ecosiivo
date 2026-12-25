(function(){
const home=document.body.dataset.page==='home';
let current='fi';try{current=sessionStorage.getItem('ecosiivo-language')||'fi'}catch{}if(!['fi','en'].includes(current))current='fi';
const q=(s)=>document.querySelector(s);
function saveLanguage(){try{sessionStorage.setItem('ecosiivo-language',current)}catch{}}
function translate(){
 document.documentElement.lang=current;
 document.querySelectorAll('[data-fi]').forEach(el=>{const value=el.dataset[current];if(el.innerHTML!==value)el.innerHTML=value});
 document.querySelectorAll('[data-alt-fi]').forEach(el=>{el.alt=el.dataset[current==='fi'?'altFi':'altEn']});
 if(home)document.querySelectorAll('#service-list .service').forEach(card=>{const img=card.querySelector('img');const title=card.querySelector('h3');if(img&&title)img.alt=title.textContent});
 if(q('#lang'))q('#lang').textContent=current==='fi'?'EN':'FI';
}
function makeMobileMenu(){const nav=q('header nav');if(!nav||q('.mobile-menu-toggle'))return;const btn=document.createElement('button');btn.className='mobile-menu-toggle';btn.type='button';btn.setAttribute('aria-expanded','false');btn.setAttribute('aria-controls','mobile-menu');btn.setAttribute('aria-label',current==='fi'?'Avaa valikko':'Open menu');btn.textContent='☰';nav.insertBefore(btn,q('#lang'));const panel=document.createElement('div');panel.className='menu-panel';panel.id='mobile-menu';panel.hidden=true;panel.innerHTML=[['index.html','Etusivu','Home'],['services.html','Palvelut','Services'],['pricing.html','Hinnasto','Pricing'],['about.html','Meistä','About us'],['areas.html','Palvelualueet','Service areas'],['tax.html','Kotitalousvähennys','Tax deduction'],['contact.html','Ota yhteyttä','Contact us']].map(a=>`<a href="${a[0]}" data-fi="${a[1]}" data-en="${a[2]}">${a[current==='fi'?1:2]}</a>`).join('');document.body.append(panel);btn.onclick=()=>{panel.hidden=!panel.hidden;btn.setAttribute('aria-expanded',String(!panel.hidden))};document.addEventListener('keydown',e=>{if(e.key==='Escape'){panel.hidden=true;btn.setAttribute('aria-expanded','false')}})}
function enhanceHome(){
 // Mount the final shared service grid exactly once; never rebuild it on a language change.
 q('#service-list').innerHTML=serviceCardsHTML;
 q('#pricing').innerHTML=pricingSummaryHTML;
 const nav=q('.navlinks');if(nav)nav.innerHTML='<a href="services.html" data-fi="Palvelut" data-en="Services"></a><a href="pricing.html" data-fi="Hinnasto" data-en="Pricing"></a><a href="about.html" data-fi="Meistä" data-en="About us"></a><a href="contact.html" data-fi="Yhteystiedot" data-en="Contact"></a>';
 let more=q('#about-more');if(!more){more=document.createElement('p');more.id='about-more';more.innerHTML='<a class="textlink" href="about.html" data-fi="Tarinamme, tiimimme ja 1 % lupauksemme ↗" data-en="Our story, our team & our 1% pledge ↗"></a>';q('#about .split>div:last-child').append(more)}
 const areas=q('#about .areas');if(areas)areas.innerHTML=['Jyväskylä','Vaajakoski','Säynätsalo','Seppälä','Keljo','Palokka','Kuokkala','Laukaa','Muurame','Korpilahti','Vihtavuori','Tikkakoski','Leppävesi'].map(x=>`<span>${x}</span>`).join('');
 let taxlink=q('#taxlink');if(!taxlink){taxlink=document.createElement('p');taxlink.id='taxlink';taxlink.innerHTML='<a class="textlink" href="tax.html" data-fi="Kotitalousvähennys: lue ehdot ↗" data-en="Household deduction: read the details ↗"></a>';q('#pricing').append(taxlink)}
 let trust=q('#service-promise');if(!trust){trust=document.createElement('section');trust.id='service-promise';trust.className='summary-extra';trust.innerHTML='<div class="split"><div><h2 data-fi="Huolellinen työ.<br>Ystävällinen palvelu." data-en="Careful work.<br>Friendly service."></h2><p data-fi="Tavoitteemme on tarjota laadukasta, luotettavaa ja kohtuuhintaista siivouspalvelua. Paikallisuus, joustavat ajat ja huolellinen työnjälki ovat palvelumme perusta." data-en="Our goal is dependable, high-quality cleaning at a fair price. Local service, flexible schedules and careful work are at the heart of what we do."></p></div><div class="guarantee"><h3 data-fi="Tyytyväisyystakuu" data-en="Satisfaction guarantee"></h3><p data-fi="Tyytyväisyytesi on meille tärkeää. Kysy takuun tarkempi sisältö ja ehdot tarjouksen yhteydessä." data-en="Your satisfaction matters to us. Ask us to confirm the scope and terms of the guarantee in your quote."></p><h3 data-fi="Asiakkaidemme kokemuksia" data-en="Customer experiences"></h3><p data-fi="Ei vielä julkaistuja palautteita." data-en="No published reviews yet."></p></div></div>';q('#about').after(trust)}
 let foot=q('#footer-pages');if(!foot){foot=document.createElement('p');foot.id='footer-pages';foot.innerHTML='<a href="tax.html" data-fi="Kotitalousvähennys" data-en="Tax deduction"></a> · <a href="areas.html" data-fi="Palvelualueet" data-en="Service areas"></a> · <a href="about.html" data-fi="Meistä" data-en="About us"></a>';q('footer .wrap').append(foot)}
}
function setupForm(){if(typeof serviceCatalog==='undefined'||!q('#service-select'))return;const select=q('#service-select');const prev=select.value;select.innerHTML=serviceCatalog.map(s=>`<option value="${s.key}">${s[current]}</option>`).join('');if(serviceCatalog.some(s=>s.key===prev))select.value=prev;const requested=new URLSearchParams(location.search).get('service');if(!select.dataset.initialized&&requested&&serviceCatalog.some(s=>s.key===requested)){select.value=requested;select.dataset.initialized='1'}
 q('#quote').onsubmit=e=>{e.preventDefault();const d=new FormData(e.target);const svc=serviceCatalog.find(s=>s.key===d.get('service'));const body=`${current==='fi'?'Nimi':'Name'}: ${d.get('name')}\nEmail: ${d.get('email')}\nPhone: ${d.get('phone')}\n${current==='fi'?'Palvelu':'Service'}: ${svc?svc[current]:d.get('service')}\nArea / size: ${d.get('area')}\n\n${d.get('message')}`;location.href='mailto:asiakaspalvelu@ecosiivo.fi?subject='+encodeURIComponent(current==='fi'?'Tarjouspyyntö – Ecosiivo':'Quote request – Ecosiivo')+'&body='+encodeURIComponent(body)};
 if(q('#privacy-open')&&q('#privacy')&&q('#privacy-close')){q('#privacy-open').onclick=e=>{e.preventDefault();q('#privacy').showModal()};q('#privacy-close').onclick=()=>q('#privacy').close()}
}
function update(){translate();setupForm();const m=q('.mobile-menu-toggle');if(m)m.setAttribute('aria-label',current==='fi'?'Avaa valikko':'Open menu')}
if(home){enhanceHome();if(q('#year'))q('#year').textContent=new Date().getFullYear()}
makeMobileMenu();if(q('#lang'))q('#lang').onclick=()=>{current=current==='fi'?'en':'fi';saveLanguage();update()};update();
})();

