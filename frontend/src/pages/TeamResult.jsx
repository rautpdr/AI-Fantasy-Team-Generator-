import { useNavigate } from "react-router-dom";

const ROLE_COLORS = {
  BAT: "bg-blue-900 text-blue-300 border-blue-700",
  BOWL: "bg-red-900 text-red-300 border-red-700",
  AR: "bg-green-900 text-green-300 border-green-700",
  WK: "bg-yellow-900 text-yellow-300 border-yellow-700",
};

const ROLE_LABELS = {
  BAT: "Batsman",
  BOWL: "Bowler",
  AR: "All Rounder",
  WK: "Wicket Keeper",
};

const CONTEST_LABELS = {
  h2h: "Head to Head",
  small_league: "Small League",
  grand_league: "Grand League",
};

export default function TeamResult() {
  const navigate = useNavigate();

  // Retrieve generated team from localStorage
  // This was saved in TeamBuilder before navigating here
  const result = JSON.parse(localStorage.getItem("generatedTeam") || "{}");

  // If no team data found — redirect to matches
  if (!result.team) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="text-6xl mb-4">❌</div>
          <p className="text-gray-400 mb-4">No team data found.</p>
          <button
            onClick={() => navigate("/matches")}
            className="px-6 py-2 bg-blue-600 rounded-lg text-white hover:bg-blue-500"
          >
            Go to Matches
          </button>
        </div>
      </div>
    );
  }

  const {
    team,
    captain,
    vice_captain,
    total_credits,
    budget_remaining,
    contest_type,
    match,
    venue,
    toss,
    stage,
    strategy,
    reasoning,
    credit_justification,
  } = result;

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="text-5xl mb-3">🏆</div>
        <h1 className="text-3xl font-bold text-white mb-1">
          Your GullyCricket Team
        </h1>
        <p className="text-gray-400">{match}</p>
        <p className="text-gray-500 text-sm mt-1">📍 {venue}</p>
      </div>

      {/* Match Context */}
      <div className="grid grid-cols-3 gap-3 mb-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-3 text-center">
          <p className="text-gray-500 text-xs mb-1">Contest</p>
          <p className="text-white font-semibold text-sm">
            {CONTEST_LABELS[contest_type] || contest_type}
          </p>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-3 text-center">
          <p className="text-gray-500 text-xs mb-1">Credits Used</p>
          <p
            className={`font-bold text-sm ${
              total_credits > 100 ? "text-red-400" : "text-green-400"
            }`}
          >
            {total_credits} / 100
          </p>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-3 text-center">
          <p className="text-gray-500 text-xs mb-1">Stage</p>
          <p className="text-white font-semibold text-sm capitalize">
            {stage === "post_toss" ? "✅ Post Toss" : "⏳ Pre Toss"}
          </p>
        </div>
      </div>

      {/* Toss Result */}
      {toss && toss.toss_winner && (
        <div className="bg-green-950 border border-green-800 rounded-xl p-3 mb-6 text-center">
          <p className="text-green-400 text-sm">
            🪙 {toss.toss_winner} won toss, elected to {toss.toss_election}
          </p>
        </div>
      )}

      {/* Captain & VC Banner */}
      <div className="grid grid-cols-2 gap-3 mb-6">
        <div className="bg-yellow-950 border border-yellow-700 rounded-xl p-4 text-center">
          <div className="text-2xl mb-1">👑</div>
          <p className="text-yellow-400 text-xs font-medium mb-1">
            CAPTAIN (2x)
          </p>
          <p className="text-white font-bold text-lg">{captain}</p>
        </div>
        <div className="bg-gray-800 border border-gray-600 rounded-xl p-4 text-center">
          <div className="text-2xl mb-1">⭐</div>
          <p className="text-gray-300 text-xs font-medium mb-1">
            VICE CAPTAIN (1.5x)
          </p>
          <p className="text-white font-bold text-lg">{vice_captain}</p>
        </div>
      </div>

      {/* Player Cards */}
      <div className="space-y-3 mb-6">
        <h2 className="text-white font-semibold text-lg mb-2">
          Selected Players
        </h2>
        {team.map((player, index) => {
          const isCaptain = player.name === captain;
          const isVC = player.name === vice_captain;

          return (
            <div
              key={player.player_id}
              className={`rounded-xl p-4 border transition-all ${
                isCaptain
                  ? "bg-yellow-950 border-yellow-700"
                  : isVC
                    ? "bg-gray-800 border-gray-600"
                    : "bg-gray-900 border-gray-800"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                {/* Left — player info */}
                <div className="flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    {/* Captain/VC badge */}
                    {isCaptain && (
                      <span className="text-xs px-2 py-0.5 bg-yellow-800 text-yellow-300 rounded-full font-bold">
                        👑 C
                      </span>
                    )}
                    {isVC && (
                      <span className="text-xs px-2 py-0.5 bg-gray-700 text-gray-300 rounded-full font-bold">
                        ⭐ VC
                      </span>
                    )}

                    {/* Role badge */}
                    <span
                      className={`text-xs px-2 py-0.5 rounded border font-medium ${
                        ROLE_COLORS[player.role] ||
                        "bg-gray-700 text-gray-300 border-gray-600"
                      }`}
                    >
                      {ROLE_LABELS[player.role] || player.role}
                    </span>

                    {/* Player name */}
                    <span className="text-white font-bold text-base">
                      {player.name}
                    </span>
                  </div>

                  {/* Team name */}
                  <p className="text-gray-500 text-xs mt-1">{player.team}</p>

                  {/* AI Reason */}
                  <p className="text-gray-400 text-sm mt-2 leading-relaxed">
                    💡 {player.reason}
                  </p>
                </div>

                {/* Right — credits */}
                <div className="text-right shrink-0">
                  <div
                    className={`text-lg font-bold ${
                      player.credits === 0 ? "text-green-400" : "text-white"
                    }`}
                  >
                    {player.credits === 0 ? "FREE" : `${player.credits}`}
                  </div>
                  <div className="text-gray-500 text-xs">
                    {player.credits === 0 ? "pick" : "credits"}
                  </div>
                  {isCaptain && (
                    <div className="text-yellow-400 text-xs mt-1">2x pts</div>
                  )}
                  {isVC && (
                    <div className="text-gray-400 text-xs mt-1">1.5x pts</div>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Credit Summary */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 mb-6">
        <div className="flex justify-between items-center mb-3">
          <span className="text-gray-400 text-sm font-medium">
            Credit Breakdown
          </span>
          <span className="text-white font-bold">{total_credits} / 100</span>
        </div>
        <div className="w-full bg-gray-800 rounded-full h-3 mb-2">
          <div
            className="bg-blue-500 h-3 rounded-full"
            style={{ width: `${Math.min((total_credits / 100) * 100, 100)}%` }}
          />
        </div>
        <div className="flex justify-between text-xs">
          <span className="text-gray-500">Used: {total_credits} cr</span>
          <span className="text-green-400">
            Remaining: {budget_remaining} cr
          </span>
        </div>
      </div>

      {/* AI Strategy */}
      {(strategy || reasoning) && (
        <div className="bg-blue-950 border border-blue-800 rounded-xl p-5 mb-6">
          <p className="text-blue-300 font-semibold mb-2">🤖 AI Strategy</p>
          {strategy && (
            <p className="text-blue-200 text-sm font-medium mb-2">{strategy}</p>
          )}
          {reasoning && (
            <p className="text-blue-400 text-sm leading-relaxed">{reasoning}</p>
          )}

          {/* Low credit utilization warning */}
          {total_credits < 90 && (
            <div className="mt-3 bg-yellow-950 border border-yellow-800 rounded-lg p-3">
              <p className="text-yellow-400 text-xs font-medium mb-1">
                ⚠️ Low Credit Utilization — {total_credits}/100
              </p>
              <p className="text-yellow-500 text-xs">
                {credit_justification ||
                  `${budget_remaining} credits unused. Consider if a better player is available within budget.`}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Action Buttons */}
      <div className="grid grid-cols-2 gap-3">
        <button
          onClick={() => navigate(-1)}
          className="py-3 rounded-xl border border-gray-700 text-gray-300 hover:border-gray-500 hover:text-white transition-all font-medium"
        >
          ← Generate Another
        </button>
        <button
          onClick={() => navigate("/matches")}
          className="py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white transition-all font-medium"
        >
          New Match →
        </button>
      </div>

      {/* Footer tip */}
      <div className="text-center mt-8 text-gray-600 text-xs">
        Copy this team to your GullyCricket app before match starts
      </div>
    </div>
  );
}
