# CSR News Copilot

**An AI assistant that collects Indian CSR news every hour, sorts it by sector, shows trends in a dashboard, and answers questions with cited sources (RAG).**

**Live demo:** _add your Streamlit Community Cloud link here_

---

## What it does

- **Live news:** reads 6 RSS feeds (Google News searches + 3 CSR news sites) every hour, extracts the full article text, and skips duplicates.
- **Sector classifier (classic ML):** TF-IDF + Logistic Regression sorts articles into Education, Health, Environment, Rural Development, Skill Development or Other.
- **Tagging (LLM):** extracts the funding company and Indian state from each new article as JSON.
- **Chat (RAG):** answers questions using only the retrieved news / CSR rules, with numbered citations [1], [2] and source links. Off-topic questions are politely refused.
- **Dashboard:** articles by sector, top 10 states, articles per week, and the 10 latest articles, all from SQL `GROUP BY` queries.

## Architecture

```
  RSS feeds (Google News + CSR sites)          rag/docs/*.pdf (CSR rules)
            |                                            |
            v                                            |
  ingest/fetch_news.py  -- trafilatura full text         |
            |                                            |
            v                                            |
  SQLite  data/news.db  <-- ml/train_classifier.py (sector)
            |           <-- tag_article() via LLM (company, state)
            |                                            |
            v                                            v
  rag/embed.py: 500-word chunks -> all-MiniLM-L6-v2 -> Chroma (data/chroma/)
                                                         |
  question -> rag/answer.py: retrieve top 5 chunks ------+
                     |       (filters: date, sector)
                     v
              llm.py (Groq) -> answer with [1], [2] citations
                     |
        +------------+-------------+
        v                          v
  app/ui.py (Streamlit)      app/api.py (FastAPI)
  Chat + Dashboard tabs      /health  /ask  /refresh
```

`ingest/refresh.py` ties the live pipeline together: fetch -> tag -> classify -> index, for new articles only.

## How to run

Requires Python 3.11 and [uv](https://docs.astral.sh/uv/), plus a free Groq API key from https://console.groq.com.

```bash
git clone <your-repo-url> && cd <repo-folder>
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r requirements.txt      # installs CPU-only PyTorch
cp .env.example .env                    # then put your GROQ_API_KEY in .env

streamlit run app/ui.py                 # first start fetches news and builds the index
```

`rag/docs/` holds the CSR rules PDFs used for rules questions (public Government of India documents): Schedule VII of the Companies Act 2013, the Companies (CSR Policy) Amendment Rules 2021 (Gazette notification of 22 Jan 2021), and the MCA CSR FAQs (General Circular 14/2021). mca.gov.in blocks automated downloads, so they were taken from copies hosted by CSIR-NCL and ca2013.com.

On first start the app fetches the news, trains the sector model from `ml/label_data.csv`, and builds the vector index, so the first load takes a few minutes.

Other commands:

| Command | What it does |
|---|---|
| `python -m ingest.fetch_news` | fetch new articles only |
| `python -m ingest.refresh` | full refresh: fetch, tag, classify, index (max 30 LLM tags per run) |
| `python -m ingest.refresh --tag-all` | tag every article that is not tagged yet (backfill) |
| `python -m ml.make_labels` | LLM suggests sectors for 150 articles -> `ml/label_data.csv` |
| `python -m ml.train_classifier` | train the classifier, print scores, label all articles |
| `python -m rag.embed` | (re)build the vector index, incl. PDFs in `rag/docs/` |
| `uvicorn app.api:app --reload` | REST API, docs at http://127.0.0.1:8000/docs |
| `pytest` | run the tests |
| `python -m evals.run_evals --note "..."` | run the evaluation, append to `evals/results.md` |
| `docker build -t csr-copilot . && docker run -p 8501:8501 --env-file .env csr-copilot` | run in Docker |

## Results

All numbers below are copied from what the scripts printed.

### RAG evaluation (`evals/run_evals.py`, 20 questions)

15 questions are about real articles in the database (each with an expected keyword), and 5 are off-topic (should be refused). Both runs were made before the CSR rules PDFs were added to the index. Both runs used `openai/gpt-oss-120b` on Groq, top 5 chunks of 500 words. The app's default model is `openai/gpt-oss-20b`, but its free daily token quota was used up by labelling and tagging that day. Each Groq model has its own quota, so the evals ran on the larger model in the same family.

| Metric | Run 1 (baseline) | Run 2 (after fix) |
|---|---|---|
| Retrieval hit (keyword in retrieved chunks) | 15/15 | 15/15 |
| Answer correct (keyword in answer) | 13/15 | **15/15** |
| Off-topic refused correctly | 4/5 | 4/5 |
| Avg response time | 1.37s | 1.10s |
| LLM API errors | 0/20 | 0/20 |

**What I fixed between runs:** 2 of the 3 failures were answers that were actually right but used special Unicode characters. For example, the model wrote `Keshav Suri` with a narrow no-break space, so the keyword "Keshav Suri" did not match, and copying or searching the answer would have had the same problem. I added `clean_answer()`, which turns these into plain spaces and hyphens. The remaining failure: for "Who won the FIFA World Cup in 2018?" the model said "I don't know based on the latest news." instead of saying it only helps with CSR topics. That is safe, but not the intended refusal. Full per-question tables: [`evals/results.md`](evals/results.md).

### Sector classifier (`ml/train_classifier.py`)

TF-IDF + Logistic Regression (`class_weight="balanced"`), trained on **199 hand-reviewed labels**: 149 LLM-suggested labels (21 corrected by hand) plus 50 headline-only articles labelled by hand. See [`ml/label_review.md`](ml/label_review.md) for the labelling rules and every change.

**5-fold cross-validation macro F1: 0.69 (± 0.06)**. This is the most reliable number. The 80/20 split (`random_state=42`, 40 test articles):

| | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Education | 1.00 | 1.00 | 1.00 | 5 |
| Environment | 0.62 | 0.83 | 0.71 | 6 |
| Health | 0.75 | 0.75 | 0.75 | 4 |
| Other | 1.00 | 0.95 | 0.97 | 19 |
| Rural Development | 0.00 | 0.00 | 0.00 | 2 |
| Skill Development | 1.00 | 1.00 | 1.00 | 4 |
| **Accuracy** | | | **0.88** | 40 |
| **Macro avg F1** | | | **0.74** | 40 |
| **Weighted avg F1** | | | **0.87** | 40 |

How it got here:

| Version | Labels | Score |
|---|---|---|
| 1. LLM labels only | 149 | macro F1 0.52 (30-article test split) |
| 2. Reviewed labels + 50 headlines | 199 | macro F1 0.16 on the split, 0.20 in 5-fold CV: predicted "Other" for almost everything |
| 3. Same labels + `class_weight="balanced"` | 199 | **macro F1 0.69 in 5-fold CV** |

Version 2 got worse because after the review "Other" made up 46% of the labels, and a small model then learns to always guess the biggest class. Balanced class weights fixed that. Rural Development still has only 12 examples and 2 in the test split, so it is not learned yet.

**Why so many articles are "Other":** most Google News articles turn out to be about CSR law, FCRA foreign-funding rules, CSR spending reports and appointments, not a specific sector. In the hand-labelled sample of 50 headline-only articles, 46 were genuinely "Other".

## Design choices

- **No LangChain / LlamaIndex.** Each RAG step (chunk, embed, retrieve, prompt, answer) is a small plain function, so the logic is easy to read and debug.
- **Streamlit imports the functions directly** instead of calling the FastAPI server. That way the whole app deploys as one service on Streamlit Community Cloud. The API is there for local use and Docker.
- **Added CSR publisher feeds.** Google News RSS links are redirect pages, so trafilatura could only get the headline for about 99% of those articles. indiacsr.in, thecsruniverse.com and csrmandate.org link straight to the article, which gives full text for RAG and the classifier.
- **Classic ML for sectors, LLM only for labelling.** The LLM suggests labels once and a human reviews them in the CSV; a TF-IDF + Logistic Regression model then classifies every new article for free, in milliseconds, offline.
- **Grounding check on LLM tags.** An early prompt used "Tata Steel / Odisha" as its JSON example, and the model copied it into articles that never mention them (13 of the first 32 tags). The example now uses placeholders, and a tag is only kept if it appears in the article text.
- **Clean state names.** The LLM sometimes returns a city ("Mumbai"), a variant ("Jammu & Kashmir") or a Hindi name, which split the dashboard counts. `ingest/states.py` maps every value onto the official 28 states + 8 union territories, and drops anything it cannot map.
- **`None` vs `"Unknown"` tags.** `None` means "not tagged yet, or the LLM call failed", and `"Unknown"` means "the LLM read it and it names no company/state". So `python -m ingest.refresh --tag-all` only retries articles that still need it, and never pays twice for the same article.
- **Prompt-injection defence:** the system prompt tells the model to treat sources as information only, and sources are clearly numbered and separated from the question.
- **Free-tier aware:** `reasoning_effort="low"` for gpt-oss models, pauses between LLM calls, and at most 30 LLM tagging calls per refresh, so a cold start stays quick. Every LLM call is wrapped in `try/except` and the app shows a friendly message instead of crashing.
- **Time words set the date filter.** Semantic search matches meaning, not dates, so "news this week" used to return a 2020 article. If the question says "today", "this week", "latest" or "this month" and no date filter is set, the app searches only that window (and shows a note saying so), falling back to all dates if the window has no news.
- **Fallback model on rate limits.** Each Groq model has its own free daily quota. If `gpt-oss-20b` hits its limit, `llm.py` immediately retries once on `gpt-oss-120b` (`LLM_FALLBACK_MODEL`). Without this, the SDK's own retries made users wait about a minute before seeing an error. If both are used up, the user sees a clear "free AI quota used up" message.
- **Hourly refresh without threads:** the app checks the time of the last refresh on each page load and refreshes if it was more than 60 minutes ago. Simpler and more reliable on Streamlit than background threads.
- **Upsert with stable chunk IDs** (`news-{id}-{n}`, `doc-{file}-{page}-{n}`), so re-indexing never creates duplicates.

## Limitations

- Most Google News articles only have their headline as text (see above), so answers about them are shallow.
- The classifier has only 199 labels, so the scores have wide error bars, and Rural Development (12 examples) is not learned yet.
- The Schedule VII PDF in `rag/docs/` is the original 2013 Gazette text (items i-x). Later amendments (for example disaster management, added in 2019) are not in it. The 2021 MCA FAQ covers some of the newer rules.
- Time words are detected with a simple keyword list, so phrasing such as "in the last few days" is not recognised. Use the sidebar date filter for those.
- Evaluation uses keyword matching, which is simple but can miss correct answers that are worded differently.
- Groq's free tier limits tokens per minute and per day, which slows down bulk jobs such as tagging the whole backlog.
- On Streamlit Community Cloud the SQLite database and Chroma index live on the container's disk and are rebuilt after a restart.

## Future work

- Resolve Google News redirect links to get full text for all articles.
- Use more and human-reviewed labels, including headline-only articles, to improve the classifier.
- Use an LLM-as-judge or human review for answer quality, instead of only keyword matching.
- Store the data in a hosted database so it survives restarts.
