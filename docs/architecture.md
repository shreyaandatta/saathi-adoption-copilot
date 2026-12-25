# Architecture

The language model is never the source of a figure, a product decision or a booking.

## One message

```
browser ── signed state + message ──▶ security.py   size, origin, headers
                                      limits.py     request limit per visitor
                                      session.py    signature and age of the state
                                          │
                                      nlu.py        understood for certain? ──yes──┐
                                          │ no                                     │
                                      limits.py     reserve a call, or basic mode  │
                                      llm.py        Gemini: intent + fields        │
                                          ▼                                        ▼
                                      agent.py ──▶ rules.py    eligible? on what terms?
                                               ──▶ journey.py  figures, staged action
                                               ──▶ texts.py    wording in three languages
browser ◀── reply, offer, steps, new signed state
```

A yes turns the open offer into a staged action. `/api/confirm` checks the OTP, runs the rules again and books.

## Why it is built this way

- **Parser first.** Suggestion buttons and everyday phrases have one meaning, so they need no model. The parser says
  when it is unsure, and only then is a call spent.
- **Fixed wording for the journey.** Sentences with figures, consent or refusals come from `texts.py`. They can be
  reviewed, and they are the same with or without a key.
- **One structured call.** Gemini fills a JSON schema. The output is checked field by field, and anything odd becomes
  "unclear".
- **Signed state in the browser.** Serverless instances share no memory. The HMAC signature lets the server trust
  what comes back without storing conversations.
- **Counters in Postgres.** Shared by all instances. Each limit is a row per time window, updated only while below its
  cap, all in one transaction that rolls back if any cap is full.

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/customers` | | Demo customers, and whether Gemini is on |
| POST | `/api/session` | `customer_id`, `lang?` | Opening message and state |
| POST | `/api/chat` | `state`, `message`, `history?`, `lang` | Reply, and an `offer` or `proposal` |
| POST | `/api/confirm` | `state`, `otp`, `lang` | `ok`, and a `reference` |

Every reply has `steps`, which fill the "Behind the reply" panel. `409` means the state expired, `429` too many requests.
