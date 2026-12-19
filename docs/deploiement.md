# Guide de déploiement — TrésoPerso

Ce dossier décrit comment installer, lancer et (optionnellement) packager **TrésoPerso** sur les principaux systèmes d'exploitation.

## Prérequis communs

- Python **3.11+**
- Tkinter (interface graphique)
- SQLite3 (généralement inclus avec Python)
- Dépendances Python du projet : `matplotlib`, `Pillow`, `reportlab`

## Guides par système

- [Déploiement sur Linux](./deploiement-linux.md)
- [Déploiement sur Windows](./deploiement-windows.md)
- [Déploiement sur macOS](./deploiement-macos.md)

## Lancement rapide (développement)

```bash
python -m venv venv
# Activer l'environnement (voir guide OS)
pip install -r requirements.txt
python main.py
```

## Données applicatives

- Base SQLite : `data/tresoperso.db` (créée automatiquement au premier lancement)
- Sauvegardes : `backups/`
- Exports : `exports/`

> Les dossiers runtime sont créés automatiquement au démarrage.

## Packaging (optionnel)

Pour distribuer l'application sans demander l'installation de Python aux utilisateurs, vous pouvez utiliser **PyInstaller**.

Exemple (à adapter selon l'OS) :

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --name TresPerso main.py
```

> Remarque : selon la plateforme, vous devrez peut-être ajouter les ressources (`assets/`, `database/schema.sql`) et tester le binaire sur une machine cible propre.
