import os
import re
import shutil
from typing import List, Dict, Any, Optional
from datetime import datetime

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

import pytesseract
from PIL import Image
from io import BytesIO

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors


def extract_entity(text: str, filename: str) -> str:
    if text:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        
        if lines:
            first_line = lines[0]
            if 2 <= len(first_line.split()) <= 4:
                return _normalize_entity(first_line)
        
        for line in lines[:15]:
            match = re.search(r"(name\s*[:\-]\s*)([A-Za-z ]+)", line, re.I)
            if match:
                return _normalize_entity(match.group(2))
        
        name_pattern = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b")
        for line in lines[:20]:
            match = name_pattern.search(line)
            if match:
                return _normalize_entity(match.group(1))
    
    base = os.path.splitext(filename)[0]
    return _normalize_entity(base)


def _normalize_entity(text: str) -> str:
    text = re.sub(r"[^a-zA-Z ]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


class KnowledgeBase:
    
    def __init__(
        self,
        knowledge_base_dir: str = "knowledge_base",
        vector_db_dir: str = "storage/chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2"
    ):
        self.knowledge_base_dir = knowledge_base_dir
        self.vector_db_dir = vector_db_dir
        
        os.makedirs(knowledge_base_dir, exist_ok=True)
        os.makedirs(vector_db_dir, exist_ok=True)
        
        print("🔄 Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        
        self.vector_db = Chroma(
            persist_directory=vector_db_dir,
            embedding_function=self.embeddings,
            collection_name="knowledge_base"
        )
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        self._auto_seed_if_empty()
    
    def _auto_seed_if_empty(self):
        files_in_kb = [f for f in os.listdir(self.knowledge_base_dir) 
                       if f.endswith(('.pdf', '.txt', '.docx'))]
        
        existing_docs = self.vector_db.get()
        has_vectors = existing_docs and len(existing_docs.get("ids", [])) > 0
        
        if not files_in_kb or not has_vectors:
            print("📚 Knowledge base is empty. Auto-seeding with sample company documents...")
            self._generate_mock_documents()
            self._index_all_documents()
            print("✅ Auto-seeding complete!")
        else:
            print(f"✅ Knowledge base loaded with {len(files_in_kb)} document(s)")
    
    def _generate_mock_documents(self):
        self._create_employee_handbook_pdf()
        self._create_product_faq_pdf()
        self._create_support_guide_pdf()
        print("📄 Generated 3 sample PDF documents")
    
    def _create_employee_handbook_pdf(self):
        filepath = os.path.join(self.knowledge_base_dir, "employee_handbook.pdf")
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.HexColor('#1E3A5F')
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.HexColor('#2E7D32')
        )
        
        story = []
        
        # Title
        story.append(Paragraph("Employee Handbook", title_style))
        story.append(Paragraph("Version 2.0 | Effective: January 2025", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Company Overview
        story.append(Paragraph("1. COMPANY OVERVIEW", heading_style))
        story.append(Paragraph("""
        Welcome to our company! We are committed to creating an inclusive and productive 
        work environment. This handbook outlines our policies, procedures, and expectations
        for all employees.
        """, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Working Hours
        story.append(Paragraph("2. WORKING HOURS", heading_style))
        story.append(Paragraph("""
        <b>Standard Hours:</b><br/>
        • Monday to Friday: 9:00 AM - 6:00 PM<br/>
        • Lunch break: 12:00 PM - 1:00 PM<br/>
        • Flexible start time: Between 8:00 AM and 10:00 AM<br/><br/>
        
        <b>Remote Work:</b><br/>
        • Employees may work remotely up to 2 days per week<br/>
        • Remote work requests must be approved by your manager<br/>
        • Core collaboration hours: 10:00 AM - 4:00 PM
        """, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Leave Policy
        story.append(Paragraph("3. LEAVE POLICY", heading_style))
        story.append(Paragraph("""
        <b>Annual Leave:</b><br/>
        • 20 days paid annual leave per year<br/>
        • Unused leave can be carried forward (max 5 days)<br/>
        • Minimum 2 weeks notice for leave requests<br/><br/>
        
        <b>Sick Leave:</b><br/>
        • 10 days paid sick leave per year<br/>
        • Medical certificate required for 3+ consecutive days<br/><br/>
        
        <b>Other Leave:</b><br/>
        • Parental leave: 12 weeks paid<br/>
        • Bereavement leave: 5 days paid<br/>
        • Jury duty: Paid as required
        """, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Benefits
        story.append(Paragraph("4. BENEFITS", heading_style))
        story.append(Paragraph("""
        <b>Health & Wellness:</b><br/>
        • Comprehensive health insurance<br/>
        • Dental and vision coverage<br/>
        • Mental health support program<br/>
        • Gym membership subsidy: $50/month<br/><br/>
        
        <b>Professional Development:</b><br/>
        • Annual learning budget: $1,500<br/>
        • Conference attendance support<br/>
        • Internal mentorship program
        """, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Contact
        story.append(Paragraph("5. HR CONTACT", heading_style))
        story.append(Paragraph("""
        <b>Human Resources Department:</b><br/>
        • Email: hr@company.com<br/>
        • Phone: (555) 123-4567<br/>
        • Office: Building A, 2nd Floor<br/><br/>
        
        For urgent matters outside business hours, contact the HR emergency line.
        """, styles['Normal']))
        
        doc.build(story)
    
    def _create_product_faq_pdf(self):
        filepath = os.path.join(self.knowledge_base_dir, "product_faq.pdf")
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=20,
            textColor=colors.HexColor('#1E3A5F')
        )
        
        q_style = ParagraphStyle(
            'Question',
            parent=styles['Normal'],
            fontSize=11,
            fontName='Helvetica-Bold',
            textColor=colors.HexColor('#2E7D32'),
            spaceAfter=6
        )
        
        story = []
        story.append(Paragraph("Product & Service FAQ", title_style))
        story.append(Spacer(1, 15))
        
        faqs = [
            ("Q: How do I create an account?",
             "A: Visit our website and click 'Sign Up'. You'll need to provide your email, create a password, and verify your email address. The process takes about 2 minutes."),
            
            ("Q: What payment methods do you accept?",
             "A: We accept credit cards (Visa, MasterCard, Amex), debit cards, PayPal, and bank transfers. Payment processing typically takes 1-2 business days."),
            
            ("Q: How do I reset my password?",
             "A: Click 'Forgot Password' on the login page, enter your email, and we'll send you a reset link. The link expires in 24 hours."),
            
            ("Q: What is your refund policy?",
             "A: We offer a 30-day money-back guarantee on all products. To request a refund, contact support with your order number. Refunds are processed within 5-7 business days."),
            
            ("Q: How do I contact customer support?",
             "A: You can reach us via: Email (support@company.com), Live Chat (24/7), or Phone ((555) 123-4567, Mon-Fri 9AM-6PM EST)."),
            
            ("Q: Do you offer discounts for bulk orders?",
             "A: Yes! Orders of 10+ items receive 10% off, 25+ items receive 15% off, and 50+ items receive 20% off. Contact sales for custom enterprise pricing."),
            
            ("Q: How long does shipping take?",
             "A: Standard shipping: 5-7 business days. Express shipping: 2-3 business days. International shipping: 10-14 business days. Free shipping on orders over $50."),
            
            ("Q: Can I track my order?",
             "A: Yes, once your order ships, you'll receive a tracking number via email. You can also track orders in your account dashboard under 'Order History'."),
            
            ("Q: Do you have a mobile app?",
             "A: Yes! Our app is available for iOS and Android. Download from the App Store or Google Play. The app includes all features of the website plus exclusive mobile offers."),
            
            ("Q: How do I update my account information?",
             "A: Log into your account, go to 'Settings' > 'Profile', and you can update your name, email, phone, and address. Changes take effect immediately.")
        ]
        
        for q, a in faqs:
            story.append(Paragraph(q, q_style))
            story.append(Paragraph(a, styles['Normal']))
            story.append(Spacer(1, 12))
        
        doc.build(story)
    
    def _create_support_guide_pdf(self):
        filepath = os.path.join(self.knowledge_base_dir, "support_guide.pdf")
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=20,
            textColor=colors.HexColor('#1E3A5F')
        )
        
        heading_style = ParagraphStyle(
            'Heading',
            parent=styles['Heading2'],
            fontSize=13,
            textColor=colors.HexColor('#2E7D32'),
            spaceAfter=10
        )
        
        story = []
        story.append(Paragraph("Customer Support Guide", title_style))
        story.append(Spacer(1, 10))
        
        story.append(Paragraph("COMMON ISSUE RESOLUTIONS", heading_style))
        
        issues = """
        <b>Issue: Account Verification Pending</b><br/>
        Resolution: Account verification typically takes 1-2 business days. If pending longer, 
        ask customer to re-upload clear photos of their ID. Ensure lighting is good and text is readable.<br/><br/>
        
        <b>Issue: Payment Not Processed</b><br/>
        Resolution: Payments process within 1-2 business days. Check: (1) Payment method is valid, 
        (2) Correct billing information, (3) Sufficient funds available. 
        If over 3 business days, escalate to finance team.<br/><br/>
        
        <b>Issue: Cannot Access Account</b><br/>
        Resolution: First try password reset via email. If email not accessible, verify identity 
        through security questions. For compromised accounts, immediately disable and investigate.<br/><br/>
        
        <b>Issue: Product/Service Not Working</b><br/>
        Resolution: (1) Verify subscription/purchase is active, (2) Check for service outages, 
        (3) Clear cache/cookies, (4) Try different browser/device. Collect error details for tech team if needed.<br/><br/>
        
        <b>Issue: App Crash / Performance</b><br/>
        Resolution: (1) Update to latest app version, (2) Clear cache, (3) Ensure stable 
        internet connection, (4) Restart device. If persists, collect device model, OS version, 
        and steps to reproduce, then escalate to tech team.<br/><br/>
        
        <b>Issue: Suspicious Activity Alert</b><br/>
        Resolution: If customer did not initiate the activity, immediately: (1) Advise to 
        change password, (2) Enable 2FA if not active, (3) Check linked devices and remove 
        unknown ones, (4) Escalate to security team for investigation.
        """
        
        story.append(Paragraph(issues, styles['Normal']))
        story.append(Spacer(1, 15))
        
        story.append(Paragraph("REFUND POLICY", heading_style))
        story.append(Paragraph("""
        • Digital products: Refund within 14 days if unused<br/>
        • Physical products: 30-day return policy, item must be in original condition<br/>
        • Subscriptions: Pro-rata refund if cancelled within 7 days, no refund after<br/>
        • Processing fees: Non-refundable<br/><br/>
        
        For refund requests, customer must submit through support with order/transaction ID 
        and reason. All refunds processed to original payment method within 5-7 business days.
        """, styles['Normal']))
        story.append(Spacer(1, 15))
        
        story.append(Paragraph("ESCALATION MATRIX", heading_style))
        escalation_data = [
            ['Issue Type', 'First Response', 'Escalation To', 'SLA'],
            ['General Inquiry', 'Support Agent', 'Team Lead', '24 hours'],
            ['Technical Bug', 'Support Agent', 'Tech Team', '48 hours'],
            ['Account Security', 'Immediate Flag', 'Security Team', '4 hours'],
            ['Billing Dispute', 'Support Agent', 'Finance Team', '3 business days'],
            ['Legal/Compliance', 'Team Lead', 'Legal Team', '24 hours'],
        ]
        
        table = Table(escalation_data, colWidths=[1.5*inch, 1.2*inch, 1.2*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A5F')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F5F5F5')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#2E7D32')),
        ]))
        story.append(table)
        
        doc.build(story)
    
    def _index_all_documents(self):
        for filename in os.listdir(self.knowledge_base_dir):
            filepath = os.path.join(self.knowledge_base_dir, filename)
            
            if filename.endswith('.pdf'):
                self._index_pdf(filepath, filename)
            elif filename.endswith('.txt'):
                self._index_txt(filepath, filename)
        
        print(f"📊 Indexed documents into ChromaDB")
    
    def _index_pdf(self, filepath: str, filename: str):
        try:
            loader = PyPDFLoader(filepath)
            pages = loader.load()
            
            # Combine all text for entity extraction
            full_text = "\n".join([p.page_content for p in pages])
            entity = extract_entity(full_text, filename)
            print(f"    Entity detected: '{entity}'")
            
            # Add metadata including entity
            for page in pages:
                page.metadata["source"] = filename
                page.metadata["entity"] = entity
                page.metadata["indexed_at"] = datetime.now().isoformat()
            
            # Split into chunks
            chunks = self.text_splitter.split_documents(pages)
            
            # Add to vector store
            self.vector_db.add_documents(chunks)
            print(f"  ✓ Indexed: {filename} ({len(chunks)} chunks)")
            
        except Exception as e:
            print(f"  ✗ Error indexing {filename}: {e}")
    
    def _index_txt(self, filepath: str, filename: str):
        try:
            loader = TextLoader(filepath, encoding='utf-8')
            docs = loader.load()
            
            # Extract entity from full text
            full_text = "\n".join([d.page_content for d in docs])
            entity = extract_entity(full_text, filename)
            print(f"    Entity detected: '{entity}'")
            
            for doc in docs:
                doc.metadata["source"] = filename
                doc.metadata["entity"] = entity
                doc.metadata["indexed_at"] = datetime.now().isoformat()
            
            chunks = self.text_splitter.split_documents(docs)
            self.vector_db.add_documents(chunks)
            print(f"  ✓ Indexed: {filename} ({len(chunks)} chunks)")
            
        except Exception as e:
            print(f"  ✗ Error indexing {filename}: {e}")
    
    def add_document(self, file_path: str, filename: str) -> Dict[str, Any]:
        dest_path = os.path.join(self.knowledge_base_dir, filename)
        shutil.copy2(file_path, dest_path)
        
        # Index the document
        if filename.endswith('.pdf'):
            self._index_pdf(dest_path, filename)
        elif filename.endswith('.txt'):
            self._index_txt(dest_path, filename)
        else:
            return {"success": False, "error": "Unsupported file type"}
        
        return {"success": True, "filename": filename}
    
    def add_text_content(self, text: str, source_name: str) -> Dict[str, Any]:
        try:
            if not text or len(text.strip()) < 10:
                return {"success": False, "error": "Text too short to index"}
            
            # Extract entity for hybrid retrieval
            entity = extract_entity(text, source_name)
            print(f"    Entity detected: '{entity}'")
            
            # Create a document with metadata including entity
            doc = Document(
                page_content=text,
                metadata={
                    "source": source_name,
                    "entity": entity,
                    "indexed_at": datetime.now().isoformat(),
                    "content_type": "extracted_text"
                }
            )
            
            # Split into chunks
            chunks = self.text_splitter.split_documents([doc])
            
            # Add to vector store
            self.vector_db.add_documents(chunks)
            
            print(f"  ✓ Indexed text from: {source_name} ({len(chunks)} chunks)")
            
            return {"success": True, "source": source_name, "chunks": len(chunks), "entity": entity}
            
        except Exception as e:
            print(f"  ✗ Error indexing text from {source_name}: {e}")
            return {"success": False, "error": str(e)}
    
    def search(self, query: str, k: int = 5, target_entity=None) -> List[Dict[str, Any]]:
        raw_results = self.vector_db.similarity_search_with_relevance_scores(query, k=k*4)
        
        filtered_results = []
        matched_entity = None
        
        if target_entity:
            if isinstance(target_entity, list):
                original_targets = [t.lower().strip() for t in target_entity if t]
            else:
                original_targets = [target_entity.lower().strip()]
            fuzzy_targets = []
            for t in original_targets:
                fuzzy_match = self.fuzzy_match_entity(t)
                if fuzzy_match:
                    fuzzy_targets.append(fuzzy_match)
                    if fuzzy_match != t:
                        matched_entity = fuzzy_match
                else:
                    fuzzy_targets.append(t)
            
            targets = list(set(original_targets + fuzzy_targets))
            
            for doc, score in raw_results:
                doc_entity = doc.metadata.get("entity", "").lower()
                if any(t in doc_entity for t in targets):
                    filtered_results.append((doc, score))
                    continue
                
                doc_content = doc.page_content.lower()
                if any(t in doc_content for t in targets):
                    filtered_results.append((doc, score))
        else:
            filtered_results = raw_results
        
        search_results = []
        seen_content = set()
        
        for doc, score in filtered_results[:k]:
            content_hash = hash(doc.page_content[:200])
            if content_hash not in seen_content:
                seen_content.add(content_hash)
                result = {
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "Unknown"),
                    "entity": doc.metadata.get("entity", ""),
                    "score": round(score, 3),
                    "metadata": doc.metadata
                }
                if matched_entity and len(search_results) == 0:
                    result["suggested_entity"] = matched_entity
                search_results.append(result)
        
        entity_info = f" (target: {target_entity})"
        if matched_entity:
            entity_info += f" → fuzzy: {matched_entity}"
        elif not target_entity:
            entity_info = ""
        print(f"🔍 Hybrid Search: '{query[:40]}'{entity_info} → {len(search_results)} results")
        for r in search_results[:3]:
            print(f"   • {r['source']} [entity: {r.get('entity', 'N/A')}]: score={r['score']}")
        
        return search_results
    
    def get_indexed_files(self) -> List[str]:
        return [f for f in os.listdir(self.knowledge_base_dir) 
                if f.endswith(('.pdf', '.txt', '.docx'))]
    
    def get_all_indexed_sources(self) -> List[str]:
        try:
            all_docs = self.vector_db.get()
            if not all_docs or not all_docs.get("metadatas"):
                return []
            
            # Extract unique source names from metadata
            sources = set()
            for metadata in all_docs["metadatas"]:
                if metadata and "source" in metadata:
                    sources.add(metadata["source"])
            
            return sorted(list(sources))
        except Exception as e:
            print(f"Error getting indexed sources: {e}")
            return self.get_indexed_files()
    
    def get_all_entities(self) -> List[str]:
        try:
            all_docs = self.vector_db.get()
            if not all_docs or not all_docs.get("metadatas"):
                return []
            
            entities = set()
            for metadata in all_docs["metadatas"]:
                if metadata and "entity" in metadata:
                    entity = metadata["entity"]
                    if entity:
                        # Extract person names from entity strings
                        # e.g., "introduce yourself" might contain "jayesh" in content
                        entities.add(entity.lower())
                    for word in entity.lower().split():
                        if len(word) > 2 and word.isalpha():
                            entities.add(word)
            
            for i, metadata in enumerate(all_docs.get("metadatas", [])):
                if all_docs.get("documents") and i < len(all_docs["documents"]):
                    content = all_docs["documents"][i].lower()
                    import re
                    name_patterns = re.findall(r'(?:my name is|name is|i am|i\'m)\s+(\w+)', content)
                    for name in name_patterns:
                        if len(name) > 2:
                            entities.add(name.lower())
            
            return sorted(list(entities))
        except Exception as e:
            print(f"Error getting entities: {e}")
            return []
    
    def fuzzy_match_entity(self, query_entity: str, threshold: float = 0.6) -> Optional[str]:
        from difflib import SequenceMatcher
        
        if not query_entity:
            return None
            
        query = query_entity.lower().strip()
        all_entities = self.get_all_entities()
        
        if not all_entities:
            return None
        
        if query in all_entities:
            return query
        
        prefix_matches = [e for e in all_entities if e.startswith(query)]
        if prefix_matches:
            return prefix_matches[0]
        
        for entity in all_entities:
            if entity.startswith(query) or query in entity:
                return entity
        
        best_match = None
        best_score = 0
        
        for entity in all_entities:
            score = SequenceMatcher(None, query, entity).ratio()
            
            if len(query) >= 3 and query in entity:
                score = max(score, 0.8)
            
            if score > best_score and score >= threshold:
                best_score = score
                best_match = entity
        
        if best_match:
            print(f"  🔍 Fuzzy matched '{query_entity}' → '{best_match}' (score: {best_score:.2f})")
        
        return best_match
    
    def process_image(self, file_bytes: bytes) -> str:
        try:
            image = Image.open(BytesIO(file_bytes))
            
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            text = pytesseract.image_to_string(image, lang='eng+ind')
            
            return text.strip() if text else "No text detected in image."
            
        except Exception as e:
            return f"OCR Error: {str(e)}"
    
    def get_stats(self) -> Dict[str, Any]:
        all_sources = self.get_all_indexed_sources()
        all_docs = self.vector_db.get()
        
        return {
            "total_files": len(all_sources),
            "total_chunks": len(all_docs.get("ids", [])) if all_docs else 0,
            "files": all_sources
        }


_kb_instance = None

def get_knowledge_base() -> KnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase()
    return _kb_instance
