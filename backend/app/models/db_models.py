from sqlalchemy import Column, Integer, String, JSON, DateTime, Float, Boolean
from sqlalchemy.sql import func
from app.database import Base


class MatchCache(Base):
    """
    Stores match information fetched from CricAPI.
    Caching avoids repeated API calls for same match.
    """
    __tablename__ = "match_cache"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(String, unique=True, index=True)
    team1 = Column(String)
    team2 = Column(String)
    venue = Column(String)
    match_date = Column(String)

    # Toss info — nullable because toss happens
    # 30 minutes before match, not at scheduling time
    toss_winner = Column(String, nullable=True)
    toss_election = Column(String, nullable=True)  # "bat" or "field"
    toss_result = Column(String, nullable=True)    # full description

    # Complete raw API response stored as JSON
    # Gives us flexibility to extract any field later
    match_json = Column(JSON)

    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class PlayerCache(Base):
    """
    Stores player info and stats fetched from CricAPI.
    Credits are stored separately via UserCreditInput
    because they come from user, not from API.
    """
    __tablename__ = "player_cache"

    id = Column(Integer, primary_key=True, index=True)

    # Unique player ID from CricAPI
    player_id = Column(String, unique=True, index=True)

    name = Column(String)

    # BAT / BOWL / AR / WK
    role = Column(String)

    # Which team this player belongs to
    team = Column(String)

    # Is player confirmed in Playing XI?
    # None = unknown, True = playing, False = not playing
    is_playing = Column(Boolean, nullable=True)

    # Credits nullable — comes from user input, not API
    credits = Column(Float, nullable=True)

    # All stats as JSON for flexibility
    # Example: {
    #   "batting_avg": 34.2,
    #   "strike_rate": 142.5,
    #   "last5_scores": [45, 12, 67, 8, 53],
    #   "bowling_avg": null,
    #   "economy": null,
    #   "last5_wickets": null
    # }
    stats_json = Column(JSON)

    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class UserCreditInput(Base):
    """
    Stores credits manually entered by user from GullyCricket.
    Separate table so we can track credits per match
    (credits change every match on GullyCricket).
    """
    __tablename__ = "user_credit_inputs"

    id = Column(Integer, primary_key=True, index=True)

    # Which match these credits are for
    match_id = Column(String, index=True)

    player_id = Column(String)
    player_name = Column(String)

    # The actual credit value from GullyCricket (0-30)
    credits = Column(Float)

    created_at = Column(DateTime, server_default=func.now())


class SavedTeam(Base):
    """
    Stores AI generated teams for user reference.
    Includes full context so user can review
    why the team was generated this way.
    """
    __tablename__ = "saved_teams"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(String)

    # Full 6 player team as JSON
    # Example: [
    #   {"name": "Rohit", "role": "BAT", "credits": 22, "reason": "..."},
    #   ...
    # ]
    team_json = Column(JSON)

    captain = Column(String)
    vice_captain = Column(String)

    # H2H / Small League / Grand League
    contest_type = Column(String)

    total_credits = Column(Float)

    # Match context at time of generation
    venue = Column(String, nullable=True)
    match_date = Column(String, nullable=True)
    toss_winner = Column(String, nullable=True)
    toss_election = Column(String, nullable=True)

    # Pre-toss or post-toss generation?
    # Important for understanding AI reasoning
    generated_at_stage = Column(String, nullable=True)  # "pre_toss" or "post_toss"

    # Full AI reasoning stored for reference
    ai_reasoning = Column(String, nullable=True)

    created_at = Column(DateTime, server_default=func.now())