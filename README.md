# AIFlow – Production AI Platform

Plateforme IA de traitement des demandes clients : RAG avec citations, classification
de tickets (catégorie, sentiment, priorité), génération de réponses avec validation humaine,
évaluation automatique et observabilité.

## Démarrer

    cp .env.example .env
    make up        # API sur http://localhost:8000/docs
    make test

## Stack

FastAPI · PostgreSQL · Qdrant · Redis · Next.js · Docker · GitHub Actions

## Plan (6 semaines)

- [ ] 1 Backend : Docker, FastAPI (fait) ; auth, CRUD documents/tickets (à faire)
- [ ] 2 IA : ingestion, embeddings + Qdrant, RAG, classification
- [ ] 3 Frontend : dashboard, chat, tickets, stats
- [ ] 4 MLOps : évaluation RAG, MLflow, Langfuse
- [ ] 5 CI/CD : build Docker, staging/prod, secrets
- [ ] 6 Finalisation : charge, documentation, démo vidéo

## Métriques

Toutes les métriques (Recall@5, MRR, F1, P95, coût par requête) seront mesurées, jamais inventées.
