#!/bin/bash
# Lancé par l'action « Entretien du site ». Si quelqu'un a poussé entre-temps (tâche quotidienne),
# on repart de la dernière version et on refait tout, pour ne jamais écraser de nouveaux articles.
set -e
LIENS="$1"
git config user.name "site"
git config user.email "site@users.noreply.github.com"
for essai in 1 2 3 4 5; do
  git fetch -q origin main
  git reset -q --hard origin/main
  python tools/population.py || echo "population non mise à jour"
  python tools/dette.py || echo "dette non mise à jour"
  python tools/photos.py
  if [ "$LIENS" = "oui" ]; then python tools/sources.py; fi
  python build_pages.py
  git add -A posts.json img og a en data sitemap.xml robots.txt
  if git diff --cached --quiet; then echo "rien à enregistrer"; exit 0; fi
  git commit -qm "Entretien automatique"
  if git push -q origin HEAD:main; then echo "enregistré"; exit 0; fi
  echo "dépôt modifié entre-temps, on recommence"; sleep 20
done
exit 1
