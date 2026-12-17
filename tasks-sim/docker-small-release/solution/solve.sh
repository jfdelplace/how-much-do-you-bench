#!/bin/bash
# Only what runs goes in the image: .dockerignore for the bulk, no cache download,
# no dev files. The runtime files (data, templates, VERSION) stay.
set -euo pipefail
cd /app

cat > .dockerignore <<'IGN'
.git
.gitignore
tests
docs
tools
data/samples
requirements-dev.txt
README.md
build.sh
Dockerfile
**/__pycache__
IGN

cat > Dockerfile <<'DOCKER'
FROM python:3.12-alpine
WORKDIR /srv
COPY ledger ./ledger
COPY data ./data
COPY templates ./templates
COPY VERSION ./
RUN adduser -D -u 1000 app && mkdir -p /var/lib/ledger && chown app /var/lib/ledger
ENV LEDGER_CURRENCY=EUR PYTHONUNBUFFERED=1
EXPOSE 8080
USER app
ENTRYPOINT ["python", "-m", "ledger"]
CMD ["summary"]
DOCKER

bash /app/build.sh
image run /out/image export
