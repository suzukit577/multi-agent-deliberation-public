# Contributing

[日本語](docs/ja/CONTRIBUTING.md) · [Documentation](docs/README.md)

This personal project welcomes reproducible bug reports and focused pull requests.

## Before making a change

1. Read the [specification index](specs/README.md) and the specifications that apply to your change.
2. Open an issue first to explain any proposed change to the workflow, state contract, external tools, persistence or trust boundaries.
3. Use only wholly fictional data or public information you may redistribute in examples, tests, screenshots and traces.
4. Exclude API keys, private prompts, personal information, confidential input and artifacts from local runs.

## Development and verification

Follow the [development guide](docs/DEVELOPMENT.md) for setup, formatting, tests, browser checks and dependency audits. Keep the change focused on a responsibility you can explain. When behavior or a contract changes, update the relevant specifications and documentation in the same pull request.

In your pull request, describe

- the requirement or bug you addressed
- the contracts and module boundaries affected
- the checks you ran and what remains unverified
- any implications for security, external services, cost or publication.

## Security

Keep suspected vulnerabilities out of public issues. Follow the [security reporting procedure](SECURITY.md).
