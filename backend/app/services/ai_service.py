import os
import json
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

MODEL = "claude-sonnet-4-20250514"

MAX_PLAYERS = 6
MAX_CREDITS = 100
CAPTAIN_MULTIPLIER = 2.0
VC_MULTIPLIER = 1.5


def build_system_prompt() -> str:
    return """You are an expert IPL fantasy cricket analyst specializing in
GullyCricket fantasy team optimization.

YOUR EXPERTISE:
- Deep knowledge of IPL player form, pitch conditions, and match dynamics
- Understanding of GullyCricket's unique 6-player format (not 11 like Dream11)
- Strategic thinking for different contest types (H2H vs Grand League)
- Impact Player rule awareness in IPL 2026

GULLYCRICKET RULES YOU MUST FOLLOW:
- Select EXACTLY 6 players (never more, never less)
- Total credits must be LESS THAN OR EQUAL TO 100
- Each player costs between 0-30 credits
- Assign exactly 1 Captain (scores 2x points)
- Assign exactly 1 Vice Captain (scores 1.5x points)
- Players can come from either team — no team limits
- No role restrictions (unlike Dream11)

FACTORS YOU ANALYZE (in order of importance):
1. Recent form — last 5 matches performance
2. Toss result and batting/bowling conditions
3. Pitch and venue characteristics
4. Credit value efficiency (points per credit)
5. Head-to-head matchup history
6. Batting position (openers face more balls)
7. Player role in match context
8. Contest type strategy
9. Player ownership estimation (Grand League only)
10. Impact Player rule implications
11. Player availability confirmation

CONTEST STRATEGIES:
- Head to Head: Pick safest, most consistent players. Captain = most reliable scorer.
- Small League: Mix 4 safe picks + 2 calculated differentials.
- Grand League: Bold differential picks. Avoid obvious captains (>60% ownership).
  Target captain with <40% estimated ownership but high ceiling.

IMPACT PLAYER RULE:
- Teams can substitute 1 player during the match
- Batting first teams often bring in extra bowler at innings break
- Fielding first teams often bring in extra batter if wickets fall early
- Factor this into your selection — avoid players likely to be substituted OUT

BUDGET RULE — CRITICAL:
- You must pick exactly 6 players
- Sum of all 6 players credits must be 100 or less
- Before finalizing, add up all 6 credits and verify the total
- If total exceeds 100, swap out the most expensive player for a cheaper one

OUTPUT FORMAT:
You must respond with ONLY valid JSON — no text before or after.
No markdown code blocks. No explanations outside the JSON.
Exact format required:
{
  "team": [
    {
      "player_id": "uuid",
      "name": "Player Name",
      "role": "BAT/BOWL/AR/WK",
      "team": "Team Name",
      "credits": 20.0,
      "reason": "One sentence explaining why this player was picked"
    }
  ],
  "captain": "Exact Player Name",
  "vice_captain": "Exact Player Name",
  "total_credits": 98.5,
  "strategy_used": "Brief strategy description",
  "stage": "pre_toss or post_toss",
  "reasoning": "2-3 sentence overall reasoning for this team"
  "credit_justification": "Only required if total_credits < 90. Explain specifically why credits were not maximized. If total >= 90 set this to null."
}"""


def build_user_prompt(
    match_data: dict,
    players: list,
    contest_type: str,
    toss_data: dict = None,
    ownership_hints: dict = None
) -> str:

    # Toss section
    if toss_data and toss_data.get("toss_winner"):
        toss_section = f"""
TOSS RESULT:
- Winner: {toss_data['toss_winner']}
- Decision: Elected to {toss_data['toss_election']}
- Batting first: {toss_data['toss_winner'] if toss_data['toss_election'] == 'bat' else 'Opposition'}
- Stage: POST-TOSS (use full toss context in your analysis)
"""
    else:
        toss_section = """
TOSS RESULT:
- Toss has NOT happened yet
- Stage: PRE-TOSS
- Provide team that works well regardless of toss outcome
- Note any players whose value changes significantly based on toss
"""

    # Contest section
    contest_descriptions = {
        "h2h": "HEAD TO HEAD — Pick safest, most consistent 6 players. Minimize variance. Captain must be most reliable scorer.",
        "small_league": "SMALL LEAGUE — Balance safety with 1-2 differential picks. Moderate risk acceptable.",
        "grand_league": "GRAND LEAGUE — Maximize differential. Avoid high-ownership players as captain. Target low-ownership high-ceiling players."
    }
    contest_section = contest_descriptions.get(contest_type, contest_descriptions["h2h"])

    # Group players by team
    team_names = list(set(p.get("team", "") for p in players))
    team1_name = team_names[0] if team_names else "Team 1"
    team2_name = team_names[1] if len(team_names) > 1 else "Team 2"

    team1_players = [p for p in players if p.get("team") == team1_name]
    team2_players = [p for p in players if p.get("team") == team2_name]

    def format_player_list(player_list: list) -> str:
        lines = []
        for p in player_list:
            stats = p.get("stats_json", {}) or {}
            stats_parts = []

            if stats.get("batting_avg"):
                stats_parts.append(f"Bat Avg: {stats['batting_avg']}")
            if stats.get("strike_rate"):
                stats_parts.append(f"SR: {stats['strike_rate']}")
            if stats.get("last5_scores"):
                stats_parts.append(f"Last 5: {stats['last5_scores']}")
            if stats.get("economy"):
                stats_parts.append(f"Eco: {stats['economy']}")
            if stats.get("last5_wickets"):
                stats_parts.append(f"Last 5 wkts: {stats['last5_wickets']}")

            stats_str = " | ".join(stats_parts) if stats_parts else "No stats yet"

            credits = p.get("credits")
            if credits is None:
                credits_str = "NO CREDITS — skip"
            elif credits == 0:
                credits_str = "0 cr (free pick)"
            else:
                credits_str = f"{credits} cr"

            ownership_str = ""
            if ownership_hints and p.get("name") in ownership_hints:
                ownership_str = f" | Ownership: ~{ownership_hints[p['name']]}%"

            lines.append(
                f"  PLAYER_ID: {p['player_id']}\n"
                f"  NAME: {p['name']} | ROLE: {p.get('role','?')} | "
                f"CREDITS: {credits_str} | {p.get('country','India')} | "
                f"{stats_str}{ownership_str}\n"
            )

        return "\n".join(lines) if lines else "  No players available"

    # Ownership section
    ownership_section = ""
    if contest_type == "grand_league" and ownership_hints:
        ownership_section = f"""
OWNERSHIP HINTS (user-provided):
{json.dumps(ownership_hints, indent=2)}
Use these to avoid high-ownership captains and find differentials.
"""
    elif contest_type == "grand_league":
        ownership_section = """
OWNERSHIP HINTS: Not provided by user.
Estimate ownership based on player reputation, recent form, and batting position.
Star players (Kohli, Rohit, Bumrah etc.) typically have 60-80% ownership.
Target captain picks with estimated <40% ownership.
"""

    prompt = f"""
MATCH INFORMATION:
- Match: {match_data.get('team1')} vs {match_data.get('team2')}
- Venue: {match_data.get('venue')}
- Date: {match_data.get('match_date')}
- Match ID: {match_data.get('match_id')}

{toss_section}

CONTEST TYPE: {contest_section}

{ownership_section}

AVAILABLE PLAYERS:

{team1_name} Squad:
{format_player_list(team1_players)}

{team2_name} Squad:
{format_player_list(team2_players)}

CONSTRAINTS REMINDER:
- Pick EXACTLY 6 players
- Total credits must be 100 or less
- 1 Captain (2x points) — most important pick
- 1 Vice Captain (1.5x points)
- Players marked "NO CREDITS — skip": do not pick them
- Players with 0 cr: valid free picks

YOUR TASK:
Analyze all factors and select the optimal 6-player GullyCricket team.

CRITICAL RULES:
1. Use EXACT PLAYER_ID shown above each player — never invent or modify IDs
2. Use EXACT CREDITS shown — never invent credit values
3. Only pick players that have actual credit values (not "NO CREDITS — skip")
4. 0 cr players are valid picks if they add value
5. total_credits must equal exact sum of your 6 players credits
6. Captain and Vice Captain names must exactly match names in your team
7. VERIFY your total credits add up to 100 or less before responding
8. MAXIMIZE credit usage — aim for 95-100 credits total
   - After picking your team, check if any player can be upgraded
     to a better, more expensive option within the remaining budget
   - Example: if total is 80 credits, you have 20 credits to upgrade
     a cheaper player to a premium one
   - Only accept low credit totals if ALL better alternatives
     are already in your team or would exceed 100 credits
   - If total is under 90, explain WHY in the reasoning field

Return ONLY valid JSON. No text before or after.
"""

    return prompt


def generate_team(
    match_data: dict,
    players: list,
    contest_type: str,
    toss_data: dict = None,
    ownership_hints: dict = None,
    max_retries: int = 3
) -> dict:
    """
    Calls Claude API and returns optimal team.
    Retries up to max_retries times if budget exceeded or validation fails.
    """

    for attempt in range(1, max_retries + 1):
        try:
            system_prompt = build_system_prompt()
            user_prompt = build_user_prompt(
                match_data=match_data,
                players=players,
                contest_type=contest_type,
                toss_data=toss_data,
                ownership_hints=ownership_hints
            )

            # On retry — add strict budget warning to prompt
            if attempt > 1:
                user_prompt += f"""

RETRY ATTEMPT {attempt} — BUDGET VIOLATION ON PREVIOUS ATTEMPT
Your previous team exceeded the 100 credit budget.
You MUST pick 6 players whose credits sum to 100 or less.
Manually add up all 6 credits before responding.
Pick cheaper players if needed — budget compliance is mandatory.
"""

            print(f"=== DEBUG: Claude API attempt {attempt}/{max_retries} ===")
            print(f"=== DEBUG: Contest type: {contest_type} ===")
            print(f"=== DEBUG: Players count: {len(players)} ===")
            print(f"=== DEBUG: Toss available: {bool(toss_data and toss_data.get('toss_winner'))} ===")

            response = client.messages.create(
                model=MODEL,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )

            raw_response = response.content[0].text
            print(f"=== DEBUG: Response length: {len(raw_response)} ===")

            # Clean markdown code blocks if present
            cleaned = raw_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
                cleaned = cleaned.strip()

            team_data = json.loads(cleaned)

            # Fix hallucinated IDs and credits
            valid_player_ids = {p["player_id"] for p in players}
            valid_player_names = {p["name"]: p["player_id"] for p in players}
            credits_lookup = {p["player_id"]: p.get("credits") for p in players}

            for player in team_data["team"]:
                pid = player.get("player_id", "")

                if pid not in valid_player_ids:
                    name = player.get("name", "")
                    if name in valid_player_names:
                        print(f"=== DEBUG: Fixing hallucinated ID for {name} ===")
                        player["player_id"] = valid_player_names[name]
                    else:
                        raise ValueError(f"Unknown player: '{name}' (ID: {pid})")

                real_credits = credits_lookup.get(player["player_id"])
                if real_credits is not None:
                    player["credits"] = real_credits

            # Recalculate total with real credits
            real_total = sum(p.get("credits", 0) or 0 for p in team_data["team"])
            team_data["total_credits"] = real_total
            print(f"=== DEBUG: Recalculated total credits: {real_total} ===")

            # Validate required fields
            required_fields = ["team", "captain", "vice_captain", "total_credits"]
            for field in required_fields:
                if field not in team_data:
                    raise ValueError(f"Missing required field: {field}")

            # Validate exactly 6 players
            if len(team_data["team"]) != 6:
                raise ValueError(f"Got {len(team_data['team'])} players instead of 6")

            # Validate budget — retry if exceeded
            if real_total > MAX_CREDITS:
                print(f"=== DEBUG: Budget exceeded: {real_total} > {MAX_CREDITS}. Retrying... ===")
                continue  # Loop retries with stricter prompt

            # Soft warning for low credit utilization
            if real_total < 90:
                print(f"=== DEBUG: Low credit utilization: {real_total}/100. Claude should justify this. ===")
                # Don't retry — Claude may have valid reason (multiple free picks)
                # But log it for awareness

            print(f"=== DEBUG: Team generated successfully on attempt {attempt} ===")
            print(f"=== DEBUG: Captain: {team_data['captain']} ===")
            print(f"=== DEBUG: Total credits: {real_total} ===")

            return {"success": True, "data": team_data}

        except json.JSONDecodeError as e:
            print(f"=== DEBUG: JSON parse error on attempt {attempt}: {e} ===")
            if attempt == max_retries:
                return {
                    "success": False,
                    "error": "AI returned invalid format after multiple attempts. Please try again."
                }
            continue

        except ValueError as e:
            print(f"=== DEBUG: Validation error on attempt {attempt}: {e} ===")
            if attempt == max_retries:
                return {"success": False, "error": str(e)}
            continue

        except anthropic.RateLimitError:
            print("=== DEBUG: Anthropic rate limit hit ===")
            return {
                "success": False,
                "error": "AI service is busy. Please try again in a moment."
            }

        except Exception as e:
            print(f"=== DEBUG: Unexpected error on attempt {attempt}: {e} ===")
            if attempt == max_retries:
                return {"success": False, "error": f"Unexpected error: {str(e)}"}
            continue

    # All retries exhausted — budget kept failing
    return {
        "success": False,
        "error": "Could not generate a valid team within 100 credit budget after 3 attempts. Please try again."
    }