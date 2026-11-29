"""CT436 shape-only fixture with synthetic labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureShape:
    """Validate local labels without resolving them or binding any parent."""

    profile_label: str
    positive_case_label: str
    negative_case_label: str

    def __post_init__(self):
        for name, value in (
            ("profile_label", self.profile_label),
            ("positive_case_label", self.positive_case_label),
            ("negative_case_label", self.negative_case_label),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-blank string")
