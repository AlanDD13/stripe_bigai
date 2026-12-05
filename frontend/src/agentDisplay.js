export function formatAgentStatus(text) {
  return text.replace(/^Status:\s*BLOCKED\b/i, 'Status: DECLINED');
}
