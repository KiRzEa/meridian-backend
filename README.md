# Meridian Backend — the real data behind the Meridian Supply AI systems

A CRUD API for customers, products, orders, and payments — the transactional core that every Meridian Supply AI project (support agent, voice agent, admin console) reads from and writes to.

This exists because a support agent that "checks order status" against data nobody generated isn't demonstrating anything. Every order this system returns is real (in the sense that matters for a demo): traceable to a seed run, internally consistent, and — for anything touching money — backed by an actual Stripe test-mode `PaymentIntent`, not a made-up ID.

> **Status: in development.**

---

## 1. Why this exists, and why it's its own repo

**The scope test that justified extracting this from `governed-mcp-agent`:** at least two independent consumers need the same customer/order/product data — the support agent (checks orders, processes refunds) and, later, a voice agent and an admin console. That's the point at which a shared service earns its complexity; before that, it would have been speculative infrastructure. See the [sibling repo's data-sources discussion](https://github.com/KiRzEa/governed-mcp-agent#5-data-sources) for the reasoning that led here.

**What this is not:** a shared backend for the *other* Meridian-adjacent portfolio projects (`insurance-fnol-agent`, `fsi-doc-intelligence`). Those are different fictional companies with different domains — claims and SEC filings don't belong in a retail orders schema. If those need a similar backend later, that's a new repo with the same *pattern*, not this database.

---

## 2. Entities

```
customers
  id, name, email, phone, created_at

products
  id, name, description, price_usd, category, created_at

orders
  id, customer_id, items: [{product_id, quantity, unit_price_usd}],
  total_usd, status (pending | paid | refunded), created_at

payments
  id, order_id, stripe_payment_intent_id, amount_usd,
  status (requires_confirmation | succeeded | refunded), created_at
```

Every `orders` row with `status = paid` has a corresponding `payments` row whose `stripe_payment_intent_id` is a real, confirmed Stripe test-mode PaymentIntent — created by the seed script, not fabricated. This is the detail that makes `governed-mcp-agent`'s refund flow real: `create_refund` in Stripe MCP needs a PaymentIntent that actually exists.

---

## 3. API

```
GET    /api/v1/customers/{id}
GET    /api/v1/products
GET    /api/v1/products/{id}
GET    /api/v1/orders?customer_id={id}
GET    /api/v1/orders/{id}
GET    /api/v1/orders/{id}/payment        → { stripe_payment_intent_id, amount_usd, status }
PATCH  /api/v1/orders/{id}/status         → used by consumers to reflect a refund's outcome
```

Deliberately read-heavy from the consumer side. Orders and payments are **not** created through this API by an AI agent — they're seeded in bulk (§5). An agent's write path is narrow and explicit: it can move an order to `refunded` after Stripe MCP confirms the refund actually happened, nothing more. This mirrors the real world: a support agent doesn't invent orders, it acts on ones that already exist.

OpenAPI docs at `/docs` — this is the contract `governed-mcp-agent` (and later consumers) code against.

---

## 4. Design rules

- **No AI-facing write access beyond order status.** The blast radius of a compromised or confused agent is capped by what this API even allows it to do, independent of any gating logic living in the consuming agent. Defense in depth, not reliance on one layer.
- **Payments are never fabricated.** A `payments` row without a real, verifiable Stripe test PaymentIntent behind it would make the whole refund-gating story in `governed-mcp-agent` fake. The seed script enforces this by construction — it calls Stripe, then writes the real ID back.
- **This repo owns its schema.** Consumers depend on the API contract (`/docs`), never on reading this repo's database directly.

---

## 5. Seeding — the actual data generation

`scripts/seed.py`:

1. Generate customers and a product catalog with [Faker](https://faker.readthedocs.io/), seeded deterministically (`--seed` flag) so the corpus is reproducible, not different on every run.
2. Generate orders referencing real customers/products, realistic item counts and totals.
3. For orders meant to be refundable test cases: call the **Stripe test-mode API directly** (not through MCP — this is setup, not agent behavior) to create and confirm a PaymentIntent for the order's total, then write the returned `pi_...` ID into the `payments` collection.
4. Idempotent — re-running with the same `--seed` value produces the same logical dataset; existing Stripe test objects are reused rather than duplicated where the script can detect them.

Run:
```bash
python scripts/seed.py --seed 42 --customers 30 --products 50 --orders 80
```

**Reseed cadence.** Stripe test-mode data isn't permanent — unconfirmed PaymentIntents and test objects age out over time. A weekly GitHub Action reseed keeps the demo dataset alive; see `.github/workflows/reseed.yml`.

---

## 6. Infrastructure

| Component | Service | Tier | Region |
|---|---|---|---|
| API | Azure Container Apps, scale-to-zero | Consumption | `centralindia` |
| Database | Cosmos DB for MongoDB — **vCore free tier** | Free (32 GB) | `centralindia` |
| Payments (test data source) | Stripe, test mode | free | — |
| Traces | Application Insights | 5 GB free | `centralindia` |

Same region as `governed-mcp-agent` and the same Cosmos vCore rule applies (RU-based Mongo API is avoided here too, for consistency and because this repo's data may eventually be read by something using the same checkpointer pattern).

**Cost control:** no LLM calls in this repo at all — it's pure CRUD, so the only real cost is Container Apps compute (near-zero at demo traffic) and Cosmos (free tier). Target: **under $1/month.**

---

## 7. Who consumes this

| Consumer | Uses |
|---|---|
| [`governed-mcp-agent`](https://github.com/KiRzEa/governed-mcp-agent) | Reads orders/products for support queries; reads `orders/{id}/payment` before calling Stripe MCP's `create_refund`; patches order status after a confirmed refund |
| Future voice agent | Same read surface, spoken interface |
| Future `meridian-frontend` | Full read surface + the CRUD admin views this API already exposes |

Consumers configure `MERIDIAN_BACKEND_URL` and treat this as any external API — no shared database access, no shared code beyond the OpenAPI contract.

---

## 8. Stack

Python · FastAPI · Pydantic · Cosmos vCore (Mongo API via `pymongo`) · Faker · Stripe SDK (test mode, setup-time only) · Azure Container Apps · Application Insights

Built on [AgentBase](https://github.com/KiRzEa/AgentBase)'s generic infrastructure layer (config, logging, Mongo client, repository base class) — no LLM/agent code reused here, since this repo has none.

---

## 9. Honest limitations

- Synthetic data throughout. No real customer, no real transaction, ever.
- Single region — not designed for the latency or availability guarantees a real commerce backend would need.
- No auth on the API in the current scope (internal-service assumption between trusted repos in the same portfolio). A real deployment would need service-to-service auth; noted here rather than silently absent.
- Stripe test-mode data has a shelf life (see §5) — this is a demo dataset, not a permanent one.

## 10. Roadmap

- [ ] Data models (Pydantic) for all four entities
- [ ] Mongo repositories (CRUD)
- [ ] API routers + OpenAPI docs
- [ ] `scripts/seed.py` — Faker fixtures + real Stripe test PaymentIntent creation
- [ ] Weekly reseed GitHub Action
- [ ] Deploy to Azure Container Apps
- [ ] `governed-mcp-agent` switched from local fixtures to this API
