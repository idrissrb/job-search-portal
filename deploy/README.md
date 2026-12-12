# Déploiement sur le serveur maison (`homelab`, nommé `tandhim` jusqu'au 2026-12-12)

Le portail (API FastAPI + site React compilé) et le scheduler tournent dans Docker, dans un projet Compose à part,
**`jobsearch`**. Le site est servi par un conteneur Tailscale « sidecar » qui apparaît dans le tailnet comme une
machine nommée `jobsearch` :

> **https://jobsearch.tail09ac93.ts.net** — **public** depuis le 2026-11-30 (Tailscale Funnel : ouvert à tout
> Internet, sans exposer l'adresse IP de la maison ni ouvrir de port sur la box)

```
projet compose « jobsearch »
 ├─ ts         tailscale/tailscale : nœud « jobsearch », HTTPS → portal (127.0.0.1:8000)
 ├─ portal     uvicorn src.app.api:app      (réseau partagé avec ts : joignable seulement via Tailscale)
 └─ scheduler  python -m src.scheduler --quick-runs --run-now
               run complet 03:00, runs rapides 09:00 / 15:00 / 21:00 (heure de Tunis)
 ~/jobsearch/data    base SQLite, CSV bruts, logs (hors image, conservés entre les mises à jour)
 ~/jobsearch/models  classifier.joblib (envoyé par Idriss, jamais dans git)
```

## Cohabitation avec les autres projets du serveur

Le serveur fait aussi tourner **tandhim**, **messenger** (Matrix) et **camera**. Règles suivies :

- **Aucun port publié** sur le serveur : 443, 8443, 8445, 8448 (déjà utilisés par `tailscale serve` du serveur)
  restent intacts. Le portail passe par l'identité Tailscale du sidecar, pas par celle de `homelab`.
- **Le `tailscale serve` du serveur n'est jamais modifié.**
- **Limites** : mémoire (ts 96 Mo, portal 350 Mo, scheduler 700 Mo), CPU 0,5 maximum, `cpu_shares: 256` (priorité basse,
  comme la caméra), logs Docker plafonnés.
- **Commandes** : toujours depuis `~/jobsearch`, avec `-f deploy/compose.yaml` ; elles ne touchent que le projet
  `jobsearch`. Jamais de `docker system prune`, ni de commande Compose dans un autre dossier.

## Installation (une seule fois)

1. **Clé de déploiement GitHub** (lecture seule) : `~/.ssh/github_jobsearch`, alias `github-jobsearch` dans
   `~/.ssh/config` (le bloc `github.com` de Tandhim n'est pas modifié). Idriss l'ajoute au repo (handoff F19).
2. **Code** :
   ```bash
   git clone git@github-jobsearch:idrissrb/job-search-portal.git ~/jobsearch
   ```
3. **Données de départ** (depuis le PC de Fares, pour ne pas attendre ~2 h de scraping) : copier `data/jobs.db`,
   `data/raw/*.csv` et `models/classifier.joblib` dans `~/jobsearch/data/` et `~/jobsearch/models/`.
4. **Clé Tailscale** : console d'administration Tailscale → *Settings → Keys → Generate auth key* (ni réutilisable,
   ni éphémère). Puis :
   ```bash
   cp deploy/.env.example deploy/.env && nano deploy/.env    # TS_AUTHKEY=tskey-auth-…
   chmod 600 deploy/.env
   ```
   Après le premier démarrage, dans la console : machine `jobsearch` → **Disable key expiry** (sinon il faudrait
   la ré-authentifier tous les ~6 mois).
5. **Démarrer** :
   ```bash
   cd ~/jobsearch && docker compose -f deploy/compose.yaml up -d --build
   ```

## Utilisation

```bash
cd ~/jobsearch
docker compose -f deploy/compose.yaml ps                 # état
docker compose -f deploy/compose.yaml logs -f portal     # journaux (aussi : scheduler, ts)
tail -f data/logs/pipeline.log data/logs/scheduler.log   # runs du pipeline
docker stats --no-stream                                 # mémoire / CPU de tous les conteneurs
```

**Mises à jour, sauvegardes : automatiques** (`deploy/cron.sh`, lancé par cron toutes les 15 min, heure de Tunis) :
- un commit sur `main` est repéré tout de suite mais **appliqué la nuit, entre 5 h et 7 h** (après le run complet de
  3 h, jamais pendant un run) : construire l'image est lourd pour ce petit serveur et a ralenti Tandhim une fois ;
- si la construction échoue, la version en ligne reste ; si le portail n'est pas en bonne santé après la mise à jour,
  retour automatique à l'image précédente (ce commit n'est plus retenté, il faut pousser une correction) ;
- **sauvegarde** de la base chaque nuit vers 2 h (`data/backups/jobs-AAAAMMJJ.db.gz`, les 7 dernières gardées) ;
- journal : `data/logs/cron.log`. Appliquer une mise à jour tout de suite : `sh deploy/cron.sh --update-now`.

Installation de la ligne cron (une fois, sans toucher aux autres lignes, ex. le watchdog de la caméra) :
```bash
( crontab -l 2>/dev/null | grep -v jobsearch/deploy/cron.sh; echo "*/15 * * * * /bin/sh /home/fares/jobsearch/deploy/cron.sh >/dev/null 2>&1" ) | crontab -
```
Restaurer une sauvegarde : `docker compose -f deploy/compose.yaml stop scheduler portal`, puis
`gunzip -c data/backups/jobs-AAAAMMJJ.db.gz > data/jobs.db`, puis `docker compose -f deploy/compose.yaml up -d`.

**Nouveau modèle d'Idriss** : Fares le met dans `models\classifier.joblib` sur son PC, **c'est tout**. Une tâche
planifiée Windows (`deploy/sync-model.ps1`, à l'ouverture de session et toutes les 30 min) compare son empreinte
SHA-256 avec celle du serveur ; si elle diffère, elle l'envoie, et `deploy/install-model.sh` sur le serveur
**vérifie l'empreinte, teste le modèle dans l'image** (chargement + une prédiction), l'installe (l'ancien est gardé en
`classifier.joblib.prev`) et lance un run rapide qui reclasse toutes les offres. Un fichier cassé est refusé et le
modèle actuel reste en place. Journaux : `%LOCALAPPDATA%\jobsearch\sync-model.log` (PC) et
`data/logs/model-install.log` (serveur). Installer la tâche une fois :
`powershell -ExecutionPolicy Bypass -File deploy
egister-sync-model.ps1`.
Revenir au modèle précédent : `cp models/classifier.joblib.prev models/classifier.joblib` sur le serveur.

**Arrêter / relancer** (seulement ce projet) :
```bash
docker compose -f deploy/compose.yaml stop
docker compose -f deploy/compose.yaml up -d
```

## Accès public (Funnel)

Décision de Fares (2026-11-30) : le portail est **public**. Seule la machine `jobsearch` est publique ; tandhim,
messenger et camera restent « tailnet only » (leur `tailscale serve` n'est pas touché). Pour le remettre en privé :
`AllowFunnel` à `false` dans `deploy/serve.json` (via git), puis l'étape 2 ci-dessous.

Mise en place :

1. Console Tailscale → *Access controls* : autoriser Funnel pour la machine `jobsearch`
   (`"nodeAttrs": [{"target": ["autogroup:member"], "attr": ["funnel"]}]` ou plus restreint).
2. Activer : dans `deploy/serve.json`, `"AllowFunnel": { "${TS_CERT_DOMAIN}:443": true }`, puis
   `docker compose -f deploy/compose.yaml up -d --force-recreate ts portal` (le portail partage le réseau de `ts`).
3. Vérifier depuis l'extérieur (ex. téléphone en 4G sans Tailscale) que `https://jobsearch.tail09ac93.ts.net` s'ouvre.
