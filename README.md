# AIFlow – Production AI Platform

Plateforme IA de traitement des demandes clients : un utilisateur importe ses documents
(PDF, DOCX, CSV, TXT), l'IA répond aux questions **avec citations des sources**, classe les
tickets (catégorie, sentiment, priorité), prépare des réponses **validées par un humain**
et transmet à une personne les cas qu'elle ne maîtrise pas.

![Page Qualité IA : résultats mesurés du classifieur, de la recherche documentaire et du LLM](docs/screenshots/quality.png)

| Boîte de tickets | Vue d'ensemble |
|---|---|
| ![Boîte de tickets avec l'analyse de l'IA](docs/screenshots/tickets.png) | ![Tableau de bord](docs/screenshots/home.png) |

```
Navigateur ─► Next.js ─► FastAPI ─┬─► PostgreSQL   (utilisateurs, tickets, journal des requêtes)
                                  ├─► Qdrant       (vecteurs des passages, filtrés par propriétaire)
                                  ├─► Embeddings   (Sentence Transformers, local)
                                  ├─► Classifieur  (scikit-learn sur embeddings)
                                  ├─► LLM          (optionnel : API compatible OpenAI)
                                  └─► /metrics ─► Prometheus ─► Grafana
```

## Démarrer

    cp .env.example .env          # puis changer les secrets
    docker compose up -d --build  # app :3000 · API + Swagger :8000/docs
    docker compose --profile monitoring up -d   # Prometheus :9090 · Grafana :3001
    docker compose --profile mlops up -d mlflow # suivi des expériences :5000 (MLFLOW_TRACKING_URI=http://mlflow:5000)
    docker compose -f docker-compose.yml -f docker-compose.fast.yml up -d --build frontend   # interface rapide (version compilée)
    make test                     # tests, ruff, mypy : make lint

Premier lancement : le build télécharge torch (CPU) et le modèle d'embeddings, compter quelques minutes.
Sans besoin de modèle local : `ML=0` et `EMBEDDER=hash` dans `.env`.

**Compte de démonstration** : définir `DEMO_EMAIL` et `DEMO_PASSWORD` dans `.env` (dev uniquement, ignoré en production). Au démarrage, le compte est créé avec 5 documents et 5 tickets triés. La page **Qualité IA** (`/quality`) affiche les résultats mesurés lus dans `backend/artifacts/`.

## Fonctionnement

| Brique | Détail |
|---|---|
| Ingestion | PDF (pypdf), DOCX (python-docx), CSV (une ligne = un enregistrement), TXT ; découpage en passages de 160 mots avec recouvrement |
| Recherche | Embeddings multilingues `paraphrase-multilingual-MiniLM-L12-v2` → Qdrant (cosinus) → re-classement léger (70 % vecteur, 30 % recouvrement de mots) |
| Réponse | Mode `extractive` (sans LLM : phrases sourcées) ou `openai` (API compatible OpenAI, citations `[n]` imposées, coût mesuré) |
| Abstention | Sous le seuil de pertinence (`min_score`), l'IA répond qu'elle ne sait pas |
| Tickets | Classification à la création ; brouillon par RAG ; **jamais envoyé sans validation humaine** |
| Escalade | Vers un humain si : pas de réponse sourcée, confiance < 35 %, ticket urgent et négatif, ou réclamation |
| Sécurité | JWT, mots de passe bcrypt, chaque requête filtrée par propriétaire (documents, vecteurs, tickets, stats) |
| Observabilité | `/metrics` : latence HTTP par route, questions RAG, escalades, coût LLM ; journal des requêtes en base |

## Résultats mesurés

Tous les chiffres viennent des scripts du dépôt et sont reproductibles. Fichiers JSON dans
`backend/artifacts/`.

**Classification des tickets** — entraînement sur 1 600 tickets *synthétiques* (gabarits),
évaluation sur 40 messages *écrits à la main*, distincts du jeu d'entraînement
(`python -m app.ai.classification.model`).

| Tête | TF-IDF (référence) | Embeddings Sentence Transformers |
|---|---|---|
| Catégorie (F1 macro) | 0,485 | **0,685** |
| Sentiment (F1 macro) | 0,498 | **0,747** |
| Priorité (F1 macro) | 0,474 | **0,861** |

**RAG** — 5 documents fictifs de boutique en ligne, 24 questions reformulées + 6 hors sujet
(`python -m app.ai.evaluation.rag_eval`).

| Mesure | Baseline lexical | Sentence Transformers |
|---|---|---|
| Recall@1 / @3 / @5 | 0,375 / 0,500 / 0,667 | **0,625 / 0,917 / 0,958** |
| MRR | 0,459 | **0,760** |
| Réponses aux questions pertinentes | 62,5 % | 91,7 % |
| Abstention sur questions hors sujet | 100 % | 83,3 % |
| Latence de recherche P95 | ≈ 4 ms | ≈ 45–60 ms (CPU) |

**Génération avec un vrai LLM** — `openai/gpt-4o-mini` via OpenRouter, mêmes 24 questions et 6 hors
sujet, réponses jugées par un second appel LLM (`python -m app.ai.evaluation.llm_eval`).

| Mesure | Résultat |
|---|---|
| Fidélité (affirmations soutenues par les extraits) | 100 % des réponses données |
| Exactitude (contient l'information attendue) | 79,2 % (sur 24 questions) |
| Réponses avec citation `[n]` | 95,5 % |
| Abstention hors sujet | 83,3 % |
| Latence de bout en bout P50 / P95 | 1,1 s / 1,8 s |
| Coût par réponse (réel, renvoyé par OpenRouter) | 0,00007 $ |

Analyse des 5 échecs : 2 questions sans réponse (recherche sous le seuil), 1 recherche qui a raté le
bon document (le LLM dit alors, à raison, ne pas savoir, mais la réponse est comptée comme donnée),
et 2 réponses correctes refusées par le juge car elles reformulent l'information attendue. Le juge
est un LLM (le même modèle) : ses verdicts sont une estimation.

**Charge** — `python scripts/loadtest.py` : 100 requêtes par endpoint, 10 en parallèle, API en mode
développement (1 worker, rechargement actif) sur un PC portable avec Docker limité à 4 Go. Ce sont des
valeurs plancher, pas celles d'un serveur de production.

| Endpoint | Débit | P50 | P95 | Erreurs |
|---|---|---|---|---|
| `GET /health` | 375 req/s | 23 ms | 43 ms | 0 |
| `GET /tickets` (PostgreSQL) | 144 req/s | 63 ms | 105 ms | 0 |
| `POST /rag/ask` (embeddings + Qdrant + LLM) | 11 req/s | 632 ms | 1,6 s | 0 |

Lors d'un premier test, le crédit OpenRouter était épuisé (HTTP 402) : 87 requêtes sur 100 échouaient en
erreur 500. L'API bascule désormais sur la réponse sans LLM quand le LLM est en panne
(compteur `aiflow_llm_errors_total`), avec un test qui garantit ce comportement.

## Sécurité

- Historique git vérifié : aucun secret, `.env` jamais commité. La CI lance Gitleaks (secrets) et Trivy (vulnérabilités) à chaque push.
- Dépendances : `pip-audit` (CI), `npm audit` (CI, 0 vulnérabilité) et versions figées (`package-lock.json`).
- Authentification JWT, mots de passe hachés avec bcrypt, blocage temporaire après 5 échecs de connexion (anti force brute).
- Isolation entre utilisateurs testée sur les documents, les tickets, les vecteurs et les statistiques.
- `ENVIRONMENT=prod` : l'API refuse de démarrer avec un `JWT_SECRET` faible ou un mot de passe PostgreSQL par défaut.
- Limites : pas de HTTPS ni de limitation de débit globale dans l'application (à placer devant, par exemple avec Caddy ou Nginx) ; la limite de connexions est en mémoire (1 instance).

## Limites connues (à lire avant de citer les chiffres)

- **Petits jeux d'évaluation** (40 messages, 30 questions) : les chiffres donnent un ordre de grandeur, pas une garantie.
- Le seuil `min_score` (0,20) a été réglé sur les mêmes questions que celles de l'évaluation : l'abstention et le taux de réponse sont donc **légèrement optimistes**.
- Les données d'entraînement du classifieur sont synthétiques. Avec de vrais tickets, il faudra réentraîner et réévaluer.
- Non mesuré à ce jour : disponibilité (pas de serveur en ligne). La fidélité et le coût LLM ne l'ont été que sur 24 questions ; la charge sur 100 requêtes par endpoint.
- L'indexation est synchrone (adaptée aux fichiers jusqu'à quelques Mo) ; une file Celery/Redis serait l'étape suivante.
- Pas encore branchés : Langfuse, MLflow, DVC, Terraform. Le déploiement (`.github/workflows/deploy.yml`) est écrit mais n'a jamais été exécuté faute de serveur et de secrets.
- La CI GitHub est verte (qualité, tests, évaluation IA, sécurité, images Docker publiées sur GHCR). L'évaluation en CI utilise le baseline lexical, pas le modèle Sentence Transformers ni le LLM.

## Structure

    backend/app/api        routes FastAPI (auth, documents, tickets, rag, stats, health)
    backend/app/ai         embeddings, rag, generation, classification, evaluation
    backend/app/ingestion  lecture des fichiers et découpage
    backend/app/services   indexation, triage des tickets
    backend/tests          tests (API, isolation entre utilisateurs, RAG, modèle, métriques)
    frontend/              Next.js : tableau de bord, assistant, tickets, documents
    infrastructure/        Prometheus, Grafana (Terraform à venir)
    .github/workflows      CI (qualité, tests, évaluation IA, sécurité, images) et déploiement
