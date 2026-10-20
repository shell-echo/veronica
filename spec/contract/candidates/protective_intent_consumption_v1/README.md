# Protective intent Inbox consumption candidate

The [plan](../../../../plans/CT101_PROTECTIVE_INTENT_INBOX_CONSUMPTION.md) governs
this finite unissued profile. Complete CT100 raw replay transfers the sole actual
CT30 owner. Only mapped-entry receive/consume are admitted. Inbox attempts require
independent protected delivery and destination guards; consuming owner separately
commits the destination state, final receipt and source watermark atomically.

The consumer value is recomputed from complete source commitments, material,
mapping, Outbox and own inputs. Its fixed semantic plan has expected absence and
no forward Outbox. Publication acknowledgement knowledge is not a permission;
unknown acknowledgement may coexist with independently protected delivery. Native
historical final resolution gives no new effect or grant and appends no event.

Twenty-two complete segments retain eighteen raw source components, full material/
mapping, all mutable native state and own control, within16MiB plus equal seals.
Eight new events at most; original source/native limits stay unchanged. Full raw
recovery, detached views and both staged fault windows retain native semantics.
See [encoding](ENCODING.md) for private representations.

Run `python3 -I -S -B spec/contract/candidates/protective_intent_consumption_v1/run.py tests`
with existing admitted tools. Sources/guards/delivery observations are protected
premises in serial memory. Protocol consumption is not full Run/client projection,
real delivery proof, physical owner fencing, completed suspension, durable storage,
issued Contract, Application or platform Gate.
