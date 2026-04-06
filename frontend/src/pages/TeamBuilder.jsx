import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { fetchPlayers, saveCredits, generateTeam } from "../api";

const ROLE_COLORS = {
  BAT: "bg-blue-900 text-blue-300",
  BOWL: "bg-red-900 text-red-300",
  AR: "bg-green-900 text-green-300",
  WK: "bg-yellow-900 text-yellow-300",
};

function PlayerList({
  teamName,
  players,
  credits,
  skippedPlayers,
  onCreditChange,
  onSkipToggle,
  onFreePick,
}) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
      <h3 className="text-white font-semibold mb-3 text-lg">{teamName}</h3>

      <div className="space-y-2">
        {players.map((player) => {
          const isSkipped = skippedPlayers[player.player_id] === true;

          return (
            <div
              key={player.player_id}
              className={`flex items-center justify-between rounded-lg px-3 py-2 transition-all ${
                isSkipped ? "bg-gray-950 opacity-70" : "bg-gray-800"
              }`}
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                      ROLE_COLORS[player.role] || "bg-gray-700 text-gray-300"
                    }`}
                  >
                    {player.role}
                  </span>

                  <span className="text-white text-sm font-medium truncate">
                    {player.name}
                  </span>
                </div>

                <span className="text-gray-500 text-xs">{player.country}</span>

                {isSkipped && (
                  <div className="text-yellow-400 text-xs mt-1">
                    Skipped from AI consideration
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2 ml-3">
                <button
                  type="button"
                  onClick={() => onFreePick(player.player_id)}
                  className="px-2 py-1 text-xs rounded bg-green-900 text-green-300 hover:bg-green-800 transition-colors"
                  title="Mark as 0 credits (free pick)"
                >
                  FREE
                </button>

                <button
                  type="button"
                  onClick={() => onSkipToggle(player.player_id)}
                  className={`px-2 py-1 text-xs rounded transition-colors ${
                    isSkipped
                      ? "bg-yellow-900 text-yellow-300 hover:bg-yellow-800"
                      : "bg-gray-700 text-gray-300 hover:bg-gray-600"
                  }`}
                  title="Skip this player"
                >
                  {isSkipped ? "Skipped" : "Skip"}
                </button>

                <input
                  type="number"
                  min="0"
                  max="30"
                  step="0.5"
                  placeholder="cr"
                  disabled={isSkipped}
                  value={credits[player.player_id] ?? ""}
                  onChange={(e) =>
                    onCreditChange(player.player_id, e.target.value)
                  }
                  className="w-16 bg-gray-700 border border-gray-600 rounded-lg px-2 py-1 text-white text-sm text-center focus:border-blue-500 focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed"
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function TeamBuilder() {
  const { matchId } = useParams();
  const navigate = useNavigate();
  const match = JSON.parse(localStorage.getItem("selectedMatch") || "{}");

  const [team1Players, setTeam1Players] = useState([]);
  const [team2Players, setTeam2Players] = useState([]);
  const [credits, setCredits] = useState({});
  const [skippedPlayers, setSkippedPlayers] = useState({});
  const [contestType, setContestType] = useState("h2h");
  const [tossWinner, setTossWinner] = useState("");
  const [tossElection, setTossElection] = useState("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadPlayers();
  }, [matchId]);

  async function loadPlayers() {
    try {
      setLoading(true);

      const res = await fetchPlayers(matchId);
      const team1 = res.data.team1_players || [];
      const team2 = res.data.team2_players || [];

      setTeam1Players(team1);
      setTeam2Players(team2);

      // Optional prefill:
      // If backend already returns saved credits on player objects,
      // restore them into local state.
      const allPlayers = [...team1, ...team2];
      const existingCredits = {};
      const existingSkipped = {};

      setCredits(existingCredits);
      setSkippedPlayers(existingSkipped);
    } catch (err) {
      setError("Failed to load players.");
    } finally {
      setLoading(false);
    }
  }

  function handleCreditChange(playerId, value) {
    setSkippedPlayers((prev) => ({ ...prev, [playerId]: false }));
    setCredits((prev) => ({ ...prev, [playerId]: value }));
  }

  function handleSkipToggle(playerId) {
    setSkippedPlayers((prev) => {
      const nextValue = !prev[playerId];
      return { ...prev, [playerId]: nextValue };
    });

    // Clear any existing credit when player is skipped
    setCredits((prev) => {
      const next = { ...prev };
      delete next[playerId];
      return next;
    });
  }

  function handleFreePick(playerId) {
    setSkippedPlayers((prev) => ({ ...prev, [playerId]: false }));
    setCredits((prev) => ({ ...prev, [playerId]: "0" }));
  }

  const creditsEnteredCount = Object.values(credits).filter(
    (v) => v !== "" && v !== null && v !== undefined,
  ).length;

  async function handleGenerate() {
    if (creditsEnteredCount < 6) {
      alert(
        `Enter credits for at least 6 players. Currently: ${creditsEnteredCount}`,
      );
      return;
    }

    try {
      setGenerating(true);

      const allPlayers = [...team1Players, ...team2Players];

      const creditsPayload = allPlayers
        .filter((p) => !skippedPlayers[p.player_id])
        .filter(
          (p) =>
            credits[p.player_id] !== "" && credits[p.player_id] !== undefined,
        )
        .map((p) => ({
          player_id: p.player_id,
          player_name: p.name,
          credits: parseFloat(credits[p.player_id]),
        }));

      await saveCredits(matchId, creditsPayload);

      const payload = {
        match_id: matchId,
        contest_type: contestType,
        toss_winner: tossWinner || null,
        toss_election: tossElection || null,
      };

      const res = await generateTeam(payload);
      localStorage.setItem("generatedTeam", JSON.stringify(res.data));
      navigate("/result");
    } catch (err) {
      const detail = err.response?.data?.detail || "Failed to generate team.";
      alert(`Error: ${detail}`);
    } finally {
      setGenerating(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="text-6xl mb-4">🏏</div>
          <p className="text-gray-400">Loading players...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <p className="text-red-400">{error}</p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="mb-8">
        <button
          onClick={() => navigate("/matches")}
          className="text-gray-500 hover:text-white text-sm mb-4"
        >
          ← Back to matches
        </button>

        <h1 className="text-3xl font-bold text-white">
          {match.teams?.[0]} vs {match.teams?.[1]}
        </h1>

        <p className="text-gray-400 mt-1">📍 {match.venue}</p>
      </div>

      <div className="bg-blue-950 border border-blue-800 rounded-xl p-4 mb-6">
        <p className="text-blue-300 text-sm font-medium mb-1">📱 How to use</p>
        <p className="text-blue-400 text-sm">
          Open GullyCricket app → select this match → note each player's credit
          value → enter below.
        </p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 mb-5">
        <h2 className="text-white font-semibold mb-3">🏆 Contest Type</h2>

        <div className="grid grid-cols-3 gap-3">
          {[
            {
              value: "h2h",
              label: "Head to Head",
              desc: "Safe picks",
              icon: "🤝",
            },
            {
              value: "small_league",
              label: "Small League",
              desc: "Balanced risk",
              icon: "👥",
            },
            {
              value: "grand_league",
              label: "Grand League",
              desc: "Bold differentials",
              icon: "🏆",
            },
          ].map((option) => (
            <button
              key={option.value}
              onClick={() => setContestType(option.value)}
              className={`p-3 rounded-lg border text-left transition-all ${
                contestType === option.value
                  ? "border-blue-500 bg-blue-950 text-white"
                  : "border-gray-700 bg-gray-800 text-gray-400 hover:border-gray-600"
              }`}
            >
              <div className="text-xl mb-1">{option.icon}</div>
              <div className="font-medium text-sm">{option.label}</div>
              <div className="text-xs text-gray-500 mt-0.5">{option.desc}</div>
            </button>
          ))}
        </div>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 mb-5">
        <h2 className="text-white font-semibold mb-1">🪙 Toss Result</h2>
        <p className="text-gray-500 text-xs mb-3">
          Optional — skip if toss hasn't happened yet
        </p>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-gray-400 text-xs mb-1 block">
              Toss Winner
            </label>
            <select
              value={tossWinner}
              onChange={(e) => setTossWinner(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:border-blue-500 focus:outline-none"
            >
              <option value="">Not yet / Skip</option>
              <option value={match.teams?.[0]}>{match.teams?.[0]}</option>
              <option value={match.teams?.[1]}>{match.teams?.[1]}</option>
            </select>
          </div>

          <div>
            <label className="text-gray-400 text-xs mb-1 block">
              Elected to
            </label>
            <select
              value={tossElection}
              onChange={(e) => setTossElection(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:border-blue-500 focus:outline-none"
            >
              <option value="">Not yet / Skip</option>
              <option value="bat">Bat</option>
              <option value="field">Field</option>
            </select>
          </div>
        </div>

        {tossWinner && tossElection && (
          <div className="mt-3 bg-green-950 border border-green-800 rounded-lg px-3 py-2 text-green-400 text-sm">
            ✅ {tossWinner} won toss, elected to {tossElection}
          </div>
        )}
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 mb-5">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-white font-semibold">
              {creditsEnteredCount} players
            </span>
            <span className="text-gray-400 text-sm"> have credits entered</span>
          </div>
          <span
            className={`text-sm font-medium ${
              creditsEnteredCount >= 6 ? "text-green-400" : "text-yellow-400"
            }`}
          >
            {creditsEnteredCount >= 6
              ? "✅ Ready to generate"
              : `Need ${6 - creditsEnteredCount} more`}
          </span>
        </div>

        <div className="mt-3 flex gap-2 flex-wrap text-xs">
          <span className="px-2 py-1 rounded bg-gray-800 text-gray-300">
            Blank = AI will skip this player
          </span>
          <span className="px-2 py-1 rounded bg-yellow-900 text-yellow-300">
            Skip = excluded from AI
          </span>
          <span className="px-2 py-1 rounded bg-green-900 text-green-300">
            FREE = 0 credits (free pick)
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-6">
        <PlayerList
          teamName={match.teams?.[0]}
          players={team1Players}
          credits={credits}
          skippedPlayers={skippedPlayers}
          onCreditChange={handleCreditChange}
          onSkipToggle={handleSkipToggle}
          onFreePick={handleFreePick}
        />

        <PlayerList
          teamName={match.teams?.[1]}
          players={team2Players}
          credits={credits}
          skippedPlayers={skippedPlayers}
          onCreditChange={handleCreditChange}
          onSkipToggle={handleSkipToggle}
          onFreePick={handleFreePick}
        />
      </div>

      <button
        onClick={handleGenerate}
        disabled={generating || creditsEnteredCount < 6}
        className={`w-full py-4 rounded-xl font-bold text-lg transition-all ${
          generating || creditsEnteredCount < 6
            ? "bg-gray-800 text-gray-600 cursor-not-allowed"
            : "bg-blue-600 hover:bg-blue-500 text-white"
        }`}
      >
        {generating
          ? "🤖 Claude is analyzing..."
          : creditsEnteredCount < 6
            ? `Enter credits for at least 6 players (${creditsEnteredCount} done)`
            : "🤖 Generate My GullyCricket Team"}
      </button>
    </div>
  );
}
