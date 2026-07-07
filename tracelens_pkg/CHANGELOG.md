# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/), and this
project follows [Semantic Versioning](https://semver.org/).

## [0.1.0] - Unreleased

### Added
- Initial public release.
- `protect()`, `explain()`, `report()` public API.
- Root-cause analyzers for `AttributeError`, `KeyError`, `IndexError`,
  `TypeError`, `ImportError`/`ModuleNotFoundError`, plus a generic fallback
  covering every other built-in exception.
- AST-based variable assignment tracing for `NoneType` attribute errors.
- Plugin system: `@tracelens.plugin` decorator and `tracelens.plugins`
  entry-point discovery for third-party analyzer packages.
- CLI: `tracelens run`, `tracelens inspect`, `tracelens report`, `tracelens analyze`.
- Framework integrations: FastAPI, Flask, Django.
- Markdown/JSON/HTML report generation.
- Rich-powered terminal output with plain-text fallback.
