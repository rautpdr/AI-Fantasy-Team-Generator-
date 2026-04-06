import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchMatches } from "../api";

export default function MatchSelector() {
  const navigate = useNavigate();
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadMatches();
  }, []);

  async function loadMatches() {
    try {
      setLoading(true);
      const response = await fetchMatches();
      const matches = response.data.matches || [];

      // Sort by dateTimeGMT ascending — earliest match first
      // Subtracting two Date objects gives milliseconds difference
      // Negative result means a is earlier → comes first
      const sorted = matches.sort(
        (a, b) => new Date(a.dateTimeGMT) - new Date(b.dateTimeGMT),
      );

      setMatches(sorted);
    } catch (err) {
      setError("Failed to load matches. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  function formatDate(dateStr) {
    if (!dateStr) return "";
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-IN", {
      weekday: "short",
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function getDaysUntil(dateStr) {
    if (!dateStr) return null;
    const matchDate = new Date(dateStr);
    const now = new Date();
    const diffMs = matchDate - now;
    const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays < 0)
      return (
        <span className="text-xs px-2 py-1 bg-gray-800 text-gray-500 rounded-full">
          Completed
        </span>
      );
    if (diffDays === 0)
      return (
        <span className="text-xs px-2 py-1 bg-green-900 text-green-400 rounded-full animate-pulse">
          Today 🔥
        </span>
      );
    if (diffDays === 1)
      return (
        <span className="text-xs px-2 py-1 bg-yellow-900 text-yellow-400 rounded-full">
          Tomorrow
        </span>
      );
    return (
      <span className="text-xs px-2 py-1 bg-gray-800 text-gray-400 rounded-full">
        In {diffDays} days
      </span>
    );
  }

  if (loading)
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="text-6xl mb-4">🏏</div>
          <p className="text-gray-400 text-lg">Loading IPL 2026 matches...</p>
        </div>
      </div>
    );

  if (error)
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="text-6xl mb-4">❌</div>
          <p className="text-red-400 text-lg">{error}</p>
          <button
            onClick={loadMatches}
            className="mt-4 px-6 py-2 bg-blue-600 rounded-lg hover:bg-blue-700"
          >
            Retry
          </button>
        </div>
      </div>
    );

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="text-center mb-10">
        <h1 className="text-4xl font-bold text-white mb-2">
          🏏 IPL Fantasy AI
        </h1>
        <p className="text-gray-400 text-lg">GullyCricket Team Generator</p>
        <p className="text-gray-600 text-sm mt-1">
          Select a match to generate your AI-powered team
        </p>
      </div>

      {/* Match count */}
      <p className="text-gray-500 text-sm mb-4">
        {matches.length} upcoming matches — IPL 2026
      </p>

      {/* Match list */}
      <div className="space-y-3">
        {matches.map((match) => (
          <button
            key={match.id}
            onClick={() => handleMatchSelect(match)}
            className="w-full bg-gray-900 border border-gray-800 rounded-xl p-5
                       hover:border-blue-500 hover:bg-gray-800
                       transition-all duration-200 text-left group"
          >
            <div className="flex items-center justify-between">
              {/* Left — match info */}
              <div className="flex-1">
                {/* Teams */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="text-white font-semibold text-lg">
                    {match.teams?.[0]}
                  </span>
                  <span
                    className="text-blue-500 font-bold text-sm
                                   bg-blue-950 px-2 py-0.5 rounded"
                  >
                    VS
                  </span>
                  <span className="text-white font-semibold text-lg">
                    {match.teams?.[1]}
                  </span>
                </div>

                {/* Venue */}
                <div className="flex items-center gap-2 mt-2">
                  <span className="text-sm">📍</span>
                  <span className="text-gray-400 text-sm">{match.venue}</span>
                </div>

                {/* Date */}
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-sm">📅</span>
                  <span className="text-gray-400 text-sm">
                    {formatDate(match.dateTimeGMT)}
                  </span>
                </div>
              </div>

              {/* Right — status badge + arrow */}
              <div className="flex flex-col items-end gap-3 ml-4">
                {getDaysUntil(match.dateTimeGMT)}
                <span
                  className="text-gray-600 group-hover:text-blue-400
                                 transition-colors text-xl"
                >
                  →
                </span>
              </div>
            </div>
          </button>
        ))}
      </div>

      {/* Footer */}
      <div className="text-center mt-10 text-gray-700 text-xs">
        Powered by Claude AI · Data from CricAPI
      </div>
    </div>
  );

  function handleMatchSelect(match) {
    localStorage.setItem("selectedMatch", JSON.stringify(match));
    navigate(`/build/${match.id}`);
  }
}
