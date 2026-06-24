"""
Zentrale Konfiguration — alle Werte werden aus der .env-Datei
oder Umgebungsvariablen geladen. Einmal instanziieren, überall importieren.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Pflichtfeld — muss in .env oder als Umgebungsvariable gesetzt sein
    anthropic_api_key: str = Field(..., description="API-Schluessel fuer Anthropic")

    # Pfade
    chroma_path: str = Field(default="./chroma_db", description="Speicherort der ChromaDB")
    docs_path: str = Field(default="./data/docs", description="Verzeichnis mit den Markdown-Dateien")

    # Chunking-Parameter
    chunk_size: int = Field(default=512, description="Maximale Chunk-Groesse in Tokens")
    chunk_overlap: int = Field(default=50, description="Ueberlappung zwischen Chunks in Tokens")

    # Modelle
    embedding_model: str = Field(
        default="BAAI/bge-small-en-v1.5",
        description="Lokales HuggingFace Embedding-Modell"
    )
    llm_model: str = Field(
        default="claude-sonnet-4-6",
        description="Claude-Modell fuer die Antwortgenerierung"
    )

    # ChromaDB
    collection_name: str = Field(
        default="anthropic_docs",
        description="Name der ChromaDB-Collection"
    )
    # Wenn True: verbindet per HTTP zum laufenden Chroma-Container (Docker-Betrieb).
    # Wenn False: nutzt PersistentClient mit lokalem Dateisystem (Entwicklung ohne Docker).
    use_http_chroma: bool = Field(
        default=False,
        description="Wenn True: ChromaDB über HTTP (Docker), sonst lokal (PersistentClient)"
    )

    # Generierungsparameter
    max_tokens: int = Field(default=1024, description="Maximale Ausgabe-Token pro Anfrage")

    # Server-Konfiguration
    api_host: str = Field(default="0.0.0.0", description="Host fuer den FastAPI-Server")
    api_port: int = Field(default=8000, description="Port fuer den FastAPI-Server")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        # Unbekannte Env-Variablen still ignorieren statt Fehler zu werfen
        "extra": "ignore",
    }


# Singleton — wird beim ersten Import einmalig aus .env geladen
settings = Settings()
