# Use Node 20 with Debian Bookworm (has Python 3.11)
FROM node:20-bookworm

# Install Python 3.11, pip, and Xvfb for virtual display
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Playwright MCP server and TypeScript
COPY package.json package-lock.json* ./
RUN npm install
RUN npm install @playwright/mcp@latest

# Install Playwright browsers (chrome and chromium)
RUN npx playwright install --with-deps chromium chrome

# Install Python dependencies (use --break-system-packages in Docker, it's safe)
COPY requirements.txt ./
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt

# Copy experiment code
COPY experiments/ ./experiments/
COPY typescript_templates/ ./typescript_templates/

# Create results directory
RUN mkdir -p /app/results /app/raw_data

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV NODE_ENV=production

# Default command
CMD ["python3", "experiments/baseline.py"]
