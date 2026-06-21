FROM python:3.12-slim

# Install system dependencies for Playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    gnupg2 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir . && \
    playwright install chromium --with-deps

# Create non-root user for security
RUN adduser --disabled-password --gecos "" ariauser && \
    chown -R ariauser:ariauser /app

COPY . .

USER ariauser

EXPOSE 8080

ENV BROWSER_HEADLESS=true
ENV SERVER_PORT=8080

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

CMD ["python", "main.py"]
