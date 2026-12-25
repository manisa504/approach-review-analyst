# scripts/cloud.sh fills the build folder first, so no step here runs a program or needs the network.
# python:3.12-slim for linux/amd64, read on 2026-12-25
FROM python@sha256:c0f2c86bffc717a7b42cb53ff6022ff5f51f25f355ef496fca4b06b316e78fcd
COPY deps /app/deps
COPY src /app/src
COPY data /app/data
ENV PYTHONPATH=/app/deps:/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8080
CMD ["python", "-m", "approach_review.cloud"]
