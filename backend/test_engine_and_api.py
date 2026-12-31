import io
import pytest
import pymupdf
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, get_db
from backend.main import app
from backend.seed import seed_reference_algorithms
from backend.engine.extractor import extract_document_content
from backend.engine.normalizer import parse_equation_to_sympy, check_algebraic_equivalence
from backend.engine.structural import extract_structural_features
from backend.engine.comparator import compare_algorithms
from backend.engine.similarity import calculate_similarity
from backend.engine.novelty import evaluate_novelty


def _make_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def _make_scanned_pdf() -> bytes:
    img = Image.new("RGB", (600, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), "x(t+1) = x(t) + w * v(t)", fill="black")
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(50, 50, 550, 250), stream=img_buf.getvalue())
    pdf_buf = io.BytesIO()
    doc.save(pdf_buf)
    doc.close()
    return pdf_buf.getvalue()


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_reference_algorithms(db)
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- Scenario 1: Mathematically equivalent equations with different variable names ---
def test_equivalent_equations_different_variables():
    eq_a = parse_equation_to_sympy("x(t+1) = x(t) + alpha * v(t)")
    eq_b = parse_equation_to_sympy("y(t+1) = y(t) + beta * u(t)")
    assert eq_a["is_valid"] is True
    assert eq_b["is_valid"] is True

    is_equiv, score, _ = check_algebraic_equivalence(eq_a, eq_b)
    assert is_equiv is True
    assert score == 1.0


# --- Scenario 2: Similar algorithm names, different mathematical update rules ---
def test_similar_names_different_update_rules():
    paper_a_text = """
    Modified PSO (MPSO-Trig)
    We propose a Modified PSO that replaces velocity with trigonometric oscillation:
    X(t+1) = X(t) + r_1 * sin(r_2) * |r_3 * P - X(t)|
    """
    paper_b_text = """
    Standard Particle Swarm Optimization (PSO)
    v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t))
    x_i(t+1) = x_i(t) + v_i(t+1)
    """
    ext_a = extract_document_content("mpso_trig.pdf", _make_pdf(paper_a_text))
    ext_b = extract_document_content("pso.pdf", _make_pdf(paper_b_text))

    parsed_a = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_a["equations"]]
    parsed_b = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_b["equations"]]
    feat_a = extract_structural_features(ext_a["text"], parsed_a)
    feat_b = extract_structural_features(ext_b["text"], parsed_b)

    comp = compare_algorithms(
        {"equations": parsed_a, "features": feat_a},
        {"equations": parsed_b, "features": feat_b},
    )
    sim = calculate_similarity(comp, ext_a["extraction_status"], ext_b["extraction_status"])
    nov = evaluate_novelty(comp, sim, "MPSO-Trig", "PSO")

    assert comp["core_scores"]["equation_similarity"] < 0.75
    assert nov["classification"] != "Potentially Equivalent"


# --- Scenario 3: Structurally similar algorithms with different parameter strategies ---
def test_structurally_similar_different_parameter_strategy():
    text_a = """
    Linearly Decreasing Weight PSO
    v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t))
    x_i(t+1) = x_i(t) + v_i(t+1)
    w(t) = w_max - (w_max - w_min) * t / T
    """
    text_b = """
    Canonical PSO with constant inertia
    v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t))
    x_i(t+1) = x_i(t) + v_i(t+1)
    """
    ext_a = extract_document_content("ldw_pso.txt", text_a.encode())
    ext_b = extract_document_content("pso.txt", text_b.encode())

    parsed_a = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_a["equations"]]
    parsed_b = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_b["equations"]]
    feat_a = extract_structural_features(ext_a["text"], parsed_a)
    feat_b = extract_structural_features(ext_b["text"], parsed_b)

    assert "linear decay" in feat_a["parameter_adaptation"].lower()
    assert "fixed" in feat_b["parameter_adaptation"].lower()

    comp = compare_algorithms(
        {"equations": parsed_a, "features": feat_a},
        {"equations": parsed_b, "features": feat_b},
    )
    sim = calculate_similarity(comp)
    assert sim["overall_similarity"] > 0.70
    assert comp["core_scores"]["parameter_strategy_similarity"] < 1.0


# --- Scenario 4: Genuinely different optimization mechanisms ---
def test_genuinely_different_mechanisms():
    pso_text = """
    v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t))
    x_i(t+1) = x_i(t) + v_i(t+1)
    """
    woa_text = """
    D = |C * X_star - X(t)|
    X(t+1) = D_prime * exp(b * l) * cos(2 * pi * l) + X_star
    """
    ext_a = extract_document_content("pso.txt", pso_text.encode())
    ext_b = extract_document_content("woa.txt", woa_text.encode())
    parsed_a = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_a["equations"]]
    parsed_b = [{**e, **parse_equation_to_sympy(e["raw_text"])} for e in ext_b["equations"]]
    feat_a = extract_structural_features(ext_a["text"], parsed_a)
    feat_b = extract_structural_features(ext_b["text"], parsed_b)

    comp = compare_algorithms(
        {"equations": parsed_a, "features": feat_a},
        {"equations": parsed_b, "features": feat_b},
    )
    sim = calculate_similarity(comp)
    assert sim["overall_similarity"] < 0.55


# --- Scenario 5: Scanned PDF handling ---
def test_scanned_pdf_honest_handling():
    scanned_bytes = _make_scanned_pdf()
    ext = extract_document_content("scanned_paper.pdf", scanned_bytes)
    assert ext["success"] is True
    assert ext["image_only_pages"] == 1
    if not ext["ocr_available"]:
        assert ext["extraction_status"] == "incomplete_ocr_unavailable"
        assert len(ext["extraction_warnings"]) >= 1


# --- Scenario 6: Incomplete / unreadable mathematical content ---
def test_incomplete_math_content_reduces_confidence():
    prose_only = _make_pdf(
        "This paper discusses a nature-inspired metaheuristic optimizer at a high level without mathematical formulas."
    )
    ext = extract_document_content("prose_only.pdf", prose_only)
    assert ext["extraction_status"] == "no_equations_found"

    comp = compare_algorithms({"equations": [], "features": {}}, {"equations": [], "features": {}})
    sim = calculate_similarity(comp, ext["extraction_status"], "complete")
    nov = evaluate_novelty(comp, sim, "ProseAlg", "PSO")

    assert sim["extraction_incomplete"] is True
    assert sim["confidence_score"] <= 0.30
    assert nov["classification"] == "Insufficient Evidence"


# --- Scenario 7: Full Auth, Upload, Compare, History, and Dashboard API workflow ---
def test_full_api_workflow(client):
    # Register & Login
    reg = client.post(
        "/api/auth/register",
        json={"name": "Dr. Researcher", "email": "researcher@uni.edu", "password": "securepassword"},
    )
    assert reg.status_code == 201
    token = reg.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Upload Paper A (PDF)
    pdf_a = _make_pdf(
        """
        Custom Swarm Optimizer (CSO)
        The velocity update rule is:
        v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t)) (1)
        The position update rule is:
        x_i(t+1) = x_i(t) + v_i(t+1) (2)
        Fitness function f(x) evaluates the population.
        """
    )
    up_a = client.post(
        "/api/papers/upload",
        files={"file": ("cso_paper.pdf", pdf_a, "application/pdf")},
        data={"title": "Custom Swarm Optimizer", "short_code": "CSO"},
        headers=headers,
    )
    assert up_a.status_code == 201
    paper_a = up_a.json()["paper"]
    assert len(paper_a["equations"]) >= 2

    # Compare Paper A against PSO & GWO
    cmp_res = client.post(
        "/api/analysis/compare",
        json={"paper_a_id": paper_a["id"], "reference_codes": ["PSO", "GWO"]},
        headers=headers,
    )
    assert cmp_res.status_code == 201
    report = cmp_res.json()
    assert report["paper_b"]["short_code"] == "PSO"
    assert report["overall_similarity"] > 0.70
    assert len(report["dimensions_12"]) == 12

    # Retrieve Result & History & Dashboard
    get_res = client.get(f"/api/analysis/results/{report['report_code']}", headers=headers)
    assert get_res.status_code == 200

    hist = client.get("/api/analysis/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["analyses"]) == 1

    dash = client.get("/api/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["stats"]["algorithms_analysed"] == 1
    assert dash.json()["stats"]["comparisons_performed"] == 1
