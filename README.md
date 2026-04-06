# 🏏 IPL Fantasy AI — GullyCricket Team Generator

> An AI-powered IPL fantasy cricket team generator that uses **Claude AI** to analyze player form, pitch conditions, toss outcomes, and contest strategy to recommend the optimal 6-player team for the **GullyCricket** platform.

![Tech Stack](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Anthropic](https://img.shields.io/badge/Claude_AI-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)

---

## 📱 What Is This?

GullyCricket is a fantasy cricket platform where users select **6 players** (not 11 like Dream11) within a **100-credit budget**, with a Captain (2x points) and Vice Captain (1.5x points).

This app automates the hardest part — **picking the optimal team** — using Claude AI to reason through 11 different factors and return the best possible 6-player combination for any IPL match.

---

## ✨ Features

- 🏏 **Live IPL 2026 Data** — fetches upcoming matches and full squad data via CricAPI
- 🤖 **AI Team Generation** — Claude AI analyzes 11 factors to pick the optimal 6 players
- 🏆 **Contest Strategy** — distinct strategies for H2H, Small League, and Grand League
- 🪙 **Toss Integration** — auto-fetches toss result or accepts manual input
- ⚡ **Impact Player Rule** — accounts for IPL 2026's impact player substitution rule
- 💰 **Credit Optimization** — enforces 100-credit budget with automatic retry if exceeded
- 🚫 **Skip & Free Pick** — exclude players or mark them as 0-credit picks
- 📊 **Team History** — saves all generated teams per match for comparison
- 🔄 **Pre-toss & Post-toss** — generates teams for both scenarios

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18 + Vite + Tailwind CSS |
| **Backend** | FastAPI + Python 3.14 |
| **Database** | PostgreSQL |
| **AI Engine** | Anthropic Claude API (claude-sonnet-4) |
| **Cricket Data** | CricAPI |
| **ORM** | SQLAlchemy |

---

## 🏗️ Architecture




User selects IPL match
↓
Backend fetches squads from CricAPI
↓
User enters player credits from GullyCricket app
↓
User selects contest type + toss result
↓
Claude AI analyzes all 11 factors
↓
Returns optimal 6 players + C/VC + reasoning
↓
Team saved to PostgreSQL for reference




---

## 🧠 AI Factors Analyzed

Claude reasons through all 11 factors before selecting a team:

1. **Recent Form** — last 5 match performance (runs, wickets, strike rate)
2. **Toss Result** — batting/fielding first advantage + dew factor
3. **Pitch & Venue** — batting-friendly vs bowling-friendly conditions
4. **Credit Efficiency** — expected fantasy points per credit spent
5. **Head-to-Head** — player performance vs this specific opponent
6. **Batting Position** — openers face more balls = more scoring opportunity
7. **Match Role** — death bowler, finisher, powerplay specialist
8. **Contest Strategy** — safe picks for H2H, differentials for Grand League
9. **Ownership Estimation** — avoid high-ownership captains in Grand League
10. **Impact Player Rule** — IPL 2026 substitution implications
11. **Player Availability** — confirmed in Playing XI

---

## 🎯 GullyCricket Rules Enforced

| Rule | Value |
|---|---|
| Team Size | Exactly 6 players |
| Credit Budget | ≤ 100 credits |
| Credit Range | 0–30 per player |
| Captain | 1 required (2x points) |
| Vice Captain | 1 required (1.5x points) |
| Role Limits | None (unlike Dream11) |
| Team Limits | Players from both teams allowed |

---

## 📁 Project Structure










ipl-fantasy-ai/
├── README.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   └── app/
│       ├── main.py              # FastAPI app entry point
│       ├── database.py          # PostgreSQL connection
│       ├── models/
│       │   └── db_models.py     # SQLAlchemy table definitions
│       ├── routes/
│       │   ├── matches.py       # GET /matches, toss endpoints
│       │   ├── players.py       # GET /players, credit endpoints
│       │   └── team.py          # POST /team/generate
│       └── services/
│           ├── cricket_api.py   # CricAPI integration
│           └── ai_service.py    # Claude AI prompt + team generation
└── frontend/
└── src/
├── App.jsx              # Route definitions
├── api.js               # Backend API calls
└── pages/
├── MatchSelector.jsx  # Match list with date sorting
├── TeamBuilder.jsx    # Credit input + team config
└── TeamResult.jsx     # AI team display




---

## 🗄️ Database Schema
```sql
match_cache          -- IPL match data cached from CricAPI
player_cache         -- Player squads cached from CricAPI
user_credit_inputs   -- Credits manually entered by user per match
saved_teams          -- AI-generated teams stored for reference
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 15
- Anthropic API key
- CricAPI key (free tier at cricapi.com)

### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your actual keys

# Start server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

### Database Setup
```sql
-- Run in pgAdmin or psql
CREATE DATABASE fantasy_db;
GRANT ALL PRIVILEGES ON DATABASE fantasy_db TO your_user;

-- Tables are auto-created on first server start
-- via SQLAlchemy's create_all()
```

---

## 🔑 Environment Variables

Create `backend/.env` using `backend/.env.example` as template:
```env
DATABASE_URL=postgresql://username:password@localhost:5433/fantasy_db
ANTHROPIC_API_KEY=your_anthropic_api_key
CRICKET_API_KEY=your_cricapi_key
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Server health check |
| GET | `/matches/` | Fetch upcoming IPL matches |
| GET | `/matches/{id}` | Single match details |
| GET | `/matches/{id}/toss` | Auto-fetch toss result |
| PUT | `/matches/{id}/toss` | Manual toss input |
| GET | `/players/{match_id}` | Fetch both team squads |
| POST | `/players/{match_id}/credits` | Save user-entered credits |
| GET | `/players/{match_id}/credits` | Retrieve saved credits |
| POST | `/team/generate` | Generate AI team |
| GET | `/team/saved/{match_id}` | View saved teams |

---

## 🎮 How to Use

1. **Select a match** from the upcoming IPL 2026 schedule
2. **Open GullyCricket app** and note each player's credit value
3. **Enter credits** in the app for players you want the AI to consider
4. **Mark players** as Skip (exclude) or FREE (0 credits) as needed
5. **Select contest type** — Head to Head, Small League, or Grand League
6. **Enter toss result** if it has happened (optional)
7. **Generate team** — Claude AI picks the optimal 6 players within budget
8. **Copy the team** to GullyCricket before match starts

---

## 💡 Contest Strategy Guide

| Contest | Risk | Approach | Captain Strategy |
|---|---|---|---|
| Head to Head | 🟢 Low | Safe, consistent players | Most reliable scorer |
| Small League | 🟡 Medium | 4 safe + 2 differentials | High ceiling, moderate risk |
| Grand League | 🔴 High | Bold differentials | Low ownership (<40%), high ceiling |

---

## 🔄 Retry Logic

If Claude generates a team exceeding the 100-credit budget:
- The system automatically retries up to **3 times**
- Each retry adds a stricter budget warning to the prompt
- Users never see a budget error — it's handled silently

---

## 🏆 Portfolio Context

This project was built as a portfolio piece demonstrating:

- **AI/LLM Integration** — prompt engineering, structured outputs, retry logic
- **FastAPI** — RESTful API design, dependency injection, SQLAlchemy ORM
- **React** — hooks, routing, state management, API integration
- **PostgreSQL** — schema design, caching strategy, upsert patterns
- **System Design** — separation of concerns, service layer architecture
- **Real-world constraints** — handling API limitations, data caching, fallback logic

---

## 👨‍💻 Author

**Prathamesh Raut**
AI/Backend Engineer

- Built with hands-on experience from working at Dream11 — the world's largest fantasy cricket platform
- Uses the same tech stack as production AI applications

---

## 📄 License

MIT License — feel free to use this project for learning and portfolio purposes.
