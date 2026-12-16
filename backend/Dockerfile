FROM python:3.12-slim
WORKDIR /app
ARG ML=0
COPY . .
RUN if [ "$ML" = "1" ]; then \
      pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
      && pip install --no-cache-dir -e ".[dev,ml]"; \
    else \
      pip install --no-cache-dir -e ".[dev]"; \
    fi
ENV HF_HOME=/models
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
