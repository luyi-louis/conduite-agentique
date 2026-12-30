# S'exercer à l'anonymisation

Une page pour apprendre à retirer d'un document ce qu'il ne doit pas dire, et pour vérifier que l'on sait le faire : dix exemples commentés, 83 exercices corrigés, une évaluation notée. Elle suit le chapitre 3 du livre [Conduite agentique](../README.md).

*In English: a single-page, offline trainer (in French) on anonymising documents and data: 10 worked examples, 83 self-marked exercises, a graded test. Apache 2.0.*

![Un texte corrigé : les passages trouvés, oubliés, et marqués en trop](corrected-example.png)

## Commencer

1. Ouvrir [`anonymisation.html`](anonymisation.html), puis le bouton **Download raw file**, en haut à droite du code.
2. Double-cliquer sur le fichier téléchargé : il s'ouvre dans le navigateur.

Rien à installer, aucun compte, aucune connexion. La page n'envoie rien : les résultats restent dans le navigateur. Sur une tablette, l'ouvrir dans un navigateur ; si l'onglet **Résultats** dit qu'ils ne sont pas gardés d'une visite à l'autre, copier le bilan avant de fermer.

## Ce que l'on y apprend

| Thème | La question |
|---|---|
| Nommer ce que l'on obtient | Supprimer, masquer, pseudonymiser, anonymiser : que vient-on de faire ? |
| Où se cachent les valeurs | Quels endroits du fichier faut-il ouvrir avant de dire « rien trouvé » ? |
| Chercher | Comment retrouver toutes les écritures d'une même valeur ? |
| Remplacer | De quoi le lecteur a-t-il encore besoin, et quel geste suffit ? |
| Cacher un nombre | Pourquoi un prix déformé se retrouve-t-il ? |
| Réécrire, puis relire | La valeur est-elle retirée, ou seulement couverte ? |
| Mesurer ce qui reste | Combien de lignes restent reconnaissables sans aucun nom ? |
| Attaquer sa propre copie | Qu'apprend un lecteur malin ? |
| Publier un chiffre | Quand une moyenne livre-t-elle une personne ? |
| Décider, et qui décide | Que fait le programme, que fait l'agent, que fait la personne ? |

Chaque thème commence par un exemple. Trois niveaux : base, moyen, difficile. Les calculs demandent une calculatrice, parfois une puissance ou un logarithme ; la formule est donnée. L'onglet **Mots** définit les termes techniques.

L'**évaluation** tire 10, 20 ou 30 questions, réparties entre les thèmes choisis, et ne corrige qu'à la fin. On peut la quitter et la reprendre.

## Comment les réponses sont corrigées

Tout est corrigé par la page elle-même, avec des règles fixes, sans intelligence artificielle. La même réponse reçoit toujours la même note.

| Forme | Ce que l'on fait | La note |
|---|---|---|
| Choix | cocher une réponse | juste ou faux |
| Choix multiples | cocher toutes les bonnes | une bonne case compte, une case en trop en annule une |
| Classement | ranger chaque ligne dans une catégorie | la part de lignes bien rangées |
| Ordre | remettre des étapes en ordre | 100 % si toutes les paires d'étapes sont dans le bon sens, 0 si la moitié seulement ou moins |
| Calcul | donner un ou plusieurs nombres | la part de nombres justes, à l'arrondi près |
| Texte à marquer | cliquer sur les mots à taire | un oubli coûte autant que quatre fausses alertes, et plafonne la note à 75 % |
| Atelier | élargir les colonnes d'un tableau jusqu'aux seuils | 0 si les seuils ne sont pas tenus ; sinon 100 %, moins 15 points par cran inutile, et jamais moins de 50 % |
| Rédaction | écrire un message, un rapport, un plan | la page montre une réponse possible, et l'on coche soi-même les points tenus |

**Pourquoi un oubli coûte plus cher.** Une fausse alerte coûte une minute à la personne qui relit. Un nom oublié ne se rattrape pas.

**Après la note**, chaque ligne du corrigé dit *pourquoi*, y compris pour les réponses qu'il ne fallait pas choisir. Une phrase résume ce qu'il faut garder, et un renvoi donne la section du livre. Un exercice est dit « réussi » à partir de 80 %. Les rédactions, qui se notent soi-même, ne sont pas dans l'évaluation.

## Comment les exercices sont faits

- **Tout est inventé** : noms, lieux, prix, dossiers. Les numéros de téléphone viennent des tranches réservées à la fiction.
- **Les 24 calculs et ateliers changent de valeurs** à chaque essai : on refait le raisonnement, pas la réponse. Les valeurs viennent d'un numéro de départ ; le même numéro redonne la même question, ce qui permet de revoir une évaluation passée.
- **Dans un texte à marquer**, chaque passage porte sa raison : à taire, à garder bien qu'il attire l'œil, ou à discuter. Ce dernier ne compte pas dans la note.
- **Un programme les vérifie.** `node verifier.mjs` répond à chaque exercice, sur 400 tirages quand les valeurs changent : la réponse juste doit valoir 100 %, la même avec une erreur doit valoir moins, une réponse vide doit valoir 0. On l'a essayé sur des pages sabotées exprès.
- **Ce que ce programme ne voit pas** : une réponse dite juste qui ne le serait pas. Avant publication, une autre session d'intelligence artificielle a donc refait 78 exercices sans voir le corrigé. Elle était d'accord sur 76, et ses remarques ont fait reprendre plusieurs dizaines de passages : énoncés ambigus, phrases trop fortes, mots jamais définis. Aucune personne du métier ne les a encore relus. Si une correction semble fausse, l'onglet **Issues** est là pour cela.

## Ajouter un exercice

Tout est dans `anonymisation.html`, partie 3 du script : une entrée par exercice, à la fin de la liste de son thème.

```js
{niv:1, type:'qcm', titre:'Le rectangle noir', enonce:'On dessine un rectangle noir sur un nom, dans un PDF. Que peut faire le lecteur ?',
 choix:[
  ['Copier la ligne, et lire le nom', true,  'Le texte est toujours sous le rectangle.'],
  ['Rien : le nom est couvert',       false, 'Couvert à l’écran, présent dans le fichier.']],
 retenir:'Retirer, jamais couvrir.'},
```

Dans un texte à marquer : `[[valeur à taire|raison]]`, `((mot à garder|raison))`, `{{passage à discuter|raison}}`.

Puis `node verifier.mjs`. Il faut [Node](https://nodejs.org), rien d'autre. N'y mettre que des valeurs inventées.

## Avec un agent

Copier ce message dans Claude Code, Codex ou un autre :

> Lis https://raw.githubusercontent.com/luyi-louis/conduite-agentique/main/exercices/README.md, puis les exercices de anonymisation.html, dans le même dossier. Voici mon bilan : [coller le bilan de l'onglet Résultats]. Explique-moi mes points faibles, puis écris trois exercices nouveaux au même format, avec des valeurs inventées, et vérifie-les avec verifier.mjs.

Ne jamais lui donner un vrai document à la place : c'est la première règle du chapitre.

## Limites

- Réussir ces exercices ne rend pas une copie sûre. Une personne juge ce qui reste avant de diffuser.
- Ce n'est pas un avis juridique.
- Les situations sont simplifiées, pour qu'une question tienne sur un écran.

## Pourquoi c'est libre

Un outil ouvert s'apprend, se vérifie et s'améliore, par les gens comme par les agents. Et plus on est nombreux à savoir comment une donnée se cache et comment elle se retrouve, plus il est difficile de nous tromper.

## Licence

Apache 2.0, ℓouis, comme le livre : voir [LICENSE](../LICENSE) et [NOTICE](../NOTICE). Page écrite avec l'aide d'une intelligence artificielle (Claude, d'Anthropic).
