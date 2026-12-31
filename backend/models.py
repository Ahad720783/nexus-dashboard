from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(64), default="Institutional Reviewer", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    papers = relationship("ResearchPaper", back_populates="owner", cascade="all, delete-orphan")
    analyses = relationship("AnalysisResult", back_populates="user", cascade="all, delete-orphan")
    history_logs = relationship("ComparisonHistory", back_populates="user", cascade="all, delete-orphan")


class ResearchPaper(Base):
    __tablename__ = "research_papers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    short_code = Column(String(64), nullable=False, index=True)
    category = Column(String(100), default="Swarm-based", nullable=False)
    description = Column(Text, nullable=True)
    filename = Column(String(255), nullable=True)
    file_size = Column(Integer, default=0, nullable=False)
    extracted_text = Column(Text, nullable=True)
    extraction_status = Column(String(64), default="complete", nullable=False)
    extraction_warnings = Column(JSON, default=list)
    is_reference = Column(Boolean, default=False, nullable=False, index=True)
    citation = Column(String(255), nullable=True)
    author = Column(String(150), nullable=True)
    year = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    owner = relationship("User", back_populates="papers")
    equations = relationship("ExtractedEquation", back_populates="paper", cascade="all, delete-orphan")
    features = relationship("AlgorithmFeature", back_populates="paper", uselist=False, cascade="all, delete-orphan")


class ExtractedEquation(Base):
    __tablename__ = "extracted_equations"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False, index=True)
    equation_index = Column(Integer, nullable=False)
    equation_number = Column(String(32), nullable=True)
    raw_text = Column(Text, nullable=False)
    latex_text = Column(Text, nullable=True)
    canonical_text = Column(Text, nullable=True)
    sympy_repr = Column(Text, nullable=True)
    context_text = Column(Text, nullable=True)
    operators = Column(JSON, default=list)
    symbols = Column(JSON, default=list)
    is_valid_sympy = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    paper = relationship("ResearchPaper", back_populates="equations")


class AlgorithmFeature(Base):
    __tablename__ = "algorithm_features"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), unique=True, nullable=False)
    position_update_mechanism = Column(String(255), nullable=True)
    velocity_update_mechanism = Column(String(255), nullable=True)
    population_initialization = Column(String(255), nullable=True)
    search_operators = Column(JSON, default=list)
    exploration_mechanisms = Column(JSON, default=list)
    exploitation_mechanisms = Column(JSON, default=list)
    parameter_adaptation = Column(String(255), nullable=True)
    boundary_handling = Column(String(255), nullable=True)
    fitness_evaluation = Column(String(255), nullable=True)
    selection_strategy = Column(String(255), nullable=True)
    workflow_type = Column(String(255), nullable=True)
    feature_vector = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    paper = relationship("ResearchPaper", back_populates="features")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(32), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    paper_a_id = Column(Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False)
    paper_b_id = Column(Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False)
    compared_references = Column(JSON, default=list)
    overall_similarity = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False)
    novelty_classification = Column(String(64), nullable=False)
    weights = Column(JSON, default=dict)
    dimension_scores = Column(JSON, default=list)
    dimensions_12 = Column(JSON, default=list)
    matching_equations = Column(JSON, default=list)
    different_equations = Column(JSON, default=list)
    matching_operators = Column(JSON, default=list)
    different_operators = Column(JSON, default=list)
    structural_similarities = Column(JSON, default=list)
    important_differences = Column(JSON, default=list)
    novelty_criteria = Column(JSON, default=list)
    novelty_explanation = Column(Text, nullable=False)
    other_references_checked = Column(JSON, default=list)
    extraction_incomplete = Column(Boolean, default=False, nullable=False)
    warnings = Column(JSON, default=list)
    researcher_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="analyses")
    paper_a = relationship("ResearchPaper", foreign_keys=[paper_a_id])
    paper_b = relationship("ResearchPaper", foreign_keys=[paper_b_id])
    history_entries = relationship("ComparisonHistory", back_populates="analysis", cascade="all, delete-orphan")


class ComparisonHistory(Base):
    __tablename__ = "comparison_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(64), default="comparison_completed", nullable=False)
    summary = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="history_logs")
    analysis = relationship("AnalysisResult", back_populates="history_entries")
