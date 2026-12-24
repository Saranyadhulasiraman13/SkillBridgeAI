# AI-Powered Prep & Deploy Portal for Account-Ready Associates

A complete, beginner-friendly full-stack web application that helps IT service companies prepare associates for specific client accounts through skill gap analysis, targeted learning resources, automated MCQ assessments, trainer-evaluated mock interviews, and printable deployment readiness reports.

---

## 1. Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js
- **Backend:** Python FastAPI + Uvicorn + Pydantic
- **Database:** SQLite (`prep_deploy.db`, auto-created and seeded on first startup)
- **AI Engine:** Rule-based logic in `backend/ai_engine.py` (isolated and ready for optional LLM API integration)

---

## 2. Project Structure

```text
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, lifespan DB init, static file serving
│   ├── database.py          # SQLite schema (12 tables) & demonstration seed data
│   ├── models.py            # Pydantic request/validation schemas
│   ├── ai_engine.py         # Rule-based skill gap, interview questions & readiness logic
│   └── routes/
│       ├── accounts.py      # Module 2: Client Account CRUD
│       ├── associates.py    # Module 3: Associate Profile CRUD
│       ├── analysis.py      # Module 4 & 5: Skill Gap Analysis & Learning Resources
│       ├── assessments.py   # Module 6: MCQ Assessment & Auto-Grading
│       ├── interviews.py    # Module 7: Mock Interview & Trainer Review
│       └── reports.py       # Module 1 & 8: Dashboard Stats & Readiness Reports
├── frontend/
│   ├── index.html           # Single-page portal with sidebar navigation
│   ├── css/styles.css       # Corporate blue/white/light-gray theme & print styles
│   └── js/                  # Modular frontend logic for all 8 modules
├── requirements.txt
├── README.md
└── PROJECT_STATUS.md
```

---

## 3. Installation & Execution

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the FastAPI server:**
   ```bash
   python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```

3. **Open the Portal in your browser:**
   - Web Application: `http://127.0.0.1:8000`
   - Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`

> **Note:** On first startup, `prep_deploy.db` is created automatically with 3 sample client accounts (`ABC Banking`, `Global Retail Cloud`, `HealthCare Analytics`), 3 sample associates (`Aarav Sharma`, `Priya Nair`, `Rohan Verma`), 20 MCQ questions, and 11 learning resources.

---

## 4. Readiness Scoring Rule

$$\text{Overall Score} = (\text{Assessment Score} \times 0.6) + (\text{Mock Interview Score} \times 0.4)$$

An associate is marked **READY** if:
1. Their technical assessment is completed,
2. Their mock interview has been evaluated by a trainer,
3. `Overall Score >= Account Pass Mark`, **AND**
4. All mandatory skill requirements for the selected client account are satisfied.

Otherwise, the status is **NEEDS IMPROVEMENT** with a clear explanation of the exact gaps.

---

## 5. API Endpoint Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/dashboard/stats` | Dashboard KPIs, chart data, and recent assessment activities |
| `GET` | `/api/accounts` | List all client accounts and their required technologies |
| `POST` | `/api/accounts` | Create a new client account |
| `PUT` | `/api/accounts/{id}` | Update an existing client account |
| `DELETE` | `/api/accounts/{id}` | Delete a client account |
| `GET` | `/api/associates` | List all registered associates |
| `POST` | `/api/associates` | Register a new associate profile |
| `PUT` | `/api/associates/{id}` | Update an associate's profile, account, and skills |
| `DELETE` | `/api/associates/{id}` | Delete an associate |
| `GET` | `/api/skill-gap/{associate_id}` | Compare associate skills against account requirements |
| `GET` | `/api/learning/resources` | List learning resources (highlights weak-topic recommendations) |
| `POST` | `/api/learning/progress` | Mark a learning resource as completed or incomplete |
| `GET` | `/api/assessments/questions` | Fetch MCQ questions for an account or technology |
| `POST` | `/api/assessments/submit` | Submit MCQ answers, auto-grade, and return explanations |
| `GET` | `/api/assessments/history/{associate_id}` | View past assessment attempts |
| `GET` | `/api/interviews/questions/{account_id}` | Get mock interview questions for a client account |
| `GET` | `/api/interviews` | List mock interview submissions |
| `POST` | `/api/interviews/submit` | Submit descriptive mock interview answers |
| `PUT` | `/api/interviews/{id}/evaluate` | Trainer evaluation (score 0–100 + feedback) |
| `GET` | `/api/reports/readiness/{associate_id}` | Generate and retrieve the deployment readiness report |
