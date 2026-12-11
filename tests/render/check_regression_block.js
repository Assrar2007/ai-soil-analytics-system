// Renders every measure through the REAL regressionBlock in advisory.js.
// Run: node tests/render/check_regression_block.js [payload.json]
// Catches placeholder leaks and measures that render nothing - the class of
// bug that once shipped a page stuck on 'Loading your farms...'.
const fs = require('fs');
const src = fs.readFileSync(require('path').join(__dirname,'../../frontend/js/advisory.js'), 'utf8');

// Pull regressionBlock out of the real file - no copy, so this tests shipped code.
const start = src.indexOf('function regressionBlock(m)');
const end = src.indexOf('function bindTrendPicker()');
if (start < 0 || end < 0) { console.error('FAIL: regressionBlock not found in advisory.js'); process.exit(1); }
const body = src.slice(start, end);

// The helpers it depends on, matching the app's own behaviour.
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fmt(v,d){return v==null||Number.isNaN(v)?'—':Number(v).toFixed(d);}
// help() comes from help.js, which the page loads before advisory.js.
function help(){return '<button class="help-btn"></button>';}
eval(body);

const data = JSON.parse(fs.readFileSync(process.argv[2] || require('path').join(__dirname,'fixture_trends.json'),'utf8'));
let fails = 0;
for (const [key, m] of Object.entries(data.measures)) {
  let html;
  try { html = regressionBlock(m); }
  catch (e) { console.log(`FAIL ${key}: threw ${e.message}`); fails++; continue; }

  if (typeof html !== 'string' || !html.trim()) { console.log(`FAIL ${key}: rendered nothing`); fails++; continue; }
  if (/undefined|NaN|\[object Object\]/.test(html)) {
    console.log(`FAIL ${key}: leaked a placeholder ->`, html.match(/.{0,60}(undefined|NaN|\[object Object\]).{0,40}/)[0]);
    fails++; continue;
  }
  const sig = m.regression && m.regression.significant;
  const text = html.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
  if (sig && !/Fitted slope/.test(html)) { console.log(`FAIL ${key}: significant but no fit shown`); fails++; continue; }
  if (!sig && !/No trend reported|Not enough readings/.test(html)) {
    console.log(`FAIL ${key}: not significant but gives no reason`); fails++; continue;
  }
  console.log(`  ok ${key.padEnd(15)} ${sig ? 'TREND  ' : 'REFUSED'} | ${text.slice(0,95)}`);
}
console.log(fails ? `\n${fails} FAILED` : '\nAll measures rendered correctly');
process.exit(fails ? 1 : 0);
