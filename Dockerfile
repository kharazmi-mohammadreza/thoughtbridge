FROM python:3.11-slim

WORKDIR /app

# Create non-root user
RUN useradd -m -s /bin/bash appuser && \
    chown -R appuser:appuser /app

# Copy requirements first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Change ownership of all files to appuser
RUN chown -R appuser:appuser /app

# Run as non-root user
USER appuser

# Expose only Streamlit port
EXPOSE 8501

# Healthcheck
HEALTHCHECK CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Run Streamlit as the entrypoint
ENTRYPOINT ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
