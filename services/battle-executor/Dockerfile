FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ ./src/
COPY setup.py .
COPY pyproject.toml .

# Install package
RUN pip install -e .

# Create non-root user
RUN useradd -m -u 1000 battle && chown -R battle:battle /app
USER battle

# Default command (can be overridden)
CMD ["python", "-m", "battle_executor.api.main"]
