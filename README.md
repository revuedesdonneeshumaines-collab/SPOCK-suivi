# Suivi de SPOCK

Page publique qui montre où en est SPOCK, un projet d'environnement numérique personnel développé dans le cadre de dbi-ai.tech :
<https://revuedesdonneeshumaines-collab.github.io/SPOCK-suivi/>

## Ajouter une mise à jour

1. Ouvrez `journal.json`, puis cliquez sur le crayon (« Edit this file »).
2. Dans « carnet », copiez le premier bloc avec sa virgule, collez-le juste au-dessus, puis changez la date, le titre et le texte.
3. Cliquez sur « Commit changes... », puis confirmez avec « Commit changes ».

La page se met à jour toute seule en quelques minutes.

Les étapes, les chantiers, les vidéos YouTube et le haut de la page se modifient dans le même fichier : lisez les consignes au début.

Chaque lundi matin, GitHub refabrique aussi la page : son contenu ne change que si vous avez modifié `journal.json`.

## Carte de visite

La carte de visite de dbi-ai.tech est dans le dossier `carte`, à cette adresse :
<https://revuedesdonneeshumaines-collab.github.io/SPOCK-suivi/carte/>

Pour changer l'adresse d'un bouton :

1. Ouvrez `carte/index.html`, puis cliquez sur le crayon.
2. En haut du fichier, remplacez l'adresse entre guillemets, à droite de `YOUTUBE_URL` ou de `WEBPAGE_URL`. La nouvelle adresse doit commencer par `https://`.
3. Cliquez sur « Commit changes... », puis confirmez avec « Commit changes ».
4. Faites le même changement dans `carte/contact.vcf`, la fiche que l'on ajoute à ses contacts, et enregistrez de la même façon.

La carte se met à jour toute seule en quelques minutes.

## En cas d'erreur

- **Une croix rouge dans l'onglet « Actions »** : cliquez sur la ligne en échec, puis sur « construire ». Le message indique l'endroit de `journal.json` à corriger. En attendant, la page précédente reste en ligne.
- **Rien ne se passe après « Commit changes »** : au bout de deux mois sans modification, GitHub met l'automatisation en pause. Dans l'onglet « Actions », cliquez sur « Mettre à jour la page », puis sur « Enable workflow ». Cliquez ensuite sur « Run workflow », puis confirmez avec le bouton « Run workflow » du petit menu.
