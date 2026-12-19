# Déploiement sur macOS (TrésoPerso)

## 1. Prérequis

- macOS (Intel ou Apple Silicon)
- Python 3.11 ou supérieur
- Tkinter (inclus avec python.org, ou via paquet système)
- Outils de ligne de commande Xcode (recommandé)

Installation des outils Xcode (si nécessaire) :

```bash
xcode-select --install
```

### Option A — Python depuis python.org (recommandé)

Installer Python 3.11+ depuis https://www.python.org/downloads/macos/.
Cette distribution inclut généralement Tkinter.

### Option B — Homebrew

```bash
brew install python@3.11 python-tk@3.11
```

> Selon la version de Homebrew, le paquet Tkinter peut être `python-tk@3.11`.

## 2. Récupération du projet

```bash
git clone <url-du-depot>
cd TresoPerso
```

## 3. Installation

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Lancement

```bash
source venv/bin/activate
python main.py
```

Au premier lancement, l'application crée automatiquement :
- `data/tresoperso.db`
- `backups/`
- `exports/`

## 5. Mise à jour

```bash
git pull
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## 6. Sauvegarde / restauration

- Sauvegarde : **Paramètres** → « Créer une sauvegarde maintenant »
- Restauration : **Paramètres** → « Restaurer une sauvegarde... »
- Les sauvegardes sont des fichiers `.db` (SQLite)

## 7. Packaging (optionnel, app macOS)

```bash
source venv/bin/activate
pip install pyinstaller
pyinstaller --noconfirm --windowed --name TresPerso \
  --add-data "database/schema.sql:database" \
  --add-data "assets:assets" \
  main.py
```

Le bundle sera généré dans `dist/`.

### Notes Apple Silicon / Intel

- Construire l'application sur le même type d'architecture que la cible (ou utiliser un build universel si nécessaire).
- Pour distribution large, prévoir signature/notarisation Apple (sinon Gatekeeper peut bloquer l'app).

## 8. Dépannage

- **Tkinter ne fonctionne pas / fenêtre ne s'affiche pas** : utiliser Python de python.org ou installer `python-tk`.
- **Erreur de permissions** : vérifier les droits d'accès au dossier du projet (lecture/écriture pour `data/`, `backups/`, `exports/`).
- **PDF/Graphiques** : vérifier que `reportlab` et `matplotlib` sont installés dans le venv.
