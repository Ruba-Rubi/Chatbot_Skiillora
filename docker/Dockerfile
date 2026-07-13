# docker/Dockerfile

FROM python:3.11-slim

WORKDIR /app

# Copy backend and data
COPY backend/ ./backend
COPY data/ ./data

# Upgrade pip
RUN pip install --upgrade pip setuptools wheel

# Install dependencies
RUN pip install langchain langchain-community langchain-openai openai faiss-cpu fastapi uvicorn python-multipart

# Expose port
EXPOSE 8000

# Run FastAPI
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
