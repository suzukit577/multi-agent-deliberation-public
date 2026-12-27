# Project specification

[日本語](../docs/ja/specs/PROJECT_SPEC.md) · [Documentation](../docs/README.md)

## 1. Project definition

In Multi-Agent Deliberation, specialist agents research options, compare them and consider objections. A person can revisit assumptions during the discussion. The Decision Record preserves the reasoning and sequence of events behind the final decision.

### What the workflow supports

- Turn an open-ended question into a decision and criteria.
- Collect external information with citations and distinguish facts, assumptions and inferences.
- Identify research requests by ID so a reader can trace each issue or finding to the evidence used to check it.
- Compare options against the same criteria. Keep both the recommendation and dissent.
- Link material issues to criteria and IDs. Check for omissions, overlap and ambiguity, then examine whether revisions resolve them.
- Let a person review the framing and final decision and request more deliberation.

### Research question and sequence

How far can separate records of research, expert opinions, objections and human instructions help identify and correct missing assumptions, evidence gaps and unanswered dissent? How much of the decision process can a reader reconstruct?

| Stage | Question | What to inspect | Why proceed |
| --- | --- | --- | --- |
| 1. Framing | What decision must we make, and by which criteria? | The Decision Brief and first human checkpoint establish scope and constraints. | Send assumptions needing outside confirmation to research. |
| 2. Research and evidence | What evidence addresses each issue? | Match Research Backlog entries to Evidence. Keep failed retrievals and unfinished work visible. | Compare materially different options against shared evidence and criteria. |
| 3. Comparison and challenge | Which objections changed the proposal? | Follow specialist reviews, the Challenger and direct responses to Feedback. | Seek human judgment on open issues or changed assumptions. |
| 4. Human intervention | Do new conditions influence later deliberation? | Check the instruction history, target issues and bounded reconsideration. | Pass both resolutions and outstanding items to the final record. |
| 5. Decision Record | Can a reader verify the reasons and reservations later? | Check references in the record and trace, then assess substance separately with a human rubric. | Compare the benefit of additional roles and iterations with their cost and time. |

The current application supports these steps and records. The scripted demo and sample outputs use fictional data and cannot establish live model quality. Assigning roles establishes neither independence of perspectives nor correctness of recommendations. Whether the records improve over a single-agent approach remains untested.

Further research will compare one agent with the current workflow under fixed case, information and model conditions. The [evaluation design](../evaluation/README.md#comparative-study-design) describes the method. The [research plan](../docs/PROJECT_HANDOFF.md#research-sequence-and-completion-criteria) tracks status and completion criteria. Changes to current roles, workflow, human checkpoints or limits require a separate coordinated update to specifications and implementation.

## 2. Target decisions

- Management and planning include investment, priorities, organizational initiatives, adoption policies and roadmaps.
- Operational decisions include process improvements, tool selection, training, changes to procedures and risk responses.

Generated material informs a decision. A person with authority makes the final decision, including legal, medical and investment judgments.

## 3. Agent roles

| Role | Responsibility |
| :--- | :--- |
| Facilitator | Draft the Decision Brief, select perspectives, audit issue coverage and clarity, decide on further research and synthesize the recommendation |
| Researcher | Search the web for pending requests, organize evidence and sources and flag missing information |
| Strategist | Develop and compare two to four options, including the status quo, against identical criteria |
| Review Panel | Independently assess impacts, concerns and conditions for each selected perspective |
| Challenger | Examine the assumptions, evidence, risks and objections behind the recommendation |
| Decision Editor | Compile the reasoning, recommendation, dissent, open questions and actions into a Decision Record |

Each Review Panel and Challenger finding becomes a `Feedback Item` with an ID, origin, category, severity and revision flag. Only material feedback with `requires_revision=true` triggers a Strategist response in the same cycle. For each target ID, the Strategist revises the options or explains why they stand. Each agent contribution becomes a `Deliberation Turn` with speaker, recipients, multiple reply targets and links to feedback, issues and evidence.

The `Research Backlog` collects requests from the brief, feedback, issues and additional human instructions. Preserve the instruction history. Give every agent the latest instruction first and retain previous instructions wherever they remain compatible.

The Facilitator selects up to three registered perspectives from Finance, Legal / Compliance, Security, Operations, Customer, Technology, Change Management and Risk. The current specification excludes freely generated roles.

## 4. Run modes

| Mode | Reviewers | Deliberation cycles | Research passes | Human continuations | Intended use |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `focused` | 2 | 1 | Up to 1 | Up to 1 | Quick operational decisions |
| `standard` | 3 | 2–3 | Up to 2 | Up to 2 | Routine decisions with revisions in response to challenges |
| `thorough` | 3 | 3–4 | Up to 3 | Up to 3 | Complex decisions requiring repeated challenge and redesign |

Web search defaults to on in all modes. Users can disable it before starting. One cycle comprises the Strategist, Review Panel, Challenger and Facilitator Synthesis. Once the minimum is met, run additional cycles up to the maximum only if major issues remain open or the issue audit needs attention.

## 5. System interfaces

1. **Decision Setup** collects the question, background, constraints, stakeholders, search and model settings. Show the ID of a default model outside the predefined choices as a custom model. At run start, resolve reasoning effort to a value the model accepts and use it consistently across all agents and the trace.
2. **Live Deliberation** displays the phase, selected roles, research, options, reviews and challenges.
3. **Research Backlog** shows requests, priorities, related feedback and issues, status and evidence retrieved.
4. **Issue Ledger** groups material issues by criterion, with priority, status, overlap and clarity checks and resolutions.
5. **Evidence** lists sources, URLs, associated claims, research requests and retrieval status.
6. **Human Checkpoint** supports brief review, the final decision, instructions for reconsideration targeted at specific issues and their history.
7. **Decision Record** contains the recommendation, rationale, comparison, dissent, risks, remaining work and actions. Audit details include open issues, unfinished research, warnings and missing review perspectives.
8. **Developer Details** exposes actual prompts, structured outputs, tokens and elapsed time.
9. **Local Recovery** restores waiting or completed SQLite sessions after restart by URL session ID or the last local ID.
10. **Public Demo** replays major transitions and the Decision Record in a read-only interface with fixed, entirely fictional data.

### Live workspace layout

- Use two desktop panes. The main `Agent Activity` pane presents the discussion and the right-hand `Decision Console` supports decisions and actions. Preserve reading order and avoid three or more independent scrolling regions.
- At the top of `Agent Activity`, show the active agent and incoming text. Thread replies across proposals, specialist reviews, challenges, responses and synthesis. Do not move the reader’s position by auto-scrolling.
- Collapse actual prompts, raw structured output, tokens and timings into audit details. Display warnings that distinguish incomplete or fallback output from committed text.
- In `Decision Console`, prioritize the current state and action required. Reveal checkpoints, recommendations and options, issues and research progressively. Let readers expand the overview, issues and research separately.
- In decision details, distinguish latest and earlier accepted clarifications or instructions at human checkpoints and show their target issue IDs.
- Keep metrics available in `Decision Console` with lower priority than checkpoints and status guidance.
- Let users select unresolved issues for further consideration. Save instructions and target IDs in the Human Turn and intervention history.
- On narrow screens, use a single column with status and checkpoints first, followed by discussion and supplementary details. Keep controls accessible without letting lengthy details push discussion down the page.
- At completion, give the Decision Record priority over conversation history. Keep the audit log and Issue Ledger accessible.

### Public demo boundary

- The static demo runs entirely in the frontend without REST, SSE, OpenAI API or SQLite connections.
- Always disclose that the data is fictional and no API is connected so visitors can distinguish the demo from a live run.
- Replay the framing, agent discussion, human checkpoint and Decision Record from fixed fixtures.
- Respect `prefers-reduced-motion` for autoplay. Always allow manual stage selection and pause.
- Hide report and trace downloads because the demo creates no runtime files.
- Use the static demo locally or on GitHub Pages without API keys or backend setup. Build both versions and check for accidental inclusion of fixed scenarios in the live app or API code in the demo. Do not deploy a failed build or a build that fails these checks.
- Build the live frontend into `frontend/dist` and the demo into `frontend/dist-demo` so FastAPI does not serve demo artifacts.

## 6. Non-goals

- External writes or irreversible actions
- Unbounded autonomous loops, searches or role generation
- Concurrent multi-user editing, authentication, authorization or lasting organizational knowledge
- LLM providers other than OpenAI
- File Search, MCP or long-running work comparable to Deep Research
- Deploying the current FastAPI application, SQLite database and long-running worker unchanged in a shared environment
