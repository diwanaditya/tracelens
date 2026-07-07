# Security Policy

TraceLens captures runtime variable state (locals/globals) for diagnostic
purposes. It redacts values whose variable name suggests a secret (password,
token, api_key, etc.) and truncates long reprs, but **it cannot guarantee
sensitive data never appears in a captured snapshot** — review reports before
sharing them outside your team, especially in production environments.

## Reporting a vulnerability

Please report security issues privately via a GitHub security advisory
rather than a public issue, so we can address them before public disclosure.
