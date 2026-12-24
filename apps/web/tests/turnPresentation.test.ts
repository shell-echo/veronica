import test from 'node:test';
import assert from 'node:assert/strict';
import { attachPlan, extractPlanFromSteps, groupConversationMessages, type ExecutionStepItem, type TurnPlanState } from '../lib/workspace/toolPresentation.ts';
import { startUsage, advanceUsage } from '../lib/workspace/contextInsights.ts';
import { stopSteps, withInterruptions, type InterruptedTurn } from '../lib/workspace/turnPresentation.ts';

function attempt(id: string, session: string, leaf: string | null): InterruptedTurn {
  return {
    id, kind: 'interrupted', prompt: 'same request', partial: '', notice: 'stopped', steps: [],
    usage: advanceUsage(startUsage(session, leaf), 'error', {}),
  };
}

test('failed turns survive a history refresh and stay before the next retry without altering history', () => {
  const first = attempt('first', 'one', null);
  const second = attempt('second', 'one', 'answer');
  const attempts = [first, attempt('private', 'two', null), second, attempt('sibling', 'one', 'another-branch')];
  assert.deepEqual(withInterruptions([], [], 'one', attempts), [first]);
  const messages = [
    {role:'user', content:'same request', entry_id:'request'},
    {role:'assistant', content:'result', entry_id:'answer'},
    {role:'user', content:'same request', entry_id:'retry'},
  ];
  const grouped = groupConversationMessages(messages, 'en');
  assert.deepEqual(withInterruptions(grouped, messages, 'one', attempts), [first, grouped[0], grouped[1], second, grouped[2]]);
  assert.equal(grouped.length, 3);
  assert.equal(messages.length, 3);
});

test('interrupted turns are strictly isolated by tenant/principal owner', () => {
  const aliceAttempt: InterruptedTurn = { ...attempt('a1', 'shared-sess', null), owner: 'acme:alice' };
  const bobAttempt: InterruptedTurn = { ...attempt('b1', 'shared-sess', null), owner: 'acme:bob' };
  assert.deepEqual(withInterruptions([], [], 'shared-sess', [aliceAttempt, bobAttempt], 'acme:alice'), [aliceAttempt]);
  assert.deepEqual(withInterruptions([], [], 'shared-sess', [aliceAttempt, bobAttempt], 'other:alice'), []);
});

const python: ExecutionStepItem = {id:'a',toolName:'sandbox_python',status:'success',argsPreview:'',summary:'42'};
const plan: TurnPlanState = {goal:'review',steps:[{id:'s',title:'read',status:'pending'}]};
test('two plan snapshots stay next to their own results and never replace earlier history', () => {
  const update = { ...python, id:'p', toolName:'update_plan', rawPayload:{truncated:true} };
  const first = attachPlan([python, update], plan, 'en');
  const revised = { ...plan, goal:'review again', revision:2 };
  const next = attachPlan([...first, {...python,id:'b'}, {...update,id:'q'}], revised, 'en');
  assert.deepEqual(next.map(s=>s.plan?.goal ?? s.id), ['a','review','b','review again']);
  assert.deepEqual(attachPlan([python], plan, 'en').map(s=>s.toolName), ['sandbox_python', 'update_plan']);
  assert.equal(first.length, 2);
  // Parallel tool batch: update_plan followed by another tool still pairs in place without duplicating plan card
  const parallel = attachPlan([update, python], plan, 'en');
  assert.equal(parallel.length, 2);
  assert.equal(parallel[0].plan?.goal, 'review');
  assert.equal(parallel[1].id, 'a');
});

test('replayed tools retain each plan at its original chronological position', () => {
  const items = groupConversationMessages([
    {role:'user', content:'review'},
    {role:'assistant',content:'',tool_calls:[{name:'sandbox_python',call_id:'a'},{name:'update_plan',call_id:'p'},{name:'web_search',call_id:'c'}]},
    {role:'tool',content:'{}',tool_call_id:'a'},
    {role:'tool',content:JSON.stringify({plan}),tool_call_id:'p'},
    {role:'tool',content:'{}',tool_call_id:'c'},
  ], 'en');
  assert.deepEqual(items.flatMap(item=>item.kind==='assistant_turn' ? item.steps.map(step=>extractPlanFromSteps([step])?.goal ?? step.id) : []),['a','review','c']);
});

test('interrupting an active tool stops its spinner without changing completed or failed steps', () => {
  const pending = {...python,id:'b',status:'running' as const,summary:''};
  const failed = {...python,id:'c',status:'error' as const,summary:'failed'};
  assert.deepEqual(stopSteps([python,pending,failed], 'stopped'), [python,{...pending,status:'error',summary:'stopped'},failed]);
  assert.equal(pending.status,'running');
});
