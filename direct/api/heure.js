// Horloge du profil GitHub : la date du jour et l'heure de quatre villes, servies en direct (image SVG).
// Les aiguilles tournent en CSS à partir de l'heure du serveur ; les minutes changent seules pendant une heure.
// Polices : api/_polices.js, généré par outils/fabriquer.py. Thème : ?theme=light (défaut) ou ?theme=dark.
const { css: POLICES } = require('./_polices.js');

const THEMES = {
  light: { card: '#F3F5F8', card2: '#FFFFFF', line: '#D8DEE6', ink: '#151B24', ink2: '#3D4859', mute: '#5A6576', acc: '#2E5E9E', soleil: '#E39A2D', lune: '#7D8896' },
  dark: { card: '#161A20', card2: '#101317', line: '#2B323C', ink: '#E6EAEF', ink2: '#B4BDC8', mute: '#8F9AA7', acc: '#8EADD6', soleil: '#F0B85A', lune: '#B4BDC8' },
};
const VILLES = [
  { nom: 'Dakar', tz: 'Africa/Dakar' },
  { nom: 'Paris', tz: 'Europe/Paris' },
  { nom: 'Montréal', tz: 'America/Toronto' },
  { nom: 'Dubaï', tz: 'Asia/Dubai' },
];
const LH = 32; // pas de la bande des minutes

module.exports = (req, res) => {
    const p =THEMES[new URL(req.url, 'http://x').searchParams.get('theme')] || THEMES.light;
    const t = Date.now();
    const sec = (t % 60000) / 1000; // secondes écoulées dans la minute (les mêmes dans les quatre villes)
    const date = new Intl.DateTimeFormat('fr-FR', { timeZone: 'Africa/Dakar', weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(t);
    const jour = date.charAt(0).toUpperCase() + date.slice(1);
    let css = `@keyframes min{to{transform:translateY(-${60 * LH}px)}}.min{animation:min 3600s steps(60,end) -${sec.toFixed(2)}s 1 both}`;
    let corps = `<rect x=".5" y=".5" width="999" height="95" rx="16" fill="${p.card}" stroke="${p.line}"/>`
      + `<text x="28" y="40" class="mono" font-size="11" letter-spacing="1.6" fill="${p.acc}">AUJOURD’HUI À DAKAR</text>`
      + `<text x="28" y="68" class="fort" font-size="18.5" fill="${p.ink}">${jour}</text>`
      + `<line x1="300" y1="22" x2="300" y2="74" stroke="${p.line}"/>`;
    const resume = [];
    VILLES.forEach((v, i) => {
      const x = 318 + i * 168, cx = x + 24, cy = 48;
      const hm = new Intl.DateTimeFormat('fr-FR', { timeZone: v.tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
      const o = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: v.tz, hour: 'numeric', minute: 'numeric', second: 'numeric', hourCycle: 'h23', timeZoneName: 'shortOffset' })
        .formatToParts(t).map((q) => [q.type, q.value]));
      const h = +o.hour, m = +o.minute, s = +o.second + (t % 1000) / 1000;
      const decalage = o.timeZoneName.replace('-', '−'); // GMT, GMT+1, GMT−5…
      resume.push(`${v.nom} ${hm.format(t)} (${decalage})`);
      // cadran : contour (accent pour Dakar), 12 repères, aiguilles qui partent de l'heure du serveur
      corps += `<circle cx="${cx}" cy="${cy}" r="21" fill="${p.card2}" stroke="${i === 0 ? p.acc : p.line}" stroke-width="${i === 0 ? 2 : 1.2}"/>`;
      for (let k = 0; k < 12; k++) {
        const a = (k * Math.PI) / 6, r1 = k % 3 ? 17.2 : 15.2;
        corps += `<line x1="${(cx + r1 * Math.sin(a)).toFixed(1)}" y1="${(cy - r1 * Math.cos(a)).toFixed(1)}" x2="${(cx + 19 * Math.sin(a)).toFixed(1)}" `
          + `y2="${(cy - 19 * Math.cos(a)).toFixed(1)}" stroke="${p.mute}" stroke-width="${k % 3 ? 0.9 : 1.6}" stroke-linecap="round"/>`;
      }
      const angles = [((h % 12) + m / 60 + s / 3600) * 30, (m + s / 60) * 6, s * 6];
      [[9, 2.6, p.ink, 43200, 0], [13.5, 1.8, p.ink, 3600, 0], [15.5, 1, p.acc, 60, 4]].forEach(([long, ep, col, duree, queue], j) => {
        const k = `r${i}${j}`;
        css += `@keyframes ${k}{from{transform:rotate(${angles[j].toFixed(2)}deg)}to{transform:rotate(${(angles[j] + 360).toFixed(2)}deg)}}`
          + `.${k}{animation:${k} ${duree}s linear infinite;transform-origin:${cx}px ${cy}px}`;
        corps += `<line class="${k}" x1="${cx}" y1="${cy + queue}" x2="${cx}" y2="${cy - long}" stroke="${col}" stroke-width="${ep}" stroke-linecap="round"/>`;
      });
      corps += `<circle cx="${cx}" cy="${cy}" r="2.2" fill="${p.acc}"/>`;
      // l'heure en chiffres : une bande de 61 minutes qui avance d'un cran à chaque minute
      let lignes = '';
      for (let k = 0; k <= 60; k++) {
        lignes += `<text x="${x + 56}" y="${cy - 2 + k * LH}" class="titre" font-size="25" fill="${p.ink}">${hm.format(t + k * 60000)}</text>`;
      }
      corps += `<clipPath id="c${i}"><rect x="${x + 54}" y="${cy - 26}" width="92" height="30"/></clipPath><g clip-path="url(#c${i})"><g class="min">${lignes}</g></g>`;
      corps += `<text x="${x + 56}" y="${cy + 24}" class="fort" font-size="12.5" fill="${p.ink2}">${v.nom}<tspan class="mono" font-size="10.5" fill="${p.mute}"> · ${decalage}</tspan></text>`;
      // jour ou nuit dans cette ville
      const ix = x + 152, iy = cy - 13;
      if (h >= 7 && h < 19) {
        corps += `<circle cx="${ix}" cy="${iy}" r="3.6" fill="${p.soleil}"/>`;
        for (let k = 0; k < 8; k++) {
          const a = (k * Math.PI) / 4;
          corps += `<line x1="${(ix + 5.4 * Math.cos(a)).toFixed(1)}" y1="${(iy + 5.4 * Math.sin(a)).toFixed(1)}" x2="${(ix + 7.4 * Math.cos(a)).toFixed(1)}" `
            + `y2="${(iy + 7.4 * Math.sin(a)).toFixed(1)}" stroke="${p.soleil}" stroke-width="1.3" stroke-linecap="round"/>`;
        }
      } else {
        corps += `<circle cx="${ix}" cy="${iy}" r="5.4" fill="${p.lune}"/><circle cx="${ix + 2.8}" cy="${iy - 2}" r="4.6" fill="${p.card}"/>`;
      }
    });
    const titre = `${jour} : ${resume.join(', ')}`;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="96" viewBox="0 0 1000 96" role="img" aria-label="${titre}">`
      + `<title>${titre}</title><style>${POLICES}${css}@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>${corps}</svg>`;
    res.setHeader('Content-Type', 'image/svg+xml; charset=utf-8');
    res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate, max-age=0');
    res.end(svg);
};
