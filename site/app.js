"use strict";
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
// The optional cover view shows the masthead by itself.
const coverView = new URLSearchParams(location.search).get('view')==='cover';
if(coverView)document.documentElement.classList.add('cover-view');
const paperFilters={
  scope:['All','Domestic','International'],
  type:['All','Journal','Conference'],
  year:['All',...new Set(publications.map(p=>String(p.year)))]
};
const filterKeys=Object.keys(paperFilters);
const state={scope:'All',type:'All',year:'All',q:''};
function node(tag,css,text){
  const n=document.createElement(tag);
  if(css)n.className=css;
  if(text!=null)n.textContent=text;
  return n;
}
function icon(id){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use=document.createElementNS(svg.namespaceURI,'use');
  use.setAttribute('href','#'+id);
  svg.setAttribute('aria-hidden','true');svg.append(use);return svg;
}
function link(url,css,text){
  const a=node('a',css,text);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
}
function webLink(url){
  try{
    const u=new URL(url);
    return /^https?:$/.test(u.protocol)&&!u.username&&!u.password?u.href:'';
  }catch{return ''}
}
function localLink(hash,label){
  const a=node('a','quiet',label);
  a.href=hash;a.append(icon('arrow'));return a;
}
const recent=publications.filter(p=>!p.illustration);
$('#latest-research').hidden=!recent.length;
recent.slice(0,3).forEach(p=>{
  const url=webLink(p.links?.Project)||webLink(p.links?.Paper)||webLink(p.links?.arXiv)||webLink(p.links?.Program);
  const card=url?link(url,'card'):node('a','card');
  if(!url)card.href='#publications?q='+encodeURIComponent(p.title);
  const picture=node('figure'),src=p.preview||p.image;
  card.title=p.title;
  if(src){
    const img=node('img');
    img.src=src;img.alt=p.alt||p.title;picture.append(img);
  }else{
    picture.className='paper-art';
    picture.append(icon('paper'),node('b',null,p.type));
  }
  const tag=node('span',null,p.label||p.venue||p.type);
  tag.append(node('i'),p.year);
  const heading=node('h3',null,p.shortTitle||p.title);
  if(/[가-힣]/.test(heading.textContent))heading.lang='ko';
  card.append(picture,tag,heading);
  $('#cards').append(card);
});
function makeFilters(field,items){
  const group=$('#'+field+'s');
  for(const name of items){
    const btn=node('button','pill',name);btn.type='button';btn.dataset.value=name;
    btn.addEventListener('click',()=>{state[field]=name;results(true)});
    group.append(btn);
  }
}
for(const field of filterKeys)makeFilters(field,paperFilters[field]);
function paper(p,number,collection){
  const row=node('article','paper');
  const figure=node('button','paper-figure'),img=node('img');
  figure.type='button';
  figure.setAttribute('aria-label','Enlarge figure for '+p.title);
  figure.setAttribute('aria-haspopup','dialog');
  img.alt=p.alt;img.loading='lazy';img.decoding='async';img.src=p.preview||p.image;
  if(p.preview)img.addEventListener('error',()=>{img.src=p.image},{once:true});
  figure.append(img,icon('searchicon'));
  const index=collection.length;
  collection.push({group:p,image:{src:p.image,alt:p.alt}});
  figure.addEventListener('click',()=>displayPhoto(index,collection));
  const title=node('h3'),detail=node('div'),links=node('div','linkrow');
  const primary=webLink(p.links?.Paper)||webLink(p.links?.arXiv)||webLink(p.links?.Project)||webLink(p.links?.Program);
  if(/[가-힣]/.test(p.title))title.lang='ko';
  title.append(node('span','paper-number','['+number+'] '),primary?link(primary,'',p.title):p.title);
  detail.append(title);
  if(p.alternateTitle&&normalize(p.alternateTitle)!==normalize(p.title)){
    const alternate=node('p','alternate-title',p.alternateTitle);
    if(/[가-힣]/.test(p.alternateTitle))alternate.lang='ko';
    detail.append(alternate);
  }
  const authors=node('p','authors',p.authors.join(', ')),venue=node('p','venue',p.venue);
  if(/[가-힣]/.test(p.venue))venue.lang='ko';
  if(/[가-힣]/.test(authors.textContent))authors.lang='ko';
  for(const [name,url] of Object.entries(p.links||{})){
    if(!webLink(url))continue;
    const option=link(url,'',name);
    option.prepend(icon(name==='Generator code'?'github':name==='Code'?'code':name.startsWith('Video')?'video':name==='Project'?'out':'paper'));
    option.setAttribute('aria-label',option.textContent+' — '+p.title);
    links.append(option);
  }
  if(p.illustration)links.append(node('span','figure-note','Concept illustration'));
  if(p.programNote){
    const note=node('span','figure-note',p.programNote);
    note.lang='ko';links.append(note);
  }
  detail.append(venue,authors);
  if(links.childElementCount)detail.append(links);
  row.append(figure,detail);return row;
}
function normalize(s){
  return s.normalize('NFKC').toLowerCase().replace(/[‐‑‒–—]/g,'-').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
}
const venueAliases=[
  ['ral',/ieee robotics and automation letters/],
  ['cvpr',/ieee cvf conference on computer vision and pattern recognition/],
  ['icros',/journal of institute of control robotics and systems|제어\s*로봇\s*시스템\s*학회/]
];
function paperScope(p){return p.scope==='Domestic'?'Domestic':'International'}
function paperAuthors(p){return [...p.authors,...(p.alternateAuthors||[])]}
function paperMatches(p,terms){
  if(state.scope!=='All'&&state.scope!==paperScope(p))return false;
  if(state.year!=='All'&&state.year!==String(p.year))return false;
  if(state.type!=='All'&&state.type!==p.type)return false;
  const venue=normalize(p.venue);
  const corpus=normalize([p.title,p.alternateTitle,...paperAuthors(p),venue,p.label,p.year,p.keywords,p.type,paperScope(p)].join(' '));
  return terms.every(word=>{
    const alias=venueAliases.find(([key])=>key===word);
    return alias?alias[1].test(venue)||corpus.split(' ').includes(word):corpus.includes(word);
  });
}
function results(save=false){
  for(const key of filterKeys){
    $$('#'+key+'s button').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.value===state[key])));
  }
  const terms=normalize(state.q).replace(/\bra\s+l\b/g,'ral').split(/\s+/).filter(Boolean);
  const records=publications.filter(p=>paperMatches(p,terms));
  const root=$('#results');root.replaceChildren();
  // The lightbox follows the visible results, including active filters and search.
  const figures=[];
  const unique=[...new Set(records.map(p=>p.year))];
  for(const yr of unique){
    const group=node('section','papers');
    group.append(node('h2',null,yr));
    records.filter(p=>p.year===yr).forEach((p,i)=>group.append(paper(p,i+1,figures)));
    root.append(group);
  }
  $('#total').textContent=records.length+' of '+publications.length+' publications';
  $('#clear').disabled=state.q===''&&filterKeys.every(key=>state[key]==='All');
  if(!records.length){
    const box=node('div','empty'),btn=node('button','clear','Show all publications');
    btn.addEventListener('click',reset);
    box.append(node('h2',null,'No matching publications'),node('p',null,'Try a different scope, type, year or keyword.'),btn);root.append(box);
  }
  if(save){
    const query=new URLSearchParams();
    for(const key of filterKeys)if(state[key]!=='All')query.set(key,state[key]);
    if(state.q)query.set('q',state.q);
    try{history.replaceState(null,'','#publications'+(query.size?'?'+query.toString():''))}catch{}
  }
}
function reset(){
  for(const key of filterKeys)state[key]='All';
  state.q='';$('#q').value='';results(true);$('#q').focus({preventScroll:true});
}
$('#clear').addEventListener('click',reset);
$('#q').addEventListener('input',e=>{state.q=e.target.value;results(true)});

// The content file contains only fields selected for public display.
// Journal issues and research illustrations are dated by month.
const dateFormat=new Intl.DateTimeFormat('en-US',{month:'long',year:'numeric',timeZone:'UTC'});
const pressDateFormat=new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
function dateLabel(value,showDay=false){
  const stamp=String(value||'').slice(0,10);
  if(!stamp)return node('span','date');
  const date=new Date(stamp+'T00:00:00Z');
  if(Number.isNaN(date.valueOf()))return node('span','date',stamp);
  const label=node('time','date',(showDay?pressDateFormat:dateFormat).format(date));
  label.dateTime=showDay?stamp:stamp.slice(0,7);
  return label;
}
function textBlock(value){
  const text=node('p','summary-text',value);
  if(/[가-힣]/.test(value))text.lang='ko';
  return text;
}
function detailLink(raw,label){
  const url=webLink(raw);
  if(!url)return null;
  const more=link(url,'quiet',label);
  more.append(icon('out'));return more;
}
function emptySection(message,action,href){
  const area=node('div','empty-section');
  const a=node('a','quiet',action);a.href=href;a.append(icon('arrow'));
  area.append(node('p','',message),a);
  return area;
}
function newsRow(entry,compact,index,collection){
  const row=node('article','news-entry');
  const column=node('div');
  const thumb=node('button','news-photo'),img=node('img');
  thumb.type='button';
  thumb.setAttribute('aria-label','Enlarge image for '+entry.title);
  thumb.setAttribute('aria-haspopup','dialog');
  img.alt=entry.alt;img.loading='lazy';img.decoding='async';
  img.src=entry.preview||entry.image;
  if(entry.preview)img.addEventListener('error',()=>{img.src=entry.image},{once:true});
  if(entry.imageFocus)img.dataset.focus=entry.imageFocus;
  thumb.append(img,icon('searchicon'));
  if(entry.illustration)thumb.append(node('span','news-illustration','Illustration'));
  thumb.addEventListener('click',()=>displayPhoto(index,collection));
  const heading=node(compact?'h3':'h2');
  const dest=webLink(entry.url);
  if(dest){
    const split=entry.title.lastIndexOf(' ')+1;
    const a=link(dest,'',entry.title.slice(0,split));
    // Keep the external link icon with the last word on narrow screens.
    const last=node('span','with-arrow',entry.title.slice(split));
    last.append(icon('out'));a.append(last);heading.append(a);
  }else if(compact){
    const a=node('a','',entry.title);a.href='#news';heading.append(a);
  }else heading.textContent=entry.title;
  column.append(dateLabel(entry.date,Boolean(entry.source)),heading);
  if(!compact&&entry.summary)column.append(textBlock(entry.summary));
  if(!compact&&entry.source){
    const sources=node('div','news-sources');
    for(const [name,raw] of Object.entries({[entry.source]:dest,...entry.links})){
      const url=webLink(raw);
      if(!url)continue;
      const a=link(url,'',name);
      if(/[가-힣]/.test(name))a.lang='ko';
      a.setAttribute('aria-label',name+' — '+entry.title);
      a.append(icon('out'));
      sources.append(a);
    }
    column.append(sources);
  }
  row.append(thumb,column);
  return row;
}
function newest(items){
  return [...items].sort((a,b)=>(b.date||'').localeCompare(a.date||''));
}
const news=newest(siteContent.news);
$('#latest-news').hidden=!news.length;
function renderNews(root,entries,compact){
  const collection=entries.map(group=>({group,image:{src:group.image,alt:group.alt},zoom:true}));
  entries.forEach((entry,i)=>root.append(newsRow(entry,compact,i,collection)));
}
renderNews($('#headlines'),news.slice(0,3),true);
renderNews($('#bulletins'),news,false);
if(!news.length)$('#bulletins').append(emptySection('No news has been posted yet.','Explore our publications','#publications'));

for(const item of siteContent.join){
  const entry=node('article');
  const title=node('h2','',item.title);
  if(/[가-힣]/.test(item.title))title.lang='ko';
  entry.append(title);
  if(item.summary)entry.append(textBlock(item.summary));
  const more=detailLink(item.url,'More information');
  if(more)entry.append(more);
  $('#recruitment').append(entry);
}
if(!siteContent.join.length){
  $('#recruitment').append(node('h2','','Application inquiries'),textBlock('For questions about joining RCV Lab, email us with your CV and transcript.'));
}

// Native dialog gives keyboard focus trapping and Escape-to-close.
const viewer=$('#viewer'),photo=$('#photo'),gallery=$('#gallery');
const albumFrames=[];
let frames=albumFrames;
let currentPhoto=0;
const zoomPhoto=$('#zoom-photo'),photoStage=$('#photo-stage');
function setZoom(on){
  zoomPhoto.setAttribute('aria-pressed',String(on));
  photoStage.classList.toggle('zoomed',on);
  photoStage.scrollTo(0,0);
}
zoomPhoto.addEventListener('click',()=>setZoom(!photoStage.classList.contains('zoomed')));
function displayPhoto(index,collection=frames){
  frames=collection;
  const count=frames.length;
  if(!count)return;
  currentPhoto=(index+count)%count;
  const {group,image,zoom}=frames[currentPhoto];
  zoomPhoto.hidden=!(group.authors||zoom);
  viewer.classList.toggle('paper-viewer',!zoomPhoto.hidden);
  setZoom(false);
  viewer.scrollTop=0;
  photo.src=image.src;photo.alt=image.alt||group.title;
  $('#photo-title').textContent=group.title;
  const caption=$('#photo-caption');
  caption.textContent=image.alt&&image.alt!==group.title?image.alt:'';
  if(group.credit){
    const url=webLink(group.creditUrl);
    const credit=url?link(url,'photo-credit',group.credit):node('span','photo-credit',group.credit);
    if(url)credit.append(' ',icon('out'));
    caption.append(credit);
  }
  $('#photo-status').textContent=(currentPhoto+1)+' / '+count;
  $('#next-photo').hidden=$('#prev-photo').hidden=count<2;
  if(!viewer.open)viewer.showModal();
}
$('#next-photo').addEventListener('click',()=>displayPhoto(currentPhoto+1));
$('#prev-photo').addEventListener('click',()=>displayPhoto(currentPhoto-1));
$('#close-photo').addEventListener('click',()=>viewer.close());
viewer.addEventListener('keydown',event=>{
  if(event.key==='ArrowRight'||event.key==='ArrowLeft'){
    event.preventDefault();displayPhoto(currentPhoto+(event.key==='ArrowRight'?1:-1));
  }
});
viewer.addEventListener('click',event=>{
  if(event.target!==viewer)return;
  const box=viewer.getBoundingClientRect();
  if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)viewer.close();
});
viewer.addEventListener('close',()=>{if(!viewer.open)photo.removeAttribute('src')});
for(const item of newest(siteContent.album)){
  const photos=(item.images||[]).filter(image=>image.src);
  const more=detailLink(item.url,'Learn more');
  if(!photos.length&&!more)continue;
  const block=node('article','album-item'),details=node('div','album-details');
  const title=node('h2','',item.title);
  if(item.date)details.append(dateLabel(item.date));
  details.append(title);
  if(item.summary)details.append(textBlock(item.summary));
  if(more)details.append(more);
  if(photos.length){
    const frameIndex=albumFrames.length;
    const button=node('button','photo-thumb'),cover=node('img');
    button.type='button';
    button.setAttribute('aria-label','Open '+item.title+' ('+photos.length+(photos.length===1?' photo)':' photos)'));
    button.setAttribute('aria-haspopup','dialog');
    cover.src=photos[0].src;cover.loading='lazy';cover.alt=photos[0].alt||item.title;
    button.append(cover);
    const count=node('span','photo-count');
    count.append(icon('photos'),String(photos.length));button.append(count);
    for(const image of photos)albumFrames.push({group:item,image});
    button.addEventListener('click',()=>displayPhoto(frameIndex,albumFrames));
    block.append(button);
  }
  block.append(details);gallery.append(block);
}
if(!gallery.childElementCount)gallery.append(emptySection('No photos have been published yet.','Explore our research','#research'));

// Group people by their published role, preserving the directory order within each group.
function personCard(person){
  const card=node('article','person');
  const portrait=node('img','portrait');
  portrait.alt=person.name;portrait.loading='lazy';portrait.src=person.photo;
  const info=node('div','person-info');
  if(person.role)info.append(node('p','eyebrow',person.role));
  const name=node(person.group==='Alumni'?'h2':'h3','',person.name);
  if(person.degree)name.append(node('span','degree',person.degree));
  info.append(name);
  if(person.affiliation)info.append(node('p','affiliation',person.affiliation));
  if(person.bio)info.append(textBlock(person.bio));
  if(person.background)info.append(textBlock(person.background));
  const links=node('div','person-links');
  const scholar=detailLink(person.scholar,'Google Scholar');
  if(scholar)links.append(scholar);
  if(publications.some(p=>paperAuthors(p).includes(person.name))){
    const papers=localLink('#publications?q='+encodeURIComponent(person.name),'Publications');
    papers.setAttribute('aria-label','Publications by '+person.name);
    links.append(papers);
  }
  if(links.childElementCount)info.append(links);
  card.append(portrait,info);
  return card;
}
const studentGroups=new Map();
for(const person of directory.members){
  if(person.group==='Faculty'){
    $('#faculty').append(personCard(person));continue;
  }
  if(!studentGroups.has(person.group)){
    const section=node('section','student-group'),grid=node('div','person-grid');
    section.append(node('h2','',person.group),grid);
    $('#students').append(section);
    studentGroups.set(person.group,grid);
  }
  studentGroups.get(person.group).append(personCard(person));
}
for(const person of directory.alumni)$('#graduates').append(personCard(person));

function partnerLab(lab){
  const card=node('article','partner-lab');
  const portrait=node('img','portrait');
  portrait.alt=lab.pi;portrait.loading='lazy';portrait.src=lab.photo;
  const info=node('div','lab-info');
  const lead=node('p','lab-lead','Prof. '+lab.pi);
  lead.append(node('span','','Principal Investigator'));
  info.append(node('p','eyebrow',lab.affiliation),node('h2','',lab.name),lead);
  const links=node('div','person-links');
  const resources=[[lab.url,'Lab website'],[lab.scholar,'Google Scholar']];
  for(const [url,label] of resources){
    const anchor=detailLink(url,label);
    if(anchor)links.append(anchor);
  }
  card.append(portrait,info,links);
  return card;
}
for(const lab of directory.partnerLabs||[])$('#partners')?.append(partnerLab(lab));

const monthYear=new Intl.DateTimeFormat('en-US',{month:'short',year:'numeric',timeZone:'UTC'});
function period(project){
  const label=month=>monthYear.format(new Date(month+'-01T00:00:00Z'));
  return project.end?label(project.start)+' – '+label(project.end):'Since '+label(project.start);
}
function projectRow(project){
  const row=node('article','project');
  row.dataset.status=project.status;
  const body=node('div','project-body'),meta=node('div','project-meta');
  meta.append(node('span','project-status',project.status));
  if(project.start)meta.append(node('span','',period(project)));
  if(project.partners)meta.append(node('span','',project.partners));
  body.append(meta,node('h2','',project.title));
  if(/[가-힣]/.test(project.original)){
    const original=node('p','project-original',project.original);original.lang='ko';body.append(original);
  }
  if(project.summary)body.append(textBlock(project.summary));
  row.append(body);
  if(project.image){
    const button=node('button','project-image'),img=node('img');
    button.type='button';button.setAttribute('aria-haspopup','dialog');
    button.setAttribute('aria-label','Enlarge image for '+project.title);
    img.loading='lazy';img.src=project.image;img.alt=project.title;
    button.append(img,icon('searchicon'));
    button.addEventListener('click',()=>displayPhoto(0,[{group:project,image:{src:project.image}}]));
    row.append(button);
  }
  return row;
}
const projectRows=[];
const projectFilters=['All','Ongoing','Completed'];
for(const status of projectFilters.slice(1)){
  for(const project of directory.projects.filter(p=>p.status===status)){
    const row=projectRow(project);
    $('#project-list').append(row);projectRows.push(row);
  }
}
function filterProjects(status){
  for(const row of projectRows)row.hidden=status!=='All'&&row.dataset.status!==status;
  for(const button of $$('#project-filter button')){
    button.setAttribute('aria-pressed',String(button.dataset.status===status));
  }
}
for(const status of projectFilters){
  const count=projectRows.filter(row=>status==='All'||row.dataset.status===status).length;
  const button=node('button','',status);
  button.type='button';button.dataset.status=status;button.append(node('span','',count));
  button.addEventListener('click',()=>filterProjects(status));
  $('#project-filter').append(button);
}

// Keep the race clip idle on other pages and remember a manual pause.
const raceVideo=$('#formula-run');
if(raceVideo && 'IntersectionObserver' in window){
  const toggle=$('.race-preview button');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  let enabled=!reduced.matches;
  let visible=false;
  function updateClip(){
    if(visible && enabled)raceVideo.play().catch(updateToggle);
    else raceVideo.pause();
  }
  function updateToggle(){
    toggle.classList.toggle('playing',!raceVideo.paused);
    toggle.setAttribute('aria-label',raceVideo.paused?'Play race preview':'Pause race preview');
  }
  raceVideo.addEventListener('play',updateToggle);
  raceVideo.addEventListener('pause',updateToggle);
  raceVideo.addEventListener('error',()=>{toggle.hidden=true});
  toggle.hidden=!!raceVideo.error;
  toggle.addEventListener('click',()=>{enabled=raceVideo.paused;updateClip()});
  reduced.addEventListener?.('change',e=>{enabled=!e.matches;updateClip()});
  new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting;
    updateClip();
  }).observe(raceVideo);
}

const burger=$('#burger'),nav=$('#nav');
function closeMenu(){burger.setAttribute('aria-expanded','false');nav.classList.remove('open');$('#people').open=false}
burger.addEventListener('click',()=>{const on=nav.classList.toggle('open');burger.setAttribute('aria-expanded',String(on))});
document.addEventListener('click',e=>{
  if(!e.target.closest('#people'))$('#people').open=false;
  if(!e.target.closest('header')||e.target.closest('a'))closeMenu();
});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    const focus=$('#people').open?$('#people summary'):nav.classList.contains('open')?burger:null;
    closeMenu();focus?.focus();
  }
});
$('#to-top').addEventListener('click',e=>{e.preventDefault();window.scrollTo(0,0);$('.brand').focus({preventScroll:true})});
$('.skip').addEventListener('click',e=>{e.preventDefault();$('#main').focus()});
const routeTitles={members:'Members',alumni:'Alumni','partner-labs':'Partner Labs',projects:'Research Projects',teams:'Robot Competition Teams',formula:'RCV Formula',
  publications:'Publications',research:'Research',news:'News',album:'Album',join:'Join Us'};
function navigate(event){
  const [anchor,options='']=location.hash.slice(1).split('?');
  const page=!coverView&&Object.prototype.hasOwnProperty.call(routeTitles,anchor)?anchor:'home';
  const browse=page==='publications';
  const landing=page==='home'||page==='research';
  if(viewer.open)viewer.close();
  closeMenu();
  $('#landing').hidden=!landing;
  for(const panel of $$('#main > section'))panel.hidden=panel.id!==page;
  document.title=(page==='home'?'':routeTitles[page]+' · ')+'RCV Lab · Inha University';
  const active=page==='formula'?'teams':page;
  $$('nav [data-nav]').forEach(item=>item.dataset.nav===active?item.setAttribute('aria-current',page===active?'page':'location'):item.removeAttribute('aria-current'));
  if(page==='projects')filterProjects('All');
  if(browse){
    const params=new URLSearchParams(options);
    for(const key of filterKeys){
      const value=params.get(key);
      state[key]=paperFilters[key].includes(value)?value:'All';
    }
    state.q=params.get('q')||'';$('#q').value=state.q;results();
  }
  if(landing)drawScan();
  if(event)$('#main').focus({preventScroll:true});
  if(page==='research')$('#research').scrollIntoView({block:'start'});
  else window.scrollTo(0,0);
}
window.addEventListener('hashchange',navigate);
if('scrollRestoration' in history)history.scrollRestoration='manual';

// A deterministic field of lidar-like range samples, drawn in CSS pixels.
function drawScan(){
  const c=$('#lidar'),w=c.clientWidth,h=c.clientHeight;
  if(!w||!h)return;
  const d=Math.min(2,window.devicePixelRatio||1),ctx=c.getContext('2d');
  c.width=Math.round(w*d);c.height=Math.round(h*d);ctx.scale(d,d);
  let seed=9257;
  const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
  const small=w<=640 && !coverView,x0=coverView ? .625 : small ? .50 : .735,y0=small ? .89 : .81;
  const fade=x=>coverView ? .12+.86*Math.min(1,Math.abs(x-.368)*4.2) : small?0.72:0.035+0.965*Math.min(1,Math.max(0,(x-.21)*2.45));
  function dot(x,y,size,color,alpha){
    if(y<0||y>h||x<0||x>w||alpha<.014)return;
    ctx.globalAlpha=Math.min(alpha,1);ctx.fillStyle=color;ctx.fillRect(x,y,size,size);
  }
  for(let i=0;i<w*.48;i++){
    const x=rand(),y=rand();
    dot(x*w,y*h,rand()*1.15+.5,'#fff3c7',fade(x)*rand()*.59*(small?y:1));
  }
  for(let row=0;row<43;row++){
    const t=row/42;
    for(let i=0;i<w/5+2;i++){
      const x=(i*5+row%3*1.3)/w;
      const hill=.19*Math.sin(6.1*x+1.9*t)+.105*Math.sin(13*x-2.8*t+.65)+.055*Math.sin(22.7*x+1.4*t);
      const y=(small ? .815 : .66)+.32*t+hill*(1.15-.52*t);
      const near=Math.abs(x-x0);
      const underTitle=coverView ? Math.max(0,Math.min(1,Math.max((y-.63)*7,(x-.47)*14,(.26-x)*14))) : 1;
      const glow=(.45+.51*rand())*fade(x)*(.28+Math.min(1,near*3))*(small ? .74 : .94)*underTitle;
      dot(x*w,y*h,(1.05+t*.72),row%10===0?'#fff3d5':(t<.45?'#ffe4b1':'#fff4d4'),glow);
    }
  }
  for(let i=0;i<42;i++){
    const ang=rand()*Math.PI*2,rad=.38+rand()*.36;
    const x=x0*w+Math.cos(ang)*h*rad*(small ? .65 : 1),y=y0*h+Math.sin(ang)*h*rad;
    if(y<h*(small ? .53 : .18)||y>h*.96||x<w*(small ? .03 : .34))continue;
    if(coverView&&x<w*.52&&y<h*.76)continue;
    const col=i%4?'#fff4d4':'#fff3dd';
    ctx.globalAlpha=.8;ctx.fillStyle=col;ctx.fillRect(x-3,y,7,1);ctx.fillRect(x,y-3,1,7);
  }
  ctx.globalAlpha=1;
}
let redraw;
window.addEventListener('resize',()=>{cancelAnimationFrame(redraw);redraw=requestAnimationFrame(drawScan);if(window.innerWidth>980)closeMenu()});
navigate();
