FROM python:3.12-slim
WORKDIR /app
ARG ML=0
ENV HF_HOME=/models

# Outils de build à jour (correctifs de sécurité de pip et setuptools)
RUN pip install --no-cache-dir -U pip setuptools

# 1) Couche lourde et stable (torch + modèles) : placée avant les dépendances pour rester en cache
RUN if [ "$ML" = "1" ]; then \
      pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
      && pip install --no-cache-dir "sentence-transformers>=3.0"; \
    fi

# 2) Dépendances de l'application : mises en cache tant que pyproject.toml ne change pas
COPY pyproject.toml .
RUN python -c "import tomllib; p = tomllib.load(open('pyproject.toml','rb'))['project']; \
print('\n'.join(p['dependencies'] + p['optional-dependencies']['dev']))" > requirements.txt \
    && pip install --no-cache-dir -r requirements.txt

# 3) Code
COPY . .
RUN pip install --no-cache-dir --no-deps -e .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
