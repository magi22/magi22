// Activité GitHub de magi22 sur douze mois (image SVG), lue sur le calendrier public des contributions : aucun jeton.
// Les contributions privées n'y comptent que si « Private contributions » est coché sur le profil.
// Mise en cache une heure chez Vercel. Polices : api/_polices.js (outils/fabriquer.py). Thème : ?theme=light|dark.
const { css: POLICES } = require('./_polices.js');

const THEMES = {
  light: { card: '#F3F5F8', line: '#D8DEE6', ink: '#151B24', mute: '#5A6576', acc: '#2E5E9E', accbg: '#E2EAF5', orange: '#FE7202' },
  dark: { card: '#161A20', line: '#2B323C', ink: '#E6EAEF', mute: '#8F9AA7', acc: '#8EADD6', accbg: '#1B293B', orange: '#FE7202' },
};
const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
const nf = (n) => n.toLocaleString('fr-FR');
const court = (iso) => `${+iso.slice(8, 10)} ${MOIS[+iso.slice(5, 7) - 1]}`;

async function jours(essais = 2) {
  // relance une fois : un aller-retour réseau vers github.com échoue parfois sans raison durable (constaté en test)
  for (let i = 1; i <= essais; i++) {
    try {
      const r = await fetch('https://github.com/users/magi22/contributions', { headers: { 'user-agent': 'cv-en-direct' } });
      if (!r.ok) throw new Error(`GitHub ${r.status}`);
      const html = await r.text();
      const bulles = {};
      for (const m of html.matchAll(/<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<\/tool-tip>/g)) {
        const k = m[2].match(/(\d[\d,]*) contributions?/);
        bulles[m[1]] = k ? +k[1].replace(/,/g, '') : 0;
      }
      const liste = (html.match(/<td\b[^>]*\bdata-date="[^"]+"[^>]*>/g) || []).map((td) => ({
        date: td.match(/data-date="([^"]+)"/)[1],
        n: bulles[(td.match(/\bid="([^"]+)"/) || [])[1]] ?? 0,
      }));
      if (!liste.length) throw new Error('calendrier vide');
      return liste.sort((a, b) => (a.date < b.date ? -1 : 1));
    } catch (e) {
      if (i === essais) throw e;
    }
  }
}

function stats(j) {
  const total = j.reduce((s, d) => s + d.n, 0);
  let record = 0, suite = 0;
  for (const d of j) { suite = d.n ? suite + 1 : 0; record = Math.max(record, suite); }
  let i = j.length - 1;
  if (i >= 0 && !j[i].n) i--; // la journée d'aujourd'hui n'est pas finie : la série part d'hier
  let serie = 0;
  while (i >= 0 && j[i].n) { serie++; i--; }
  const meilleur = j.reduce((a, d) => (d.n > a.n ? d : a), { n: 0, date: '' });
  const semaines = [];
  for (let k = 0; k < j.length; k += 7) semaines.push({ date: j[k].date, n: j.slice(k, k + 7).reduce((s, d) => s + d.n, 0) });
  return { total, record, serie, meilleur, semaines };
}

function dessin(p, S) {
  const X0 = 404, X1 = 972, Y0 = 76, Y1 = 176;
  const max = Math.max(1, ...S.semaines.map((s) => s.n));
  const pts = S.semaines.map((s, k) => [X0 + (k * (X1 - X0)) / (S.semaines.length - 1), Y1 - (s.n / max) * (Y1 - Y0)]);
  const ligne = pts.map(([x, y], k) => `${k ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');
  let L = 0;
  for (let k = 1; k < pts.length; k++) L += Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]);
  const css = `@keyframes trace{from{stroke-dashoffset:${L.toFixed(0)}}}.trace{stroke-dasharray:${L.toFixed(0)};animation:trace 2.4s cubic-bezier(.3,.7,.3,1) .3s both}`
    + '@keyframes aire{from{opacity:0}}.aire{animation:aire 1.2s ease-out 1.4s both}';
  const bloc = (x, y, val, lib, col) => `<text x="${x}" y="${y}" class="titre" font-size="34" fill="${col}">${val}</text>`
    + `<text x="${x}" y="${y + 22}" class="texte" font-size="13" fill="${p.mute}">${lib}</text>`;
  let corps = bloc(28, 100, nf(S.total), 'contributions en 12 mois', p.acc)
    + bloc(212, 100, nf(S.serie), `jour${S.serie > 1 ? 's' : ''} d’affilée, en cours`, p.ink)
    + bloc(28, 176, nf(S.record), `jour${S.record > 1 ? 's' : ''} d’affilée, record`, p.ink)
    + bloc(212, 176, nf(S.meilleur.n), `contributions le ${court(S.meilleur.date)}`, p.ink);
  corps += `<line x1="${X0}" y1="${Y1}" x2="${X1}" y2="${Y1}" stroke="${p.line}"/>`
    + `<line x1="${X0}" y1="${Y0}" x2="${X1}" y2="${Y0}" stroke="${p.line}" stroke-dasharray="2 4"/>`
    + `<path class="aire" d="${ligne}L${X1} ${Y1}L${X0} ${Y1}Z" fill="${p.accbg}"/>`
    + `<path class="trace" d="${ligne}" fill="none" stroke="${p.acc}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>`;
  const k = S.semaines.findIndex((s) => s.n === max);
  corps += `<circle cx="${pts[k][0].toFixed(1)}" cy="${pts[k][1].toFixed(1)}" r="4.5" fill="${p.orange}"/>`
    + `<text x="${Math.min(pts[k][0], X1 - 4).toFixed(1)}" y="${Y0 - 9}" text-anchor="${pts[k][0] > X1 - 60 ? 'end' : 'middle'}" class="mono" font-size="10.5" fill="${p.mute}">${nf(max)} / semaine</text>`;
  let dernier = -99;
  const mois_de = (i) => +S.semaines[i].date.slice(5, 7);
  S.semaines.forEach((s, i) => {
    const mois = mois_de(i);
    // un mois s'affiche à sa première semaine ; la toute première semaine seulement si la suivante est du même mois
    if (i ? mois === mois_de(i - 1) : S.semaines.length > 1 && mois !== mois_de(1)) return;
    if (pts[i][0] - dernier < 34) return;
    dernier = pts[i][0];
    corps += `<text x="${pts[i][0].toFixed(1)}" y="198" class="mono" font-size="10.5" fill="${p.mute}">${MOIS[mois - 1]}</text>`;
  });
  return { css, corps };
}

module.exports = async (req, res) => {
  const p = THEMES[new URL(req.url, 'http://x').searchParams.get('theme')] || THEMES.light;
  let titre = 'Activité GitHub de magi22', css = '', corps = '', cache = 's-maxage=3600, stale-while-revalidate=86400';
  try {
    const S = stats(await jours());
    if (!S.semaines.length) throw new Error('calendrier vide');
    ({ css, corps } = dessin(p, S));
    const j = (n) => `${nf(n)} jour${n > 1 ? 's' : ''}`;
    titre += ` : ${nf(S.total)} contributions en 12 mois, série en cours de ${j(S.serie)}, record de ${j(S.record)}`;
  } catch (e) {
    console.error('activite.js:', e); // sinon un échec reste invisible : le badge se replie sans jamais dire pourquoi
    corps = `<text x="500" y="128" text-anchor="middle" class="texte" font-size="15" fill="${p.mute}">Activité à retrouver sur github.com/magi22</text>`;
    cache = 's-maxage=300';
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="220" viewBox="0 0 1000 220" role="img" aria-label="${titre}">`
    + `<title>${titre}</title><style>${POLICES}${css}@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>`
    + `<rect x=".5" y=".5" width="999" height="219" rx="16" fill="${p.card}" stroke="${p.line}"/>`
    + `<text x="28" y="38" class="mono" font-size="11" letter-spacing="1.6" fill="${p.acc}">ACTIVITÉ GITHUB · 12 DERNIERS MOIS</text>`
    + `<text x="972" y="38" text-anchor="end" class="mono" font-size="11" fill="${p.mute}">github.com/magi22</text>`
    + `<line x1="1" y1="54" x2="999" y2="54" stroke="${p.line}"/>${corps}</svg>`;
  res.setHeader('Content-Type', 'image/svg+xml; charset=utf-8');
  res.setHeader('Cache-Control', `public, max-age=0, ${cache}`);
  res.end(svg);
};
module.exports.stats = stats; // exposé pour direct/api/activite.test.js (logique sans dépendance réseau)
