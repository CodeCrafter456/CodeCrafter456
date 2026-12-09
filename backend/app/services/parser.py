import io, re
import fitz
from docx import Document

class ParseError(Exception): pass

def extract_text(filename: str, data: bytes) -> str:
    ext = filename.lower().rsplit(".", 1)[-1]
    try:
        if ext == "pdf":
            if not data.startswith(b"%PDF"): raise ParseError("File is not a valid PDF")
            doc = fitz.open(stream=data, filetype="pdf")
            text = "\n".join(p.get_text() for p in doc)
            if len(text.strip()) < 50:  # scanned: OCR fallback (needs tesseract installed)
                try: text = "\n".join(p.get_textpage_ocr().extractText() for p in doc)
                except Exception: raise ParseError("Scanned PDF and OCR (tesseract) is not available on the server")
        elif ext == "docx":
            text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
        elif ext == "txt": text = data.decode("utf-8", "ignore")
        else: raise ParseError("Upload a PDF, DOCX or TXT file")
    except ParseError: raise
    except Exception: raise ParseError("File is corrupt or unreadable")
    if len(text.strip()) < 30: raise ParseError("No readable text found in the file")
    return text

HEADS = {"summary": "summary", "profile": "summary", "objective": "summary", "education": "education",
 "experience": "experience", "work experience": "experience", "professional experience": "experience",
 "project": "projects", "projects": "projects", "skills": "skills", "technical skills": "skills",
 "certification": "certifications", "certifications": "certifications", "achievements": "achievements", "awards": "achievements"}
_H = re.compile(r"^\s*([A-Za-z ]{4,25}?)\s*:?\s*$", re.M)

def split_sections(text: str) -> dict[str, str]:
    marks = [(m.start(), m.end(), HEADS[m.group(1).strip().lower()]) for m in _H.finditer(text) if m.group(1).strip().lower() in HEADS]
    out = {}
    for i, (s, e, name) in enumerate(marks):
        out[name] = out.get(name, "") + text[e: marks[i + 1][0] if i + 1 < len(marks) else len(text)]
    return out
