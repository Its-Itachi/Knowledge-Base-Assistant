# Atlas — Knowledge Base Assistant 🧠

Atlas is an **AI-powered Knowledge Base & Customer Service Copilot** that allows users to upload documents and ask natural-language questions to receive **grounded, source-backed answers**.

The system is built using a **Retrieval-Augmented Generation (RAG)** architecture and is optimized for **conversational, ambiguous, and entity-driven queries**.

---

## 🎥 Demo

📌 **Demo video will be uploaded soon**

---

## 📊 System Overview

- **Approach**: Entity-aware Semantic RAG  
- **Core Idea**: Retrieve relevant document context first, then generate answers strictly grounded in that context  
- **Primary Goal**: Accurate, explainable, and traceable answers from internal knowledge sources  

---

## 🔍 Key Capabilities

### Supported Inputs

- **Documents**: PDF, DOCX, TXT, CSV  
- **Images**: PNG, JPG, JPEG, GIF, BMP, WEBP, TIFF, HEIC (OCR & indexing)  
- **Audio**: MP3, WAV, WEBM, M4A, OGG, AAC, FLAC, MP4, MPEG (transcription & indexing)  
- **Voice Queries**: Recorded via microphone and automatically transcribed to text after recording stops  

---

### Core Features

- **Multi-document ingestion** with automatic chunking  
- **Semantic vector retrieval** using dense embeddings  
- **Entity-aware query understanding** (people, institutes, topics)  
- **Fuzzy entity resolution** for partial or ambiguous queries  
  - Example: `jay` → clarification for *Jayesh Dethe*  
- **Soft query routing**
  - Intent and entity signals guide retrieval (no agents, no tools)  
- **Third-person, neutral responses**
  - Prevents identity confusion and role leakage  
- **Explicit “not found” handling** when information is missing  
- **Source transparency and auditability**

---

## 🎤 Speech-to-Text

- **Backend**: Groq Transcription API using `whisper-large-v3`  
  (`groq_client.audio.transcriptions.create(..., response_format="verbose_json")`)
- **Frontend**: Streamlit records audio and sends it to the `/transcribe` endpoint via `transcribe_audio()`
- **Supported formats**: `.mp3`, `.wav`, `.webm`, `.m4a`, `.ogg`, `.aac`, `.flac`, `.mp4`, `.mpeg`

---

## 🧠 Embeddings

- **Library**: `HuggingFaceEmbeddings` (LangChain wrapper)  
- **Model**: `all-MiniLM-L6-v2`  
- **Vector Store**: Chroma (persisted to `chroma_db`)  
- **Implementation**: Initialized in `rag_engine.py` inside `KnowledgeBase.__init__`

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
│  │           │  /transcribe                                 │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
│
▼
┌─────────────────────────────────────────────────────────────────┐
│                      PROCESSING LAYER                            │
│  ┌────────────────┐  ┌────────────────────────────┐ ┌────────┐│
│  │   Document     │  │  Entity Resolver &          │ │Response││
│  │   Processor    │  │  Query Analyzer             │ │Generator││
│  │  (Chunking)    │  │  (Fuzzy + Entity Logic)     │ │ (LLM)   ││
│  └────────────────┘  └────────────────────────────┘ └────────┘│
└─────────────────────────────────────────────────────────────────┘
│
▼
┌─────────────────────────────────────────────────────────────────┐
│                       DATA LAYER                                 │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐   │
│  │   ChromaDB     │  │  HuggingFace   │  │     Groq        │   │
│  │ Vector Store   │  │  Embeddings    │  │ LLM + STT API   │   │
│  │  (Persistent)  │  │ (MiniLM-L6)    │  │ Whisper-large  │   │
│  └────────────────┘  └────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘

```

---

## 🧠 Retrieval & Answering Flow

```

User Query (Text or Voice)
↓
Speech-to-Text Transcription (if voice)
↓
Entity Detection + Fuzzy Resolution
↓
Query Clarification / Expansion (if required)
↓
Semantic Vector Retrieval (Embeddings)
↓
Entity-Guided Filtering
↓
Multi-Document Context Aggregation
↓
LLM Generation (Third-Person, Grounded)
↓
Answer + Sources + Details

````

---

## 📚 Answer Transparency

Each response is displayed with three clearly separated sections:

### 💡 Answer
- Final synthesized response generated strictly from retrieved document context  

### 📚 Sources
- Source document name  
- Raw relevance score from vector similarity search  

### ℹ️ Details
```json
{
  "response_time_ms": 1456.36,
  "confidence": "medium",
  "sources_count": 1
}
````

* End-to-end response latency
* Confidence level (High / Medium / Low)
* Number of documents used

---

## ⚙️ Design Choices

### Why Entity-Aware Semantic RAG?

* User queries are **short, conversational, and ambiguous**
* Voice queries are converted to text before retrieval
* Entity detection and fuzzy resolution handle partial inputs gracefully
* Embedding-based retrieval captures **intent and meaning**
* Explicit audit trail improves trust and explainability


---

## 🛠 Tech Stack

| Layer       | Tools Used                                |
| ----------- | ----------------------------------------- |
| Backend API | FastAPI                                   |
| Frontend UI | Streamlit                                 |
| RAG Engine  | LangChain                                 |
| LLM         | Groq (Llama-3.x)                          |
| Embeddings  | HuggingFace (all-MiniLM-L6-v2)            |
| Vector DB   | ChromaDB                                  |
| OCR         | Tesseract                                 |
| Audio STT   | Groq Transcription API (Whisper-large-v3) |

---

## 🚀 How to Run Locally

### 1️⃣ Clone the repository

```bash
git clone https://github.com/Its-Itachi/Knowledge-Base-Assistant.git
cd Knowledge-Base-Assistant
```

### 2️⃣ Create a virtual environment

```bash
python -m venv venv
```

### 3️⃣ Activate the virtual environment

**Windows (PowerShell):**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

---

### 4️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

---

### ▶ Run Backend (FastAPI)

```bash
uvicorn main:app --reload --port 8000
```

Backend:

```
http://localhost:8000
```

---

### ▶ Run Frontend (Streamlit)

```bash
streamlit run streamlit_app.py
```

Frontend:

```
http://localhost:8501
```

---

## 👤 Author

**Jayesh Dethe**

GitHub:
[https://github.com/Its-Itachi](https://github.com/Its-Itachi)

---

## 📝 Notes

* Designed for **accuracy, explainability, and auditability**
* Voice queries are transcribed to text before retrieval
* Prevents hallucination through strict context grounding
* Suitable for **internal knowledge bases and customer support systems**

---

Happy building! 🚀
