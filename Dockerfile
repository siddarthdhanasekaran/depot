# Depot v0.1 — container for no-card free hosts (e.g. Hugging Face Spaces, Docker SDK)
FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV HOST=0.0.0.0
ENV PORT=7860
EXPOSE 7860
CMD ["python", "server.py"]
