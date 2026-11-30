---
title: "Worked example: governing an AI-driven churn KPI"
module: governance
owner: playbook-editor
last_reviewed: 2026-11-30
review_every_days: 365
---

# Worked example: governing an AI-driven churn KPI

This anonymised example applies the governance guidance to a subscription business (TV, broadband and mobile) that uses an AI model to decide retention offers.

## The KPI and its purpose

Monthly customer churn rate is the share of customers who leave each month. It is meant to show whether customers find the service worth staying with. An AI churn-propensity and value model now predicts who will leave and decides which retention offers, call routing and outbound campaigns each customer receives. Its results feed the churn figure reported to executives and investors. Most affected: long-tenure and vulnerable customers, retention agents whose targets depend on it, and the commercial teams that set offer budgets.

## How AI changes the KPI's meaning and incentives

**Meaning shift.** Churn claims to measure loyalty and satisfaction. Once AI decides who gets retention spend, it measures something narrower: how well the business predicts and intervenes on customers likely to leave. A low churn rate can then mean customers were bought back with discounts, or that loyal customers did not notice they were paying more.

**Incentive shift.** Teams optimise for the model's targets rather than the customer. Agents save high-value callers at almost any cost and give less to low-scoring ones. Commercial teams may defer churn by pushing customers onto longer contracts, which improves this quarter's figure without making anyone happier.

## What becomes invisible

The model sees billing, usage and contact data. It does not see fairness between loyal and new customers, trust, how well vulnerable customers are treated, or the long-term value of customers who stay without being bribed.

Likely unintended consequences:

1. **Loyalty penalty grows.** Quiet, long-tenure customers score as low risk and never get better prices, creating regulatory exposure under consumer-fairness rules.
2. **Vulnerable customers are misclassified.** Older or disabled customers may score as "won't leave" and be treated worst.
3. **Discounting is rewarded, not value.** Retention spend rises while satisfaction and margin fall, yet the KPI looks healthy.
4. **Agent well-being suffers.** Staff feel pushed into outcomes they know are unfair, and override less over time.
5. **Silent drift.** Over 6–12 months, price changes and new bundles shift customer behaviour. The model's view of "at risk" goes stale, and nobody notices until complaints or a regulator does.

## Validation and review group

Chaired by a named business owner (for example a Director of Customer Retention), accountable for what the KPI means, not only for the number.

| Who | Why they are needed |
|---|---|
| Customer experience and insight | Define what a "good" retention outcome means for customers |
| Data science | Explain how the score is built, its assumptions and drift |
| Compliance, legal and risk | Map the KPI to sector regulation, consumer-duty and data protection rules |
| HR and contact-centre leaders | Check how the KPI shapes agent targets and pay |
| Frontline retention agents | Report gaming, unfair outcomes and override pressure |
| Vulnerable customer and complaints teams | Bring the cases the model never sees |

## Minimum viable governance for this KPI

Churn is reported alongside three counter-metrics so it is never read on its own: **satisfaction (NPS) by tenure band**, **price gap between new and long-standing customers**, and **outcomes for customers flagged as vulnerable**.

- **Guardrails:** no customer group is systematically disadvantaged by age, disability or tenure; vulnerable customers always get a fair offer whatever their score; customers are told when profiling shapes their offers.
- **Human review and override:** agents can override any offer with set reason codes; vulnerable or complaint cases go to a senior agent; overrides never count against agent targets; customers can challenge an offer through complaints and the ombudsman.
- **Monitoring cadence:** monthly offer rates and discounts by tenure, age band, vulnerability flag and region, plus override and complaint trends; quarterly model drift and counter-metric review with the full group.
- **Escalation triggers:** a gap between groups beyond tolerance for two months, a sharp rise in overrides or complaints, or counter-metrics falling while churn improves. Response: risk committee review, with power to pause the model and revert to rule-based offers.
- **Documentation:** KPI definition and purpose, data sources, model version and offer-rule version logged together, known limitations, override log, and a change log of every redefinition.

## Reflection

The success state is being able to explain every retention decision: who got what offer, from which model version, and why; agents trusted to override; loyal customers measured, not ignored. The biggest risk is a falling churn rate that looks like success while trust quietly erodes. The customers most harmed are often the ones who never call to complain. If the only signal is the number the AI optimises, the problem stays hidden until a regulator or a headline exposes it.
