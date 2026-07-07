"""Using explain() for exceptions you already catch and handle yourself."""

from tracelens import explain


def parse_config(raw: dict) -> str:
    return raw["database_url"]


def main() -> None:
    try:
        parse_config({"cache_url": "redis://localhost"})
    except KeyError as exc:
        result = explain(exc)
        # `result` is a normal AnalysisResult you can log, send to Sentry, etc.
        print("Confidence:", result.confidence.value)
        raise


if __name__ == "__main__":
    main()
