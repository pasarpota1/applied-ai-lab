"use strict";

// The ten fictional rows in journal/sample.csv. All dollar values here are whole numbers.
const trades = `S001,2026-01-05,AXQ,long,10,10,12,1
S002,2026-01-06,BNQ,short,5,20,22,1
S003,2026-01-07,AXQ,long,20,20,20,0
S004,2026-01-08,CZQ,short,8,10,8,1
S005,2026-01-09,BNQ,long,5,18,15,1
S006,2026-01-12,AXQ,short,10,12,11,1
S007,2026-01-13,CZQ,long,20,7,9,2
S008,2026-01-14,BNQ,long,3,10,9,1
S009,2026-01-15,CZQ,short,10,12,13,1
S010,2026-01-16,AXQ,long,12,13,15,2`.split("\n").map(line => {
  const [id, day, symbol, side, qty, entry, exit, fee] = line.split(",");
  const net = qty * (exit - entry) * (side === "long" ? 1 : -1) - fee;
  return { id, date: "Jan " + Number(day.slice(-2)), symbol, side, qty, entry, exit, fee: +fee, net };
});
const $ = selector => document.querySelector(selector);
const usd = value => (value < 0 ? "−" : "") + "$" + Math.abs(value);
const tone = n => n < 0 ? "loss" : n > 0 ? "gain" : "";
const sum = (rows, key) => rows.reduce((s, r) => s + r[key], 0);
let rows, metrics;

function answer(question) {
  const q = question.toLowerCase().trim().replace(/\s+/g, " ").replace(/\?$/, "")
    .replace(/^(what is|show me|show) /, "").replace("p&l", "pnl");
  const symbol = q.match(/^net (?:profit|pnl) for ([a-z]{1,8})$/)?.[1].toUpperCase();
  if (symbol) {
    const subset = rows.filter(r => r.symbol === symbol);
    return subset.length ? "Net profit for " + symbol + " · " + usd(sum(subset,"net"))
      : "No matching trades in this view. Try All or check the symbol.";
  }
  const patterns = [
    /^(my )?net (profit|pnl)$|^total profit$/,
    /^(my )?win rate$|^percentage of winning trades$/,
    /^(total )?fees$|^how much did i pay in fees$/,
    /^trade count$|^how many trades( did i close)?$/,
    /^how many wins$|^winning trades$|^how many trades won$/,
    /^how many losses$|^losing trades$|^how many trades lost$/
  ];
  const hit = metrics[patterns.findIndex(pattern => pattern.test(q))];
  return hit ? hit.join(" · ") : "Try a question about net profit, fees, trade count, wins, losses or win rate.";
}

function draw() {
  const index = Number($("#cursor").value);
  let running = 0;
  const totals = rows.map(r => running += r.net);
  const lo = Math.floor(Math.min(0, ...totals) / 20) * 20;
  const hi = Math.ceil(Math.max(0, ...totals) / 20) * 20;
  const x = i => 55 + i * 490 / (rows.length - 1);
  const y = t => 192 - (t - lo) * 172 / (hi - lo || 1);
  const points = totals.map((t,i) => x(i) + "," + y(t)).join(" ");
  const grid = [lo, (lo+hi)/2, hi].map(t =>
    `<path d="M55 ${y(t)}H545" stroke="#d4ded6"/><text x="47" y="${y(t)+5}" text-anchor="end">${usd(t)}</text>`).join("");
  $("svg").innerHTML = grid +
    `<polygon points="55,${y(0)} ${points} 545,${y(0)}" fill="#ecf6ef"/>
    <path d="M${x(index)} 15V195" stroke="#53766a" stroke-dasharray="4 4"/>
    <polyline points="${points}" stroke="#12705a" stroke-width="3" fill="none"/>` +
    totals.map((t,i) => `<circle cx="${x(i)}" cy="${y(t)}" r="${i===index?7:4}" fill="#12705a" stroke="white" stroke-width="2"/>`).join("");
  const trade = rows[index];
  $("#detail").textContent = trade.date + " · " + trade.symbol + " " + usd(trade.net) + " · Running total " + usd(totals[index]);
  $("#cursor").setAttribute("aria-valuetext", $("#detail").textContent);
}

function render(symbol) {
  rows = trades.filter(r => symbol === "All" || r.symbol === symbol);
  const wins = rows.filter(r => r.net > 0).length;
  const net = sum(rows, "net");
  metrics = [
    ["Net profit", usd(net)], ["Win rate", +(100*wins/rows.length).toFixed(2) + "%"],
    ["Total fees", usd(sum(rows,"fee"))], ["Trades", rows.length],
    ["Wins", wins], ["Losses", rows.filter(r => r.net < 0).length]
  ];
  $("#stats").innerHTML = metrics.slice(0,4).map(([k,v],i) =>
    `<div>${k}<strong class="${i===0?tone(net):""}">${v}</strong></div>`).join("");
  $("tbody").innerHTML = [...rows].reverse().map(r =>
    `<tr><td>${r.date}</td><td>${r.symbol}</td><td class="${tone(r.net)}">${usd(r.net)}</td>
     <td>${r.side}</td><td>${r.qty}</td><td>${usd(r.entry)}</td><td>${usd(r.exit)}</td>
     <td>${usd(r.fee)}</td><td>${r.id}</td></tr>`).join("");
  $("#first").textContent = rows[0].date;
  $("#last").textContent = rows.at(-1).date;
  $("#cursor").max = rows.length-1;
  $("#cursor").value = rows.length-1;
  $("#examples button:last-child").textContent = "Net profit for " + rows[0].symbol + "?";
  $("#answer").textContent = $("#question").value ? answer($("#question").value)
    : wins + " wins · " + metrics[5][1] + " losses · " + (rows.length-wins-metrics[5][1]) + " flat";
  draw();
}

$("#cursor").oninput = draw;
function explore(event) {
  const bounds = $("svg").getBoundingClientRect();
  const frac = ((event.clientX - bounds.left) / bounds.width * 560 - 55) / 490;
  $("#cursor").value = Math.round(Math.min(1,Math.max(0,frac)) * (rows.length-1));
  draw();
}
$("svg").onpointermove = explore;
$("svg").onpointerdown = explore;
$("form").onsubmit = event => {
  event.preventDefault();
  $("#answer").textContent = answer($("#question").value);
};
$("#examples").onclick = event => {
  if (event.target.tagName === "BUTTON") {
    $("#question").value = event.target.textContent;
    $("#answer").textContent = answer($("#question").value);
  }
};
$("#filters").onclick = event => {
  if (event.target.tagName !== "BUTTON") return;
  for (const button of $("#filters").children) button.setAttribute("aria-pressed", button === event.target);
  render(event.target.textContent);
};
render("All");
