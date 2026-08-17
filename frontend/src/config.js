import axios from 'axios';

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

/**
 * Checks if the backend server is reachable.
 * Returns true if reachable, false otherwise.
 */
export async function checkBackendStatus() {
  try {
    const response = await axios.get(`${API_BASE_URL}/status`, { timeout: 2000 });
    return response.status === 200;
  } catch (error) {
    return false;
  }
}
