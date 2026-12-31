export interface FollowUpSuggestionBlock {
  question?: string;
  options: string[];
}

export interface ParsedAssistantFollowUps {
  cleanedContent: string;
  followUps: FollowUpSuggestionBlock[];
  /** True when at least one standalone `veronica-followup` control fence was detected and stripped. */
  hadFollowUpFence: boolean;
}

// Standalone top-level control fence (0–3 leading spaces only)
const TOP_LEVEL_OPEN_FENCE_RE = /^ {0,3}(`{3,}|~{3,})([^\n]*)$/;
const FOLLOWUP_INFO_LANG = 'veronica-followup';

function leadingIndentColumns(line: string): number {
  let cols = 0;
  for (let i = 0; i < line.length; i += 1) {
    if (line[i] === '\t') {
      cols += 4 - (cols % 4);
    } else if (line[i] === ' ') {
      cols += 1;
    } else {
      break;
    }
  }
  return cols;
}

/**
 * Strip at least `targetCols` leading indentation columns from `line`.
 * Returns `{ matched: false, rest: line }` if leading whitespace has fewer than `targetCols` columns.
 */
function stripIndentColumns(
  line: string,
  targetCols: number,
): { matched: boolean; rest: string } {
  if (targetCols <= 0) return { matched: true, rest: line };
  let idx = 0;
  let cols = 0;
  while (idx < line.length && cols < targetCols) {
    if (line[idx] === ' ') {
      cols += 1;
      idx += 1;
    } else if (line[idx] === '\t') {
      const nextCols = cols + (4 - (cols % 4));
      idx += 1;
      if (nextCols > targetCols) {
        return { matched: true, rest: ' '.repeat(nextCols - targetCols) + line.slice(idx) };
      }
      cols = nextCols;
    } else {
      return { matched: false, rest: line };
    }
  }
  if (cols < targetCols) return { matched: false, rest: line };
  return { matched: true, rest: line.slice(idx) };
}

/**
 * Strip up to `maxQuotes` leading CommonMark blockquote markers (`>` with optional 0–3 spaces
 * before each `>` and optional single space after `>`). Returns how many `>` were matched and
 * the remaining slice of the line.
 */
function stripBlockquotePrefix(
  line: string,
  maxQuotes: number,
): { quoteDepth: number; rest: string } {
  let idx = 0;
  let depth = 0;
  while (depth < maxQuotes) {
    let spaces = 0;
    while (idx + spaces < line.length && spaces < 3 && line[idx + spaces] === ' ') {
      spaces += 1;
    }
    if (idx + spaces < line.length && line[idx + spaces] === '>') {
      idx += spaces + 1;
      if (idx < line.length && line[idx] === ' ') {
        idx += 1;
      }
      depth += 1;
      continue;
    }
    break;
  }
  return { quoteDepth: depth, rest: line.slice(idx) };
}

function isExactClosingFence(
  rest: string,
  fenceChar: string,
  fenceLen: number,
  minIndent: number,
): boolean {
  let i = 0;
  let cols = 0;
  while (i < rest.length && (rest[i] === ' ' || rest[i] === '\t')) {
    cols = rest[i] === '\t' ? cols + (4 - (cols % 4)) : cols + 1;
    i += 1;
  }
  if (minIndent > 0) {
    if (cols < minIndent || cols > minIndent + 3) return false;
  } else if (cols > 3) {
    return false;
  }
  let count = 0;
  while (i + count < rest.length && rest[i + count] === fenceChar) count += 1;
  if (count < fenceLen) return false;
  for (let j = i + count; j < rest.length; j += 1) {
    if (rest[j] !== ' ' && rest[j] !== '\t') return false;
  }
  return true;
}

interface ParsedContainerOpenFence {
  char: string;
  len: number;
  isFollowUp: boolean;
  quoteDepth: number;
  listIndent: number;
}

/**
 * Measure total visual column width of a line prefix per CommonMark tab expansion rules
 * (counts EVERY character, including list markers like `-`, `10.`, spaces, and tabs).
 */
function measurePrefixColumns(prefix: string): number {
  let cols = 0;
  for (let i = 0; i < prefix.length; i += 1) {
    if (prefix[i] === '\t') {
      cols += 4 - (cols % 4);
    } else {
      cols += 1;
    }
  }
  return cols;
}

function isThematicBreak(rest: string): boolean {
  return /^ {0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$/.test(rest);
}

function tryParseContainerOpenFence(
  line: string,
  activeListIndent: number,
): ParsedContainerOpenFence | null {
  // 1. List-item continuation indented fence (must precede top-level check because
  //    2–3 space list indents such as `- outer\n  ```js` also fall inside `^ {0,3}`)
  if (activeListIndent > 0) {
    const stripped = stripIndentColumns(line, activeListIndent);
    if (stripped.matched) {
      const listContMatch = TOP_LEVEL_OPEN_FENCE_RE.exec(stripped.rest);
      if (listContMatch) {
        const marker = listContMatch[1];
        const info = listContMatch[2];
        const fenceChar = marker[0];
        if (fenceChar === '`' && info.includes('`')) return null;
        return {
          char: fenceChar,
          len: marker.length,
          isFollowUp: false,
          quoteDepth: 0,
          listIndent: activeListIndent,
        };
      }
      // Blockquote inside a list item (e.g. `- outer\n  > ```js` or nested `    > ```js`)
      const nestedQ = stripBlockquotePrefix(stripped.rest, 16);
      if (nestedQ.quoteDepth > 0) {
        const innerMatch = TOP_LEVEL_OPEN_FENCE_RE.exec(nestedQ.rest);
        if (innerMatch) {
          const marker = innerMatch[1];
          const info = innerMatch[2];
          const fenceChar = marker[0];
          if (fenceChar === '`' && info.includes('`')) return null;
          return {
            char: fenceChar,
            len: marker.length,
            isFollowUp: false,
            quoteDepth: nestedQ.quoteDepth,
            listIndent: activeListIndent,
          };
        }
      }
    }
  }

  // 2. Standalone top-level fence (0–3 spaces, quoteDepth=0, listIndent=0)
  const topMatch = TOP_LEVEL_OPEN_FENCE_RE.exec(line);
  if (topMatch) {
    const marker = topMatch[1];
    const info = topMatch[2];
    const fenceChar = marker[0];
    if (fenceChar === '`' && info.includes('`')) return null;
    const langToken = info.trim().split(/\s+/, 1)[0]?.toLowerCase() ?? '';
    return {
      char: fenceChar,
      len: marker.length,
      isFollowUp: langToken === FOLLOWUP_INFO_LANG,
      quoteDepth: 0,
      listIndent: 0,
    };
  }

  // 3. Blockquote-contained fence (`> ```lang`, `> > ````md`, etc.)
  const qRes = stripBlockquotePrefix(line, 16);
  if (qRes.quoteDepth > 0) {
    const innerMatch = TOP_LEVEL_OPEN_FENCE_RE.exec(qRes.rest);
    if (innerMatch) {
      const marker = innerMatch[1];
      const info = innerMatch[2];
      const fenceChar = marker[0];
      if (fenceChar === '`' && info.includes('`')) return null;
      return {
        char: fenceChar,
        len: marker.length,
        isFollowUp: false,
        quoteDepth: qRes.quoteDepth,
        listIndent: 0,
      };
    }
    // Blockquote + list marker + fence (e.g. `> - ```lang`)
    const qListMatch = /^( {0,3}(?:[-*+]|\d{1,9}[.)]))([ \t]+)(`{3,}|~{3,})([^\n]*)$/.exec(qRes.rest);
    if (qListMatch) {
      const markerEndCol = measurePrefixColumns(qListMatch[1]);
      const fullPrefixCols = measurePrefixColumns(qListMatch[1] + qListMatch[2]);
      if (fullPrefixCols - markerEndCol >= 5) return null;
      const marker = qListMatch[3];
      const info = qListMatch[4];
      const fenceChar = marker[0];
      if (fenceChar === '`' && info.includes('`')) return null;
      return {
        char: fenceChar,
        len: marker.length,
        isFollowUp: false,
        quoteDepth: qRes.quoteDepth,
        listIndent: fullPrefixCols,
      };
    }
    return null;
  }

  // 4. List-item inline fence (top-level or nested, e.g. `- ```lang` or `  - ```lang`)
  const listInlineMatch = /^([ \t]*(?:[-*+]|\d{1,9}[.)]))([ \t]+)(`{3,}|~{3,})([^\n]*)$/.exec(line);
  if (listInlineMatch) {
    const markerEndCol = measurePrefixColumns(listInlineMatch[1]);
    const fullPrefixCols = measurePrefixColumns(listInlineMatch[1] + listInlineMatch[2]);
    if (fullPrefixCols - markerEndCol >= 5) return null;
    const marker = listInlineMatch[3];
    const info = listInlineMatch[4];
    const fenceChar = marker[0];
    if (fenceChar === '`' && info.includes('`')) return null;
    const leadCols = leadingIndentColumns(line);
    if (leadCols <= activeListIndent + 3) {
      return {
        char: fenceChar,
        len: marker.length,
        isFollowUp: false,
        quoteDepth: 0,
        listIndent: fullPrefixCols,
      };
    }
  }

  return null;
}

function tryParseFollowUpJson(rawJson: string): FollowUpSuggestionBlock | null {
  try {
    const parsed = JSON.parse(rawJson.trim()) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return null;
    }
    const rawOpts = parsed.options;
    if (!Array.isArray(rawOpts)) {
      return null;
    }
    const opts = rawOpts
      .filter((x): x is string => typeof x === 'string' && x.trim().length > 0)
      .map((x) => x.trim().slice(0, 120))
      .slice(0, 6);
    if (opts.length === 0) {
      return null;
    }
    const q =
      typeof parsed.question === 'string' && parsed.question.trim()
        ? parsed.question.trim().slice(0, 180)
        : undefined;
    return { question: q, options: opts };
  } catch {
    return null;
  }
}

/**
 * Extracts optional structured `veronica-followup` JSON clarification blocks from an assistant
 * message using a bounded O(n) CommonMark container-aware line fence scanner so the Workspace
 * can render interactive one-click follow-up chips beneath the reply.
 *
 * Security & UX invariants:
 * - Handles LF, CRLF, and standalone CR line endings uniformly.
 * - Enforces CommonMark container termination: exiting a `>` blockquote or list indentation
 *   implicitly closes any unclosed fence inside that container so subsequent top-level
 *   `veronica-followup` control fences are still cleanly recognized and stripped.
 * - Never allows a `>`-prefixed line to falsely close a top-level (`quoteDepth === 0`) outer
 *   documentation fence, and respects 4-space indented code blocks.
 * - Only emits clickable suggestions for strictly valid, schema-checked JSON blocks, while
 *   always stripping standalone top-level `veronica-followup` fences (valid, malformed, or unclosed).
 */
export function extractFollowUpsFromContent(content: string): ParsedAssistantFollowUps {
  if (!content || !content.toLowerCase().includes(FOLLOWUP_INFO_LANG)) {
    return { cleanedContent: content, followUps: [], hadFollowUpFence: false };
  }

  const lines = content.split(/\r\n|\r|\n/);
  const outLines: string[] = [];
  const followUps: FollowUpSuggestionBlock[] = [];
  let hadFollowUpFence = false;

  let activeFence: ParsedContainerOpenFence | null = null;
  let followUpBuf: string[] = [];
  let pendingSpliceCollapse = false;
  // CommonMark nested list container stack (tracks active outer-to-inner list content columns
  // and whether an empty list item has received any block yet — per CommonMark §5.2, a blank
  // line immediately following an empty list marker terminates that empty list item).
  const listIndentStack: Array<{ indent: number; isEmpty: boolean }> = [];
  // Tracks whether the immediately preceding line was a non-blank paragraph line so a following
  // `-` or `=` underline is recognized as a CommonMark §4.3 Setext heading rather than a list item.
  let prevLineWasParagraph = false;

  const pushPreservedLine = (textLine: string) => {
    if (pendingSpliceCollapse) {
      if (textLine.trim().length === 0) {
        if (outLines.length === 0 || outLines[outLines.length - 1].trim().length === 0) {
          return;
        }
        outLines.push(textLine);
        return;
      }
      pendingSpliceCollapse = false;
    }
    outLines.push(textLine);
  };

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];

    // Check implicit CommonMark container closure when currently inside a blockquote/list fence
    if (activeFence && !activeFence.isFollowUp) {
      if (activeFence.listIndent > 0 && line.trim().length > 0) {
        const checkTarget =
          activeFence.quoteDepth > 0 && !stripIndentColumns(line, activeFence.listIndent).matched
            ? stripBlockquotePrefix(line, activeFence.quoteDepth).rest
            : line;
        const cols = leadingIndentColumns(checkTarget);
        if (cols < activeFence.listIndent) {
          // Exited list container indentation -> implicitly close inner fence and re-process line!
          activeFence = null;
        }
      }
      if (activeFence && activeFence.quoteDepth > 0) {
        const strippedList =
          activeFence.listIndent > 0 ? stripIndentColumns(line, activeFence.listIndent) : null;
        const quoteLine = strippedList && strippedList.matched ? strippedList.rest : line;
        const qCheck = stripBlockquotePrefix(quoteLine, activeFence.quoteDepth);
        if (qCheck.quoteDepth < activeFence.quoteDepth) {
          // Exited blockquote container -> implicitly close inner fence and re-process this line!
          activeFence = null;
        }
      }
    }

    if (activeFence) {
      prevLineWasParagraph = false;
      let rest = line;
      let closingMinIndent = activeFence.listIndent;
      if (activeFence.listIndent > 0 && activeFence.quoteDepth > 0) {
        const strippedList = stripIndentColumns(line, activeFence.listIndent);
        if (strippedList.matched) {
          rest = stripBlockquotePrefix(strippedList.rest, activeFence.quoteDepth).rest;
          closingMinIndent = 0;
        } else {
          rest = stripBlockquotePrefix(line, activeFence.quoteDepth).rest;
        }
      } else if (activeFence.quoteDepth > 0) {
        rest = stripBlockquotePrefix(line, activeFence.quoteDepth).rest;
      }
      if (isExactClosingFence(rest, activeFence.char, activeFence.len, closingMinIndent)) {
        if (activeFence.isFollowUp) {
          const parsed = tryParseFollowUpJson(followUpBuf.join('\n'));
          if (parsed) {
            followUps.push(parsed);
          }
          followUpBuf = [];
          pendingSpliceCollapse = true;
        } else {
          pushPreservedLine(line);
        }
        activeFence = null;
        continue;
      }

      if (activeFence.isFollowUp) {
        followUpBuf.push(line);
      } else {
        pushPreservedLine(line);
      }
      continue;
    }

    // Outside any fence: maintain nested CommonMark list-item container stack
    let isSetextUnderline = false;
    let openedListItem = false;
    let listItemAfterContent = '';
    if (line.trim().length === 0) {
      // CommonMark §5.2: an empty list item cannot begin with a blank line
      while (
        listIndentStack.length > 0 &&
        listIndentStack[listIndentStack.length - 1].isEmpty
      ) {
        listIndentStack.pop();
      }
      prevLineWasParagraph = false;
    } else {
      const leadCols = leadingIndentColumns(line);
      // CommonMark §5.2 lazy paragraph continuation: a plain paragraph line with fewer leading
      // spaces than the active list item continues the paragraph WITHOUT closing the list,
      // unless it starts a block-level structure (fence, heading, blockquote, thematic break,
      // Setext underline, or list marker).
      const trimmedLine = line.trim();
      const canBeLazyContinuation =
        prevLineWasParagraph &&
        listIndentStack.length > 0 &&
        leadCols < listIndentStack[listIndentStack.length - 1].indent &&
        !TOP_LEVEL_OPEN_FENCE_RE.test(line) &&
        !trimmedLine.startsWith('>') &&
        !/^ {0,3}#{1,6}(?:[ \t]|$)/.test(line) &&
        !isThematicBreak(line) &&
        !/^ {0,3}(?:[-*+]|\d{1,9}[.)])(?:[ \t]|$)/.test(line);

      let poppedListLevels = 0;
      if (!canBeLazyContinuation) {
        while (
          listIndentStack.length > 0 &&
          leadCols < listIndentStack[listIndentStack.length - 1].indent
        ) {
          listIndentStack.pop();
          poppedListLevels += 1;
        }
      }
      const parentIndent =
        listIndentStack.length > 0 ? listIndentStack[listIndentStack.length - 1].indent : 0;
      const strippedFromParent = stripIndentColumns(line, parentIndent);
      const restFromParent = strippedFromParent.matched ? strippedFromParent.rest : line;

      // CommonMark §4.3: a Setext heading underline (`-` or `=`) immediately following a paragraph
      // line closes the heading and must NOT open an empty list item.
      isSetextUnderline =
        !canBeLazyContinuation &&
        prevLineWasParagraph &&
        poppedListLevels === 0 &&
        /^ {0,3}(?:=+|-+)[ \t]*$/.test(restFromParent);

      if (!isSetextUnderline && !canBeLazyContinuation) {
        const isBreak = strippedFromParent.matched && isThematicBreak(restFromParent);
        const listItemMatch = !isBreak
          ? /^([ \t]*(?:[-*+]|\d{1,9}[.)]))(?:([ \t]+)(.*)|()())$/.exec(line)
          : null;
        if (listItemMatch && leadCols <= parentIndent + 3) {
          const markerToken = listItemMatch[1].trim();
          const spaces = listItemMatch[2] ?? '';
          const afterContent = listItemMatch[3] ?? '';
          const isEmptyItem = afterContent.trim().length === 0;
          const orderedMatch = /^(\d+)[.)]$/.exec(markerToken);
          const isNonOneOrdered = orderedMatch !== null && Number(orderedMatch[1]) !== 1;
          // CommonMark §5.2: neither an empty list item nor an ordered list item with start != 1
          // can interrupt a paragraph (unless it is a sibling item continuing an existing list).
          const blockedByParagraph =
            prevLineWasParagraph && poppedListLevels === 0 && (isEmptyItem || isNonOneOrdered);
          if (!blockedByParagraph) {
            if (listIndentStack.length > 0) {
              listIndentStack[listIndentStack.length - 1].isEmpty = false;
            }
            const markerEndCol = measurePrefixColumns(listItemMatch[1]);
            const fullPrefixCols = measurePrefixColumns(listItemMatch[1] + spaces);
            const spaceCols = fullPrefixCols - markerEndCol;
            const contentIndent =
              afterContent.length === 0 || spaceCols >= 5 ? markerEndCol + 1 : fullPrefixCols;
            listIndentStack.push({
              indent: contentIndent,
              isEmpty: isEmptyItem,
            });
            openedListItem = true;
            listItemAfterContent = afterContent;
          } else if (listIndentStack.length > 0) {
            listIndentStack[listIndentStack.length - 1].isEmpty = false;
          }
        } else if (listIndentStack.length > 0) {
          // Any non-blank continuation line inside the current list item makes it non-empty
          listIndentStack[listIndentStack.length - 1].isEmpty = false;
        }
      }
    }

    const activeListIndent =
      listIndentStack.length > 0 ? listIndentStack[listIndentStack.length - 1].indent : 0;
    const opened = tryParseContainerOpenFence(line, activeListIndent);
    if (opened) {
      activeFence = opened;
      prevLineWasParagraph = false;
      if (opened.isFollowUp) {
        hadFollowUpFence = true;
        followUpBuf = [];
        pendingSpliceCollapse = true;
        continue;
      }
      pushPreservedLine(line);
      continue;
    }

    // Track whether this line can serve as the preceding paragraph line for Setext headings
    // and CommonMark §5.2 paragraph-interruption checks (including 4-space paragraph continuation
    // lines per CommonMark §4.4 and blockquote paragraph lines).
    if (line.trim().length === 0 || isSetextUnderline) {
      prevLineWasParagraph = false;
    } else if (openedListItem) {
      const trimmedAfter = listItemAfterContent.trim();
      prevLineWasParagraph =
        trimmedAfter.length > 0 &&
        !/^#{1,6}(?:[ \t]|$)/.test(trimmedAfter) &&
        !trimmedAfter.startsWith('>');
    } else {
      const stripped = stripIndentColumns(line, activeListIndent);
      const rest = stripped.matched ? stripped.rest : line;
      const qStripped = stripBlockquotePrefix(rest, 16);
      const body = qStripped.quoteDepth > 0 ? qStripped.rest : rest;
      const relLeadCols = leadingIndentColumns(body);
      const trimmedBody = body.trim();
      const isAtxHeading = relLeadCols <= 3 && /^#{1,6}(?:[ \t]|$)/.test(trimmedBody);
      const isBreakLine = relLeadCols <= 3 && isThematicBreak(body);
      prevLineWasParagraph =
        trimmedBody.length > 0 &&
        (prevLineWasParagraph
          ? relLeadCols >= 4 || (!isAtxHeading && !isBreakLine)
          : relLeadCols <= 3 && !isAtxHeading && !isBreakLine);
    }

    pushPreservedLine(line);
  }

  // Note: If a standalone `veronica-followup` fence remained unclosed at EOF (e.g. mid-stream or truncated),
  // its lines were already omitted from `outLines` and no partial suggestion chips are emitted.
  if (!hadFollowUpFence) {
    return { cleanedContent: content, followUps: [], hadFollowUpFence: false };
  }

  // Trim leading/trailing blank lines ONLY — never strip horizontal indentation or collapse
  // intentional blank lines inside untouched content blocks (e.g. 4-space indented code blocks).
  let start = 0;
  while (start < outLines.length && outLines[start].trim().length === 0) start += 1;
  let end = outLines.length;
  while (end > start && outLines[end - 1].trim().length === 0) end -= 1;
  const cleanedContent = outLines.slice(start, end).join('\n');

  return { cleanedContent, followUps, hadFollowUpFence };
}

/**
 * Strip standalone internal `veronica-followup` control fences from assistant prose without
 * touching outer nested code examples or ordinary markdown.
 */
export function stripFollowUpFences(content: string): string {
  return extractFollowUpsFromContent(content).cleanedContent;
}

export interface PostDeliveryHintInput {
  filename?: string;
  media_type?: string;
}

/**
 * Derive calm, task-grounded follow-up suggestions matching newly delivered artifacts or
 * analytical outputs when the model did not emit an explicit `veronica-followup` block.
 */
export function buildContextualPostDeliverySuggestions(
  deliveries: readonly PostDeliveryHintInput[],
  assistantText: string,
  locale: 'zh-CN' | 'en',
): string[] {
  const isZh = locale === 'zh-CN';
  const names = deliveries.map((d) => (d.filename || '').toLowerCase());
  const types = deliveries.map((d) => (d.media_type || '').toLowerCase());

  const hasSpreadsheet =
    names.some((n) => /\.(xlsx|xls|csv|tsv|ods)$/.test(n)) ||
    types.some((m) => m.includes('spreadsheet') || m.includes('csv'));
  const hasHtml =
    names.some((n) => /\.(html|htm)$/.test(n)) ||
    types.some((m) => m.includes('text/html'));
  const hasDocument =
    names.some((n) => /\.(md|docx|pdf|pptx|txt)$/.test(n)) ||
    types.some((m) => m.includes('markdown') || m.includes('pdf') || m.includes('wordprocessingml'));
  const hasImage =
    names.some((n) => /\.(png|jpe?g|webp|svg)$/.test(n)) ||
    types.some((m) => m.startsWith('image/'));
  const hasCode = names.some((n) => /\.(py|ts|tsx|js|jsx|go|sql|sh)$/.test(n));

  // When a turn paused/finished without delivering files (or explicitly left planned outputs ungenerated), offer continue chips.
  if (
    /(?:未完成|还没有生成|尚未.{0,8}生成|目前没有可交付|如果你希望我继续|未能?生成|步数用尽|下一轮补充|not yet generated|unable to finish|reply.*continue|out of steps)/i.test(
      assistantText,
    ) &&
    (deliveries.length === 0 || /(?:步数用尽|下一轮补充|未能?生成|out of steps)/i.test(assistantText))
  ) {
    return isZh
      ? ['继续完成剩余步骤并交付文件', '先输出精简可用版本并发布']
      : ['Continue and deliver the files', 'Deliver a concise working version first'];
  }

  if (hasSpreadsheet) {
    return isZh
      ? ['核查工作簿公式与异常值', '提炼一页管理层经营摘要', '补充关键指标对比图表']
      : ['Audit workbook formulas & outliers', 'Draft a one-page executive brief', 'Add comparative KPI charts'];
  }
  if (hasHtml) {
    return isZh
      ? ['优化窄屏布局与交互边界', '补充筛选与数据导出能力', '核查离线静态预览兼容性']
      : ['Refine responsive layout & interactions', 'Add filtering and data export', 'Verify static sandbox compatibility'];
  }
  if (hasDocument) {
    return isZh
      ? ['提炼核心结论与行动清单', '复核引用来源与数据口径', '整理为高管汇报要点']
      : ['Extract key takeaways & action items', 'Verify citations and source metrics', 'Condense into executive talking points'];
  }
  if (hasImage) {
    return isZh
      ? ['补充配套数据解读说明', '调整配色与标注细节']
      : ['Add companion data commentary', 'Refine chart labels and contrast'];
  }
  if (hasCode) {
    return isZh
      ? ['补充边界用例与回归测试', '整理使用说明与参数文档']
      : ['Add edge-case regression tests', 'Document usage and parameters'];
  }

  // Fallback for substantial research/analysis replies without file artifacts
  if (assistantText.trim().length >= 600) {
    return isZh
      ? ['整理为可交付的 Markdown / HTML 报告', '提炼关键风险与后续行动项']
      : ['Export as a deliverable Markdown/HTML report', 'Summarize key risks and next actions'];
  }
  return [];
}
