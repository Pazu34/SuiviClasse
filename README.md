# SuiviClasse

Application de suivi quotidien des élèves, qui remplace un classeur Excel de suivi de classes. Écrite en **Python** (interface Tkinter, fournie avec Python), open source (GPL‑3.0).

- une **classe par onglet**, liste d'élèves (n°, nom, prénom, date de naissance, infos PAI / handicap / situation) ;
- **notes de période** T1, T2, T3 (/20, ou S1 et S2, barème réglable) ;
- **commentaires trimestriels** pour les bulletins (avec contrôle de la longueur maximale) ;
- **travail en séance** et **travail à la maison**, notés **de A à E** à chaque séance (A = excellent, E = très mauvais), avec la **moyenne de la période** ; **oublis de matériel** compté par trimestre, avec couleurs d'alerte (seuils réglables) ;
- **fiche élève** avec journal daté de chaque événement ;
- **échanges avec PRONOTE et les tableurs** (voir plus bas) ;
- **données chiffrées par mot de passe**, **archives automatiques** pour revenir en arrière, **version portable** pour clé USB.

## Le tableau

- **Colonnes redimensionnables** : glissez le bord droit d'un titre de colonne ; **double-clic** sur ce bord pour revenir à la largeur par défaut. Les largeurs sont mémorisées (par densité de tableau) dans `preferences.json` ; **Préférences → Rétablir les largeurs de colonnes** les remet toutes à zéro.
- **Retour à la ligne automatique** : les titres trop longs, les noms, les infos et les appréciations passent à la ligne dans leur colonne et la hauteur de la ligne s'adapte.
- **Ordre des classes** : glissez un bouton de classe (ligne « Classes : ») vers un autre endroit de la rangée pour la déplacer ; un simple clic la sélectionne. Un import ou l'ajout de la classe Test place les nouvelles classes à la fin sans toucher à votre ordre.
- **Tout se modifie en cliquant sur la valeur** : n°, nom, prénom, infos (Maj+Entrée pour un retour à la ligne), notes, totaux de séance + et −, travail non fait, oublis, commentaire. Entrée ou un clic ailleurs valide, Échap annule. Dans une colonne de notes, de commentaires ou de texte, **Entrée valide et passe automatiquement à la ligne du dessous** (même colonne) : on peut saisir toute une classe au clavier ; sur la tablette, Entrée dans une fenêtre de commentaire enregistre puis ouvre celle de l'élève suivant (Maj+Entrée = retour à la ligne). Les boutons d'incrément restent disponibles pour les corrections rapides.
- **Colonnes à niveaux (A à E…)** : par défaut, un menu déroulant « Noter ▾ » à la place des cinq boutons — la colonne est beaucoup plus étroite ; le réglage « Colonnes à niveaux (A à E) : saisie » des préférences rétablit un bouton par niveau.
- **Réorganiser les colonnes du tableau** : glisser le titre d'une colonne et le déposer entre deux autres (un trait indique la place ; sur la tablette, appui long sur le titre puis glisser — un glissement immédiat fait défiler le tableau ; près du bord de l'écran le tableau défile tout seul). Les colonnes de notes T1, T2, T3 se déplacent d'un bloc. L'ordre est enregistré avec les données (identique sur le PC et la tablette, comme « Monter / Descendre » dans « Colonnes… ») et peut être annulé avec « Annuler ».
- **Menu d'un titre de colonne** (clic droit sur le titre ; sur la tablette, un simple toucher sur le titre) : **copier la colonne** dans le presse-papiers, une valeur par ligne dans l'ordre de la classe, comme une colonne de tableur (pour « coller » des notes dans PRONOTE ; les notes particulières sortent en « Abs », « Disp », « N.Not ») ou **avec les noms** (« NOM Prénom ⇥ valeur », pour un tableur) ; **maintenir la colonne au début (à gauche)** du tableau — elle prend place après les colonnes déjà maintenues et reste visible quand on fait défiler, « Ne plus maintenir… » la libère (sans épinglage de votre part, ce sont les colonnes figées au départ des préférences : n°, nom, prénom) ; **remplacer le titre par un pictogramme** (pour cette colonne seulement ; « Rétablir le titre ») ; **cacher la colonne** (le nom reste toujours affiché) et **réafficher** les colonnes cachées ; largeur par défaut (PC) ; accès aux réglages des colonnes. Ces choix sont enregistrés avec les données (donc identiques sur le PC et la tablette) et annulables.
- **Notes particulières, comme dans PRONOTE** : dans une case de note (T1, T2, T3 ou colonne de note ajoutée), saisir **a** (Absent, affiché « Abs »), **n** (Non noté, « N.Not ») ou **d** (Dispensé, « Disp ») — majuscules, mots complets ou « Abs », « Disp », « N.Not » acceptés. Ces cases ne comptent dans **aucune moyenne** (moyenne de la classe en bas de colonne comprise) ; effacer la case ou saisir un nombre les remplace. À l'export, la case contient « Abs », « Disp » ou « N.Not ». À l'import d'un tableau PRONOTE, ces annotations restent ignorées (elles ne modifient jamais une note déjà saisie). Les données enregistrées avec ces valeurs ne doivent pas être ouvertes avec une version antérieure du programme.
- **n°** : le n° de chaque élève est libre. Si un n° est déjà pris dans la classe, une fenêtre le signale et demande s'il faut garder le doublon ; les n° en double sont surlignés en rouge. L'ordre du tableau reste alphabétique.
- Quand on saisit directement un total (séance, travail, oublis), le programme ajoute ou retire des entrées du journal pour que le total corresponde (entrées « Ajustement manuel »).
- Le pictogramme **📝** en bout de ligne ouvre la fiche de l'élève (identité, infos, notes, commentaires des 3 trimestres, journal daté). Sans pictogrammes (Préférences), il devient un bouton « Fiche ».
- **Annuler / Rétablir** (boutons à icône en haut à gauche) (ou `Ctrl+Z` / `Ctrl+Y` hors d'un champ de saisie) : jusqu'à 100 modifications du tableau, des fiches, des imports et des suppressions de classe. L'historique est conservé tant que le programme est ouvert ; les **archives** couvrent le reste.
- **Travail en séance / Travail à la maison : notes par niveaux (A à E par défaut)** : à chaque séance, un clic sur **A, B, C, D ou E** dans la colonne attribue une note à l'élève (chaque note est une entrée datée du journal, annulable avec **Annuler**). La colonne affiche la **note finale de la période** : le niveau le plus proche de la moyenne des notes (A = 5 … E = 1, un point d'écart entre deux niveaux), avec **+** ou **−** selon le tiers de l'intervalle (par exemple A et B donnent **A−**, A, B et E donnent **C+**). Un élève sans aucune note affiche **non noté**. Un clic sur la note finale affiche la règle de calcul, les notes prises en compte et la moyenne chiffrée, et propose d'**annuler la dernière note** ou d'ouvrir l'historique dans la fiche de l'élève. La note finale est colorée (meilleurs niveaux en vert, bas de l'échelle en orange, moins bon niveau en rouge) et s'exporte (« Travail en séance (moyenne) »). Ces deux colonnes se personnalisent comme les colonnes ajoutées (voir ci-dessous) : **Préférences → Colonnes → Modifier…**.
- Les colonnes à compteur ont un pictogramme (👍 👎 📝 🎒) ; il se désactive dans Préférences → Affichage → Pictogrammes.

## Colonnes personnalisables

**Préférences → Colonnes** (les préférences sont rangées en onglets : Affichage, Colonnes, Alertes, Sauvegardes, Sécurité et bulletins) :

- **Barème des notes** : « Notes sur 20 » par défaut, modifiable (10, 5…). En changeant le barème, le programme propose de convertir les notes déjà saisies (14/20 → 7/10).
- **Colonnes intégrées** (travail en séance, travail à la maison, séance +, séance −, travail non fait, oublis) : on peut changer leur titre, leur pictogramme et, pour les compteurs, leurs **boutons d'incrément** (par exemple « −1 ; +2 »), ou les masquer. Les anciens compteurs *séance +*, *séance −* et *travail non fait* sont masqués par défaut (leurs données restent enregistrées) : cochez-les dans **Préférences → Colonnes** pour les retrouver.
- **Ajouter une colonne** : titre, pictogramme (une sélection classée par thème, ou n'importe quel emoji saisi ou collé) et un type :
  - *Compteur* : un total avec des boutons d'incrément de votre choix (« +0,5 ; +2 », « −2 −1 +1 +2 »…), éventuellement des alertes orange/rouge ;
  - *Note* : sur 10, sur 5, sur ce que vous voulez ;
  - *Texte* : une remarque libre par période ;
  - *Menu déroulant* : une valeur parmi des choix que vous saisissez (un par ligne) à la création ou avec « Modifier… » ;
  - *Case à cocher* ;
  - *Niveaux par séance* : un menu de **2 à 5 niveaux** attribués à chaque séance (comme « Travail en séance »). Vous choisissez le **nombre de niveaux** et leur **nom**, du meilleur au moins bon (« Très bien / Bien / À revoir », « OK / KO », « A à E »…). Avec des noms de 3 caractères au plus, chaque niveau a son bouton dans le tableau ; avec des noms plus longs, un bouton « Noter ▾ » ouvre le menu. La **note finale de la période** se calcule selon la règle choisie : **1.** moyenne des notes du trimestre ; **2.** moyenne des notes depuis le début de l'année (tous trimestres confondus, jusqu'au trimestre affiché : le bulletin du T1 ne tient pas compte des notes du T2) ; **3.** moyenne des **X dernières notes** attribuées dans le trimestre ; **4.** moyenne des **X dernières notes** de l'année, tous trimestres confondus. X est un entier de votre choix (**3 par défaut**) ; s'il y a moins de X notes, on fait la moyenne de celles qui existent. La note finale affichée est le niveau le plus proche de la moyenne, avec **+** ou **−**. Si vous changez le nombre de niveaux d'une colonne qui a déjà des notes, le programme propose de les convertir proportionnellement (le meilleur niveau reste le meilleur).
- **Suggestions prêtes à l'emploi** (à cocher pour les activer) : Travail maison, Retards, Absences, Bavardages, Leçon non apprise, Devoir en retard, Participation orale, Comportement, Bonus, Punitions, Évaluation orale /10, Attitude en classe et Niveau de maîtrise (menus déroulants), Carnet signé, Matériel complet, Observation.
- Le **type d'une colonne personnalisée peut être changé** avec « Modifier… » : les valeurs déjà saisies sont conservées et reprises quand elles sont compatibles (note ↔ texte ↔ menu ↔ case ; un compteur ou des niveaux garde son journal), ainsi que les réglages de l'ancien type (choix du menu, boutons…).
- **Colonnes de base** (n°, nom, prénom, infos, notes, commentaire bulletin, fiche) : elles sont cachées de la liste par défaut ; décochez **« Cacher les colonnes de base »** pour changer leur titre ou leur pictogramme, les masquer (sauf le nom) ou les déplacer. **Monter / Descendre** règle l'ordre de *toutes* les colonnes, y compris les colonnes intégrées.
- Les colonnes ajoutées se placent avant le commentaire. Les valeurs saisies dans chaque colonne sont conservées même si la colonne est masquée ou supprimée (recréer une suggestion retrouve ses valeurs).
- Les colonnes personnalisées apparaissent aussi dans la **fiche élève** (boutons du journal, valeurs), dans l'**export** et l'**historique annuler/rétablir** ; la configuration est enregistrée dans les données chiffrées, avec le reste.
- Le total d'un compteur est la somme de ses incréments au journal ; en cliquant sur le total, vous le saisissez directement (le programme ajoute une entrée « Ajustement manuel »).

## Plan de classe

Bouton **Plan de classe** (à côté de « Tableau », sur la ligne de la classe) : la salle vue d'en haut, une place (chaise + bureau) par rectangle. Chaque place montre le nom de l'élève et une **pastille par colonne à compteur** (👍 👎 📝 🎒 et vos colonnes ajoutées), avec la même valeur et les mêmes couleurs d'alerte que le tableau, pour la période (T1/T2/T3) choisie. Les colonnes à niveaux (A à E ou vos propres niveaux) y figurent comme pastilles de **note finale** (« – » tant qu'aucune note ne compte ; pour des noms de niveaux longs, le rang, par exemple « 2/4 ») : un clic ouvre un menu pour attribuer un niveau, voir la note finale et sa règle de calcul, ou annuler la dernière note.

- **Pastilles** : un clic ajoute l'incrément principal (le premier incrément positif de la colonne) ; un **clic droit** propose tous les incréments (+0,5, +1, −1…) ou la saisie directe du total.
- **Élèves** : cliquez sur un nom pour ouvrir la fiche ; **glissez** un nom vers une autre place pour le déplacer (ou échanger deux élèves) ; glissez-le vers la liste « Sans place » pour le retirer ; glissez un élève de cette liste vers une place libre. Clic droit sur une place libre : « Placer un élève ici ».
- **Noms affichés** : *Prénom Nom*, *Prénom*, *Nom*, *Prénom + initiale du nom* ou *Initiales* (liste du plan, ou Préférences → Affichage). Un **zoom** (50 à 200 %) adapte la taille ; la recherche grise les places des autres élèves.
- **Salles** (bouton « Salles… ») : un plan générique de la salle, réutilisable pour toutes les classes. L'éditeur permet d'ajouter des places une à une ou en **rangées, binômes ou îlots**, de poser des **repères** (Tableau, Bureau du professeur, Porte, Fenêtre ou texte libre), de **glisser** les éléments (sélection par cadre ou Maj+clic, flèches pour ajuster, Suppr pour retirer), d'**aligner** ou répartir régulièrement, et de régler la taille des places.
- **Noms abrégés sans ambiguïté** : avec « Prénom », « Prénom + initiale du nom » ou « Initiales », si deux élèves de la classe s'afficheraient pareil, le plan ajoute autant de lettres du nom que nécessaire (« Rayan Bena. » et « Rayan Bend. » au lieu de « Rayan B. » deux fois).
- **Point de vue du professeur** : par défaut (et dans la salle d'exemple de la classe « Test ») le **tableau et le bureau du professeur sont en bas du plan**, les élèves en haut, comme on voit la classe depuis le tableau. Les nouveaux repères se posent eux aussi sous les places, et la répartition « rangée par rangée » commence par la rangée la plus proche du tableau. « Retourner la salle de 180° » bascule un plan existant d'un point de vue à l'autre.
- **Repères redimensionnables et pivotables** : sélectionnez un repère, tirez sur l'un de ses quatre coins pour changer sa taille, ou cliquez sur « Pivoter de 90° » (touche `R`) pour le placer le long d'un mur (porte, fenêtre, tableau latéral : le texte devient vertical).
- **Répartitions** : une classe peut avoir plusieurs répartitions nommées (« Plan T1 », « Plan T2 »…), chacune dans une salle ; boutons *Nouvelle*, *Dupliquer*, *Renommer*, *Supprimer*. **Répartir les élèves…** les place automatiquement (ordre alphabétique rangée par rangée, ou au hasard, en gardant ou non ceux déjà placés) ; **Vider la répartition** les retire tous.
- Salles et répartitions sont enregistrées avec le reste des **données chiffrées**, archivées et annulables (Annuler / Rétablir). Un nouveau coffre contient une salle d'exemple et une répartition pour la classe Test.

## Version Android (tablette)

Le dossier `mobile/` contient l'application **Android** (testée pour une Samsung Galaxy Tab S6, utilisable sur toute tablette) : mêmes fonctions que le programme du PC — classes, tableau, notes par niveaux, colonnes personnalisables, fiche élève et journal, plan de classe et éditeur de salle, import/export PRONOTE, archives, préférences — avec une interface adaptée au doigt et au stylet.

**Les données sont les mêmes que sur le PC.** Le fichier `suivi.enc` (dossier `SuiviClasse-Donnees` du PC) s'ouvre tel quel sur la tablette, et inversement, avec le même mot de passe : même chiffrement (scrypt + AES-256-GCM), même format, mêmes archives, mêmes calculs. Menu ⋮ → **Données** : *Exporter* envoie `suivi.enc` (câble USB, Drive, courriel, Partage rapide…), *Importer* reprend celui du PC (une archive de l'état précédent est créée), et le fichier `preferences.json` du PC peut aussi être repris. La compatibilité est vérifiée automatiquement : chaque fonction de calcul est exécutée en Python et en JavaScript sur les mêmes entrées, et les coffres sont ouverts dans les deux sens (`npm test` dans `mobile/`).

**Installer l'APK** : télécharger l'artefact `SuiviClasse-android-apk` d'une exécution du workflow « Build Android (tablette) » (onglet Actions de GitHub), le copier sur la tablette et l'ouvrir (autoriser l'installation depuis cette source). L'APK est signé avec une clé de débogage : à usage personnel.

**Particularités tactiles** : colonnes n°, nom et prénom figées à gauche pendant le défilement ; boutons de 38 px ; notes saisies directement dans la case ; textes longs dans une fenêtre de saisie ; fiche élève en feuille latérale ; sur le plan de classe, glisser un élève au doigt pour le placer ou l'échanger, **appui long** sur une place pour son menu, toucher une place libre pour y placer un élève ; l'éditeur de salle a des poignées de 26 px, un mode « sélection » et des flèches de déplacement. Le bouton retour d'Android ferme les fenêtres ouvertes.

**Mode séance** (bouton « Séance » en haut) : l'écran de la classe pendant le cours. On choisit un **outil** — un niveau (A à E ou les vôtres, pour « Travail en séance », « Travail à la maison » ou une colonne ajoutée) ou un compteur (« oubli + », « séance −1 »…) — puis on **touche les élèves** : chaque touche ajoute une entrée datée du jour au journal de l'élève, avec un léger retour visuel et une vibration. Les cartes montrent la note finale et les compteurs de chacun, les notes données **aujourd'hui** (pastilles bleues) et, pour un niveau, **qui reste à noter** (cadre en pointillés, avancement « 12 / 28 » en haut). Sans outil, toucher un élève ouvre sa fiche (le ⓘ de la carte aussi) ; un **appui long** ouvre un menu (fiche, annuler la dernière entrée du jour) ; « ↶ Annuler » défait la dernière touche. « Bilan du jour » liste ce qui a été saisi aujourd'hui. La disposition se choisit : **Liste** de grandes cartes, ou **Plan** (la salle de la répartition active, vue de l'enseignant). L'écran reste allumé pendant la séance. Le mode n'est pas enregistré dans les données, et il n'écrit que des entrées ordinaires du journal : le tableau, la fiche et la version PC les affichent normalement.

**Orientation (paysage / portrait)** : le petit bouton en haut à gauche, à côté du titre, fait défiler trois réglages. **Automatique** (icône en pointillés avec un « A ») : la tablette décide, selon son capteur et le verrou de rotation d'Android. **Paysage** : l'écran est verrouillé en paysage, même si la rotation automatique est coupée. **Portrait** : idem en portrait. Dans tous les cas, la mise en page s'adapte à l'orientation réelle : en portrait, la barre du haut passe sur deux lignes et la liste « Sans place » du plan de classe se range sous le plan ; sur un écran très bas, les barres se resserrent. Le réglage est propre à l'appareil (il n'est pas enregistré dans les données) et est retrouvé au lancement.

**Développement** : application web sans dépendance (`mobile/www`), empaquetée avec [Capacitor](https://capacitorjs.com). `npm test` (logique et compatibilité, nécessite Python et `cryptography`), `npm run test:ui` (parcours complet dans Chromium, écran de 1280 × 800), `npm run serve` pour l'essayer dans un navigateur. Le workflow `.github/workflows/build-android.yml` lance les tests et construit l'APK.

## Trimestres ou semestres

**Préférences → Affichage → Découpage de l'année** : *Trimestres (T1 à T3)* par défaut, ou *Semestres (S1 et S2)*. En semestres, les boutons, les titres du tableau, la fiche élève, l'import et l'export parlent de S1 et S2, et la colonne de la 3ᵉ note disparaît. Les données gardent leur numéro de période (période 1 = T1 ou S1, période 2 = T2 ou S2) : choisissez le découpage en début d'année. Les données de la 3ᵉ période ne sont pas supprimées, elles réapparaissent si vous revenez aux trimestres. Les titres d'import « S1 », « Semestre 2 », « 1er semestre »… sont reconnus comme « T1 », « Trimestre 2 », etc.

## Classe « Test »

À la création d'un nouveau coffre, le programme contient une classe **Test** (8 élèves fictifs avec notes, commentaires, infos, oublis, séances et notes de travail A à E) pour essayer toutes les fonctions sans toucher à vos vraies données. Elle se supprime comme n'importe quelle classe (bouton **Supprimer la classe** ; une archive des données est créée juste avant, donc **🕘 Archives** permet de revenir en arrière). Pour la retrouver plus tard : **🗂 Données → Ajouter la classe Test**.

## Lancer le programme

Prérequis : [Python](https://www.python.org/downloads/) 3.9 ou plus (sous Windows, cocher « Add python.exe to PATH » et laisser « tcl/tk » coché à l'installation).

```powershell
git clone https://github.com/Pazu34/SuiviClasse.git
cd SuiviClasse
py -m pip install -r requirements.txt
py suiviclasse
```

(`py -m suiviclasse` fonctionne aussi, ainsi qu'un double‑clic sur `lancer.pyw` sous Windows.) Au premier lancement, choisissez un mot de passe.

## Assistant d'appréciation de bulletin

Pour rédiger les appréciations d'une classe à la suite, à partir de ce qu'on a noté pendant la période.

1. **Noter des mots-clés en cours de période** (matériel, bavardages, efforts, participation, absences, retards, sérieux, progrès, difficultés, travail à la maison, attention, soin, comportement — modifiables) : dans la colonne **« Mots-clés » du tableau** (des pastilles par élève : clic = une fois de plus, clic droit sur le PC = en retirer une, « ＋ » = ajouter ou retirer ; la colonne se masque ou se déplace comme les autres dans « Colonnes… »), dans la **fiche de l'élève** (pastilles : toucher = une fois de plus, « − » = en retirer une, « + Mot-clé » = en ajouter) ou, sur la tablette, en **mode séance** (outil « Mots-clés » : on choisit un mot-clé, puis on touche les élèves concernés). Chaque mot-clé est une entrée datée du journal de l'élève (« Mot-clé : Bavardages ») ; il ne change aucun total ni aucune moyenne.
2. **Ouvrir l'assistant** : bouton « Appréciations… » (PC) ou « ✍ Appréciations » (tablette). Une liste d'élèves à gauche (✓ = appréciation déjà écrite) ; à droite, pour l'élève choisi : le **genre** (♂ / ♀, deviné d'après le prénom puis à vérifier ; il règle les accords), les **notes** de chaque période avec l'évolution (↗ ↘ →), le résumé séance/travail/oublis, les informations particulières (PAI…), ses **mots-clés** de la période et les **phrases proposées**. Un clic sur une phrase l'ajoute à l'appréciation (modifiable librement) ; « Enregistrer et suivant » (ou Ctrl+Entrée) passe à l'élève suivant. Le compteur suit la longueur visée réglée dans les préférences (255 par défaut, comme PRONOTE) : il passe à l'orange au-delà, et au rouge au-delà de la longueur à ne pas dépasser (360 par défaut) — PRONOTE accepte en effet des appréciations plus longues. L'appréciation est celle de la colonne « Commentaire bulletin ».
3. **Phrases proposées** : selon la **note** de la période (6 tranches ramenées sur 20 : résultats, puis conclusion), selon l'**évolution** par rapport à la période précédente (progrès, baisse, stable) et selon les **mots-clés** notés (le plus fréquent d'abord).
4. **Phrases types et mots-clés…** (bouton de l'assistant) : on modifie, ajoute ou supprime les mots-clés (titre, pictogramme, teinte) et toutes les phrases (une par ligne). Syntaxe des accords : `{prénom}`, `{il}` / `{Il}` (il, elle), `{sérieux|sérieuse}` (masculin|féminin), `{e}` (rien ou « e »), `{période}` (trimestre ou semestre). Exemple : « `{Il} est {sérieux|sérieuse} et {investi|investie}.` ». Les phrases sont enregistrées dans les données chiffrées (même banque sur le PC et la tablette) ; « Rétablir les phrases par défaut » revient à celles du programme.

5. **Aide à la saisie** dans la zone d'appréciation : la **prédiction de mots** propose, dès les premières lettres (accents ignorés), des mots et expressions du vocabulaire — Tab valide la première proposition (sur la tablette, on touche une proposition) ; les **abréviations** sont remplacées dès qu'on tape une espace ou une ponctuation (« tb » → « très bien », « pn » → le prénom de l'élève ; une majuscule initiale est conservée, les accords `{il}`, `{sérieux|sérieuse}` sont acceptés). Les deux se **désactivent** par les cases à cocher de l'assistant (ou dans les préférences). Le vocabulaire (complété par les titres des mots-clés) et la liste des abréviations (« tb = très bien », une par ligne) se modifient dans « Phrases types et mots-clés… », rubrique « Aide à la saisie ».
6. **Mots-clés automatiques** : un mot-clé peut être proposé tout seul quand une condition est remplie d'après les compteurs et notes de l'élève, avec les seuils des préférences : oublis de matériel (seuil orange ou rouge) → « Matériel » ; travail non fait → « Travail à la maison » ; séance + (seuil vert) → « Participation » ; séance − (seuil rouge) → « Attention » ; travail en séance faible → « Difficultés » ; travail à la maison de bon niveau → « Sérieux ». Ils apparaissent en pastilles pointillées « (auto) » (toucher = les noter pour de bon) et leurs phrases sont proposées (« détecté automatiquement »). La condition se choisit, ou se supprime, mot-clé par mot-clé dans l'éditeur (« Détection automatique »).
7. **Relecture de la classe** (« Relecture de la classe… » dans l'assistant, « Relecture des appréciations… » dans le menu ⋮ de la tablette) : toutes les appréciations de la période sur une page, avec le nombre de caractères et les alertes — **à écrire**, **trop longue** (au-delà du maximum des préférences), **phrase reprise dans au moins 3 appréciations**, **prénom d'un autre élève** dans le texte (oubli à corriger). Filtre « seulement les appréciations à revoir » ; « Modifier… » ouvre l'assistant sur l'élève, et la relecture se met à jour au retour.

8. **Pistes de progrès et conseils de rédaction** : quand la note est inférieure à 14/20 ou qu'un mot-clé négatif est noté (ou détecté), l'assistant propose aussi une **piste de progrès** concrète (« Relire la leçon le soir même… », « Préparer son sac la veille… »). Le bouton **« 💡 Conseils de rédaction »** affiche des recommandations (trois temps constat / progrès / piste ; parler du travail et non de la personne ; éviter les formules vagues ; ne pas répéter la note ; décrire l'effet du comportement sur le travail ; rester factuel…). Phrases, pistes et conseils sont **tous modifiables** dans « Phrases types et mots-clés… » (rubriques « Pistes de progrès » et « Aide à la saisie → Conseils de rédaction »). *Sources* : synthèse établie d'après la page Éduscol [« Collège : les bilans »](https://eduscol.education.gouv.fr/5247/college-les-bilans) et le [livret scolaire](https://eduscol.education.fr/142/le-livret-scolaire) (les bilans périodiques portent sur les acquis et les progrès, comportent des conseils pour progresser et des éléments de vie scolaire : assiduité, ponctualité, participation ; cadre : [arrêté du 31 décembre 2015](https://www.education.gouv.fr/bo/16/Hebdo3/MENE1531425A.htm)), le [guide académique de rédaction du bulletin](https://ecogestionlp.enseigne.ac-lyon.fr/wordpress/wp-content/uploads/2024/12/Guide-academique-redaction-bulletin-scolaire-vd.pdf) (académie de Lyon) et des recommandations de praticiens ([Revue Illusio](https://revueillusio.fr/comment-formuler-les-appreciations-sur-un-bulletin-scolaire/), [Cervo](https://cervo-edu.fr/blog/appreciations-bulletin-scolaire/), [STAR](https://star-ac.org/rediger-appreciations-utiles/)). Elle a été faite à partir d'extraits de recherche : les pages complètes n'ont pas pu être ouvertes depuis l'environnement de développement — relisez-les, et adaptez les conseils à votre académie.
9. **Suggérer des abréviations d'après vos commentaires** : dans « Phrases types et mots-clés… », le bouton « Suggérer des abréviations… » analyse tous les commentaires enregistrés et propose (25 au plus par demande) les mots et expressions qui reviennent dans au moins 3 commentaires — sans article ni préposition en bout d'expression, sans nom d'élève, pas déjà couverts par une abréviation — avec une abréviation libre (initiales : « très bon travail » → « tbt » ; jamais un mot que vous écrivez vraiment). Pour chacune : cocher pour garder ou décocher pour ignorer, et modifier l'abréviation ou le texte avant de l'ajouter à la liste.

## Icône

L'icône (un cahier de suivi ouvert : élèves à gauche, tableau de notes colorées à droite, un crayon) est dessinée dans `assets/icon.svg` (et `assets/icon-small.svg`, simplifiée pour les très petites tailles). `python3 tools/make_app_icon.py` en tire l'icône de l'exécutable Windows (`assets/suiviclasse.ico`), celle de la fenêtre (`suiviclasse/ui/appicon.py`), les icônes Android (`mobile/tools/android-res/`, dont l'icône adaptative) et celles de la version web. Les fichiers produits sont versionnés : il n'y a à relancer le script que si le dessin change.

## Version portable (clé USB, Windows)

- **Sans rien installer** : sur GitHub, onglet *Actions* → « Build Windows portable » → télécharger l'artefact `SuiviClasse-portable` (contient `SuiviClasse.exe`).
- **Ou le fabriquer soi‑même** : `py -m pip install -r requirements-dev.txt` puis `build_windows.bat` → `dist\SuiviClasse.exe`.

Copiez `SuiviClasse.exe` sur la clé : le dossier `SuiviClasse-Donnees` se crée à côté de lui, et toutes les données y restent.

## Données et sécurité

- Tout est stocké dans **un seul fichier chiffré** `suivi.enc`, dans le dossier `SuiviClasse-Donnees` situé à côté du programme (donc sur la clé USB). Le dossier peut être changé depuis l'écran de connexion (« Autre dossier… »).
- Chiffrement **AES‑256‑GCM**, clé dérivée du mot de passe par **scrypt** (N=32768). Un fichier modifié ou un mauvais mot de passe est détecté.
- **Mot de passe perdu = données irrécupérables.** Minimum 8 caractères.
- **Enregistrement continu** : chaque modification est écrite dans `suivi.enc` une demi‑seconde plus tard, et à la fermeture.
- **Archives** (bouton 🕘 Archives) : copies chiffrées horodatées dans `sauvegardes/`, créées toutes les 15 min (réglable, 0 = désactivé) si les données ont changé, ainsi qu'à l'ouverture, à la fermeture et avant une restauration ou un changement de mot de passe. On garde les 20 plus récentes puis une par jour pendant 30 jours (réglable). Chaque archive peut être restaurée ; l'état actuel est lui‑même archivé juste avant. Une archive antérieure à un changement de mot de passe redemande l'ancien mot de passe.
- Verrouillage automatique après inactivité (15 min par défaut, réglable).
- Les archives sont sur la même clé que les données : copiez de temps en temps le dossier `SuiviClasse-Donnees` ailleurs (il est chiffré, la copie est sûre). Les exports CSV/texte, eux, **ne sont pas chiffrés**.

## Échanges avec PRONOTE

Basés sur la documentation PRONOTE 2026 de l'éditeur (fiches « Exporter au format texte », « Comment importer les données d'un tableur dans une liste ? », « Comment exporter les notes dans un tableur ? », « Créer un devoir et saisir les notes », « Comment augmenter la taille maximale des appréciations ? »).

**Liste d'élèves PRONOTE** : le bouton « ⭳ Importer une liste PRONOTE » (utilisable dès le premier lancement, sans classe) accepte directement le tableau copié depuis PRONOTE (colonnes `Élève`, `Né(e) le`, `Classe`) : les classes sont créées et triées, les élèves répartis, la date de naissance conservée (elle distingue deux homonymes). Un aperçu indique ce qui sera créé ou mis à jour, et réimporter la même liste ne crée aucun doublon.

**Importer** (bouton « ⭳ Importer / ajouter des élèves… ») : dans PRONOTE, le bouton de copie en haut à droite d'une liste (ou du tableau de notes) place les données dans le presse‑papiers avec des tabulations ; collez‑les dans la fenêtre d'import (ou ouvrez un fichier texte/CSV, UTF‑8 ou Windows‑1252). Comme dans PRONOTE : séparateur détecté ou choisi, « ne pas importer les x premières lignes », association de chaque colonne à une rubrique (Nom, Prénom, Nom et prénom, Classe, Date de naissance, Infos, Note T1‑T3, Appréciation T1‑T3 ; les titres sont reconnus automatiquement).
- Les élèves sont reconnus par nom + prénom (accents, majuscules, tirets ignorés) ; les existants sont mis à jour, les autres créés si la case est cochée.
- Les notes acceptent la virgule décimale et les annotations PRONOTE : `A D N I R` / `Abs Disp N.Not Inap N.Rdu` (non comptées : la note n'est pas modifiée) et `Z W` / `Abs* N.Rdu*` (comptées 0).

**Exporter** (bouton « ⭱ Exporter (PRONOTE, tableur)… ») : choix du trimestre, des champs (nom, prénom, classe, infos, note, appréciation, moyennes de travail A à E, séance +/−, travail, oublis), ligne de titres facultative, séparateur tabulation ou point‑virgule ; « Copier » place le tableau dans le presse‑papiers, « Enregistrer » crée un fichier texte UTF‑8.

À savoir : d'après la documentation, l'import de listes dans PRONOTE est réservé au mode administratif ; côté professeur, les appréciations se saisissent dans *Bulletins > Saisie des appréciations*. Aucune fonction d'import des appréciations depuis un fichier n'est documentée pour les professeurs : l'export est donc prévu pour un copier‑coller ou une saisie assistée, à vérifier dans votre PRONOTE. La longueur visée d'une appréciation (255 caractères par défaut dans PRONOTE) et la longueur à ne pas dépasser (360 par défaut) sont réglables dans les préférences ; au-delà de la première, l'appréciation est signalée en orange, au-delà de la seconde en rouge (et à l'export).

## Préférences

Bouton **Préférences** (ou `Ctrl+,`) : thème (**clair**, **sombre** ou automatique selon Windows), densité du tableau (**resserré** par défaut, pour un portable ; **normal** pour un grand écran), **titres des colonnes** (trois présentations : le titre, avec son pictogramme au-dessus si les pictogrammes sont activés ; le **pictogramme seul**, le titre complet apparaissant au survol ou à l'appui long — les colonnes sans pictogramme gardent leur titre ; ou des **titres inclinés à 60°** comme dans un carnet de notes papier, qui n'imposent plus leur largeur aux colonnes ), **colonnes figées** (n°, nom et prénom restent affichés à gauche quand on fait défiler le tableau vers la droite ; au choix : aucune, jusqu'au nom, jusqu'au prénom — par défaut —, ou jusqu'aux infos ; ignoré si ces colonnes prennent plus de la moitié de la largeur), seuils d'alerte orange/rouge, archives automatiques, longueur des appréciations, verrouillage automatique. Les réglages sont enregistrés dans `preferences.json` (lisible, non chiffré) dans le dossier de données.

Pour ajouter un réglage : ajouter une entrée au tableau `SCHEMA` de `suiviclasse/prefs.py` (clé, libellé, bornes, valeur par défaut) ; il apparaît dans la fenêtre et est validé automatiquement. Il reste à l'utiliser via `app.values["<clé>"]`.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `suiviclasse/vault.py` | coffre chiffré (scrypt + AES‑GCM), archives |
| `suiviclasse/prefs.py` | préférences (schéma → validation → fenêtre) |
| `suiviclasse/exchange.py` | import/export PRONOTE et tableurs (fonctions pures) |
| `suiviclasse/model.py` | structure des données et calculs (compteurs, totaux) |
| `suiviclasse/paths.py` | emplacement du dossier de données |
| `suiviclasse/ui/app.py` | fenêtre principale, enregistrement, archives, verrouillage |
| `suiviclasse/ui/theme.py` | apparence : palettes clair/sombre, style des widgets |
| `suiviclasse/ui/table.py` | tableau d'une classe |
| `suiviclasse/plan.py` | plan de classe : salles, répartitions, remplissage automatique (fonctions pures) |
| `suiviclasse/ui/plan_view.py`, `salle_editor.py` | vue « Plan de classe », éditeur de salles |
| `suiviclasse/ui/dialogs.py` | fiche élève, import, export, archives, préférences |

Les fichiers de données sont compatibles avec la première version de SuiviClasse (Electron) : un `suivi.enc` existant s'ouvre tel quel.

## Tests

```bash
python -m unittest discover -s tests -t .
```
