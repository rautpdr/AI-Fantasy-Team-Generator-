import axios from "axios";

// All API calls go through this instance
// If backend URL changes, update only here
const api = axios.create({
  baseURL: "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

// Matches
export const fetchMatches = () => api.get("/matches/");
export const fetchToss = (matchId) => api.get(`/matches/${matchId}/toss`);
export const updateTossManually = (matchId, tossWinner, tossElection) =>
  api.put(
    `/matches/${matchId}/toss?toss_winner=${tossWinner}&toss_election=${tossElection}`,
  );

// Players
export const fetchPlayers = (matchId) => api.get(`/players/${matchId}`);
export const saveCredits = (matchId, creditsData) =>
  api.post(`/players/${matchId}/credits`, creditsData);
export const getSavedCredits = (matchId) =>
  api.get(`/players/${matchId}/credits`);

// Team Generation
export const generateTeam = (payload) => api.post("/team/generate", payload);
export const getSavedTeams = (matchId) => api.get(`/team/saved/${matchId}`);
