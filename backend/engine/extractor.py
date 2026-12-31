import io
import re
from typing import Any, Dict, List, Optional, Tuple
import pymupdf
import docx

try:
    import pytesseract
    from PIL import Image
    HAS_OCR_LIBS = True
except ImportError:
    HAS_OCR_LIBS = False


def is_tesseract_available() -> bool:
    """Check whether the Tesseract OCR binary is installed and callable."""
    if not HAS_OCR_LIBS:
        return False
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


# Common mathematical function and operator detectors
OPERATOR_PATTERNS = [
    ("addition", r"(?<!\w)\+(?!\w)|\\oplus|⊕"),
    ("subtraction", r"(?<!\w)-(?!\w)|\\ominus|⊖"),
    ("multiplication", r"\*|\\cdot|·|\\times|×"),
    ("division", r"/|\\frac"),
    ("exponentiation", r"\^|\*\*|\\exp|e\^"),
    ("trigonometric_sin", r"\\sin\b|\bsin\s*\("),
    ("trigonometric_cos", r"\\cos\b|\bcos\s*\("),
    ("logarithmic", r"\\log\b|\blog\s*\(|\\ln\b|\bln\s*\("),
    ("absolute_value", r"\|[^|]+\||\\abs\b|\babs\s*\("),
    ("square_root", r"\\sqrt\b|\bsqrt\s*\("),
    ("levy_flight", r"\blevy\b|\bLévy\b"),
    ("norm_distance", r"\|\|[^|]+\|\||\\norm\b|\bdist\b"),
    ("summation", r"\\sum\b|\bsum\s*\("),
    ("min_max", r"\bmin\s*\(|\bmax\s*\("),
    ("stochastic_random", r"\brand\b|\br_[12]\b|\br1\b|\br2\b|\\phi|\bphi\b|\buniform\b|\bnormal\b"),
]


def detect_operators_in_text(expr_text: str) -> List[str]:
    """Detect mathematical operators and functions present in an expression."""
    found = []
    for op_name, pattern in OPERATOR_PATTERNS:
        if re.search(pattern, expr_text, re.IGNORECASE):
            found.append(op_name)
    return found


def extract_document_content(filename: str, contents: bytes) -> Dict[str, Any]:
    """
    Extract text, structure, and mathematical equations from PDF, DOCX, or TXT.
    Uses PyMuPDF for PDFs and falls back to OCR (Tesseract) if a PDF is scanned/image-only
    and Tesseract is available. Reports incomplete extraction honestly.
    """
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    warnings: List[str] = []
    ocr_used = False
    ocr_available = is_tesseract_available()
    total_pages = 0
    pages_with_text = 0
    image_only_pages = 0
    full_text = ""

    if ext == "pdf":
        if not contents.startswith(b"%PDF-"):
            return {
                "success": False,
                "error": "The file is not a valid PDF document (missing PDF header signature).",
                "text": "",
                "equations": [],
                "extraction_status": "failed",
                "extraction_warnings": ["Invalid PDF header"],
                "ocr_used": False,
                "ocr_available": ocr_available,
            }
        try:
            doc = pymupdf.open(stream=contents, filetype="pdf")
            if doc.is_encrypted:
                doc.close()
                return {
                    "success": False,
                    "error": "The PDF document is password-protected or encrypted.",
                    "text": "",
                    "equations": [],
                    "extraction_status": "failed",
                    "extraction_warnings": ["Encrypted PDF"],
                    "ocr_used": False,
                    "ocr_available": ocr_available,
                }

            total_pages = len(doc)
            page_texts: List[str] = []
            for page_idx, page in enumerate(doc):
                p_text = page.get_text("text").strip()
                has_images = len(page.get_images(full=False)) > 0

                if len(p_text) >= 40:
                    pages_with_text += 1
                    page_texts.append(p_text)
                else:
                    # Likely scanned or image-only page
                    if has_images or len(p_text) < 40:
                        image_only_pages += 1
                        if ocr_available:
                            try:
                                pix = page.get_pixmap(dpi=200)
                                img = Image.open(io.BytesIO(pix.tobytes("png")))
                                ocr_text = pytesseract.image_to_string(img).strip()
                                if ocr_text:
                                    ocr_used = True
                                    pages_with_text += 1
                                    page_texts.append(ocr_text)
                                    continue
                            except Exception as ocr_err:
                                warnings.append(f"OCR failed on page {page_idx + 1}: {ocr_err}")
                        page_texts.append(p_text)

            doc.close()
            full_text = "\n".join(t for t in page_texts if t).strip()

            if image_only_pages > 0 and not ocr_available:
                warnings.append(
                    f"Detected {image_only_pages} scanned/image-based page(s), but Tesseract OCR binary is not installed. "
                    "Image-based equations could not be extracted."
                )
            elif image_only_pages > 0 and ocr_used:
                warnings.append(
                    f"OCR fallback was used on {image_only_pages} scanned/image-based page(s). "
                    "OCR-extracted mathematical symbols may contain recognition inaccuracies."
                )

        except Exception as e:
            return {
                "success": False,
                "error": f"Could not parse PDF document: {str(e)}",
                "text": "",
                "equations": [],
                "extraction_status": "failed",
                "extraction_warnings": [str(e)],
                "ocr_used": False,
                "ocr_available": ocr_available,
            }

    elif ext == "docx":
        if not contents.startswith(b"PK\x03\x04"):
            return {
                "success": False,
                "error": "The file is not a valid DOCX document (invalid zip container).",
                "text": "",
                "equations": [],
                "extraction_status": "failed",
                "extraction_warnings": ["Invalid DOCX container"],
                "ocr_used": False,
                "ocr_available": ocr_available,
            }
        try:
            doc = docx.Document(io.BytesIO(contents))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_text:
                        parts.append(row_text)
            full_text = "\n".join(parts).strip()
        except Exception as e:
            return {
                "success": False,
                "error": f"Could not parse DOCX document: {str(e)}",
                "text": "",
                "equations": [],
                "extraction_status": "failed",
                "extraction_warnings": [str(e)],
                "ocr_used": False,
                "ocr_available": ocr_available,
            }

    elif ext == "txt":
        try:
            full_text = contents.decode("utf-8").strip()
        except UnicodeDecodeError:
            full_text = contents.decode("latin-1", errors="replace").strip()
    else:
        return {
            "success": False,
            "error": f"Unsupported file extension: .{ext}",
            "text": "",
            "equations": [],
            "extraction_status": "failed",
            "extraction_warnings": [f"Unsupported extension .{ext}"],
            "ocr_used": False,
            "ocr_available": ocr_available,
        }

    equations = extract_equations_from_text(full_text)

    if image_only_pages > 0 and not ocr_available and len(equations) == 0:
        status = "incomplete_ocr_unavailable"
    elif len(equations) == 0:
        status = "no_equations_found"
        warnings.append(
            "No mathematical update equations could be reliably extracted from the document text."
        )
    elif warnings:
        status = "partial"
    else:
        status = "complete"

    return {
        "success": True,
        "error": "",
        "text": full_text,
        "text_length": len(full_text),
        "total_pages": total_pages,
        "pages_with_text": pages_with_text,
        "image_only_pages": image_only_pages,
        "ocr_used": ocr_used,
        "ocr_available": ocr_available,
        "equations": equations,
        "extraction_status": status,
        "extraction_warnings": warnings,
    }


def _clean_equation_line(raw: str) -> Tuple[str, Optional[str]]:
    """Extract equation number like (1), (12), Eq. (3) and return cleaned equation + number."""
    eq_num = None
    # Match trailing equation number like "(1)" or "(2.3)" or "\tag{1}"
    tag_m = re.search(r"\\tag\{([^}]+)\}", raw)
    if tag_m:
        eq_num = f"({tag_m.group(1)})"
        raw = raw[:tag_m.start()].strip()
    else:
        num_m = re.search(r"\s+\((\d+(?:\.\d+)?)\)\s*$", raw)
        if num_m:
            eq_num = f"({num_m.group(1)})"
            raw = raw[:num_m.start()].strip()
    return raw.strip(), eq_num


def _looks_like_math_equation(candidate: str) -> bool:
    """Filter out non-equation lines containing '=' such as URLs or prose."""
    if not candidate or len(candidate) < 5 or len(candidate) > 350:
        return False
    if "http://" in candidate or "https://" in candidate or "www." in candidate:
        return False

    # Must have an assignment or equality
    if not re.search(r"(=|←|\\leftarrow)", candidate):
        return False

    parts = re.split(r"(?:=|←|\\leftarrow)", candidate, maxsplit=1)
    if len(parts) != 2:
        return False
    lhs, rhs = parts[0].strip(), parts[1].strip()
    if not lhs or not rhs or len(lhs) > 60:
        return False

    # Avoid pure prose sentences on LHS (more than 4 space-separated words without math symbols)
    lhs_words = re.findall(r"[A-Za-z]{4,}", lhs)
    if len(lhs_words) > 2 and not re.search(r"[_\(\)\[\]\^]", lhs):
        return False

    # RHS should contain at least one math operator, function, subscript, or time index
    has_math_signal = bool(
        re.search(
            r"[\+\-\*/\^·×⊕⊖\|]|\\frac|\\sin|\\cos|\\exp|\\sqrt|\\cdot|"
            r"\(t\s*\+?\s*1?\)|_\{?[A-Za-z0-9]+\}?|\b(?:sin|cos|exp|log|sqrt|rand|pbest|gbest|levy)\b",
            candidate,
            re.IGNORECASE,
        )
    )
    return has_math_signal


def extract_equations_from_text(text: str) -> List[Dict[str, Any]]:
    """
    Extract mathematical equations with numbering, surrounding context,
    and operator inventory from document text.
    """
    if not text:
        return []

    equations: List[Dict[str, Any]] = []
    seen_normalized = set()

    def add_equation(raw_eq: str, latex_eq: Optional[str], start_pos: int, end_pos: int, eq_num: Optional[str] = None):
        cleaned, detected_num = _clean_equation_line(raw_eq)
        final_num = eq_num or detected_num
        if not _looks_like_math_equation(cleaned):
            return
        dedup_key = re.sub(r"\s+", "", cleaned)
        if dedup_key in seen_normalized:
            return
        seen_normalized.add(dedup_key)

        ctx_start = max(0, start_pos - 160)
        ctx_end = min(len(text), end_pos + 160)
        context = re.sub(r"\s+", " ", text[ctx_start:ctx_end]).strip()

        equations.append({
            "equation_index": len(equations) + 1,
            "equation_number": final_num,
            "raw_text": cleaned,
            "latex_text": latex_eq,
            "context_text": context,
            "operators": detect_operators_in_text(cleaned),
        })

    # 1. LaTeX display equations: \begin{equation}...\end{equation}, $$...$$, \[...\]
    latex_block_patterns = [
        r"\\begin\{(?:equation|align|gather)\*?\}(.*?)\\end\{(?:equation|align|gather)\*?\}",
        r"\$\$(.*?)\$\$",
        r"\\\[(.*?)\\\]",
    ]
    for pat in latex_block_patterns:
        for m in re.finditer(pat, text, re.DOTALL):
            inner = m.group(1).strip()
            # Split multi-line align blocks by \\
            for sub_line in re.split(r"\\\\", inner):
                sub_line = sub_line.replace("&", " ").strip()
                if sub_line:
                    add_equation(sub_line, sub_line, m.start(), m.end())

    # 2. Inline LaTeX $...$
    for m in re.finditer(r"(?<!\$)\$(?!\$)([^$\n]{5,200})(?<!\$)\$(?!\$)", text):
        inner = m.group(1).strip()
        add_equation(inner, inner, m.start(), m.end())

    # 3. Line-by-line plain-text / Unicode equations
    offset = 0
    for line in text.splitlines():
        stripped = line.strip()
        line_len = len(line) + 1
        if stripped:
            add_equation(stripped, None, offset, offset + len(line))
        offset += line_len

    return equations
