/* Dependency-free DOM fixture: exercise the real homepage and shared script. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const website = path.resolve(__dirname, '../website');

function exercise(home, initialLanguage = 'fi') {
  const elements = new Map(), events = new Map(), cards = [];
  let gridMounts = 0, pricingMounts = 0;
  let storedLanguage = initialLanguage;
  const mockLocation = {search: '?service=rental', href: 'https://ecosiivo.fi/'};
  const formValues = {name: 'Test visitor', email: 'test@example.invalid',
    phone: '', service: 'rental', area: 'Jyväskylä, 65 m²', message: 'Test request'};
  const make = (name = '') => {
    let html = '';
    return {
      name, dataset: {}, attributes: {}, textContent: '', hidden: false,
      setAttribute(key, value) { this.attributes[key] = String(value); },
      get innerHTML() { return html; }, set innerHTML(value) { html = value; },
      append(el) { if (el.id) elements.set('#' + el.id, el); },
      after(el) { if (el.id) elements.set('#' + el.id, el); },
      insertBefore(el) { if (el.className) elements.set('.' + el.className, el); }
    };
  };
  const entry = (selector) => {const node=make(selector);elements.set(selector,node);return node;};
  const lang = entry('#lang'), nav = entry('header nav');
  entry('.navlinks'); entry('#about .split>div:last-child'); entry('#about .areas');
  entry('#about'); entry('footer .wrap');
  const year=entry('#year'), form=entry('#quote');
  const opening=entry('#privacy-open'), closing=entry('#privacy-close'), privacy=entry('#privacy');
  privacy.showModal=()=>{privacy.open=true};privacy.close=()=>{privacy.open=false};
  const select=entry('#service-select');
  let selectHTML='';
  Object.defineProperty(select,'innerHTML',{get:()=>selectHTML,set:value=>{
    selectHTML=value;select.value=(value.match(/<option value="([^"]+)"/)||[])[1]||'';
  }});
  select.value='';
  const hero=make('hero'), team=make('team');
  hero.dataset={altFi:'Finnish hero',altEn:'English hero'};
  team.dataset={altFi:'Finnish team',altEn:'English team'};
  const headline=make('headline');
  headline.dataset={fi:'Puhdas koti.<br>Helpompi arki.',en:'A clean home.<br>A little more life.'};
  if(home) {
    const grid=entry('#service-list'), pricing=entry('#pricing');
    let gridHTML='', priceHTML='';
    Object.defineProperty(grid,'innerHTML',{get:()=>gridHTML,set:value=>{
      gridHTML=value;gridMounts++;cards.splice(0);
      for(const match of value.matchAll(/<article class="service">(.*?)<\/article>/g)){
        const article=match[1];
        const src=article.match(/<img[^>]+src="([^"]+)"/)[1];
        const title=article.match(/<h3 data-fi="([^"]*)" data-en="([^"]*)">([^<]+)<\/h3>/);
        const image={src,alt:''};
        const heading=make('heading');
        heading.dataset={fi:title[1],en:title[2]};
        Object.defineProperty(heading,'innerHTML',{get(){return this.textContent;},set(v){this.textContent=v;}});
        heading.innerHTML=title[3];
        cards.push({image,heading,querySelector(selector){return selector==='img'?image:selector==='h3'?heading:null;}});
      }
    }});
    Object.defineProperty(pricing,'innerHTML',{get:()=>priceHTML,set:value=>{priceHTML=value;pricingMounts++;}});
  }
  const doc={
    body:{dataset:home?{page:'home'}:{},append(el){if(el.id)elements.set('#'+el.id,el);}},
    documentElement:{lang:'fi'},
    createElement:()=>make(),
    querySelector:selector=>elements.get(selector)||null,
    querySelectorAll:selector=>selector==='[data-fi]'?[headline,...cards.map(c=>c.heading)]:
      selector==='[data-alt-fi]'?(home?[hero,team]:[]):selector==='#service-list .service'?cards:[],
    addEventListener:(name,cb)=>events.set(name,cb)
  };
  const context=vm.createContext({
    document:doc,location:mockLocation,URLSearchParams,encodeURIComponent,
    sessionStorage:{getItem:()=>storedLanguage,setItem:(key,value)=>{storedLanguage=value}},
    FormData:class{get(key){return formValues[key]}}
  });
  vm.runInContext(fs.readFileSync(path.join(website,'page-fragments.js'),'utf8'),context);
  vm.runInContext(fs.readFileSync(path.join(website,'content.js'),'utf8'),context);
  assert.equal(doc.documentElement.lang,initialLanguage);
  assert.equal(select.value,'rental');
  if(home){
    assert.equal(gridMounts,1);
    assert.equal(pricingMounts,1);
    assert.equal(cards.length,8);
    assert.equal(new Set(cards.map(c=>c.image.src)).size,8);
    assert.match(year.textContent.toString(),/^\d{4}$/);
  }else{
    assert.equal(gridMounts,0);
    assert.equal(pricingMounts,0);
  }
  const imageNodes=cards.map(c=>c.image);
  select.value='office';
  lang.onclick();
  const next=initialLanguage==='fi'?'en':'fi';
  assert.equal(doc.documentElement.lang,next);
  assert.equal(storedLanguage,next);
  assert.equal(select.value,'office');
  if(home){
    assert.equal(gridMounts,1);
    assert.equal(pricingMounts,1);
    assert.equal(cards.length,8);
    imageNodes.forEach((image,i)=>assert.strictEqual(image,cards[i].image));
    assert.equal(cards[0].heading.textContent,next==='en'?'Home Cleaning':'Kotisiivous');
    assert.equal(cards[0].image.alt,cards[0].heading.textContent);
    assert.equal(hero.alt,next==='en'?'English hero':'Finnish hero');
    assert.equal(team.alt,next==='en'?'English team':'Finnish team');
  }
  const menu=elements.get('.mobile-menu-toggle'),panel=elements.get('#mobile-menu');
  assert.equal(panel.hidden,true);
  menu.onclick();assert.equal(panel.hidden,false);assert.equal(menu.attributes['aria-expanded'],'true');
  events.get('keydown')({key:'Escape'});assert.equal(panel.hidden,true);
  opening.onclick({preventDefault(){}});assert.equal(privacy.open,true);
  closing.onclick();assert.equal(privacy.open,false);
  formValues.service='office';
  let prevented=false;
  form.onsubmit({preventDefault(){prevented=true},target:form});
  assert.equal(prevented,true);
  assert.match(mockLocation.href,/^mailto:asiakaspalvelu@ecosiivo\.fi\?/);
  const fields=new URLSearchParams(mockLocation.href.split('?')[1]);
  assert.match(fields.get('subject'),next==='en'?/Quote request/:/Tarjouspyyntö/);
  assert.match(fields.get('body'),next==='en'?/Service: Office Cleaning/:/Palvelu: Toimistosiivous/);
  assert.match(fields.get('body'),/test@example\.invalid/);
  lang.onclick();
  assert.equal(doc.documentElement.lang,initialLanguage);
  assert.equal(select.value,'office');
  if(home){
    assert.equal(gridMounts,1);
    assert.equal(pricingMounts,1);
    imageNodes.forEach((image,i)=>assert.strictEqual(image,cards[i].image));
  }
}
exercise(true,'fi');
exercise(true,'en');
exercise(false,'fi');
console.log('PASS homepage and subpage JS: stable service image nodes, both language directions, mobile menu, privacy dialog, quote selection and bilingual mailto payload.');
