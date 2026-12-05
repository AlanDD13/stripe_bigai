import { useEffect, useRef, useState } from 'react';
import Icon from './Icon.jsx';
import BrandMark from './BrandMark.jsx';
import useEvents from './useEvents.js';
import AgentRequest from './AgentRequest.jsx';
import Shops, { ShopActions, ShopBadge } from './Shop.jsx';
import { formatAgentStatus } from './agentDisplay.js';
import { agentId } from './api.js';

const euro = new Intl.NumberFormat('en-IE', { style: 'currency', currency: 'EUR' });
const money = (value) => euro.format(value || 0);
const time = (stamp) => new Date(stamp * 1000).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
const states = {
  captured: { label: 'Paid automatically', tone: 'success', icon: 'check' },
  held: { label: 'Needs approval', tone: 'warning', icon: 'clock' },
  approved: { label: 'Approved & paid', tone: 'success', icon: 'check' },
  rejected: { label: 'Rejected', tone: 'neutral', icon: 'close' },
  refused: { label: 'Declined', tone: 'danger', icon: 'lock' },
};
const sourceNames = { agent: 'Shopping agent', rules: 'Rules', judge: 'AI check', stripe: 'Stripe', obp: 'Bank', human: 'You', system: 'SpendLock' };
const NOTICE_DURATION_MS = 5000;

function useNewOrderFeedback(snapshotOrders, announce) {
  const seen = useRef(null);
  const [highlighted, setHighlighted] = useState(new Set());

  useEffect(() => {
    if (!snapshotOrders) return;
    const orders = snapshotOrders.filter((order) => order.agent_id === agentId);
    const added = seen.current ? orders.filter((order) => !seen.current.has(order.order_id)) : [];
    seen.current = new Set(orders.map((order) => order.order_id));
    if (!added.length) return;

    setHighlighted(new Set(added.map((order) => order.order_id)));
    const order = added.find((entry) => entry.decision === 'refused')
      || added.find((entry) => entry.decision === 'held') || added[0];
    const title = order.items.map((item) => item.name).join(' + ') || 'Order';
    const outcome = states[order.decision];
    if (!outcome) return;
    const reason = order.decision === 'refused' ? order.reasons?.find((entry) => entry.trim()) : '';
    announce(`${outcome.label} · ${title} · ${money(order.total_eur)}${reason ? `. ${reason}` : ''}`, outcome.tone);
  }, [snapshotOrders, announce]);

  useEffect(() => {
    if (!highlighted.size) return;
    const timeout = setTimeout(() => setHighlighted(new Set()), NOTICE_DURATION_MS);
    return () => clearTimeout(timeout);
  }, [highlighted]);

  return highlighted;
}

function Toast({ notice, dismiss }) {
  useEffect(() => {
    if (!notice) return;
    const timeout = setTimeout(dismiss, NOTICE_DURATION_MS);
    return () => clearTimeout(timeout);
  }, [notice, dismiss]);

  if (!notice) return null;
  const icon = notice.tone === 'danger' ? 'alert' : notice.tone === 'warning' ? 'clock' : 'check';
  return <div className={`feedback-toast ${notice.tone}`} data-testid="dashboard-notice">
    <div role="status"><Icon name={icon} size={19} /><span>{notice.message}</span></div>
    <button className="icon-button" aria-label="Dismiss notification" onClick={dismiss}><Icon name="close" size={17} /></button>
  </div>;
}
const bankModes = { live: 'Live sandbox balance', fallback: 'Recorded sandbox response', stub: 'Simulated bank balance' };

function Badge({ decision }) {
  const state = states[decision] || { label: decision, tone: 'neutral', icon: 'alert' };
  return <span className={`badge ${state.tone}`}><Icon name={state.icon} size={14} />{state.label}</span>;
}

function ServiceModes({ balance, modes }) {
  const stripeMode = { test: 'test', stub: 'stub' }[modes?.stripe];
  const bankMode = { live: 'live', fallback: 'fallback', stub: 'stub' }[modes?.obp];
  const judgeMode = { llm: 'live', stub: 'stub' }[modes?.judge];
  let bankAmount = '-';
  if (balance) {
    try {
      bankAmount = new Intl.NumberFormat('en-IE', { style: 'currency', currency: balance.currency }).format(balance.amount);
    } catch {
      bankAmount = `${balance.amount} ${balance.currency}`;
    }
  }
  const rows = [
    ['Stripe', { test: 'Test payments', stub: 'Simulated payments' }[modes?.stripe]],
    ['Bank', bankModes[modes?.obp]],
    ['AI check', { llm: 'Live model', stub: 'Offline policy check' }[modes?.judge]],
  ];
  return <details className="services disclosure-popover">
    <summary aria-label={`Bank balance ${balance ? bankAmount : 'unavailable'}, OBP ${bankMode || 'unknown'}, Stripe ${stripeMode || 'unknown'}, AI ${judgeMode || 'unknown'}. Service details`}>
      <span className="header-bank"><Icon name="bank" size={17} />Bank <strong>{bankAmount}</strong><span className="bank-mode">OBP {bankMode || 'unknown'}</span></span>
      <span className="header-mode">Stripe <strong>{stripeMode || 'unknown'}</strong></span>
      <span className="header-mode">AI <strong>{judgeMode || 'unknown'}</strong></span>
      <Icon name="chevron" size={16} />
    </summary>
    <div className="service-menu"><h2>Service modes</h2>{rows.map(([name, value]) => <div className="service-row" key={name}><span>{name}</span><strong>{value || 'Not reported'}</strong></div>)}{!balance && <p>Bank balance is unavailable.</p>}<p>Bank balances and Stripe reservations are independent in this demo.</p></div>
  </details>;
}

function Budget({ data, orders }) {
  const cap = data?.mandate?.cap_eur || 0;
  const used = data?.spent_eur || 0;
  const remaining = Math.max(0, cap - used);
  const reserved = orders.filter((o) => o.decision === 'held').reduce((sum, o) => sum + o.total_eur, 0);
  const paid = orders.filter((o) => ['captured', 'approved'].includes(o.decision)).reduce((sum, o) => sum + o.total_eur, 0);
  const bank = data?.balance?.amount;
  const buffer = data?.mandate?.min_balance_eur ?? 0;
  const bankFree = Number.isFinite(bank) ? Math.max(0, bank - reserved - buffer) : null;
  const safe = bankFree === null ? remaining : Math.min(remaining, bankFree);
  const share = cap ? remaining / cap : 1;
  const level = !data?.mandate ? '' : share <= 0.1 ? 'critical' : share <= 0.25 ? 'low' : '';
  const levelLabel = { critical: 'Almost out of budget', low: 'Budget running low' }[level];
  return <section className={`budget-panel ${level ? `budget-${level}` : ''}`} aria-label="Spending budget">
    <div className="budget-head">
      <div className="budget-amount"><span>Budget remaining</span><strong data-testid="remaining">{data?.mandate ? money(remaining) : '-'}</strong></div>
      {levelLabel && <span className="budget-level"><Icon name="alert" size={14} />{levelLabel}</span>}
    </div>
    <div className="budget-usage">
      <div className="budget-track" aria-hidden="true"><span className="paid-fill" style={{ width: `${cap ? Math.min(100, paid / cap * 100) : 0}%` }} /><span className="held-fill" style={{ width: `${cap ? Math.min(Math.max(0, 100 - paid / cap * 100), reserved / cap * 100) : 0}%` }} /></div>
      <div className="budget-caption">{data ? <><span><i className="paid-fill" />{money(paid)} paid</span><span><i className="held-fill" />{money(reserved)} reserved</span><span>of {data?.mandate ? money(cap) : '-'}</span></> : <span>Budget unavailable</span>}</div>
    </div>
    <dl className="money-facts">
      <div><dt>Bank balance</dt><dd>{Number.isFinite(bank) ? money(bank) : '-'}</dd></div>
      <div><dt>Safety buffer</dt><dd>{buffer > 0 ? money(buffer) : 'Off'}</dd></div>
      <div className="money-safe"><dt>Safe to spend now</dt><dd>{data?.mandate ? money(safe) : '-'}</dd></div>
    </dl>
    {used > cap && <p className="budget-overrun">Existing purchases exceed this budget. Increase the budget or release held purchases.</p>}
  </section>;
}

function Policy({ mandate, mutate, disabled, pending, open, onClose }) {
  const [draft, setDraft] = useState(null);
  const [dirty, setDirty] = useState(false);
  const [validation, setValidation] = useState('');
  useEffect(() => { if (!dirty) setDraft(mandate ? { ...mandate } : null); }, [mandate, dirty]);

  const change = (field, value) => {
    setDirty(true);
    setDraft((current) => ({ ...current, [field]: value }));
    setValidation('');
  };

  const save = async (event) => {
    event.preventDefault();
    const cap = Number(draft.cap_eur);
    const threshold = Number(draft.auto_approve_under_eur);
    const safetyBuffer = Number(draft.min_balance_eur ?? 0);
    if (![cap, threshold, safetyBuffer].every(Number.isFinite) || cap <= 0 || threshold < 0 || safetyBuffer < 0 || !draft.rules_text.trim()) {
      setValidation('Enter a positive budget, an auto-pay limit and safety buffer of €0 or more, and your spending rules.');
      return;
    }
    const saved = await mutate('policy', '/mandate', {
      ...draft, cap_eur: cap, auto_approve_under_eur: threshold, min_balance_eur: safetyBuffer,
    }, 'Spending policy saved.');
    if (saved) {
      setDirty(false);
      onClose();
    }
  };

  const cancel = () => {
    setDirty(false);
    setValidation('');
    onClose();
  };

  return (
    <form id="agent-policy-editor" className="policy-form" aria-label="Spending policy" hidden={!open} onSubmit={save}>
      {draft ? <>
        <div className="form-columns">
          <label>Total budget (€)
            <input type="number" min="0.01" step="0.01" required value={draft.cap_eur} disabled={disabled}
              onChange={(event) => change('cap_eur', event.target.value)} />
          </label>
          <label>Auto-pay below (€)
            <input type="number" min="0" step="0.01" required value={draft.auto_approve_under_eur} disabled={disabled}
              onChange={(event) => change('auto_approve_under_eur', event.target.value)} />
          </label>
        </div>
        <label>Safety buffer (€)
          <input type="number" min="0" step="0.01" required value={draft.min_balance_eur ?? 0} disabled={disabled}
            aria-describedby="safety-buffer-note" onChange={(event) => change('min_balance_eur', event.target.value)} />
        </label>
        <p id="safety-buffer-note" className="field-note">The minimum to keep in your bank account. Use €0 to turn it off.</p>
        <label>What can your agent buy?
          <textarea rows="3" required value={draft.rules_text} disabled={disabled}
            onChange={(event) => change('rules_text', event.target.value)} />
        </label>
        {validation && <p role="alert" className="inline-error">{validation}</p>}
        <div className="form-actions">
          <button className="button primary" disabled={disabled || !dirty} type="submit">{pending === 'policy' ? 'Saving…' : 'Save policy'}</button>
          <button className="button quiet" type="button" disabled={!!pending} onClick={cancel}>Cancel</button>
        </div>
      </> : <p className="field-note">Waiting for this agent’s spending policy.</p>}
    </form>
  );
}

function productIcon(order) {
  const names = order.items.map((item) => item.name).join(' ').toLowerCase();
  return /headphone/.test(names) ? 'headphones' : /coffee/.test(names) ? 'coffee' : /pen|notebook/.test(names) ? 'pen' : 'bag';
}

function CheckoutComparison({ quoted, checkout }) {
  if (!Number.isFinite(quoted) || !Number.isFinite(checkout)) return null;
  const difference = Math.round(checkout * 100) - Math.round(quoted * 100);
  if (difference === 0) return null;
  const change = `${difference > 0 ? '+' : '−'}${money(Math.abs(difference) / 100)}`;

  return (
    <div className="checkout-comparison" role="group" aria-label="Checkout price comparison">
      <Icon name="alert" size={17} />
      <span>Quoted <strong>{money(quoted)}</strong></span>
      <Icon name="arrow" size={16} />
      <span>Checkout <strong>{money(checkout)}</strong></span>
      <span className="checkout-difference">{change}</span>
    </div>
  );
}

function Order({ order, open, onToggle, mutate, disabled, pending, fromRequest, shopStatus, highlighted }) {
  const title = order.items.map((item) => item.name).join(' + ') || 'Purchase';
  const state = states[order.decision];
  const detailId = `details-${order.order_id}`;
  const riskSignals = order.risk_signals || [];
  const reasons = order.reasons.filter((reason) => !riskSignals.includes(reason));
  const shopLabel = { trusted: 'trusted', new: 'new shop', blocked: 'blocked', suspected_scam: 'suspected scam' }[shopStatus];
  const shopTitle = order.merchant_domain ? `Paid to ${order.merchant_domain}${shopLabel ? ` (${shopLabel})` : ''}` : undefined;
  return <article id={`order-${order.order_id}`} className={`order ${open ? 'expanded' : ''} ${order.decision === 'held' ? 'order-held' : ''} ${fromRequest ? 'order-from-request' : ''} ${highlighted ? `order-highlight ${state?.tone || ''}` : ''}`}>
    <button className="order-summary" aria-expanded={open} aria-controls={detailId} onClick={onToggle}>
      <span className="product-icon"><Icon name={productIcon(order)} size={24} /></span>
      <span className="order-name"><strong>{title}</strong><span>{time(order.created_at)} <span className="merchant-separator">·</span> <span className="order-merchant" title={shopTitle}>{order.merchant}</span>{fromRequest && <span className="request-order-label"> · From your request</span>}</span><ShopBadge status={shopStatus} /></span>
      <strong className="order-amount">{money(order.total_eur)}</strong>
      <Badge decision={order.decision} />
      <Icon name="chevron" size={18} className="order-chevron" />
    </button>
    {open && <div className="order-detail" id={detailId}>
      <CheckoutComparison quoted={order.quoted_total_eur} checkout={order.checkout_total_eur} />
      <div className="decision-reasons">
        {order.decision === 'refused' && order.merchant_domain ? (
          <div className="shop-review-heading">
            <h3>Decision details</h3>
            <ShopActions domain={order.merchant_domain} status={shopStatus} decision={order.decision} mutate={mutate} disabled={disabled} pending={pending} />
          </div>
        ) : <h3>{order.decision === 'held' ? 'Why it needs you' : 'Decision details'}</h3>}
        {reasons.length ? <ul>{reasons.map((reason, i) => <li key={`${i}-${reason}`}>{reason}</li>)}</ul> : <p>{state?.label || order.decision}</p>}
        {order.injection_evidence && <details className="trap-evidence"><summary><Icon name="alert" size={15} />What the hidden text said<Icon name="chevron" size={15} /></summary><blockquote>{order.injection_evidence}</blockquote><p>Found in the shop's product text. Nothing was paid because of it.</p></details>}
        {order.merchant_domain && <p className="shop-domain">Shop domain <strong>{order.merchant_domain}</strong></p>}
        {riskSignals.length > 0 && <div className="shop-risk"><h4><Icon name="alert" size={16} />Shop warning signs</h4><ul>{riskSignals.map((signal, i) => <li key={`${i}-${signal}`}>{signal}</li>)}</ul></div>}
      </div>
      {order.decision === 'held' && <><p className="reservation-note"><Icon name="lock" size={15} />{money(order.total_eur)} reserved. Approve to complete payment, or reject to release it.</p><div className="decision-actions"><button className="button primary" disabled={disabled} onClick={() => mutate(`approve-${order.order_id}`, `/orders/${encodeURIComponent(order.order_id)}/approve`, undefined, `Approved: ${money(order.total_eur)} payment completed.`)}>{pending === `approve-${order.order_id}` ? 'Approving…' : `Approve ${money(order.total_eur)}`}<Icon name="arrow" size={17} /></button><button className="button secondary" disabled={disabled} onClick={() => mutate(`reject-${order.order_id}`, `/orders/${encodeURIComponent(order.order_id)}/reject`, undefined, 'Purchase rejected. Reservation released.')}>{pending === `reject-${order.order_id}` ? 'Rejecting…' : 'Reject purchase'}</button></div></>}
      {order.decision === 'approved' && <p className="outcome-note"><Icon name="check" size={16} />You approved this purchase. Payment completed.</p>}
      {order.decision === 'rejected' && <p className="outcome-note">You rejected this purchase. Reservation released.</p>}
      {order.decision === 'held' && <ShopActions domain={order.merchant_domain} status={shopStatus} decision={order.decision} mutate={mutate} disabled={disabled} pending={pending} />}
      <details className="items-disclosure"><summary>Items & product descriptions <span>{order.items.length}</span><Icon name="chevron" size={16} /></summary><div className="item-list">{order.items.map((item, index) => <div className="cart-item" key={`${item.name}-${index}`}><div><strong>{item.name}</strong><span>{item.qty} × {money(item.price_eur)}</span></div><strong>{money(item.qty * item.price_eur)}</strong>{item.description && <p>{item.description}</p>}</div>)}</div><div className="order-reference">Order {order.order_id}{order.payment_intent_id && <span>Payment {order.payment_intent_id}</span>}</div></details>
    </div>}
  </article>;
}

function Purchases({ orders, data, mutate, disabled, pending, highlighted, focus }) {
  const [filter, setFilter] = useState('all');
  const [openId, setOpenId] = useState(null);
  useEffect(() => {
    if (!focus) return;
    setFilter('all');
    setOpenId(focus.id);
    requestAnimationFrame(() => document.getElementById(`order-${focus.id}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' }));
  }, [focus]);
  const seen = useRef(new Set());
  useEffect(() => {
    const newReview = orders.find((o) => !seen.current.has(o.order_id) && (
      o.decision === 'held' || (o.decision === 'refused' && o.merchant_status === 'suspected_scam' && o.risk_signals?.length)
    ));
    orders.forEach((o) => seen.current.add(o.order_id));
    if (newReview) setOpenId(newReview.order_id);
    if (!orders.length) { seen.current.clear(); setOpenId(null); }
  }, [orders]);
  const heldCount = orders.filter((o) => o.decision === 'held').length;
  const shops = new Map((data?.merchants || []).map((shop) => [shop.domain, shop.status]));
  const visible = orders.filter((o) => filter === 'all' || (filter === 'paid' ? ['captured', 'approved'].includes(o.decision) : filter === 'closed' ? ['refused', 'rejected'].includes(o.decision) : o.decision === 'held'))
    .sort((a, b) => Number(b.decision === 'held') - Number(a.decision === 'held') || b.created_at - a.created_at);
  return <section className="panel purchases" aria-labelledby="purchases-title">
    <div className="section-heading"><div className="purchases-title"><h2 id="purchases-title">Purchases</h2>{heldCount > 0 && <p className="decision-strip" role="note"><strong>{heldCount} waiting for you</strong>{money(orders.filter((o) => o.decision === 'held').reduce((sum, o) => sum + o.total_eur, 0))} reserved, nothing paid yet</p>}</div><label className="filter-label"><span className="sr-only">Filter purchases</span><select value={filter} onChange={(e) => setFilter(e.target.value)}><option value="all">All purchases</option><option value="held">Needs approval</option><option value="paid">Paid</option><option value="closed">Declined & rejected</option></select></label></div>
    {!data ? <div className="loading-orders" aria-label="Loading purchases"><div /><div /><div /></div> : !orders.length ? <div className="empty-state"><span className="empty-icon"><Icon name="bag" size={30} /></span><h3>Ready when your agent is.</h3><p>Purchases will appear here as your agent shops.<br />You’ll see what was paid and what needs your say.</p><span className="empty-note"><Icon name="lock" size={14} />Your spending policy sets the limits.</span></div> : !visible.length ? <div className="empty-filter"><h3>No purchases in this view.</h3><button className="text-button" onClick={() => setFilter('all')}>Show all purchases</button></div> : <div className="order-list">{visible.map((order) => (
      <Order key={order.order_id} order={order} open={openId === order.order_id}
        onToggle={() => setOpenId(openId === order.order_id ? null : order.order_id)}
        mutate={mutate} disabled={disabled} pending={pending}
        fromRequest={data.agent_run?.order_id === order.order_id} highlighted={highlighted.has(order.order_id)}
        shopStatus={shops.get(order.merchant_domain) || order.merchant_status} />
    ))}</div>}
    <div className="purchases-footer"><Icon name="lock" size={14} /><span>Hard rules set the limits. AI can only make them stricter.</span></div>
  </section>;
}

function orderSummary(order) {
  const title = order.items.map((item) => item.name).join(' + ') || 'Purchase';
  return `${title}, ${money(order.total_eur)}, ${states[order.decision]?.label || order.decision}. Click to open.`;
}

function withOrderLinks(message, orders, onOpenOrder) {
  const parts = message.split(/(\bord_[a-z0-9]+\b)/);
  return parts.map((part, i) => {
    const order = /^ord_[a-z0-9]+$/.test(part) && orders.get(part);
    return order
      ? <button type="button" key={i} className="order-link" title={orderSummary(order)} onClick={() => onOpenOrder(part)}>{part}</button>
      : part;
  });
}

function LogLine({ line, compact = false, orders = new Map(), onOpenOrder = () => {} }) {
  let message = line.message;
  if (line.source === 'agent') {
    const prefix = `${agentId}: `;
    if (message.startsWith(prefix)) message = message.slice(prefix.length);
    message = message.replace(/^\[run_[a-z0-9_-]+\]\s*/i, '');
  }
  if (compact && line.source === 'stripe') {
    message = message.replace(/\s*\(pi_[^)]+\)/g, '').replace(/\bpi_[A-Za-z0-9_]+\b/g, 'payment');
  }
  if (compact && line.source === 'agent') {
    const prefix = `${agentId}: `;
    if (message.startsWith(prefix)) message = message.slice(prefix.length);
    message = message.replace(/^\[run_[a-z0-9_-]+\]\s*/i, '').replace(/\*\*([^*]+)\*\*/g, '$1');
  }
  message = formatAgentStatus(message);
  return <li className="log-line"><span className={`log-marker source-${line.source}`} /><div><div className="log-meta"><strong>{sourceNames[line.source] || line.source}</strong><time>{time(line.ts)}</time></div><p>{withOrderLinks(message, orders, onOpenOrder)}</p></div></li>;
}

function Activity({ log, data, onOpenOrder }) {
  const orders = new Map((data?.orders || []).map((order) => [order.order_id, order]));
  const useful = log.filter((line) => line.source !== 'system' && !(line.source === 'judge' && /^allow:/i.test(line.message)));
  const latest = (useful.length ? useful : log.filter((line) => line.source === 'system')).slice(-3).reverse();
  return <section className="panel activity" aria-labelledby="activity-title"><div className="section-heading"><div><Icon name="activity" size={22} /><h2 id="activity-title">Agent activity</h2></div></div>
    {!data ? <p className="activity-empty">Connecting to your workspace…</p> : !log.length ? <p className="activity-empty">Your agent’s shopping steps and payment decisions will appear here.</p> : <><ol className="recent-log" aria-label="Recent activity">{latest.map((line, i) => <LogLine key={`${line.ts}-${i}`} line={line} compact orders={orders} onOpenOrder={onOpenOrder} />)}</ol><details className="full-log"><summary>Full activity <span>{log.length}</span><Icon name="chevron" size={16} /></summary><ol className="log-history" aria-label="Full activity history">{log.map((line, i) => <LogLine key={`${line.ts}-${i}`} line={line} orders={orders} onOpenOrder={onOpenOrder} />)}</ol></details></>}
  </section>;
}

function DemoControls({ mutate, disabled, pending }) {
  const [confirm, setConfirm] = useState(false);
  return <details className="demo-controls"><summary>Demo controls<Icon name="chevron" size={15} /></summary><div><p>Reset releases held reservations, clears purchases and activity, and restores the default policy.</p>{confirm ? <div className="reset-confirm"><strong>Reset this workspace?</strong><div><button className="button danger-button" disabled={disabled} onClick={async () => { if (await mutate('reset', '/reset', undefined, 'Demo reset. Default policy restored.')) setConfirm(false); }}>{pending === 'reset' ? 'Resetting…' : 'Release holds & reset'}</button><button className="button quiet" disabled={!!pending} onClick={() => setConfirm(false)}>Keep workspace</button></div></div> : <button className="text-button" disabled={disabled} onClick={() => setConfirm(true)}>Reset demo</button>}</div></details>;
}

export default function App() {
  const state = useEvents();
  const [policyOpen, setPolicyOpen] = useState(false);
  const [focusOrder, setFocusOrder] = useState(null);
  const openOrder = (id) => setFocusOrder({ id, at: Date.now() });
  const policyButton = useRef(null);
  const { data, connected, lastSync, connectionError, actionError, notice, pending, mutate, refresh, announce, dismissNotice } = state;
  const highlighted = useNewOrderFeedback(data?.orders, announce);
  const orders = (data?.orders || []).filter((order) => order.agent_id === agentId);
  const requestOrder = orders.find((order) => order.order_id === data?.agent_run?.order_id);
  const disabled = !connected || !!pending;
  const heldCount = orders.filter((order) => order.decision === 'held').length;
  useEffect(() => {
    document.title = heldCount ? `(${heldCount}) Needs your OK · SpendLock AI` : 'SpendLock AI · Office spending';
  }, [heldCount]);
  const closePolicy = () => {
    setPolicyOpen(false);
    policyButton.current?.focus();
  };
  return <><a className="skip-link" href="#purchases-title">Skip to purchases</a><header className="app-header"><div className="header-inner"><a className="brand" href="/" aria-label="SpendLock AI home"><BrandMark size={30} /><span>SpendLock <b>AI</b></span></a><span className="workspace-name">Maria’s studio</span><div className="header-tools"><span className={`connection ${connected ? 'online' : ''}`} role="status"><span />{connected ? 'Connected' : data ? 'Reconnecting' : 'Connecting'}</span><ServiceModes balance={data?.balance} modes={data?.modes} /></div></div></header>
    <main id="main" className="workspace"><div className="page-heading"><div><h1>Office spending</h1><p>Your agent shops. You have the final say.</p></div><span className="workspace-tag">Stripe test workspace</span></div>
      {connectionError && <div className="message connection-message" role="alert"><Icon name="alert" /><div><strong>{data ? 'Updates paused. Showing the last confirmed state.' : 'Waiting for the backend.'}</strong><p>{connectionError}{lastSync ? ` Last updated ${lastSync.toLocaleTimeString('en-GB')}.` : ''} Retrying automatically.</p></div><button className="button secondary" onClick={() => refresh()}>Retry now</button></div>}
      {actionError && <div className="message error-message" role="alert"><Icon name="alert" /><div><strong>Action could not be confirmed</strong><p>{actionError}</p><p>Review the latest order status before trying again.</p></div></div>}
      <Toast notice={notice} dismiss={dismissNotice} />
      <div className="main-grid request-layout">
        <div className="money-column"><Budget data={data} orders={orders} /></div>
        <AgentRequest run={data?.agent_run} order={requestOrder} log={data?.log} connected={connected} disabled={disabled || !data?.mandate}
          policyOpen={policyOpen} policyButton={policyButton} onTogglePolicy={() => setPolicyOpen((open) => !open)}>
          <Policy mandate={data?.mandate} mutate={mutate} disabled={disabled} pending={pending} open={policyOpen} onClose={closePolicy} />
        </AgentRequest>
        <div className="control-column"><Purchases orders={orders} data={data} mutate={mutate} disabled={disabled} pending={pending} highlighted={highlighted} focus={focusOrder} /></div>
        <aside className="activity-column" aria-label="Activity and controls">
          <Activity log={data?.log || []} data={data} onOpenOrder={openOrder} />
          <Shops merchants={data?.merchants} mutate={mutate} disabled={disabled} pending={pending} />
          <DemoControls mutate={mutate} disabled={disabled || data?.agent_run?.state === 'running'} pending={pending} />
        </aside>
      </div>
    </main></>;
}
