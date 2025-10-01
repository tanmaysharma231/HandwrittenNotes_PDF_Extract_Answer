import fitz  # PyMuPDF
import os
import json

PDF_PATH = "CVS.pdf"
OUT_DIR = "pdf_pages1"
os.makedirs(OUT_DIR, exist_ok=True)

doc = fitz.open(PDF_PATH)
results = {"num_pages": doc.page_count, "pages": []}

#for i in range(doc.page_count):
for i in range(0,21):
    page = doc[i]
    page_entry = {"page_num": i+1, "text": None, "page_image": None}

    # ---- TEXT or PAGE IMAGE ----
    text = page.get_text("text").strip()
    if text:
        page_entry["text"] = text
    else:
        # save the full page as an image
        pix = page.get_pixmap(dpi=200)
        img_name = f"page_{i+1}.png"
        pix.save(os.path.join(OUT_DIR, img_name))
        page_entry["page_image"] = img_name

    results["pages"].append(page_entry)

# Save JSON
with open(os.path.join(OUT_DIR, "pages.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done! Extracted per-page data saved in", OUT_DIR)