# Customer Analytics AI Agent

Ask customer analytics questions in plain English and get answers calculated by tested Python and SQL, not estimated by a language model.

> Which customer segment generates the highest revenue?
> Compare Champions and Loyal customers by revenue.
> Which customers have not purchased in the last 90 days?

![The web page answering which customers have not bought anything for 90 days, with the matching customer records in a table below the answer](docs/screenshot.png)

## Live demo

A live demo is available on request. Contact me through [my GitHub profile](https://github.com/Muhyd33n) and I will send you a private link.

## How it works

```text
Question -> LLM selects a tool -> arguments validated -> Python/SQL runs -> LLM explains the result
```

The model interprets the question, chooses a tool and explains the result. Python and SQL retrieve and aggregate the figures, so results are reproducible and testable. The model cannot run its own SQL; it can only call registered functions.

## Features

- Web page for asking questions, with follow-ups and the records behind each answer
- Function calling through the OpenAI Responses API, with multi-round tool orchestration
- Argument validation and structured errors, such as `SEGMENT_NOT_FOUND`
- Parameterised queries on a transaction-level SQLite database
- Execution metrics, tool traces and JSON Lines logs
- Separate evaluation of tool results and agent behaviour
- Unit tests that need no paid API calls

## Tools available to the agent

| Tool | Returns |
|---|---|
| `get_top_revenue_segment` | The segment with the highest revenue |
| `get_segment_revenue` | Revenue for one segment |
| `calculate_customer_rfm` | Recency, frequency and monetary value for each customer |
| `get_inactive_customers` | Customers with no purchase for a given number of days |

RFM tools use today's date unless the question gives one. A single call returns at most 50 customer records, along with the total number found.

## Data and limitations

- All data is synthetic: 12 customers, 18 transactions, £486,870 in revenue. The transaction values are not realistic consumer spending.
- The last demo transaction is dated 2026-11-12, so ask "as of 2026-11-19" for stable results.
- Segment names are stored labels. They are not calculated from RFM values, and RFM scoring is not implemented.
- GBP only. There is one shared access code rather than individual accounts.
- Questions and answers are saved in `logs/executions.jsonl` on the computer running the app.

## Setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cp .env.example .env             # then add your OpenAI API key
python -m app.setup_database     # creates and checks the demo database
```

## Use it

```bash
python -m app.web
```

This opens http://127.0.0.1:8000 in your browser. Each question uses your OpenAI account and may incur charges. Press Ctrl+C in the terminal to stop. To use another port, set the `PORT` environment variable.

A double underline marks an amount in the answer that also appears in the records shown below it. Differences and percentages are worked out by the model from those records, so they are not marked.

API documentation is at http://127.0.0.1:8000/docs while the app is running.

## Host it

`render.yaml` sets up a free web service on [Render](https://render.com). In Render, choose **New > Blueprint**, select this repository and enter the two secrets when asked.

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | Pays for every visitor's questions |
| `ACCESS_CODE` | Shared code of at least 10 characters. Visitors must enter it |
| `DAILY_QUESTION_LIMIT` | Questions a day across all visitors. The default is 50 |
| `HOST` | `0.0.0.0` when hosted. The app then refuses to start without an access code |

A link ending in `#code=YOUR-CODE` signs a visitor in without typing. The question count is held in memory and starts again whenever the app restarts, so also set a budget on the OpenAI account.

## Test it

Run the unit tests, with no API calls:

```bash
python -m unittest discover -s app -t . -p "test_*.py" -v
```

Check the tools against known answers, also without API calls:

```bash
python -m app.evaluator
```

These two commands use the OpenAI API and may incur charges:

```bash
python -m app.main                   # ask one question in the terminal
python -m app.run_agent_evaluation   # evaluate the live agent
```

## Project layout

| Path | Purpose |
|---|---|
| `app/web.py`, `app/static/` | Web API and page |
| `app/access.py`, `render.yaml` | Access code, daily limit and hosting setup |
| `app/agent.py`, `app/orchestrator.py` | Question handling and multi-round agent loop |
| `app/tool_executor.py`, `app/validation.py` | Tool registry, argument checks and errors |
| `app/analytics.py`, `app/rfm.py` | Functions behind the tools |
| `app/database.py`, `app/seed_data.py`, `app/setup_database.py` | Schema, queries, demo data and setup |
| `app/metrics.py`, `app/execution_logger.py` | Tracing and logs |
| `app/evaluator.py`, `app/agent_evaluator.py` | Tool and agent evaluation |

## Design decisions

- **One agent, two interfaces.** The web page and the terminal call the same function.
- **The model never calculates totals.** Revenue and RFM figures come from tested SQL and Python.
- **One transactional source.** Revenue and RFM tools read the same tables, and a test checks that their totals agree.
- **Database setup is all or nothing.** Seeded data must match separate control totals or it is rolled back.
- **Tests use temporary databases.** They never read or change the working database.

## Fonts

Besley and Atkinson Hyperlegible Next are included under the SIL Open Font License. Their licences are in `app/static/fonts/`.
