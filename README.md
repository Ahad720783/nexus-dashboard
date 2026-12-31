# MetaEquiv — Automatic Equivalence Detection and Novelty Evaluation of Nature-Inspired Metaheuristic Optimization Algorithms

MetaEquiv is a research-oriented full-stack application for extracting mathematical update equations from optimization papers, normalizing them symbolically with **SymPy**, analyzing 12 algorithmic structural dimensions, computing transparent weighted similarity scores, evaluating evidence-based novelty, and persisting all analyses in **MySQL**.

---

## 1. Project Architecture

- **Frontend (`src/`)**: React 18 + Vite + Tailwind CSS + React Router v6 + Lucide Icons.
  - Preserves a clean academic dashboard UI across Sign-In, Overview Dashboard, Add Algorithm (PDF/DOCX/TXT upload or manual equation entry), Equation Representation, Structural Features, Comparison Matrix, Equivalence Result, Novelty Evaluation, Detailed Report, History, and Reference Library.
- **Backend (`backend/`)**: FastAPI + SQLAlchemy 2.0 + Alembic + PyMySQL + PyMuPDF + SymPy.
  - `backend/engine/extractor.py`: Extracts text, LaTeX/plain-text equations, numbering, context, and operators from PDF, DOCX, and TXT using PyMuPDF (`pymupdf`), with optional Tesseract OCR fallback (`pytesseract`) for scanned PDFs.
  - `backend/engine/normalizer.py`: Parses equations into SymPy expressions, classifies symbol roles, normalizes variables/parameters to canonical forms, checks algebraic equivalence up to variable/parameter renaming, and computes SymPy AST structural similarity.
  - `backend/engine/structural.py`: Extracts 12 algorithmic structural dimensions (position update, velocity update, initialization, search operators, exploration, exploitation, parameter adaptation, boundary handling, fitness evaluation, selection/replacement, workflow).
  - `backend/engine/comparator.py`: Compares two papers across equations, operators, and all 12 structural dimensions.
  - `backend/engine/similarity.py`: Computes configurable weighted similarity (default: 30% equation, 25% update rule, 20% search mechanism, 10% operators, 10% parameter strategy, 5% workflow) and reduces confidence when extraction is incomplete.
  - `backend/engine/novelty.py`: Assigns evidence-based classifications (`Potentially Equivalent`, `Highly Similar`, `Structurally Similar`, `Partially Novel`, `Potentially Novel`, `Insufficient Evidence`).
- **Database (`MySQL 8.0`)**: Relational schema (`users`, `research_papers`, `extracted_equations`, `algorithm_features`, `analysis_results`, `comparison_history`) managed via SQLAlchemy and Alembic migrations (`backend/alembic/`).

---

## 2. Prerequisites & Installation

- **Node.js** v18+ and **npm**
- **Python** 3.10+
- **MySQL Server** 8.0+
- *(Optional)* **Tesseract OCR** binary installed and on `PATH` for scanned/image-based PDF equation extraction.

### Backend Setup

```bash
# Activate virtual environment
backend\.venv\Scripts\activate  # Windows
# source backend/.venv/bin/activate  # Linux/macOS

# Install Python dependencies
pip install -r backend/requirements.txt
```

### Frontend Setup

```bash
npm install
```

---

## 3. MySQL & Environment Configuration

1. Create the MySQL database:
   ```sql
   CREATE DATABASE metaequiv CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. Configure environment variables in `.env` (at project root):
   ```env
   VITE_API_BASE_URL=
   DATABASE_URL=mysql+pymysql://<username>:<password>@127.0.0.1:3306/metaequiv
   JWT_SECRET_KEY=replace-with-a-strong-secret-key
   ACCESS_TOKEN_EXPIRE_MINUTES=1440
   ```

3. Run Alembic database migrations:
   ```bash
   alembic upgrade head
   ```
   *(The FastAPI lifespan hook also runs `Base.metadata.create_all` and seeds the 34 reference algorithms into `research_papers` on startup.)*

---

## 4. Running the Application

### Start Backend (FastAPI on port 8000)

```bash
backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Start Frontend (Vite on port 3000)

```bash
npm run dev
```

Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## 5. Key API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register institutional user (bcrypt + JWT) |
| `POST` | `/api/auth/login` | Authenticate user and issue JWT |
| `POST` | `/api/auth/guest` | Start read-only guest session |
| `GET` | `/api/auth/me` | Get current authenticated user |
| `POST` | `/api/algorithms/validate-file` | Validate whether a document describes a metaheuristic |
| `POST` | `/api/papers/upload` | Upload PDF/DOCX/TXT, extract equations, normalize with SymPy, extract features, persist in MySQL |
| `POST` | `/api/papers/manual` | Create paper from manually entered equations |
| `GET` | `/api/papers/references` | List indexed reference metaheuristics |
| `PUT` | `/api/papers/{id}/equations` | Re-parse edited equations with SymPy |
| `POST` | `/api/analysis/compare` | Compare Paper A against Paper B or reference algorithms with configurable weights |
| `GET` | `/api/analysis/results/{report_code}` | Retrieve persisted comparison & novelty report |
| `PATCH` | `/api/analysis/results/{report_code}` | Save researcher review notes |
| `GET` | `/api/analysis/history` | List persisted analysis history |
| `GET` | `/api/dashboard/overview` | Live MySQL dashboard statistics and recent analyses |

---

## 6. Mathematical Comparison Methodology

1. **Extraction**: PyMuPDF extracts text blocks, LaTeX environments, inline `$...$`, and plain-text/Unicode update equations while preserving numbering and context.
2. **Canonical Normalization**: SymPy parses each equation and normalizes state variables (`x(t+1)`, `y(t+1)` -> `S_0_next`; `x(t)`, `y(t)` -> `S_0`) and parameters (`alpha`, `beta` -> `P_0`).
3. **Algebraic Equivalence**: Two equations are equivalent if `sympy.simplify(rhs_a - rhs_b) == 0` under canonical normalization or role-consistent symbol bijection.
4. **Structural & Weighted Scoring**: Combines equation similarity (30%), update rule (25%), search mechanism (20%), operators (10%), parameter strategy (10%), and workflow (5%).

---

## 7. Testing

```bash
backend\.venv\Scripts\python.exe -m pytest -v backend/test_validator.py backend/test_engine_and_api.py
npm run build
```

---

## 8. Known Limitations

- **Scanned PDFs**: OCR fallback relies on the external `tesseract` binary (`pytesseract`). If Tesseract is not installed on the host, scanned/image-only PDFs report `incomplete_ocr_unavailable` and reduced confidence rather than fabricating equations.
- **Complex Multi-Line Pseudocode**: Some papers express update rules only in algorithmic pseudocode blocks or custom notation that may require manual review/editing in the Equation Representation step.
- **Global Novelty**: A `Potentially Novel` verdict indicates distinction relative to the compared papers and indexed reference library, not exhaustive proof across all unpublished or unindexed literature.
