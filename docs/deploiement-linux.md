# Déploiement sur Linux (TrésoPerso)

## 1. Prérequis

- Python 3.11 ou supérieur
- `python3-tkinter` (Tkinter)
- `pip` / `venv`
- SQLite3 (généralement présent)

### Fedora

```bash
sudo dnf install python3 python3-tkinter python3-pip
```

### Ubuntu / Debian

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip python3-tk sqlite3
```

### Arch Linux

```bash
sudo pacman -S python tk
```

## 2. Récupération du projet

```bash
git clone <url-du-depot>
cd TresoPerso
```

## 3. Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Lancement

```bash
source venv/bin/activate
python main.py
```

Au premier lancement, l'application crée automatiquement :
- la base de données `data/tresoperso.db`
- les dossiers `data/`, `backups/`, `exports/`

## 5. Mise à jour

```bash
git pull
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## 6. Sauvegarde / restauration

- Sauvegarde manuelle : menu **Paramètres** → « Créer une sauvegarde maintenant »
- Restauration : menu **Paramètres** → « Restaurer une sauvegarde... »
- Les fichiers de sauvegarde sont des fichiers `.db` SQLite

## 7. Packaging (optionnel, binaire Linux)

> À tester sur une distribution cible similaire.

```bash
source venv/bin/activate
pip install pyinstaller
pyinstaller --noconfirm --windowed --name TresPerso \
  --add-data "database/schema.sql:database" \
  --add-data "assets:assets" \
  main.py
```

Le binaire sera généré dans `dist/TresPerso/`.

## 8. Dépannage

- **`ModuleNotFoundError: tkinter`** : installer le paquet Tkinter de la distribution (`python3-tkinter` / `python3-tk` / `tk`).
- **Erreur matplotlib/PDF** : vérifier l'installation des dépendances `pip install -r requirements.txt`.
- **Problème d'affichage GUI sur serveur** : une session graphique (X11/Wayland) est nécessaire.
