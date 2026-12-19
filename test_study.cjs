const assert=require('node:assert/strict');
const {truncated,fit,plus,silhouette,distances}=require('./study.cjs');
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,a+' != '+b);
const x=[[[0,4]],[[1,3]],[[2,2]],[[3,1]]];
const projection=truncated(x,4,2,8);
near(Math.abs(projection.points[0][0]),4);
near(Math.abs(projection.points[1][1]),3);
near(projection.variance,25/30);
const v=[[0],[2],[8],[10]],labels=[0,0,1,1];
const result=fit(v,[0,3]);
assert.deepEqual(Array.from(result.labels),labels);
near(result.inertia,4);
near(silhouette(distances(v,[0,1,2,3]),labels,2),1-1/9-1/7);
assert.equal(new Set(plus(v,v,4,27)).size,4);
assert.deepEqual(plus(v,v,2,27),plus(v,v,2,27));
console.log('SVD, K-Means++, inertia, silhouette OK');

