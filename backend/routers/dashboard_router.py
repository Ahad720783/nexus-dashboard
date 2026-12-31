from collections import Counter
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_optional_user
from ..database import get_db
from ..models import AnalysisResult, ResearchPaper, User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    papers_q = db.query(ResearchPaper).filter(ResearchPaper.is_reference.is_(False))
    analyses_q = db.query(AnalysisResult)
    if current_user:
        papers_q = papers_q.filter(ResearchPaper.user_id == current_user.id)
        analyses_q = analyses_q.filter(AnalysisResult.user_id == current_user.id)

    algorithms_analysed = papers_q.count()
    all_analyses = analyses_q.order_by(AnalysisResult.created_at.desc()).all()
    comparisons_performed = len(all_analyses)

    counts = Counter(a.novelty_classification for a in all_analyses)
    equivalent_or_similar = counts.get("Potentially Equivalent", 0) + counts.get("Highly Similar", 0)
    potentially_novel = counts.get("Potentially Novel", 0) + counts.get("Partially Novel", 0)

    ref_papers = (
        db.query(ResearchPaper)
        .filter(ResearchPaper.is_reference.is_(True))
        .order_by(ResearchPaper.id.asc())
        .all()
    )

    recent_analyses = [
        {
            "id": a.report_code,
            "db_id": a.id,
            "algorithm": a.paper_a.title if a.paper_a else "Uploaded Paper",
            "short_code": a.paper_a.short_code if a.paper_a else "",
            "sourceInfo": (
                f"{len(a.paper_a.equations)} equation(s) extracted"
                if a.paper_a
                else "0 equations"
            ),
            "comparedWithText": ", ".join(a.compared_references or []),
            "category": a.novelty_classification,
            "similarity": a.overall_similarity,
            "confidence": a.confidence_score,
            "analysed": a.created_at.strftime("%d %b %Y") if a.created_at else "",
        }
        for a in all_analyses[:5]
    ]

    distribution_categories = [
        ("Potentially Equivalent", "bg-rose-500"),
        ("Highly Similar", "bg-amber-500"),
        ("Structurally Similar", "bg-blue-600"),
        ("Partially Novel", "bg-cyan-500"),
        ("Potentially Novel", "bg-emerald-500"),
        ("Insufficient Evidence", "bg-slate-400"),
    ]
    outcome_distribution = [
        {"category": cat, "count": counts.get(cat, 0), "dot": dot}
        for cat, dot in distribution_categories
    ]

    return {
        "stats": {
            "algorithms_analysed": algorithms_analysed,
            "comparisons_performed": comparisons_performed,
            "equivalent_or_similar": equivalent_or_similar,
            "potentially_novel": potentially_novel,
            "reference_count": len(ref_papers),
        },
        "recent_analyses": recent_analyses,
        "outcome_distribution": outcome_distribution,
        "reference_preview": [
            {"code": r.short_code, "name": r.title}
            for r in ref_papers[:7]
        ],
    }
