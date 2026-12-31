import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_optional_user
from ..database import get_db
from ..engine.comparator import compare_algorithms
from ..engine.novelty import evaluate_novelty
from ..engine.similarity import calculate_similarity
from ..models import AnalysisResult, ComparisonHistory, ResearchPaper, User
from ..schemas import CompareRequest, NoteUpdate

router = APIRouter(prefix="/api/analysis", tags=["Comparison & Novelty Analysis"])


def _paper_to_engine_dict(paper: ResearchPaper) -> Dict[str, Any]:
    feat = paper.features
    eqs = sorted(paper.equations, key=lambda e: e.equation_index)
    all_ops = sorted({op for eq in eqs for op in (eq.operators or [])})
    all_syms = sorted({s["symbol"] for eq in eqs for s in (eq.symbols or [])})
    return {
        "id": paper.id,
        "title": paper.title,
        "short_code": paper.short_code,
        "extraction_status": paper.extraction_status,
        "equations": [
            {
                "raw_text": eq.raw_text,
                "canonical_text": eq.canonical_text,
                "operators": eq.operators or [],
                "symbols": eq.symbols or [],
            }
            for eq in eqs
        ],
        "features": {
            "position_update_mechanism": feat.position_update_mechanism if feat else "",
            "velocity_update_mechanism": feat.velocity_update_mechanism if feat else "",
            "population_initialization": feat.population_initialization if feat else "",
            "search_operators": feat.search_operators if feat else [],
            "exploration_mechanisms": feat.exploration_mechanisms if feat else [],
            "exploitation_mechanisms": feat.exploitation_mechanisms if feat else [],
            "parameter_adaptation": feat.parameter_adaptation if feat else "",
            "boundary_handling": feat.boundary_handling if feat else "",
            "fitness_evaluation": feat.fitness_evaluation if feat else "",
            "selection_strategy": feat.selection_strategy if feat else "",
            "workflow_type": feat.workflow_type if feat else "",
            "operator_names": all_ops,
            "symbol_names": all_syms,
        },
    }


def _serialize_analysis(res: AnalysisResult) -> Dict[str, Any]:
    paper_a = res.paper_a
    paper_b = res.paper_b
    return {
        "id": res.id,
        "report_code": res.report_code,
        "paper_a_id": res.paper_a_id,
        "paper_b_id": res.paper_b_id,
        "paper_a": {
            "id": paper_a.id,
            "title": paper_a.title,
            "short_code": paper_a.short_code,
            "category": paper_a.category,
            "description": paper_a.description,
            "equations_count": len(paper_a.equations),
            "extraction_status": paper_a.extraction_status,
        }
        if paper_a
        else None,
        "paper_b": {
            "id": paper_b.id,
            "title": paper_b.title,
            "short_code": paper_b.short_code,
            "category": paper_b.category,
            "citation": paper_b.citation,
            "equations_count": len(paper_b.equations),
            "extraction_status": paper_b.extraction_status,
        }
        if paper_b
        else None,
        "compared_references": res.compared_references or [],
        "overall_similarity": res.overall_similarity,
        "confidence_score": res.confidence_score,
        "novelty_classification": res.novelty_classification,
        "weights": res.weights or {},
        "dimension_scores": res.dimension_scores or [],
        "dimensions_12": res.dimensions_12 or [],
        "matching_equations": res.matching_equations or [],
        "different_equations": res.different_equations or [],
        "matching_operators": res.matching_operators or [],
        "different_operators": res.different_operators or [],
        "structural_similarities": res.structural_similarities or [],
        "important_differences": res.important_differences or [],
        "novelty_criteria": res.novelty_criteria or [],
        "novelty_explanation": res.novelty_explanation,
        "other_references_checked": res.other_references_checked or [],
        "extraction_incomplete": res.extraction_incomplete,
        "warnings": res.warnings or [],
        "researcher_note": res.researcher_note,
        "created_at": res.created_at.isoformat() if res.created_at else None,
    }


@router.post("/compare", status_code=status.HTTP_201_CREATED)
def run_comparison(
    payload: CompareRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    paper_a = db.query(ResearchPaper).filter(ResearchPaper.id == payload.paper_a_id).first()
    if not paper_a:
        raise HTTPException(status_code=404, detail="Paper A not found")

    custom_weights = payload.weights.model_dump() if payload.weights else None
    engine_a = _paper_to_engine_dict(paper_a)

    targets: List[ResearchPaper] = []
    if payload.paper_b_id is not None:
        paper_b = db.query(ResearchPaper).filter(ResearchPaper.id == payload.paper_b_id).first()
        if not paper_b:
            raise HTTPException(status_code=404, detail="Paper B not found")
        targets = [paper_b]
    else:
        query = db.query(ResearchPaper).filter(
            ResearchPaper.is_reference.is_(True),
            ResearchPaper.extraction_status == "complete",
        )
        if payload.reference_codes:
            upper_codes = [c.upper() for c in payload.reference_codes]
            query = query.filter(ResearchPaper.short_code.in_(upper_codes))
        targets = query.all()
        if not targets:
            raise HTTPException(
                status_code=400,
                detail="No comparable reference algorithms found in database.",
            )

    evaluated_targets = []
    for target in targets:
        engine_b = _paper_to_engine_dict(target)
        comp = compare_algorithms(engine_a, engine_b)
        sim = calculate_similarity(
            comp,
            extraction_status_a=paper_a.extraction_status,
            extraction_status_b=target.extraction_status,
            custom_weights=custom_weights,
        )
        nov = evaluate_novelty(
            comp,
            sim,
            paper_a_name=paper_a.short_code,
            paper_b_name=target.short_code,
        )
        evaluated_targets.append((target, comp, sim, nov))

    # Primary target is the closest match (highest overall_similarity)
    evaluated_targets.sort(key=lambda item: item[2]["overall_similarity"], reverse=True)
    primary_target, primary_comp, primary_sim, primary_nov = evaluated_targets[0]

    other_refs = [
        {
            "algorithm": t.short_code,
            "paper_id": t.id,
            "category": nov["classification"],
            "similarity": round(sim["overall_similarity"], 2),
            "decidingFactor": (
                comp["important_differences"][0]
                if comp["important_differences"]
                else (comp["structural_similarities"][0] if comp["structural_similarities"] else nov["summary_title"])
            ),
            "dimensions_12": comp["dimensions_12"],
        }
        for t, comp, sim, nov in evaluated_targets
    ]

    report_code = f"A-{uuid.uuid4().hex[:6].upper()}"
    result = AnalysisResult(
        report_code=report_code,
        user_id=current_user.id if current_user else None,
        paper_a_id=paper_a.id,
        paper_b_id=primary_target.id,
        compared_references=[t.short_code for t, _, _, _ in evaluated_targets],
        overall_similarity=primary_sim["overall_similarity"],
        confidence_score=primary_sim["confidence_score"],
        novelty_classification=primary_nov["classification"],
        weights=primary_sim["weights"],
        dimension_scores=primary_sim["dimension_similarities"],
        dimensions_12=primary_comp["dimensions_12"],
        matching_equations=primary_comp["matching_equations"],
        different_equations=primary_comp["different_equations"],
        matching_operators=primary_comp["matching_operators"],
        different_operators=primary_comp["different_operators"],
        structural_similarities=primary_comp["structural_similarities"],
        important_differences=primary_comp["important_differences"],
        novelty_criteria=primary_nov["novelty_criteria"],
        novelty_explanation=primary_nov["explanation"],
        other_references_checked=other_refs,
        extraction_incomplete=primary_sim["extraction_incomplete"],
        warnings=primary_sim["warnings"],
    )
    db.add(result)
    db.flush()

    db.add(
        ComparisonHistory(
            user_id=current_user.id if current_user else None,
            analysis_id=result.id,
            action_type="comparison_completed",
            summary=(
                f"Compared {paper_a.short_code} against {', '.join(result.compared_references)}: "
                f"{result.novelty_classification} ({result.overall_similarity:.2f})"
            ),
        )
    )
    db.commit()
    db.refresh(result)
    return _serialize_analysis(result)


@router.get("/history")
def get_analysis_history(
    category: Optional[str] = Query(None),
    reference: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(AnalysisResult)
    if current_user:
        query = query.filter(AnalysisResult.user_id == current_user.id)
    results = query.order_by(AnalysisResult.created_at.desc()).all()

    serialized = []
    for r in results:
        if category and category != "All categories" and r.novelty_classification != category:
            continue
        refs = r.compared_references or []
        if reference and reference != "All references" and reference not in refs:
            continue
        serialized.append(_serialize_analysis(r))

    return {"analyses": serialized}


@router.get("/results/{report_id}")
def get_analysis_result(report_id: str, db: Session = Depends(get_db)):
    result = None
    if report_id.isdigit():
        result = db.query(AnalysisResult).filter(AnalysisResult.id == int(report_id)).first()
    if not result:
        result = db.query(AnalysisResult).filter(AnalysisResult.report_code == report_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Analysis result not found")
    return _serialize_analysis(result)


@router.patch("/results/{report_id}")
def update_analysis_result(
    report_id: str,
    payload: NoteUpdate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    result = None
    if report_id.isdigit():
        result = db.query(AnalysisResult).filter(AnalysisResult.id == int(report_id)).first()
    if not result:
        result = db.query(AnalysisResult).filter(AnalysisResult.report_code == report_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Analysis result not found")

    if payload.researcher_note is not None:
        result.researcher_note = payload.researcher_note
    if payload.novelty_classification is not None:
        result.novelty_classification = payload.novelty_classification

    db.add(
        ComparisonHistory(
            user_id=current_user.id if current_user else None,
            analysis_id=result.id,
            action_type="researcher_review_updated",
            summary=f"Updated review metadata for {result.report_code}",
        )
    )
    db.commit()
    db.refresh(result)
    return _serialize_analysis(result)
