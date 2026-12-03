const {search, emptyMsg} = require(process.env.PM_LEVERS + '/search_norm.js');
const docs = [{id: 'ham', text: 'Ham pentru câine hamuri harnașament ham caine'}, {id: 'hrana', text: 'Hrană câine hrana uscata caini crochete'}, {id: 'acvariu', text: 'Acvariu filtru încălzitor filtre acvarii'},
  {id: 'cadou', text: 'Cadou pentru iubitor de animale jucarii zgarda set cadou'}, {id: 'nisip', text: 'Nisip pisici litiera nisip aglomerant'}];
const T = [['ham cainn', 'ham'], ['hamuri pentru caini', 'ham'], ['harnes caine', 'ham'], ['filtru acvariu', 'acvariu'], ['acvarii', 'acvariu'], ['cadou animale', 'cadou'], ['nisp litiera', 'nisip'], ['hran cain', 'hrana'], ['cadouri', 'cadou'], ['Hrană pentru câini', 'hrana']];
let bad = 0;
for (const [q, want] of T) { const r = search(q, docs); if (!r.length || r[0].id !== want) { bad++; console.log('FAIL', q, JSON.stringify(r.slice(0, 2))); } }
if (search('zzzz qqqq', docs).length) { bad++; console.log('FAIL nonsense must be empty'); }
if (!emptyMsg.includes('Nu am găsit')) bad++;
const {parseSize, searchSized} = require(process.env.PM_LEVERS + '/search_norm.js');
const P1 = parseSize('andrele 4 mm'), P2 = parseSize('Nasturi 22 mm'), P3 = parseSize('fermoar 2,5 cm'), P4 = parseSize('ata de cusut');
if (P1.value !== 4 || P1.unit !== 'mm' || P1.words !== 'andrele' || P2.value !== 22 || P3.value !== 2.5 || P4.value !== null) { bad++; console.log('FAIL parseSize', JSON.stringify([P1, P2, P3, P4])); }
const items = [{id: 1, t: 'andrele', mm: 4}, {id: 2, t: 'andrele', mm: 4.5}, {id: 3, t: 'andrele', mm: 7}, {id: 4, t: 'andrele', mm: null}, {id: 5, t: 'andrele set', mm: [3, 4, 5]}];
const R = searchSized('andrele 4 mm', [{id: 'a', text: 'andrele tricotat'}], items, (it, u) => u === 'mm' ? it.mm : null);
if (R.exact.map(x => x.id).join() !== '1,5' || R.near.map(x => x.id).join() !== '2' || R.unknown.map(x => x.id).join() !== '4' || R.kind[0].id !== 'a') { bad++; console.log('FAIL searchSized', JSON.stringify(R)); }
// iter 05 (L61): decimal comma = decimal point as one token
const D = search('filament 2,85 mm', [{id: 'f', text: 'Filament 3D PLA 2.85 mm 750 g'}, {id: 'h', text: 'Hotend pentru 1,75 mm'}]);
if (!D.length || D[0].id !== 'f') { bad++; console.log('FAIL decimal comma', JSON.stringify(D)); }
if (search('2.85', [{id: 'x', text: 'bobina 2,85 mm'}]).length !== 1) { bad++; console.log('FAIL decimal point vs comma'); }
{ const {unglueQuery, searchWithModel} = require(process.env.PM_LEVERS + '/search_norm.js');
  for (const [q, e] of [['iphone15pro', 'iphone 15 pro'], ['s24fe', 's24 fe'], ['15promax', '15 pro max'], ['husa s24+', 'husa s24 plus'], ['note13pro', 'note 13 pro'], ['iphone 15pro', 'iphone 15 pro'], ['cablu usb c', 'cablu usb c'], ['incarcator 25w', 'incarcator 25w'], ['galaxy s24fe', 'galaxy s24 fe']]) if (unglueQuery(q) !== e) { bad++; console.log('FAIL unglue', q, unglueQuery(q)); }
  const D2 = [{id: 'a', text: 'Husa Samsung Galaxy S24 FE'}, {id: 'b', text: 'Husa Apple iPhone 15 Pro'}, {id: 'c', text: 'Husa Xiaomi Redmi Note 14 5G'}];
  if (!search(unglueQuery('s24fe'), D2).length || search(unglueQuery('s24fe'), D2)[0].id !== 'a') { bad++; console.log('FAIL s24fe finds the S24 FE case'); }
  if (searchWithModel('husa redmi note 14', D2, ['iphone 15']).length < 1) { bad++; console.log('FAIL typed text must still search when a model is set'); }
}
{ // v20 (L121, 11b): the multiplication sign of a bolt pattern («5×112») is the letter the buyer types («5x112»)
  const D3 = [{id: 'p', text: 'DISTANTIERE ROTI 5×112 20MM PRINDERE DUBLA'}, {id: 'q', text: 'DISTANTIERE ROTI 5×114,3 15MM'}];
  const r = search('5x112', D3); if (!r.length || r[0].id !== 'p') { bad++; console.log('FAIL 5x112 finds 5×112', JSON.stringify(r)); }
  if (search('5x114.3', D3).map(x => x.id)[0] !== 'q') { bad++; console.log('FAIL 5x114.3 finds 5×114,3'); }
}
console.log(bad ? 'FAILED ' + bad : 'OK'); process.exit(bad ? 1 : 0);
