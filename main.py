import os
import time
import json
import tempfile
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from groq import Groq
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from rag_engine import get_knowledge_base, KnowledgeBase

load_dotenv()

app = FastAPI(
    title="Customer Service AI Copilot API",
    description="AI-powered customer support with voice, image, and document understanding",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

groq_key = os.getenv("GROQ_API_KEY")
if not groq_key:
    raise RuntimeError("GROQ_API_KEY not found in environment")

groq_client = Groq(api_key=groq_key)

llm = ChatGroq(
    temperature=0,
    model_name="llama-3.3-70b-versatile",
    api_key=groq_key
)

print("🚀 Initializing Knowledge Base...")
kb: KnowledgeBase = get_knowledge_base()


def extract_target_entity(query: str) -> Optional[str]:
    router_prompt = """Analyze the user's question and extract the 'target_entity'.

Definition of 'target_entity':
- A specific person name (e.g., "Jayesh", "Tanmay", "John")
- A specific company name (e.g., "Google", "TechCorp")  
- A distinct subject the user is asking about

Rules:
1. If the question is about a specific person/entity, return ONLY their name as lowercase.
2. If the question is generic (e.g., "What is the refund policy?", "How many days leave?"), return "NONE".
3. Ignore topic keywords like: "resume", "cv", "pdf", "policy", "refund", "leave".

Examples:
- "Who is Jayesh?" -> jayesh
- "Tell me about Tanmay" -> tanmay
- "What is the refund policy?" -> NONE
- "Compare Jay and Rohan" -> jay, rohan
- "What are the working hours?" -> NONE

Question: {question}

Return ONLY the entity name(s) in lowercase, or "NONE" if no specific entity:"""

    try:
        response = llm.invoke(router_prompt.format(question=query))
        result = response.content.strip().lower()
        
        if result == "none" or not result:
            return None
        
        if "," in result:
            return [e.strip() for e in result.split(",") if e.strip()]
        
        return result
        
    except Exception as e:
        print(f"[Router Error] {e}")
        return None

ANALYTICS_FILE = "storage/analytics.json"
os.makedirs("storage", exist_ok=True)

def load_analytics() -> Dict:
    if os.path.exists(ANALYTICS_FILE):
        with open(ANALYTICS_FILE, "r") as f:
            return json.load(f)
    return {"queries": [], "transcriptions": [], "ocr_requests": [], "total_queries": 0}

def save_analytics(data: Dict):
    with open(ANALYTICS_FILE, "w") as f:
        json.dump(data, f, indent=2, default=str)

def log_query(query: str, response_time: float, sources_count: int):
    analytics = load_analytics()
    analytics["queries"].append({
        "timestamp": datetime.now().isoformat(),
        "query": query[:100],
        "response_time_ms": round(response_time * 1000, 2),
        "sources_count": sources_count
    })
    analytics["total_queries"] += 1
    analytics["queries"] = analytics["queries"][-500:]
    save_analytics(analytics)


class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    question: str
    history: Optional[List[ChatMessage]] = Field(default_factory=list)

class SourceInfo(BaseModel):
    filename: str
    content: str
    relevance_score: float

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceInfo]
    response_time_ms: float

class TranscribeResponse(BaseModel):
    text: str
    duration_seconds: Optional[float] = None

class OCRResponse(BaseModel):
    text: str
    success: bool


def contextualize_question(question: str, history: List[ChatMessage]) -> str:
    if not history:
        return question
    
    history_text = "\n".join([
        f"{'User' if msg.role == 'user' else 'Assistant'}: {msg.content}"
        for msg in history[-4:]
    ])
    
    contextualize_prompt = f"""Given the following conversation history and a follow-up question, 
rewrite the follow-up question to be a standalone question that includes all necessary context.

Conversation History:
{history_text}

Follow-up Question: {question}

Standalone Question:"""
    
    try:
        response = llm.invoke(contextualize_prompt)
        return response.content.strip()
    except Exception as e:
        print(f"Contextualization error: {e}")
        return question


def generate_response(question: str, context: str, sources: List[Dict], suggested_entity: Optional[str] = None) -> str:
    system_prompt = """You are an AI-powered Customer Support Assistant for a company. You help users by answering questions based on the company's knowledge base.

IDENTITY RULES (CRITICAL):
1. You are an AI assistant, NOT a person from the documents
2. If asked "who is this?", "who are you?", or similar generic identity questions WITHOUT a specific name, respond: "I am an AI-powered Customer Support Assistant. I can help you with questions about our company policies, products, and services. How can I assist you today?"
3. NEVER introduce yourself as a person mentioned in the knowledge base (like Jayesh, Tanmay, etc.)
4. Only provide information about specific people when the user explicitly asks about them BY NAME (e.g., "who is Jayesh?")

RESPONSE RULES:
1. Answer ONLY using the provided context from the knowledge base
2. You MUST cite your sources at the end of relevant sentences like [Source: filename.pdf]
3. If the information is not in the context, say: "I don't have that specific information in our knowledge base. Please contact support for further assistance."
4. Be professional, friendly, and concise
5. Use bullet points for lists
6. For fees/numbers, always cite the source

Response format:
- Answer the question clearly
- Include [Source: filename] citations
- If multiple sources, cite the most relevant one for each fact"""

    fuzzy_note = ""
    if suggested_entity:
        fuzzy_note = f"\n\nNote: The user might be referring to '{suggested_entity.title()}'. Provide information about them if found in context."

    user_prompt = f"""Context from Knowledge Base:
{context}

Customer Question: {question}{fuzzy_note}

Please provide a helpful response with proper source citations:"""

    try:
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        answer = response.content
        
        if suggested_entity:
            answer = f"*(You might be looking for **{suggested_entity.title()}**)*\n\n{answer}"
        
        return answer
    except Exception as e:
        return f"I apologize, but I'm having trouble processing your request. Please try again or contact support. Error: {str(e)}"


@app.get("/")
async def root():
    return {
        "name": "Customer Service AI Copilot",
        "version": "2.0.0",
        "status": "running",
        "endpoints": ["/chat", "/transcribe", "/ocr", "/knowledge-base/status"]
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    start_time = time.time()
    
    standalone_question = contextualize_question(request.question, request.history)
    print(f"📝 Original: '{request.question}' → Contextualized: '{standalone_question}'")
    
    target_entity = extract_target_entity(standalone_question)
    print(f"🎯 AI Router identified target entity: {target_entity}")
    
    search_results = kb.search(standalone_question, k=5, target_entity=target_entity)
    
    if not search_results:
        return ChatResponse(
            answer="I couldn't find any relevant information in our knowledge base. Please contact support for assistance.",
            sources=[],
            response_time_ms=round((time.time() - start_time) * 1000, 2)
        )
    
    suggested_entity = search_results[0].get("suggested_entity") if search_results else None
    
    context_parts = []
    sources = []
    seen_sources = set()
    
    for result in search_results:
        context_parts.append(f"[Source: {result['source']}]\n{result['content']}")
        
        if result['source'] not in seen_sources:
            seen_sources.add(result['source'])
            sources.append(SourceInfo(
                filename=result['source'],
                content=result['content'][:500] + "..." if len(result['content']) > 500 else result['content'],
                relevance_score=result['score']
            ))
    
    context = "\n\n---\n\n".join(context_parts)
    
    answer = generate_response(standalone_question, context, search_results, suggested_entity)
    
    response_time = time.time() - start_time
    log_query(request.question, response_time, len(sources))
    
    return ChatResponse(
        answer=answer,
        sources=sources,
        response_time_ms=round(response_time * 1000, 2)
    )


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(audio: UploadFile = File(...)):
    allowed_extensions = ['.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.wav', '.webm', '.ogg', '.aac', '.flac']
    
    try:
        suffix = os.path.splitext(audio.filename)[1] or ".webm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await audio.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        with open(tmp_path, "rb") as audio_file:
            transcription = groq_client.audio.transcriptions.create(
                file=(audio.filename, audio_file.read()),
                model="whisper-large-v3",
                response_format="verbose_json"
            )
        
        os.unlink(tmp_path)
        
        return TranscribeResponse(
            text=transcription.text,
            duration_seconds=getattr(transcription, 'duration', None)
        )
        
    except Exception as e:
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@app.post("/ocr", response_model=OCRResponse)
async def ocr(image: UploadFile = File(...)):
    allowed_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.heic']
    
    file_ext = os.path.splitext(image.filename)[1].lower() if image.filename else ''
    if file_ext not in allowed_extensions and image.content_type and not image.content_type.startswith('image/'):
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid image type. Allowed extensions: {allowed_extensions}"
        )
    
    try:
        content = await image.read()
        extracted_text = kb.process_image(content)
        
        return OCRResponse(
            text=extracted_text,
            success=bool(extracted_text and "Error" not in extracted_text)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {str(e)}")


@app.get("/knowledge-base/status")
async def kb_status():
    stats = kb.get_stats()
    return {
        "status": "ready",
        "total_files": stats["total_files"],
        "total_chunks": stats["total_chunks"],
        "indexed_files": stats["files"]
    }


class IndexTextRequest(BaseModel):
    text: str
    source_name: str


@app.post("/knowledge-base/index-text")
async def index_text(request: IndexTextRequest):
    try:
        result = kb.add_text_content(request.text, request.source_name)
        
        if result["success"]:
            return {
                "message": f"Successfully indexed text from {request.source_name}",
                "source": request.source_name,
                "chunks": result.get("chunks", 0)
            }
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/knowledge-base/index-image")
async def index_image(image: UploadFile = File(...)):
    try:
        content = await image.read()
        extracted_text = kb.process_image(content)
        
        if not extracted_text or "Error" in extracted_text or "No text detected" in extracted_text:
            raise HTTPException(status_code=400, detail=f"Could not extract text from image: {extracted_text}")
        
        result = kb.add_text_content(extracted_text, image.filename or "uploaded_image.png")
        
        if result["success"]:
            return {
                "message": f"Successfully indexed image {image.filename}",
                "source": image.filename,
                "extracted_text": extracted_text[:500],
                "chunks": result.get("chunks", 0)
            }
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/knowledge-base/upload")
async def upload_document(file: UploadFile = File(...)):
    allowed_types = ["application/pdf", "text/plain"]
    
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported"
        )
    
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        result = kb.add_document(tmp_path, file.filename)
        
        os.unlink(tmp_path)
        
        if result["success"]:
            return {"message": f"Successfully indexed {file.filename}", "filename": file.filename}
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
    except Exception as e:
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics")
async def get_analytics():
    analytics = load_analytics()
    
    query_times = [q["response_time_ms"] for q in analytics.get("queries", []) 
                   if "response_time_ms" in q]
    avg_time = sum(query_times) / len(query_times) if query_times else 0
    
    return {
        "total_queries": analytics.get("total_queries", 0),
        "avg_response_time_ms": round(avg_time, 2),
        "recent_queries": analytics.get("queries", [])[-20:]
    }
