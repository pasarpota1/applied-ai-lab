import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Trade = {
  trade_id: string; closed: string; symbol: string; side: string;
  quantity: number; entry: number; exit: number; fees: number; net: number;
};
type Report = {
  count: number; net: number; fees: number; win_rate: number | null; wins: number;
  losses: number; curve: {day: string; net: number}[]; symbols: Record<string, number>;
  recent: Trade[]; examples: string[];
};
type Answer = {label: string; value: number; unit: string};
const usd = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"});
const money = (n: number) => usd.format(n / 100);
const sign = (n: number) => n < 0 ? "loss" : n > 0 ? "gain" : "";
const message = (e: unknown) => e instanceof Error ? e.message : "Request failed";

async function api<T>(route: string, options?: RequestInit): Promise<T> {
  const res = await fetch("/api/" + route, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "Could not load the journal.");
  }
  return res.json();
}

function Chart({curve}: Pick<Report, "curve">) {
  const [hovered, setHovered] = useState<number | null>(null);
  const values = [0, ...curve.map(c => c.net)];
  const low = values.reduce((a,b) => Math.min(a,b));
  const high = values.reduce((a,b) => Math.max(a,b));
  const y = (n: number) => 14 + 154 * (high - n) / (high - low || 1);
  const x = (i: number) => 8 + i * 584 / (values.length - 1);
  const line = values.map((v,i) => x(i) + "," + y(v)).join(" ");
  const active = Math.min(hovered ?? curve.length, curve.length);
  return <article className="chart">
    <header><h2>Cumulative net P&amp;L</h2><output>{active ? curve[active - 1].day : "Start"} · {money(values[active])}</output></header>
    <svg viewBox="0 0 600 185" role="img" aria-label="Daily cumulative net profit in USD, after fees"
      onPointerLeave={() => setHovered(null)} onPointerMove={e => {
        const rect = e.currentTarget.getBoundingClientRect();
        const t = ((e.clientX - rect.left) / rect.width * 600 - 8) / 584;
        setHovered(Math.round(Math.max(0, Math.min(1, t)) * curve.length));
      }}>
      <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#479882" stopOpacity=".27"/>
        <stop offset="100%" stopColor="#479882" stopOpacity=".03"/>
      </linearGradient></defs>
      {[14,52.5,91,129.5,168].map(i => <line key={i} x1="8" x2="592" y1={i} y2={i} stroke="#e3e6de"/>)}
      <line x1="8" x2="592" y1={y(0)} y2={y(0)} stroke="#778c86" strokeDasharray="4 4"/>
      <polygon points={line + " 592," + y(0)} fill="url(#fill)"/>
      <polyline points={line} stroke="#16624f" strokeWidth="3" fill="none" strokeLinejoin="round"/>
      <line x1={x(active)} x2={x(active)} y1={14} y2={168} stroke="#8ba49e" strokeDasharray="3 3"/>
      <circle cx={x(active)} cy={y(values[active])} r="5" fill="#16624f" stroke="white" strokeWidth="2"/>
    </svg>
    <div className="dates"><span>{curve[0].day}</span><span>USD</span><span>{curve.at(-1)?.day}</span></div>
    <details><summary>View daily values</summary>{curve.map(c => <div className="row" key={c.day}><span>{c.day}</span>{money(c.net)}</div>)}</details>
  </article>;
}

function Ask({examples}: Pick<Report, "examples">) {
  const [question,setQuestion] = useState("");
  const [result,setResult] = useState("Select a question or enter your own using the same wording.");
  const [busy,setBusy] = useState(false);
  async function ask(text: string) {
    setQuestion(text); setBusy(true);
    try {
      const r = await api<Answer>("ask", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({question:text})});
      const value = r.unit === "USD cents" ? money(r.value) : String(r.value) + (r.unit === "%" ? "%" : "");
      setResult(r.label + " · " + value);
    } catch(e) {setResult(message(e));} finally {setBusy(false);}
  }
  return <article className="ask">
    <h2>Ask the journal</h2>
    <form onSubmit={e => {e.preventDefault(); void ask(question);}}>
      <input required maxLength={120} aria-label="Question" placeholder="What is my net P&L?" value={question}
        onChange={e => setQuestion(e.target.value)} disabled={busy}/>
      <button disabled={busy}>Ask</button>
    </form>
    <output aria-live="polite">{busy ? "Checking…" : result}</output>
    <div className="choices">{examples.map(q => <button className="chip" key={q} disabled={busy} onClick={() => ask(q)}>{q}</button>)}</div>
  </article>;
}

function Dashboard({r}: {r: Report}) {
  const pairs = Object.entries(r.symbols).sort((a,b) => Math.abs(b[1])-Math.abs(a[1]));
  const scale = Math.abs(pairs[0][1]) || 1;
  return <>
    <section className="stats">
      <div>Net P&amp;L<strong className={sign(r.net)}>{money(r.net)}</strong></div>
      <div>Closed trades<strong>{r.count}</strong></div>
      <div>Win rate<strong>{r.win_rate}%</strong></div>
      <div>Total fees<strong>{money(r.fees)}</strong></div>
    </section>
    <section className="grid">
      <Chart curve={r.curve}/>
      <Ask examples={r.examples}/>
      <article>
        <h2>Recent trades</h2>
        <div className="scroll"><table>
          <thead><tr>{["Closed","Symbol","Side","Qty","Entry","Exit","Fees","Net"].map(h => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>{r.recent.map(t => <tr key={t.trade_id}>
            <td>{t.closed}</td><td><b>{t.symbol}</b></td><td>{t.side}</td><td>{t.quantity}</td>
            <td>{money(t.entry)}</td><td>{money(t.exit)}</td><td>{money(t.fees)}</td>
            <td className={sign(t.net)}>{money(t.net)}</td>
          </tr>)}</tbody>
        </table></div>
      </article>
      <article><h2>Net by symbol</h2>
        {pairs.map(([s,v]) => <div className="symbol" key={s}>
          <div className="row"><b>{s}</b><strong className={sign(v)}>{money(v)}</strong></div>
          <div className="track"><span style={{width:(Math.abs(v)/scale * 50)+"%", left:(v<0?50+v/scale*50:50)+"%", background:v<0?"#b55339":"#368571"}}/></div>
        </div>)}
        <div className="row totals">{r.wins} wins · {r.losses} losses · {r.count-r.wins-r.losses} flat</div>
      </article>
    </section>
  </>;
}

function App() {
  const [report,setReport] = useState<Report>();
  const [status,setStatus] = useState("Loading…");
  const [busy,setBusy] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  useEffect(() => {api<Report>("report").then(data=>{setReport(data);setStatus("");}).catch(e=>setStatus(message(e)));}, []);
  async function send(file?: File) {
    setBusy(true); setStatus("Importing…");
    try {
      const body = file ?? await (await fetch("/api/sample")).blob();
      const {imported} = await api<{imported:number}>("import",{method:"POST",body,headers:{"Content-Type":"text/csv"}});
      setReport(await api<Report>("report")); setStatus("Imported " + imported + " trades.");
    } catch(e) {setStatus(message(e));} finally {setBusy(false);}
  }
  return <main>
    <header className="mast"><b><span aria-hidden="true">▥</span> Closebook</b><small>LOCAL JOURNAL &nbsp; / &nbsp; USD</small></header>
    <header className="top">
      <h1>Trading journal</h1>
      <div><a href="/api/sample">Sample CSV</a>
        <input hidden ref={picker} type="file" accept=".csv,text/csv" onChange={e=>{
          const file=e.currentTarget.files?.[0]; if(file) void send(file); e.currentTarget.value="";
        }}/>
        <button onClick={()=>picker.current?.click()} disabled={busy}>Import CSV</button>
      </div>
    </header>
    <p role="status">{status}</p>
    {report && (report.count ? <Dashboard key={report.count} r={report}/> :
      <article className="empty"><h2>Start with ten fictional trades</h2>
        <p>Explore gains, fees and drawdowns across three synthetic symbols, or import a CSV with the same columns.</p>
        <button disabled={busy} onClick={()=>send()}>Load sample trades</button>
      </article>)}
    <footer>Closed trades only · Results include fees · Win rate includes flat trades in the denominator</footer>
  </main>;
}
createRoot(document.getElementById("root")!).render(<App/>);
