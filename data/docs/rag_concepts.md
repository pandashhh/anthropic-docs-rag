# RAG — Retrieval Augmented Generation

## Was ist RAG?

RAG kombiniert **Informationssuche** (Retrieval) mit **Textgenerierung** (Generation). Statt einem LLM alle Informationen in den Prompt zu packen, sucht man zuerst die relevantesten Dokument-Abschnitte und gibt nur diese als Kontext mit.

**Problem ohne RAG:**
- LLMs haben ein Wissens-Cutoff-Datum
- Proprietäres/internes Wissen ist unbekannt
- Langer Kontext = hohe Kosten und langsamere Antworten

**Lösung mit RAG:**
```
Dokumente → Embeddings → Vektordatenbank
Frage → Embedding → Ähnlichkeitssuche → Relevante Chunks → LLM → Antwort
```

---

## Architektur-Übersicht

### Phase 1: Ingestion (einmalig)
```
1. Dokumente laden (.pdf, .md, .txt, ...)
2. In Chunks aufteilen
3. Chunks in Vektoren (Embeddings) umwandeln
4. Vektoren in Vektordatenbank speichern
```

### Phase 2: Query (bei jeder Anfrage)
```
1. Nutzerfrage entgegennehmen
2. Frage in Vektor umwandeln (selbes Embedding-Modell!)
3. Ähnlichste Vektoren in DB finden (Cosine Similarity)
4. Zugehörige Texte als Kontext an LLM übergeben
5. LLM generiert Antwort auf Basis des Kontexts
```

---

## Chunking-Strategien

### 1. Fixed-Size Chunking
```python
# Einfachste Methode — teilt nach Zeichen-/Token-Anzahl
chunk_size = 512     # Tokens pro Chunk
chunk_overlap = 50   # Überlappung verhindert Informationsverlust an Grenzen
```
**Pro:** Einfach, vorhersagbar
**Con:** Schneidet oft mitten in Sätzen

### 2. Sentence Splitting (empfohlen)
```python
from llama_index.core.node_parser import SentenceSplitter

splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
nodes = splitter.get_nodes_from_documents(documents)
```
**Pro:** Respektiert Satzgrenzen, bessere Semantik
**Con:** Chunks haben variable Größe

### 3. Semantic Chunking
Chunks werden nach semantischer Ähnlichkeit gebildet — Sätze die inhaltlich zusammengehören, bleiben zusammen.
**Pro:** Beste Qualität
**Con:** Teurer (braucht Embeddings für jede Grenzentscheidung)

### 4. Hierarchisches Chunking
Kleine Chunks für präzises Retrieval, große Chunks für Kontext:
- Retrieve: kleiner Chunk (128 Tokens)
- An LLM: übergeordneter Eltern-Chunk (512 Tokens)

---

## Embeddings

Embeddings sind **numerische Darstellungen von Text** als Vektor (Liste von Zahlen). Semantisch ähnliche Texte haben ähnliche Vektoren (kleiner Abstand im Vektorraum).

### Lokale Embedding-Modelle (kostenlos)

```python
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# Empfohlene Modelle (absteigend nach Qualität/Geschwindigkeit):
# - BAAI/bge-large-en-v1.5    (Beste Qualität, größer)
# - BAAI/bge-small-en-v1.5    (Gut, schnell, klein)  ← Standard hier
# - sentence-transformers/all-MiniLM-L6-v2  (Sehr schnell, kleiner)

embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
embedding = embed_model.get_text_embedding("Was ist Prompt Caching?")
# → Liste mit 384 Floats
```

### API-basierte Embeddings

```python
# Voyage AI (von Anthropic empfohlen)
from llama_index.embeddings.voyageai import VoyageEmbedding

embed_model = VoyageEmbedding(
    model_name="voyage-3",
    voyage_api_key="..."
)
```

**Wichtig:** Immer dasselbe Embedding-Modell für Ingestion UND Query verwenden!

---

## Vektordatenbanken

### ChromaDB (lokal, ideal für Entwicklung)
```python
import chromadb

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("meine_docs")

# Dokumente hinzufügen
collection.add(
    documents=["Chunk-Text 1", "Chunk-Text 2"],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
    ids=["id1", "id2"]
)

# Ähnlichkeitssuche
results = collection.query(
    query_embeddings=[[0.15, 0.25, ...]],
    n_results=5
)
```

### Andere Optionen

| Datenbank | Typ | Einsatz |
|-----------|-----|---------|
| ChromaDB | Lokal/Self-hosted | Entwicklung, kleine Projekte |
| Pinecone | Cloud (managed) | Produktion, Skalierung |
| Weaviate | Self-hosted/Cloud | Enterprise, hybride Suche |
| Qdrant | Self-hosted/Cloud | Performance-kritische Anwendungen |
| pgvector | PostgreSQL Extension | Wenn bereits PostgreSQL im Einsatz |

---

## Retrieval-Strategien

### Similarity Search (Standard)
Findet die k ähnlichsten Chunks per Cosine Similarity.

### MMR — Maximal Marginal Relevance
Balanciert Relevanz und Diversität — verhindert redundante Ergebnisse.

### Hybrid Search
Kombiniert Vektor-Suche mit Keyword-Suche (BM25) — besonders gut für technische Dokumente mit spezifischen Begriffen.

### Re-Ranking
Nach dem initialen Retrieval werden Ergebnisse mit einem Cross-Encoder neu bewertet:
```
1. Retrieval: Top-50 Chunks per Embedding-Suche
2. Re-Ranking: Cross-Encoder bewertet alle 50 neu
3. Ergebnis: Top-5 nach Re-Ranking → an LLM
```

---

## Qualitätsprobleme und Lösungen

| Problem | Ursache | Lösung |
|---------|---------|--------|
| Chunks zu klein | Fehlt Kontext | chunk_size erhöhen oder Parent-Chunk nutzen |
| Chunks zu groß | Irrelevantes mitgeliefert | chunk_size reduzieren |
| Falsche Chunks | Schwache Embeddings | Besseres Embedding-Modell wählen |
| Doppelte Inhalte | Keine Deduplizierung | Checksummen bei Ingestion prüfen |
| LLM ignoriert Kontext | Kontext zu lang | Weniger Chunks (top_k reduzieren) |

---

## RAG vs. Fine-Tuning

| Kriterium | RAG | Fine-Tuning |
|-----------|-----|-------------|
| Aktualität | Echtzeit-Updates möglich | Snapshot zum Trainings-Zeitpunkt |
| Kosten | Niedrig (nur Embedding + Query) | Hoch (GPU-Training) |
| Transparenz | Quellen nachvollziehbar | Black Box |
| Faktizität | Hoch (Kontext-gebunden) | Kann halluzinieren |
| Wann nutzen | Wissensbasis, Dokumente | Stil, Format, Verhalten ändern |
