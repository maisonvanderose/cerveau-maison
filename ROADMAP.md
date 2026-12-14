# Roadmap: Maison Vanderose products

*Agreed 13 December 2026. One MVP per week; the full product is a season.*

## The next weeks: one MVP per week

| Week | Goal |
|---|---|
| **14–18 Dec** | **Le Cerveau de la Maison: MVP demo** → Koïno (Fri 18, then Dune 3 in IMAX) |
| **21–31 Dec** | **AFNAP: MVP**. Index my photos, search by text or image, find every edit of one photo |
| **21–31 Dec** | **Paper: *Recognition Before Verification*.** Check sources, refine the flow → PhilArchive preprint by January |
| **Early Jan** | **The Portal: MVP**. The scheduler engine (3 balanced tasks, dependencies, blocked states), no fancy UI |
| **Ongoing** | **Creator Concierge**, phase by phase (below) |

Alongside: **30 applications a week minimum.** That's the real constraint on my time.

## Creator Concierge: ≈ 4 months to a sellable Creator edition

*(at about half-time; roughly doubles once I have a job)*

### Stage 1: a complete Cerveau (≈ 5–7 weeks)

| Phase | Content | Estimate |
|---|---|---|
| 1. MVP | Database, 3 tools, tool calling, interface, « Sur mesure » button | 1 week |
| 2. Ingestion | PDF / email / note → extraction → validation → records | 1–2 weeks |
| 3. Multi-LLM | Gemini / GPT / Claude by config, eval set of 20–30 questions | 1 week |
| 4. Privacy & access | Pseudonymisation, roles, deletion on request, logs without personal data | 1–2 weeks |
| 5. Deployment | Online, README, architecture diagram | 1 week |

### Stage 2: a product I can sell, Creator edition (≈ 2.5–3 months)

| Phase | Content | Estimate |
|---|---|---|
| Accounts & multi-tenant | Sign-up / login, each customer's data isolated | 2 weeks |
| Billing | Subscriptions (Stripe), trial, cancellation | 1 week |
| Creator features | Brand identity, content planning, pitches, reminders | 3–4 weeks |
| Onboarding & polish | First-run experience, empty states, errors, mobile | 2 weeks |
| Legal & RGPD | Terms, privacy policy, EU hosting, processing agreement | 1 week |
| Launch | Landing page, waitlist, first users, fixes | 2 weeks |

**Then:** Agency edition (roles, teams, multi-talent, B2B sales): + 1–2 months.

**Faster with:** Claude Code + Atlas, ready-made building blocks (Stripe, auth).
**Every week leaves something I can show.**
