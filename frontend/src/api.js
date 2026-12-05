const base = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
export const agentId = import.meta.env.VITE_AGENT_ID || 'office-agent';

export async function request(path, { method = 'GET', body, signal } = {}) {
  const timeout = AbortSignal.timeout(12000);
  const response = await fetch(`${base}${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === 'string'
      ? data.detail
      : Array.isArray(data?.detail)
        ? data.detail.map((error) => error.msg).join('. ')
        : `The server returned ${response.status}. Please try again.`;
    throw new Error(detail);
  }
  return data;
}

export const eventsPath = `/events?agent_id=${encodeURIComponent(agentId)}`;

export function errorMessage(error) {
  if (error.name === 'TimeoutError') return 'The server took too long to respond. Check the latest status before trying again.';
  if (error instanceof TypeError) return 'Cannot reach the server. Check that the backend is running.';
  return error.message || 'Something went wrong. Please try again.';
}
