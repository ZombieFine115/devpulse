// API helper for DevPulse
const API_URL = 'http://localhost:8000';

export async function getGameData(appId) {
    const response = await fetch(`${API_URL}/api/games/${appId}`);
    if (!response.ok) throw new Error('Failed to fetch game data');
    return response.json();
}

export async function getGameHistory(appId, days = 7) {
    const response = await fetch(`${API_URL}/api/games/${appId}/history?days=${days}`);
    if (!response.ok) throw new Error('Failed to fetch game history');
    return response.json();
}
