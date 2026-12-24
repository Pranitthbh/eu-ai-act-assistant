FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Put the model in the image, so a restart does not download it again.
ENV MODEL_DIR=/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/models')"
ENV HF_HUB_OFFLINE=1
COPY app app
COPY data/pieces.json data/embeddings.npy data/line_embeddings.npy data/
RUN useradd --create-home app && chown -R app /models
USER app
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
