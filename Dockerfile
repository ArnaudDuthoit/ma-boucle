# Ma Boucle en conteneur : Java 21 + BRouter + serveur Python (bibliothèque standard seulement).
# Les cartes (segments4/*.rd5, ~210 Mo) et lieux.json sont montés en volume : voir DEPLOIEMENT.md.
FROM eclipse-temurin:21-jre-noble

ARG BROUTER_VERSION=1.7.10
ARG BROUTER_SHA256=023fec3ba997758e8cd7ab9e1bae52e962af3f00b57683e3de86b84ffad01532

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# BRouter, empreinte vérifiée
RUN mkdir -p /data/app /data/segments4 /data/custom \
 && curl -fsSL -o /tmp/brouter.zip \
      "https://github.com/abrensch/brouter/releases/download/v${BROUTER_VERSION}/brouter-${BROUTER_VERSION}.zip" \
 && echo "${BROUTER_SHA256}  /tmp/brouter.zip" | sha256sum -c - \
 && python3 -c "import zipfile; zipfile.ZipFile('/tmp/brouter.zip').extractall('/data/app')" \
 && rm /tmp/brouter.zip \
 && find /data/app -name '*.apk' -delete

WORKDIR /app
COPY serveur.py index.html manifest.webmanifest sw.js ./
COPY profils ./profils
COPY icons ./icons

RUN useradd --system --home /data ma-boucle && chown -R ma-boucle /data /app
USER ma-boucle

ENV MA_BOUCLE_DATA=/data \
    MA_BOUCLE_HOST=0.0.0.0 \
    MA_BOUCLE_PORT=8642 \
    MA_BOUCLE_PROXY=1 \
    BROUTER_MEM=384m \
    PYTHONUNBUFFERED=1
EXPOSE 8642

HEALTHCHECK --interval=60s --timeout=5s --start-period=30s \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8642/', timeout=4)" || exit 1

CMD ["python3", "serveur.py"]
