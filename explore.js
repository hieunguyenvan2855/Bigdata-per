const info=db.analytics, pages={home:'Tổng quan',map:'Bản đồ 2D',eda:'Dữ liệu',study:'Thực nghiệm',jobs:'Hadoop',try:'Thử câu hỏi'};
let page='home',focusId=-1,zoom=1,viewX=.5,viewY=.5,visiblePoints=[];
const colors=['#15746a','#b2482a','#354ec0','#aa4480','#7352a5','#1386ae','#bc780d','#47791c','#912931','#006179','#484981','#6d5338'];
function cards(entries){return entries.map(([key,value])=>'<div><small>'+key+'</small><strong>'+value+'</strong></div>').join('')}
function grid(names,rows){
 return '<table><thead><tr>'+names.map(n=>'<th>'+n+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+escapeText(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function download(url,name){
 const a=document.createElement('a');a.href=url;a.download=name;a.click();
}
function csvFile(rows,name){
 const keys=Object.keys(rows[0]);
 const text=[keys.join(','),...rows.map(r=>keys.map(k=>r[k]).join(','))].join('\r\n');
 const url=URL.createObjectURL(new Blob(['\uFEFF'+text],{type:'text/csv;charset=utf-8'}));download(url,name);setTimeout(()=>URL.revokeObjectURL(url),3000)
}
function topic(p){
 const first=p.tags[0];
 if(!first||first[1]/p.size<.15)return 'Hỗn hợp';
 return first[0];
}
function openTab(id){
 page=id;
 for(const name in pages)$(name).hidden=name!==id;
 for(const b of $('tabs').children)b.className=b.dataset.id===id?'active':'';
 $('run').hidden=['jobs','eda'].includes(id);
 if(id==='map'){$('mapMode').value=mode;resetView()}
 if(id==='study')curves();
 if(id==='jobs')jobs();
 if(id==='try')related()
}
function refresh(){
 if(typeof window==='undefined')return;
 if(run.jobs)$('jobRun').value=db.runs.indexOf(run);
 openTab(page)
}
function eda(){
 const meta=run.meta,avg=n=>info.lengths.reduce((s,p)=>s+p[n],0)/info.lengths.length;
 $('sampleStats').innerHTML=cards([['Sau điều kiện lọc',fmt(Object.values(meta.eligible).reduce((s,x)=>s+x,0))],['Đã lấy mẫu',fmt(meta.size)],['Từ / tiêu đề',fmt(avg(0),1)],['Từ / mô tả',fmt(avg(1),1)]]);
 $('years').innerHTML=grid(['Năm','Đủ điều kiện','Trong mẫu'],Object.keys(meta.sampled).map(y=>[y,fmt(meta.eligible[y]),fmt(meta.sampled[y])]))+'<p class="note">Câu chưa đóng, điểm từ 0, có tiêu đề và mô tả sau lọc. Đếm từ đã xử lý, mô tả giới hạn 100 từ.</p>';
 $('terms').innerHTML=info.terms.map(([w,n])=>'<div class="bar" style="grid-template-columns:95px 1fr 60px">'+escapeText(w)+'<span><i style="width:'+100*n/info.terms[0][1]+'%"></i></span><strong>'+fmt(n)+'</strong></div>').join('');
 const [id,,title,head,desc]=info.sample;
 const allowed=new Set(db.runs.find(r=>r.recipe)?.recipe.keep||[]);
 $('cleaned').innerHTML='<h2>Ví dụ tiền xử lý</h2><a href="https://stackoverflow.com/questions/'+Number(id)+'">'+escapeText(title)+'</a><h3>Tiêu đề sau tách từ</h3><p>'+escapeText(head.join(' · '))+'</p><h3>20 từ đầu mô tả sau làm sạch</h3><p>'+escapeText(desc.slice(0,20).join(' '))+'</p><h3>Sau lọc từ nhiễu và từ hiếm</h3><p>'+escapeText(desc.slice(0,20).filter(t=>allowed.has(t)).join(' '))+'</p><p class="note">Mẫu và IDF dùng chung. Thẻ chỉ được nối sau khi gán cụm.</p>'
}
function related(){
 const terms=tokens($('title').value).filter(t=>Object.hasOwn(db.idf,t));
 function weights(ts){
  const v=new Map();
  for(const t of ts)if(Object.hasOwn(db.idf,t))v.set(t,(v.get(t)||0)+db.idf[t]);
  const len=Math.hypot(...v.values());for(const [t,n] of v)v.set(t,n/len);return v
 }
 const q=weights(terms),best=[];
 if(q.size)for(const [id,,title] of info.questions){
  const ts=tokens(title);if(!ts.some(t=>q.has(t)))continue;
  let score=0;for(const [t,n] of weights(ts))score+=n*(q.get(t)||0);
  best.push({score,id,title})
 }
 $('related').innerHTML=best.sort((a,b)=>b.score-a.score).slice(0,5).map(q=>'<li><a target="_blank" rel="noopener" href="https://stackoverflow.com/questions/'+Number(q.id)+'">'+escapeText(q.title)+'</a> · '+fmt(q.score,3)+'</li>').join('')||'<li>Không tìm thấy tiêu đề có từ chung.</li>'
}
function jobs(){
 const r=db.runs[+$('jobRun').value],items=r.jobs;
 $('retryNote').textContent=r.interrupted?'Đã loại '+r.interrupted+' lần chạy bị gián đoạn. Mỗi bước chỉ tính một lần có kết quả đã xác nhận.':'';
 const sum=key=>items.reduce((s,j)=>s+j[key],0);
 $('jobCards').innerHTML=cards([['Job thành công',items.length],['Map / Reduce',sum('maps')+' / '+sum('reduces')],['Lượt đọc',fmt(sum('records'))],['Shuffle',fmt(sum('shuffle')/1048576,1)+' MiB'],['CPU',fmt(sum('cpu_ms')/1000,1)+' s'],['Lỗi shuffle',sum('failed_shuffle')],['HDFS đọc',fmt(sum('read')/1048576,1)+' MiB'],['HDFS ghi',fmt(sum('written')/1048576,1)+' MiB']]);
 $('jobTable').innerHTML=grid(['Job','Nhánh','Bước','Map','Reduce','Bản ghi','Shuffle (MiB)','CPU (s)','Thời gian (s)'],items.map(j=>[j.job,j.mode,j.stage==='labels'?'Gán nhãn':+j.stage.slice(6),j.maps,j.reduces,fmt(j.records),fmt(j.shuffle/1048576,2),fmt(j.cpu_ms/1000,2),fmt(j.seconds,2)]));
 $('exportJobs').onclick=()=>csvFile(items,'hadoop-'+(r.recipe?'filtered':'base')+'.csv')
}
function canvas(id){
 const c=$(id),w=c.clientWidth,h=c.clientHeight;
 c.width=w*2;c.height=h*2;
 const ctx=c.getContext('2d');ctx.scale(2,2);ctx.fillStyle='#fff';ctx.fillRect(0,0,w,h);
 ctx.font='12px Segoe UI';return [ctx,w,h]
}
function curves(){
 const trials=info.study.trials,ks=[...new Set(trials.map(t=>t.k))];
 const summary=(k,m,key)=>{
  const values=trials.filter(t=>t.k===k&&t.mode===m).map(t=>t[key]);
  const mean=values.reduce((s,x)=>s+x,0)/values.length;
  return [mean,Math.sqrt(values.reduce((s,x)=>s+(x-mean)**2,0)/values.length)]
 };
 $('studyNote').textContent='Cục bộ · 10.000 câu · K-Means++ khởi tạo chung trên A và B ghép đôi · seed 27, 41, 83 · 1.000 câu đo Silhouette. SVD giữ '+pct(info.study.variance)+' phương sai của B. So sánh K trong cùng không gian 32 chiều. Dấu ± chỉ độ lệch chuẩn giữa ba lần chạy.';
 for(const [id,key] of [['elbow','inertia'],['scores','silhouette']]){
  const [ctx,w,h]=canvas(id),series=['A','B'].map(m=>ks.map(k=>summary(k,m,key)[0]));
  const hi=Math.max(...series.flat())*1.04,lo=Math.min(...series.flat())*.95;
  const X=k=>60+(w-80)*(k-4)/16,Y=v=>h-30-(h-50)*(v-lo)/(hi-lo);
  for(let i=0;i<5;i++){
   const v=lo+i*(hi-lo)/4;ctx.fillStyle='#485e70';ctx.fillText(fmt(v,id==='elbow'?0:3),1,Y(v)+4);ctx.fillStyle='#e2eaf0';ctx.fillRect(56,Y(v),w-68,1)
  }
  ctx.fillStyle='#485e70';for(const k of ks)ctx.fillText(k,X(k)-5,h-10);
  series.forEach((line,j)=>{
   ctx.fillStyle=ctx.strokeStyle=j?'#007467':'#385bc0';ctx.lineWidth=2;ctx.beginPath();
   line.forEach((v,i)=>ctx.lineTo(X(ks[i]),Y(v)));ctx.stroke();
   line.forEach((v,i)=>{ctx.beginPath();ctx.arc(X(ks[i]),Y(v),4,0,Math.PI*2);ctx.fill()})
  })
 }
 $('trialTable').innerHTML=grid(['K','Silhouette A','Silhouette B','Khớp thẻ A','Khớp thẻ B','Cụm lớn nhất A','Cụm lớn nhất B'],
   ks.map(k=>[k,...['A','B'].map(m=>summary(k,m,'silhouette').map(v=>fmt(v,4)).join(' ± ')),
     ...['dominant_tag_share','largest'].flatMap(metric=>['A','B'].map(m=>pct(summary(k,m,metric)[0])))]));
 $('exportK').onclick=()=>csvFile(trials,'svd-sweep.csv')
}
function resetView(){zoom=1;viewX=viewY=.5;focusId=-1;drawMap()}
function drawMap(){
 const plot=info[run.recipe?'filtered':'base'][mode],data=run[mode];
 const [ctx,w,h]=canvas('cloud'),points=plot.points;
 $('tip').hidden=true;
 $('variance').textContent=label(run)+' · '+mode+' · TruncatedSVD giữ '+pct(plot.variance)+' phương sai · '+fmt(zoom,1)+'×';
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
 const minX=Math.min(...xs),minY=Math.min(...ys),dx=Math.max(...xs)-minX,dy=Math.max(...ys)-minY;
 ctx.fillStyle='#e9eff3';for(let j=1;j<10;j++){ctx.fillRect(0,h*j/10,w,1);ctx.fillRect(w*j/10,0,1,h)}
 visiblePoints=[];ctx.globalAlpha=.52;
 points.forEach(([a,b],i)=>{
  const k=data.labels[i];if(focusId>=0&&k!==focusId)return;
  const x=w/2+((a-minX)/dx-viewX)*(w-54)*zoom,y=h/2-((b-minY)/dy-viewY)*(h-54)*zoom;
  if(x<0||y<0||x>w||y>h)return;
  visiblePoints.push([x,y,i]);ctx.fillStyle=colors[k%colors.length];ctx.beginPath();ctx.arc(x,y,2,0,7);ctx.fill()
 });
 ctx.globalAlpha=1;ctx.fillStyle='#264558';ctx.fillText('SVD 2 ↑',6,18);ctx.fillText('SVD 1 →',w-65,h-7);
 $('key').innerHTML=data.profiles.map(p=>'<button style="border-left-color:'+colors[p.cluster%colors.length]+'" class="'+(p.cluster===focusId?'active':'')+'" data-id="'+p.cluster+'">'+p.cluster+' · '+escapeText(topic(p))+' ('+fmt(p.size)+')</button>').join('');
 for(const b of $('key').children)b.onclick=()=>{focusId=focusId===+b.dataset.id?-1:+b.dataset.id;drawMap()}
}
function exportMap(){
 const c=document.createElement('canvas'),ctx=c.getContext('2d'),chart=$('cloud');
 c.width=chart.width;c.height=chart.height+250+Math.ceil(run.config.k/3)*64;
 ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.fillStyle='#102b3d';
 ctx.font='bold 34px Segoe UI';ctx.fillText('StackSample · '+label(run)+' · K = '+run.config.k,32,54,c.width-64);
 ctx.font='26px Segoe UI';ctx.fillText($('variance').textContent,32,108,c.width-64);
 ctx.drawImage(chart,0,130);
 run[mode].profiles.forEach((p,i)=>{
  const x=32+i%3*(c.width-50)/3,y=chart.height+170+Math.floor(i/3)*64;
  ctx.fillStyle=colors[i%colors.length];ctx.fillRect(x,y-20,21,21);
  ctx.fillStyle='#102b3d';ctx.fillText(i+' · '+topic(p)+' ('+fmt(p.size)+')',x+30,y,c.width/3-64)
 });
 const filter=focusId<0?'Tất cả cụm':'Đang lọc cụm '+focusId;
 ctx.font='24px Segoe UI';ctx.fillText(filter+' · Stack Overflow / Kaggle StackSample · CC BY-SA 3.0',32,c.height-35,c.width-64);
 download(c.toDataURL(),'svd-'+mode+'-k'+run.config.k+'.png')
}
function nearest(e){
 let hit=-1,d=81;
 for(const [x,y,i] of visiblePoints){const r=(x-e.offsetX)**2+(y-e.offsetY)**2;if(r<d){d=r;hit=i}}
 return hit
}
if(typeof window!=='undefined'){
 $('tabs').innerHTML=Object.entries(pages).map(([id,text])=>'<button data-id="'+id+'">'+text+'</button>').join('');
 for(const b of $('tabs').children)b.onclick=()=>{location.hash='tab-'+b.dataset.id;openTab(b.dataset.id)};
 const route=()=>{const id=location.hash.slice(1).replace(/^tab-/,'');openTab(Object.hasOwn(pages,id)?id:'home')};
 window.addEventListener('hashchange',route);
 $('jobRun').innerHTML=db.runs.map((r,i)=>r.jobs?'<option value="'+i+'">'+label(r)+' · K = '+r.config.k+'</option>':'').join('');
 $('jobRun').onchange=jobs;
 $('cloud').onmousemove=e=>{
  const i=nearest(e),tip=$('tip');tip.hidden=i<0;if(i<0)return;
  tip.textContent='Cụm '+run[mode].labels[i]+' · '+info.questions[i][2];
  tip.style.left=Math.max(0,Math.min(e.offsetX+8,$('cloud').clientWidth-305))+'px';tip.style.top=Math.min(e.offsetY+8,330)+'px'
 };
 $('cloud').onmouseleave=()=>$('tip').hidden=true;
 $('cloud').onclick=e=>{const i=nearest(e);if(i>=0){profile(run[mode].labels[i]);openTab('home')}};
 $('cloud').onwheel=e=>{
  e.preventDefault();const c=$('cloud'),z=Math.max(1,Math.min(32,zoom*(e.deltaY>0?.8:1.25)));
  viewX+=(e.offsetX-c.clientWidth/2)/(c.clientWidth-54)*(1/zoom-1/z);
  viewY-=(e.offsetY-c.clientHeight/2)/(c.clientHeight-54)*(1/zoom-1/z);
  if(z===1)viewX=viewY=.5;zoom=z;drawMap()
 };
 $('resetZoom').onclick=resetView;
 $('mapMode').onchange=()=>{mode=$('mapMode').value;profile(0);resetView()};
 $('png').onclick=exportMap;
 window.addEventListener('resize',()=>{if(page==='map')drawMap();if(page==='study')curves()});
 window.addEventListener('load',()=>{eda();route()})
}
