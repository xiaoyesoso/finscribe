# Multi-stage: Node.js (for Claude Code CLI) + Python (for the app)
# Uses Chinese mirror sources for faster builds in mainland China

# ---------------------------------------------------------------------------
# Stage 1: Node.js base (for Claude Code CLI installation)
# ---------------------------------------------------------------------------
FROM node:22-slim AS claude-cli

# Use npmmirror.com (Taobao) for faster npm downloads in China
RUN npm config set registry https://registry.npmmirror.com && \
    npm install -g @anthropic-ai/claude-code@latest && \
    claude --version

# ---------------------------------------------------------------------------
# Stage 2: Python runtime + Claude Code CLI
# ---------------------------------------------------------------------------
FROM python:3.12-slim

# Use USTC mirror for apt (Debian trixie)
RUN sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/debian.sources && \
    sed -i 's|security.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/debian.sources

# Install system dependencies
# - fonts-wqy-zenhei: lightweight CJK font for matplotlib chart rendering
# - fontconfig: font management
# - libglib2.0-0, libsm6, libxrender1, libxext6: matplotlib backend deps
# Retry up to 3 times for network resilience
RUN for i in 1 2 3; do \
      apt-get update && \
      apt-get install -y --no-install-recommends --fix-missing \
        fonts-wqy-zenhei \
        fontconfig \
        libglib2.0-0 \
        libsm6 \
        libxrender1 \
        libxext6 \
        curl \
      && break || sleep 5; \
    done && rm -rf /var/lib/apt/lists/*

# Copy Claude Code CLI from the node stage
COPY --from=claude-cli /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=claude-cli /usr/local/bin/claude /usr/local/bin/claude

# Verify claude CLI is accessible
RUN claude --version

# Set working directory
WORKDIR /app

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies using Tsinghua mirror
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple \
    -r requirements.txt

# Copy application code
COPY agent.py main.py server.py ./
COPY tools/ ./tools/
COPY skills/ ./skills/
COPY frontend/ ./frontend/
COPY .claude/ ./.claude/

# Create data directories
RUN mkdir -p data/financial_statements \
    data/financial_ratios \
    data/report \
    data/analyze_agent_outputs \
    data/compare_company_report_outputs \
    data/final_output/images

# Expose the web server port
EXPOSE 8000

# Health check: verify the FastAPI server is responding
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run the web server
CMD ["python", "server.py"]
