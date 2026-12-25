// Contrôle de stats() : la série, le record et le total affichés sur le CV (direct/api/activite.js).
// Lancer : node direct/api/activite.test.js
const assert = require('node:assert/strict');
const { stats } = require('./activite.js');

const jour = (date, n) => ({ date, n });

// Aujourd'hui à 0 contribution (journée pas finie) : la série repart d'hier, pas cassée par le 0 du jour même.
{
  const j = [1, 0, 1, 2, 0, 4, 5, 2, 0].map((n, i) => jour(`j${i}`, n));
  const r = stats(j);
  assert.equal(r.total, 15, 'total');
  assert.equal(r.record, 3, 'record (4,5,2)');
  assert.equal(r.serie, 3, 'série en cours (4,5,2), le 0 du jour même ignoré');
  assert.equal(r.meilleur.n, 5, 'meilleur jour');
  assert.deepEqual(r.semaines.map((s) => s.n), [13, 2], 'découpage par semaines de 7 jours');
}

// Aujourd'hui a déjà des contributions : il compte dans la série en cours.
{
  const j = [1, 1, 0, 2, 3].map((n, i) => jour(`j${i}`, n));
  const r = stats(j);
  assert.equal(r.serie, 2, 'série en cours (2,3), le jour même compte');
  assert.equal(r.record, 2);
}

// Aucune contribution : pas d'exception, tout à zéro.
{
  const j = [0, 0, 0].map((n, i) => jour(`j${i}`, n));
  const r = stats(j);
  assert.equal(r.total, 0);
  assert.equal(r.record, 0);
  assert.equal(r.serie, 0);
  assert.equal(r.meilleur.n, 0);
}

// Calendrier vide : aucune exception (le code appelant bascule sur le message de repli).
{
  const r = stats([]);
  assert.equal(r.total, 0);
  assert.equal(r.serie, 0);
  assert.deepEqual(r.semaines, []);
}

console.log('OK : activite.test.js');
