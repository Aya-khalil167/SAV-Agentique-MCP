# SAV agentique : orchestrateur, agents, MCP et RAG multimodal

Activité pratique n°5 — un service après-vente piloté par des agents LangGraph, avec un serveur MCP et un RAG multimodal.

## Architecture

```
Question (+ photo) → Orchestrateur (LangGraph)
                       ├─ image    : description de la photo (qwen2.5vl)
                       ├─ route    : quels agents appeler ? (LLM en JSON + règles : numéro SN-xxxx, mot « garantie »)
                       ├─ dépanneur : LLM + ToolNode → outil MCP `rag_multimodal`
                       ├─ garantie  : LLM + ToolNode → outil `verifier_garantie`
                       └─ synthèse  : réponse finale à partir des résultats des agents
```

| Brique | Fichier | Rôle |
|---|---|---|
| RAG multimodal | `sav/ingest_chroma.py`, `sav/rag.py` | PDF → texte, tableaux, images ; embeddings bge-m3 (texte) et CLIP (images) ; légendes par modèle de vision ; ChromaDB |
| Serveur MCP | `sav/mcp_server.py` | expose `rag_multimodal` en Streamable HTTP (`http://127.0.0.1:8000/mcp`) |
| Agent dépanneur | `sav/agent_depanneur.py` | agent LangGraph qui utilise les outils du serveur MCP |
| Agent garantie | `sav/agent_garantie.py`, `sav/garantie.py` | vérifie la garantie d'un numéro de série (données fictives dans `sav/data/garanties.json`) |
| Orchestrateur | `sav/orchestrateur.py` | graphe LangGraph : image → route → agents → synthèse |
| Interface | `app.py` | Streamlit : indexation de PDF, photo, chat, détail des agents |

Modèles locaux (Ollama) : `qwen2.5:7b` (agents) et `qwen2.5vl:3b` (vision).

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen2.5:7b
ollama pull qwen2.5vl:3b
```

## Utilisation

1. Indexer une documentation : `python -m sav.ingest_chroma docs/attention_is_all_you_need.pdf`
2. Tester le RAG : `python -m sav.rag "Combien de têtes d'attention utilise le Transformer ?"`
3. Lancer le serveur MCP (terminal 1) : `python -m sav.mcp_server`
4. Tester l'orchestrateur (terminal 2) : `python -m sav.orchestrateur "Mon distributeur SN-1001 affiche une erreur, est-il sous garantie ?"`
5. Interface (terminal 2) : `streamlit run app.py`

## Remarques

- Les données de garantie sont fictives (`SN-1001` à `SN-3001`).
- Le document d'exemple est l'article « Attention Is All You Need » : il sert à valider le RAG multimodal (texte, tableaux, schémas).
