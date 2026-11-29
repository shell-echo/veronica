"""CT434 shape-only fixture with synthetic labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureShape:
    """Validate local labels without resolving them or binding any parent."""

    request_label: str
    decision_label: str
    use_label: str

    def __post_init__(self):
        for name, value in (
            ("request_label", self.request_label),
            ("decision_label", self.decision_label),
            ("use_label", self.use_label),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-blank string")
