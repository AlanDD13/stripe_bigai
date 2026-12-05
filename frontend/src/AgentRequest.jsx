import { useEffect, useRef, useState } from 'react';
import Icon from './Icon.jsx';
import { agentId, errorMessage, request } from './api.js';
import { formatAgentStatus } from './agentDisplay.js';

const MAX_REQUEST_LENGTH = 300;
const SYNC_TIMEOUT_MS = 100_000;
const REVIEW_OUTCOMES = { approved: 'Approved & paid.', rejected: 'Rejected. Reservation released.' };

function noOrderExplanation(runId, log) {
  if (!runId) return '';
  const prefix = `[${runId}] `;
  for (let index = log.length - 1; index >= 0; index -= 1) {
    const line = log[index];
    if (line.source !== 'agent') continue;
    const message = line.message.replace(`${agentId}: `, '');
    if (!message.startsWith(prefix)) continue;
    const detail = message.slice(prefix.length).trim();
    if (detail && !/^(?:Status:|New task:|Dashboard asked the agent:|Browsing \d+ products|Opened product page:|Checkout:)/i.test(detail)) return detail;
  }
  return '';
}

export default function AgentRequest({ run, order, log = [], connected, disabled, policyOpen, policyButton, onTogglePolicy, children }) {
  const [draft, setDraft] = useState('');
  const [scenarios, setScenarios] = useState([]);
  const [available, setAvailable] = useState(null);
  const [sending, setSending] = useState(false);
  const [acknowledged, setAcknowledged] = useState(null);
  const [error, setError] = useState('');
  const inputRef = useRef(null);
  const waitingForUpdate = acknowledged && acknowledged.id !== run?.run_id;
  const running = run?.state === 'running' || waitingForUpdate;
  const locked = sending || running;

  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    let timer;
    const loadScenarios = async (retry) => {
      try {
        const examples = await request('/agent/scenarios', { signal: controller.signal });
        if (controller.signal.aborted) return;
        if (!Array.isArray(examples)) throw new Error('Invalid scenario response');
        setScenarios(examples.filter((item) => item?.id && item.label && typeof item.request === 'string'));
        setAvailable(true);
      } catch {
        if (controller.signal.aborted) return;
        if (retry) timer = setTimeout(() => loadScenarios(false), 1200);
        else setAvailable(false);
      }
    };
    loadScenarios(true);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [connected]);

  useEffect(() => {
    if (!acknowledged) return;
    if (run?.run_id === acknowledged.id) {
      setAcknowledged(null);
      return;
    }
    const timer = setTimeout(() => {
      setAcknowledged(null);
      setDraft((current) => current || acknowledged.prompt);
      setError('The request status could not be confirmed. Check Purchases and Agent activity before sending it again.');
    }, SYNC_TIMEOUT_MS);
    return () => clearTimeout(timer);
  }, [acknowledged, run?.run_id]);

  const usePrompt = (prompt) => {
    setError('');
    setDraft(prompt.slice(0, MAX_REQUEST_LENGTH));
    inputRef.current?.focus();
  };

  const send = async (event) => {
    event.preventDefault();
    const prompt = draft.trim();
    if (!prompt || prompt.length > MAX_REQUEST_LENGTH || locked || disabled || !available) return;

    setSending(true);
    setError('');
    try {
      const result = await request('/agent/run', {
        method: 'POST',
        body: { request: prompt, agent_id: agentId },
      });
      if (!result?.run_id) throw new Error('The server did not confirm the request. Check Agent activity before trying again.');
      setAcknowledged({ id: result.run_id, prompt });
      setDraft('');
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setSending(false);
    }
  };

  const failed = run?.state === 'failed' && !locked;
  const completed = run?.state === 'done' && !locked;
  const summary = REVIEW_OUTCOMES[order?.decision] || run?.summary || 'Agent finished. Check Purchases for any new orders.';
  const explanation = completed && /^Status:\s*NO ORDER\b/i.test(summary) ? noOrderExplanation(run.run_id, log) : '';
  return (
    <section className="panel agent-request" aria-labelledby="agent-request-title">
      <div className="section-heading">
        <h2 id="agent-request-title">Ask your agent</h2>
        <button type="button" className="button secondary request-policy-button" ref={policyButton}
          aria-expanded={policyOpen} aria-controls="agent-policy-editor" onClick={onTogglePolicy}>
          <Icon name="settings" size={16} />Edit policy
        </button>
      </div>
      {children}
      <form className="request-form" onSubmit={send}>
        <div className="request-input">
          <label className="sr-only" htmlFor="shopping-request">What should your agent buy?</label>
          <input
            id="shopping-request"
            ref={inputRef}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Ask your agent to buy something…"
            maxLength={MAX_REQUEST_LENGTH}
            disabled={locked || available === false}
            required
          />
          <button type="submit" className="button primary" disabled={disabled || locked || !available || !draft.trim()}>
            Send <Icon name="arrow" size={16} />
          </button>
        </div>
        {scenarios.length > 0 && (
          <div className="request-examples" role="group" aria-label="Example requests">
            {scenarios.map((scenario) => (
              <button type="button" className="request-example" key={scenario.id} disabled={locked}
                aria-pressed={draft === scenario.request} onClick={() => usePrompt(scenario.request)}>
                {scenario.label}
              </button>
            ))}
          </div>
        )}
        {available === false && <p className="request-help">This backend does not support dashboard requests yet.</p>}
        {available && !locked && !error && !failed && !completed && (
          <p className="request-help">Purchases follow your spending policy.</p>
        )}
        {locked && (
          <p className="request-result" role="status"><span className="request-spinner" aria-hidden="true" />
            {sending ? 'Sending request…' : 'Agent is shopping…'}
          </p>
        )}
        {error && <p className="request-error" role="alert">{error}</p>}
        {failed && !error && (
          <div className="request-error">
            <p role="alert">{run.summary || 'The agent could not finish this request. Check Agent activity before trying again.'}</p>
            {run.request && <button className="text-button" type="button" onClick={() => usePrompt(run.request)}>Refill request</button>}
          </div>
        )}
        {completed && !error && (
          <div className="request-outcome" role="status">
            <p className="request-result">{formatAgentStatus(summary)}</p>
            {explanation && <p className="request-help">{explanation}</p>}
          </div>
        )}
      </form>
    </section>
  );
}
