# PYQ Intelligence

Upload previous year question papers (PDFs) → search, predict, practice.

## Stack
- **LLM**: Groq `llama-3.3-70b-versatile`
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (local, free)
- **Vector Store**: ChromaDB (persistent, local)
- **PDF Loading**: LangChain `PyMuPDFLoader`
- **Splitting**: `RecursiveCharacterTextSplitter`
- **UI**: Streamlit

## Setup

```bash
# 1. Clone / navigate to project folder
cd pyq_rag

# 2. Create virtual environment
python -m venv venv

# 3. Activate
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run
streamlit run app.py
```

## Usage

1. Paste your **Groq API Key** in the sidebar (get one free at console.groq.com)
2. Upload one or more PYQ PDFs
3. Click **Process PDFs** — questions are extracted & indexed
4. Use the three tabs:
   - **Question Bank** — semantic search with subject/year/exam filters
   - **Exam Predictor** — topic frequency heatmap + likely topics
   - **Practice Mode** — random PYQ set or AI-generated questions

## Notes
- ChromaDB is stored in `data/chroma_db/` — persists across runs
- Use **Reset All** in sidebar to wipe the database
- Works for any subject — subject/year/exam_type are auto-extracted by LLM
