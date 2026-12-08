import React, { useMemo, useState } from 'react';
import { Check, Copy } from 'lucide-react';

export function redactSensitiveText(text: string): string {
  if (!text) return text;
  return text
    .replace(
      /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi,
      '[REDACTED_EMAIL]',
    )
    .replace(
      /Bearer\s+[A-Za-z0-9._~+/=-]{4,}/gi,
      'Bearer [REDACTED_TOKEN]',
    )
    .replace(
      /\b(?:nvapi-|sk-|pk-|rk-|ghp_|gho_|xoxb-|glpat-)[A-Za-z0-9_-]{4,}\b/gi,
      '[REDACTED_KEY]',
    );
}

export function stripHtmlToSafeText(html: string): string {
  if (!html) return '';
  if (typeof DOMParser !== 'undefined') {
    const doc = new DOMParser().parseFromString(html, 'text/html');
    return (doc.body.textContent || '').replace(/\s+\n/g, '\n').trim();
  }
  return html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
}

export function splitThinkBlocks(raw: string): {
  reasoning: string;
  answer: string;
} {
  if (!raw) return { reasoning: '', answer: '' };
  const thoughts: string[] = [];
  const cleaned = raw
    .replace(/<think>([\s\S]*?)(?:<\/think>|$)/gi, (_m, inner: string) => {
      const trimmed = inner.trim();
      if (trimmed) thoughts.push(trimmed);
      return '';
    })
    .trim();
  return {
    reasoning: thoughts.join('\n\n'),
    answer: cleaned,
  };
}

function isSafeLink(href: string): boolean {
  const trimmed = href.trim();
  if (trimmed.startsWith('/')) return true;
  try {
    const u = new URL(trimmed);
    return u.protocol === 'http:' || u.protocol === 'https:';
  } catch {
    return false;
  }
}

function renderInlineTokens(text: string, keyPrefix: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const tokenRegex =
    /(`[^`]+`|\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|(?<![\p{L}\p{N}_])_(?!\s)[^_]+?(?<!\s)_(?![\p{L}\p{N}_])|\*(?!\s)[^*]+?(?<!\s)\*)/gu;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('`') && token.endsWith('`') && token.length >= 2) {
      nodes.push(
        <code key={`${keyPrefix}-c-${idx}`}>{token.slice(1, -1)}</code>,
      );
    } else if (token.startsWith('[')) {
      const linkMatch = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
      if (linkMatch && isSafeLink(linkMatch[2])) {
        nodes.push(
          <a
            key={`${keyPrefix}-a-${idx}`}
            href={linkMatch[2]}
            target="_blank"
            rel="noopener noreferrer"
          >
            {linkMatch[1]}
          </a>,
        );
      } else {
        nodes.push(token);
      }
    } else if (
      token.startsWith('**') &&
      token.endsWith('**') &&
      token.length >= 4
    ) {
      nodes.push(
        <strong key={`${keyPrefix}-b-${idx}`}>{token.slice(2, -2)}</strong>,
      );
    } else if (
      (token.startsWith('_') && token.endsWith('_')) ||
      (token.startsWith('*') && token.endsWith('*'))
    ) {
      nodes.push(
        <em key={`${keyPrefix}-i-${idx}`}>{token.slice(1, -1)}</em>,
      );
    } else {
      nodes.push(token);
    }
    lastIndex = match.index + token.length;
    idx += 1;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }

  return nodes;
}

function CodeBlock({ lang, code }: { lang: string; code: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard
      ?.writeText(code)
      .then(() => {
        setCopied(true);
        window.setTimeout(() => setCopied(false), 1600);
      })
      .catch(() => {});
  };

  const isDiff = lang.toLowerCase() === 'diff';

  return (
    <div className="md-code-block">
      <div className="md-code-head">
        <span className="md-code-lang mono">{lang || 'text'}</span>
        <button
          type="button"
          className="md-code-copy"
          onClick={handleCopy}
          aria-label="Copy code block"
        >
          {copied ? (
            <>
              <Check size={12} aria-hidden="true" />
              <span>Copied</span>
            </>
          ) : (
            <>
              <Copy size={12} aria-hidden="true" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre>
        {isDiff ? (
          <code>
            {code.split('\n').map((line, idx) => {
              const cls = line.startsWith('+')
                ? 'diff-line diff-line--add'
                : line.startsWith('-')
                  ? 'diff-line diff-line--del'
                  : line.startsWith('@@')
                    ? 'diff-line diff-line--hunk'
                    : 'diff-line';
              return (
                <span key={idx} className={cls}>
                  {line}
                  {'\n'}
                </span>
              );
            })}
          </code>
        ) : (
          <code>{code}</code>
        )}
      </pre>
    </div>
  );
}

export function MarkdownContent({
  content,
  className = '',
}: {
  content: string;
  className?: string;
}) {
  const blocks = useMemo(() => {
    const lines = content.replace(/\r\n/g, '\n').split('\n');
    const result: React.ReactNode[] = [];
    let i = 0;
    let blockKey = 0;

    while (i < lines.length) {
      const line = lines[i];

      if (!line.trim()) {
        i += 1;
        continue;
      }

      if (line.trim().startsWith('```')) {
        const lang = line.trim().slice(3).trim();
        const codeLines: string[] = [];
        i += 1;
        while (i < lines.length && !lines[i].trim().startsWith('```')) {
          codeLines.push(lines[i]);
          i += 1;
        }
        if (i < lines.length && lines[i].trim().startsWith('```')) {
          i += 1;
        }
        result.push(
          <CodeBlock
            key={`blk-${blockKey++}`}
            lang={lang}
            code={codeLines.join('\n')}
          />,
        );
        continue;
      }

      const headingMatch = /^(#{1,4})\s+(.+)$/.exec(line.trim());
      if (headingMatch) {
        const level = headingMatch[1].length;
        const headingText = headingMatch[2];
        const key = `blk-${blockKey++}`;
        const children = renderInlineTokens(headingText, key);
        if (level === 1) {
          result.push(
            <h2 className="md-h2" key={key}>
              {children}
            </h2>,
          );
        } else if (level === 2) {
          result.push(
            <h3 className="md-h3" key={key}>
              {children}
            </h3>,
          );
        } else {
          result.push(
            <h4 className="md-h4" key={key}>
              {children}
            </h4>,
          );
        }
        i += 1;
        continue;
      }

      if (/^\s*[-*]\s+/.test(line)) {
        const items: string[] = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*[-*]\s+/, ''));
          i += 1;
        }
        const listKey = `blk-${blockKey++}`;
        result.push(
          <ul className="md-list" key={listKey}>
            {items.map((item, idx) => (
              <li key={`${listKey}-li-${idx}`}>
                {renderInlineTokens(item, `${listKey}-li-${idx}`)}
              </li>
            ))}
          </ul>,
        );
        continue;
      }

      if (/^\s*\d+\.\s+/.test(line)) {
        const items: string[] = [];
        while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
          i += 1;
        }
        const listKey = `blk-${blockKey++}`;
        result.push(
          <ol className="md-list md-list--ordered" key={listKey}>
            {items.map((item, idx) => (
              <li key={`${listKey}-ol-${idx}`}>
                {renderInlineTokens(item, `${listKey}-ol-${idx}`)}
              </li>
            ))}
          </ol>,
        );
        continue;
      }

      const paraLines: string[] = [];
      while (
        i < lines.length &&
        lines[i].trim() !== '' &&
        !lines[i].trim().startsWith('```') &&
        !/^(#{1,4})\s+/.test(lines[i].trim()) &&
        !/^\s*[-*]\s+/.test(lines[i]) &&
        !/^\s*\d+\.\s+/.test(lines[i])
      ) {
        paraLines.push(lines[i].trim());
        i += 1;
      }
      const paraKey = `blk-${blockKey++}`;
      result.push(
        <p className="md-p" key={paraKey}>
          {renderInlineTokens(paraLines.join(' '), paraKey)}
        </p>,
      );
    }

    return result;
  }, [content]);

  return <div className={`md-prose ${className}`.trim()}>{blocks}</div>;
}
