# Copier un tableau sans ce qu'il doit taire

`anonymity.py` fait la copie d'un tableau CSV, mesure ce qui y reste reconnaissable, puis l'attaque comme le ferait un lecteur curieux. C'est le programme du chapitre 3 du livre [Conduite agentique](../README.md).

*In English: one Python file that copies a CSV table without its secrets under a policy you write, measures what still singles someone out, and attacks its own copy. Its help and messages are in English. Apache 2.0.*

Un seul fichier, Python 3.11 ou plus récent, rien d'autre à installer. Tout se passe sur l'ordinateur : ni réseau, ni intelligence artificielle. Le programme n'affiche que des comptes et des noms de colonnes, jamais une valeur : un agent peut donc le lancer sans rien apprendre du tableau.

## Essayer, sans aucune donnée

```
python3 anonymity.py selftest
```

Le programme invente 1 200 prix, les cache de cinq façons, puis les attaque. Quatre façons cèdent ; la cinquième, un tirage sans rapport avec le vrai prix, tient.

## S'en servir

1. Écrire la politique, `policy.toml` : une ligne par colonne qui peut sortir. Une colonne oubliée ne sort pas.

   ```toml
   [columns]
   country = "keep"            # tel quel
   client  = "code:CLIENT"     # CLIENT_7KQ2M9TX : toujours le même code pour le même client
   price   = "draw:1:500:2"    # un nombre tiré au hasard entre 1 et 500
   date    = "year"            # l'année seule
   weight  = "bucket:10"       # par tranches de 10
   ```

2. Faire la copie. `--new-key` crée la clé, la première fois ; elle se garde loin de la copie.

   ```
   python3 anonymity.py copy source.csv copy.csv --policy policy.toml --key key.bin --new-key
   ```

3. Mesurer, puis attaquer.

   ```
   python3 anonymity.py measure copy.csv --qi country,date,weight --k 5
   python3 anonymity.py attack source.csv copy.csv --column price --policy policy.toml --key key.bin --max-gain 0.05
   ```

4. Avant de publier un total ou une moyenne par groupe :

   ```
   python3 anonymity.py register source.csv --by country --to audit --k 5 --register register.jsonl
   ```

| Code de sortie | Ce qu'il veut dire |
|---|---|
| 0 | le seuil est tenu |
| 1 | il ne l'est pas, ou la copie est refusée |
| 2 | le programme n'a pas pu juger : il manque un fichier, une clé, une colonne ou un seuil |

## Ce qu'il ne fait pas

- Ni Word, ni Excel, ni PDF : un tableau CSV seulement.
- Il ne choisit aucun seuil : c'est à la personne de le donner.
- Il ne dit jamais « anonyme ». Une copie qui tient ses seuils peut encore désigner quelqu'un par son contexte ; la personne décide de l'envoi.

Pour vérifier le programme lui-même : `python3 -m unittest test_anonymity`.
