# Déploiement sur Windows (TrésoPerso)

## 1. Prérequis

- Windows 10/11
- Python 3.11 ou supérieur (https://www.python.org/downloads/windows/)
- Option Python recommandée à l'installation : **"Add Python to PATH"**

> L'installateur Python officiel pour Windows inclut généralement **Tkinter** et **SQLite**.

## 2. Récupération du projet

Avec Git :

```powershell
git clone <url-du-depot>
cd TresoPerso
```

Ou télécharger le ZIP du dépôt puis l'extraire.

## 3. Installation

Ouvrir **PowerShell** dans le dossier du projet :

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si l'activation PowerShell est bloquée (politique d'exécution), utiliser :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Puis relancer l'activation.

Alternative (Invite de commandes CMD) :

```bat
py -3.11 -m venv venv
venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Lancement

```powershell
.\venv\Scripts\Activate.ps1
python main.py
```

Au premier lancement, l'application crée automatiquement :
- `data\tresoperso.db`
- `backups\`
- `exports\`

## 5. Mise à jour

```powershell
git pull
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## 6. Sauvegarde / restauration

- Sauvegarde : **Paramètres** → « Créer une sauvegarde maintenant »
- Restauration : **Paramètres** → « Restaurer une sauvegarde... »
- Conserver les fichiers `.db` sur un support sûr (disque externe, cloud, etc.)

## 7. Packaging (optionnel, exécutable Windows)

```powershell
.\venv\Scripts\Activate.ps1
pip install pyinstaller
pyinstaller --noconfirm --windowed --name TresPerso `
  --add-data "database\schema.sql;database" `
  --add-data "assets;assets" `
  main.py
```

Le résultat sera dans `dist\TresPerso\`.

> Sur Windows, le séparateur `--add-data` utilise `;` (source;destination).

## 8. Dépannage

- **`python` non reconnu** : réinstaller Python en cochant "Add Python to PATH" ou utiliser `py`.
- **Tkinter manquant** : réinstaller Python avec les composants Tcl/Tk (installation par défaut).
- **Erreur PDF** : vérifier que `reportlab` est installé dans le venv.
- **SmartScreen bloque l'exe** (packaging) : signer le binaire ou distribuer via un installateur signé.
