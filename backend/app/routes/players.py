from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.db_models import PlayerCache, MatchCache, UserCreditInput
from app.services.cricket_api import get_match_squad

router = APIRouter(prefix="/players", tags=["Players"])

# Maps CricAPI role names to our short codes
# Our AI prompt uses these short codes for clarity
ROLE_MAP = {
    "Batsman": "BAT",
    "Bowler": "BOWL",
    "Bowling Allrounder": "AR",
    "Batting Allrounder": "AR",
    "WicketKeeper": "WK",
    "WicketKeeper Batsman": "WK",
    "Allrounder": "AR",
}


def normalize_role(role_str: str) -> str:
    """
    Converts CricAPI role string to our short code.
    
    Why a separate function?
    → Role strings from CricAPI can vary slightly
    → Centralizing this logic means one place to fix if CricAPI changes
    → Default to BAT if unknown — safer than crashing
    """
    if not role_str:
        return "BAT"
    
    # Try exact match first
    if role_str in ROLE_MAP:
        return ROLE_MAP[role_str]
    
    # Try partial match — handles edge cases like "WicketKeeper Batsman"
    role_lower = role_str.lower()
    if "keeper" in role_lower or "wicket" in role_lower:
        return "WK"
    if "allrounder" in role_lower or "all-rounder" in role_lower:
        return "AR"
    if "bowl" in role_lower:
        return "BOWL"
    
    # Default fallback
    return "BAT"


@router.get("/{match_id}")
def fetch_players(match_id: str, db: Session = Depends(get_db)):
    """
    Fetches both team squads for a specific match.
    
    Flow:
    1. Check if players already cached for this match
    2. If yes → return cached players (saves API call)
    3. If no → call CricAPI match_squad endpoint
    4. Parse and normalize player data
    5. Store in player_cache table
    6. Return structured player list to frontend
    
    Why cache players?
    → Squad rarely changes once announced
    → Saves precious free-tier API calls
    → Faster response for user
    """

    # Check if we already have players cached for this match
    # We look for players belonging to teams in this match
    match = db.query(MatchCache).filter(
        MatchCache.match_id == match_id
    ).first()

    if not match:
        raise HTTPException(
            status_code=404,
            detail="Match not found. Call GET /matches/ first."
        )

    # Check if players already cached for these teams
    cached_players = db.query(PlayerCache).filter(
        PlayerCache.team.in_([match.team1, match.team2])
    ).all()

    if cached_players:
        # Players already in DB — return them directly
        # Group by team for cleaner frontend display
        team1_players = [p for p in cached_players if p.team == match.team1]
        team2_players = [p for p in cached_players if p.team == match.team2]

        return {
            "source": "cache",
            "match_id": match_id,
            "team1": match.team1,
            "team2": match.team2,
            "team1_players": [format_player(p) for p in team1_players],
            "team2_players": [format_player(p) for p in team2_players],
        }

    # Not cached — fetch from CricAPI
    squad_data = get_match_squad(match_id)

    if not squad_data:
        raise HTTPException(
            status_code=503,
            detail="Unable to fetch squad from Cricket API."
        )

    # squad_data is a list of 2 team objects
    # Parse each team and their players
    team1_players = []
    team2_players = []

    for team_obj in squad_data:
        team_name = team_obj.get("teamName", "")
        players = team_obj.get("players", [])

        for player in players:
            player_id = player.get("id")
            if not player_id:
                continue

            # Normalize role from CricAPI format to our short code
            raw_role = player.get("role", "")
            normalized_role = normalize_role(raw_role)

            # Check if this player already exists in our cache
            # from a previous match — update rather than duplicate
            existing_player = db.query(PlayerCache).filter(
                PlayerCache.player_id == player_id
            ).first()

            if existing_player:
                # Update team assignment in case they were traded
                existing_player.team = team_name
                existing_player.role = normalized_role
            else:
                # Brand new player — create cache entry
                # Credits are null — user will fill these in
                # stats_json is empty — we'll add stats in Phase 3
                new_player = PlayerCache(
                    player_id=player_id,
                    name=player.get("name", ""),
                    role=normalized_role,
                    team=team_name,
                    is_playing=None,    # unknown until official announcement
                    credits=None,       # user enters this from GullyCricket
                    stats_json={
                        "country": player.get("country", ""),
                        "batting_style": player.get("battingStyle", ""),
                        "bowling_style": player.get("bowlingStyle", ""),
                        "player_img": player.get("playerImg", ""),
                        # Stats to be enriched in Phase 3
                        "batting_avg": None,
                        "strike_rate": None,
                        "last5_scores": [],
                        "bowling_avg": None,
                        "economy": None,
                        "last5_wickets": []
                    }
                )
                db.add(new_player)

                # Build return lists grouped by team
                player_dict = {
                    "player_id": player_id,
                    "name": player.get("name", ""),
                    "role": normalized_role,
                    "team": team_name,
                    "country": player.get("country", ""),
                    "credits": None,    # user fills this in
                    "player_img": player.get("playerImg", "")
                }

                if team_name == match.team1:
                    team1_players.append(player_dict)
                else:
                    team2_players.append(player_dict)

    db.commit()

    return {
        "source": "api",
        "match_id": match_id,
        "team1": match.team1,
        "team2": match.team2,
        "team1_players": team1_players,
        "team2_players": team2_players,
    }


@router.post("/{match_id}/credits")
def save_player_credits(
    match_id: str,
    credits_data: list[dict],
    db: Session = Depends(get_db)
):
    if not credits_data:
        raise HTTPException(status_code=400, detail="No credits data provided")

    # DELETE all existing credits for this match first
    # This ensures skipped players get properly removed
    # If user skips a player, they won't be in credits_data
    # so they get deleted here and Claude won't see them
    db.query(UserCreditInput).filter(
        UserCreditInput.match_id == match_id
    ).delete()
    db.commit()

    # Now insert fresh credits
    saved = []
    for item in credits_data:
        player_id = item.get("player_id")
        credits = item.get("credits")
        player_name = item.get("player_name", "")

        if not player_id or credits is None:
            continue

        if not (0 <= credits <= 30):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid credits for {player_name}. Must be between 0 and 30."
            )

        new_credit = UserCreditInput(
            match_id=match_id,
            player_id=player_id,
            player_name=player_name,
            credits=credits
        )
        db.add(new_credit)
        saved.append({"player_id": player_id, "name": player_name, "credits": credits})

    db.commit()

    total = sum(item.get("credits", 0) for item in credits_data)

    return {
        "message": f"Credits saved for {len(saved)} players",
        "saved": saved,
        "total_credits": total,
        
    }


@router.get("/{match_id}/credits")
def get_saved_credits(match_id: str, db: Session = Depends(get_db)):
    """
    Returns previously saved credits for a match.
    So user doesn't have to re-enter them if they come back.
    """

    credits = db.query(UserCreditInput).filter(
        UserCreditInput.match_id == match_id
    ).all()

    if not credits:
        return {"match_id": match_id, "credits": []}

    return {
        "match_id": match_id,
        "credits": [
            {
                "player_id": c.player_id,
                "player_name": c.player_name,
                "credits": c.credits
            }
            for c in credits
        ]
    }


def format_player(player: PlayerCache) -> dict:
    """
    Helper function to convert a PlayerCache DB object
    into a clean dictionary for API response.
    
    Why a helper function?
    → We use this in two places (cache hit and fresh fetch)
    → DRY principle — Don't Repeat Yourself
    → One place to change the response format if needed
    """
    return {
        "player_id": player.player_id,
        "name": player.name,
        "role": player.role,
        "team": player.team,
        "credits": player.credits,
        "country": player.stats_json.get("country", "") if player.stats_json else "",
        "player_img": player.stats_json.get("player_img", "") if player.stats_json else "",
    }