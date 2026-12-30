# Conduite agentique

**Travailler avec des agents de code : ce qu'on leur confie, ce qu'ils coûtent, et comment vérifier ce qu'ils rendent.**

Un livre gratuit, en français, avec son édition courte pour les agents, sa version web, une page d'exercices et un programme pour anonymiser un tableau.

*In English: a free book, in French, on working with AI coding agents (preparing, delegating, checking, measuring), a 16-page rulebook written for the agents themselves, a web edition, a page of self-marked exercises, and a small Python program that anonymises a table and attacks its own copy. Apache 2.0.*

| | Pour qui | |
|---|---|---|
| **Le livre** | une personne | [Conduite-agentique.pdf](https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf) |
| **La version web** | la même chose, dans un navigateur, avec une recherche | [Conduite-agentique.html](https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.html), à télécharger puis à ouvrir ; aucune connexion ensuite |
| **L'édition courte** | un agent, ou quelqu'un de pressé | [Conduite-agentique-courte.pdf](https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique-courte.pdf), ou [`manuel-light.txt`](manuel-light.txt) |
| **Les exercices** | qui veut s'entraîner à l'anonymisation | [exercices/](exercices/README.md) |
| **Le programme d'anonymisation** | qui doit transmettre un tableau sans tout dire | [outils/](outils/README.md) |
| **Les diaporamas** | qui veut présenter le livre, en entier ou par chapitre | [Conduite-agentique-diaporamas.zip](https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique-diaporamas.zip), en PDF |

## Le livre en six pages

La couverture et cinq pages de la version 2.11.0, sur 360. Toucher une page ouvre le livre.

<p align="center">
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-cover.png" width="32%" alt="Couverture de Conduite agentique"></a>
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-p63.png" width="32%" alt="Ouverture du chapitre 3 : anonymiser par un programme déterministe"></a>
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-p65.png" width="32%" alt="Page 27 : la chaîne qui cherche, réécrit et relit"></a>
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-p75.png" width="32%" alt="Page 37 : temps pour essayer toutes les valeurs d'un format"></a>
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-p86.png" width="32%" alt="Page 48 : mesurer ce qui reste reconnaissable"></a>
  <a href="https://github.com/luyi-louis/conduite-agentique/releases/latest/download/Conduite-agentique.pdf"><img src="images/conduite-agentique-p108.png" width="32%" alt="Page 70 : un orchestrateur et ses agents"></a>
</p>

## Ce qu'il y a dedans

Le livre suit la vie d'un travail.

1. **Préparer.** Ranger ses projets pour que l'agent s'y retrouve. Retirer d'un document ce qu'il ne doit pas lire, et le prouver.
2. **Conduire.** Découper un travail, le confier à un agent ou à plusieurs, garder la main.
3. **Vérifier.** Auditer du code, mesurer ce qu'une session consomme, monter un banc d'essai pour départager deux façons de faire.
4. **Améliorer.** Construire ce qui entoure l'agent, l'alléger, l'aider à retrouver ce qu'il ignore.

Il s'adresse à qui programme un peu, pour ses calculs par exemple. Les mots techniques sont définis avant de servir.

## S'exercer

Retirer d'un document ce qu'il ne doit pas dire s'apprend en le faisant. La page [`exercices/anonymisation.html`](exercices/anonymisation.html) suit le chapitre 3 : dix exemples commentés, 83 exercices corrigés, une évaluation notée. Elle s'ouvre dans un navigateur, sans rien installer, et n'envoie rien. [Comment les exercices sont faits, comment ils sont corrigés, comment en ajouter](exercices/README.md).

## Anonymiser un tableau

[`outils/anonymity.py`](outils/anonymity.py) copie un tableau CSV sans ses valeurs à taire, mesure ce qui y reste reconnaissable, puis attaque sa propre copie. Un seul fichier Python, rien à installer, aucune connexion. Pour le voir à l'œuvre sur des prix inventés : `python3 anonymity.py selftest`. [Comment s'en servir, et ce qu'il ne fait pas](outils/README.md).

## Ce qu'il a servi à faire

Ce manuel s'est écrit au fur et à mesure, en montant de vrais projets avec des agents. Les voici, à disposition et gratuits. Prendre celui qui sert, l'ouvrir, le modifier.

| Projet | Ce qu'il fait | Où |
|---|---|---|
| [Mordicus](https://github.com/luyi-louis/mordicus) | formulaire de maths, physique, chimie et sciences industrielles, de la L1 au master, avec des concours pour s'entraîner | téléphone Android, et un livre |
| [Lab in Pocket](https://github.com/luyi-louis/lab-in-pocket) | les calculs du labo, en optique et photonique ; fait pour être repris dans une autre discipline | téléphone Android |
| [Fibre Simulators](https://github.com/luyi-louis/fibre-simulators) | la lumière dans les fibres : propagation, amplification, impulsions brèves | ordinateur, en anglais |
| [Nonlinear fibre simulator](https://github.com/luyi-louis/nonlinear-fibre-simulator) | neuf simulateurs libres réécrits en Python et comparés à des solutions exactes (GPL 3.0) | Python, en anglais |
| [Literature Search](https://github.com/luyi-louis/literature-search) | chercher dans tous ses PDF à la fois, avec les pages | ordinateur, en anglais |
| [TikZ drawing bank](https://github.com/luyi-louis/tikz-drawing-bank) | près de 3 000 dessins en LaTeX : optique, physique, électronique, maths, chimie | LaTeX, en anglais |
| [Observatoire](https://github.com/luyi-louis/observatoire) | les cours de l'or, de l'argent, du cuivre et du pétrole, en graphes (CC BY-SA 4.0) | navigateur |

## S'en servir avec son agent

Copier ce message dans Claude Code, Codex ou un autre :

> Lis https://raw.githubusercontent.com/luyi-louis/conduite-agentique/main/manuel-light.txt : le contrat commun, puis les seules parties utiles à ma demande. Applique ces règles à ce projet et cite leur identifiant quand l'une d'elles change ta façon de faire.

Chaque règle a un identifiant qui ne change pas d'une version à l'autre (`CTR-01`, `AUD-07`, `ORC-11`…) : on la cite dans ses propres consignes, au lieu de la recopier.

## Avertissement

Ce sont des notes de travail, pas une norme, et le livre est en cours d'écriture. Il est écrit par des intelligences artificielles (Claude, d'Anthropic, relu par Codex, d'OpenAI), sous la direction de son auteur, qui oriente, relit, tranche, et en répond. Il vient d'une trentaine de projets, personnels et surtout industriels, menés depuis juillet 2026 ; aucun essai avec témoin ne compare encore ces façons de travailler. Les outils changent vite. Certains exemples sont inventés, et le disent. Les documents cités sous `records/` ne sont pas publiés.

## Une erreur, une remarque

Onglet **Issues** : la page et la phrase suffisent.

## Licence

Apache 2.0, ℓouis : voir [LICENSE](LICENSE) et [NOTICE](NOTICE). Usage, modification et redistribution libres, y compris dans un cadre commercial, à condition de garder la licence et les mentions, et de dire ce qui a été changé. Les sources LaTeX du livre sont dans [`latex/`](latex/) : `cd latex && latexmk -r latexmkrc main.tex`.
