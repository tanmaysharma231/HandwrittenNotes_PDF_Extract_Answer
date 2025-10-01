# PDF Information Extraction Pipeline

## Overview
This project implements a modular pipeline to extract structured information from handwritten or scanned medical notes stored as PDF files. The system uses LLMs and vision models to convert image-based pages into structured summaries, flashcards, and search queries for external image retrieval.

The pipeline is designed to be:
- Modular and extendable for longer documents
- Fault-tolerant with checkpointing
- Efficient with retries and JSON schema validation
- Easy to run with minimal setup

## Features
- **Page segmentation**: Convert PDF into page-level text and image segments using PyMuPDF.
- **Pass 1 (Extraction)**: Extract all written content into structured bullet points, with optional extra notes.
- **Pass 2 (Study Material)**: Generate:
  - Concise page summaries (50–100 words)
  - At least 3 flashcards per page
  - Search queries for related images
- **Image Retrieval**: Automatically fetch up to 7 image URLs per page using SerpAPI.
- **Checkpointing**: Avoid reprocessing already extracted pages to save tokens and runtime.
- **Outputs**: Results stored in structured JSON files.

## Project Structure
```
.
├── extract.py                 # Extracts text and images from PDF
├── llm_call.py                # Two-pass processing using Gemini LLM
├── main.py                    # Entry point, runs extract then LLM pipeline
├── requirements.txt           # Python dependencies
├── run_pipeline.bat           # Windows helper script to create env and run
├── .env                       # API keys (pre-configured for this project)
├── pdfs/                      # Input PDF files
├── pdf_pages1/                # Extracted per-page images and JSON metadata
├── outputs/                   # Final outputs (see below)
│   ├── summaries.json
│   ├── flashcards.json
│   ├── image_queries.json
│   └── page_understanding.json
└── prompts/                   # Prompt documentation (strategy, iterations, rationale)
```

## Setup

### 1. Install Conda
If you do not already have Miniconda or Anaconda installed, follow the official installation guide:  
[Miniconda Installation Docs](https://docs.conda.io/en/latest/miniconda.html)

### 2. Clone and Create Environment
```bash
git clone <repo-url>
cd <repo-folder>
conda create -n sprih python=3.10 -y
conda activate sprih
pip install -r requirements.txt
```

### 3. API Keys
Add a `.env` file, containing the required keys:
- GOOGLE_API_KEY
- SERPAPI_KEY


### 4. Run the Pipeline
There are two ways to run:

**Option A: Use batch file (Windows only)**  
```bash
run_pipeline.bat
```

**Option B: Run manually**  
```bash
conda activate sprih
python main.py
```

## Outputs
All outputs are stored in `/outputs`:

- `summaries.json` – concise per-page summaries
- `flashcards.json` – study flashcards (3+ per page)
- `image_queries.json` – search queries + retrieved image URLs
- `page_understanding.json` – intermediate checkpoint after Pass 1 (saves tokens by skipping re-extraction)

## Prompt Design
Full prompts and design rationale are documented in `/prompts`.  
- **Pass 1 Prompt**: Extracts all text as bullet points, captures optional extra notes.  
- **Pass 2 Prompt**: Generates summaries, flashcards, and search queries.  

Prompts are validated with Pydantic schemas to enforce structured JSON output. Retry logic ensures robustness if the LLM outputs invalid JSON.


## Next Steps
- Extend support for multi-column PDFs and structured table extraction  
- Add OCR fallback for diagrams if text labels are critical  
- Support streaming output for very long PDFs

