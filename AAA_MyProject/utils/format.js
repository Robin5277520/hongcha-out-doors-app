/**
 * 将后端返回的 Markdown 内容解析为可渲染的 segments 数组。
 * 支持：图片、标题、粗体、链接、列表、表格（转为简单文本）、分割线。
 */

function parseInline(text) {
  if (!text) return [{ type: 'text', text: '' }];

  const parts = [];
  // 图片 ![](url)  |  粗体 **text**  |  链接 [text](url)  |  行内代码 `text`
  const re = /(!\[([^\]]*)\]\(([^)]+)\))|(\*\*(.+?)\*\*)|(\[([^\]]+)\]\(([^)]+)\))|(`(.+?)`)/g;
  let last = 0;
  let m;

  while ((m = re.exec(text)) !== null) {
    if (m.index > last) {
      parts.push({ type: 'text', text: text.slice(last, m.index) });
    }
    if (m[1]) {
      parts.push({ type: 'image', url: m[3], alt: m[2] || '图片' });
    } else if (m[4]) {
      parts.push({ type: 'bold', text: m[5] });
    } else if (m[6]) {
      parts.push({ type: 'link', url: m[8], text: m[7] });
    } else if (m[9]) {
      parts.push({ type: 'code', text: m[11] });
    }
    last = m.index + m[0].length;
  }

  if (last < text.length) {
    parts.push({ type: 'text', text: text.slice(last) });
  }

  return parts.length ? parts : [{ type: 'text', text }];
}

function isTableSep(line) {
  return /^\|[\s\-:|]+\|$/.test(line);
}

function isTableRow(line) {
  return /^\|.+\|$/.test(line);
}

function parseTableRow(line) {
  return line.split('|').filter(c => c.trim() !== '');
}

function isHeader(line) {
  return /^#{1,4}\s/.test(line);
}

function isDivider(line) {
  return /^[-*]{3,}\s*$/.test(line);
}

function isList(line) {
  return /^(\s*)[-*]\s+/.test(line) || /^\d+\.\s+/.test(line);
}

export function parseContent(content) {
  if (!content) return [];

  const lines = content.split('\n');
  const segments = [];
  let tableBuffer = [];
  let inTable = false;

  function flushTable() {
    if (tableBuffer.length === 0) return;
    // 表格转为简洁的键值对列表
    if (tableBuffer.length >= 2) {
      const header = tableBuffer[0];
      for (let r = 1; r < tableBuffer.length; r++) {
        const row = tableBuffer[r];
        const parts = [];
        for (let c = 0; c < Math.min(header.length, row.length); c++) {
          const key = header[c].replace(/\*\*/g, '').trim();
          const val = row[c].replace(/\*\*/g, '').trim();
          parts.push(`${key}: ${val}`);
        }
        segments.push({ type: 'table-item', text: parts.join('  |  ') });
      }
    } else if (tableBuffer.length === 1) {
      segments.push({ type: 'text', text: tableBuffer[0].map(c => c.replace(/\*\*/g, '').trim()).join('  |  ') });
    }
    tableBuffer = [];
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // 表格处理
    if (isTableRow(line)) {
      if (!inTable) {
        flushTable();
        inTable = true;
      }
      if (!isTableSep(line)) {
        tableBuffer.push(parseTableRow(line));
      }
      continue;
    } else if (inTable) {
      flushTable();
      inTable = false;
    }

    // 空行
    if (!line.trim()) {
      flushTable();
      continue;
    }

    // 分割线
    if (isDivider(line)) {
      continue;
    }

    // 标题
    if (isHeader(line)) {
      const m = line.match(/^(#{1,4})\s+(.+)/);
      const level = m[1].length;
      const text = m[2].replace(/\*\*/g, '');
      segments.push({ type: `h${level}`, text });
      continue;
    }

    // 列表
    if (isList(line)) {
      const m = line.match(/^(?:\s*[-*]\s+|\d+\.\s+)(.+)/);
      if (m) {
        const text = m[1].replace(/\*\*/g, '');
        segments.push({ type: 'li', text });
      }
      continue;
    }

    // 普通文本行（支持行内格式）
    segments.push(...parseInline(line));
  }

  flushTable(); // 处理末尾表格

  return segments;
}
