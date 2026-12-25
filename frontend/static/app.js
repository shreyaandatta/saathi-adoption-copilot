// The page only draws what the server decides. It keeps the signed state and hands it back.

const T = {
  en: {
    tagline: "Explains it simply, sets it up with you, and stops for your OK before any money moves.",
    who: "Try it as", language: "Language", savings: "Savings", send: "Send", close: "Close",
    fine: "A demo with made-up customers. No real money. Please don't type personal details.", source: "Source code",
    trail: "Behind the reply", trailHelp: "Who decided what. Figures come from the rules and the calculator, never from the AI.",
    download: "Download as JSON", placeholder: "Ask about your money",
    start: ["What can I do with my savings?", "Tell me about SIP", "Term insurance", "My balance"],
    yes: "Yes, set it up", no: "No thanks", cancel: "Cancel", confirm: "Confirm", years: "years",
    otp: "Enter the OTP to go ahead. Demo OTP: ", hold: "Waiting for your OK", ref: "Reference",
    FD: ["You put in", "Could become", "Your money", "Interest"],
    SIP: ["Every month", "Could become", "Your money", "Possible growth"],
    TERM: ["Every month", "Family's cover"],
    now: "Now", year: "Year",
    offline: "I couldn't connect. Please check your internet and try again.",
    busy: "That's a lot of messages. Please wait a minute and try again.",
    expired: "This conversation got too old, so I've started a fresh one.",
    by: { parser: "Built-in parser", gemini: "Gemini", rules: "Bank's rules", calculator: "Calculator", consent: "Consent gate", bank: "Booking" },
  },
  hinglish: {
    tagline: "Aasaan bhasha mein samjhata hai, saath mein set up karta hai, aur paisa hilne se pehle aapki haan ka intezaar karta hai.",
    who: "Kaun hain aap?", language: "Bhasha", savings: "Bachat", send: "Bhejo", close: "Band karein",
    fine: "Yeh demo hai. Customer nakli hain, koi asli paisa nahi. Apni niji jaankari na likhein.", source: "Source code",
    trail: "Jawab ke peeche", trailHelp: "Kisne kya tay kiya. Rakam niyam aur calculator se aati hai, AI se kabhi nahi.",
    download: "JSON download karein", placeholder: "Apne paise ke baare mein poochhiye",
    start: ["Mere paise ka kya karun?", "SIP ke baare mein batao", "Term insurance", "Mera balance"],
    yes: "Haan, kar do", no: "Nahi", cancel: "Cancel", confirm: "Confirm", years: "saal",
    otp: "Aage badhne ke liye OTP daaliye. Demo OTP: ", hold: "Aapki haan ka intezaar hai", ref: "Reference",
    FD: ["Aap daalenge", "Ho sakta hai", "Aapka paisa", "Byaaj"],
    SIP: ["Har mahine", "Ho sakta hai", "Aapka paisa", "Sambhav badhat"],
    TERM: ["Har mahine", "Parivaar ka cover"],
    now: "Abhi", year: "Saal",
    offline: "Connect nahi ho paya. Internet dekh kar phir se koshish kijiye.",
    busy: "Bahut saare message aa gaye. Ek minute ruk kar phir se bhejiye.",
    expired: "Yeh baatcheet purani ho gayi thi, isliye nayi shuru ki hai.",
    by: { parser: "Built-in parser", gemini: "Gemini", rules: "Bank ke niyam", calculator: "Calculator", consent: "Consent gate", bank: "Booking" },
  },
  hi: {
    tagline: "आसान भाषा में समझाता है, साथ में शुरू करवाता है, और पैसा हिलने से पहले आपकी हाँ का इंतज़ार करता है।",
    who: "आप कौन हैं?", language: "भाषा", savings: "बचत", send: "भेजें", close: "बंद करें",
    fine: "यह डेमो है। ग्राहक काल्पनिक हैं, कोई असली पैसा नहीं। अपनी निजी जानकारी न लिखें।", source: "सोर्स कोड",
    trail: "जवाब के पीछे", trailHelp: "किसने क्या तय किया। रकम नियम और कैलकुलेटर से आती है, एआई से कभी नहीं।",
    download: "JSON डाउनलोड करें", placeholder: "अपने पैसे के बारे में पूछिए",
    start: ["मेरे पैसे का क्या करूँ?", "एसआईपी के बारे में बताओ", "टर्म इंश्योरेंस", "मेरा बैलेंस"],
    yes: "हाँ, कर दो", no: "नहीं", cancel: "कैंसल", confirm: "कन्फर्म", years: "साल",
    otp: "आगे बढ़ने के लिए ओटीपी डालिए। डेमो ओटीपी: ", hold: "आपकी हाँ का इंतज़ार है", ref: "रेफ़रेंस",
    FD: ["आप डालेंगे", "हो सकता है", "आपका पैसा", "ब्याज"],
    SIP: ["हर महीने", "हो सकता है", "आपका पैसा", "संभावित बढ़त"],
    TERM: ["हर महीने", "परिवार का कवर"],
    now: "अभी", year: "साल",
    offline: "कनेक्ट नहीं हो पाया। इंटरनेट देखकर फिर से कोशिश कीजिए।",
    busy: "बहुत सारे मैसेज आ गए। एक मिनट रुककर फिर से भेजिए।",
    expired: "यह बातचीत पुरानी हो गई थी, इसलिए नई शुरू की है।",
    by: { parser: "बिल्ट-इन पार्सर", gemini: "Gemini", rules: "बैंक के नियम", calculator: "कैलकुलेटर", consent: "सहमति", bank: "बुकिंग" },
  },
};

const $ = (id) => document.getElementById(id);
const rupees = (n) => "₹" + Math.round(n).toLocaleString("en-IN");
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const touch = matchMedia("(pointer: coarse)");

let people = [];
let customer, lang = "en", t = T.en;
let state = "", history = [], trail = [], busy = false, balance = 0, round = 0;

// Always text, never HTML: replies can hold words from the visitor or the model.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in node ? (node[k] = v) : node.setAttribute(k, v);
  node.append(...children);
  return node;
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...children);
  return node;
}

function add(node) {
  $("log").append(node);
  $("scroll").scrollTo({ top: $("scroll").scrollHeight, behavior: calm.matches ? "auto" : "smooth" });
  return node;
}

class ApiError extends Error { constructor(status) { super(); this.status = status; } }
async function api(path, body) {
  const options = body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, { ...options, signal: AbortSignal.timeout(25000) });
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}

// --- Cards ---

function chart(offer) {
  const [, , mine, extra] = t[offer.product_code];
  const data = offer.product_code === "SIP" ? offer.series.slice(1) : offer.series;
  const W = innerWidth > 760 ? 520 : 300, H = 150, base = 122, top = 24, slot = W / data.length;
  const width = Math.min(24, slot * 0.62), most = Math.max(...data.map((d) => d.value));
  const y = (v) => ((base - top) * v) / most;
  const box = el("div", { className: "chart" });
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": offer.illustration });
  root.append(svg("line", { class: "axis", x1: 0, x2: W, y1: base + 0.5, y2: base + 0.5 }));
  const every = Math.ceil(data.length / (W / 65));
  data.forEach((d, i) => {
    const x = slot * i + (slot - width) / 2, put = y(Math.min(d.invested, d.value)), grow = Math.max(0, y(d.value) - put);
    const label = d.year ? `${t.year} ${d.year}` : t.now;
    const r = Math.min(4, width / 3);
    const cap = (h, bottom) => `M${x} ${bottom}v${-(h - r)}q0 ${-r} ${r} ${-r}h${width - 2 * r}q${r} 0 ${r} ${r}v${h - r}z`;
    const col = svg("g", { class: "col" });
    if (grow > 1) {
      col.append(svg("rect", { class: "put", x, y: base - put, width, height: put }));
      const gap = grow > 4 ? 2 : 0;
      col.append(grow - gap > r ? svg("path", { class: "grow", d: cap(grow - gap, base - put - gap) })
        : svg("rect", { class: "grow", x, y: base - put - grow, width, height: grow - gap }));
    } else col.append(svg("path", { class: "put", d: cap(put, base) }));
    col.style.animationDelay = `${i * Math.min(40, 400 / data.length)}ms`;
    const g = svg("g", { tabindex: 0, role: "img", "aria-label": `${label}: ${mine} ${rupees(d.invested)}, ${extra} ${rupees(d.value - d.invested)}` },
      svg("rect", { class: "hit", x: slot * i, y: 0, width: slot, height: H }), col);
    const last = i === data.length - 1;
    if (last || (i % every === 0 && data.length - 1 - i >= every * 0.75)) {
      const text = svg("text", { x: slot * (i + 0.5), y: H - 8, "text-anchor": "middle" });
      text.textContent = d.year || t.now;
      g.append(text);
    }
    if (last) {
      const centre = slot * (i + 0.5), end = centre > W - 46;
      const text = svg("text", { class: "end", x: end ? W : centre, y: base - y(d.value) - 8, "text-anchor": end ? "end" : "middle" });
      text.textContent = rupees(d.value);
      g.append(text);
    }
    const show = () => {
      box.querySelector(".tip")?.remove();
      const tip = el("div", { className: "tip" }, label, el("br"), `${mine}: ${rupees(d.invested)}`, el("br"), `${extra}: ${rupees(d.value - d.invested)}`);
      tip.style.left = `${Math.max(18, Math.min(82, ((i + 0.5) / data.length) * 100))}%`;
      box.append(tip);
    };
    const hide = () => box.querySelector(".tip")?.remove();
    g.addEventListener("pointerenter", show); g.addEventListener("pointerleave", hide);
    g.addEventListener("focus", show); g.addEventListener("blur", hide);
    root.append(g);
  });
  box.append(root, el("div", { className: "legend" }, el("span", {}, mine), el("span", { className: "g" }, `${extra} (${offer.rate})`)));
  return box;
}

function figures(offer) {
  const [first, second] = t[offer.product_code];
  const one = (label, value) => el("div", {}, el("span", {}, label), el("b", {}, rupees(value)));
  return el("div", { className: "figures" }, one(first, offer.pays), one(second, offer.result));
}

function offerCard(offer) {
  const card = el("section", { className: "card live" }, el("h3", {}, offer.summary), figures(offer));
  if (offer.series.length) card.append(chart(offer));
  card.append(el("p", { className: "note" }, offer.illustration), el("div", { className: "actions" },
    el("button", { type: "button", className: "btn", onclick: () => say(t.yes) }, t.yes),
    el("button", { type: "button", className: "btn plain", onclick: () => say(t.no) }, t.no)));
  return card;
}

function consentCard(p) {
  const input = el("input", { id: `otp-${p.id}`, inputMode: "numeric", autocomplete: "one-time-code", maxLength: 6, required: true });
  const error = el("p", { className: "bad", hidden: true });
  error.setAttribute("role", "alert");
  const pause = svg("svg", { width: 18, height: 18, viewBox: "0 0 18 18", "aria-hidden": "true" },
    svg("path", { d: "M6 3v12M12 3v12", stroke: "#b5650a", "stroke-width": 3, "stroke-linecap": "round" }));
  const label = el("label", { htmlFor: input.id }, t.otp, el("b", {}, p.otp_hint));
  const form = el("form", {}, label, input,
    el("button", { type: "submit", className: "btn" }, t.confirm),
    el("button", { type: "button", className: "btn plain", onclick: () => say(t.cancel) }, t.cancel), error);
  const card = el("section", { className: "card consent live" }, el("p", { className: "hold" }, pause, t.hold), el("h3", {}, p.summary), figures(p), form);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    turn(() => api("/api/confirm", { state, otp: input.value, lang }), {
      label: t.confirm,
      draw(r) {
        if (r.ok) {
          card.replaceWith(receipt(r));
        } else if (r.waiting === "otp") {
          error.textContent = r.reply; error.hidden = false;
          input.value = ""; input.focus();
        } else bot(r.reply);
      },
    });
  });
  if (!touch.matches) setTimeout(() => input.focus({ preventScroll: true }), 60);
  return card;
}

function receipt(r) {
  history.push({ role: "saathi", text: r.reply });
  return el("section", { className: "card receipt" },
    svg("svg", { width: 34, height: 34, viewBox: "0 0 34 34", "aria-hidden": "true" },
      svg("circle", { cx: 17, cy: 17, r: 17, fill: "#0e7469" }),
      svg("path", { d: "M10 17.5l5 5 9.5-10", fill: "none", stroke: "#fff", "stroke-width": 3, "stroke-linecap": "round", "stroke-linejoin": "round" })),
    el("h3", {}, r.reply), el("p", {}, `${t.ref}: ${r.reference}`));
}

function bot(text) {
  history.push({ role: "saathi", text });
  add(el("p", { className: "bot" }, text));
}

// --- One exchange with the server ---

function setBusy(on) {
  busy = on;
  $("send").disabled = on;
  document.querySelectorAll(".chips button, .live button").forEach((b) => (b.disabled = on));
}

function apply(r, label) {
  state = r.state;
  if (balance !== r.balance) countTo(r.balance);
  $("notice").hidden = !r.notice;
  $("notice").textContent = r.notice || "";
  const at = new Date().toISOString();
  if (label) $("steps").prepend(el("li", { className: "turn" }, `“${label}”`));
  const after = label ? $("steps").firstChild : null;
  [...r.steps].reverse().forEach((s) => {
    const item = el("li", { className: s.by === "consent" ? "consent-step" : s.by }, el("b", {}, t.by[s.by]), s.detail);
    after ? after.after(item) : $("steps").prepend(item);
  });
  trail.push({ at, message: label || null, steps: r.steps });
  chips(r);
}

async function turn(request, { label, draw }) {
  if (busy) return;
  const mine = round;
  setBusy(true);
  const typing = add(el("div", { className: "bot typing" }, el("span"), el("span"), el("span")));
  try {
    const r = await request();
    if (mine !== round) return;
    typing.remove();
    apply(r, label);
    // Anything the server no longer waits for cannot be pressed any more.
    if (r.offer || r.proposal || !r.waiting) {
      document.querySelectorAll(".card.live").forEach((c) => c.classList.replace("live", "old"));
    }
    draw(r);
  } catch (e) {
    if (mine !== round) return;
    typing.remove();
    if (e.status === 409) { await begin(); add(el("p", { className: "bot" }, t.expired)); }
    else add(el("p", { className: "bot" }, e.status === 429 ? t.busy : t.offline));
  } finally {
    typing.remove();
    if (mine === round) setBusy(false);
  }
}

function say(text) {
  if (busy || !text) return;
  const past = history.slice(-6).map((h) => ({ ...h, text: h.text.slice(0, 700) }));
  add(el("p", { className: "me" }, text));
  history.push({ role: "customer", text });
  turn(() => api("/api/chat", { state, message: text, history: past, lang }), {
    label: text,
    draw(r) {
      bot(r.reply);
      if (r.offer) add(offerCard(r.offer));
      if (r.proposal) add(consentCard(r.proposal));
    },
  });
}

function chips(r) {
  let words = t.start;
  if (r.offer) {
    const { product_code: code, amount, years } = r.offer;
    const step = code === "TERM" ? 1e6 : code === "FD" ? 5000 : 500;
    words = [rupees(amount + step), ...(amount > step ? [rupees(amount - step)] : []),
      ...(years ? [`${years + 1} ${t.years}`, `${years + 3} ${t.years}`] : [])];
  } else if (r.waiting === "otp") words = [];
  $("chips").replaceChildren(...words.map((w) => el("button", { type: "button", onclick: () => say(w) }, w)));
}

function countTo(target) {
  const from = balance, start = performance.now(), mine = round;
  balance = target;
  const paint = (n) => ($("balance").textContent = rupees(n));
  if (!from || calm.matches || document.hidden) return paint(target);
  const frame = (now) => {
    if (mine !== round) return;
    const p = Math.min(1, (now - start) / 700);
    paint(from + (target - from) * (1 - (1 - p) ** 4));
    if (p < 1) requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

// --- Setting up ---

function translate() {
  t = T[lang];
  document.documentElement.lang = lang === "hinglish" ? "hi-Latn" : lang;
  document.querySelectorAll("[data-t]").forEach((n) => (n.textContent = t[n.dataset.t]));
  $("box").placeholder = t.placeholder;
  document.querySelector(`#langs input[value=${lang}]`).checked = true;
}

async function begin() {
  const mine = ++round;
  history = []; trail = []; balance = 0; state = "";
  $("log").replaceChildren(); $("steps").replaceChildren(); $("chips").replaceChildren();
  $("notice").hidden = true;
  translate();
  setBusy(true);
  try {
    const r = await api("/api/session", { customer_id: customer.id, lang });
    if (mine !== round) return;
    apply(r); bot(r.reply); setBusy(false);
  } catch (e) {
    if (mine !== round) return;
    add(el("p", { className: "bot" }, e.status === 429 ? t.busy : t.offline));
    $("chips").replaceChildren(el("button", { type: "button", onclick: begin }, "↻"));
  }
}

function showPeople() {
  $("people").replaceChildren(...people.map((p, i) => {
    const [first, ...rest] = p.name.split(" ");
    const input = el("input", { type: "radio", name: "who", value: p.id, checked: i === 0 });
    input.addEventListener("change", () => { customer = p; lang = p.language; begin(); });
    return el("label", {}, input, el("span", { className: "person" }, el("i", { ariaHidden: "true" }, first[0]),
      el("b", {}, first, el("span", { className: "last" }, ` ${rest.join(" ")}`)), el("small", {}, p.occupation)));
  }));
}

$("form").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("box").value.trim();
  if (busy || !text) return;
  $("box").value = "";
  say(text);
});
$("langs").addEventListener("change", (event) => { lang = event.target.value; if (customer) begin(); });

const openTrail = (open) => {
  $("trail").classList.toggle("open", open);
  $(open ? "closeTrail" : "openTrail").focus();
};
$("openTrail").addEventListener("click", () => openTrail(true));
$("closeTrail").addEventListener("click", () => openTrail(false));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && $("trail").classList.contains("open")) openTrail(false); });
$("download").addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify({ customer: customer?.id, trail }, null, 2)], { type: "application/json" }));
  el("a", { href: url, download: "saathi-trail.json" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

async function load() {
  translate();
  try {
    people = (await api("/api/customers")).customers;
    [customer] = people;
    lang = customer.language;
    showPeople();
    begin();
  } catch (e) {
    add(el("p", { className: "bot" }, e.status === 429 ? t.busy : t.offline));
    $("chips").replaceChildren(el("button", { type: "button", onclick: () => { $("log").replaceChildren(); load(); } }, "↻"));
  }
}
load();
