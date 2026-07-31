# Runtime cloud do Fable + MANIS (Remote MCP + jobs determinísticos).
# Publicável em qualquer provedor com contêiner (ver
# docs/CLOUD_RUNTIME_FEASIBILITY.md). Segredos SEMPRE via gerenciador do
# provedor — nunca em build args, imagem ou repositório.
FROM python:3.11-slim

# LibreOffice: o pacote *writer* é obrigatório (filtros DOCX);
# o core sozinho não converte.
RUN apt-get update -q \
    && apt-get install -y -q --no-install-recommends \
        libreoffice-writer fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt uvicorn

COPY src/ src/
COPY apps/ apps/
COPY config/ config/
COPY modules/ modules/
COPY templates/ templates/
COPY prompts/ prompts/

ENV FABLE_RUNTIME_DIR=/data
VOLUME ["/data"]

# Obrigatórios em runtime (via secrets do provedor):
#   FABLE_MCP_AUTH_TOKEN, LEGAL_OWNER_EMAIL, FABLE_MCP_ALLOWED_HOSTS,
#   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY,
#   GOOGLE_DRIVE_CREDENTIALS_REF, GOOGLE_DRIVE_ROOT_FOLDER_ID
CMD ["python", "apps/remote-mcp/server.py"]
