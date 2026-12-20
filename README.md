# ExamAI

ExamAI is a Python project for generating exam questions from documents. It loads
documents, splits them into chunks, embeds them into a local FAISS index, and uses
an Ollama language model to generate questions and assemble exam papers.

## Requirements

- Python 3.10 or later
- [Ollama](https://ollama.com/) running locally, with the model you plan to use
  pulled (the default is `phi`)
- Python packages used by the project: `requests`, `langchain-community`,
  `langchain-core`, `langchain-text-splitters`, `langchain-huggingface`,
  `sentence-transformers`, `faiss-cpu`, `pypdf`, `docx2txt`, and `unstructured`

## Setup

Create and activate a virtual environment, then install the packages:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install requests langchain-community langchain-core langchain-text-splitters langchain-huggingface sentence-transformers faiss-cpu pypdf docx2txt unstructured
```

Start Ollama and make sure the configured model is available:

```powershell
ollama serve
ollama pull phi
```

Generation settings and their defaults are listed in `.env.example`. The
application reads these settings from the process environment; it does not
automatically load a `.env` file.

## Build a document index

The ingestion pipeline supports PDF, DOC/DOCX, and TXT files, with a generic
loader fallback for other formats:

```python
from backend.app.pipeline.index_pipeline import IndexPipeline

IndexPipeline().run(["path/to/document.pdf"])
```

The pipeline writes its FAISS index to `faiss_index/` in the current working
directory. This generated index is local and is not included in the repository.

## Generate exam papers

The main generation API is `PaperBuilder` in `backend.app.generation`. It uses
an `OllamaConnector`, a loaded vector store, and a `PaperConfig` from
`backend.app.models`. See `test_system.py` for an end-to-end example that checks
the Ollama connection, loads the index, and generates questions and a paper.

Run that integration script with:

```powershell
python test_system.py
```

It requires Ollama to be running and a FAISS index to have been built first.
