# Dockerfile for TAISP Hall
# A recipe for a "box" (container) that has Python, the libraries and the app inside,
# so it runs the same way on any computer or cloud host.
#
# Build:  docker build -t taisp-hall .
# Run:    docker run -p 8501:8501 --env-file .env taisp-hall
# Open:   http://localhost:8501
#
# Secrets (ANTHROPIC_API_KEY, GITHUB_TOKEN, USE_MOCK, ADMIN_KEY) are NOT copied into the box
# (.dockerignore leaves .env out). Pass them when you run it (--env-file .env above),
# or set them in the host's dashboard.

# 1. Start from a small, ready-made box that already has Python 3.12
FROM python:3.12-slim

# 2. Python settings: print logs straight away, don't write .pyc files
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# 3. Work inside /app in the box
WORKDIR /app

# 4. Install the libraries first. Docker caches this step, so it only reruns
#    when requirements.txt changes (code-only changes rebuild much faster).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the app's code and data in (.dockerignore lists what stays out)
COPY . .

# 6. Don't run as the all-powerful root user. Make a normal user that owns /app,
#    so the app can still write data/ (comments, exhibits, uploads).
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# 7. Streamlit listens here. Many hosts (Render, Cloud Run) choose the port and
#    pass it in $PORT, so use that if it's set, otherwise 8501.
EXPOSE 8501
CMD streamlit run app.py \
    --server.port=${PORT:-8501} \
    --server.address=0.0.0.0 \
    --server.headless=true
