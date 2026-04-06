from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models.db_models import MatchCache, PlayerCache, UserCreditInput, SavedTeam
from app.services.ai_service import generate_team

router = APIRouter(prefix="/team", tags=["Team Generation"])


class GenerateTeamRequest(BaseModel):
    """
    Defines exactly what data the frontend must send
    when requesting a team generation.

    Why Pydantic BaseModel?
    → FastAPI uses Pydantic for request validation
    → If frontend sends wrong data types, FastAPI
      automatically returns a clear error message
    → No manual validation code needed

    Optional fields have default values —
    frontend doesn't have to send them.
    """
    match_id: str
    contest_type: str           # "h2h", "small_league", "grand_league"
    toss_winner: Optional[str] = None
    toss_election: Optional[str] = None   # "bat" or "field"

    # Optional ownership hints for Grand League
    # Format: {"Rohit Sharma": 72, "Bumrah": 65}
    ownership_hints: Optional[dict] = None


@router.post("/generate")
def generate_fantasy_team(
    request: GenerateTeamRequest,
    db: Session = Depends(get_db)
):
    """
    Main endpoint — generates optimal GullyCricket team using Claude AI.

    Flow:
    1. Validate contest_type
    2. Fetch match data from our cache
    3. Fetch all players for this match
    4. Fetch user-entered credits for this match
    5. Merge credits into player data
    6. Build toss context
    7. Call Claude AI
    8. Validate response
    9. Save team to saved_teams table
    10. Return team to frontend
    """

    # Step 1 — Validate contest type
    valid_contest_types = ["h2h", "small_league", "grand_league"]
    if request.contest_type not in valid_contest_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid contest_type. Must be one of: {valid_contest_types}"
        )

    # Step 2 — Fetch match from cache
    match = db.query(MatchCache).filter(
        MatchCache.match_id == request.match_id
    ).first()

    if not match:
        raise HTTPException(
            status_code=404,
            detail="Match not found. Call GET /matches/ first to populate cache."
        )

    # Step 3 — Fetch all players for this match's teams
    players = db.query(PlayerCache).filter(
        PlayerCache.team.in_([match.team1, match.team2])
    ).all()

    if not players:
        raise HTTPException(
            status_code=404,
            detail="No players found. Call GET /players/{match_id} first."
        )

    # Step 4 — Fetch user-entered credits for this match
    # These are stored in user_credit_inputs table
    credit_entries = db.query(UserCreditInput).filter(
        UserCreditInput.match_id == request.match_id
    ).all()

    # Build a lookup dictionary for fast credit access
    # Format: {player_id: credits_value}
    credits_lookup = {
        entry.player_id: entry.credits
        for entry in credit_entries
    }

    print(f"=== DEBUG: Credits entered for {len(credits_lookup)} players ===")

    # Step 5 — Merge credits into player data
    # Convert DB objects to dicts and inject credits
    players_with_credits = []
    for player in players:
        # Get credit value — user entered > db stored > None
        merged_credits = credits_lookup.get(player.player_id, player.credits)

        # Why filter null credits here?
        # → Sending null-credit players to Claude adds noise
        # → Claude might hallucinate credits for them
        # → Only players with actual credit values are valid picks
        # → 0 credits IS valid — only None means "not assigned yet"
        if merged_credits is None:
            continue    # skip — no credits entered for this player

        player_dict = {
            "player_id": player.player_id,
            "name": player.name,
            "role": player.role,
            "team": player.team,
            "country": player.stats_json.get("country", "") if player.stats_json else "",
            "stats_json": player.stats_json or {},
            "credits": merged_credits
        }
        players_with_credits.append(player_dict)

    print(f"=== DEBUG: Players with credits: {len(players_with_credits)} ===")
    print(f"=== DEBUG: Zero credit players: {sum(1 for p in players_with_credits if p['credits'] == 0)} ===")

    # Safety check — need at least 6 players with credits to form a team
    if len(players_with_credits) < 6:
        raise HTTPException(
            status_code=400,
            detail=f"Only {len(players_with_credits)} players have credits assigned. "
                f"Need at least 6. Please enter credits for more players."
        )

    # Step 6 — Build toss context
    # Priority: request body > database cache > None
    toss_data = None

    if request.toss_winner and request.toss_election:
        # User provided toss in this request
        toss_data = {
            "toss_winner": request.toss_winner,
            "toss_election": request.toss_election
        }
    elif match.toss_winner:
        # Toss was previously cached from API or manual input
        toss_data = {
            "toss_winner": match.toss_winner,
            "toss_election": match.toss_election
        }
    # else toss_data stays None → pre-toss generation

    # Step 7 — Prepare match data dict for AI
    match_data = {
        "match_id": match.match_id,
        "team1": match.team1,
        "team2": match.team2,
        "venue": match.venue,
        "match_date": match.match_date,
    }

    # Step 8 — Call Claude AI
    print(f"=== DEBUG: Sending {len(players_with_credits)} players to Claude ===")

    result = generate_team(
        match_data=match_data,
        players=players_with_credits,
        contest_type=request.contest_type,
        toss_data=toss_data,
        ownership_hints=request.ownership_hints
    )

    # Step 9 — Handle AI failure
    if not result["success"]:
        raise HTTPException(
            status_code=500,
            detail=result["error"]
        )

    team_data = result["data"]

    # Step 10 — Save generated team to database
    # This lets user review past teams
    saved_team = SavedTeam(
        match_id=request.match_id,
        team_json=team_data["team"],
        captain=team_data["captain"],
        vice_captain=team_data["vice_captain"],
        contest_type=request.contest_type,
        total_credits=team_data["total_credits"],
        venue=match.venue,
        match_date=match.match_date,
        toss_winner=toss_data.get("toss_winner") if toss_data else None,
        toss_election=toss_data.get("toss_election") if toss_data else None,
        generated_at_stage="post_toss" if toss_data else "pre_toss",
        ai_reasoning=team_data.get("reasoning", "")
    )
    db.add(saved_team)
    db.commit()

    print(f"=== DEBUG: Team saved to DB with ID: {saved_team.id} ===")

    # Return complete response to frontend
    return {
        "success": True,
        "match": f"{match.team1} vs {match.team2}",
        "venue": match.venue,
        "contest_type": request.contest_type,
        "toss": toss_data,
        "stage": "post_toss" if toss_data else "pre_toss",
        "team": team_data["team"],
        "captain": team_data["captain"],
        "vice_captain": team_data["vice_captain"],
        "total_credits": team_data["total_credits"],
        "budget_remaining": 100 - team_data["total_credits"],
        "strategy": team_data.get("strategy_used", ""),
        "reasoning": team_data.get("reasoning", ""),
        "saved_team_id": saved_team.id
    }


@router.get("/saved/{match_id}")
def get_saved_teams(match_id: str, db: Session = Depends(get_db)):
    """
    Returns all previously generated teams for a match.

    Why is this useful?
    → User can generate multiple teams (H2H + Grand League)
    → User can compare AI reasoning across different scenarios
    → Pre-toss vs post-toss team comparison
    → Strong portfolio feature — shows history
    """

    teams = db.query(SavedTeam).filter(
        SavedTeam.match_id == match_id
    ).order_by(SavedTeam.created_at.desc()).all()

    if not teams:
        return {"match_id": match_id, "teams": []}

    return {
        "match_id": match_id,
        "count": len(teams),
        "teams": [
            {
                "id": t.id,
                "captain": t.captain,
                "vice_captain": t.vice_captain,
                "contest_type": t.contest_type,
                "total_credits": t.total_credits,
                "stage": t.generated_at_stage,
                "toss_winner": t.toss_winner,
                "reasoning": t.ai_reasoning,
                "team": t.team_json,
                "created_at": str(t.created_at)
            }
            for t in teams
        ]
    }