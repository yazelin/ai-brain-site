const fs=require('fs'),path=require('path'),home=process.env.HOME,{chromium}=require(home+'/glitch-live/node_modules/playwright');
const D=path.resolve(process.argv[2]);const spec=JSON.parse(fs.readFileSync(D+'/timeline.json')),still=process.argv.includes('--still');const {spawn}=require('child_process'),{once}=require('events');
(async()=>{const br=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader']});try{
const p=await br.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
await p.route('**/*',r=>{const u=new URL(r.request().url());if(u.hostname!=='stage.local')return r.abort();
 if(u.pathname==='/')return r.fulfill({contentType:'text/html',body:'<meta charset=utf-8><canvas id="pet" width="1450"></canvas><canvas id="film" width="1080" height="1920"></canvas>'});
 if(u.pathname==='/font.ttf')return r.fulfill({path:home+'/.local/share/fonts/1NotoSansTC-Black.ttf'});
 if(u.pathname==='/art.webp')return r.fulfill({path:D+'/art.webp'});
 if(u.pathname.startsWith('/mic-hand'))return r.fulfill({path:__dirname+u.pathname});
 if(u.pathname==='/live/show/lab/lab.js')return r.fulfill({contentType:'text/javascript',body:fs.readFileSync(home+'/ai-brain-site-xmas'+u.pathname,'utf8').replace('&& !/_xmas$|^head_/.test(n)','')+'\nwindow.GNNKIT={art:gnnArt,cat:gnnCat};'});
 return r.fulfill({path:home+'/ai-brain-site-xmas'+u.pathname})});
await p.goto('http://stage.local/');await p.addScriptTag({path:__dirname+'/stage.js'});
await p.evaluate(async s=>{let seed=195;Math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);const {mountLabPet}=await import('/live/lab-pet.js');const a=await mountLabPet(document.querySelector('#pet'),{pet:true});LAB.freeze=true;LAB.step(.8);await setup(a,s)},spec);
if(err.length)throw Error(err.join());
fs.writeFileSync(D+'/cover.jpg',Buffer.from(await p.evaluate(f=>drawCover(f),spec.coverFace||'shock'),'base64'));if(err.length)throw Error(err.join());if(process.argv.includes('--cover'))return;
const N=spec.levels.length,marks=new Set(spec.shots.map(s=>s.start+Math.floor(s.frames*.6)));let enc,end;
if(!still){enc=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','-','-i',D+'/mix.wav','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',D+'/preview.mp4'],{stdio:['pipe','inherit','inherit']});end=once(enc,'close')}
for(let i=0;i<N;i++){const want=!still||marks.has(i);const b=await p.evaluate(([i,w])=>drawFrame(i,w),[i,want]);if(err.length)throw Error(err.join());if(!want)continue;const buf=Buffer.from(b,'base64');if(marks.has(i))fs.writeFileSync(D+'/shot-'+String(i).padStart(4,'0')+'.jpg',buf);if(enc&&!enc.stdin.write(buf))await once(enc.stdin,'drain')}
if(enc){enc.stdin.end();if((await end)[0])throw Error('encode')}
}finally{await br.close()}})().catch(e=>{console.error(e);process.exit(1)});
