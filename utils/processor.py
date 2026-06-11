import re
import uuid
from pathlib import Path
from typing import List, Dict, Any

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage


CHROMA_PATH = str(Path(__file__).parent.parent / "data" / "chroma_db")
COLLECTION_NAME = "pyq_questions"

_embedder = None
_chroma_client = None
_collection = None


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def get_collection():
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
        _collection = _chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def reset_collection():
    global _chroma_client, _collection
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    _collection = None
    _chroma_client = None


def load_and_split_pdf(pdf_path: str) -> List[Any]:
    loader = PyMuPDFLoader(pdf_path)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ".", "?", "!"],
    )
    return splitter.split_documents(docs)


def extract_metadata_with_llm(text: str, groq_api_key: str) -> Dict:
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=groq_api_key,
        temperature=0,
    )
    system = (
        "You are a metadata extractor for university exam papers. "
        "Extract structured info from the text and return ONLY valid JSON, nothing else. "
        "JSON keys: subject (string), year (string like '2023-24'), "
        "exam_type (string: 'Midsem' or 'Endsem' or 'Unknown'), "
        "topics (list of strings), questions (list of strings). "
        "For questions, extract each distinct question as a separate string. "
        "If info is missing use 'Unknown'."
    )
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=f"Extract from this exam paper text:\n\n{text[:3000]}"),
    ]
    response = llm.invoke(messages)
    import json
    raw = response.content.strip()
    # strip markdown fences if present
    raw = re.sub(r"^```json\s*", "", raw)
    raw = re.sub(r"^```\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        return json.loads(raw)
    except Exception:
        return {
            "subject": "Unknown",
            "year": "Unknown",
            "exam_type": "Unknown",
            "topics": [],
            "questions": [],
        }


def process_and_index_pdf(pdf_path: str, groq_api_key: str) -> Dict:
    chunks = load_and_split_pdf(pdf_path)
    full_text = "\n".join([c.page_content for c in chunks])

    meta = extract_metadata_with_llm(full_text, groq_api_key)
    subject = meta.get("subject", "Unknown")
    year = meta.get("year", "Unknown")
    exam_type = meta.get("exam_type", "Unknown")
    topics = meta.get("topics", [])
    questions = meta.get("questions", [])

    embedder = get_embedder()
    collection = get_collection()

    # Index each extracted question
    if questions:
        embeddings = embedder.encode(questions).tolist()
        ids = [str(uuid.uuid4()) for _ in questions]
        metadatas = [
            {
                "subject": subject,
                "year": year,
                "exam_type": exam_type,
                "topics": ", ".join(topics),
                "source_file": Path(pdf_path).name,
            }
            for _ in questions
        ]
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=questions,
            metadatas=metadatas,
        )

    return {
        "subject": subject,
        "year": year,
        "exam_type": exam_type,
        "topics": topics,
        "questions_indexed": len(questions),
    }


def semantic_search(query: str, filters: Dict = None, top_k: int = 10) -> List[Dict]:
    collection = get_collection()
    embedder = get_embedder()

    query_embedding = embedder.encode([query]).tolist()[0]

    where = {}
    if filters:
        conditions = []
        for k, v in filters.items():
            if v and v != "All":
                conditions.append({k: {"$eq": v}})
        if len(conditions) == 1:
            where = conditions[0]
        elif len(conditions) > 1:
            where = {"$and": conditions}

    kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": min(top_k, max(collection.count(), 1)),
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    results = collection.query(**kwargs)

    output = []
    if results and results["documents"]:
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            output.append({"question": doc, "metadata": meta, "score": 1 - dist})
    return output


def get_all_questions() -> List[Dict]:
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return []
    results = collection.get(include=["documents", "metadatas"])
    output = []
    for doc, meta in zip(results["documents"], results["metadatas"]):
        output.append({"question": doc, "metadata": meta})
    return output


def get_filter_options() -> Dict:
    all_qs = get_all_questions()
    subjects = sorted(set(q["metadata"].get("subject", "") for q in all_qs if q["metadata"].get("subject")))
    years = sorted(set(q["metadata"].get("year", "") for q in all_qs if q["metadata"].get("year")), reverse=True)
    exam_types = sorted(set(q["metadata"].get("exam_type", "") for q in all_qs if q["metadata"].get("exam_type")))
    return {"subjects": subjects, "years": years, "exam_types": exam_types}


def get_topic_frequency() -> Dict:
    all_qs = get_all_questions()
    freq = {}
    for q in all_qs:
        topics_str = q["metadata"].get("topics", "")
        for t in topics_str.split(", "):
            t = t.strip()
            if t:
                freq[t] = freq.get(t, 0) + 1
    return dict(sorted(freq.items(), key=lambda x: x[1], reverse=True))


def generate_practice_questions(
    subject: str,
    exam_type: str,
    num: int,
    groq_api_key: str,
) -> List[str]:
    all_qs = get_all_questions()
    filtered = [
        q["question"]
        for q in all_qs
        if (subject == "All" or q["metadata"].get("subject") == subject)
        and (exam_type == "All" or q["metadata"].get("exam_type") == exam_type)
    ]

    sample_qs = filtered[:20] if len(filtered) > 20 else filtered
    context = "\n".join(f"- {q}" for q in sample_qs)

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=groq_api_key,
        temperature=0.7,
    )
    system = (
        "You are an exam question generator. Based on previous year questions, "
        f"generate exactly {num} new practice questions. "
        "Return ONLY a JSON array of strings (the questions). No preamble, no markdown."
    )
    prompt = f"Subject: {subject}\nExam Type: {exam_type}\n\nPrevious questions:\n{context}\n\nGenerate {num} new practice questions."
    response = llm.invoke([SystemMessage(content=system), HumanMessage(content=prompt)])

    import json
    raw = response.content.strip()
    raw = re.sub(r"^```json\s*", "", raw)
    raw = re.sub(r"^```\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        qs = json.loads(raw)
        return qs if isinstance(qs, list) else []
    except Exception:
        # fallback: split by newline
        lines = [l.strip("- •1234567890.) ").strip() for l in raw.split("\n") if len(l.strip()) > 10]
        return lines[:num]
