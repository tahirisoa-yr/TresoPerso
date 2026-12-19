# 💰 TrésoPerso — Logiciel de gestion de trésorerie personnelle

## 1. Présentation du projet

**TrésoPerso** est un logiciel Desktop de gestion financière personnelle développé en Python avec Tkinter et SQLite.

L'objectif est de permettre à un particulier de gérer efficacement son argent, suivre ses mouvements financiers, contrôler ses dépenses, gérer son épargne et surveiller ses dettes.

L'application doit être simple à utiliser, intuitive, rapide et fonctionner entièrement hors ligne.

### Objectifs principaux

- Centraliser tous les comptes financiers.
- Suivre les entrées et sorties d'argent.
- Planifier les revenus et dépenses récurrents.
- Gérer les dettes et les remboursements.
- Suivre l'évolution de l'épargne.
- Visualiser la situation financière à travers un tableau de bord.
- Consulter l'historique des opérations.

---

## 2. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python 3 | Langage principal |
| Tkinter / ttk | Interface graphique |
| SQLite | Base de données locale |
| Matplotlib | Graphiques et statistiques |
| SQLAlchemy (optionnel) | Gestion de la base de données |
| Pillow | Gestion des images et icônes |

L'application doit fonctionner sans connexion Internet.

---

## 3. Modules fonctionnels

### 3.1. Gestion des comptes

Permettre de gérer plusieurs comptes financiers.

Types de comptes :

- Compte bancaire.
- Mobile Money (MVola, Orange Money, Airtel Money).
- Compte espèces (argent liquide).
- Compte épargne.

Informations d'un compte :

- Nom du compte.
- Type de compte.
- Banque ou opérateur.
- Numéro du compte (facultatif).
- Solde initial.
- Solde actuel.
- Devise.
- Date de création.
- Statut (actif ou archivé).

Fonctionnalités :

- Ajouter un compte.
- Modifier un compte.
- Supprimer un compte si aucune opération ne le référence.
- Consulter le solde.
- Consulter l'historique des transactions.
- Effectuer un transfert entre deux comptes.

### 3.2. Gestion des revenus

Gérer toutes les rentrées d'argent.

#### Revenus récurrents

Exemples :

- Salaire mensuel.
- Loyer reçu.
- Abonnement ou prestation régulière.
- Revenus d'activités commerciales.

Informations :

- Libellé.
- Catégorie.
- Montant.
- Compte destinataire.
- Fréquence (quotidienne, hebdomadaire, mensuelle, annuelle).
- Date de début.
- Date de fin (facultative).
- Prochaine date de réception.
- Statut.

Le système doit générer automatiquement les opérations attendues lorsqu'elles arrivent à échéance, sans créer de doublons.

#### Revenus ponctuels

Exemples :

- Vente d'un objet.
- Prime.
- Cadeau.
- Prestation exceptionnelle.
- Autres revenus.

Informations :

- Libellé.
- Catégorie.
- Montant.
- Compte destinataire.
- Date de réception.
- Description.
- Pièce justificative (facultative).

### 3.3. Gestion des dépenses

Permettre de suivre toutes les sorties d'argent.

#### Dépenses récurrentes

Exemples :

- Loyer.
- Électricité et eau.
- Internet.
- Téléphone.
- Abonnements.
- Frais de scolarité.
- Assurance.

Informations :

- Libellé.
- Catégorie.
- Montant prévu.
- Compte débité.
- Fréquence.
- Date de début.
- Date de fin.
- Prochaine échéance.
- Statut.

Le système doit afficher les dépenses à venir et les échéances dépassées.

#### Dépenses occasionnelles

Exemples :

- Courses alimentaires.
- Transport.
- Santé.
- Vêtements.
- Loisirs.
- Réparation.
- Achats divers.

Informations :

- Libellé.
- Catégorie.
- Montant.
- Compte débité.
- Date.
- Description.
- Justificatif facultatif.

### 3.4. Gestion de l'épargne

Permettre de créer et suivre plusieurs objectifs d'épargne.

Exemples :

- Épargne de sécurité.
- Achat d'une voiture.
- Construction d'une maison.
- Projet professionnel.
- Voyage.
- Épargne personnelle.

Informations d'un objectif :

- Nom de l'objectif.
- Montant cible.
- Montant déjà épargné.
- Date de début.
- Date limite.
- Compte associé.
- Description.
- Statut.

Fonctionnalités :

- Créer un objectif d'épargne.
- Ajouter de l'argent à une épargne.
- Retirer de l'argent.
- Consulter la progression.
- Afficher le pourcentage atteint.
- Afficher le montant restant.
- Consulter l'historique des mouvements.

Important : les transferts vers un compte épargne ne doivent pas être comptabilisés comme des dépenses. Ils représentent un transfert entre comptes.

### 3.5. Gestion des dettes

Permettre de suivre les sommes empruntées et les sommes prêtées.

Deux types de dettes :

**Dettes à rembourser :**
- Emprunt auprès d'une personne.
- Crédit bancaire.
- Dette commerciale.
- Autres emprunts.

**Créances à récupérer :**
- Argent prêté à une personne.
- Avance accordée.
- Dette d'un tiers envers l'utilisateur.

Informations :

- Nom du créancier ou débiteur.
- Type de dette.
- Montant initial.
- Montant déjà remboursé.
- Montant restant.
- Date d'emprunt ou de prêt.
- Date limite de remboursement.
- Taux d'intérêt facultatif.
- Description.
- Statut.

Fonctionnalités :

- Enregistrer une dette.
- Enregistrer un remboursement partiel ou total.
- Consulter le solde restant.
- Afficher les échéances.
- Consulter l'historique des remboursements.
- Signaler les dettes en retard.

Chaque remboursement doit générer une transaction financière liée au compte concerné.

### 3.6. Tableau de bord

Le tableau de bord est la page principale de l'application.

Il doit afficher les indicateurs financiers suivants :

**Indicateurs principaux :**

- Solde total disponible.
- Total des comptes bancaires.
- Total Mobile Money.
- Total des espèces.
- Total de l'épargne.
- Revenus du mois.
- Dépenses du mois.
- Reste à vivre.
- Total des dettes à rembourser.
- Total des créances à récupérer.

**Graphiques :**

- Évolution des revenus et dépenses.
- Répartition des dépenses par catégorie.
- Répartition des soldes par compte.
- Évolution de l'épargne.
- Comparaison des revenus et dépenses mensuels.

**Alertes :**

- Dépenses récurrentes à venir.
- Revenus attendus.
- Dettes proches de l'échéance.
- Dettes en retard.
- Objectifs d'épargne non atteints.

Ajouter un filtre par période :

- Aujourd'hui.
- Cette semaine.
- Ce mois.
- Cette année.
- Période personnalisée.

---

## 4. Fonctionnalités complémentaires

### 4.1. Historique des transactions

Afficher toutes les opérations financières dans un tableau.

Colonnes :

- Date.
- Libellé.
- Type d'opération.
- Catégorie.
- Compte.
- Montant.
- Description.

Fonctionnalités :

- Recherche par libellé.
- Filtrage par compte.
- Filtrage par catégorie.
- Filtrage par type.
- Filtrage par période.
- Modification d'une transaction.
- Suppression avec confirmation.
- Export CSV.

### 4.2. Gestion des catégories

Créer des catégories personnalisées pour les revenus et les dépenses.

Exemples de dépenses :

- Alimentation.
- Logement.
- Transport.
- Santé.
- Éducation.
- Communication.
- Loisirs.
- Factures.
- Shopping.
- Autres.

Exemples de revenus :

- Salaire.
- Commerce.
- Prestations.
- Investissements.
- Cadeaux.
- Autres.

### 4.3. Budgets mensuels

Ajouter un module de gestion des budgets.

Fonctionnalités :

- Définir un budget mensuel par catégorie.
- Définir un budget global.
- Suivre les dépenses réalisées.
- Afficher le montant restant.
- Alerter lorsque le budget est dépassé.
- Visualiser les budgets sous forme de barres de progression.

### 4.4. Rapports financiers

Permettre de générer des rapports :

- Rapport mensuel.
- Rapport annuel.
- Rapport des revenus.
- Rapport des dépenses.
- Rapport des dettes.
- Rapport de l'épargne.
- Bilan financier.

Prévoir l'export des rapports en CSV et PDF.

### 4.5. Sauvegarde et restauration

- Sauvegarder la base SQLite.
- Choisir l'emplacement de sauvegarde.
- Restaurer une sauvegarde.
- Prévoir une sauvegarde automatique facultative.
- Éviter les pertes de données.

---

## 5. Interface utilisateur

Créer une interface graphique moderne, professionnelle et ergonomique.

### Style graphique

- Design moderne et minimaliste.
- Navigation latérale à gauche.
- Tableau de bord central.
- Couleurs sobres.
- Icônes pour les modules.
- Tableaux avec recherche et filtres.
- Formulaires clairs.
- Fenêtres de confirmation.
- Messages de succès et d'erreur.

### Menu principal

1. Tableau de bord.
2. Mes comptes.
3. Revenus.
4. Dépenses.
5. Épargne.
6. Dettes et créances.
7. Budgets.
8. Transactions.
9. Catégories.
10. Rapports.
11. Paramètres.

### Ergonomie

- Interface entièrement en français.
- Montants affichés avec séparateurs de milliers.
- Devise par défaut : Ariary (MGA).
- Format de date : JJ/MM/AAAA.
- Possibilité de modifier la devise.
- Redimensionnement de la fenêtre.
- Navigation sans rechargement de l'application.

---

## 6. Architecture technique

Organiser le projet en architecture modulaire afin de faciliter la maintenance et les évolutions.

Structure proposée :

```text
tresoperso/
│
├── main.py
├── config.py
├── requirements.txt
├── README.md
│
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── schema.sql
│   ├── migrations.py
│   └── seed.py
│
├── models/
│   ├── account.py
│   ├── transaction.py
│   ├── income.py
│   ├── expense.py
│   ├── recurring.py
│   ├── saving.py
│   ├── debt.py
│   ├── budget.py
│   └── category.py
│
├── services/
│   ├── account_service.py
│   ├── transaction_service.py
│   ├── income_service.py
│   ├── expense_service.py
│   ├── recurring_service.py
│   ├── saving_service.py
│   ├── debt_service.py
│   ├── budget_service.py
│   ├── dashboard_service.py
│   ├── report_service.py
│   └── backup_service.py
│
├── views/
│   ├── main_window.py
│   ├── dashboard_view.py
│   ├── accounts_view.py
│   ├── income_view.py
│   ├── expense_view.py
│   ├── savings_view.py
│   ├── debts_view.py
│   ├── budgets_view.py
│   ├── transactions_view.py
│   ├── categories_view.py
│   ├── reports_view.py
│   └── settings_view.py
│
├── components/
│   ├── sidebar.py
│   ├── header.py
│   ├── cards.py
│   ├── tables.py
│   ├── forms.py
│   └── dialogs.py
│
├── utils/
│   ├── currency.py
│   ├── date_utils.py
│   ├── validators.py
│   └── formatters.py
│
├── assets/
│   ├── icons/
│   └── images/
│
├── exports/
│
├── backups/
│
└── tests/
    ├── test_accounts.py
    ├── test_transactions.py
    ├── test_debts.py
    └── test_savings.py
```

---

## 7. Modèle de données SQLite

Créer les tables suivantes :

### accounts
- id
- name
- account_type
- provider
- account_number
- initial_balance
- currency
- is_active
- created_at

### categories
- id
- name
- category_type
- description

### transactions
- id
- account_id
- category_id
- transaction_type
- label
- amount
- transaction_date
- description
- transfer_group_id
- created_at
- updated_at

### recurring_operations
- id
- label
- operation_type
- category_id
- account_id
- amount
- frequency
- start_date
- end_date
- next_due_date
- is_active

### savings_goals
- id
- name
- target_amount
- current_amount
- account_id
- start_date
- deadline
- description
- status

### debts
- id
- person_name
- debt_type
- initial_amount
- interest_rate
- start_date
- due_date
- description
- status

### debt_payments
- id
- debt_id
- account_id
- amount
- payment_date
- transaction_id
- description

### budgets
- id
- category_id
- amount
- month
- year

### settings
- id
- setting_key
- setting_value

Prévoir les clés étrangères, les index et les contraintes nécessaires.

Les montants doivent être stockés en unités monétaires entières pour éviter les erreurs d'arrondi.

---

## 8. Règles de gestion importantes

Ces règles doivent être respectées dans toute l'application.

1. Toute opération financière doit être enregistrée dans la table `transactions`.
2. Le solde d'un compte doit être calculé à partir du solde initial et des transactions.
3. Un transfert entre deux comptes doit créer deux mouvements liés : un débit et un crédit.
4. Un transfert ne doit pas être considéré comme un revenu ou une dépense.
5. Une opération récurrente ne doit jamais être générée deux fois pour la même échéance.
6. Les remboursements de dettes doivent être liés aux transactions correspondantes.
7. Les mouvements d'épargne entre comptes ne doivent pas être comptabilisés comme des dépenses.
8. Une transaction supprimée ou modifiée doit actualiser les indicateurs du tableau de bord.
9. Les opérations financières doivent être exécutées dans des transactions SQLite (`COMMIT` / `ROLLBACK`) pour éviter les incohérences.
10. L'application doit empêcher les montants nuls ou négatifs lorsque le contexte ne les autorise pas.

**Important :** utiliser un système de calcul centralisé des soldes. Ne pas modifier directement les soldes sans créer les transactions correspondantes.

---

## 9. Sécurité et fiabilité

- Utiliser les requêtes SQL paramétrées.
- Activer les clés étrangères SQLite.
- Gérer les erreurs avec des exceptions.
- Valider les données avant insertion.
- Éviter les suppressions accidentelles.
- Effectuer des sauvegardes régulières.
- Protéger la cohérence des données.
- Prévoir des tests unitaires pour les calculs financiers.

---

## 10. Installation et lancement

> Guides détaillés par OS : [docs/deploiement.md](./docs/deploiement.md)

### Prérequis

- Python 3.11 ou supérieur.
- Tkinter.
- SQLite3.

### Installation

```bash
git clone <repository-url>
cd tresoperso
```

Créer un environnement virtuel :

```bash
python -m venv venv
```

Activer l'environnement sous Linux :

```bash
source venv/bin/activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

Lancer l'application :

```bash
python main.py
```

---

## 11. Dépendances Python

Exemple de `requirements.txt` :

```text
matplotlib
Pillow
reportlab
```

Tkinter et SQLite sont généralement fournis séparément par les paquets système Python.

Sous Fedora :

```bash
sudo dnf install python3 python3-tkinter python3-pip
```

---

## 12. Phases de développement

Développer le logiciel progressivement.

### Phase 1 — Fondations
- Création de l'architecture.
- Initialisation de SQLite.
- Création des tables.
- Création de la fenêtre principale.
- Navigation latérale.

### Phase 2 — Gestion financière
- Gestion des comptes.
- Gestion des catégories.
- Revenus ponctuels.
- Dépenses occasionnelles.
- Transferts entre comptes.
- Historique des transactions.

### Phase 3 — Automatisation
- Revenus récurrents.
- Dépenses récurrentes.
- Gestion des échéances.
- Génération automatique des opérations.

### Phase 4 — Épargne et dettes
- Objectifs d'épargne.
- Mouvements d'épargne.
- Gestion des dettes.
- Remboursements.
- Gestion des créances.

### Phase 5 — Analyse financière
- Tableau de bord.
- Graphiques.
- Budgets.
- Statistiques.
- Rapports PDF et CSV.

### Phase 6 — Finalisation
- Sauvegarde et restauration.
- Tests.
- Corrections.
- Amélioration de l'interface.
- Préparation à la distribution.

---

## 13. Consignes

Tu dois agir comme un développeur Python senior spécialisé dans les applications Desktop.

Respecter les consignes suivantes :

1. Développer une véritable application fonctionnelle, pas une simple maquette.
2. Respecter l'architecture modulaire proposée.
3. Séparer les modèles, les services, la base de données et les interfaces graphiques.
4. Éviter de mettre toute la logique dans `main.py`.
5. Utiliser Tkinter avec `ttk` pour construire une interface professionnelle.
6. Utiliser SQLite pour la persistance des données.
7. Prévoir des validations et des messages d'erreur explicites.
8. Écrire du code propre, documenté et maintenable.
9. Tester les opérations financières et les calculs de soldes.
10. Ne jamais utiliser de données fictives dans les indicateurs réels du tableau de bord.
11. Prévoir des données de démonstration uniquement sur demande.
12. Ne pas développer toutes les fonctionnalités dans un seul fichier.
13. Respecter les règles de gestion financière définies dans ce document.

### Priorité de développement

Commencer par les fondations, puis développer chaque module progressivement.

À chaque étape :

- Créer les fichiers nécessaires.
- Implémenter les fonctionnalités.
- Vérifier le fonctionnement.
- Exécuter les tests.
- Corriger les erreurs avant de passer à l'étape suivante.

**Résultat attendu :** un logiciel de trésorerie personnelle complet, stable, intuitif et utilisable quotidiennement pour gérer ses finances personnelles, avec une interface entièrement en français et une devise par défaut en Ariary (MGA).

---

## 14. Nom du projet

Nom proposé : **TrésoPerso**

Slogan : *Maîtrisez votre argent, anticipez votre avenir.*


