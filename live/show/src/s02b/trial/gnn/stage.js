async function setup(pet,show){
 const cv=document.getElementById('film'),g=cv.getContext('2d',{alpha:false});document.fonts.add(await new FontFace('TC','url(/font.ttf)').load());
 const art=new Image();art.src='/art.webp';await art.decode();
 const F=(s)=>g.font=`${s}px TC`,clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>1-(1-clamp(x))**3,back=x=>1+2.55*(clamp(x)-1)**3+1.55*(clamp(x)-1)**2;
 const box=(x,y,w,h,r,c)=>{g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()};
 const T=(s,x,y,size,c='#fff',{al='center',st=0,sc='#120c2c',max}={})=>{F(size);if(max){const w=g.measureText(s).width;if(w>max)F(size*max/w)}g.textAlign=al;g.textBaseline='middle';g.lineJoin='round';if(st){g.lineWidth=st*2;g.strokeStyle=sc;g.strokeText(s,x,y)}g.fillStyle=c;g.fillText(s,x,y)};
 const mark=(x,y,w)=>{const h=w*848/912;g.imageSmoothingQuality='high';g.drawImage(GNNKIT.art(),x-w/2,y-h/2,w,h)};
 const suit=show.outfit==='news',dress=()=>{LAB.S.solo=1e9;if(suit)LAB.S.layout='news';else LAB.S.outfit=show.outfit};dress();
 const TICK=(show.ticker?.length?show.ticker:['本台記者格莉奇為您報導']).join('　◆　')+'　◆　';
 function backdrop(t,rep){const r=g.createRadialGradient(540,900,60,540,900,1250);r.addColorStop(0,rep?'#7a5fd0':'#3d49b8');r.addColorStop(1,rep?'#1c1250':'#0a1038');g.fillStyle=r;g.fillRect(0,0,1080,1920);
  g.save();g.translate(540,900);g.rotate(t*.05);for(let i=0;i<24;i++){g.rotate(Math.PI/12);g.fillStyle=i%2?'rgba(142,240,255,.08)':'rgba(255,138,208,.08)';g.beginPath();g.moveTo(0,0);g.lineTo(1500,-110);g.lineTo(1500,110);g.closePath();g.fill()}g.restore()}
 function screen(k,n,t,s,i){const wide=i%2===1,p=Math.min(1,(n-s.start)/s.frames);g.save();g.translate(540,505);g.scale(1,.05+.95*ease(k));g.translate(-540,-505);g.shadowColor='#5fe8ff';g.shadowBlur=30;box(50,240,980,530,22,'#5fe8ff');g.shadowBlur=0;box(56,246,968,518,18,'#0e1f52');
  g.save();g.beginPath();g.roundRect(56,246,968,518,18);g.clip();const z=1.02+.12*p;
  g.fillStyle='#e8294f';g.fillRect(56,246,968,88);T('BREAKING NEWS ・ 快訊',540,291,52,'#fff',{st:4,sc:'#7a0020'});
  if(wide){const w=968*(1.04+.12*p);g.drawImage(art,540-w/2,Math.min(334,560-w*.5),w,w);const q=g.createLinearGradient(0,600,0,764);q.addColorStop(0,'rgba(8,12,44,0)');q.addColorStop(1,'rgba(8,12,44,.9)');g.fillStyle=q;g.fillRect(56,600,968,164);g.fillStyle='#e8294f';g.fillRect(56,246,968,88);T('BREAKING NEWS ・ 快訊',540,291,52,'#fff',{st:4,sc:'#7a0020'});T('格莉奇繪製',1004,362,30,'#ffe27a',{al:'right',st:4});T(show.head[0]+show.head[1],96,420,88,'#ffe27a',{al:'left',st:11,max:620});g.restore();g.restore();return}
  g.save();g.beginPath();g.rect(80,354,390,390);g.clip();g.translate(275,549);g.scale(z,z);g.drawImage(art,-195,-195,390,390);g.restore();g.strokeStyle='#ffe27a';g.lineWidth=5;g.strokeRect(80,354,390,390);
  box(80,700,190,44,0,'rgba(12,20,58,.88)');T('格莉奇繪製',175,722,30,'#ffe27a');
  T(show.head[0],745,406,104,'#fff',{st:9,max:500});T(show.head[1],745,518,104,'#ffe27a',{st:9,max:500});g.restore();g.restore()}
 function lower(tag,h,sub,k){g.save();g.translate(-1100*(1-ease(k)),0);g.fillStyle='#e8294f';g.beginPath();g.moveTo(40,1262);g.lineTo(236,1262);g.lineTo(214,1352);g.lineTo(40,1352);g.fill();T(tag,130,1308,54,'#fff',{st:4,sc:'#7a0020'});
  g.fillStyle='rgba(255,255,255,.97)';g.beginPath();g.moveTo(232,1262);g.lineTo(1040,1262);g.lineTo(1040,1352);g.lineTo(210,1352);g.fill();T(h,258,1308,58,'#16123a',{al:'left',max:750});
  g.fillStyle='rgba(12,20,58,.96)';g.fillRect(40,1352,1000,58);T(sub,62,1382,36,'#ffe27a',{al:'left',max:950});g.restore()}
 // 沒穿記者裝時：另畫一隻穿同款帽T的手，從畫面下方舉起台標麥克風（2026-12-25 亞澤：原本程式畫的很怪，改用生圖）
 const hand=new Image();if(!suit){hand.src='/mic-hand'+(show.outfit?'-'+show.outfit:'')+'.webp';await hand.decode()}
 // 白色長毛比較寬，圖只畫到直播畫面右緣，直式版會露出一截直的切口：角色往下移，讓字卡蓋住
 const LOW=show.outfit==='fox'?1:0;
 const FLAG=show.outfit==='xmas'?[546,447]:[546,430];
 const her=(cx,y,w)=>{const k=w/580;g.drawImage(pet.canvas,650,100,750,620,cx-375*k,y,750*k,620*k)};   // 她的身體中線對準 cx，左右一樣寬，兩隻手都放得下
 function mic(t,m){const w=420,k=w/1024;g.save();g.translate(330,872+560*(1-back(m/9))+4*Math.sin(t*2));g.rotate(.03+.012*Math.sin(t*1.6));g.shadowColor='#0007';g.shadowBlur=20;g.drawImage(hand,-w/2,0,w,w*1.5);g.shadowBlur=0;mark(FLAG[0]*k-w/2,FLAG[1]*k,94);g.restore()}
 // 大圖開場：第一鏡先讓人看到新聞本身，角色在右下角一起看
 function bigart(f,frames){const z=1.02+.10*f/frames,k=ease((f+4)/8);g.save();g.beginPath();g.rect(0,226,1080,1092);g.clip();const w=1100*z;g.drawImage(art,540-w/2,226+546-w/2,w,w);
  const gr=g.createLinearGradient(0,226,0,1318);gr.addColorStop(0,'rgba(8,12,44,.82)');gr.addColorStop(.36,'rgba(8,12,44,0)');gr.addColorStop(.72,'rgba(8,12,44,0)');gr.addColorStop(1,'rgba(8,12,44,.75)');g.fillStyle=gr;g.fillRect(0,226,1080,1092);g.restore();
  g.fillStyle='#e8294f';g.fillRect(0,220,1080*k,12);
  g.save();g.translate(540,330);g.scale(.8+.2*back((f+3)/8),.8+.2*back((f+3)/8));T(show.head[0]+show.head[1],0,30,150,'#ffe27a',{st:15,max:1000});g.restore();
  box(28,1244,236,54,10,'rgba(12,20,58,.88)');T('格莉奇繪製',146,1272,38,'#ffe27a');
  const cw=560;g.save();g.beginPath();g.rect(0,226,1080,1092);g.clip();g.shadowColor='#0009';g.shadowBlur=30;her(752,1330-cw*620/580+58*LOW,cw);g.restore()}
 // coverSolo：插圖裡已經畫了她，就不再疊立繪。
 // 封面：新聞大圖滿版、她的大臉誇張反應、兩行大字。沒有在說話，所以可以用漫畫表情。
 window.drawCover=face=>{const L=LAB.live;LAB.S.wear='anchor';LAB.S.expr=null;L.talk(false);L.face(face,9);for(let i=0;i<14;i++)LAB.step(1/30);dress();
  g.filter='saturate(1.15)';g.drawImage(art,show.coverX??-330,0,1500,1500);if(show.coverSolo){g.filter='blur(24px) brightness(.7)';g.drawImage(art,-330,-60,1740,1740);g.filter='saturate(1.15)';g.drawImage(art,-90,180,1260,1260)}g.filter='none';g.fillStyle='#0a0e2e';g.fillRect(0,1480,1080,440);
  let gr=g.createLinearGradient(0,1000,0,1500);gr.addColorStop(0,'rgba(10,14,46,0)');gr.addColorStop(1,'#0a0e2e');g.fillStyle=gr;g.fillRect(0,1000,1080,500);
  const w=980;g.save();g.shadowColor='#000b';g.shadowBlur=50;if(!show.coverSolo)her(690,560,w);g.restore();
  gr=g.createLinearGradient(0,1120,0,1480);gr.addColorStop(0,'rgba(10,14,46,0)');gr.addColorStop(1,'rgba(10,14,46,.95)');g.fillStyle=gr;g.fillRect(0,1120,1080,800);
  g.save();g.translate(540,1390);g.rotate(-.045);show.head.forEach((l,i)=>T(l,0,i*215,Math.min(225,1000/l.length),i?'#ffe27a':'#fff',{st:20,max:1030}));g.restore();if(!show.noLogo)mark(150,260,220);
  return cv.toDataURL('image/jpeg',.94).split(',')[1]};
 let wear='';
 window.drawFrame=(n,want)=>{const s=show.shots.findLast(s=>s.start<=n),f=n-s.start,t=n/30,rep=s.who==='reporter',L=LAB.live;
  if(f===0){LAB.S.wear=rep?'reporter':'anchor';LAB.S.glitch=suit&&wear&&wear!==LAB.S.wear?.35:0;wear=LAB.S.wear;LAB.S.expr=null;L.talk(true);if(s.face)L.face(s.face,s.frames/30)}
  dress();L.setLevel(show.levels[n]);LAB.step(1/30);if(!want)return'';
  backdrop(t,rep);if(rep){const w=1750;g.save();g.filter='blur(3px) brightness(.62)';g.drawImage(art,540-w*.42-20*Math.sin(t*.5),-40,w,w);g.restore()}const first=show.shots.find(q=>q.who===s.who).start,m=n-first;
  const big=show.opening==='art'&&s===show.shots[0];if(big){bigart(f,s.frames);g.fillStyle='#1b2f78';g.fillRect(0,1318,1080,110)}
  else if(!rep){screen(clamp((n-(show.opening==='art'?show.shots[1].start:0)+3)/10)||0,n,t,s,show.shots.filter(q=>q.who===s.who).indexOf(s)-(show.opening==='art'));const w=800;her(540,545,w);
   g.fillStyle='#eaf4ff';g.beginPath();g.moveTo(60,1284);g.lineTo(1020,1284);g.lineTo(1080,1318);g.lineTo(0,1318);g.fill();g.fillStyle='#1b2f78';g.fillRect(0,1318,1080,110);g.shadowColor='#5fe8ff';g.shadowBlur=20;g.fillStyle='#5fe8ff';g.fillRect(0,1316,1080,6);g.shadowBlur=0}
  else{g.save();g.translate(540,1300);g.scale(.84,.84);g.translate(-540,-1300);const w=1120*(1+.22*(1-ease(m/9)));her(540,1300-w*620/580+100*LOW,w);if(!suit)mic(t,m);g.restore();T(show.head[0]+show.head[1],540,312,Math.min(122,1000/(show.head[0]+show.head[1]).length),'#ffe27a',{st:14,max:1020});if(m<7){g.fillStyle=`rgba(255,255,255,${.8*(1-m/7)})`;g.fillRect(0,0,1080,1920)}}
  const gr=g.createLinearGradient(0,1240,0,1440);gr.addColorStop(0,'rgba(10,14,46,0)');gr.addColorStop(1,'rgba(10,14,46,1)');if(rep){g.fillStyle=gr;g.fillRect(0,1240,1080,200)}g.fillStyle='#0a0e2e';g.fillRect(0,1410,1080,510);
  s===show.shots.at(-1)&&f>s.frames*.55?((f-s.frames*.55<9&&lower('連線','現場記者格莉奇',show.liveSub,1)),lower('訂閱','每天報一則新聞給你聽','訂閱 @glitch-4kb，明天繼續連線',(f-s.frames*.55)/9)):rep?lower('連線','現場記者格莉奇',show.liveSub,(m+1)/9):(GNNKIT.cat(g,92,1366,66),T('Glitch News Network',142,1366,38,'#fff',{al:'left',max:430}),T('來源：'+show.source,1030,1367,36,'#ffe27a',{al:'right',max:430}));
  box(40,128,150,66,12,'#e8294f');g.fillStyle=Math.sin(t*5)>0?'#fff':'#ffb0bc';g.beginPath();g.arc(70,161,11,0,7);g.fill();T('LIVE',130,162,38);
  if(rep){mark(968,150,170)}else{box(204,128,480,66,12,'rgba(12,20,58,.9)');GNNKIT.cat(g,248,160,56);T('GNN 格莉奇新聞台',292,162,40,'#cfe6ff',{al:'left',max:375})}
  T('@glitch-4kb',rep?215:1040,rep?162:162,36,'#fff',{al:rep?'left':'right',st:3});
  const cap=s.caps[s.cut&&f>=s.cut?1:0].split('\n'),cf=s.cut&&f>=s.cut?f-s.cut:f,k=.9+.1*back((cf+2)/6);g.save();g.translate(540,cap.length>1?1505:1535);g.scale(k,k);cap.forEach((l,i)=>T(l,0,i*106,Math.min(94,960/l.length),i||s.who==='reporter'&&s.cut&&f>=s.cut?'#8effeb':'#fff',{st:7}));g.restore();
  g.fillStyle='#050822';g.fillRect(0,1690,1080,58);F(34);const tw=g.measureText(TICK).width,o=(t*130)%tw;g.save();g.beginPath();g.rect(170,1690,910,58);g.clip();T(TICK.repeat(Math.ceil(1100/tw)+1),180-o,1720,34,'#eaf6ff',{al:'left'});g.restore();g.fillStyle='#ffd257';g.fillRect(0,1690,170,58);T('最新',85,1720,36,'#1b0f36');
  return cv.toDataURL('image/jpeg',.944).split(',')[1]}
}
