# 🧠 InsightDoc AI - Knowledge Base & Customer Service Copilot

> AI-powered document assistant that indexes internal documents and answers user queries with grounded, source-backed responses.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.128-green.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.53-red.svg)
![LangChain](https://img.shields.io/badge/LangChain-1.2-orange.svg)

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Installation](#-installation)
- [Usage](#-usage)
- [API Documentation](#-api-documentation)
- [Sample Documents](#-sample-documents)
- [Deployment](#-deployment)
- [Design Decisions](#-design-decisions)
- [Future Improvements](#-future-improvements)

---

## 🎯 Overview

InsightDoc AI is a **Retrieval-Augmented Generation (RAG)** system designed to serve as an intelligent knowledge base assistant. It enables organizations to:

- **Index** internal documents (policies, FAQs, guides, support scripts)
- **Query** the knowledge base using natural language
- **Receive** accurate, source-cited responses
- **Track** usage analytics and performance metrics

### Key Differentiators

| Feature | Description |
|---------|-------------|
| **Source Citations** | Every response includes relevance scores and exact source excerpts |
| **Conversation Memory** | Multi-turn conversations with context retention |
| **Document Management** | Upload, view, and delete documents via UI |
| **Analytics Dashboard** | Real-time metrics on queries, response times, and usage |
| **Confidence Scoring** | Responses tagged as High/Medium/Low confidence |

---

## ✨ Features

### Core Capabilities

1. **Multi-Format Document Ingestion**
   - PDF, DOCX, TXT, CSV support
   - Image OCR (PNG, JPG) via Tesseract
   - Automatic chunking with overlap for context preservation

2. **Intelligent Query Processing**
   - Entity extraction for targeted retrieval
   - Hybrid search (semantic + metadata filtering)
   - Follow-up question support via chat history

3. **Grounded Responses**
   - Answers strictly based on indexed documents
   - No hallucination - explicit "not found" when data is missing
   - Professional customer service tone

4. **Source Transparency**
   - Relevance scores (0.0 - 1.0) for each source
   - Highlighted key excerpts
   - Full source content viewable in expandable sections

5. **Analytics & Monitoring**
   - Query logging with timestamps
   - Response time tracking
   - Upload history

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                        │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Streamlit Web Application                   │    │
│  │  ┌─────────┐  ┌──────────────┐  ┌──────────────────┐   │    │
│  │  │  Chat   │  │  Documents   │  │    Analytics     │   │    │
│  │  │   UI    │  │   Manager    │  │    Dashboard     │   │    │
│  │  └─────────┘  └──────────────┘  └──────────────────┘   │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         API LAYER                                │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                FastAPI REST API                          │    │
│  │  /upload  │  /query  │  /documents  │  /analytics       │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      PROCESSING LAYER                            │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐   │
│  │   Document     │  │     Intent     │  │    Response     │   │
│  │   Processor    │  │     Router     │  │    Generator    │   │
│  │  (Chunking)    │  │   (Entity)     │  │   (LLM Chain)   │   │
│  └────────────────┘  └────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       DATA LAYER                                 │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐   │
│  │   ChromaDB     │  │  HuggingFace   │  │     Groq        │   │
│  │ Vector Store   │  │  Embeddings    │  │   LLM API       │   │
│  │  (Persistent)  │  │ (MiniLM-L6)    │  │ (Llama-3.3-70B) │   │
│  └────────────────┘  └────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Document Upload** → Processor extracts text → Chunking → Embedding → ChromaDB storage
2. **User Query** → Intent Analysis → Vector Search → Context Retrieval → LLM Generation → Response with Sources

---

## 🛠 Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | Streamlit 1.53 | Interactive web UI |
| **Backend** | FastAPI 0.128 | REST API server |
| **LLM** | Groq (Llama-3.3-70B) | Response generation |
| **Embeddings** | HuggingFace (MiniLM-L6) | Text vectorization |
| **Vector DB** | ChromaDB | Semantic search |
| **Document Processing** | pdfplumber, python-docx | File parsing |
| **OCR** | Tesseract (pytesseract) | Image text extraction |

---

## 📦 Installation

### Prerequisites

- Python 3.11+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (for image processing)
- [Groq API Key](https://console.groq.com) (free tier available)

### Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd Customer-Service_AI-Copilot

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create .env file
echo "GROQ_API_KEY=your_api_key_here" > .env

# 6. Start the backend (Terminal 1)
uvicorn main:app --reload --port 8000

# 7. Start the frontend (Terminal 2)
streamlit run streamlit_app.py
```

### Access Points

- **Frontend UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## 🚀 Usage

### 1. Upload Documents

Navigate to the sidebar and upload your documents (PDF, DOCX, TXT, CSV). Click "Index Documents" to process them.

### 2. Ask Questions

Use the chat interface to ask natural language questions:

```
Examples:
- "What is the refund policy for annual subscriptions?"
- "How many days of sick leave do employees get?"
- "How do I reset my password in CloudSync?"
- "What should I say to an angry customer?"
```

### 3. View Sources

Each response shows:
- **Answer**: The generated response
- **Sources**: Expandable sections with relevance scores and excerpts
- **Details**: Response time and confidence level

### 4. Manage Documents

Go to "📁 Documents" page to:
- View all indexed documents
- See chunk counts per document
- Delete documents

### 5. Monitor Analytics

The "📊 Analytics" page shows:
- Total queries and uploads
- Average response time
- Recent query history

---

## 📡 API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API info and available endpoints |
| GET | `/health` | Health check |
| POST | `/upload` | Upload and index a document |
| POST | `/query` | Query the knowledge base |
| GET | `/documents` | List all indexed documents |
| DELETE | `/documents/{file_id}` | Delete a document |
| GET | `/analytics` | Get usage analytics |

### Query Request Example

```json
POST /query
{
  "question": "What is the refund policy?",
  "chat_history": [
    {"role": "user", "content": "Tell me about pricing"},
    {"role": "assistant", "content": "Our plans start at..."}
  ]
}
```

### Query Response Example

```json
{
  "answer": "According to the Refund Policy document...",
  "sources": [
    {
      "filename": "refund_policy.txt",
      "file_type_icon": "📄",
      "page_content": "Monthly plans: Within 7 days...",
      "relevance_score": 0.85,
      "highlight": "Monthly Subscriptions: Refund Window: 7 days..."
    }
  ],
  "response_time_ms": 1234.56,
  "confidence": "high"
}
```

---

## 📚 Sample Documents

The `sample_documents/` folder contains realistic mock documents for testing:

```
sample_documents/
├── company_policies/
│   ├── employee_handbook.txt    # Leave, expenses, remote work policies
│   └── refund_policy.txt        # Refund and cancellation terms
├── product_faqs/
│   └── cloudsync_pro_faq.txt    # Product features, pricing, troubleshooting
├── technical_guides/
│   └── installation_api_guide.txt # Setup instructions, API documentation
└── support_scripts/
    └── customer_support_playbook.txt # Response templates, escalation procedures
```

Upload these to test the system with realistic knowledge base content.

---

## 🚢 Deployment

### Option 1: Railway (Easiest)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and initialize
railway login
railway init

# Deploy
railway up
```

Then add `GROQ_API_KEY` in Railway Dashboard → Variables.

**Access**: Railway provides URLs for both ports (8000, 8501).

---

### Option 2: Render (Free Tier)

1. Push your code to GitHub
2. Go to [render.com](https://render.com) → **New Web Service**
3. Connect your GitHub repository
4. Configure:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `supervisord -c /etc/supervisor/conf.d/app.conf`
   - **Environment Variable**: `GROQ_API_KEY=your_key`
5. Deploy!

---

### Option 3: Docker (VPS / Local)

```bash
# Build the image
docker build -t rag-copilot .

# Run with docker-compose (recommended)
cp .env.example .env
# Edit .env with your GROQ_API_KEY
docker-compose up -d

# Or run directly
docker run -d \
  -p 8000:8000 \
  -p 8501:8501 \
  -e GROQ_API_KEY=your_key \
  -v $(pwd)/storage:/app/storage \
  rag-copilot
```

**Access**:
- Frontend: http://your-server:8501
- API: http://your-server:8000

---

### Option 4: Google Cloud Run

```bash
# Build and push to Google Container Registry
gcloud builds submit --tag gcr.io/YOUR_PROJECT/rag-copilot

# Deploy
gcloud run deploy rag-copilot \
  --image gcr.io/YOUR_PROJECT/rag-copilot \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars GROQ_API_KEY=your_key \
  --port 8501
```

---

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | Yes | API key from [console.groq.com](https://console.groq.com) |

---

## 🎨 Design Decisions

### Why RAG over Fine-Tuning?

| Consideration | RAG Approach | Fine-Tuning |
|---------------|--------------|-------------|
| **Data freshness** | Real-time updates | Requires retraining |
| **Source citation** | Native support | Difficult |
| **Cost** | Lower (API calls) | Higher (training) |
| **Accuracy** | Grounded in docs | May hallucinate |

### Why Groq + Llama-3.3?

- **Speed**: Groq's LPU delivers <1s inference
- **Cost**: Free tier with generous limits
- **Quality**: Llama-3.3-70B excels at instruction following

### Why ChromaDB?

- **Simplicity**: No external server required
- **Persistence**: Local SQLite storage
- **Performance**: Sufficient for <100K documents

### Chunking Strategy

- **Chunk Size**: 1000 characters (balances context vs. precision)
- **Overlap**: 200 characters (preserves cross-chunk context)
- **Splitter**: RecursiveCharacterTextSplitter (respects sentence boundaries)

---

## 🔮 Future Improvements

### High Priority

- [ ] **Feedback Loop**: Thumbs up/down on responses for quality tracking
- [ ] **User Authentication**: Multi-tenant support with login
- [ ] **Batch Upload**: Folder/ZIP upload support
- [ ] **PDF Page Numbers**: Track exact page in citations

### Medium Priority

- [ ] **Scheduled Ingestion**: Auto-sync from cloud storage
- [ ] **Response Caching**: Cache frequent queries
- [ ] **Custom Prompts**: Admin-configurable response templates
- [ ] **Export Chat**: Download conversation history

### Nice to Have

- [ ] **Voice Input**: Speech-to-text querying
- [ ] **Slack/Teams Integration**: Chatbot deployment
- [ ] **A/B Testing**: Compare different LLM providers

---

## 📄 License

This project is for educational/evaluation purposes.

---

## 🤝 Contact

For questions about this implementation, please reach out to the developer.

---

*Built with ❤️ using LangChain, FastAPI, and Streamlit*