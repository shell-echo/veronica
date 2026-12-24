import test from 'node:test';
import assert from 'node:assert/strict';
import { assistantOutput, presentMessage } from '../lib/workspace/assistantOutput.ts';

const sample = '\n\n<｜｜DSML｜｜ calls>\n<｜｜DSML｜｜ invoke name="update_plan">\n<｜｜DSML｜｜ parameter name="plan" string="true">1) 查询行情\\n2) 汇总</｜｜DSML｜｜ parameter>\n</｜｜DSML｜｜ invoke>\n</｜｜DSML｜｜ calls>';

test('no SSE prefix of a raw call exposes markup or arguments', () => {
  for (const raw of [sample, sample.replaceAll('｜','|').replaceAll(' calls','function_calls'), sample.trim().split('\n').slice(1).join('\n')]) {
    for (let i=0; i<=raw.length; i++) {
      assert.equal(assistantOutput('说明。'+raw.slice(0,i), true).text.trim(), '说明。');
    }
    assert.equal(assistantOutput(raw).invalid, true);
  }
});

test('history replaces a non-executed call but keeps identifiers, user input, and real tool events', () => {
  const msg = {role:'assistant', content:sample, entry_id:'one', tool_calls:[]};
  const shown = presentMessage(msg, '未执行');
  assert.deepEqual(shown, {...msg, content:'未执行', unexecutedCall:true});
  assert.equal(presentMessage(shown,'未执行'),shown);
  for (const role of ['tool','user']) {
    const other = {...msg,role};
    assert.equal(presentMessage(other,'未执行'),other);
  }
  assert.equal(assistantOutput('说明。'+sample.slice(0,-80)).text,'说明。');
});

test('ordinary text, code samples and near matches remain intact', () => {
  for (const text of ['1 < 2', 'DSML', '<||DSML|| callsign>', '<div>literal</div>', '`<||DSML|| calls>`', '~~~xml\n'+sample+'\n~~~','```\n'+sample+'\n```']) {
    assert.deepEqual(assistantOutput(text), {text, invalid:false});
  }
});

test('a truncated DSML tag is still an unexecuted request after the stream ends', () => {
  for (const suffix of ['<｜｜DSML｜｜ inv', '<｜｜DSML｜｜ inv ', '<｜｜DSML｜｜ inv\r\n','<||DSML||function_ca','</｜｜DSML｜｜','<||DSML|| p']) {
    assert.deepEqual(assistantOutput('说明。'+suffix), {text:'说明。',invalid:true});
    assert.equal(presentMessage({role:'assistant',content:suffix},'未执行').content,'未执行');
  }
  assert.equal(assistantOutput('<||DSML|| invoice>').invalid,false);
});

test('prose before an unexecuted call is separate from the warning and preserved for copy', () => {
  const original = { role: 'assistant', content: '先核对输入。' + sample };
  const shown = presentMessage(original, '未执行');
  assert.deepEqual(shown, {
    role: 'assistant', content: '先核对输入。\n\n未执行', proseBeforeCall: '先核对输入。', unexecutedCall: true,
  });
  assert.equal(presentMessage(shown, '未执行'), shown);
});
