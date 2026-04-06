from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.db_models import MatchCache
from app.services.cricket_api import get_ipl_matches, get_match_info

router = APIRouter(prefix="/matches", tags=["Matches"])


@router.get("/")
def fetch_matches(db: Session = Depends(get_db)):
    """
    Returns list of upcoming IPL 2026 matches.

    Flow:
    1. Call CricAPI series endpoint to get all IPL matches
    2. Filter to upcoming only
    3. Cache each match in match_cache table
    4. Return to frontend

    If CricAPI fails — return whatever we have cached.
    This means our app works even when CricAPI is down.
    """

    print("=== DEBUG: fetch_matches called ===")


    matches = get_ipl_matches()

    print(f"=== DEBUG: matches returned: {len(matches) if matches else 'None'} ===")
    print(f"=== DEBUG: matches content: {matches[:1] if matches else 'EMPTY'} ===")

    if not matches:
        # CricAPI failed or returned nothing
        # Fall back to our cached matches
        cached = db.query(MatchCache).all()
        print(f"=== DEBUG: cached matches: {len(cached)} ===")


        if cached:
            return {
                "source": "cache",
                "count": len(cached),
                "matches": [m.match_json for m in cached]
            }

        raise HTTPException(
            status_code=503,
            detail="Unable to fetch matches from API and no cache available."
        )

    # Store/update each match in our database
    for match in matches:
        match_id = match.get("id")
        if not match_id:
            continue

        # Check if this match already exists in our cache
        existing = db.query(MatchCache).filter(
            MatchCache.match_id == match_id
        ).first()

        if existing:
            # Already cached — update the JSON in case status changed
            existing.match_json = match
        else:
            # New match — extract team names safely
            # teams is a list like ["SRH", "DC"]
            teams = match.get("teams", [])
            team1 = teams[0] if len(teams) > 0 else None
            team2 = teams[1] if len(teams) > 1 else None

            new_match = MatchCache(
                match_id=match_id,
                team1=team1,
                team2=team2,
                venue=match.get("venue", ""),
                match_date=match.get("dateTimeGMT", match.get("date", "")),
                # Toss is null at this stage — happens 30 min before match
                toss_winner=None,
                toss_election=None,
                toss_result=None,
                match_json=match
            )
            db.add(new_match)

    db.commit()

    return {
        "source": "api",
        "count": len(matches),
        "matches": matches
    }


@router.get("/{match_id}")
def get_single_match(match_id: str, db: Session = Depends(get_db)):
    """
    Returns details for a single match from our cache.
    Frontend calls this when user selects a specific match.
    """

    match = db.query(MatchCache).filter(
        MatchCache.match_id == match_id
    ).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    return {
        "match_id": match.match_id,
        "team1": match.team1,
        "team2": match.team2,
        "venue": match.venue,
        "match_date": match.match_date,
        "toss_winner": match.toss_winner,
        "toss_election": match.toss_election,
        "toss_result": match.toss_result,
        "match_json": match.match_json
    }


@router.get("/{match_id}/toss")
def fetch_toss(match_id: str, db: Session = Depends(get_db)):
    """
    Fetches toss result for a specific match.

    Why a separate endpoint for toss?
    → Toss happens 30 min before match
    → Frontend polls this endpoint every 60 seconds
    → When toss data appears, frontend triggers team regeneration
    → Separation of concerns — match data and toss data fetched independently
    """

    # First check our cache
    cached_match = db.query(MatchCache).filter(
        MatchCache.match_id == match_id
    ).first()

    if cached_match and cached_match.toss_winner:
        # Already have toss — no need to call API
        return {
            "source": "cache",
            "toss_available": True,
            "toss_winner": cached_match.toss_winner,
            "toss_election": cached_match.toss_election,
            "toss_result": cached_match.toss_result
        }

    # No toss yet — call CricAPI for latest
    match_info = get_match_info(match_id)

    if not match_info:
        return {
            "source": "api",
            "toss_available": False,
            "toss_winner": None,
            "toss_result": "Toss not yet happened"
        }

    toss = match_info.get("toss", {})

    if not toss or not toss.get("winner"):
        return {
            "source": "api",
            "toss_available": False,
            "toss_winner": None,
            "toss_result": "Toss not yet happened"
        }

    # Toss happened — update our cache immediately
    if cached_match:
        cached_match.toss_winner = toss.get("winner")
        cached_match.toss_election = toss.get("decision")  # "bat" or "field"
        cached_match.toss_result = (
            f"{toss.get('winner')} won toss, "
            f"elected to {toss.get('decision')}"
        )
        db.commit()

    return {
        "source": "api",
        "toss_available": True,
        "toss_winner": toss.get("winner"),
        "toss_election": toss.get("decision"),
        "toss_result": f"{toss.get('winner')} won toss, elected to {toss.get('decision')}"
    }


@router.put("/{match_id}/toss")
def update_toss_manually(
    match_id: str,
    toss_winner: str,
    toss_election: str,
    db: Session = Depends(get_db)
):
    """
    Manual toss input — fallback when CricAPI is slow.

    Why PUT and not POST?
    → PUT means "update an existing resource"
    → We're updating an existing match's toss data
    → POST means "create a new resource"
    → toss_election must be 'bat' or 'field'
    """

    if toss_election not in ["bat", "field"]:
        raise HTTPException(
            status_code=400,
            detail="toss_election must be 'bat' or 'field'"
        )

    match = db.query(MatchCache).filter(
        MatchCache.match_id == match_id
    ).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found in cache. Fetch matches first.")

    match.toss_winner = toss_winner
    match.toss_election = toss_election
    match.toss_result = f"{toss_winner} won toss, elected to {toss_election}"
    db.commit()

    return {
        "message": "Toss updated successfully",
        "toss_result": match.toss_result
    }