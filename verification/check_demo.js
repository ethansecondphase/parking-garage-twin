// Runs the demo's own engine headless and compares it with the SimPy replications.
const fs=require('fs'),h=fs.readFileSync(__dirname+'/../demo/index.html','utf8');
eval(h.match(/<script id="engine">([\s\S]*?)<\/script>/)[1]+';globalThis.batch=batch;globalThis.Sim=Sim;globalThis.tri=tri;globalThis.rng=rng');
const R=JSON.parse(fs.readFileSync(__dirname+'/results.json'));
for(const c of[1,2,3]){const b=batch(c,8,1000);console.log(c,['mean','late','util','queue','delivered'].map(k=>`${k} js ${b[k].toFixed(2)} simpy ${R[c][k].mean.toFixed(2)}`).join(' | '))}
const r=rng(3);let s=0;for(let i=0;i<2e5;i++)s+=tri(r(),6,9,14);console.log('mean cycle',(s/2e5).toFixed(3),'expected',(29/3).toFixed(3));
const a=new Sim(2,1,8);a.advance(240);const b=new Sim(3,1,8);b.advance(240);console.log('same evening: arrivals',a.n,b.n,'first cycles equal',a.done[0].s===b.done[0].s);
// M/M/c-style bound: low load wait tends to the bare cycle; conservation
console.log('conservation',a.n===a.done.length+a.jobs.length+a.q.length);
