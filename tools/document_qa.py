"""Tool 4: Document Q&A — RAG over trade documents (Letter of Credit, customs docs)."""
import os
from langchain_core.tools import tool
from langchain_core.documents import Document

# Load documents at module level
_DOCUMENTS = []
_BM25_INDEX = None

def _load_documents():
    """Load and index trade documents."""
    global _DOCUMENTS, _BM25_INDEX
    docs = []
    
    # Load Letter of Credit
    lc_path = os.path.join(os.path.dirname(__file__), "../data/letter_of_credit.txt")
    try:
        with open(lc_path, "r") as f:
            content = f.read()
        # Chunk into paragraphs
        chunks = [c.strip() for c in content.split("\n\n") if c.strip()]
        for i, chunk in enumerate(chunks):
            docs.append(Document(
                page_content=chunk,
                metadata={"source": "letter_of_credit", "chunk_id": i}
            ))
    except FileNotFoundError:
        docs.append(Document(
            page_content="Letter of Credit LC-2026-LEC-0047 for steel shipment from Baosteel, Shanghai to Felixstowe. Amount USD 2,750,000. CIF Incoterms.",
            metadata={"source": "letter_of_credit", "chunk_id": 0}
        ))
    
    _DOCUMENTS = docs
    
    # Build BM25 index
    try:
        from rank_bm25 import BM25Okapi
        tokenized = [doc.page_content.lower().split() for doc in docs]
        _BM25_INDEX = BM25Okapi(tokenized)
    except ImportError:
        _BM25_INDEX = None
    
    return docs


def _retrieve(query: str, top_k: int = 3) -> list:
    """BM25 retrieval over documents."""
    global _DOCUMENTS, _BM25_INDEX
    if not _DOCUMENTS:
        _load_documents()
    
    if _BM25_INDEX is not None:
        from rank_bm25 import BM25Okapi
        scores = _BM25_INDEX.get_scores(query.lower().split())
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [_DOCUMENTS[i] for i in top_indices if scores[i] > 0]
    
    # Fallback: keyword search
    query_words = set(query.lower().split())
    scored = []
    for doc in _DOCUMENTS:
        doc_words = set(doc.page_content.lower().split())
        score = len(query_words & doc_words)
        if score > 0:
            scored.append((score, doc))
    scored.sort(reverse=True)
    return [doc for _, doc in scored[:top_k]]


@tool  
def document_qa_tool(query: str) -> str:
    """
    Answer questions about trade documents including Letters of Credit,
    customs declarations, compliance requirements, and shipping terms.
    
    Use for queries like:
    - "What documents are required for the letter of credit?"
    - "What are the compliance requirements for steel imports?"
    - "What is the expiry date of LC-2026-LEC-0047?"
    - "Are partial shipments allowed?"
    - "What Incoterms apply to this shipment?"
    
    Input: a question about trade documents.
    """
    if not _DOCUMENTS:
        _load_documents()
    
    relevant_chunks = _retrieve(query, top_k=3)
    
    if not relevant_chunks:
        return "No relevant information found in trade documents for this query."
    
    context = "\n\n---\n\n".join([
        f"[{doc.metadata.get('source', 'document')}]\n{doc.page_content}"
        for doc in relevant_chunks
    ])
    
    return f"Relevant information from trade documents:\n\n{context}"


# Pre-load on import
_load_documents()
