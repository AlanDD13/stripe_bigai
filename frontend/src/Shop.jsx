import Icon from './Icon.jsx';

const shopStatuses = {
  trusted: { label: 'Trusted', tone: 'success', icon: 'check' },
  new: { label: 'New shop', tone: 'neutral', icon: 'bag' },
  blocked: { label: 'Blocked shop', tone: 'danger', icon: 'lock' },
  suspected_scam: { label: 'Suspected scam', tone: 'warning', icon: 'alert' },
};

const shopSources = {
  mandate: 'Spending policy',
  bank_history: 'Bank history',
  human: 'Your decision',
  auto: 'SpendLock checks',
};

export function ShopBadge({ status }) {
  const shop = shopStatuses[status];
  if (!shop) return null;
  return <span className={`badge ${shop.tone} shop-badge`}><Icon name={shop.icon} size={13} />{shop.label}</span>;
}

export function ShopActions({ domain, status, decision, mutate, disabled, pending }) {
  if (!domain || !['held', 'refused'].includes(decision) || !['new', 'suspected_scam'].includes(status)) return null;
  const path = `/merchants/${encodeURIComponent(domain)}`;
  const blockKey = `block-shop-${domain}`;
  const trustKey = `trust-shop-${domain}`;
  const canTrust = decision === 'held' && status === 'new';

  return (
    <div className="shop-actions">
      <button type="button" className="button danger-button" disabled={disabled}
        onClick={() => mutate(blockKey, `${path}/block`, undefined, `Blocked ${domain} for future purchases.`)}>
        {pending === blockKey ? 'Blocking…' : 'Block this shop'}
      </button>
      {canTrust && <button type="button" className="button secondary" disabled={disabled}
        onClick={() => mutate(trustKey, `${path}/trust`, undefined, `Trusted ${domain} for future purchases.`)}>
        {pending === trustKey ? 'Trusting…' : 'Trust this shop'}
      </button>}
      {decision === 'held' && <p>These controls apply to future purchases. Review the current reservation separately.</p>}
    </div>
  );
}

export default function Shops({ merchants, mutate, disabled, pending }) {
  if (!Array.isArray(merchants)) return null;
  return (
    <details className="panel shops">
      <summary><span className="module-icon"><Icon name="bag" /></span><span className="summary-copy"><strong>Shops</strong></span><span className="summary-hint">{merchants.length} tracked</span><Icon name="chevron" size={18} /></summary>
      {merchants.length ? (
        <ul className="shop-list">
          {merchants.map(({ domain, source, status }) => (
            <li key={domain}>
              <div><strong>{domain}</strong>{shopSources[source] && <span>{shopSources[source]}</span>}</div>
              <div className="shop-list-actions">
                <ShopBadge status={status} />
                {status === 'blocked' && (
                  <button type="button" className="text-button" aria-label={`Unblock ${domain}`} disabled={disabled}
                    onClick={() => mutate(`unblock-shop-${domain}`, `/merchants/${encodeURIComponent(domain)}/trust`, undefined, `Unblocked and trusted ${domain}.`)}>
                    {pending === `unblock-shop-${domain}` ? 'Unblocking…' : 'Unblock'}
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      ) : <p className="shop-list-empty">Trusted and blocked shops will appear here.</p>}
    </details>
  );
}
