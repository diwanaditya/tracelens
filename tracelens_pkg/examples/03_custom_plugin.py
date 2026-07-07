"""Writing a custom analyzer for an app-specific error pattern."""

import tracelens
from tracelens.analyzers.base import BaseAnalyzer
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion


@tracelens.plugin
class PaymentDeclinedAnalyzer(BaseAnalyzer):
    handles = (ValueError,)
    name = "payment-declined"

    def can_handle(self, exc, tb_exc) -> bool:
        return "card_declined" in str(exc)

    def analyze(self, exc, tb_exc) -> AnalysisResult:
        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            analyzer_name=self.name,
            root_cause=RootCause(summary="The payment processor declined the card."),
            suggestions=[
                Suggestion(
                    title="Surface a user-facing retry prompt",
                    explanation="Card declines are usually the customer's bank, not a bug — "
                    "show a friendly retry/alternate-payment-method message instead of a 500.",
                    confidence=Confidence.HIGH,
                )
            ],
        )


def charge_card() -> None:
    raise ValueError("card_declined: insufficient_funds")


if __name__ == "__main__":
    try:
        charge_card()
    except ValueError as exc:
        tracelens.explain(exc)
