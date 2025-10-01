import fitz  # PyMuPDF

PDF_PATH = "CVS.pdf"
doc = fitz.open(PDF_PATH)

for i in range(min(3, doc.page_count)):  # just first 3 pages
    page = doc[i]
    print(f"\n--- Page {i+1} ---")

    # Text (layout-preserving dict)
    text_dict = page.get_text("dict")
    print(" Text blocks:", len(text_dict["blocks"]))

    # Images
    images = page.get_images(full=True)
    print("Embedded images:", len(images))

    # Drawings
    drawings = page.get_drawings()
    print(" Vector drawings:", len(drawings))

    # Annotations
    annots = list(page.annots() or [])
    print(" Annotations:", len(annots))

    # Links
    links = page.get_links()
    print(" Links:", len(links))

# Document metadata
print("\n=== Document Metadata ===")
print(doc.metadata)
