// Sparse randomized truncated SVD. Rows are [term index, weight] pairs.
const fs=require('node:fs');
const {Matrix,EigenvalueDecomposition}=require('ml-matrix');
const dir='runs/analysis/';
const read=file=>fs.readFileSync(dir+file,'utf8');
const lines=file=>read(file+'.jsonl').trim().split('\n').map(JSON.parse);
const zeros=n=>new Float64Array(n);
const dense=(n,d)=>Array.from({length:n},()=>zeros(d));
function random(seed){
  let state=seed;
  return ()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296};
}
function dot(a,b){
  let s=0;for(let i=0;i<a.length;i++)s+=a[i]*b[i];return s
}
function axpy(y,x,w){
  for(let i=0;i<y.length;i++)y[i]+=w*x[i]
}
function normalize(x){
  const n=Math.sqrt(dot(x,x));
  if(n<1e-14)throw Error('Zero-length basis or document');
  for(let i=0;i<x.length;i++)x[i]/=n;
  return x
}
function multiply(x,q){
  return x.map(row=>{
    const y=zeros(q[0].length);
    for(const [j,v] of row)axpy(y,q[j],v);
    return y;
  })
}
function transpose(x,q,m){
  const y=dense(m,q[0].length);
  x.forEach((row,i)=>{for(const [j,v] of row)axpy(y[j],q[i],v)});
  return y;
}
// Modified Gram-Schmidt on columns, stored contiguously for the inner loops.
function orthogonal(q){
  const columns=dense(q[0].length,q.length);
  for(let j=0;j<columns.length;j++){
    const v=columns[j];
    for(let i=0;i<q.length;i++)v[i]=q[i][j];
    for(let k=0;k<j;k++)axpy(v,columns[k],-dot(v,columns[k]));
    normalize(v);
    for(let i=0;i<q.length;i++)q[i][j]=v[i];
  }
  return q;
}
function variance(x){
  const mean=[];
  let squares=0;
  for(const row of x)for(const [j,v] of row){
    mean[j]=(mean[j]||0)+v/x.length;squares+=v*v
  }
  return squares/x.length-mean.reduce((s,x)=>s+x*x,0);
}
function truncated(x,m,d,power){
  const width=Math.min(d+12,m,x.length),rng=random(27);
  let q=dense(m,width);
  for(const row of q)for(let j=0;j<width;j++)row[j]=rng()-.5;
  for(let i=0;i<power;i++){
    const left=orthogonal(multiply(x,q));
    q=orthogonal(transpose(x,left,m));
  }
  // Diagonalize (X Q)^T (X Q) and rotate the right basis.
  const projected=multiply(x,q),gram=Matrix.zeros(width,width);
  for(const row of projected)for(let j=0;j<width;j++)for(let k=0;k<=j;k++)
    gram.set(j,k,gram.get(j,k)+row[j]*row[k]);
  for(let j=0;j<width;j++)for(let k=0;k<j;k++)gram.set(k,j,gram.get(j,k));
  const eig=new EigenvalueDecomposition(gram,{assumeSymmetric:true});
  const order=eig.realEigenvalues.map((value,i)=>[value,i]).sort((a,b)=>b[0]-a[0]).slice(0,d);
  const cols=order.map(([,i])=>eig.eigenvectorMatrix.getColumn(i));
  const basis=q.map(row=>Float64Array.from(cols,v=>dot(row,v)));
  const points=multiply(x,basis);
  const sumVar=Array.from({length:d},(_,j)=>{
    let sum=0,sq=0;
    for(const row of points){sum+=row[j];sq+=row[j]**2}
    return sq/x.length-(sum/x.length)**2;
  }).reduce((a,b)=>a+b,0);
  return {basis,points,variance:sumVar/variance(x)};
}
function dimension(x){
  let m=0;for(const row of x)for(const [j] of row)m=Math.max(m,j+1);return m
}
function dist(a,b){
  let s=0;for(let j=0;j<a.length;j++)s+=(a[j]-b[j])**2;return s;
}
function plus(a,b,k,seed){
  const rng=random(seed),ids=[Math.floor(rng()*a.length)];
  const min=zeros(a.length).fill(Infinity);
  while(ids.length<k){
    let sum=0,prev=ids.at(-1);
    for(let i=0;i<a.length;i++){
      min[i]=Math.min(min[i],dist(a[i],a[prev])+dist(b[i],b[prev]));sum+=min[i]
    }
    let p=rng()*sum;
    for(let i=0;i<a.length;i++)if((p-=min[i])<0){ids.push(i);break}
    if(ids.at(-1)===prev)throw Error('No distinct center');
  }
  return ids
}
function fit(x,ids){
  const k=ids.length, d=x[0].length;
  const centers=ids.map(i=>x[i]),labels=new Int32Array(x.length).fill(-1);
  for(let iter=1;iter<=150;iter++){
    const totals=dense(k,d),sizes=new Int32Array(k);
    let changed=false,inertia=0;
    for(let i=0;i<x.length;i++){
      let best=Infinity,idx=0;
      for(let j=0;j<k;j++){
        const cost=dist(x[i],centers[j]);
        if(cost<best){idx=j;best=cost}
      }
      if(labels[i]!==idx)changed=true;
      labels[i]=idx;sizes[idx]++;inertia+=best;axpy(totals[idx],x[i],1)
    }
    if(!changed||iter===150)return {labels,inertia,iterations:iter,converged:!changed,largest:Math.max(...sizes)/x.length};
    for(let j=0;j<k;j++)if(sizes[j])centers[j]=totals[j].map(v=>v/sizes[j])
  }
}
function distances(x,idx){
  return idx.map(i=>Float64Array.from(idx,j=>Math.sqrt(dist(x[i],x[j]))))
}
function silhouette(matrix,labels,k){
  const sizes=zeros(k);
  for(const l of labels)sizes[l]++;
  let result=0;
  for(let i=0;i<labels.length;i++){
    const own=labels[i];if(sizes[own]<2)continue;
    const total=zeros(k);
    for(let j=0;j<labels.length;j++)total[labels[j]]+=matrix[i][j];
    let b=Infinity;
    for(let c=0;c<k;c++)if(c!==own&&sizes[c])b=Math.min(b,total[c]/sizes[c]);
    const a=total[own]/(sizes[own]-1);
    result+=(b-a)/Math.max(a,b,1e-12)
  }
  return result/labels.length
}
function main(){
  const data=JSON.parse(read('meta.json'));
  for(const name of ['base','filtered']){
    data[name]={};
    for(const mode of 'AB'){
      const x=lines(name+mode).map(r=>r[0]);
      const {points,variance}=truncated(x,dimension(x),2,14);
      data[name][mode]={points:points.map(row=>Array.from(row,v=>+v.toFixed(7))),variance};
      console.log(name,mode,variance)
    }
  }
  const pairs=lines('paired'),a=pairs.map(r=>r[0]),b=pairs.map(r=>r[1]);
  const svd=truncated(b,Math.max(dimension(a),dimension(b)),32,9);
  const x=multiply(a,svd.basis).map(normalize),y=svd.points.map(normalize);
  const matrices=[x,y].map(v=>distances(v,data.indices));
  const trials=[],memberships=[];
  for(const k of [4,6,8,10,12,15,20]){
    for(const seed of [27,41,83]){
      const initial=plus(x,y,k,seed);
      for(const [j,v] of [x,y].entries()){
        const {labels,...metrics}=fit(v,initial);
        const score=silhouette(matrices[j],data.indices.map(i=>labels[i]),k);
        memberships.push(Array.from(labels));
        trials.push({k,seed,mode:'AB'[j],silhouette:score,...metrics})
      }
    }
    console.log('K',k,'complete');
  }
  data.study={trials,variance:svd.variance};
  fs.writeFileSync(dir+'study.json',JSON.stringify(data));
  fs.writeFileSync(dir+'memberships.json',JSON.stringify(memberships));
}
if(require.main===module)main();
module.exports={truncated,plus,fit,distances,silhouette};

