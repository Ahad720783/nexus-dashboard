from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..auth import get_optional_user
from ..config import MAX_FILE_SIZE
from ..database import get_db
from ..engine.extractor import detect_operators_in_text, extract_document_content
from ..engine.normalizer import parse_equation_to_sympy
from ..engine.structural import extract_structural_features
from ..models import AlgorithmFeature, ExtractedEquation, ResearchPaper, User
from ..schemas import PaperManualCreate
from ..validator import validate_algorithm_document

router = APIRouter(prefix="/api/papers", tags=["Research Papers & Equations"])


def _serialize_paper(paper: ResearchPaper) -> Dict[str, Any]:
    equations = sorted(paper.equations, key=lambda e: e.equation_index)
    feat = paper.features
    return {
        "id": paper.id,
        "title": paper.title,
        "short_code": paper.short_code,
        "category": paper.category,
        "description": paper.description,
        "filename": paper.filename,
        "file_size": paper.file_size,
        "extraction_status": paper.extraction_status,
        "extraction_warnings": paper.extraction_warnings or [],
        "is_reference": paper.is_reference,
        "citation": paper.citation,
        "author": paper.author,
        "year": paper.year,
        "created_at": paper.created_at.isoformat() if paper.created_at else None,
        "equations": [
            {
                "id": eq.id,
                "equation_index": eq.equation_index,
                "equation_number": eq.equation_number,
                "raw_text": eq.raw_text,
                "latex_text": eq.latex_text,
                "canonical_text": eq.canonical_text,
                "sympy_repr": eq.sympy_repr,
                "context_text": eq.context_text,
                "operators": eq.operators or [],
                "symbols": eq.symbols or [],
                "is_valid_sympy": eq.is_valid_sympy,
            }
            for eq in equations
        ],
        "features": {
            "position_update_mechanism": feat.position_update_mechanism,
            "velocity_update_mechanism": feat.velocity_update_mechanism,
            "population_initialization": feat.population_initialization,
            "search_operators": feat.search_operators or [],
            "exploration_mechanisms": feat.exploration_mechanisms or [],
            "exploitation_mechanisms": feat.exploitation_mechanisms or [],
            "parameter_adaptation": feat.parameter_adaptation,
            "boundary_handling": feat.boundary_handling,
            "fitness_evaluation": feat.fitness_evaluation,
            "selection_strategy": feat.selection_strategy,
            "workflow_type": feat.workflow_type,
            "feature_vector": feat.feature_vector or [],
        }
        if feat
        else None,
    }


def _persist_equations_and_features(
    db: Session,
    paper: ResearchPaper,
    raw_equations: List[Dict[str, Any]],
    full_text: str,
):
    parsed_list = []
    for idx, eq_item in enumerate(raw_equations, start=1):
        raw_text = eq_item.get("raw_text", "").strip()
        if not raw_text:
            continue
        parsed = parse_equation_to_sympy(raw_text)
        ops = eq_item.get("operators") or detect_operators_in_text(raw_text)
        parsed["operators"] = ops
        parsed_list.append(parsed)

        db.add(
            ExtractedEquation(
                paper_id=paper.id,
                equation_index=idx,
                equation_number=eq_item.get("equation_number"),
                raw_text=raw_text,
                latex_text=eq_item.get("latex_text"),
                canonical_text=parsed.get("canonical_text"),
                sympy_repr=parsed.get("sympy_repr"),
                context_text=eq_item.get("context_text"),
                operators=ops,
                symbols=parsed.get("symbols", []),
                is_valid_sympy=bool(parsed.get("is_valid")),
            )
        )

    feats = extract_structural_features(full_text, parsed_list)
    db.add(
        AlgorithmFeature(
            paper_id=paper.id,
            position_update_mechanism=feats["position_update_mechanism"],
            velocity_update_mechanism=feats["velocity_update_mechanism"],
            population_initialization=feats["population_initialization"],
            search_operators=feats["search_operators"],
            exploration_mechanisms=feats["exploration_mechanisms"],
            exploitation_mechanisms=feats["exploitation_mechanisms"],
            parameter_adaptation=feats["parameter_adaptation"],
            boundary_handling=feats["boundary_handling"],
            fitness_evaluation=feats["fitness_evaluation"],
            selection_strategy=feats["selection_strategy"],
            workflow_type=feats["workflow_type"],
            feature_vector=feats["feature_vector"],
        )
    )


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_process_paper(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    short_code: Optional[str] = Form(None),
    category: str = Form("Swarm-based"),
    description: Optional[str] = Form(None),
    manual_equations: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.replace("\\", "/").split("/")[-1]
    contents = await file.read()

    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit")

    extracted = extract_document_content(filename, contents)
    if not extracted.get("success"):
        raise HTTPException(status_code=400, detail=extracted.get("error", "Document extraction failed"))

    validation = validate_algorithm_document(filename, contents)
    detected_title = (
        title.strip()
        if title and title.strip()
        else (validation["detected_algorithms"][0] if validation.get("detected_algorithms") else filename)
    )
    code = (
        short_code.strip().upper()
        if short_code and short_code.strip()
        else "".join(w[0] for w in detected_title.split()[:4] if w[0].isalnum()).upper() or "ALG"
    )

    eq_items = list(extracted.get("equations", []))
    if manual_equations and manual_equations.strip():
        existing_raw = {e["raw_text"] for e in eq_items}
        for line in manual_equations.splitlines():
            clean = line.strip()
            if clean and clean not in existing_raw:
                eq_items.append({
                    "raw_text": clean,
                    "latex_text": clean,
                    "equation_number": None,
                    "context_text": "Manually supplied alongside uploaded document",
                    "operators": detect_operators_in_text(clean),
                })

    paper = ResearchPaper(
        user_id=current_user.id if current_user else None,
        title=detected_title[:255],
        short_code=code[:64],
        category=category,
        description=description or f"Extracted from {filename}",
        filename=filename,
        file_size=len(contents),
        extracted_text=extracted.get("text", ""),
        extraction_status=extracted.get("extraction_status", "complete"),
        extraction_warnings=extracted.get("extraction_warnings", []),
        is_reference=False,
    )
    db.add(paper)
    db.flush()

    _persist_equations_and_features(db, paper, eq_items, extracted.get("text", ""))
    db.commit()
    db.refresh(paper)

    return {
        "paper": _serialize_paper(paper),
        "validation": validation,
        "ocr_used": extracted.get("ocr_used", False),
        "ocr_available": extracted.get("ocr_available", False),
    }


@router.post("/manual", status_code=status.HTTP_201_CREATED)
def create_manual_paper(
    payload: PaperManualCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    eq_items = [
        {
            "raw_text": eq.strip(),
            "latex_text": eq.strip(),
            "equation_number": f"({idx})",
            "context_text": payload.description or "",
            "operators": detect_operators_in_text(eq),
        }
        for idx, eq in enumerate(payload.equations, start=1)
        if eq.strip()
    ]
    status_str = "complete" if eq_items else "no_equations_found"
    warnings = [] if eq_items else ["No equations were provided."]

    paper = ResearchPaper(
        user_id=current_user.id if current_user else None,
        title=payload.title.strip(),
        short_code=payload.short_code.strip().upper(),
        category=payload.category,
        description=payload.description,
        filename=None,
        file_size=0,
        extracted_text=(payload.description or "") + "\n" + "\n".join(payload.equations),
        extraction_status=status_str,
        extraction_warnings=warnings,
        is_reference=False,
    )
    db.add(paper)
    db.flush()

    _persist_equations_and_features(db, paper, eq_items, paper.extracted_text or "")
    db.commit()
    db.refresh(paper)
    return {"paper": _serialize_paper(paper)}


@router.get("/references")
def list_reference_algorithms(db: Session = Depends(get_db)):
    refs = (
        db.query(ResearchPaper)
        .filter(ResearchPaper.is_reference.is_(True))
        .order_by(ResearchPaper.id.asc())
        .all()
    )
    return {"references": [_serialize_paper(r) for r in refs]}


@router.get("")
def list_papers(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(ResearchPaper).filter(ResearchPaper.is_reference.is_(False))
    if current_user:
        query = query.filter(ResearchPaper.user_id == current_user.id)
    papers = query.order_by(ResearchPaper.created_at.desc()).all()
    return {"papers": [_serialize_paper(p) for p in papers]}


@router.get("/{paper_id}")
def get_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Research paper not found")
    return {"paper": _serialize_paper(paper)}


@router.put("/{paper_id}/equations")
def update_paper_equations(
    paper_id: int,
    equations: List[str],
    db: Session = Depends(get_db),
):
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Research paper not found")

    db.query(ExtractedEquation).filter(ExtractedEquation.paper_id == paper.id).delete()
    db.query(AlgorithmFeature).filter(AlgorithmFeature.paper_id == paper.id).delete()
    db.flush()

    eq_items = [
        {
            "raw_text": eq.strip(),
            "latex_text": eq.strip(),
            "equation_number": f"({idx})",
            "context_text": paper.description or "",
            "operators": detect_operators_in_text(eq),
        }
        for idx, eq in enumerate(equations, start=1)
        if eq.strip()
    ]
    paper.extraction_status = "complete" if eq_items else "no_equations_found"
    _persist_equations_and_features(db, paper, eq_items, paper.extracted_text or "")
    db.commit()
    db.refresh(paper)
    return {"paper": _serialize_paper(paper)}
