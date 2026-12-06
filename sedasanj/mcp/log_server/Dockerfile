FROM python:3.12-slim
WORKDIR /app
COPY server.py /app/server.py
RUN pip install --no-cache-dir "mcp>=1.0,<2.0" "httpx>=0.27" "uvicorn>=0.30"
ENV MCP_TRANSPORT=http
ENV MCP_HOST=0.0.0.0
ENV MCP_PORT=8765
EXPOSE 8765
CMD ["python", "server.py", "--http"]
```