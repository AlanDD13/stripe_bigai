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

function LaunchLink() {
  return <a className="pitch-launch" href="/">Launch Office Spending<Icon name="arrow" size={21} /></a>;
}

const demoMoments = [
  { title: 'Pens and coffee', icon: 'coffee', amount: '€23.40', status: 'Paid automatically', tone: 'paid', detail: 'Within Maria’s spending policy.' },
  { title: 'Wireless headphones', icon: 'headphones', amount: '€89.00', status: 'Held for approval', tone: 'held', detail: 'Above the €50 limit. Maria decides.' },
  { title: 'Paperclip Store checkout', icon: 'bag', amount: '€34.50', status: 'Authorized, uncaptured', tone: 'held', detail: 'The shop requested €42.00.' },
];

const steps = [
  { title: 'Set a spending policy', text: 'Choose a budget, auto-pay limit and plain-language rules. SpendLock checks available funds through Open Bank Project.' },
  { title: 'Check the cart', text: 'Code enforces spending limits and checks the shop and checkout. A text filter flags hidden instructions. Claude reads Maria’s policy and can send a cart for review.' },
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
          <p>Maria wants her agent to restock the studio. She sets the spending rules. SpendLock lets routine orders go through and brings exceptions back to her.</p>
          <div className="pitch-actions"><LaunchLink /><a href="#how-it-works">See how it works <Icon name="chevron" size={16} /></a></div>
          <p className="pitch-integrations">Demo with Open Bank Project and Stripe test mode</p>
        </div>
        <figure className="pitch-studio">
          <img src="/maria-studio.png" width="1536" height="1024" alt="Illustration of Maria at her studio desk with coffee and a notebook" />
          <figcaption>Maria’s design studio</figcaption>
        </figure>
      </section>
      <section className="pitch-demo pitch-shell" aria-labelledby="pitch-demo-title">
        <h2 id="pitch-demo-title">Three moments in the demo</h2>
        <ol>
          {demoMoments.map(({ title, icon, amount, status, tone, detail }) => <li key={title}>
            <h3><Icon name={icon} size={19} />{title}</h3>
            <p className="pitch-amount">{amount}</p>
            <p className={`pitch-outcome ${tone}`}>{status}</p>
            <p>{detail}</p>
          </li>)}
        </ol>
      </section>
      <section id="how-it-works" className="pitch-section pitch-shell">
        <div className="pitch-section-heading"><h2>How spending stays under control</h2><p>Spending rules run first. The AI can ask for more scrutiny. It can never override a refusal.</p></div>
        <ol className="pitch-steps">
          {steps.map(({ title, text }, index) => <li key={title}><span aria-hidden="true">0{index + 1}</span><div><h3>{title}</h3><p>{text}</p></div></li>)}
        </ol>
      </section>
      <section id="business" className="pitch-business">
        <div className="pitch-shell pitch-business-content">
          <div className="pitch-business-case">
            <div className="pitch-section-heading"><h2>Start with procurement platforms</h2><p>Our first buyers run their own checkout. They can add SpendLock where payment decisions happen today.</p></div>
            <div className="pitch-forecast" aria-label="Market forecast">
              <strong>{research[0].value}</strong><p>{research[0].description}</p><a href={research[0].url}>{research[0].source}</a>
            </div>
          </div>
          <dl className="pitch-pricing">
            <div><dt>Pricing hypothesis</dt><dd>Subscription per active agent</dd></div>
            <div><dt>Pilot measures</dt><dd>Reviewer time saved and the share of known policy and checkout violations caught</dd></div>
          </dl>
          <details className="pitch-roadmap"><summary>More market research <Icon name="chevron" size={18} /></summary>
            {research.slice(1).map(({ value, description, source, url }) => <p key={source}><strong>{value}</strong> {description.toLowerCase()}. <a href={url}>{source}</a></p>)}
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
