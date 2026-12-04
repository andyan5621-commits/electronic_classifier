FROM node:24-bookworm AS dev
RUN apt-get update && apt-get install -y --no-install-recommends python3 imagemagick g++ git gh && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex && codex --version
WORKDIR /workspace
ENV CODEX_HOME=/root/.codex
CMD ["sleep", "infinity"]

FROM debian:bookworm-slim AS firewall
RUN apt-get update && apt-get install -y --no-install-recommends iptables && rm -rf /var/lib/apt/lists/*
COPY container/egress.sh /usr/local/bin/egress.sh
ENTRYPOINT ["/bin/sh", "/usr/local/bin/egress.sh"]
