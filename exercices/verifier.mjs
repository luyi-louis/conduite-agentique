// Vérifie les exercices de anonymisation.html, sans navigateur ni rien à installer que Node.
// SPDX-License-Identifier: Apache-2.0 — Copyright 2026 ℓouis
//
//   node verifier.mjs [nombre de tirages, 400 par défaut] [page.html]
//
// Pour chaque exercice, et pour chaque tirage quand ses valeurs se renouvellent :
//   - la réponse juste vaut 100 % ;
//   - la même réponse avec une seule erreur vaut moins de 100 % ;
//   - une réponse vide vaut 0 ;
//   - l'énoncé et le corrigé ne contiennent aucune valeur manquante.
// Sortie : 0 si tout tient, 1 sinon. Ce que le programme ne juge pas : si la réponse dite juste l'est vraiment.
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const tirages = Number(process.argv[2] ?? 400);
const page = readFileSync(process.argv[3] ?? new URL('./anonymisation.html', import.meta.url), 'utf8');
const code = page.split("'use strict';")[1].split('/* ===== 6.')[0];          // les exercices et leur note, sans l'interface
const { EX, THEMES, EXEMPLES, FORMES, question, fr } = vm.runInNewContext(code + '\n;({ EX, THEMES, EXEMPLES, FORMES, question, fr })');

const ecrit = c => c.t ? c.v : fr(c.v, Number.isInteger(c.v) ? 0 : Math.abs(c.v) < .1 ? 4 : Math.abs(c.v) < 10 ? 2 : 1);   // comme une personne arrondirait
const motsATaire = q => { const { mots, groupes } = FORMES.texte.lire(q); return mots.flatMap((m, i) => m.g != null && groupes[m.g].sorte === 'taire' ? [i] : []); };
const juste = {
  qcm: q => ({ c: q.choix.findIndex(c => c[1]) }), multi: q => ({ c: q.choix.flatMap((c, i) => c[1] ? [i] : []) }),
  classer: q => ({ c: q.items.map(x => x[1]) }), ordre: q => ({ o: q.etapes.map((_, i) => i) }), champs: q => ({ v: q.champs.map(ecrit) }),
  texte: q => ({ m: motsATaire(q) }), atelier: q => ({ n: q.best.n }), redaction: q => ({ t: '…', c: q.criteres.map(() => true) }),
};
const uneErreur = {                                                              // la réponse juste, avec une seule faute
  qcm: q => ({ c: q.choix.findIndex(c => !c[1]) }), multi: q => ({ c: juste.multi(q).c.slice(1) }),
  classer: q => ({ c: q.items.map((x, i) => i ? x[1] : (x[1] + 1) % q.cats.length) }), ordre: q => ({ o: [1, 0, ...q.etapes.map((_, i) => i).slice(2)] }),
  champs: q => ({ v: q.champs.map((c, i) => i ? ecrit(c) : c.t === 'choix' ? c.opts.find(o => o !== c.v) : c.t === 'date' ? '01/01/1900' : fr(c.v * 1.5 + 1, 2)) }),
  texte: q => { const g = FORMES.texte.lire(q).groupes.findIndex(x => x.sorte === 'taire'); return { m: motsATaire(q).filter(i => FORMES.texte.lire(q).mots[i].g !== g) }; },
  atelier: q => ({ n: q.cols.map(() => 0) }), redaction: q => ({ t: '…', c: q.criteres.map((_, i) => i > 0) }),
};

const fautes = [], dit = (id, g, t) => fautes.push(`${id}${g ? `, tirage ${g}` : ''} : ${t}`);
let essais = 0;
for (const e of EX) {
  if (!e.retenir) dit(e.id, 0, 'aucune ligne « À retenir »');
  if (!THEMES.some(t => t.id === e.th)) dit(e.id, 0, 'thème inconnu');
  if (e.type === 'qcm' && e.choix.filter(c => c[1]).length !== 1) dit(e.id, 0, 'il faut une seule réponse juste');
  if (e.type === 'classer' && e.items.some(x => !(x[1] in e.cats))) dit(e.id, 0, 'une ligne renvoie à une catégorie absente');
  const vus = new Set();
  for (let g = 1; g <= (e.gen ? tirages : 1); g++) try {
    const q = question(e.id, g * 7919), F = FORMES[q.type], bon = juste[q.type](q), vide = F.vide(q); essais++;
    const n = F.note(q, bon), m = F.note(q, uneErreur[q.type](q)), z = F.note(q, vide);
    if (n !== 1) dit(e.id, g, `la réponse juste est notée ${n}`);
    if (!(m < 1)) dit(e.id, g, `une erreur est notée ${m}`);
    if (z !== 0 && !['ordre', 'atelier'].includes(q.type)) dit(e.id, g, `une réponse vide est notée ${z}`);
    const texte = [q.enonce, q.explique ?? '', q.aide ?? '', F.corrige(q, bon), F.corrige(q, vide)].join(' ');
    const trou = texte.match(/.{0,40}(undefined|NaN|\bnull\b|Infinity|\[object).{0,20}/); if (trou) dit(e.id, g, `valeur manquante : ${trou[0]}`);
    vus.add(q.enonce + JSON.stringify(q.lignes ?? ''));
  } catch (x) { dit(e.id, g, String(x)); }
  if (e.gen && tirages > 20 && vus.size < 5) dit(e.id, 0, `les valeurs se renouvellent peu : ${vus.size} énoncés`);
}
for (const t of THEMES) { if (!EXEMPLES[t.id]) dit(t.id, 0, 'aucun exemple'); if (!EX.some(e => e.th === t.id)) dit(t.id, 0, 'aucun exercice'); }
if (new Set(EX.map(e => e.id)).size !== EX.length) dit('tous', 0, 'deux exercices ont le même identifiant');

for (const t of THEMES) console.log(String(EX.filter(e => e.th === t.id).length).padStart(3), t.nom);
console.log(`${EX.length} exercices, dont ${EX.filter(e => e.gen).length} à valeurs renouvelées ; ${essais} questions notées ; ${fautes.length} faute${fautes.length > 1 ? 's' : ''}`);
fautes.slice(0, 40).forEach(f => console.log('  ' + f));
process.exit(fautes.length ? 1 : 0);
