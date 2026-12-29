// Which towns have something of their own to say, and what: writes tools/own.json, read by build.mjs. node tools/own.mjs [folder of the towns project]
// 1) touched by a reservoir (tools/water.json, by hand)  2) ten times the people of 1960, with 10,000 or more today
// People: censuses and register of the INE. Buildings: Catastro, only those that stand today. Towns whose limits changed after 1950, or whose years in the Catastro are not to be trusted, are left out.
import fs from 'fs'; import vm from 'vm';
const from = process.argv[2] || '../pueblos', ctx = { console }; ctx.window = ctx; vm.createContext(ctx); vm.runInContext(fs.readFileSync(from + '/names.js', 'utf8'), ctx);
const B = ctx.TownNames.book(async f => JSON.parse(fs.readFileSync(`${from}/pack/${f}`, 'utf8'))), L = await B.list(), V = await B.villages(), water = JSON.parse(fs.readFileSync('tools/water.json', 'utf8')), O = {};
const n = x => String(x).replace(/\B(?=(\d{3})+(?!\d))/g, x > 9999 || String(x).length > 3 ? '.' : '');
for (const t of L) {
  if (water[t.id]) { O[t.id] = water[t.id]; continue; } if (['35', '38', '51', '52'].includes(t.id.slice(0, 2))) { continue; }
  const d = JSON.parse(fs.readFileSync(`${from}/pack/${t.id.slice(0, 2)}/${t.id}.json`, 'utf8')), p = Object.fromEntries(d.pop), was = p[1960], now = d.people; if (!was || !p[1950] || (d.comparableSince || 0) > 1950 || d.agesDoubtful) { continue; }
  const up = now >= 10000 && now >= was * 10; if (!up) { continue; }
  const name = t.name.split('|')[0], old = d.years[0].reduce((s, y, i) => s + (y <= 1955 ? d.years[1][i] : 0), 0), dec = [...d.decades].filter(x => x[0] >= 1960).sort((a, b) => b[1] - a[1])[0], say = [];
  const far = v => Math.hypot((v.lon - t.lon) * Math.cos(t.lat * Math.PI / 180), v.lat - t.lat) * 111.2, near = V.filter(v => v.of === t.id && far(v) > .9 && !/urbaniz|diseminad|pol[ií]gono/i.test(v.name)).sort((a, b) => (b.pop || 0) - (a.pop || 0) || b.n - a.n).slice(0, 5);
  say.push(`En ${name} vivían ${n(was)} personas en el censo de 1960. En 2026 viven ${n(now)}.`);
  say.push(old === 0 ? `De los ${n(d.dated)} edificios que hay hoy en el municipio y tienen año en el Catastro, ninguno es de antes de 1956.` : `De los ${n(d.dated)} edificios que hay hoy en el municipio y tienen año en el Catastro, ${old === 1 ? 'solo uno es' : `solo ${n(old)} son`} de antes de 1956. ${dec[0] === 2020 ? `Desde 2020 se han construido ${n(dec[1])}` : `Entre ${dec[0]} y ${dec[0] + 9} se construyeron ${n(dec[1])}`}, más que en ninguna otra década.`);
  if (d.pools >= 150) { say.push(`En la foto de hoy busca los puntos azules: el Catastro cuenta ${n(d.pools)} piscinas en el municipio.`); }
  else if (d.tall && d.tall.floors >= 7) { say.push(d.tall.same > 1 ? `Los edificios de viviendas más altos tienen ${d.tall.floors} plantas.` : `El edificio de viviendas más alto tiene ${d.tall.floors} plantas y es de ${d.tall.year}.`); }
  const many = near.filter(v => v.pop > 0), top = (many.length ? many : near);
  O[t.id] = { say, go: top.map(v => [v.name, v.lat, v.lon]), from: 'INE, Catastro' };
}
fs.writeFileSync('tools/own.json', '{\n' + Object.entries(O).map(([k, v]) => JSON.stringify(k) + ':' + JSON.stringify(v)).join(',\n') + '\n}\n');
const all = Object.values(O); console.log(all.length, 'towns', all.filter(o => o.from[0] === 'h').length, 'water');
