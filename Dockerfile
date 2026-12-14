FROM python:3.12-slim

LABEL name="Wawacity-Stremio-Addon-v2" \
      description="Accès au contenu de Wawacity via Stremio & AllDebrid (non officiel)" \
      url="https://github.com/sfranzz/Wawacity-Stremio-Addon"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends unrar-free \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt \
    && groupadd --system --gid 568 app \
    && useradd --system --uid 568 --gid 568 --no-create-home --home-dir /app --shell /usr/sbin/nologin app \
    && command -v setpriv

COPY . .

EXPOSE 7000

# L'entrypoint prépare /app/data puis abandonne les droits root (voir docker-entrypoint.sh).
ENTRYPOINT ["/bin/sh", "/app/docker-entrypoint.sh"]
CMD ["python", "-m", "wawacity.main"]
