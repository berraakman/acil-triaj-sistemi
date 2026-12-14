# --- 1. aşama: React arayüzünü derle ---
FROM node:22-alpine AS arayuz
WORKDIR /arayuz
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2. aşama: FastAPI + derlenmiş arayüz ---
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VERI_DIZINI=/veri \
    ARAYUZ_DIZINI=/uygulama/arayuz \
    KILAVUZ_DOSYASI=/uygulama/kilavuz.pdf
WORKDIR /uygulama
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY --from=arayuz /arayuz/dist ./arayuz
COPY ["docs/kullanıcıkılavuzu.pdf", "./kilavuz.pdf"]
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/saglik', timeout=4)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
