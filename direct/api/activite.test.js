// Contrôle de stats() (direct/api/activite.js) : les chiffres affichés sur le badge GitHub, jamais testés jusqu'ici.
// Lancer : node direct/api/activite.test.js
const assert = require('node:assert');
const { stats } = require('./activite.js');

const jour = (date, n) => ({ date, n });
const dates14 = Array.from({ length: 14 }, (_, i) => `2026-01-${String(i + 1).padStart(2, '0')}`);
const jours = (ns) => dates14.map((date, i) => jour(date, ns[i]));

// deux semaines : record de 3 jours d'affilée (jours 3-5), puis une coupure, puis une autre série de 2 (jours 11-12) ;
// aujourd'hui (dernier jour, le 14) est à 0 : la série en cours part donc d'hier (le 13), qui vaut 0 → série = 0.
{
  const S = stats(jours([1, 0, 2, 4, 1, 0, 0, 0, 0, 0, 3, 5, 0, 0]));
  assert.strictEqual(S.total, 16, 'total : somme de tous les jours');
  assert.strictEqual(S.record, 3, 'record : la plus longue série de jours consécutifs à au moins 1 contribution');
  assert.strictEqual(S.serie, 0, "série en cours : hier (jour 13) est à 0, donc pas de série même si aujourd'hui ne compte pas");
  assert.strictEqual(S.meilleur.n, 5, 'meilleur jour : la plus grande valeur');
  assert.strictEqual(S.meilleur.date, '2026-01-12', 'meilleur jour : sa date');
  assert.strictEqual(S.semaines.length, 2, 'deux semaines de 7 jours');
  assert.strictEqual(S.semaines[0].n, 1 + 0 + 2 + 4 + 1 + 0 + 0, 'semaine 1 : somme des 7 premiers jours');
  assert.strictEqual(S.semaines[1].n, 0 + 0 + 0 + 3 + 5 + 0 + 0, 'semaine 2 : somme des 7 jours suivants');
}

// aujourd'hui a déjà une contribution : la série en cours doit le compter, pas seulement les jours précédents.
{
  const S = stats(jours([0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2]));
  assert.strictEqual(S.serie, 5, "série en cours : aujourd'hui (2) compte, on remonte tant que n > 0");
  assert.strictEqual(S.record, 5, 'record : ici la série en cours est aussi la plus longue');
}

// aujourd'hui (0) n'est pas compté, mais hier (une contribution isolée) l'est : la série en cours vaut 1, pas 0.
{
  const S = stats(jours([3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0]));
  assert.strictEqual(S.record, 3, 'record : la série du début, même si elle est déjà terminée');
  assert.strictEqual(S.serie, 1, "série en cours : aujourd'hui (0) est ignoré, hier (une contribution) compte pour 1");
}

console.log('activite.test.js : tous les contrôles de stats() passent');
