# VO3LK3R Setup Check - Docker Configuration
# Build: docker build -t vo3lkr-setup-check .
# Run: docker run -p 8501:8501 --env-file .env vo3lkr-setup-check

FROM python:3.11-slim

# Build-time metadata
LABEL maintainer="VO3LK3R_SETUP_EXPERT"
LABEL version="2.0.0"
LABEL description="Production-ready environment for VO3LK3R Agent Orchestration & Dashboard"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH="/app"
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# Copy project files
COPY . .

# Create necessary directories
RUN mkdir -p logs/data sandbox/HITL sandbox/forecasting

# Expose Streamlit port
EXPOSE 8501

# Healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Launch the Dashboard
CMD ["streamlit", "run", "src/ui/dashboard.py"]
