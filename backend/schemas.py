from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: Optional[str] = "Institutional Reviewer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    user: Dict[str, Any]
    token: str


class PaperManualCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    short_code: str = Field(..., min_length=1, max_length=64)
    category: str = "Swarm-based"
    description: Optional[str] = None
    equations: List[str] = Field(default_factory=list)


class EquationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equation_index: int
    equation_number: Optional[str] = None
    raw_text: str
    latex_text: Optional[str] = None
    canonical_text: Optional[str] = None
    sympy_repr: Optional[str] = None
    context_text: Optional[str] = None
    operators: List[str] = Field(default_factory=list)
    symbols: List[Dict[str, Any]] = Field(default_factory=list)
    is_valid_sympy: bool


class SimilarityWeights(BaseModel):
    equation_similarity: float = 0.30
    update_rule_similarity: float = 0.25
    search_mechanism_similarity: float = 0.20
    operator_similarity: float = 0.10
    parameter_strategy_similarity: float = 0.10
    workflow_similarity: float = 0.05


class CompareRequest(BaseModel):
    paper_a_id: int
    paper_b_id: Optional[int] = None
    reference_codes: List[str] = Field(default_factory=list)
    weights: Optional[SimilarityWeights] = None


class NoteUpdate(BaseModel):
    researcher_note: Optional[str] = None
    novelty_classification: Optional[str] = None
