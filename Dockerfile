# Basis-Image: schlankes Python 3.11 ohne unnötige System-Pakete
FROM python:3.11-slim

# Arbeitsverzeichnis im Container festlegen
WORKDIR /app

# Zuerst nur requirements.txt kopieren — so wird der pip-install-Layer
# gecacht und muss nur neu gebaut werden, wenn sich Dependencies ändern
COPY requirements.txt .

# PyTorch vorab in der CPU-only Variante installieren.
# Ohne diesen Schritt würde pip die Standard-Version aus PyPI laden, die CUDA-Treiber
# und triton mitbringt — das kostet ~4 GB und ist in einem Server-Container nutzlos.
# pip behält diese Version bei und überspringt torch beim späteren "pip install -r requirements.txt",
# weil die Anforderung bereits erfüllt ist (gleiche oder höhere Version).
RUN pip install --no-cache-dir \
    torch==2.7.0+cpu \
    --index-url https://download.pytorch.org/whl/cpu

# Restliche Abhängigkeiten installieren — torch wird dabei übersprungen (s. o.)
RUN pip install --no-cache-dir -r requirements.txt

# Restlichen Projektcode kopieren (nach pip install, damit Codeänderungen
# nicht den teuren Dependency-Layer ungültig machen)
COPY . .

# Port freigeben, auf dem uvicorn lauscht
EXPOSE 8000

# Startbefehl: FastAPI-App über uvicorn starten, von überall erreichbar
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
