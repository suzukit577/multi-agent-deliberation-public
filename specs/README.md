# Multi-Agent Deliberation specifications

[日本語](../docs/ja/specs/README.md) · [Documentation](../docs/README.md)

Use these specifications to make implementation decisions. If the implementation and a specification disagree, make the specification change explicit before updating code.

| Document | What it defines |
| --- | --- |
| [Project](PROJECT_SPEC.md) | Purpose, scope, roles and run modes |
| [Workflow](WORKFLOW_SPEC.md) | State, workflow, tools and human checkpoints |
| [HTTP API](API_SPEC.md) | REST resources, status codes, interventions and SSE |
| [Acceptance criteria](ACCEPTANCE_CRITERIA.md) | Conditions for a release |

## Decisions in effect

- Use `Multi-Agent Deliberation` for the application and `multi-agent-deliberation` for the repository.
- Support both management and planning decisions and everyday operational decisions.
- Support only the OpenAI API. Enable web search by default.
- Compare options and recommend one.
- Normally pause for human input twice, at review of the Decision Brief and at the final decision.
- At the final decision, let the user request more deliberation and resume the workflow within the limits.
