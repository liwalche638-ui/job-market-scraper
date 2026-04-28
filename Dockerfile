FROM python:3.12-slim

WORKDIR /app

# Dépendances système
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir pytest

# Code source
COPY . .

# Dossier de sortie des données
RUN mkdir -p /app/data/raw

# Point d'entrée par défaut
CMD ["python", "-m", "app.main"]