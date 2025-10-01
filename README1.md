# PDF Information Extraction Pipeline

This project builds an automated pipeline to extract structured study material from a PDF of handwritten notes using vision-enabled LLMs.  

It processes each page of the PDF and generates:  
- A summary (50–100 words)  
- Flashcards (3+ Q&A per page)  
- A search query for image retrieval  
- Image URLs fetched via SerpAPI  

## Setup Instructions

### 1. Install Conda  
This project uses a conda environment.  
If you do not already have Miniconda or Anaconda installed, please install Miniconda:  
https://docs.anaconda.com/miniconda/

### 2. Environment Setup

You do not need to provide your own API keys. We have preconfigured a .env file for this project.  

There are two ways to run the project:

#### Option A: Use the provided batch script (recommended)  
Just double-click run_pipeline.bat.  
- It will activate the conda environment.  
- Run the pipeline end to end.  
- Save outputs in /outputs.  

#### Option B: Manual steps  
1. Create and activate environment:
   ```bash
   conda create -n sprih python=3.11 -y
   conda activate sprih
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the pipeline:
   ```bash
   python main.py
   ```

## Project Structure

```
.
├── main.py                # Orchestrates the entire pipeline
├── extract.py             # Extracts pages (text blocks or page images) from PDF
├── llm_call.py            # Two-pass LLM processing: extraction + study material
├── .env                   # Pre-filled with API keys (no need to edit)
├── pdfs/                  # Original PDF input
├── pdf_pages1/            # Extracted page bitmaps + pages.json (metadata for each page)
├── outputs/               # Final outputs
│   ├── summaries.json         # Page-wise summaries
│   ├── flashcards.json        # Page-wise Q&A flashcards
│   ├── image_queries.json     # Search queries for images
│   └── page_understanding.json # Intermediate extraction checkpoint (saves tokens)
└── requirements.txt       # Python dependencies
```

## Outputs Explained

All results are stored in the /outputs folder:

- summaries.json -> Page-wise summaries (50–100 words).  
- flashcards.json -> Q&A style flashcards for revision (3+ per page).  
- image_queries.json -> Search queries suggested for image retrieval.  
- page_understanding.json -> Intermediate output between Prompt 1 (extraction) and Prompt 2 (study material).  
   - Prevents re-running the first pass repeatedly.  
   - Saves LLM tokens and cost.  

## Overview of Approach

1. extract.py  
   - Uses PyMuPDF to analyze each page.  
   - If text blocks exist -> stores text.  
   - If only image content -> saves the page bitmap and notes in pages.json.  

2. llm_call.py  
   - Pass 1: Extracts structured points + extra notes (from handwritten notes).  
   - Pass 2: Generates summaries, flashcards, and search queries.  
   - Uses SerpAPI for fetching image URLs outside of LLM.  
   - Checkpointing ensures efficiency.  

3. main.py  
   - Runs extract.py then llm_call.py.  
   - End to end automation in one call.  

The pipeline is modular, fault-tolerant, and designed to handle long, handwritten PDFs efficiently.  
