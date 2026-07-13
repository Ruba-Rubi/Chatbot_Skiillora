# Skillora Legal Chatbot

An AI-powered legal chatbot for Pakistani law, built with FastAPI (backend) and Streamlit (frontend), using Google Gemini for intelligent responses.

## Features

- Ask questions about Pakistani Penal Code (PPC) and legal policies
- Voice input support (speech-to-text)
- FIR (First Information Report) analysis via image upload
- RAG (Retrieval-Augmented Generation) over local law documents
- Query caching for faster repeated responses
- Docker support for easy deployment

## Project Structure

```
legal-chatbot/
├── app_ui.py               # Streamlit frontend
├── backend/
│   ├── main.py             # FastAPI backend server
│   ├── rag.py              # RAG logic for law documents
│   └── requirements.txt    # Python dependencies
├── data/
│   ├── laws/               # Law PDF documents
│   ├── ppc_laws/           # PPC-specific PDFs
│   ├── policies/           # Policy documents
│   └── indexed_ppc_laws.json
├── docker/
│   ├── Dockerfile
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
└── .gitignore
```

## Setup & Installation

### Prerequisites
- Python 3.10+
- Google Gemini API key

### 1. Clone the repository
```bash
git clone https://github.com/Ruba-Rubi/Chatbot_Skiillora.git
cd Chatbot_Skiillora
```

### 2. Create a virtual environment
```bash
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # Linux/Mac
```

### 3. Install dependencies
```bash
pip install -r backend/requirements.txt
```

### 4. Set your API key
Create a `.env` file in the root directory:
```
GEMINI_API_KEY=your_google_gemini_api_key_here
```

### 5. Run the backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 6. Run the frontend (in a separate terminal)
```bash
streamlit run app_ui.py
```

Open your browser at `http://localhost:8501`

## Docker Deployment

```bash
cd docker
docker-compose up --build
```

## Tech Stack

- **Backend:** FastAPI, Uvicorn
- **Frontend:** Streamlit
- **AI Model:** Google Gemini (`google-generativeai`)
- **PDF Parsing:** PyPDF
- **Voice Input:** SpeechRecognition, PyAudio
- **Containerization:** Docker, Docker Compose
