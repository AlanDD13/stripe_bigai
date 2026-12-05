import Icon from './Icon.jsx';
import BrandMark from './BrandMark.jsx';
import './landing.css';

const research = [
  {
    value: '$3T–$5T',
    description: 'Global retail that AI agents could orchestrate by 2030',
    source: 'McKinsey & Company',
    url: 'https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-agentic-commerce-opportunity-how-ai-agents-are-ushering-in-a-new-era-for-consumers-and-merchants',
  },
  {
    value: '22% vs. 4%',
    description: 'Would let AI buy over $100 with their approval vs. on its own',
    source: 'Okta’s 2026 consumer survey',
    url: 'https://www.okta.com/content/dam/auth0/site-assets/en_us/resources/ciam-trends-report-2026-en.pdf#page=14',
  },
  {
    value: '$107B',
    description: 'Projected global e-commerce fraud in 2029',
    source: 'Juniper Research',
    url: 'https://juniperresearch.com/press/pressreleasesecommerce-fraud-to-exceed-107bn-in-2029/',
  },
];

function LaunchLink({ children = 'Launch Office Spending' }) {
  return <a className="pitch-launch" href="/">{children}<Icon name="arrow" size={21} /></a>;
}

// Dark geometric hero adapted from Kokonut UI's Shape Landing Hero on 21st.dev.
function CheckoutPreview() {
  return <figure className="pitch-preview" aria-label="Example of a purchase held for human approval">
    <div className="pitch-lanes" aria-hidden="true"><i /><i /><i /></div>
    <div className="pitch-preview-content">
      <figcaption className="pitch-preview-label">Example checkout</figcaption>
      <div className="pitch-flow" aria-label="Shopping agent to SpendLock to Stripe">
        <div><Icon name="bag" /><span>Shopping agent</span></div>
        <div className="pitch-gate"><Icon name="lock" /><span>SpendLock</span></div>
        <div><Icon name="bank" /><span>Stripe</span></div>
      </div>
      <div className="pitch-receipt">
        <div className="pitch-receipt-header">
          <div className="pitch-item-icon"><Icon name="headphones" size={24} /></div>
          <div><h2>Wireless headphones</h2><p>Office Depot</p></div>
          <strong>€89.00</strong>
        </div>
        <div className="pitch-receipt-result">
          <span><Icon name="clock" size={16} /> Needs approval</span>
          <p>Above the €50 auto-pay limit</p>
        </div>
        <p className="pitch-receipt-note"><Icon name="lock" size={15} /> Payment held until you decide</p>
      </div>
    </div>
  </figure>;
}

const steps = [
  { title: 'Set a spending policy', text: 'Choose a budget, auto-pay limit and plain-language rules. SpendLock checks available funds through Open Bank Project.' },
  { title: 'Check the cart', text: 'Code enforces spending limits and duplicate protection. An AI judge flags suspicious instructions and can escalate a purchase for review.' },
  { title: 'Pay, hold or decline', text: 'Routine purchases can clear automatically. A Stripe hold lets you approve or reject a purchase that needs a decision. Refused carts stop before payment.' },
];

export default function Landing() {
  return <div className="pitch-page">
    <a className="skip-link" href="#pitch-main">Skip to the pitch</a>
    <header className="pitch-header pitch-shell">
      <a className="pitch-brand" href="/pitch" aria-label="SpendLock AI pitch"><BrandMark size={30} /><span>SpendLock <b>AI</b></span></a>
      <nav aria-label="Presentation"><a href="#how-it-works">How it works</a><a href="#business">Business model</a></nav>
    </header>
    <main id="pitch-main">
      <section className="pitch-hero pitch-shell" aria-labelledby="pitch-title">
        <div className="pitch-intro">
          <h1 id="pitch-title">Let AI shop.<br /><span>Keep control.</span></h1>
          <p>SpendLock checks what your AI shopping agent wants to buy against your spending policy. Routine orders can go through automatically. You approve or reject the ones that need a closer look.</p>
          <div className="pitch-actions"><LaunchLink /><a href="#how-it-works">See how it works <Icon name="chevron" size={16} /></a></div>
          <p className="pitch-integrations">Demo with Open Bank Project and Stripe test mode</p>
        </div>
        <CheckoutPreview />
      </section>
      <section className="pitch-market pitch-shell" aria-label="Market research">
        {research.map(({ value, description, source, url }) => <article key={source}>
          <strong>{value}</strong><p>{description}</p>
          <a href={url}>{source}</a>
        </article>)}
      </section>
      <section id="how-it-works" className="pitch-section pitch-shell">
        <div className="pitch-section-heading"><h2>How spending stays under control</h2><p>Spending rules run first. The AI can ask for more scrutiny. It can never override a refusal.</p></div>
        <ol className="pitch-steps">
          {steps.map(({ title, text }, index) => <li key={title}><span aria-hidden="true">0{index + 1}</span><div><h3>{title}</h3><p>{text}</p></div></li>)}
        </ol>
      </section>
      <section id="business" className="pitch-business">
        <div className="pitch-shell pitch-business-content">
          <div className="pitch-section-heading"><h2>Who pays for SpendLock?</h2><p>We’d sell to banks, spend-management teams, and platforms that want to add agent checkout with spending controls.</p></div>
          <dl className="pitch-pricing">
            <div><dt>Payment-volume fee</dt><dd><strong>0.20%–0.50%</strong> of agent-initiated spend</dd></div>
            <div><dt>Subscription</dt><dd><strong>€15–€49</strong> per active agent per month</dd></div>
            <div><dt>Enterprise licensing</dt><dd>Custom terms for audit and compliance teams</dd></div>
          </dl>
          <p className="pitch-pricing-note">Proposed pricing. At a 0.30% fee, $950M in annual payment volume would yield $2.85M in annual revenue.</p>
          <details className="pitch-roadmap"><summary>More market research <Icon name="chevron" size={18} /></summary>
            <p><strong>$190B–$385B</strong> in projected U.S. agentic e-commerce by 2030, or 10%–20% of U.S. online retail. <a href="https://www.morganstanley.com/insights/articles/agentic-commerce-market-impact-outlook">Morgan Stanley Research</a></p>
            <p><strong>$900B–$1T</strong> in projected U.S. retail revenue orchestrated by AI agents by 2030. <a href={research[0].url}>McKinsey &amp; Company</a></p>
            <p><strong>$33.41B</strong> in global payment card fraud losses in 2024. <a href="https://nilsonreport.com/news-events/nilson-in-the-news/">Nilson Report</a></p>
          </details>
          <details className="pitch-roadmap"><summary>What’s next <Icon name="chevron" size={18} /></summary><p>Single-use virtual cards and shared payment tokens, recurring requests with human review, and richer evidence for flagged purchases.</p></details>
        </div>
      </section>
    </main>
    <footer className="pitch-footer pitch-shell"><span>SpendLock AI</span><LaunchLink /></footer>
  </div>;
}
