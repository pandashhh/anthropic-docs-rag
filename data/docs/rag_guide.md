# Retrieval Augmented Generation (RAG) — Complete Guide

RAG is an architectural pattern that combines information retrieval with language model generation. Instead of relying solely on a model's parametric knowledge (what it learned during training), RAG retrieves relevant documents at query time and provides them as context, enabling factually grounded responses.

---

## Why RAG?

Language models have inherent limitations that RAG addresses:

**Knowledge cutoff.** Models are trained on data up to a certain date. RAG allows you to query current information without retraining.

**Proprietary knowledge.** Internal documents, codebases, and domain-specific knowledge are not in any model's training data. RAG makes this knowledge queryable.

**Hallucination reduction.** When Claude has relevant source text in its context, it grounds its answer in that text rather than generating plausible-sounding but incorrect facts. You can ask Claude to cite specific passages.

**Cost efficiency.** Putting all documents in every prompt would cost thousands of tokens. RAG retrieves only the 3–10 most relevant passages, keeping context short and costs low.

**Auditability.** With RAG, you can show users exactly which documents supported an answer — this is impossible with parametric knowledge.

---

## Architecture Overview

### Ingestion Pipeline (run once, update as documents change)

```
1. Load documents
   │
   ▼
2. Split into chunks
   │
   ▼
3. Generate embeddings for each chunk
   │
   ▼
4. Store (chunk text + embedding + metadata) in vector database
```

### Query Pipeline (runs on every user question)

```
1. Receive user question
   │
   ▼
2. Generate embedding for the question (same model as ingestion)
   │
   ▼
3. Vector similarity search → retrieve top-k chunks
   │
   ▼
4. Assemble prompt: [system] + [retrieved chunks] + [question]
   │
   ▼
5. Claude generates answer grounded in the retrieved context
```

---

## Chunking Strategies

Chunking splits documents into segments small enough to be semantically coherent but large enough to contain useful information. This is one of the most impactful factors in RAG quality.

### Strategy 1: Fixed-Size Chunking

Split documents every N tokens with an overlap to prevent information loss at boundaries.

```python
from llama_index.core.node_parser import TokenTextSplitter

splitter = TokenTextSplitter(
    chunk_size=512,    # tokens per chunk
    chunk_overlap=50   # tokens shared between adjacent chunks
)
nodes = splitter.get_nodes_from_documents(documents)
```

**Pros:** Simple, predictable chunk sizes, easy to reason about
**Cons:** Cuts mid-sentence or mid-paragraph; chunks may lack context
**Best for:** Structured documents (code, JSON, CSV) where sentence boundaries matter less

### Strategy 2: Sentence Window Splitting

Split on sentence boundaries and include surrounding sentences for context:

```python
from llama_index.core.node_parser import SentenceWindowNodeParser

splitter = SentenceWindowNodeParser.from_defaults(
    window_size=3,            # include 3 sentences before and after
    window_metadata_key="window",
    original_text_metadata_key="original_text"
)
nodes = splitter.get_nodes_from_documents(documents)
```

**Pros:** Respects natural language boundaries; retrieves small units but provides context
**Cons:** Slightly more complex; window size needs tuning
**Best for:** Prose, articles, documentation

### Strategy 3: Recursive Character Splitting

Split on a priority list of separators (paragraph → sentence → word → character):

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ". ", " ", ""],
    chunk_size=512,
    chunk_overlap=50,
    length_function=len
)
chunks = splitter.split_text(text)
```

**Pros:** Tries to keep semantically related content together
**Cons:** Requires the LangChain library; slightly less predictable sizes
**Best for:** General-purpose use when you want "smart" splitting without full semantic analysis

### Strategy 4: Semantic Chunking

Groups sentences that are semantically related based on embedding similarity:

```python
from llama_index.core.node_parser import SemanticSplitterNodeParser
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
splitter = SemanticSplitterNodeParser(
    buffer_size=1,
    breakpoint_percentile_threshold=95,
    embed_model=embed_model
)
nodes = splitter.get_nodes_from_documents(documents)
```

**Pros:** Best quality — chunks align with natural topic boundaries
**Cons:** Expensive (requires embedding every sentence during ingestion); variable chunk sizes
**Best for:** High-quality RAG where retrieval precision is critical

### Choosing Chunk Size

| Chunk size | Use case |
|---|---|
| 128–256 tokens | Precise retrieval (e.g. fact lookup in legal docs) |
| 512 tokens | General purpose — good balance |
| 1024+ tokens | When context matters more than precision |

Always include 10–20% overlap between chunks to avoid splitting key information across boundaries.

---

## Embeddings

Embeddings are dense vector representations of text. Semantically similar texts produce vectors that are close together in the embedding space — this closeness is what vector similarity search exploits.

### Local Embedding Models (No API Cost)

```python
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# Options by quality/speed tradeoff:
# - BAAI/bge-large-en-v1.5    (best quality, ~335M params, ~1.3GB)
# - BAAI/bge-base-en-v1.5     (good quality, ~110M params, ~440MB)
# - BAAI/bge-small-en-v1.5    (fast, smaller, still good quality) ← recommended start
# - all-MiniLM-L6-v2           (very fast, smaller vectors, lower quality)

embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")

# Embed a single text
vector = embed_model.get_text_embedding("What is prompt caching?")
print(f"Vector dimensions: {len(vector)}")  # 384 for bge-small

# Embed multiple texts efficiently
vectors = embed_model.get_text_embedding_batch([
    "Prompt caching reduces API costs",
    "Claude supports tool use for function calling"
])
```

### API-Based Embeddings

```python
# Voyage AI (Anthropic's recommended embedding partner)
from llama_index.embeddings.voyageai import VoyageEmbedding

embed_model = VoyageEmbedding(
    model_name="voyage-3",         # 1024-dimensional, strong general purpose
    voyage_api_key="pa-..."
)

# OpenAI embeddings
from llama_index.embeddings.openai import OpenAIEmbedding

embed_model = OpenAIEmbedding(model="text-embedding-3-small")
```

**Critical rule:** The embedding model used at query time **must be identical** to the one used during ingestion. Mixing models produces incorrect similarity scores.

---

## Vector Databases

Vector databases store embeddings and perform efficient approximate nearest neighbor (ANN) search across millions or billions of vectors.

### ChromaDB — Local Development

```python
import chromadb
from llama_index.vector_stores.chroma import ChromaVectorStore

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection(
    name="my_docs",
    metadata={"hnsw:space": "cosine"}  # Use cosine similarity
)

vector_store = ChromaVectorStore(chroma_collection=collection)
```

**Pros:** Zero infrastructure, runs locally, simple API, free
**Cons:** Single-node, not suitable for >1M documents in production
**Best for:** Development, prototyping, small-to-medium production use

### Qdrant — Production Self-Hosted or Cloud

```python
from llama_index.vector_stores.qdrant import QdrantVectorStore
import qdrant_client

client = qdrant_client.QdrantClient(url="http://localhost:6333")
vector_store = QdrantVectorStore(
    client=client,
    collection_name="my_docs"
)
```

**Pros:** High performance, supports filtering, payload storage, quantization
**Cons:** Requires running a server (Docker), more operational overhead
**Best for:** Production workloads requiring speed and filtering

### Pinecone — Fully Managed Cloud

```python
from llama_index.vector_stores.pinecone import PineconeVectorStore
from pinecone import Pinecone

pc = Pinecone(api_key="...")
index = pc.Index("my-index")
vector_store = PineconeVectorStore(pinecone_index=index)
```

**Pros:** Fully managed (no ops), scales automatically, serverless tier available
**Cons:** Costs can be significant at scale, data leaves your infrastructure
**Best for:** Teams that want zero ops and can afford managed pricing

---

## LlamaIndex Pipeline

LlamaIndex provides a high-level abstraction for building RAG pipelines:

### Ingestion

```python
from pathlib import Path
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb

# 1. Load documents
documents = SimpleDirectoryReader(
    input_dir="./data/docs",
    recursive=True,
    required_exts=[".md", ".txt", ".pdf"]
).load_data()

# 2. Split into chunks
nodes = SentenceSplitter(chunk_size=512, chunk_overlap=50).get_nodes_from_documents(documents)

# 3. Set up vector store
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection("anthropic_docs")
vector_store = ChromaVectorStore(chroma_collection=collection)
storage_context = StorageContext.from_defaults(vector_store=vector_store)

# 4. Build index (computes embeddings and stores everything)
embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
index = VectorStoreIndex(
    nodes=nodes,
    storage_context=storage_context,
    embed_model=embed_model
)
```

### Querying

```python
import anthropic

# Load existing index (no re-embedding needed)
index = VectorStoreIndex.from_vector_store(
    vector_store=vector_store,
    embed_model=embed_model
)

retriever = index.as_retriever(similarity_top_k=5)

def answer_question(question: str) -> dict:
    # Retrieve relevant chunks
    nodes = retriever.retrieve(question)
    context = "\n\n---\n\n".join(node.get_content() for node in nodes)
    sources = list({node.metadata.get("file_name", "unknown") for node in nodes})

    # Generate answer with Claude
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system="Answer questions based only on the provided context. If the answer is not in the context, say so.",
        messages=[{
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {question}"
        }]
    )

    return {"answer": response.content[0].text, "sources": sources}
```

---

## Evaluation

Measure RAG quality across three dimensions:

### Retrieval Quality

**Precision@k:** Of the k retrieved chunks, what fraction are actually relevant?
**Recall@k:** Of all relevant chunks, what fraction were retrieved?

```python
# Simple evaluation: for each test question, check if the correct document was retrieved
def eval_retrieval(test_cases: list[dict], retriever, k: int = 5) -> float:
    hits = 0
    for case in test_cases:
        nodes = retriever.retrieve(case["question"])
        retrieved_files = {n.metadata.get("file_name") for n in nodes}
        if case["expected_source"] in retrieved_files:
            hits += 1
    return hits / len(test_cases)
```

### Generation Quality

**Faithfulness:** Does the answer only contain information from the retrieved context?
**Answer relevance:** Does the answer actually address the question asked?

Use a judge model (Claude itself) for automated evaluation:

```python
def evaluate_faithfulness(question: str, context: str, answer: str) -> dict:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        messages=[{
            "role": "user",
            "content": f"""Does this answer contain ONLY information present in the context?
            
Context: {context}
Answer: {answer}

Reply with JSON: {{"faithful": true/false, "reason": "..."}}"""
        }]
    )
    import json
    return json.loads(response.content[0].text)
```

### Common Quality Issues and Fixes

| Issue | Symptom | Fix |
|---|---|---|
| Wrong chunks retrieved | Answer is off-topic | Smaller chunks; better embedding model |
| Missing information | Answer says "not in context" when it should be | Increase `top_k`; add overlap |
| Redundant context | Answer is repetitive | Use MMR retrieval; deduplicate |
| Answer ignores context | Hallucination despite retrieval | Stronger system prompt; reduce temperature |
| Slow retrieval | High latency | Add HNSW index; use quantization in Qdrant |
