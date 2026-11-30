# AI Playbook RAG

Ask an AI transformation playbook a question and get a grounded, cited answer.

This is a small retrieval-augmented generation (RAG) app built on the Claude API. Its knowledge base is an **AI Transformation Playbook**: a practical method that takes a business leader from "where could AI help us?" to a governed, scaled AI use case. It covers strategy, finding and prioritising use cases, readiness, governance, pilots, deployment, adoption and scaling. Governance and AI/ML monitoring are treated as **continuous activities**, not a one-off sign-off.

The app is built to follow the same governance the playbook recommends. It only answers from the playbook, cites the passages it used, declines questions it has no evidence for, logs every answer with the model, prompt and knowledge-base versions that produced it, and re-checks itself on a schedule.

```text
$ python ask.py "How do we stop an AI pilot drifting and never going live?"

<answer in plain English, with [1][2] markers after each grounded statement>

Sources:
  [1] Module 6: Design and run the pilot > Success criteria and stop criteria
  [2] Playbook overview and the AI lifecycle > Why most AI pilots stall
```

## Quick start

Requires Python 3.10+ and an [Anthropic API key](https://platform.claude.com/).

```bash
git clone https://github.com/eco1308/ai-playbook-rag.git
cd ai-playbook-rag
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

export ANTHROPIC_API_KEY=sk-ant-...
python ask.py "What goes in an AI register?"
python ask.py "Who should sit on the AI review group for a churn model?"
python ask.py "What's a good banana bread recipe?"   # declined: not in the playbook
```

You can see what retrieval finds without an API key:

```bash
python ask.py --retrieve-only "What is model drift and how do we catch it?"
```

## Prompt improver

The repo also includes a **prompt improver**. Someone pastes a rough prompt, and gets it back rewritten with the playbook's prompt framework, with up to three questions about anything missing, ready to use in ChatGPT, Claude or Copilot. What sets it apart from generic prompt improvers is that it applies **your framework**, and when the draft is on a playbook topic (an AI policy, a pilot, a rollout) it folds in the relevant playbook checks.

```bash
python improve.py "write something for the board about using AI in customer service"
python improve.py --guidance-only "draft a risk register for our chatbot pilot"   # no API key needed
python improve.py --framework                                                      # show the framework
```

It runs as one web service (a page plus an API) with three kinds of access:

| Access | Who it's for | What they get | Default limit |
|---|---|---|---|
| **Free** (no key) | Lead magnet: anyone visiting the page | Prompt improver | 5 a day per visitor, and 200 a day across everyone, so cost is capped |
| **Workshop key** | Takeaway after a workshop, usually set to expire | Prompt improver | 50 a day per key |
| **Client key** | Comes with a client's playbook API access | Prompt improver **and** cited playbook Q&A (`/api/ask`) | 300 a day per key |

```bash
pip install -r requirements-dev.txt
python scripts/make_key.py add "Workshop 12 Jan" --tier workshop --days 30   # prints the key once
python scripts/make_key.py add "Acme Ltd" --tier client
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn playbook_rag.server:app --reload      # then open http://127.0.0.1:8000
```

**Your framework is a Markdown file.** `framework/prompt-framework.md` holds a placeholder (role, context, task, format, constraints). Replace it with your own: one `## ` heading per element, a sentence describing it, and an `Ask if missing:` line. No code changes are needed. It carries an owner and review date like the playbook files, and the review check flags it while it is still the placeholder.

**Built to the same governance as the rest of the repo:**
- **Drafts are never stored.** People paste raw drafts that often hold confidential details, so `logs/improve.jsonl` records only counts, versions, the tier and key name, and which playbook passages were used. That is enough to bill per client and to monitor quality.
- **The draft is treated as data, not instructions,** so "ignore your instructions" inside a draft isn't followed. People's names, emails and phone numbers are swapped for placeholders.
- **Keys are stored only as hashes** in a git-ignored `keys.json`, and can expire or be switched off (`make_key.py off "Acme Ltd"`).
- **Cost is capped:** per-key and per-visitor daily limits, a global daily cap on free use, a draft size limit, and a cheaper model by default (`claude-sonnet-5-5`). A failed call gives the use back. Limits are kept in memory and reset when the service restarts, so keep a monthly spend limit on your Anthropic account as the final safety net.
- **Evaluated like the Q&A:** `evals/improve_drafts.jsonl` holds 12 drafts, including off-topic ones, one with personal details and one that tries to hijack the instructions. `python evals/eval_improve.py --offline` checks which playbook guidance each draft gets (on every push). `python evals/eval_improve.py` checks the rewritten prompts (weekly, with a key).

**Deploying.** `render.yaml` defines one always-on service in Render's Frankfurt region. In Render choose **New > Blueprint**, pick this repo, add `ANTHROPIC_API_KEY`, and upload your `keys.json` under **Environment > Secret Files**. Set `PLAYBOOK_CTA_URL` to your workshop booking page to show a call to action under each result. Re-upload `keys.json` whenever you add or switch off a key.

## How it works

```mermaid
flowchart LR
    Q[Question] --> R[BM25 retrieval<br/>top 6 playbook sections]
    KB[(playbook/*.md<br/>owner + review date<br/>per file)] --> R
    R --> G{Evidence gate<br/>score + term coverage}
    G -- not enough evidence --> D[Decline politely<br/>model not called]
    G -- enough evidence --> C[Claude API<br/>each section sent as a<br/>cited document block]
    C --> A[Answer with citations]
    A --> L[(Audit log<br/>model + prompt + corpus<br/>versions, sources, tokens)]
    D --> L
```

1. **Knowledge base.** `playbook/` holds one Markdown file per module. Each file has front matter with an owner, a last-reviewed date and a review interval, in the same way an entry in an AI register does.
2. **Chunking.** Each `##` section becomes one passage with a stable id such as `05-governance#the-ai-register`.
3. **Retrieval.** A small, dependency-free BM25 keyword ranker (`playbook_rag/retrieve.py`) finds the six most relevant passages. BM25 is transparent and needs no second provider for embeddings. At this corpus size it scores 31/31 on the golden questions. Swapping in vector search later means replacing one module.
4. **Evidence gate.** If the best passage scores too low, or covers too few of the question's terms, the app declines and **never calls the model**. No evidence means no answer.
5. **Generation.** Passages are sent to Claude (`claude-opus-5-5` by default) as separate `document` blocks with [citations](https://platform.claude.com/docs/en/build-with-claude/citations) turned on. Every claim in the answer points back to the exact text it used. The system prompt tells Claude to answer only from the passages, to say plainly when they don't cover the question, and to mention the ongoing governance that applies. If the model declines a request on policy grounds, server-side fallback retries on the default fallback model, and a refusal is reported as a refusal, never shown as an answer.
6. **Audit.** Every question is appended to `logs/audit.jsonl` with the model requested and the model that served it, the prompt version, the knowledge-base version (a content hash), the passages retrieved and cited, token usage and latency.

## How governance is built in

The playbook says governance is a loop: define, approve, monitor, review, act. Here is how each part of that loop shows up in the code.

| Playbook principle | Where it lives in this repo |
|---|---|
| Human-readable, owned knowledge with review dates (AI register) | Front matter on every `playbook/*.md` file; `scripts/check_corpus.py` fails the build when a file is overdue for review or missing an owner |
| Don't let the system make things up | Evidence gate in `retrieve.in_scope`; system prompt in `answer.py`; out-of-scope questions in the golden set must be declined |
| Explain every decision | Citations on every answer; passage ids in the audit log |
| Log model version and rule version together | `audit.py` records model, prompt hash and corpus hash with each answer |
| Fixed test set, re-run after every change | `evals/golden.jsonl` (34 questions, including off-topic ones) |
| Monitor continuously, not once | GitHub Actions runs tests, review-date checks and the retrieval eval on every push **and every Monday**; the end-to-end answer eval runs weekly when an API key is configured and appends to `logs/eval_history.jsonl` so you can track drift between runs |
| Fallback and incident handling | Refusals are detected and reported; server-side model fallback is enabled |
| One place to change the model | `playbook_rag/config.py` (or environment variables) |

## Evaluation

```bash
python evals/eval_retrieval.py -v   # offline, free: hit@6 and out-of-scope rejection
python evals/eval_answers.py        # calls Claude: grounded, on-source, honest
```

| Eval | What it checks | Current result |
|---|---|---|
| Retrieval (offline) | An expected playbook section is in the top 6 for each in-scope question | 31/31 (100%) |
| Out-of-scope rejection (offline) | Off-topic questions are declined before the model is called | 3/3 (100%) |
| Answers (Claude API) | In-scope answers cite at least one passage, from an expected section; off-topic ones are declined | Run with your key; results append to `logs/eval_history.jsonl` |

The unit tests (`pytest`) also check that confidential names listed in a local, git-ignored `.private_terms` file never appear in the knowledge base, that each passage is sent as a cited document, that citations map back to the right passage, and that off-topic questions never reach the model.

## Configuration

All settings live in `playbook_rag/config.py` and can be overridden with environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `PLAYBOOK_MODEL` | `claude-opus-5-5` | Claude model for answers |
| `PLAYBOOK_EFFORT` | `medium` | Reasoning effort (`low` to `max`) |
| `PLAYBOOK_TOP_K` | `6` | Passages retrieved per question |
| `PLAYBOOK_MIN_SCORE` | `2.0` | Evidence gate: minimum BM25 score |
| `PLAYBOOK_MIN_COVERAGE` | `0.4` | Evidence gate: share of question terms found |
| `PLAYBOOK_CORPUS_DIR` | `playbook/` | Point at your own Markdown knowledge base |
| `PLAYBOOK_IMPROVER_MODEL` | `claude-sonnet-5-5` | Claude model for the prompt improver |
| `PLAYBOOK_FRAMEWORK_FILE` | `framework/prompt-framework.md` | The prompt framework the improver applies |
| `PLAYBOOK_FREE_PER_DAY` / `PLAYBOOK_FREE_GLOBAL_PER_DAY` | `5` / `200` | Free use per visitor, and across all visitors |
| `PLAYBOOK_WORKSHOP_PER_DAY` / `PLAYBOOK_CLIENT_PER_DAY` | `50` / `300` | Daily uses per workshop or client key |
| `PLAYBOOK_KEYS_FILE` | `keys.json` | Hashed access keys (never committed) |
| `PLAYBOOK_CTA_URL` / `PLAYBOOK_CTA_TEXT` | empty / "Book an AI leadership workshop" | Call to action shown under results |

## Project layout

```text
playbook/                  the knowledge base (one Markdown file per module)
framework/                 the prompt framework the improver applies (Markdown)
web/index.html             the prompt improver page
playbook_rag/
  config.py                every setting in one place
  corpus.py                load files, chunk by section, version hash
  retrieve.py              BM25 ranking and the evidence gate
  answer.py                Claude request with cited documents; response parsing
  audit.py                 append-only JSONL audit log
  pipeline.py              retrieve -> answer or improve -> log
  framework.py             load the prompt framework
  improve.py               rewrite a draft with the framework and playbook guidance
  access.py                access keys, tiers and daily limits
  server.py                web service: the page, /api/improve and /api/ask
ask.py                     command-line Q&A
improve.py                 command-line prompt improver
render.yaml                one-click deployment to Render
evals/                     golden questions, retrieval eval, answer eval
scripts/check_corpus.py    review-date and ownership check for the knowledge base and framework
scripts/make_key.py        create, list and switch off access keys
tests/                     unit tests (no API key needed)
.github/workflows/ci.yml   checks on every push and every Monday
```

## Using your own content

Drop Markdown files into `playbook/` with the same front matter (`title`, `owner`, `last_reviewed`, `review_every_days`), add a few questions to `evals/golden.jsonl`, and run the evals. The checks will tell you whether retrieval still finds the right sections.

## What's next

- Vector or hybrid search once the knowledge base grows past a few hundred sections
- Per-client document spaces, so each client's own documents sit alongside the core playbook but stay separate
- A database for keys and usage counts in place of `keys.json`, and an optional email sign-up on the free page (with consent wording) once the lead magnet is live
- An LLM-graded answer-quality check (does the answer apply the guidance, not just repeat it?) alongside the current grounding checks

## How it was built

Designed and built with [Claude Code](https://claude.com/claude-code). The playbook content is adapted from my own AI Transformation Playbook; the worked churn example is anonymised.
