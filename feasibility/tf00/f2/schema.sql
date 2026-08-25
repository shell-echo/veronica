CREATE TABLE source_revision (
    source_id text NOT NULL,
    revision bigint NOT NULL CHECK (revision > 0),
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    PRIMARY KEY (source_id, revision),
    UNIQUE (source_id, revision, payload_digest)
);

CREATE TABLE source_current (
    source_id text PRIMARY KEY,
    revision bigint NOT NULL,
    FOREIGN KEY (source_id, revision) REFERENCES source_revision(source_id, revision)
);

CREATE TABLE outbox_entry (
    outbox_id text PRIMARY KEY,
    message_id text NOT NULL UNIQUE,
    source_id text NOT NULL,
    source_revision bigint NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    FOREIGN KEY (source_id, source_revision, payload_digest)
        REFERENCES source_revision(source_id, revision, payload_digest)
);

CREATE TABLE inbox_attempt (
    attempt_id text PRIMARY KEY,
    message_id text NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    UNIQUE (attempt_id, message_id, payload_digest)
);

CREATE TABLE consumer_receipt (
    message_id text PRIMARY KEY,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    attempt_id text NOT NULL UNIQUE,
    receipt_id text NOT NULL UNIQUE,
    FOREIGN KEY (attempt_id, message_id, payload_digest)
        REFERENCES inbox_attempt(attempt_id, message_id, payload_digest)
);

CREATE TABLE consumer_state (
    state_id text PRIMARY KEY,
    revision bigint NOT NULL CHECK (revision > 0),
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$')
);

CREATE TABLE consumer_watermark (
    message_id text PRIMARY KEY REFERENCES consumer_receipt(message_id),
    source_message_id text NOT NULL UNIQUE
);

CREATE TABLE synthetic_effect (
    message_id text PRIMARY KEY REFERENCES consumer_receipt(message_id),
    effect_count integer NOT NULL CHECK (effect_count = 1)
);

CREATE TABLE dispatch_revision (
    operation_id text NOT NULL,
    revision bigint NOT NULL CHECK (revision > 0),
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    disposition text NOT NULL CHECK (disposition IN ('not_dispatched', 'possibly_dispatched', 'dispatched')),
    outcome text NOT NULL CHECK (outcome IN ('unknown', 'succeeded', 'failed', 'cancelled')),
    predecessor_revision bigint,
    evidence_id text NOT NULL UNIQUE,
    PRIMARY KEY (operation_id, revision),
    CHECK ((revision = 1 AND predecessor_revision IS NULL) OR predecessor_revision = revision - 1),
    CHECK (
        (disposition = 'possibly_dispatched' AND outcome = 'unknown') OR
        (disposition = 'not_dispatched' AND outcome = 'unknown') OR
        (disposition = 'dispatched' AND outcome IN ('succeeded', 'failed', 'cancelled'))
    )
);

CREATE TABLE dispatch_current (
    operation_id text PRIMARY KEY,
    revision bigint NOT NULL,
    FOREIGN KEY (operation_id, revision) REFERENCES dispatch_revision(operation_id, revision)
);

CREATE TABLE dispatch_observation (
    observation_id text PRIMARY KEY,
    operation_id text NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    observed_disposition text NOT NULL,
    observed_outcome text NOT NULL
);

CREATE TABLE external_idempotency_contract (
    contract_id text PRIMARY KEY,
    operation_id text NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    UNIQUE (operation_id, payload_digest)
);

CREATE FUNCTION reject_harness_fact_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'harness facts are immutable';
END;
$$;

CREATE FUNCTION enforce_current_successor() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' OR NEW.operation_id <> OLD.operation_id OR NEW.revision <> OLD.revision + 1 THEN
        RAISE EXCEPTION 'dispatch current requires one exact successor';
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION enforce_source_current_successor() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' OR NEW.source_id <> OLD.source_id OR NEW.revision <> OLD.revision + 1 THEN
        RAISE EXCEPTION 'source current requires one exact successor';
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION retry_allowed(request_operation text, request_payload text, request_contract text)
RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT CASE
        WHEN r.disposition = 'not_dispatched' THEN true
        WHEN request_contract IS NOT NULL AND EXISTS (
            SELECT 1 FROM external_idempotency_contract e
            WHERE e.contract_id = request_contract
              AND e.operation_id = request_operation
              AND e.payload_digest = request_payload
        ) THEN true
        ELSE false
    END
    FROM dispatch_current c
    JOIN dispatch_revision r USING (operation_id, revision)
    WHERE c.operation_id = request_operation AND r.payload_digest = request_payload;
$$;

CREATE FUNCTION process_message(
    request_attempt text,
    request_message text,
    request_payload text
) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE
    existing_digest text;
    existing_receipt text;
    source_identity text := 'consumer-' || request_message;
BEGIN
    PERFORM 1 FROM inbox_attempt
    WHERE attempt_id = request_attempt
      AND message_id = request_message
      AND payload_digest = request_payload;
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE = 'P1002', MESSAGE = 'processing attempt identity conflict';
    END IF;
    SELECT payload_digest, receipt_id INTO existing_digest, existing_receipt
    FROM consumer_receipt WHERE message_id = request_message;
    IF FOUND THEN
        IF existing_digest <> request_payload THEN
            RAISE EXCEPTION USING ERRCODE = 'P1001', MESSAGE = 'message payload conflict';
        END IF;
        RETURN existing_receipt;
    END IF;
    BEGIN
        INSERT INTO consumer_receipt VALUES
            (request_message, request_payload, request_attempt, 'receipt-' || request_message);
        INSERT INTO consumer_state VALUES
            ('state-' || request_message, 1, request_payload);
        INSERT INTO consumer_watermark VALUES (request_message, request_message);
        INSERT INTO synthetic_effect VALUES (request_message, 1);
        INSERT INTO source_revision VALUES (source_identity, 1, request_payload);
        INSERT INTO source_current VALUES (source_identity, 1);
        INSERT INTO outbox_entry VALUES
            ('generated-' || request_message, 'generated-message-' || request_message,
             source_identity, 1, request_payload);
        RETURN 'receipt-' || request_message;
    EXCEPTION WHEN unique_violation THEN
        SELECT payload_digest, receipt_id INTO existing_digest, existing_receipt
        FROM consumer_receipt WHERE message_id = request_message;
        IF FOUND AND existing_digest = request_payload THEN
            RETURN existing_receipt;
        END IF;
        RAISE;
    END;
END;
$$;

CREATE TRIGGER source_revision_immutable BEFORE UPDATE OR DELETE ON source_revision
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER outbox_entry_immutable BEFORE UPDATE OR DELETE ON outbox_entry
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER inbox_attempt_immutable BEFORE UPDATE OR DELETE ON inbox_attempt
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER consumer_receipt_immutable BEFORE UPDATE OR DELETE ON consumer_receipt
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER consumer_state_immutable BEFORE UPDATE OR DELETE ON consumer_state
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER consumer_watermark_immutable BEFORE UPDATE OR DELETE ON consumer_watermark
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER synthetic_effect_immutable BEFORE UPDATE OR DELETE ON synthetic_effect
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER dispatch_revision_immutable BEFORE UPDATE OR DELETE ON dispatch_revision
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER dispatch_observation_immutable BEFORE UPDATE OR DELETE ON dispatch_observation
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER idempotency_contract_immutable BEFORE UPDATE OR DELETE ON external_idempotency_contract
    FOR EACH ROW EXECUTE FUNCTION reject_harness_fact_mutation();
CREATE TRIGGER dispatch_current_successor BEFORE UPDATE OR DELETE ON dispatch_current
    FOR EACH ROW EXECUTE FUNCTION enforce_current_successor();
CREATE TRIGGER source_current_successor BEFORE UPDATE OR DELETE ON source_current
    FOR EACH ROW EXECUTE FUNCTION enforce_source_current_successor();
