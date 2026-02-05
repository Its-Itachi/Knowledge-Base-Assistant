import streamlit as st
import requests
import base64
import time
from datetime import datetime

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Customer Service Copilot",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "pending_voice_text" not in st.session_state:
    st.session_state.pending_voice_text = ""

if "pending_ocr_text" not in st.session_state:
    st.session_state.pending_ocr_text = ""

if "pending_file_context" not in st.session_state:
    st.session_state.pending_file_context = ""

if "last_response" not in st.session_state:
    st.session_state.last_response = None

if "voice_key" not in st.session_state:
    st.session_state.voice_key = 0


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Main Theme */
:root {
    --gold: #D4AF37;
    --gold-light: #F5E6B3;
    --navy: #1E3A5F;
    --navy-dark: #0F1E32;
    --navy-light: #2A4A6F;
    --white: #FFFFFF;
    --gray: #94A3B8;
}

.stApp {
    background: linear-gradient(135deg, var(--navy-dark) 0%, var(--navy) 100%);
    color: var(--white);
    font-family: 'Inter', sans-serif;
}

/* Keep sidebar toggle visible - only hide deploy button */
[data-testid="stStatusWidget"], .stDeployButton, [data-testid="stHeader"] {
    display: none !important;
}

/* Hide the top header bar */
header[data-testid="stHeader"] {
    display: none !important;
}

/* Remove top padding that header leaves */
.stApp > header {
    display: none !important;
}

section[data-testid="stSidebar"] > div:first-child {
    padding-top: 1rem;
}

.main .block-container {
    padding-top: 1rem !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--navy) 0%, var(--navy-dark) 100%);
    border-right: 2px solid var(--gold);
}

[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--gold) !important;
}

/* Title styling */
.main-title {
    font-size: 2.8rem;
    font-weight: 700;
    background: linear-gradient(135deg, var(--gold) 0%, var(--gold-light) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
    text-align: center;
}

.subtitle {
    color: var(--gray);
    font-size: 1.1rem;
    text-align: center;
    margin-bottom: 2rem;
}

/* Gold accent cards */
.gold-card {
    background: linear-gradient(135deg, rgba(212, 175, 55, 0.1), rgba(212, 175, 55, 0.05));
    border: 1px solid var(--gold);
    border-radius: 12px;
    padding: 1rem;
    margin: 0.5rem 0;
}

/* Status indicator */
.status-badge {
    display: inline-flex;
    align-items: center;
    padding: 0.25rem 0.75rem;
    border-radius: 20px;
    font-size: 0.85rem;
    font-weight: 500;
}

.status-online {
    background: rgba(34, 197, 94, 0.2);
    color: #22C55E;
    border: 1px solid #22C55E;
}

/* Chat messages */
.stChatMessage {
    background: rgba(255, 255, 255, 0.05) !important;
    border-radius: 12px !important;
}

/* Source citation */
.source-tag {
    display: inline-block;
    background: var(--gold);
    color: var(--navy-dark);
    padding: 0.2rem 0.5rem;
    border-radius: 4px;
    font-size: 0.75rem;
    font-weight: 600;
    margin: 0.2rem;
}

/* Source citation in chat - gold colored text */
.source-citation {
    color: #D4AF37;
    font-weight: 600;
    font-style: italic;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--gold), var(--gold-light)) !important;
    color: var(--navy-dark) !important;
    border: none !important;
    font-weight: 600 !important;
    transition: all 0.3s ease !important;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(212, 175, 55, 0.4);
}

/* Input fields */
.stTextInput input, .stTextArea textarea {
    background: rgba(255, 255, 255, 0.1) !important;
    border: 1px solid var(--gold) !important;
    color: var(--white) !important;
}

/* Tabs */
.stTabs [aria-selected="true"] {
    color: var(--gold) !important;
    border-bottom: 2px solid var(--gold) !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: rgba(212, 175, 55, 0.1) !important;
    border: 1px solid var(--gold) !important;
}

/* Metrics */
.stMetric {
    background: rgba(212, 175, 55, 0.1);
    border: 1px solid var(--gold);
    border-radius: 10px;
    padding: 1rem;
}

.stMetric label {
    color: var(--gold) !important;
}

/* Confidence colors */
.confidence-high { color: #22C55E; font-weight: 600; }
.confidence-medium { color: #F59E0B; font-weight: 600; }
.confidence-low { color: #EF4444; font-weight: 600; }

.response-time { font-size: 0.75rem; color: #64748B; }

/* Scrollbar */
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: var(--navy-dark);
}

::-webkit-scrollbar-thumb {
    background: var(--gold);
    border-radius: 4px;
}
</style>
""", unsafe_allow_html=True)


def send_chat(question: str, history: list) -> dict:
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={
                "question": question,
                "history": [{"role": m["role"], "content": m["content"]} for m in history[-6:]]
            },
            timeout=120
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {"answer": f"Error: {response.text}", "sources": []}
    except requests.exceptions.ConnectionError:
        return {"answer": "⚠️ Cannot connect to backend. Please ensure the API is running on port 8000.", "sources": []}
    except Exception as e:
        return {"answer": f"Error: {str(e)}", "sources": []}


def transcribe_audio(audio_bytes: bytes, filename: str = "recording.webm") -> str:
    try:
        ext = filename.split('.')[-1].lower() if '.' in filename else 'webm'
        mime_types = {
            'mp3': 'audio/mpeg',
            'wav': 'audio/wav',
            'webm': 'audio/webm',
            'm4a': 'audio/m4a',
            'ogg': 'audio/ogg',
            'aac': 'audio/aac',
            'flac': 'audio/flac',
            'mp4': 'audio/mp4',
            'mpeg': 'audio/mpeg'
        }
        mime_type = mime_types.get(ext, 'audio/mpeg')
        
        files = {"audio": (filename, audio_bytes, mime_type)}
        response = requests.post(f"{API_URL}/transcribe", files=files, timeout=120)
        if response.status_code == 200:
            return response.json().get("text", "")
        else:
            return f"Transcription error: {response.text}"
    except Exception as e:
        return f"Transcription error: {str(e)}"


def extract_ocr(image_bytes: bytes, filename: str) -> str:
    try:
        files = {"image": (filename, image_bytes, "image/png")}
        response = requests.post(f"{API_URL}/ocr", files=files, timeout=30)
        if response.status_code == 200:
            return response.json().get("text", "")
        else:
            return f"OCR error: {response.text}"
    except Exception as e:
        return f"OCR error: {str(e)}"


def get_kb_status() -> dict:
    try:
        response = requests.get(f"{API_URL}/knowledge-base/status", timeout=10)
        if response.status_code == 200:
            return response.json()
        return {"status": "error", "indexed_files": []}
    except:
        return {"status": "offline", "indexed_files": []}


def get_confidence_color(confidence: str) -> str:
    colors = {"high": "#22C55E", "medium": "#F59E0B", "low": "#EF4444"}
    return colors.get(confidence, "#64748B")

def format_response_time(ms: float) -> str:
    if ms < 1000:
        return f"{ms:.0f}ms"
    return f"{ms/1000:.1f}s"


def format_sources_in_text(text: str) -> str:
    import re
    pattern = r'\[Source:\s*([^\]]+)\]'
    
    def replace_source(match):
        source_name = match.group(1).strip()
        return f'<span class="source-citation">[Source: {source_name}]</span>'
    
    formatted = re.sub(pattern, replace_source, text)
    return formatted


with st.sidebar:
    st.markdown("## 🧠 AI Copilot")
    st.markdown("---")
    
    page = st.radio(
        "Navigation",
        ["💬 Chat", "📁 Documents", "📊 Analytics"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    
    st.markdown("### 📤 Upload Files")
    st.caption("Upload documents, images, or audio files")
    
    uploaded_files = st.file_uploader(
        "Drop files here",
        type=["pdf", "docx", "txt", "csv", 
              "png", "jpg", "jpeg", "gif", "bmp", "webp", "tiff", "heic",
              "mp3", "wav", "webm", "m4a", "ogg", "aac", "flac", "mp4", "mpeg"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        help="Images: PNG, JPG, HEIC, GIF | Audio: MP3, WAV, M4A | Docs: PDF, TXT, DOCX"
    )

    if uploaded_files:
        for file in uploaded_files:
            ext = file.name.split('.')[-1].lower() if '.' in file.name else ''
            
            if ext in ['mp3', 'wav', 'webm', 'm4a', 'ogg', 'aac', 'flac', 'mp4', 'mpeg']:
                st.caption(f"🎵 {file.name}")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"🎤 → Query", key=f"trans_{file.name}", use_container_width=True, help="Transcribe for immediate query"):
                        with st.spinner("Transcribing audio..."):
                            file.seek(0)
                            audio_bytes = file.read()
                            transcribed = transcribe_audio(audio_bytes, file.name)
                            if transcribed and "error" not in transcribed.lower():
                                st.session_state.pending_voice_text = transcribed
                                st.success(f"✓ Ready for query!")
                                st.info(f'"{transcribed[:80]}..."' if len(transcribed) > 80 else f'"{transcribed}"')
                            else:
                                st.error(transcribed)
                with col2:
                    if st.button(f"📥 Index to KB", key=f"idx_audio_{file.name}", use_container_width=True, help="Add to knowledge base"):
                        with st.spinner("Transcribing & indexing..."):
                            file.seek(0)
                            audio_bytes = file.read()
                            transcribed = transcribe_audio(audio_bytes, file.name)
                            if transcribed and "error" not in transcribed.lower():
                                try:
                                    r = requests.post(
                                        f"{API_URL}/knowledge-base/index-text",
                                        json={"text": transcribed, "source_name": file.name},
                                        timeout=60
                                    )
                                    if r.status_code == 200:
                                        result = r.json()
                                        st.success(f"✓ Indexed! ({result.get('chunks', 0)} chunks)")
                                        st.rerun()
                                    else:
                                        st.error(f"Failed: {r.text}")
                                except Exception as e:
                                    st.error(f"Error: {e}")
                            else:
                                st.error(transcribed)
            
            elif ext in ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'tiff', 'heic']:
                st.caption(f"🖼️ {file.name}")
                try:
                    st.image(file, width=150)
                except:
                    st.caption("(Preview not available)")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"🔍 OCR → Query", key=f"ocr_{file.name}", use_container_width=True, help="Extract text for immediate query"):
                        with st.spinner("Extracting text..."):
                            file.seek(0)
                            image_bytes = file.read()
                            ocr_text = extract_ocr(image_bytes, file.name)
                            if ocr_text and "error" not in ocr_text.lower() and "No text detected" not in ocr_text:
                                st.session_state.pending_ocr_text = ocr_text
                                st.success("✓ Ready for query!")
                                st.text_area("Extracted:", ocr_text[:200], height=60, disabled=True)
                            else:
                                st.error(f"OCR failed: {ocr_text}")
                
                with col2:
                    if st.button(f"📥 Index to KB", key=f"idx_{file.name}", use_container_width=True, help="Add to knowledge base"):
                        with st.spinner("Indexing image..."):
                            file.seek(0)
                            image_bytes = file.read()
                            try:
                                files = {"image": (file.name, image_bytes, f"image/{ext}")}
                                r = requests.post(f"{API_URL}/knowledge-base/index-image", files=files, timeout=60)
                                if r.status_code == 200:
                                    result = r.json()
                                    st.success(f"✓ Indexed! ({result.get('chunks', 0)} chunks)")
                                    st.caption(f"Text: {result.get('extracted_text', '')[:100]}...")
                                    st.rerun()
                                else:
                                    st.error(f"Failed: {r.text}")
                            except Exception as e:
                                st.error(f"Error: {e}")
            
            else:
                st.caption(f"📄 {file.name}")

    doc_files = [f for f in (uploaded_files or []) if f.name.split('.')[-1].lower() in ['pdf', 'docx', 'txt', 'csv']]
    if doc_files:
        if st.button("📥 Index Documents to KB", use_container_width=True, type="primary"):
            progress_bar = st.progress(0.0)
            success_count = 0
            
            for i, file in enumerate(doc_files):
                try:
                    files = {"file": (file.name, file, file.type)}
                    r = requests.post(f"{API_URL}/knowledge-base/upload", files=files, timeout=120)
                    if r.status_code != 200:
                        r = requests.post(f"{API_URL}/upload", files=files, timeout=120)
                    
                    if r.status_code == 200:
                        result = r.json()
                        chunks = result.get('chunks_indexed', result.get('chunks', 0))
                        st.toast(f"✅ {file.name}", icon="✅")
                        success_count += 1
                    else:
                        st.toast(f"❌ {file.name}", icon="❌")
                except Exception as e:
                    st.toast(f"❌ {file.name}", icon="❌")
                progress_bar.progress((i + 1) / len(doc_files))
            
            progress_bar.empty()
            if success_count > 0:
                st.success(f"Indexed {success_count} document(s)")
                st.rerun()
    
    st.markdown("---")
    
    if st.session_state.pending_voice_text:
        st.info(f"🎤 **Voice ready:** {st.session_state.pending_voice_text[:60]}...")
        if st.button("❌ Clear voice", key="clear_voice"):
            st.session_state.pending_voice_text = ""
            st.rerun()
    
    if st.session_state.pending_ocr_text:
        st.info(f"🖼️ **OCR ready:** {st.session_state.pending_ocr_text[:60]}...")
        if st.button("❌ Clear OCR", key="clear_ocr"):
            st.session_state.pending_ocr_text = ""
            st.rerun()
    
    st.markdown("---")
    
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat_history = []
        st.session_state.pending_voice_text = ""
        st.session_state.pending_ocr_text = ""
        st.rerun()
    
    st.markdown("---")
    st.markdown("##### 💡 Sample Questions")
    st.markdown("""
    - What is the refund policy?
    - How many days of annual leave?
    - How do I reset my password?
    - What are the system requirements?
    """)


if page == "💬 Chat":
    st.markdown('<div class="main-title">Knowledge Base Assistant 🧠</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Ask questions about company policies, products, and support procedures</div>', unsafe_allow_html=True)
    
    if st.session_state.pending_voice_text or st.session_state.pending_ocr_text:
        with st.container():
            cols = st.columns([1, 1, 1])
            if st.session_state.pending_voice_text:
                with cols[0]:
                    st.success(f"🎤 Voice: {st.session_state.pending_voice_text[:40]}...")
            if st.session_state.pending_ocr_text:
                with cols[1]:
                    st.success(f"🖼️ OCR: {st.session_state.pending_ocr_text[:40]}...")
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "user":
                st.write(msg["content"])
                # Show input method badges
                if msg.get("input_type"):
                    badges = []
                    if "voice" in msg["input_type"]:
                        badges.append("🎤 Voice")
                    if "image" in msg["input_type"]:
                        badges.append("🖼️ Image")
                    if "text" in msg["input_type"]:
                        badges.append("⌨️ Text")
                    if badges:
                        st.caption(" | ".join(badges))
            else:
                response_tabs = st.tabs(["💡 Answer", "📚 Sources", "ℹ️ Details"])
                
                with response_tabs[0]:
                    formatted_answer = format_sources_in_text(msg.get("content", ""))
                    st.markdown(formatted_answer, unsafe_allow_html=True)
                    
                    confidence = msg.get("confidence", "medium")
                    conf_color = get_confidence_color(confidence)
                    response_time = msg.get("response_time_ms", 0)
                    
                    col1, col2 = st.columns([1, 1])
                    with col1:
                        st.markdown(f"**Confidence:** <span style='color:{conf_color}'>{confidence.upper()}</span>", unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"<span class='response-time'>⏱️ {format_response_time(response_time)}</span>", unsafe_allow_html=True)
                
                with response_tabs[1]:
                    sources = msg.get("sources", [])
                    if sources:
                        for src in sources:
                            filename = src.get('filename', src.get('file_type_icon', '📄') + ' Unknown')
                            score = src.get('relevance_score', 0)
                            with st.expander(f"📄 {filename} | Relevance: {score:.2f}"):
                                content = src.get("content", src.get("page_content", ""))
                                if src.get("highlight"):
                                    st.info(f"**Key Excerpt:** {src['highlight']}")
                                st.code(content[:500] if content else "No content", language="text")
                    else:
                        st.info("No sources cited for this response")
                
                with response_tabs[2]:
                    st.json({
                        "response_time_ms": msg.get("response_time_ms", 0),
                        "confidence": msg.get("confidence", "unknown"),
                        "sources_count": len(msg.get("sources", []))
                    })

    st.markdown("---")
    
    voice_col1, voice_col2 = st.columns([1, 4])
    with voice_col1:
        st.markdown("**🎤 Voice:**")
    with voice_col2:
        voice_input = st.audio_input("Record", key=f"main_voice_{st.session_state.voice_key}", label_visibility="collapsed")
        if voice_input:
            with st.spinner("Transcribing..."):
                audio_bytes = voice_input.read()
                transcribed = transcribe_audio(audio_bytes, "recording.webm")
                if transcribed and "error" not in transcribed.lower():
                    st.session_state.pending_voice_text = transcribed
                    st.session_state.voice_key += 1
                    st.rerun()
                else:
                    st.error(f"Transcription failed: {transcribed}")
    
    prompt = st.chat_input("Type your question or use 🎤 voice above...")

    if prompt or st.session_state.pending_voice_text or st.session_state.pending_ocr_text:
        combined_query_parts = []
        input_types = []
        
        if st.session_state.pending_voice_text:
            combined_query_parts.append(st.session_state.pending_voice_text)
            input_types.append("voice")
        
        if st.session_state.pending_ocr_text:
            combined_query_parts.append(f"[From image: {st.session_state.pending_ocr_text}]")
            input_types.append("image")
        
        if prompt:
            combined_query_parts.append(prompt)
            input_types.append("text")
        
        if combined_query_parts:
            combined_query = " ".join(combined_query_parts)
            
            st.session_state.pending_voice_text = ""
            st.session_state.pending_ocr_text = ""
            
            st.session_state.messages.append({
                "role": "user", 
                "content": combined_query,
                "input_type": input_types
            })
            st.session_state.chat_history.append({"role": "user", "content": combined_query})

            with st.chat_message("user"):
                st.write(combined_query)

            with st.chat_message("assistant"):
                with st.spinner("Searching knowledge base..."):
                    data = send_chat(combined_query, st.session_state.chat_history)

                    assistant_msg = {
                        "role": "assistant",
                        "content": data.get("answer", "No answer generated."),
                        "sources": data.get("sources", []),
                        "confidence": data.get("confidence", "medium"),
                        "response_time_ms": data.get("response_time_ms", 0)
                    }
                    
                    st.session_state.messages.append(assistant_msg)
                    st.session_state.chat_history.append({
                        "role": "assistant", 
                        "content": data.get("answer", "")[:500]
                    })
                    
                    st.rerun()


elif page == "📁 Documents":
    st.markdown('<div class="main-title">Document Manager 📁</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">View and manage indexed knowledge base documents</div>', unsafe_allow_html=True)
    
    kb_status = get_kb_status()
    
    col1, col2 = st.columns([3, 1])
    with col1:
        if kb_status.get("status") == "ready":
            st.markdown('<span class="status-badge status-online">● Knowledge Base Online</span>', unsafe_allow_html=True)
        else:
            st.warning("⚠️ Knowledge Base Status Unknown")
    with col2:
        if st.button("🔄 Refresh"):
            st.rerun()
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📄 Total Files", kb_status.get("total_files", 0))
    with col2:
        st.metric("📊 Total Chunks", kb_status.get("total_chunks", 0))
    with col3:
        st.metric("📚 Status", kb_status.get("status", "unknown").upper())
    
    st.markdown("---")
    
    st.markdown("### 📚 Indexed Documents")
    
    indexed_files = kb_status.get("indexed_files", [])
    
    if indexed_files:
        for i, filename in enumerate(indexed_files):
            col1, col2, col3 = st.columns([0.5, 4, 1])
            
            ext = filename.split('.')[-1].lower() if '.' in filename else ''
            icons = {
                # Documents
                'pdf': '📕', 'docx': '📘', 'txt': '📄', 'csv': '📊', 'doc': '📘',
                # Images
                'png': '🖼️', 'jpg': '🖼️', 'jpeg': '🖼️', 'gif': '🖼️', 
                'bmp': '🖼️', 'webp': '🖼️', 'tiff': '🖼️', 'heic': '🖼️',
                # Audio
                'mp3': '🎵', 'wav': '🎵', 'ogg': '🎵', 'm4a': '🎵', 
                'aac': '🎵', 'flac': '🎵', 'webm': '🎵'
            }
            icon = icons.get(ext, '📄')
            
            with col1:
                st.markdown(f"### {icon}")
            
            with col2:
                st.markdown(f"**{filename}**")
                st.caption(f"Type: {ext.upper() if ext else 'Unknown'}")
            
            with col3:
                pass
            
            st.markdown("---")
    else:
        st.info("📭 No documents indexed yet. Upload documents using the sidebar.")
    
    try:
        res = requests.get(f"{API_URL}/documents", timeout=10)
        if res.status_code == 200:
            data = res.json()
            documents = data.get("documents", [])
            
            if documents and not indexed_files:
                st.markdown("### 📚 Legacy Documents")
                for doc in documents:
                    col1, col2, col3, col4 = st.columns([0.5, 3, 1, 1])
                    
                    with col1:
                        st.markdown(f"### {doc.get('icon', '📄')}")
                    
                    with col2:
                        st.markdown(f"**{doc.get('filename', 'Unknown')}**")
                        st.caption(f"Entity: {doc.get('entity', 'N/A')} | Chunks: {doc.get('chunks_count', 0)}")
                    
                    with col3:
                        upload_date = doc.get('upload_date', '')
                        if upload_date:
                            try:
                                dt = datetime.fromisoformat(upload_date)
                                st.caption(dt.strftime("%b %d, %Y"))
                            except:
                                st.caption("N/A")
                    
                    with col4:
                        if st.button("🗑️", key=f"del_{doc.get('file_id', i)}"):
                            try:
                                del_res = requests.delete(f"{API_URL}/documents/{doc.get('file_id')}", timeout=30)
                                if del_res.status_code == 200:
                                    st.success("Deleted!")
                                    st.rerun()
                                else:
                                    st.error("Failed to delete")
                            except Exception as e:
                                st.error(f"Error: {e}")
                    
                    st.markdown("---")
    except:
        pass


elif page == "📊 Analytics":
    st.markdown('<div class="main-title">Analytics Dashboard 📊</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Monitor usage and performance metrics</div>', unsafe_allow_html=True)
    
    try:
        res = requests.get(f"{API_URL}/analytics", timeout=30)
        if res.status_code == 200:
            analytics = res.json()
            
            # Metrics Row - just 2 columns
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    label="📊 Total Queries",
                    value=analytics.get("total_queries", 0)
                )
            
            with col2:
                avg_time = analytics.get("avg_response_time_ms", 0)
                st.metric(
                    label="⏱️ Avg Response Time",
                    value=f"{avg_time:.0f}ms"
                )
            
            st.markdown("---")
            
            st.markdown("### 📝 Recent Queries")
            recent = analytics.get("recent_queries", [])
            
            if recent:
                for q in reversed(recent[-10:]):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"**{q.get('query', 'N/A')[:100]}**")
                    with col2:
                        st.caption(f"{q.get('response_time_ms', 0):.0f}ms")
            else:
                st.info("No queries logged yet. Start asking questions!")
                
        else:
            st.error("Failed to fetch analytics")
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to backend. Please ensure the API server is running.")
    except Exception as e:
        st.error(f"Error: {e}")


st.markdown("---")
st.markdown(
    '<p style="text-align: center; color: #64748B; font-size: 0.85rem;">'
    '🧠 Customer Service Copilot | Powered by Groq + LangChain'
    '</p>',
    unsafe_allow_html=True
)
