# KnowledgeGPT — AI Document Question Answering System

**KnowledgeGPT** is a full-stack Retrieval-Augmented Generation (RAG) web application that allows users to upload **PDF, DOCX, and TXT** documents and ask natural-language questions grounded in their uploaded content. It uses **LangChain**, **ChromaDB**, and **Google Gemini** (`gemini-4-hydrogen` + `gemini-embedding-001`) behind a modular **FastAPI** backend and a modern **React + TypeScript + Tailwind CSS** interface.

---

## Problem Statement

General-purpose AI chatbots rely on broad pretraining knowledge and often hallucinate or lack access to private reports, manuals, research papers, and internal documents. KnowledgeGPT solves this by indexing user-uploaded documents into persistent vector embeddings, retrieving the most relevant excerpts at query time, and instructing Google Gemini to synthesize concise, verifiable answers complete with clickable document and page citations.

---

## Features

- **Multi-Format Document Ingestion:** Upload `.pdf`, `.docx`, and `.txt` files via drag-and-drop, file picker, or the chat bar shortcut.
- **Validation & Safe Storage:** File extension, magic-byte signature, empty-document detection, file size limits, and automatic duplicate filename disambiguation.
- **Complete LangChain RAG Pipeline:**
  - Text extraction preserving 1-based PDF page metadata (`pypdf`, `python-docx`).
  - Configurable `RecursiveCharacterTextSplitter` chunking (default `1000` chars / `200` overlap).
  - Persistent vector storage in **ChromaDB** using Google Gemini Embeddings (`gemini-embedding-001`).
  - History-aware follow-up query contextualization and cosine similarity retrieval (Top-K configurable).
  - Grounded answer generation with **Google Gemini** (`gemini-4-hydrogen`).
- **Clickable Source Citations & Document Preview:** Every AI answer displays source badges (e.g., `Research_Paper.pdf – Page 3`) with similarity scores. Clicking any source opens a preview modal scrolled directly to the cited chunk.
- **Multi-Session Chat Management:** Create new chats, maintain conversation history in SQLite, scope queries to selected documents, copy Markdown-rendered responses, and delete individual or all chats.
- **Runtime RAG Settings:** Adjust Gemini chat model, chunk size, chunk overlap, Top-K retrieval count, and temperature from the Settings modal.

---

## Screenshots

> Add screenshots of your running application in a `docs/screenshots/` folder and update the paths below.

| View | Preview |
| :--- | :--- |
| **Chat & Suggested Prompts** | *Main welcome view with document upload sidebar and suggested question cards* |
| **Grounded Answer & Citations** | *Markdown response with clickable document/page source chips* |
| **Document Preview Modal** | *Extracted text chunks with the cited passage highlighted* |
| **RAG & Model Settings** | *Runtime configuration for Gemini model, chunk size/overlap, and Top-K* |

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Axios, Lucide React, `react-markdown` |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLite |
| **AI & RAG** | LangChain, `langchain-google-genai`, `langchain-chroma`, Google Gemini API |
| **Vector Store** | ChromaDB (persistent local storage) |
| **Document Parsing** | `pypdf`, `python-docx` |
| **Testing** | Pytest, FastAPI `TestClient` |

---

## System Architecture

```mermaid
flowchart LR
    U[React + TypeScript Frontend] -->|REST API / Axios| API[FastAPI Backend]
    API -->|Upload: PDF / DOCX / TXT| DOC[DocumentService<br/>PyPDF & python-docx + Splitter]
    DOC -->|Chunks + Metadata| EMB[Google Gemini Embeddings<br/>gemini-embedding-001]
    EMB -->|Persist Vectors| CHROMA[(ChromaDB<br/>Persistent Vector Store)]
    API -->|Chat Query + History| RAG[LangChain RAG Pipeline]
    RAG -->|Semantic Search Top-K| CHROMA
    CHROMA -->|Retrieved Chunks + Page Metadata| RAG
    RAG -->|Context + System Prompt| GEMINI[Google Gemini LLM<br/>gemini-4-hydrogen]
    GEMINI -->|Grounded Answer + Sources| API
    API -->|JSON Response| U
    API <-->|Docs, Chunks & Chat History| SQLITE[(SQLite Database)]
```

---

## RAG Workflow

1. **Document Loading:** Uploaded PDF, DOCX, and TXT files are validated and parsed into cleaned text sections, preserving PDF page numbers.
2. **Text Chunking:** Sections are split using `RecursiveCharacterTextSplitter` (`chunk_size=1000`, `chunk_overlap=200`) with `chunk_id`, `document_id`, `filename`, `page`, and `chunk_index` metadata.
3. **Embedding & Vector Storage:** Chunks are embedded via `GoogleGenerativeAIEmbeddings` (`gemini-embedding-001`) and persisted to ChromaDB (`knowledgegpt_documents` collection). Chunk text is also stored in SQLite for instant document previewing.
4. **Semantic Retrieval:** User questions (contextualized with recent chat history for follow-ups) are embedded and matched against ChromaDB using cosine similarity, optionally filtered by selected `document_id`s.
5. **Grounded Generation & Citations:** Retrieved passages are formatted with filename and page metadata and passed to `ChatGoogleGenerativeAI` with strict instructions to prioritize document context and admit when information is missing. Source citations are returned alongside the answer.

---

## Folder Structure

```text
Knowledge-gpt/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory, CORS, lifespan
│   │   ├── config.py               # Environment & runtime settings
│   │   ├── database.py             # SQLite persistence layer
│   │   ├── dependencies.py         # Service container & DI
│   │   ├── models/domain.py        # Internal domain dataclasses
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── routes/
│   │   │   ├── documents.py        # Upload, list, preview, delete documents
│   │   │   ├── chat.py             # RAG chat & session management
│   │   │   └── health.py           # Health & runtime settings endpoints
│   │   ├── services/
│   │   │   ├── document_service.py # Extraction, validation, chunking
│   │   │   ├── embedding_service.py# Gemini embedding initialization
│   │   │   ├── vector_service.py   # ChromaDB operations
│   │   │   └── rag_service.py      # LangChain RAG orchestration
│   │   └── utils/text_processing.py
│   ├── tests/                      # Unit & API integration tests
│   ├── chroma_db/                  # Persistent ChromaDB directory (gitignored)
│   ├── uploads/                    # Uploaded source files (gitignored)
│   ├── .python-version
│   ├── pytest.ini
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/             # Sidebar, ChatWindow, ChatInput, Modals, etc.
│   │   ├── hooks/                  # useDocuments, useChats
│   │   ├── services/api.ts         # Typed Axios API client
│   │   ├── types/index.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   ├── package.json
│   ├── vercel.json
│   └── vite.config.ts
├── render.yaml
├── README.md
└── .gitignore
```

---

## Setup & Installation

### 1. Prerequisites

- **Python 3.11+** (verified on Python 3.13)
- **Node.js 20+** and **npm**
- A **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **Windows (CMD):** `.venv\Scripts\activate.bat`
- **macOS/Linux:** `source .venv/bin/activate`

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` and set your Gemini API key:

```env
GOOGLE_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
CHROMA_PERSIST_DIRECTORY=./chroma_db
UPLOAD_DIRECTORY=./uploads
```

Run the FastAPI server:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI interactive docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## API Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend, Gemini config, and ChromaDB status |
| `GET` | `/api/settings` | Retrieve runtime RAG settings |
| `PATCH` | `/api/settings` | Update model, chunk size/overlap, Top-K, or temperature |
| `POST` | `/api/documents/upload` | Upload, extract, chunk, embed, and store a document |
| `GET` | `/api/documents` | List all uploaded documents and processing status |
| `GET` | `/api/documents/{document_id}/preview` | Inspect extracted chunks and page metadata |
| `DELETE` | `/api/documents/{document_id}` | Delete document, stored file, and ChromaDB vectors |
| `POST` | `/api/chat` | Ask a question and receive a grounded answer + citations |
| `GET` | `/api/chats` | List conversation history |
| `POST` | `/api/chats` | Create a new chat session |
| `GET` | `/api/chats/{chat_id}` | Retrieve all messages in a conversation |
| `DELETE` | `/api/chats/{chat_id}` | Delete a single conversation |
| `DELETE` | `/api/chats` | Clear all chat history |

---

## Testing

Run the backend unit and API integration tests (which use deterministic mock embeddings and a fake Gemini chat model alongside real ChromaDB, SQLite, PyPDF, and python-docx pipelines):

```bash
cd backend
.venv/Scripts/python -m pytest -v
```

Verify the frontend TypeScript types and production bundle:

```bash
cd frontend
npm run build
```

---

## Future Enhancements

- Streaming token-by-token responses via Server-Sent Events (SSE)
- OCR fallback for scanned image-based PDFs
- Multi-user authentication and per-user isolated workspaces
- Hybrid keyword (BM25) + vector re-ranking for technical documents
