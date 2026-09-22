"""Exact, non-runnable boundary for the TF00 T2/T3 Python reference family.

The module declares comparison inputs only. It deliberately has no transition
executor, clock, persistence adapter, network client, worker, or fixture entry
point. A later reviewed runtime package must implement those concerns without
changing these authority and observation partitions.
"""

SCHEMA = "veronica-tf00-t2-t3-reference-boundary-v1"
BOUNDARY_ID = "python-state-machine-reference-t2-t3-v1"
FAMILY_ID = "python-state-machine-reference"
EXECUTABLE = False

T2_FIXTURES = (
    "durable-wait",
    "timer-observation",
    "wall-clock-skew-forward",
    "wall-clock-skew-backward",
    "pause-resume",
    "cancel-revoke-race",
    "late-result",
    "crash-before-checkpoint",
    "crash-after-checkpoint",
    "worker-workflow-version-migration",
    "exportable-platform-watermark",
    "stale-generation-fencing-rejection",
)

T3_FIXTURES = (
    "stream-disconnect",
    "stop-cancel-acknowledgement",
    "late-usage-after-cancel",
    "partial-delivery",
    "final-receipt",
    "duplicate-chunk",
    "reordered-chunk",
    "overlapping-chunk",
    "resume-cursor-mismatch",
    "backpressure-capacity-exhaustion",
    "consumer-crash-cleanup",
)

T2_AUTHORITY_FIELDS = (
    "lifecycle_revision",
    "lease_id",
    "generation",
    "fencing_token",
    "cancellation_revision",
    "completion_revision",
    "platform_watermark",
)

T3_AUTHORITY_FIELDS = (
    "lifecycle_revision",
    "cancellation_revision",
    "delivery_revision",
    "partial_delivery_digest",
    "final_receipt_digest",
    "usage_revision",
    "resume_cursor",
)

OBSERVATION_ONLY_FIELDS = (
    "temporal_workflow_id",
    "temporal_run_id",
    "temporal_history_event_id",
    "temporal_timer_state",
    "temporal_task_queue_state",
    "temporal_callback_state",
    "temporal_metric",
)

T2_VETO_CODES = (
    "private-history-required-as-authority",
    "timing-bypasses-lifecycle-fencing",
)

T3_VETO_CODES = (
    "cancellation-boundary-unproven",
    "late-usage-ownership-unproven",
    "resume-duplicates-semantic-effect",
)


def projection():
    """Return immutable declarations as a JSON-compatible fresh projection."""

    return {
        "boundary_id": BOUNDARY_ID,
        "executable": EXECUTABLE,
        "family_id": FAMILY_ID,
        "observation_only_fields": list(OBSERVATION_ONLY_FIELDS),
        "schema": SCHEMA,
        "t2": {
            "authority_fields": list(T2_AUTHORITY_FIELDS),
            "fixtures": list(T2_FIXTURES),
            "veto_codes": list(T2_VETO_CODES),
        },
        "t3": {
            "authority_fields": list(T3_AUTHORITY_FIELDS),
            "fixtures": list(T3_FIXTURES),
            "veto_codes": list(T3_VETO_CODES),
        },
    }
