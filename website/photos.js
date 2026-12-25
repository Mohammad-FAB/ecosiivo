// Uploaded Ecosiivo illustrations; keep original files unchanged.
const photoStyles=document.createElement('style');
photoStyles.textContent=`.service-photo{display:block;width:100%;height:200px;object-fit:cover;border-radius:6px;margin:0 0 22px}.service{padding-top:20px}.about-photo{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;border-radius:6px;margin-top:28px}.photo-note{font-size:11px;color:#71837e;margin-top:10px}.hero img{object-position:42% center}@media(max-width:800px){.service-photo{height:160px}.hero img{object-position:center}}@media(max-width:520px){.services{grid-template-columns:1fr}.service-photo{height:auto;aspect-ratio:3/2}.hero img{height:auto;aspect-ratio:4/3;border-top-left-radius:70px}}`;
document.head.append(photoStyles);
const selectedPhotos=['home.jpg','shop.jpg','airbnb-bedroom.jpg','windows.jpg','rental.jpg','stairs.jpg'];
function placePhotos(){
 const en=document.documentElement.lang==='en';
 const hero=document.querySelector('.hero img');hero.src='home.jpg';hero.alt=en?'Ecosiivo-branded cleaner vacuuming a bright living room':'Ecosiivon työasuun pukeutunut siivooja imuroi valoisaa olohuonetta';
 document.querySelectorAll('.service').forEach((card,i)=>{if(card.querySelector('img'))return;const img=document.createElement('img');img.className='service-photo';img.src=selectedPhotos[i];img.alt=card.querySelector('h3').textContent;img.loading='lazy';img.width=1536;img.height=1024;card.prepend(img)});
 const about=document.querySelector('#about .split>div');
 if(!about.querySelector('img')){const img=document.createElement('img');img.src='team.jpg';img.alt=en?'AI-generated Ecosiivo team illustration':'Tekoälyllä luotu Ecosiivon tiimikuva';img.className='about-photo';img.loading='lazy';img.width=1536;img.height=1024;about.append(img);const note=document.createElement('p');note.className='photo-note';about.append(note)}
 about.querySelector('.photo-note').textContent=en?'Brand imagery created with AI.':'Brändikuvat on luotu tekoälyllä.';
 about.querySelector('img').alt=en?'AI-generated Ecosiivo team illustration':'Tekoälyllä luotu Ecosiivon tiimikuva';
}
const textRender=render;render=function(){textRender();placePhotos()};placePhotos();
