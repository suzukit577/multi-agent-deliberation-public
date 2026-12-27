# Security policy

[日本語](docs/ja/SECURITY_POLICY.md) · [Documentation](docs/README.md)

## Reporting a vulnerability

If the **Security** tab on GitHub offers **Report a vulnerability**, use that private reporting form. Otherwise, open an issue asking only for a private contact channel. Never include vulnerability details, working exploits, API keys, private prompts, personal information, confidential inputs or captured traces in a public issue.

In the private report, include the affected revision, scope of impact, minimal steps to reproduce with fictional data and a proposed mitigation. After reviewing the report, we will coordinate disclosure once we can reproduce and fix the problem.

## Scope

Security fixes target the current `main` branch. The application assumes a single user on localhost. The static demo contains only fixed fictional data and does not expose the FastAPI application.

See the [security guide](docs/SECURITY.md) for the trust model, controls in place, known risks, audit commands and requirements for shared deployment.
