# 当前候选资产范围盘点

[收口板](CONTRACT_CLOSEOUT.md) · [审计计划](../CT140_CONTRACT_CLOSEOUT_AND_APPLICATION_ENTRY.md) ·
[C1声明](CONTRACT_DECLARATION.md) · [逐项处置](CANDIDATE_DISPOSITION.md)

本次读取当前110个候选目录的README及实际代码入口，逐目录恰好一次归入12个主审计族。
这是目录级库存与导航，不是正式Contract成员选择、atomic义务清单、Conformance或
成熟度证据。交叉领域组件在此只归一个主族以防重复计数；事实owner、Kernel分类及
其他语义仍完全服从accepted Blueprint和实际源，不能由这里的归组改变。

每项均保持unissued候选性质；它原有测试只在原片及原代码范围有效。本次不重跑这些
组件，也不把其r26/r27/r28输入自动重标为r29。C1现已逐项选择55改编／46归并／7验证
参考／2排除，具体理由、目标和实际旧输入入口见处置表；C4实际迁移／C5发行闭包仍
开放。当前110不是最终Contract应有110成员的决定。
CT56旧assembly只装配CT01–55的55目录／457文件；另外55目录没有自动纳入，含CT56
自身与之后的独立候选。每行README和代码入口可定位声明范围，但不代表逐字段全审。
新增/删除目录或调整首版声明范围时，必须先更新C1的范围裁决，不通过增目录改变分母。

| 主审计族 | 当前目录数 |
|---|---:|
| F00 | 6 |
| F01 | 37 |
| F02 | 5 |
| F03 | 4 |
| F04 | 5 |
| F05 | 4 |
| F06 | 4 |
| F07 | 18 |
| F08 | 13 |
| F09 | 3 |
| F10 | 6 |
| F11 | 5 |
| 合计 | 110 |

## F00

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 001 | [applicability_v1](../../spec/contract/candidates/applicability_v1/README.md)：CT05 applicability and portability foundation | [validate_applicability.py](../../spec/contract/candidates/applicability_v1/validate_applicability.py) |
| 002 | [composition_v1](../../spec/contract/candidates/composition_v1/README.md)：CT04 fact ownership and observation candidate | [validate_composition.py](../../spec/contract/candidates/composition_v1/validate_composition.py) |
| 003 | [foundation_bridge_v1](../../spec/contract/candidates/foundation_bridge_v1/README.md)：CT57 r27 foundation compatibility bridge | [validate_bridge.py](../../spec/contract/candidates/foundation_bridge_v1/validate_bridge.py)、[validate_trace.py](../../spec/contract/candidates/foundation_bridge_v1/validate_trace.py) |
| 004 | [identity_v1](../../spec/contract/candidates/identity_v1/README.md)：CT01 identity and reference candidate | [validate.py](../../spec/contract/candidates/identity_v1/validate.py) |
| 005 | [lineage_v1](../../spec/contract/candidates/lineage_v1/README.md)：CT02 lineage, scope and actor candidate | [validate_lineage.py](../../spec/contract/candidates/lineage_v1/validate_lineage.py) |
| 006 | [surface_v1](../../spec/contract/candidates/surface_v1/README.md)：CT03 surface and admission boundary candidate | [validate_surface.py](../../spec/contract/candidates/surface_v1/validate_surface.py) |

## F01

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 007 | [child_result_consumption_v1](../../spec/contract/candidates/child_result_consumption_v1/README.md)：Direct-child actual result-source candidate | [validate_child_result.py](../../spec/contract/candidates/child_result_consumption_v1/validate_child_result.py) |
| 008 | [context_guard_v1](../../spec/contract/candidates/context_guard_v1/README.md)：Context current safety and guarded reads | [validate_context_guard.py](../../spec/contract/candidates/context_guard_v1/validate_context_guard.py) |
| 009 | [context_revision_issuance_v1](../../spec/contract/candidates/context_revision_issuance_v1/README.md)：History-backed Context revision — unissued finite candidate | [validate_context_revision.py](../../spec/contract/candidates/context_revision_issuance_v1/validate_context_revision.py) |
| 010 | [context_v1](../../spec/contract/candidates/context_v1/README.md)：CT07 Context, Workspace and observation candidate | [validate_context.py](../../spec/contract/candidates/context_v1/validate_context.py) |
| 011 | [conversation_governance_v1](../../spec/contract/candidates/conversation_governance_v1/README.md)：CT59 Conversation and Memory governance consumption | [validate_governance.py](../../spec/contract/candidates/conversation_governance_v1/validate_governance.py) |
| 012 | [conversation_v1](../../spec/contract/candidates/conversation_v1/README.md)：CT08 Conversation, Memory and F01 composition | [validate_conversation.py](../../spec/contract/candidates/conversation_v1/validate_conversation.py) |
| 013 | [execution_authority_v1](../../spec/contract/candidates/execution_authority_v1/README.md)：CT58 non-creation execution authority consumption | [validate_consumption.py](../../spec/contract/candidates/execution_authority_v1/validate_consumption.py) |
| 014 | [execution_completion_v1](../../spec/contract/candidates/execution_completion_v1/README.md)：Execution completion settlement profile | [validate_settlement.py](../../spec/contract/candidates/execution_completion_v1/validate_settlement.py) |
| 015 | [execution_matrix_trace_v1](../../spec/contract/candidates/execution_matrix_trace_v1/README.md)：CT75 closed execution matrix trace | [validate_trace.py](../../spec/contract/candidates/execution_matrix_trace_v1/validate_trace.py) |
| 016 | [execution_publication_v1](../../spec/contract/candidates/execution_publication_v1/README.md)：Execution publication and client reconnect | [validate_execution_publication.py](../../spec/contract/candidates/execution_publication_v1/validate_execution_publication.py) |
| 017 | [execution_recovery_v1](../../spec/contract/candidates/execution_recovery_v1/README.md)：Current recovery consumption and BP01 continuation (CT64) | [validate_continuation.py](../../spec/contract/candidates/execution_recovery_v1/validate_continuation.py) |
| 018 | [execution_result_consumption_v1](../../spec/contract/candidates/execution_result_consumption_v1/README.md)：CT77 finite current result-source consumption | [validate_result_consumption.py](../../spec/contract/candidates/execution_result_consumption_v1/validate_result_consumption.py) |
| 019 | [execution_terminal_trace_v1](../../spec/contract/candidates/execution_terminal_trace_v1/README.md)：CT76 selected terminal consumer predicates | [validate_terminal.py](../../spec/contract/candidates/execution_terminal_trace_v1/validate_terminal.py) |
| 020 | [execution_v1](../../spec/contract/candidates/execution_v1/README.md)：Execution-state reference candidate | [validate_execution.py](../../spec/contract/candidates/execution_v1/validate_execution.py) |
| 021 | [full_run_observation_v1](../../spec/contract/candidates/full_run_observation_v1/README.md)：Complete bundle-native Run observation — unissued finite candidate | [validate_full_run_observation.py](../../spec/contract/candidates/full_run_observation_v1/validate_full_run_observation.py) |
| 022 | [history_cut_issuance_v1](../../spec/contract/candidates/history_cut_issuance_v1/README.md)：History cut issuance and guarded consumption — unissued finite candidate | [validate_history_cut.py](../../spec/contract/candidates/history_cut_issuance_v1/validate_history_cut.py) |
| 023 | [joint_tree_result_observation_v1](../../spec/contract/candidates/joint_tree_result_observation_v1/README.md)：Joint closed tree result observation — unissued finite candidate | [validate_joint_tree_result_observation.py](../../spec/contract/candidates/joint_tree_result_observation_v1/validate_joint_tree_result_observation.py) |
| 024 | [parent_context_binding_v1](../../spec/contract/candidates/parent_context_binding_v1/README.md)：Issued Context bound to a new parent continuation — unissued finite candidate | [validate_context_binding.py](../../spec/contract/candidates/parent_context_binding_v1/validate_context_binding.py) |
| 025 | [parent_joint_source_binding_v1](../../spec/contract/candidates/parent_joint_source_binding_v1/README.md)：Finite joint Context and Workspace source binding | [validate_joint_binding.py](../../spec/contract/candidates/parent_joint_source_binding_v1/validate_joint_binding.py) |
| 026 | [parent_own_result_v1](../../spec/contract/candidates/parent_own_result_v1/README.md)：Parent-owned current result after continuation — unissued candidate | [validate_parent_result.py](../../spec/contract/candidates/parent_own_result_v1/validate_parent_result.py) |
| 027 | [parent_resource_fencing_v1](../../spec/contract/candidates/parent_resource_fencing_v1/README.md)：Parent Resource fencing, finite unissued profile | [validate_resource_fencing.py](../../spec/contract/candidates/parent_resource_fencing_v1/validate_resource_fencing.py) |
| 028 | [parent_result_continuation_v1](../../spec/contract/candidates/parent_result_continuation_v1/README.md)：Current child result and parent continuation candidate | [validate_parent_continuation.py](../../spec/contract/candidates/parent_result_continuation_v1/validate_parent_continuation.py) |
| 029 | [parent_revocation_suspension_v1](../../spec/contract/candidates/parent_revocation_suspension_v1/README.md)：Finite Resource revocation to parent protective suspension | [validate_suspension.py](../../spec/contract/candidates/parent_revocation_suspension_v1/validate_suspension.py) |
| 030 | [parent_terminal_continuation_v1](../../spec/contract/candidates/parent_terminal_continuation_v1/README.md)：Failed/cancelled child result and parent continuation candidate | [validate_parent_terminal.py](../../spec/contract/candidates/parent_terminal_continuation_v1/validate_parent_terminal.py) |
| 031 | [parent_workspace_binding_v1](../../spec/contract/candidates/parent_workspace_binding_v1/README.md)：New parent Workspace binding — unissued finite candidate | [validate_workspace_binding.py](../../spec/contract/candidates/parent_workspace_binding_v1/validate_workspace_binding.py) |
| 032 | [protective_intent_v1](../../spec/contract/candidates/protective_intent_v1/README.md)：Unified protective intent lifecycle candidate | [validate_intent.py](../../spec/contract/candidates/protective_intent_v1/validate_intent.py) |
| 033 | [result_cut_resolution_v1](../../spec/contract/candidates/result_cut_resolution_v1/README.md)：Committed result-cut provenance — unissued finite candidate | [validate_result_cut.py](../../spec/contract/candidates/result_cut_resolution_v1/validate_result_cut.py) |
| 034 | [result_observation_v1](../../spec/contract/candidates/result_observation_v1/README.md)：Actual root-result WorkOrder publication and reconnect candidate | [validate_result_observation.py](../../spec/contract/candidates/result_observation_v1/validate_result_observation.py) |
| 035 | [tree_observation_v1](../../spec/contract/candidates/tree_observation_v1/README.md)：Fixed-tree observation v1 — unissued finite candidate | [validate_tree_observation.py](../../spec/contract/candidates/tree_observation_v1/validate_tree_observation.py) |
| 036 | [tree_result_observation_v1](../../spec/contract/candidates/tree_result_observation_v1/README.md)：Fixed-tree result close and WorkOrder observation | [validate_tree_result_observation.py](../../spec/contract/candidates/tree_result_observation_v1/validate_tree_result_observation.py) |
| 037 | [tree_workorder_result_v1](../../spec/contract/candidates/tree_workorder_result_v1/README.md)：Current WorkOrder root-result propagation with one closed child | [validate_tree_workorder_result.py](../../spec/contract/candidates/tree_workorder_result_v1/validate_tree_workorder_result.py) |
| 038 | [workorder_observation_v1](../../spec/contract/candidates/workorder_observation_v1/README.md)：WorkOrder observation v1 — unissued finite candidate | [validate_workorder_observation.py](../../spec/contract/candidates/workorder_observation_v1/validate_workorder_observation.py) |
| 039 | [workorder_result_consumption_v1](../../spec/contract/candidates/workorder_result_consumption_v1/README.md)：CT78 finite current root-result propagation to WorkOrder | [validate_workorder_result.py](../../spec/contract/candidates/workorder_result_consumption_v1/validate_workorder_result.py) |
| 040 | [workspace_active_v1](../../spec/contract/candidates/workspace_active_v1/README.md)：Workspace active assignment | [validate_active.py](../../spec/contract/candidates/workspace_active_v1/validate_active.py) |
| 041 | [workspace_boundary_v1](../../spec/contract/candidates/workspace_boundary_v1/README.md)：Protected Context merge reference boundary | [validate_boundary.py](../../spec/contract/candidates/workspace_boundary_v1/validate_boundary.py) |
| 042 | [workspace_pending_v1](../../spec/contract/candidates/workspace_pending_v1/README.md)：Initial Workspace writer pending assignment | [validate_pending.py](../../spec/contract/candidates/workspace_pending_v1/validate_pending.py) |
| 043 | [workspace_work_v1](../../spec/contract/candidates/workspace_work_v1/README.md)：Execution one-use Workspace work admission | [validate_work.py](../../spec/contract/candidates/workspace_work_v1/validate_work.py) |

## F02

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 044 | [artifact_v1](../../spec/contract/candidates/artifact_v1/README.md)：CT11 finite Artifact candidate | [validate_artifact.py](../../spec/contract/candidates/artifact_v1/validate_artifact.py) |
| 045 | [capability_v1](../../spec/contract/candidates/capability_v1/README.md)：CT09 Capability identity and checkpoints | [validate_capability.py](../../spec/contract/candidates/capability_v1/validate_capability.py) |
| 046 | [provider_v1](../../spec/contract/candidates/provider_v1/README.md)：CT10 Provider references and lifecycle consumption | [validate_provider.py](../../spec/contract/candidates/provider_v1/validate_provider.py) |
| 047 | [skill_v1](../../spec/contract/candidates/skill_v1/README.md)：Skill content finite Contract candidate | [validate_skill.py](../../spec/contract/candidates/skill_v1/validate_skill.py) |
| 048 | [transformation_v1](../../spec/contract/candidates/transformation_v1/README.md)：Transformation finite Contract candidate | [validate_transformation.py](../../spec/contract/candidates/transformation_v1/validate_transformation.py) |

## F03

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 049 | [admission_v1](../../spec/contract/candidates/admission_v1/README.md)：Commercial projection and admission finite candidate | [validate_admission.py](../../spec/contract/candidates/admission_v1/validate_admission.py) |
| 050 | [approval_v1](../../spec/contract/candidates/approval_v1/README.md)：Approval use and reduction-only control | [validate_approval.py](../../spec/contract/candidates/approval_v1/validate_approval.py) |
| 051 | [authorization_v1](../../spec/contract/candidates/authorization_v1/README.md)：Reduction-only grants and operation authorization | [validate_authorization.py](../../spec/contract/candidates/authorization_v1/validate_authorization.py) |
| 052 | [credential_v1](../../spec/contract/candidates/credential_v1/README.md)：Credential grants and material release | [validate_credential.py](../../spec/contract/candidates/credential_v1/validate_credential.py) |

## F04

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 053 | [budget_v1](../../spec/contract/candidates/budget_v1/README.md)：Budget authorization and ledger — unissued partial candidate | [validate_budget.py](../../spec/contract/candidates/budget_v1/validate_budget.py) |
| 054 | [semantic_usage_consumption_v1](../../spec/contract/candidates/semantic_usage_consumption_v1/README.md)：CT66 semantic provenance and independent usage | [validate_semantic_usage.py](../../spec/contract/candidates/semantic_usage_consumption_v1/validate_semantic_usage.py) |
| 055 | [settlement_v1](../../spec/contract/candidates/settlement_v1/README.md)：Settlement — unissued partial candidate | [validate_settlement.py](../../spec/contract/candidates/settlement_v1/validate_settlement.py) |
| 056 | [usage_adjustment_v1](../../spec/contract/candidates/usage_adjustment_v1/README.md)：Usage correction, reversal and late originals | [validate_adjustment.py](../../spec/contract/candidates/usage_adjustment_v1/validate_adjustment.py) |
| 057 | [usage_v1](../../spec/contract/candidates/usage_v1/README.md)：Technical usage recognition and Entry application | [validate_usage.py](../../spec/contract/candidates/usage_v1/validate_usage.py) |

## F05

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 058 | [data_handling_v1](../../spec/contract/candidates/data_handling_v1/README.md)：Data classification and handling — unissued partial candidate | [validate_data_handling.py](../../spec/contract/candidates/data_handling_v1/validate_data_handling.py) |
| 059 | [export_v1](../../spec/contract/candidates/export_v1/README.md)：CT25 finite redaction and export candidate | [validate_export.py](../../spec/contract/candidates/export_v1/validate_export.py) |
| 060 | [lifecycle_v1](../../spec/contract/candidates/lifecycle_v1/README.md)：Retention, hold and deletion — unissued partial candidate | [validate_lifecycle.py](../../spec/contract/candidates/lifecycle_v1/validate_lifecycle.py) |
| 061 | [privacy_v1](../../spec/contract/candidates/privacy_v1/README.md)：Consent and privacy — unissued partial candidate | [validate_privacy.py](../../spec/contract/candidates/privacy_v1/validate_privacy.py) |

## F06

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 062 | [artifact_scan_v1](../../spec/contract/candidates/artifact_scan_v1/README.md)：CT29 finite Artifact-scan candidate | [validate_artifact_scan.py](../../spec/contract/candidates/artifact_scan_v1/validate_artifact_scan.py) |
| 063 | [content_safety_v1](../../spec/contract/candidates/content_safety_v1/README.md)：CT26 finite content-safety candidate | [validate_content_safety.py](../../spec/contract/candidates/content_safety_v1/validate_content_safety.py) |
| 064 | [interpretation_safety_v1](../../spec/contract/candidates/interpretation_safety_v1/README.md)：CT27 finite interpretation-safety candidate | [validate_interpretation_safety.py](../../spec/contract/candidates/interpretation_safety_v1/validate_interpretation_safety.py) |
| 065 | [skill_safety_v1](../../spec/contract/candidates/skill_safety_v1/README.md)：CT28 finite Skill-safety candidate | [validate_skill_safety.py](../../spec/contract/candidates/skill_safety_v1/validate_skill_safety.py) |

## F07

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 066 | [accounting_application_v1](../../spec/contract/candidates/accounting_application_v1/README.md)：CT31 accounting application candidate | [validate_accounting_application.py](../../spec/contract/candidates/accounting_application_v1/validate_accounting_application.py) |
| 067 | [capacity_v1](../../spec/contract/candidates/capacity_v1/README.md)：Capacity reservation candidate (CT35) | [validate_capacity.py](../../spec/contract/candidates/capacity_v1/validate_capacity.py) |
| 068 | [cleanup_dispatch_v1](../../spec/contract/candidates/cleanup_dispatch_v1/README.md)：Finite cleanup Dispatch Reliability attempt knowledge | [validate_dispatch.py](../../spec/contract/candidates/cleanup_dispatch_v1/validate_dispatch.py) |
| 069 | [cleanup_endpoint_v1](../../spec/contract/candidates/cleanup_endpoint_v1/README.md)：Finite cleanup endpoint acceptance model | [validate_endpoint.py](../../spec/contract/candidates/cleanup_endpoint_v1/validate_endpoint.py) |
| 070 | [completion_publication_v1](../../spec/contract/candidates/completion_publication_v1/README.md)：Context completion publication and Inbox reception | [validate_completion.py](../../spec/contract/candidates/completion_publication_v1/validate_completion.py) |
| 071 | [dispatch_v1](../../spec/contract/candidates/dispatch_v1/README.md)：Dispatch knowledge candidate (CT32) | [validate_dispatch.py](../../spec/contract/candidates/dispatch_v1/validate_dispatch.py) |
| 072 | [observability_v1](../../spec/contract/candidates/observability_v1/README.md)：CT37 vendor-neutral observability candidate | [validate_observability.py](../../spec/contract/candidates/observability_v1/validate_observability.py) |
| 073 | [operability_v1](../../spec/contract/candidates/operability_v1/README.md)：Platform events and operability candidate (CT36) | [validate_operability.py](../../spec/contract/candidates/operability_v1/validate_operability.py) |
| 074 | [provider_convergence_v1](../../spec/contract/candidates/provider_convergence_v1/README.md)：Provider convergence candidate (CT34) | [validate_provider_convergence.py](../../spec/contract/candidates/provider_convergence_v1/validate_provider_convergence.py) |
| 075 | [publication_v1](../../spec/contract/candidates/publication_v1/README.md)：CT30 Publication and Inbox candidate | [validate_publication.py](../../spec/contract/candidates/publication_v1/validate_publication.py) |
| 076 | [recovery_bridge_v1](../../spec/contract/candidates/recovery_bridge_v1/README.md)：Current migration recovery bridge (CT62) | [validate_recovery_bridge.py](../../spec/contract/candidates/recovery_bridge_v1/validate_recovery_bridge.py) |
| 077 | [reliability_v1](../../spec/contract/candidates/reliability_v1/README.md)：ReliabilityProfile finite candidate | [validate_reliability.py](../../spec/contract/candidates/reliability_v1/validate_reliability.py) |
| 078 | [resource_completion_v1](../../spec/contract/candidates/resource_completion_v1/README.md)：BP04 completion, cleanup Binding and separate execution admission | [validate_completion.py](../../spec/contract/candidates/resource_completion_v1/validate_completion.py) |
| 079 | [resource_handoff_v1](../../spec/contract/candidates/resource_handoff_v1/README.md)：Actual Resource Lifecycle handoff and Provider migration (CT63) | [validate_handoff.py](../../spec/contract/candidates/resource_handoff_v1/validate_handoff.py) |
| 080 | [resource_lifecycle_v1](../../spec/contract/candidates/resource_lifecycle_v1/README.md)：Resource lifecycle candidate (CT33) | [validate_resource_lifecycle.py](../../spec/contract/candidates/resource_lifecycle_v1/validate_resource_lifecycle.py) |
| 081 | [workspace_allocation_v1](../../spec/contract/candidates/workspace_allocation_v1/README.md)：Workspace pending allocation and holder Binding | [validate_allocation.py](../../spec/contract/candidates/workspace_allocation_v1/validate_allocation.py) |
| 082 | [workspace_resource_scope_v1](../../spec/contract/candidates/workspace_resource_scope_v1/README.md)：Workspace resource-use scope and planned predecessor | [validate_workspace_scope.py](../../spec/contract/candidates/workspace_resource_scope_v1/validate_workspace_scope.py) |
| 083 | [workspace_use_v1](../../spec/contract/candidates/workspace_use_v1/README.md)：Workspace one-use Lease admission | [validate_use.py](../../spec/contract/candidates/workspace_use_v1/validate_use.py) |

## F08

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 084 | [capability_completion_v1](../../spec/contract/candidates/capability_completion_v1/README.md)：CT43 Capability semantic completion candidate | [validate_capability_completion.py](../../spec/contract/candidates/capability_completion_v1/validate_capability_completion.py) |
| 085 | [formal_activation_graph_v1](../../spec/contract/candidates/formal_activation_graph_v1/README.md)：CT71 two-member dependency activation consumer | [run.py](../../spec/contract/candidates/formal_activation_graph_v1/run.py) |
| 086 | [formal_activation_set_consumption_v1](../../spec/contract/candidates/formal_activation_set_consumption_v1/README.md)：Current formal activation-set consumption candidate | [validate_formal_set.py](../../spec/contract/candidates/formal_activation_set_consumption_v1/validate_formal_set.py) |
| 087 | [formal_admission_consumption_v1](../../spec/contract/candidates/formal_admission_consumption_v1/README.md)：CT67 formal admission and current BP05 proof | [validate_formal_consumption.py](../../spec/contract/candidates/formal_admission_consumption_v1/validate_formal_consumption.py) |
| 088 | [formal_admission_v1](../../spec/contract/candidates/formal_admission_v1/README.md)：CT45 Formal admission and target set | [validate_formal_admission.py](../../spec/contract/candidates/formal_admission_v1/validate_formal_admission.py) |
| 089 | [formal_lifecycle_consumption_v1](../../spec/contract/candidates/formal_lifecycle_consumption_v1/README.md)：Current formal admission and lifecycle consumption | [validate_formal_lifecycle.py](../../spec/contract/candidates/formal_lifecycle_consumption_v1/validate_formal_lifecycle.py) |
| 090 | [module_lifecycle_v1](../../spec/contract/candidates/module_lifecycle_v1/README.md)：CT39 Module lifecycle candidate | [validate_module_lifecycle.py](../../spec/contract/candidates/module_lifecycle_v1/validate_module_lifecycle.py) |
| 091 | [offering_selection_v1](../../spec/contract/candidates/offering_selection_v1/README.md)：CT42 Offering and deterministic selection candidate | [validate_offering_selection.py](../../spec/contract/candidates/offering_selection_v1/validate_offering_selection.py) |
| 092 | [provider_lifecycle_v1](../../spec/contract/candidates/provider_lifecycle_v1/README.md)：CT40 Provider configuration and activation | [validate_provider_lifecycle.py](../../spec/contract/candidates/provider_lifecycle_v1/validate_provider_lifecycle.py) |
| 093 | [selection_consumption_v1](../../spec/contract/candidates/selection_consumption_v1/README.md)：CT65 selection consumption by Context and dispatch | [validate_selection_consumption.py](../../spec/contract/candidates/selection_consumption_v1/validate_selection_consumption.py) |
| 094 | [shared_evidence_group_v1](../../spec/contract/candidates/shared_evidence_group_v1/README.md)：CT73 shared evidence-policy group companion | [run.py](../../spec/contract/candidates/shared_evidence_group_v1/run.py) |
| 095 | [skill_lifecycle_v1](../../spec/contract/candidates/skill_lifecycle_v1/README.md)：CT41 Skill lifecycle and interoperability mapping | [validate_skill_lifecycle.py](../../spec/contract/candidates/skill_lifecycle_v1/validate_skill_lifecycle.py) |
| 096 | [test_qualification_v1](../../spec/contract/candidates/test_qualification_v1/README.md)：CT44 Restricted tests and qualification candidate | [validate_test_qualification.py](../../spec/contract/candidates/test_qualification_v1/validate_test_qualification.py) |

## F09

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 097 | [evaluation_v1](../../spec/contract/candidates/evaluation_v1/README.md)：CT48 post-freeze Evaluation candidate | [validate_evaluation.py](../../spec/contract/candidates/evaluation_v1/validate_evaluation.py) |
| 098 | [witness_applicability_v1](../../spec/contract/candidates/witness_applicability_v1/README.md)：Witness scenario and applicability candidate | [validate_witness_applicability.py](../../spec/contract/candidates/witness_applicability_v1/validate_witness_applicability.py) |
| 099 | [witness_execution_v1](../../spec/contract/candidates/witness_execution_v1/README.md)：CT47 Witness independence and execution candidate | [validate_witness_execution.py](../../spec/contract/candidates/witness_execution_v1/validate_witness_execution.py) |

## F10

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 100 | [contract_composition_v1](../../spec/contract/candidates/contract_composition_v1/README.md)：CT56 Contract artifact composition candidate | [validate_composition.py](../../spec/contract/candidates/contract_composition_v1/validate_composition.py) |
| 101 | [environment_v1](../../spec/contract/candidates/environment_v1/README.md)：CT50 assessment environment candidate | [validate_environment.py](../../spec/contract/candidates/environment_v1/validate_environment.py) |
| 102 | [evidence_v1](../../spec/contract/candidates/evidence_v1/README.md)：CT52 Evidence and trust candidate | [validate_evidence.py](../../spec/contract/candidates/evidence_v1/validate_evidence.py) |
| 103 | [gate_v1](../../spec/contract/candidates/gate_v1/README.md)：CT51 Gate definition, applicability and result candidate | [validate_gate.py](../../spec/contract/candidates/gate_v1/validate_gate.py) |
| 104 | [proof_history_capacity_v1](../../spec/contract/candidates/proof_history_capacity_v1/README.md)：CT74 complete proof-history carriage | [run.py](../../spec/contract/candidates/proof_history_capacity_v1/run.py) |
| 105 | [subject_v1](../../spec/contract/candidates/subject_v1/README.md)：CT49 typed subject content candidate | [validate_subject.py](../../spec/contract/candidates/subject_v1/validate_subject.py) |

## F11

| 序号 | 候选／原声明入口 | 当前实现入口 |
|---:|---|---|
| 106 | [compatibility_v1](../../spec/contract/candidates/compatibility_v1/README.md)：CT54 Compatibility and invalidation candidate | [validate_compatibility.py](../../spec/contract/candidates/compatibility_v1/validate_compatibility.py) |
| 107 | [freeze_v1](../../spec/contract/candidates/freeze_v1/README.md)：CT53 Kernel subject and freeze candidate | [validate_freeze.py](../../spec/contract/candidates/freeze_v1/validate_freeze.py) |
| 108 | [production_activation_consumption_v1](../../spec/contract/candidates/production_activation_consumption_v1/README.md)：Current nonempty formal activation to production consumption | [validate_production_activation.py](../../spec/contract/candidates/production_activation_consumption_v1/validate_production_activation.py) |
| 109 | [production_dependency_consumption_v1](../../spec/contract/candidates/production_dependency_consumption_v1/README.md)：CT72 dependency activation production composition | [validate_production_activation.py](../../spec/contract/candidates/production_dependency_consumption_v1/validate_production_activation.py) |
| 110 | [production_v1](../../spec/contract/candidates/production_v1/README.md)：CT55 deployment and production candidate | [validate_production.py](../../spec/contract/candidates/production_v1/validate_production.py) |
