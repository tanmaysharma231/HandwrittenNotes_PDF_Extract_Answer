import os
import json
import base64
import requests
from pydantic import BaseModel
from typing import List
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.output_parsers import PydanticOutputParser


# ------------------ Load environment ------------------

load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
if not GOOGLE_API_KEY:
    raise ValueError(" GOOGLE_API_KEY not found. Please set it in a .env file.")
if not SERPAPI_KEY:
    raise ValueError(" SERPAPI_KEY not found. Please set it in a .env file.")

# ------------------ Pydantic Models ------------------

# PASS 1: Extract everything on the page
class PageUnderstanding(BaseModel):
    page_num: int
    points: List[str]
    extra_notes: str=""

# PASS 2: Study material
class Flashcard(BaseModel):
    question: str
    answer: str

class PageStudyOutput(BaseModel):
    page_num: int
    summary: str
    flashcards: List[Flashcard]
    search_query: str

class PageStudyFinal(PageStudyOutput):
    image_urls: List[str] = []


# ------------------ Parsers ------------------
understanding_parser = PydanticOutputParser(pydantic_object=PageUnderstanding)
study_parser = PydanticOutputParser(pydantic_object=PageStudyOutput)

# ------------------ SerpAPI Helper ------------------
def fetch_image_urls(query: str, limit: int = 7) -> List[str]:
    """Fetch image URLs for a given search query using SerpAPI. Returns up to 7 URLs."""
    url = "https://serpapi.com/search.json"
    params = {"q": query, "tbm": "isch", "api_key": SERPAPI_KEY}
    resp = requests.get(url, params=params).json()
    results = resp.get("images_results", [])
    
    urls = []
    for r in results[:limit]:
        # Try multiple possible keys
        if "original" in r:
            urls.append(r["original"])
        elif "original_url" in r:
            urls.append(r["original_url"])
        elif "thumbnail" in r:
            urls.append(r["thumbnail"])
    return urls


# ------------------ LLM Setup ------------------
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0,
    google_api_key=GOOGLE_API_KEY
)

# ------------------ Load Pages ------------------
with open("pdf_pages1/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)["pages"]

# ------------------ Outputs directory ------------------
OUTPUTS_DIR = "outputs"
os.makedirs(OUTPUTS_DIR, exist_ok=True)

# ------------------ Pass 1 Checkpoint Load ------------------
checkpoint_path = os.path.join(OUTPUTS_DIR, "page_understanding.json")
if os.path.exists(checkpoint_path):
    try:
        with open(checkpoint_path, "r", encoding="utf-8") as f:
            _checkpoint_data = json.load(f)
            if not isinstance(_checkpoint_data, list):
                _checkpoint_data = []
    except Exception:
        _checkpoint_data = []
else:
    _checkpoint_data = []

_checkpoint_map = {item.get("page_num"): item for item in _checkpoint_data if isinstance(item, dict)}

page_understanding_list = [
    PageUnderstanding(
        page_num=item.get("page_num"),
        points=item.get("points", []),
        extra_notes=item.get("extra_notes", ""),
    )
    for item in _checkpoint_data
    if isinstance(item, dict) and "page_num" in item
]
page_study_outputs = []


# ------------------ Two-Pass Processing ------------------
for page in pages:
    print("loaded page", page)
    page_num = page["page_num"]

    if page["text"]:
        page_understanding_list.append(PageUnderstanding(
            page_num=page_num,
            points=[page["text"]],
            extra_notes="(Section heading)"
        ))
        continue

    elif page["page_image"]:
        img_path = os.path.join("pdf_pages1", page["page_image"])
        with open(img_path, "rb") as f:
            img_bytes = f.read()
        b64_img = base64.b64encode(img_bytes).decode("utf-8")
        print("extracting page", page)

        # -------- PASS 1 --------
        if page_num in _checkpoint_map:
            print(f"Skipping extraction for page {page_num} (checkpoint found)")
            existing = _checkpoint_map[page_num]
            understanding = PageUnderstanding(
                page_num=page_num,
                points=existing.get("points", []),
                extra_notes=existing.get("extra_notes", ""),
            )
        else:
            system_msg1 = SystemMessage(content="You are an assistant that extracts structured content from handwritten medical notes. Capture ALL information.")
            user_msg1 = HumanMessage(content=[
                {"type": "text", "text": f"""
You are an assistant that extracts structured content from handwritten medical notes.  

Task:
- Extract all written information: headings, definitions, lists, equations, and labels that appear on diagrams.  
- Ignore purely visual elements such as arrows, shapes, and diagram flow.  
- Do not describe images or non-text content.  
- Use "points" for the main written content.  
- Use "extra_notes" only for additional written notes if present, otherwise return an empty string.  

Return valid JSON with this schema:
{understanding_parser.get_format_instructions()}
""" },
                {"type": "image_url", "image_url": f"data:image/png;base64,{b64_img}"}
            ])

            resp1 = llm.invoke([system_msg1, user_msg1])
            understanding = understanding_parser.parse(resp1.content)
            understanding.page_num = page_num  # ✅ enforce correct page number
            page_understanding_list.append(understanding)

            new_entry = {
                "page_num": page_num,
                "points": understanding.points,
                "extra_notes": understanding.extra_notes,
            }
            _checkpoint_map[page_num] = new_entry
            _checkpoint_data = [
                item for item in _checkpoint_data if item.get("page_num") != page_num
            ] + [new_entry]
            with open(checkpoint_path, "w", encoding="utf-8") as f:
                json.dump(_checkpoint_data, f, indent=2, ensure_ascii=False)
            print(f"Processed extraction for page {page_num} (checkpoint updated)")

        # -------- PASS 2 --------
        system_msg2 = SystemMessage(content="You are a tutor that generates high-quality study material from structured notes.")

        user_msg2 = HumanMessage(content=f"""
Page {page_num} extracted content:
Points: {understanding.points}
Extra notes: {understanding.extra_notes}

Tasks:
1. **Summary (50–100 words)**  
   - Identify the key ideas and structures.  
   - Write clearly and concisely. 
   - If extra_notes is empty, ignore it.  

2. **Flashcards (at least 3 Q&A pairs)**  
   - Prioritize key concepts, definitions, and facts.  
   - Ensure usefulness for revision and learning.  

3. **Search Query**  
   - Suggest a relevant image search query.  
   - Query should be specific yet broad enough for rich results.  

Return valid JSON with this schema:
{study_parser.get_format_instructions()}
""")

        study_output = None
        for attempt in range(3):
            resp2 = llm.invoke([system_msg2, user_msg2])
            try:
                study_output = study_parser.parse(resp2.content)
                study_output.page_num = page_num  # ✅ enforce correct page number
                break
            except Exception as e:
                print(f"⚠️ Parse failed on attempt {attempt+1}: {e}")
                print("Raw LLM output was:", resp2.content)
                user_msg2 = HumanMessage(content=f"""
Page {page_num} extracted content:
Points: {understanding.points}
Extra notes: {understanding.extra_notes}

Return ONLY valid JSON with this schema:
{study_parser.get_format_instructions()}
""")

        if not study_output:
            print(f"❌ Failed to parse page {page_num} after 3 attempts, skipping...")
            continue

        final_output = PageStudyFinal(**study_output.dict())
        final_output.image_urls = fetch_image_urls(final_output.search_query)
        print(final_output.page_num)
        page_study_outputs.append(final_output)
        print()


# ------------------ Save JSON Outputs ------------------

with open(os.path.join(OUTPUTS_DIR, "page_understanding.json"), "w", encoding="utf-8") as f:
    json.dump([u.dict() for u in page_understanding_list], f, indent=2, ensure_ascii=False)

summaries = [{"page_num": o.page_num, "summary": o.summary} for o in page_study_outputs]
flashcards = [{"page_num": o.page_num, "flashcards": [fc.dict() for fc in o.flashcards]} for o in page_study_outputs]
queries = [{"page_num": o.page_num, "query": o.search_query, "image_urls": o.image_urls} for o in page_study_outputs]

with open(os.path.join(OUTPUTS_DIR, "summaries.json"), "w", encoding="utf-8") as f:
    json.dump(summaries, f, indent=2, ensure_ascii=False)

with open(os.path.join(OUTPUTS_DIR, "flashcards.json"), "w", encoding="utf-8") as f:
    json.dump(flashcards, f, indent=2, ensure_ascii=False)

with open(os.path.join(OUTPUTS_DIR, "image_queries.json"), "w", encoding="utf-8") as f:
    json.dump(queries, f, indent=2, ensure_ascii=False)

print("Done! Outputs saved in 'outputs/': page_understanding.json, summaries.json, flashcards.json, image_queries.json")
