# Multi-Agent Deliberation

[日本語](docs/ja/README.md) · [Try the demo](https://suzukit577.github.io/multi-agent-deliberation-public/) · [Example decision record](docs/examples/decision-record-example.md) · [Technical guides](docs/README.md)

Should a community learning center offer evening consultations online? The staff could try two nights a week. What evidence would justify the extra hours, and when should the trial end?

The [interactive demo](https://suzukit577.github.io/multi-agent-deliberation-public/) follows this fictional case from a brief to a recommendation. Select **Discussion** to see the objections, **Decision** to see what a person must decide and **Final record** to read the proposed stopping rule. The demo plays a script. It makes no API calls, runs no searches and saves nothing.

![Four stages of the evening consultation example](docs/assets/multi-agent-deliberation-demo.gif)

## What the live application does

Start with a question, the available evidence and your constraints. A facilitator drafts a brief. You can revise it before the agents start comparing options.

1. A researcher follows the open questions and links sources to claims. You can disable web search and use only the supplied context.
2. An analyst develops two to four options. Specialists review them independently and a critic tests assumptions and failure scenarios.
3. The analyst responds to objections that require changes. Each issue has an ID, a decision criterion and a status. A missing review remains visible in the record.
4. You can ask for another round or accept the proposal. The final record lists reasons, dissent, accepted risks, unresolved questions, owners and next steps.

![A recommendation with supporting reasons in the scripted demo](docs/assets/multi-agent-deliberation-result.png)

The [sample Markdown record](docs/examples/decision-record-example.md) uses a different fictional case about market entry. Both examples illustrate the format. Whether a group of agents improves decision quality over one agent remains an open research question. A person with the relevant authority must verify facts, figures, permissions and legal or data handling requirements before acting.

In the [first comparison](docs/reports/fixed-information-v1.md), Standard deliberation exhausted the 200,000-token allowance in all nine trials before it could produce a record. In the [one-round comparison](docs/reports/fixed-information-v2.md), Quick finished 5 of 9 trials at medium verbosity and 6 of 9 at low verbosity. A single pass finished all nine trials in each batch and cost less.

## Run the scripted demo locally

With Node.js 22.22.2 and npm, run these commands from the repository root. No Python environment or API key is needed.

```sh
npm --prefix frontend ci
npm --prefix frontend run build:demo
npm --prefix frontend run preview:demo
```

Open [the local demo](http://127.0.0.1:4173). The standalone build includes [third-party notices](https://suzukit577.github.io/multi-agent-deliberation-public/third-party-licenses.txt). Only this static build goes to GitHub Pages.

## Run a live discussion

Live runs incur charges. Questions, background, constraints, stakeholder details, intermediate results and your instructions go to the OpenAI API. Hosted web search is on by default and may add charges. Use fictional or approved inputs. Keep personal and confidential information out of the application. Read the [data and security guide](docs/SECURITY.md) first.

Install Python 3.13, uv, Node.js 22.22.2 and npm. From a fresh checkout, run

```sh
git clone https://github.com/suzukit577/multi-agent-deliberation-public.git
cd multi-agent-deliberation-public
uv sync --locked
npm --prefix frontend ci
npm --prefix frontend run build
cp .env.example .env
```

Set `OPENAI_API_KEY` in your local `.env`, then run `uv run --locked python -m backend`. Open [the application](http://127.0.0.1:8000) or [the API reference](http://127.0.0.1:8000/api/docs). Select one of the [eight fictional questions](examples/README.md) or enter your own. The controls open in English. Choose **日本語** or **English** in the header to switch languages without resetting a draft, the current stage or the discussion. The built-in scenarios, fallback messages and scripted responses stay in English. The prompts ask agents to answer in the language of the question. Generated text can vary. The audit log shows the prompts as sent, including the Japanese instructions.

![The starting form with the question, background and run settings](docs/assets/multi-agent-deliberation-start.png)

| Profile | Reviewers | Cycles | Research passes, up to | Extra rounds requested by a person, up to |
| --- | ---: | ---: | ---: | ---: |
| `focused` | 2 | 1 | 1 | 1 |
| `standard` | 3 | 2–3 | 2 | 2 |
| `thorough` | 3 | 3–4 | 3 | 3 |

To try the shorter workflow, set `OPENAI_VERBOSITY=low` in `.env` before starting the server and choose **Quick** in the form. Standard remains the default. The [comparison runner](evaluation/README.md#one-round-comparison-v2) uses fixed documents and disables web search. Its spending checks apply only to that runner.

### Command line

The CLI automatically approves both checkpoints. Use the web interface to edit the brief or request another round. The first command below makes paid calls. The second checks the saved trace offline.

```sh
uv run --locked python cli.py --example 01_market_entry --profile standard \
  --reasoning-effort medium --output decision.md --trace trace.json
uv run --locked python -m evaluation.trace_quality trace.json
```

The checker examines structure and references. It cannot verify a recommendation. The [human review rubric](evaluation/README.md) describes how to assess the reasoning.

## Architecture and limitations

React and TypeScript render a FastAPI snapshot and use server-sent events for progress. LangGraph coordinates the agents. The API key stays on the server. SQLite stores local session snapshots and checkpoints in plain text. The app restores waiting and completed sessions after a restart. An interrupted model call does not resume automatically.

The server binds to loopback. It has no authentication, per-user ownership or rate limiting. Keep the live server private. Treat the database, Markdown reports and JSON traces as sensitive as the input. Search results may contain misleading statements or instructions. Follow citations and check the original sources.

See [architecture and API](docs/ARCHITECTURE.md), [setup and tests](docs/DEVELOPMENT.md) and [security](docs/SECURITY.md).

## License

The [MIT License](LICENSE) covers the original software. No external dataset is required. The demo and example inputs are fictional. Articles and figures found during live searches are excluded. Their publishers’ terms govern reuse. Dependencies and the OpenAI API have their own terms.
