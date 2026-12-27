// Run with Node.js against a trusted local checkout of FIRST's calculator.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const dir = process.argv[2];
const pin = 'c5b0d409ae9f57c44264c6ce5f27d89298e1d32a';
const files = ['metrics.js','cvss_lookup.js','max_composed.js','max_severity.js','cvss_score.js'];
const git = (...args) => execFileSync('git',['-C',dir,...args],{encoding:'utf8'});
assert.equal(git('rev-parse','HEAD').trim(),pin);
const src = files.map(f => git('show',pin+':'+f)).join('\n');
const [metrics,score] = new Function(src+'\nreturn [expectedMetricOrder, v=>cvss_score(v,cvssLookup_global,maxSeverity,macroVector(v))]')();
const keys = ['AV','AC','AT','PR','UI','VC','VI','VA','SC','SI','SA'];
assert.deepEqual(keys.map(k=>metrics[k].join('')),['NALP','LH','NP','NLH','NPA',...Array(6).fill('HLN')]);
const v = Object.fromEntries(Object.keys(metrics).map(k=>[k,'X']));
const bins = Array.from({length:729},()=>({count:0,max:-1,min:101}));
// Optional cross-check. Only use a trusted checkout of the indicated revision.
const alternate=process.argv[3];
let otherScore,differences=0;
const otherBins=bins.map(()=>({max:-1,min:101}));
if(alternate) {
  const otherPin='b0930b7646be5892492df16ba81cd8d8423eb49a';
  const code=execFileSync('git',['-C',alternate,'show',otherPin+':cvss40.js'],{encoding:'utf8'});
  const mod={exports:{}};
  new Function('module',code)(mod);
  otherScore=()=>new mod.exports.CVSS40('CVSS:4.0/'+keys.map(k=>k+':'+v[k]).join('/')).score;
}
// CVSS v4.0 qualitative bands in tenths: None, Low, Medium, High, Critical.
const band=n=>n===0?0:n<40?1:n<70?2:n<90?3:4;
const histogram=Array(101).fill(0);
let total=0,critical=0,high=0,inside=0;
function walk(i,id) {
  if(i===keys.length) {
    const n=Number(score(v))*10;
    assert(Number.isInteger(n) && n>=0 && n<=100);
    bins[id].count++;
    bins[id].min=Math.min(bins[id].min,n);
    histogram[n]++;
    if(otherScore) {
      const a=10*otherScore();
      assert(Number.isInteger(a) && a>=0 && a<=100);
      if(a!==n) differences++;
      // Every difference is Red Hat scoring exactly 0.1 higher, in the same band.
      assert(a===n || a===n+1);
      assert.equal(band(a),band(n));
      assert.equal(a<40,n<40);
      assert.equal(a===0,n===0);
      otherBins[id].min=Math.min(otherBins[id].min,a);
      otherBins[id].max=Math.max(otherBins[id].max,a);
    }
    assert.equal(n===0,id===0);
    bins[id].max=Math.max(bins[id].max,n);
    total++;
    if(n>=90) critical++;
    else if(n>=70) high++;
    if(keys.slice(5).every(k=>v[k]!=='H')) {
      inside++;
      assert(n<70);
    }
    return;
  }
  const k=keys[i];
  for (const x of metrics[k]) {
    v[k]=x;
    walk(i+1,i<5?id:id*3+'NLH'.indexOf(x));
  }
}
walk(0,0);
assert.equal(total,104976);
assert(bins.every(b=>b.count===144));
const maxima=bins.map(b=>b.max);
console.log({total,critical,below90:maxima.filter(n=>n<90).length});
const lean=fs.readFileSync(path.join(__dirname,'CapstanVerification','SB1.lean'),'utf8');
const packed=BigInt(lean.match(/def packed : Nat := ([0-9]+)/)[1]);
const table=bins.map((_,i)=>Number((packed >> BigInt(7*i)) & 127n));
assert.equal(packed >> BigInt(7*729),0n);
assert.deepEqual(table,maxima);
assert.equal(critical,2557);
assert.equal(maxima.filter(n=>n<90).length,344);
console.log('All 729 maxima agree with the Lean input table.');
// SB-2. Reconstruct the six impacts from the base-three row number.
assert.equal(inside,64*144);
for (const [i,n] of maxima.entries()) {
  const levels=i.toString(3).padStart(6,'0');
  if (levels.includes('2')) assert(n>=77);
  else assert.equal(n,i===0 ? 0 : 69);
}
assert.equal(maxima.filter(n=>n<70).length,64);
console.log({high,inside,below70:maxima.filter(n=>n<70).length});
// SB-3 and SB-4. Distinguish individual assignments from uniform bounds.
const count=(lo,hi)=>histogram.slice(lo,hi+1).reduce((a,b)=>a+b,0);
const minima=bins.map(b=>b.min);
console.log({none:histogram[0],low:count(1,39),medium:count(40,69),
  possibleBelow40:minima.filter(n=>n<40).length,at39:histogram[39]});
const sb34=fs.readFileSync(path.join(__dirname,'CapstanVerification','SB34.lean'),'utf8');
const packedMin=BigInt(sb34.match(/def packedMin : Nat := ([0-9]+)/)[1]);
assert.equal(packedMin >> BigInt(7*729),0n);
assert.deepEqual(bins.map((_,i)=>Number((packedMin >> BigInt(7*i)) & 127n)),minima);
assert.deepEqual([count(0,0),count(1,39),count(40,69),high,critical],[144,15438,57559,29278,2557]);
assert.equal(minima.filter(n=>n<40).length,216);
assert.equal(maxima.filter(n=>n<40).length,1);
assert.equal(maxima.filter(n=>n===0).length,1);
assert(histogram[24]>0 && count(25,39)===0);
if(otherScore) {
  assert.deepEqual(otherBins.map(b=>b.min),minima);
  assert.deepEqual(otherBins.map(b=>b.max),maxima);
  assert.equal(differences,522);
  console.log({differences,thresholdDisagreements:0,extremaDisagreements:0});
}
