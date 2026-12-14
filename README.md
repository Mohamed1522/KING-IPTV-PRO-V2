# IPTV Checker Pro — Android / Kivy

Projet préparé pour une compilation Android avec Buildozer.

## Contenu
- `main.py` : point d'entrée attendu par Buildozer (copie du fichier Kivy de référence).
- `CHECKER_IPTV_PRO_REPARE.py` : copie de référence conservée dans le projet.
- `buildozer.spec` : configuration Android.
- `requirements.txt` : dépendances Python.

## Compilation
Buildozer doit être exécuté dans un environnement Linux compatible (Ubuntu ou runner GitHub Actions), pas directement dans Pydroid 3.

Commandes sur Linux :
```bash
python3 -m pip install --user buildozer
buildozer android debug
```

L'APK de test sera produit dans `bin/` si la compilation aboutit.

## Permissions
L'application utilise Internet pour joindre les serveurs renseignés. Aucun accès aux contacts, SMS ou fichiers personnels n'est déclaré.

## Vérifications
Le fichier Python a passé une vérification syntaxique Python. Cela ne remplace pas un test sur appareil Android ni une compilation réelle.
