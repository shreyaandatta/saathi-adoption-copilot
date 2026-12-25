# Saathi

A banking helper that explains savings products in your language, sets them up with you, and stops for your
consent before any money moves.

**Live demo: [saathi-adoption-copilot.vercel.app](https://saathi-adoption-copilot.vercel.app/)**

![Saathi showing a Fixed Deposit offer, with the steps behind the reply on the right](docs/screenshot.jpg)

Built for the Global Fintech Fest 2026 SBI Hackathon (Pillar 02, Digital Adoption). All customers and money are made up.

## The problem

Banks open accounts at massive scale, but many customers only check a balance or send money on UPI. The
journeys to a deposit, a SIP or insurance are long, in English and full of jargon.

## What it does

- **Speaks first.** The rules engine looks at the account and opens with something useful, such as idle savings.
- **Explains and adjusts.** "Make it ₹20,000 for 3 years" redraws the offer. It works in English, Hinglish and Hindi.
- **Finishes the job.** A yes stages the action. Only the OTP runs it, and three wrong tries cancel it.
- **Shows its work.** A panel lists what each layer decided behind every reply.

Try it: pick Ramesh, ask "Mere paise ka kya karun?", say yes, and confirm with the demo OTP 1234.

## The main idea: the AI is not trusted

Gemini 3.5 Flash-Lite understands free-form messages and answers general questions. Everything that matters is
ordinary code:

| Layer | Decides | File |
|---|---|---|
| Built-in parser | Common messages, for free | [`nlu.py`](backend/nlu.py) |
| Gemini | What an unusual message means; general explanations | [`llm.py`](backend/llm.py) |
| Bank's rules | Who may have what, and on which terms | [`rules.py`](backend/rules.py) |
| Calculator | Every figure on an offer | [`journey.py`](backend/journey.py) |
| Consent gate | Whether anything runs | [`agent.py`](backend/agent.py) |

- Gemini has no tools. It returns an intent, a product code, an amount and a time, and the rules check them.
- Its free-text answers are dropped if they contain a figure that was not in the facts it was given, or a link.
- It cannot turn a refusal into a yes, and even a yes only opens the OTP step.
- Conversation state lives in the browser but is signed, so it cannot stage an action or change an amount.

More in [docs/architecture.md](docs/architecture.md).

## Protecting the API key

A public demo spends its owner's quota, so each of these is checked before a request goes to Google:

| Limit | Default |
|---|---|
| Per visitor | 1 call per 2 seconds, 5 a minute, 20 a day |
| Per network (IPv4 /24, IPv6 /48) | 60 a day |
| Whole site | 12 a minute, 60 an hour, 250 a day, 3,000 per 30 days |
| Size | 300-character messages, 6 past messages, 400 output tokens, no retries |

- All counters change in one Postgres transaction, so parallel requests cannot slip past a cap. A test races 120
  requests against a real database to prove it.
- It fails closed: with no database, or a broken one, no Gemini calls are made in production.
- Past a limit the chat keeps working in basic mode, using the built-in parser.
- Common messages and every suggestion button never reach Gemini.
- IP addresses are stored only as keyed hashes. There is also a general request limit, a 32 KB body limit, a strict
  Content-Security-Policy, and a refusal of cross-site requests.

The demo runs on Gemini's free tier, which allows 15 calls a minute and cannot run up a bill. On a paid key, the
monthly cap keeps the worst case at roughly $7 at list prices.

**Known limits.** On the free tier, Google may use messages to improve its products, so the page asks visitors not to
type personal details. Someone with many networks can still use up the day's calls, which leaves visitors with basic mode.
The figure check catches digits and common number words, not every possible wrong statement. An older signed state
can be replayed, which is harmless with mock money, but a real bank would keep state on the server.

## Run it

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && cp .env.example .env
```

```bash
.venv/bin/python -m uvicorn backend.app:app --reload --env-file .env
```

Open http://localhost:8000. It works without a key; put `GEMINI_API_KEY` in `.env` for free-form questions.

```bash
.venv/bin/python -m pytest -q
```

The tests never call Gemini. Set `TEST_DATABASE_URL` to include the Postgres one.

## Deploy on Vercel

1. Import the repository and connect a Neon Postgres database in the Storage tab. It sets `DATABASE_URL`.
2. Add `GEMINI_API_KEY` and a long random `SESSION_SECRET` as sensitive environment variables.
3. Set a monthly spend cap for the key's project in Google AI Studio, as a second safety net.
4. Optional: add a firewall rule that limits `/api/` by IP, to stop floods before they reach the app.

Every limit can be changed with a variable; see [.env.example](.env.example).

## Next steps for a real bank

Voice in and out, the bank's own rules and KYC systems in place of the mock ones, real one-time codes or
biometrics, and adoption metrics. The original [idea deck](docs/Saathi_Idea_Deck.pptx) covers the wider plan. It
names Claude as the model; the project has since moved to Gemini.

## License

MIT, see [LICENSE](LICENSE). The Anek font is under the [SIL Open Font License](frontend/static/fonts/LICENSE.txt).
Figures are illustrations, not financial advice.
