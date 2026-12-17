# Journal de bord : Mini Projet ERP (Odoo)

Matière ERP Programming. Le journal du volet Big Data est dans `../Mini Projet Big Data/docs/journal_de_bord.md`.

## Séance S8 : 06/11/2026 · Premier module `predimaint` installable

### Objectif de la séance

Disposer d'un module `predimaint` qui s'installe sans erreur dans Odoo 17 Community et que
l'on peut démontrer : alerte critique → demande d'intervention prédictive → validation
humaine → onglet Santé de l'équipement.

### Ce qui est réalisé

| Élément | Détail |
| --- | --- |
| Étude du standard | Lecture du code du module Maintenance pour relever les identifiants exacts : vue `maintenance.hr_equipment_view_form`, champ `maintenance_type` de `maintenance.request` (corrective / préventive), groupe `maintenance.group_equipment_manager`, étape `maintenance.stage_0`, menu `maintenance.menu_maintenance_title`. |
| Module | `odoo/predimaint`, version `17.0.1.0.0`, dépendances `maintenance` et `stock`. Dossiers `models`, `views`, `security`, `data`, `reports`, `tests`. |
| Modèles | Extension de `maintenance.equipment` (identifiant capteur, score de santé, état calculé et stocké, dernière mesure, MTBF capteurs, disponibilité, alertes) ; nouveaux modèles `predimaint.sensor.threshold` et `predimaint.alert` ; extension de `maintenance.request` (type « Prédictive », alerte d'origine). |
| API | Méthode `predimaint.alert.create_from_api(vals)` appelable en XML-RPC ; une alerte critique crée une demande prédictive à l'étape « Nouvelle demande », affectée à l'équipe de l'équipement, ou se rattache à la demande déjà ouverte. |
| Décision humaine | Boutons « Valider et créer la demande » et « Fausse alerte », réservés au responsable maintenance. Aucune date planifiée par la plateforme. |
| Vues | Onglet « Santé » et bouton « Alertes » ajoutés au formulaire équipement par `inherit_id` + `xpath` ; score et état dans la liste des équipements ; liste, formulaire et recherche des alertes ; liste éditable des seuils ; menu Maintenance › PrediMaint (Alertes, Seuils capteurs). |
| Sécurité | `ir.model.access.csv` : lecture pour les utilisateurs internes, droits complets pour le responsable maintenance. |
| Données | 2 équipes, 4 catégories, 20 équipements `PRESSE-01`…`POMPE-05` (scores variés, voir ci-dessous), 19 seuils réalistes. Fichier `data/predimaint_data.xml` en `noupdate`. |
| Tests | 17 tests `TransactionCase` : état de santé, bornes du score, contrainte des seuils, séquence, déduplication, demande fermée non réutilisée, champs interdits dans l'API, boutons. **Résultat : 0 échec, 0 erreur.** |
| Installation | Base de travail `predimaint` : installation sans WARNING ni ERROR, interface vérifiée en français. |
| Outils | `scripts/envoyer_alerte.py` (simule le connecteur Big Data), `README.md`, `config/odoo.conf.example`. |

Répartition des états dans les données : COMP-04 Critique (35) ; PRESSE-03 (63), CONV-04 (58)
et POMPE-05 (66) en Surveillance ; les 16 autres en Normal.

### Difficultés rencontrées

1. **Champ `mtbf` déjà présent.** Le module Maintenance définit déjà `mtbf` (en jours, calculé
   sur les demandes correctives). Le redéfinir aurait cassé le calcul standard.
2. **Nom de l'étape « Nouvelle ».** Dans le code, l'étape s'appelle « New Request », traduite
   « Nouvelle demande ». Une recherche par nom dépendrait de la langue.
3. **Création de base refusée par PostgreSQL 18.** Odoo crée ses bases depuis `template0` avec
   `LC_COLLATE "C"`, mais `LC_CTYPE` reste `French_Tunisia.1252`. PostgreSQL 18 sous Windows
   refuse alors toute connexion : « les collationnements avec des valeurs différentes pour le
   tri et le jeu de caractères ne sont pas supportés sur cette plateforme ».
4. **Conflit de port.** Le service Windows `odoo-server-17.0` tourne déjà sur le port 8069
   et redémarre automatiquement au démarrage du PC.
5. **Droits d'écriture.** Le dossier de données du service (`Program Files\…\sessions`) n'est
   pas modifiable sans droits administrateur.

### Solutions testées

- Problème 3 : lancer Odoo avec `-d predimaint_test` → échec (base créée en C / French_Tunisia).
  Comparaison avec la base existante `logicile`, qui fonctionne : elle est en `C` / `C`.
- Problème 4 : modifier le `odoo.conf` du service → écarté, car il faut des droits
  administrateur et cela modifie la configuration du service.

### Corrections retenues

| Problème | Correction | Justification |
| --- | --- | --- |
| 1 | Nouveau champ `pm_mtbf_hours` (MTBF capteurs en heures) | On ajoute sans modifier le standard. |
| 2 | Étape retrouvée par son identifiant XML `maintenance.stage_0` | L'identifiant ne change ni avec la langue ni avec un renommage. |
| 3 | Bases créées à l'avance en `LC_COLLATE 'C' LC_CTYPE 'C'` (comme `logicile`) ; Odoo les initialise | Seule configuration acceptée par PostgreSQL 18 sous Windows. |
| 4 | Copie de configuration `config/odoo.conf` pour PyCharm, port **8070** | Le service et PyCharm cohabitent ; aucune manipulation administrateur le jour de la démo. |
| 5 | `data_dir` dans `.odoo_data/` du projet | Dossier accessible en écriture, exclu de Git. |
| Mots de passe | `config/odoo.conf` et `.odoo_data/` dans `.gitignore` ; seul `odoo.conf.example` (sans mot de passe) est versionné ; le script d'alerte demande le mot de passe au clavier | Consigne : aucun mot de passe dans Git. |

### Choix de conception à justifier

- **Héritage (`_inherit`) plutôt que modification** : le module Maintenance reste intact,
  il peut être mis à jour par Odoo sans perdre nos ajouts.
- **`selection_add` avec `ondelete='set default'`** : on ajoute « Prédictive » sans recopier
  la liste ; si le module est désinstallé, les demandes prédictives redeviennent correctives
  au lieu de bloquer la désinstallation.
- **État de santé `store=True`** : il peut être filtré, groupé et utilisé dans un kanban coloré.
- **Liste blanche des champs de l'API** : la chaîne Big Data ne peut envoyer que la mesure ;
  elle ne peut pas forcer l'état d'une alerte ou la demande liée.
- **Déduplication sur « demande ouverte »** (étape non terminée et non archivée) : une machine
  en dérive envoie des dizaines d'alertes ; une seule demande doit être créée.

### Reste à faire (séances suivantes)

- Kanban des équipements coloré par état ; vues graphique et pivot des alertes.
- Rapport QWeb « Fiche santé équipement » (dossier `reports/` préparé).
- `ir.cron` d'escalade (alerte critique non traitée sous 2 h) et message Discuss à l'équipe.
- Groupes de la section 5.4 (opérateur, technicien, direction, utilisateur API), règle
  `ir.rule` par équipe, tests avec des utilisateurs non administrateurs.
- L'action standard « demandes d'une équipe » (tableau de bord Maintenance) filtre
  `maintenance_type in ['preventive', 'corrective']` : les demandes prédictives n'y
  apparaissent pas. À traiter par héritage de l'action.
- Webhook sortant vers le connecteur ; import CSV de l'historique.

---

## Séance S11 : 04/12/2026 · Note de cadrage

### Ce qui est réalisé

| Élément | Détail |
| --- | --- |
| Note de cadrage | `docs/rapport/Note_de_cadrage_ERP_S11.pdf` : contexte, acteurs, processus AS-IS et irritants, processus TO-BE dans Odoo, KPI, périmètre, planning des séances restantes, risques et parades. |
| Rapport final | La même analyse forme le chapitre 1 du rapport commun (ERP et Big Data). |
| Achats | Modules `purchase` et `purchase_stock` installés (dépendances du module, version `17.0.1.1.0`). |
| Fournisseurs | 5 fournisseurs fictifs (Nabeul, Sousse, Tunis, Bizerte), un par famille de pièces, avec leur délai de livraison. |
| Pièces détachées | **30 pièces** dans la catégorie « Pièces détachées maintenance » : stockables, achetables, non vendables, route « Acheter », fournisseur principal et prix (`data/predimaint_pieces_data.xml`, généré par `scripts/generer_pieces.py`). |
| Stock minimum | 30 règles de réapprovisionnement (min / max) : sous le minimum, Odoo propose un achat jusqu'au maximum. |
| Stock de départ | 106 pièces en stock, par un ajustement d'inventaire standard ; aucune pièce sous le minimum au départ. |
| Tests | 2 tests ajoutés (30 pièces complètes avec règle ; stock de départ non doublé) : **19 tests, 0 échec, 0 erreur**. Mise à jour de la base `predimaint` : 0 avertissement. |

### Difficultés et corrections

| Problème | Correction |
| --- | --- |
| Une balise `<function>` placée dans un bloc `noupdate` n'est exécutée qu'à l'installation, pas à la mise à jour : le stock de départ n'aurait jamais été créé dans la base existante. | Bloc séparé sans `noupdate`, et méthode `_predimaint_set_initial_stock` qui ignore une pièce ayant déjà du stock : rejouable sans doubler le stock ni écraser un inventaire. |
| Une route « Acheter » est nécessaire pour qu'une règle de stock minimum crée une demande d'achat. | Dépendance explicite à `purchase_stock` et route `purchase_stock.route_warehouse0_buy` sur chaque pièce. |

### Choix à justifier

- **Valeurs de référence des KPI calculées sur l'historique** (jeu Azure PdM, 243 pannes et 671 interventions
  en 2015) plutôt que fixées à l'avance : aucun chiffre inventé.
- **Décision humaine** : la plateforme ne planifie aucune intervention ; le responsable valide chaque alerte.

### Prochaine étape (S12, samedi 05/12)

Kanban des équipements coloré par état de santé ; graphique et tableau croisé des alertes.

---

## Séance S12 : 12/12/2026 · Vues d'analyse

### Ce qui est réalisé

| Élément | Détail |
| --- | --- |
| Kanban des équipements | Héritage de `maintenance.hr_equipment_view_kanban` : carte verte (normal), orange (surveillance) ou rouge (critique), badge d'état et score de santé sur 100. En vue groupée, la barre de progression compte les machines par état. |
| Recherche des équipements | Filtres « Santé : normal / surveillance / critique » et regroupement par état de santé. |
| Analyse des alertes | Nouveau menu Maintenance › PrediMaint › Analyse des alertes : graphique en barres empilées (alertes par équipement et par gravité) et tableau croisé (équipements × mois). Les deux vues sont aussi disponibles depuis le menu Alertes. |
| Demandes de l'équipe | L'action standard du tableau de bord Maintenance filtrait `maintenance_type in ['preventive', 'corrective']` : les demandes prédictives n'apparaissaient pas. Le module redéfinit seulement le domaine de cette action (le fichier du module Maintenance n'est pas modifié). |
| Alertes de test | `scripts/envoyer_alertes_test.py` : 14 alertes **simulées** (octobre à décembre), envoyées par `create_from_api` comme le fera le connecteur. 2 sont critiques et ont créé 2 demandes prédictives. |
| Tests | 2 tests ajoutés (demande prédictive visible dans l'action de l'équipe ; vues kanban, graphique et pivot) : **21 tests, 0 échec, 0 erreur**. Module en version `17.0.1.2.0`, mise à jour de la base `predimaint` sans avertissement. |

### Difficultés et corrections

| Problème | Correction |
| --- | --- |
| La couleur standard des cartes vient d'un champ `color` choisi à la main. | Remplacement de l'attribut `t-attf-class` de la carte par héritage : la couleur dépend de `health_state`. |
| Le domaine de l'action d'équipe est écrit dans le module Maintenance. | Redéfinition du seul champ `domain` de l'enregistrement `maintenance.hr_equipment_todo_request_action_from_dashboard` depuis notre module. |

### Prochaine étape

Rapport QWeb « Fiche santé équipement », puis escalade automatique (`ir.cron`) des alertes critiques non traitées.

---

## Séance S13 : 12/12/2026 · Rapport QWeb « Fiche santé équipement »

### Ce qui est réalisé

| Élément | Détail |
| --- | --- |
| Rapport PDF | `reports/equipment_health_report.xml` : action `ir.actions.report` (qweb-pdf) liée au modèle équipement, donc disponible dans le menu **Imprimer** du formulaire et de la liste (plusieurs machines à la fois). Nom du fichier : « Fiche santé - COMP-04 ». |
| Contenu | En-tête de la société (`web.external_layout`) ; identifiant capteur, catégorie, équipe, numéro de série ; score de santé et état en couleur (vert, orange, rouge) ; dernière mesure ; MTBF, disponibilité, nombre d'alertes, demandes ouvertes ; seuils de la catégorie ; 10 dernières alertes avec gravité, état et demande liée. |
| Exemple | `docs/rapport/Exemple_fiche_sante_COMP-04.pdf`, généré par Odoo (wkhtmltopdf). |
| Tests | 1 test ajouté (le rendu contient le nom, l'identifiant, l'état, la gravité et les seuils) : **22 tests, 0 échec, 0 erreur**. Module en version `17.0.1.3.0`. |

### Difficultés et corrections

| Problème | Correction |
| --- | --- |
| Le test ne peut pas dépendre de wkhtmltopdf (outil externe). | Le test vérifie le rendu HTML (`_render_qweb_html`) ; le PDF est vérifié à la main dans Odoo. |
| La couleur de l'état doit suivre la même règle que le kanban. | Une seule table de correspondance état → couleur dans le modèle QWeb (`t-set`). |

### Prochaine étape

Escalade automatique (`ir.cron`) des alertes critiques non traitées sous 2 h, puis groupes de sécurité.

## Séance S16 : 16/12/2026 · Escalade automatique et groupes de sécurité

### Ce qui est réalisé

| Élément | Détail |
| --- | --- |
| Escalade | Action planifiée `ir.cron` toutes les 15 minutes : chaque alerte **critique** encore « Nouvelle » après **2 h** reçoit une activité « À faire » pour le responsable maintenance (de préférence un responsable membre de l'équipe) et un message dans le fil de l'alerte, notifié aux membres de l'équipe (Discuss). Champs « Escaladée » et « Date d'escalade » ; filtre « Escaladées ». |
| Paramétrage | Délai réglable sans code : paramètre système `predimaint.escalation_delay_hours` (2 par défaut). |
| Groupes | Catégorie « PrediMaint » : **Technicien**, **Responsable maintenance**, **Direction**, **Utilisateur API**. Les opérateurs restent de simples employés (demandes standard). |
| Règles | Technicien : seulement les alertes de **son équipe** (règle `ir.rule` sur `maintenance_team_id.member_ids`), lecture seule ; responsable : tout, décisions et seuils ; direction : lecture de tout et menu « Analyse des alertes » ; API : création d'alertes, aucune suppression. Boutons de décision réservés au responsable ; onglets et boutons d'alertes masqués aux employés sans groupe. |
| Tests | 13 tests ajoutés (`tests/test_s16.py`) avec de vrais utilisateurs non administrateurs : **35 tests, 0 échec, 0 erreur**. Module en version `17.0.1.4.0`. |
| Essai réel | Base `predimaint` mise à jour ; lancement manuel de l'action planifiée : les 4 alertes critiques non traitées (ALR0001, ALR0017, ALR0019, ALR0021) sont escaladées, avec une activité pour le responsable. |

### Difficultés et corrections

| Problème | Correction |
| --- | --- |
| Avec un vrai utilisateur API (non administrateur), `create_from_api` répondait « Équipement introuvable » : les règles du module Maintenance limitent un utilisateur à ses propres équipements. | Le droit de créer une alerte est vérifié pour l'appelant (`check_access_rights`), puis la recherche de la machine et le rattachement à la demande ouverte se font en `sudo()`. Sans cela, la recherche de la demande ouverte aurait aussi créé des doublons. |
| Un employé sans groupe PrediMaint ouvrant une fiche équipement aurait eu une erreur d'accès (onglet Santé, nombre d'alertes). | Attribut `groups` sur les éléments d'alertes ajoutés par héritage de vue. |
| Ne pas relancer le responsable à chaque passage de l'action planifiée. | Une alerte n'est escaladée qu'une fois (champ `escalated`), remis à zéro par « Remettre à Nouvelle ». |

### Choix à justifier

- **Activité Odoo plutôt qu'e-mail** : visible dans la cloche et la vue « Activités », sans serveur de messagerie.
- **Escalade sans décision automatique** : la plateforme relance, mais c'est toujours le responsable qui valide ou classe en fausse alerte (cahier des charges : pas de planification automatique).
- **Règles par équipe** : le technicien ne voit que ce qui le concerne ; la direction voit tout pour les indicateurs.

### Prochaine étape (S17, jeudi 24/12)

Pièces et stock (consommation sur une demande, réapprovisionnement), indicateurs MTTR, MTBF, disponibilité et taux de fausses alertes, recette complète et installation sur une base vierge.

