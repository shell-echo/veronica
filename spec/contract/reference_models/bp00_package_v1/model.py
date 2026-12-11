"""CT433 shape-only fixture with synthetic labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureShape:
    """Validate local labels without resolving them or binding any parent."""

    package_label: str
    adr_label: str
    fixture_label: str

    def __post_init__(self):
        for name, value in (
            ("package_label", self.package_label),
            ("adr_label", self.adr_label),
            ("fixture_label", self.fixture_label),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-blank string")
