---
title: Governance and AI/ML monitoring as a continuous activity
module: governance
owner: playbook-editor
last_reviewed: 2026-11-30
review_every_days: 90
---

# Governance and AI/ML monitoring as a continuous activity

Governance is not a sign-off you get once before launch. An AI system keeps making decisions after go-live, the data it sees keeps changing, and the incentives around it shift. Governance therefore runs as a loop for the whole life of the system: **define, approve, monitor, review, act**, and back to define.

## Where governance shows up across the lifecycle

| Stage | Governance activity |
|---|---|
| Strategy (Module 1) | Agree risk appetite, guardrails and off-limits uses |
| Opportunities and business case (Modules 2–3) | Score risk alongside value; include monitoring cost in the case |
| Readiness (Module 4) | Vendor due diligence, data ownership and privacy checks |
| Govern (Module 5) | AI use policy, AI register entry, risk classification, oversight design |
| Pilot (Module 6) | Success and stop criteria, evaluation for errors and made-up answers, go/no-go gate |
| Deploy (Module 7) | Monitoring, owners, fallback plan, incident process |
| Scale (Module 9) | Benefits review, periodic re-approval, retiring use cases that no longer deliver |

## Counter-metrics: never read a headline KPI on its own

When AI starts to drive a KPI, the KPI's meaning can shift. Teams begin optimising for the model's target rather than the outcome the KPI was meant to represent. To guard against this, report every AI-driven headline KPI alongside counter-metrics that would reveal hidden harm. For example, a churn rate could be paired with satisfaction by tenure band, the price gap between new and long-standing customers, and outcomes for customers flagged as vulnerable.

## The minimum viable governance set

| Element | What to commit to |
|---|---|
| Guardrails (non-negotiable) | No group is systematically disadvantaged; vulnerable people always get a fair outcome whatever the model says; people are told when profiling shapes decisions about them |
| Human review and override | Staff can override using set reason codes; sensitive cases go to a senior reviewer; overrides never count against staff targets; people can challenge a decision |
| Monitoring and cadence | Monthly: outcomes by group (for example age band, tenure, vulnerability, region), plus override and complaint trends. Quarterly: model drift and counter-metric review with the full review group |
| Escalation triggers | A gap between groups beyond agreed tolerance for two months; a sharp rise in overrides or complaints; counter-metrics falling while the headline KPI improves |
| Response | Risk committee review, with the power to pause the model and revert to a rule-based or manual process |
| Documentation | KPI definition and purpose, data sources, model version and business-rule version logged together, known limitations, override log, and a change log of every redefinition |

## Monitoring AI/ML in production

Monitoring covers four things:

1. **Quality:** accuracy against a fixed test set, error types, made-up answers, and override rates
2. **Fairness:** outcomes compared across groups, against agreed tolerances
3. **Drift:** over 6–12 months, prices, products and customer behaviour change, so the model's picture of the world goes stale. Re-run the fixed test set on a schedule and after every model, prompt or data change, and compare with the last result
4. **Cost and usage:** cost per task and adoption, against the business case

For generative AI and question-answering systems, keep a fixed set of test questions with the sources a good answer should use, and track whether answers cite their sources and admit gaps rather than inventing content.

## Version everything together

Log the model version, prompt or rule version, and data or knowledge-base version together with every decision or answer. Without this you cannot explain why the system did what it did, or tell whether a change made things better or worse.

## The review group

Chair the review group with a named business owner who is accountable for what the KPI means, not only for the number. Include customer experience, data science, compliance/legal/risk, HR and front-line leaders, front-line staff, and the teams that see complaints and vulnerable-customer cases, because they bring the cases the model never sees.

## Re-approval and retirement

Each AI register entry has a next review date. At review, confirm the use case still delivers its benefits, its risks are within appetite, and its documentation is current. If not, fix it, or retire it.
