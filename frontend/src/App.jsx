import { Routes, Route, Navigate } from "react-router-dom";
import MatchSelector from "./pages/MatchSelector";
import TeamBuilder from "./pages/TeamBuilder";
import TeamResult from "./pages/TeamResult";

// Each Route maps a URL path to a page component
// Navigate redirects / to /matches automatically
export default function App() {
  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <Routes>
        <Route path="/" element={<Navigate to="/matches" />} />
        <Route path="/matches" element={<MatchSelector />} />
        <Route path="/build/:matchId" element={<TeamBuilder />} />
        <Route path="/result" element={<TeamResult />} />
      </Routes>
    </div>
  );
}
