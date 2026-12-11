"""CT435 shape-only fixture with synthetic labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureShape:
    """Validate local labels without resolving them or binding any parent."""

    scenario_label: str
    case_label: str
    observation_label: str

    def __post_init__(self):
        for name, value in (
            ("scenario_label", self.scenario_label),
            ("case_label", self.case_label),
            ("observation_label", self.observation_label),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-blank string")
