// node render.js OUTDIR W H SS t0,t1,...        (stills)
// node render.js OUTDIR W H SS range FROM TO [STEP OFFSET]   (frame numbers @24fps; files f_00000.jpg)
const {chromium}=require('playwright'),fs=require('fs'),http=require('http'),path=require('path');
(async()=>{const[dir,w,h,ssn,a,b,c,step=1,off=0]=process.argv.slice(2);fs.mkdirSync(dir,{recursive:true});
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/,'/index.html'));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':f.endsWith('html')?'text/html':f.endsWith('js')?'text/javascript':'application/octet-stream'});r.end(d);});}).listen(0);
const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']});const pg=await br.newPage();pg.setDefaultTimeout(0);pg.on('console',m=>console.log(m.text()));
await pg.goto('http://localhost:'+srv.address().port+'/');console.log(await pg.evaluate(([w,h])=>init(w,h),[+w,+h]));
const jobs=[];if(a=='range')for(let i=+b+ +off;i<=+c;i+=+step)jobs.push([i/24,`${i<0?'n':'f'}_${String(Math.abs(i)).padStart(5,'0')}.jpg`,i<0]);else a.split(',').forEach(t=>jobs.push([+t,`t_${(+t).toFixed(1).padStart(5,'0')}.jpg`]));
for(const[t,n,neg]of jobs){const f=path.join(dir,n);if(fs.existsSync(f)&&a=='range')continue;const s=Date.now();const d=await pg.evaluate(([t,o])=>frame(t,o),[t,{ss:+ssn,nofade:neg,hud:neg?0:1}]);fs.writeFileSync(f+'.tmp',Buffer.from(d,'base64'));fs.renameSync(f+'.tmp',f);console.log(n,((Date.now()-s)/1000).toFixed(2)+'s');}
await br.close();srv.close();})().catch(e=>{console.error(e);process.exit(1);});
