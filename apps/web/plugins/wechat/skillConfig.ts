/**
 * WeChat Interactive Article skill prompt guidance and routing policy.
 *
 * Kept in a pure `.ts` module so both `plugin.tsx` and Node unit tests import the
 * exact same runtime contract without JSX compilation.
 */

import type { SkillRoutingHint } from '../registry.ts';
import { WECHAT_LIMITS } from './articleSchema.ts';

export const WECHAT_RECOMMENDED_BLOCK_RANGE = {
  min: 6,
  max: 10,
} as const;

export const WECHAT_TARGET_CHAR_RANGE = {
  min: 8_000,
  max: 15_000,
  hardCeiling: WECHAT_LIMITS.maxContentChars,
} as const;

/**
 * Respect the user's explicitly selected live model (e.g. `deepseek-chat`) instead of
 * forcing `AUTO_ROUTE_MODEL` + `fast_triage` which can hijack creation onto a local stub.
 */
export const WECHAT_SKILL_ROUTING_HINT: SkillRoutingHint = {
  preferAutoRoute: false,
};

export const WECHAT_OUTPUT_HINT = [
  '创作微信公众号互动推文时，先用 1-2 句简短中文说明构思，然后只输出一个 ```wechat-article 围栏的 JSONL 增量操作流，最后用 1 句引导后续精修。',
  '【严禁违规输出（零容忍）】',
  '- 仅允许输出 ```wechat-article 围栏内的 JSONL（每行一个合法 JSON 对象）。',
  '- 严禁输出任何裸 HTML、SVG、`<script>`、`<style>`、`on*` 事件处理器（如 `onclick`/`onload`/`onerror`）、外链 CSS/CDN 或外部图片 URL；禁止在 JSON 字符串中写入 HTML 标签或 `\\uXXXX` 转义。',
  '【篇幅与体量控制（确保单轮完整交付且不超 20,000 字符草稿红线）】',
  `- 整篇严格规划 ${WECHAT_RECOMMENDED_BLOCK_RANGE.min}–${WECHAT_RECOMMENDED_BLOCK_RANGE.max} 个高质感模块（覆盖用户指定的互动组件如 flip_card / expand_drawer / swipe_deck / quiz_card / svg_chart，不要无故堆砌过多模块），使编译后 HTML 稳定落在 ${WECHAT_TARGET_CHAR_RANGE.min.toLocaleString()}–${WECHAT_TARGET_CHAR_RANGE.max.toLocaleString()} 字符（严格低于 ${WECHAT_TARGET_CHAR_RANGE.hardCeiling.toLocaleString()} 字符微信草稿箱红线），避免触发超限或 token 截断。`,
  '- 文案精炼有杂志节奏：标题 <=32 字、作者 <=16 字、摘要 <=120 字；每段 60–140 字；flip_card 的 backBody / expand_drawer 的 expandedBody 控制在 120 字以内以保留原生 SMIL 点击动画；swipe_deck 建议 2–4 张卡、svg_chart 建议 2–4 项、quiz_card 建议 2–3 个选项（至少 1 个 isCorrect:true）。每行必须是严格合法的单行 JSON 对象，字段名与枚举值严格对齐下方协议。',
  '【JSONL 行协议（严格遵守）】',
  '1) 首行：{"op":"begin","schema":1,"articleId":"art_1","baseRevision":0,"theme":"editorial-indigo|minimal-paper|tech-obsidian|warm-magazine"}',
  '2) 元信息：{"op":"meta","title":"<=32字标题","author":"<=16字公众号名","digest":"<=120字摘要","issueLabel":"Vol.01"}',
  '3) 模块行（每行一个 {"op":"insert","id":"blk_唯一英文ID","type":...}）：',
  '   - hero: {"op":"insert","id":"blk_hero","type":"hero","kicker":"栏目","headline":"主标题","subtitle":"副标题","badge":"专题"}',
  '   - heading: {"op":"insert","id":"blk_h1","type":"heading","level":1,"number":"01","text":"章节标题","subtitle":"可选副标"}',
  '   - paragraph: {"op":"insert","id":"blk_p1","type":"paragraph","text":"正文段落","lead":true}',
  '   - callout: {"op":"insert","id":"blk_c1","type":"callout","tone":"insight|tip|warning|quote","title":"金句/要点","body":"内容"}',
  '   - stat_grid: {"op":"insert","id":"blk_s1","type":"stat_grid","items":[{"value":"2.4x","label":"完读率","note":"说明"}]}',
  '   - svg_chart: {"op":"insert","id":"blk_ch1","type":"svg_chart","title":"数据对比","kind":"bar","items":[{"label":"项A","value":86,"max":100,"unit":"%","highlight":true}]}',
  '   - flip_card: {"op":"insert","id":"blk_f1","type":"flip_card","frontBadge":"点击翻卡","frontTitle":"悬念提问","frontHint":"轻触揭晓 →","backBadge":"揭晓","backTitle":"核心结论","backBody":"精炼解读"}',
  '   - expand_drawer: {"op":"insert","id":"blk_e1","type":"expand_drawer","prompt":"点击展开深度拆解","hint":"轻触展开 ↓","expandedTitle":"展开标题","expandedBody":"精炼解析"}',
  '   - quiz_card: {"op":"insert","id":"blk_q1","type":"quiz_card","question":"互动选择题","options":[{"label":"选项A","feedback":"反馈","isCorrect":true},{"label":"选项B","feedback":"反馈"}],"explanation":"总解析"}',
  '   - swipe_deck: {"op":"insert","id":"blk_d1","type":"swipe_deck","hint":"← 左右滑动查看卡片 →","cards":[{"tag":"01","title":"卡片标题","body":"卡片内容","footer":"底部备注"}]}',
  '   - timeline: {"op":"insert","id":"blk_t1","type":"timeline","title":"演进脉络","items":[{"time":"Phase 1","title":"节点","detail":"说明"}]}',
  '   - divider / cta: {"op":"insert","id":"blk_div","type":"divider","label":"END"} / {"op":"insert","id":"blk_cta","type":"cta","headline":"结尾互动","body":"引导评论或转发","actionLabel":"点个在看"}',
  '4) 末行：直接输出 {"op":"commit"} 并正确闭合 ``` 围栏（默认省略 expectedBlocks 以免手工计数偏差导致提交失败；仅在 100% 确认实际模块总数无误时才可选附带 expectedBlocks）。',
  '【断点续写与多轮局部修改规则】',
  '- 若处于同一未闭合围栏的无缝断点续写（不新开 ```wechat-article 围栏、不重发 begin）：不要重复已输出模块，直接紧接上一条完整记录继续 insert 剩余模块，并以 {"op":"commit"} 及闭合 ``` 围栏结束。',
  '- 若针对未提交草稿新开一个 ```wechat-article 围栏（含 {"op":"begin",...,"baseRevision":0}）：由于新开 baseRevision:0 围栏会从空白文档重建，必须完整重放 meta 与此前已生成的所有合法模块再补齐剩余模块，最后以 {"op":"commit"} 闭合提交（严禁在新开 baseRevision:0 围栏中仅输出剩余模块而遗漏前序内容）。',
  '- 若在已提交版本上局部修改：保持原 articleId 与当前已提交 revision 作为 baseRevision，仅对目标块使用 replace/insert/remove/move，并以 {"op":"commit"} 提交。可附带 ```veronica-followup 严格合法 JSON 块提供精修建议（字符串内避免未转义双引号）。',
].join('\n');
