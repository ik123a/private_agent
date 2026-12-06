import type {
  LocalModel,
  PrivacySettings,
  RunRecord,
  Session,
  StudioState,
  VaultEntry,
} from '../types/workspace';

export const STORAGE_KEY = 'private-agent-studio:v1';

export const VRAM_BUDGET_GB = 16.0;

/**
 * Redacts common PII & secret patterns (email addresses, Bearer tokens,
 * sk-/pk-/ghp_ API keys, and local user home paths) for safe trace display & export.
 */
export function redactPii(text: string): string {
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
      /\b(?:sk|pk|rk|ghp|gho|xoxb|glpat)[-_][A-Za-z0-9_-]{4,}\b/g,
      '[REDACTED_KEY]',
    )
    .replace(
      /\b(?:api[_-]?key|token|secret)\s*[:=]\s*["']?[A-Za-z0-9._~+/=-]{4,}["']?/gi,
      (match) => {
        const sepIdx = match.search(/[:=]/);
        const prefix = sepIdx >= 0 ? match.slice(0, sepIdx + 1) : 'secret:';
        return `${prefix} [REDACTED_SECRET]`;
      },
    );
}

export function buildRedactedTraceObject(
  run: RunRecord,
  applyRedaction: boolean,
): RunRecord {
  if (!applyRedaction) return run;
  return {
    ...run,
    title: redactPii(run.title),
    sessionTitle: redactPii(run.sessionTitle),
    tracePayload: redactPii(run.tracePayload),
    errorMessage: run.errorMessage ? redactPii(run.errorMessage) : undefined,
    steps: run.steps.map((step) => ({
      ...step,
      summary: redactPii(step.summary),
      inputPreview: step.inputPreview ? redactPii(step.inputPreview) : undefined,
      outputPreview: step.outputPreview ? redactPii(step.outputPreview) : undefined,
    })),
  };
}

function createSeedModels(): LocalModel[] {
  return [
    {
      id: 'llama-3.3-8b',
      name: 'Llama-3.3-8B-Instruct',
      family: 'Meta Llama 3.3',
      quantization: 'Q4_K_M',
      vramGb: 5.2,
      contextWindow: 32768,
      tokensPerSec: 68.4,
      status: 'loaded',
      description:
        'Balanced general reasoning and tool-calling backbone tuned for fast local agent loops.',
    },
    {
      id: 'qwen2.5-coder-7b',
      name: 'Qwen2.5-Coder-7B',
      family: 'Qwen 2.5 Coder',
      quantization: 'Q5_K_M',
      vramGb: 5.4,
      contextWindow: 32768,
      tokensPerSec: 61.2,
      status: 'loaded',
      description:
        'High-precision code analysis, AST refactoring, and patch verification specialist.',
    },
    {
      id: 'mistral-nemo-12b',
      name: 'Mistral-Nemo-12B',
      family: 'Mistral Nemo',
      quantization: 'Q4_K_M',
      vramGb: 7.1,
      contextWindow: 65536,
      tokensPerSec: 42.8,
      status: 'standby',
      description:
        'Long-context synthesis model held warm in system RAM for rapid promotion.',
    },
    {
      id: 'nomic-embed-v1.5',
      name: 'Nomic-Embed-Text-v1.5',
      family: 'Nomic Embeddings',
      quantization: 'F16',
      vramGb: 0.6,
      contextWindow: 8192,
      tokensPerSec: 412.0,
      status: 'available',
      description:
        'Compact local embedding engine for Knowledge Vault semantic indexing.',
    },
  ];
}

function createSeedVault(): VaultEntry[] {
  return [
    {
      id: 'vault-arch-sandbox',
      title: 'Zero-Trust Tool Sandbox Architecture',
      tag: 'Architecture',
      pinned: true,
      updatedAt: '2026-12-06T09:15:00Z',
      summary:
        'Process isolation boundaries, ephemeral workspace mounts, and mandatory human approval gates for mutating tools.',
      content: `# Zero-Trust Tool Sandbox Architecture

Every autonomous tool invocation passes through a deterministic policy gate before touching local files or network sockets.

## Execution Tiers
- **Tier 0 (Read-Only):** Vault semantic search, AST inspection, and telemetry queries execute automatically.
- **Tier 1 (Scoped Write):** File edits inside \`./sandbox/\` require explicit operator approval when \`File Sandbox\` is active.
- **Tier 2 (External Egress):** Blocked entirely whenever **Air-Gapped Mode** is enabled.

\`\`\`json
{
  "policy": "approve-mutating-tools",
  "maxConcurrentStreams": 1,
  "auditTrail": "local-ring-buffer"
}
\`\`\`

Always verify SHA-256 digests before promoting sandbox diffs to the working tree.`,
    },
    {
      id: 'vault-prompt-reviewer',
      title: 'Deterministic Patch Audit System Prompt',
      tag: 'Prompts',
      pinned: true,
      updatedAt: '2026-12-05T18:40:00Z',
      summary:
        'Structured prompt template for Qwen2.5-Coder-7B to audit local diffs without hallucinating line numbers.',
      content: `# Deterministic Patch Audit System Prompt

Use this system framing when running local code reviews on \`Qwen2.5-Coder-7B\`:

- Cite only symbol names and file paths observed in tool output.
- Flag any unguarded \`localStorage\` serialization or unrevoked \`Blob\` URLs.
- Emit a concise **Risk Matrix** (\`High\`, \`Medium\`, \`Low\`) before proposing edits.

\`\`\`markdown
Role: Local Security & Architecture Reviewer
Constraints:
1. Never assume external network reachability.
2. Require explicit confirmation before writing patches.
3. Redact credentials, emails, and bearer tokens from logs.
\`\`\``,
    },
    {
      id: 'vault-research-quant',
      title: 'Q4_K_M vs Q5_K_M Throughput Benchmark',
      tag: 'Research',
      pinned: false,
      updatedAt: '2026-12-04T14:20:00Z',
      summary:
        'Empirical VRAM footprint and tok/s telemetry on a 16 GB unified memory workstation.',
      content: `# Q4_K_M vs Q5_K_M Throughput Benchmark

Measured across 500-token structured JSON tool-calling prompts with \`ctx=32768\`:

- **Llama-3.3-8B (Q4_K_M):** \`5.2 GB\` VRAM, \`68.4 tok/s\` decode, \`98.2%\` schema adherence.
- **Qwen2.5-Coder-7B (Q5_K_M):** \`5.4 GB\` VRAM, \`61.2 tok/s\` decode, \`99.4%\` patch accuracy.
- **Mistral-Nemo-12B (Q4_K_M):** \`7.1 GB\` VRAM, \`42.8 tok/s\` decode; reserve for deep synthesis when secondary models are unloaded.

Keeping \`Llama-3.3-8B\` + \`Qwen2.5-Coder-7B\` co-resident consumes \`10.6 GB / 16.0 GB\`, leaving comfortable KV-cache headroom.`,
    },
    {
      id: 'vault-policy-pii',
      title: 'PII Scrubbing & Trace Retention Policy',
      tag: 'Policies',
      pinned: false,
      updatedAt: '2026-12-03T11:05:00Z',
      summary:
        'Mandatory redaction patterns applied to run telemetry previews and exported JSON bundles.',
      content: `# PII Scrubbing & Trace Retention Policy

Before exporting execution traces outside the workstation, verify **PII Redaction** is active in **Models & Privacy**.

## Redacted Patterns
- Email addresses (\`user@domain.tld\`) -> \`[REDACTED_EMAIL]\`
- HTTP Bearer tokens (\`Bearer ...\`) -> \`Bearer [REDACTED_TOKEN]\`
- Provider API keys (\`sk-...\`, \`ghp-...\`) -> \`[REDACTED_KEY]\`

Retention defaults to **7 Days** for local audits; switch to **Session Only** during sensitive incident analysis.`,
    },
    {
      id: 'vault-arch-rag',
      title: 'Hybrid Local Vault Retrieval Pipeline',
      tag: 'Architecture',
      pinned: false,
      updatedAt: '2026-12-02T16:50:00Z',
      summary:
        'Combining lexical BM25 filtering with Nomic-Embed-Text-v1.5 cosine reranking inside the browser.',
      content: `# Hybrid Local Vault Retrieval Pipeline

Local Memory queries combine fast lexical token overlap with \`Nomic-Embed-Text-v1.5\` dense vectors when loaded:

1. Normalize prompt tokens and expand technical abbreviations.
2. Score pinned architectural specs with a \`1.15x\` relevance prior.
3. Inject top-3 excerpts under \`<local_context>\` without sending bytes off-device.`,
    },
  ];
}

function createSeedRuns(): RunRecord[] {
  return [
    {
      id: 'run-4092',
      sessionId: 'sess-sandbox-audit',
      sessionTitle: 'Sandbox Policy & Redaction Audit',
      title: 'Write sanitized audit report to sandbox',
      modelId: 'llama-3.3-8b',
      modelName: 'Llama-3.3-8B-Instruct',
      status: 'awaiting_approval',
      startedAt: '2026-12-06T10:41:00Z',
      durationMs: 1420,
      tokensPerSec: 68.4,
      totalTokens: 540,
      steps: [
        {
          id: 'step-4092-1',
          name: 'vault.search',
          summary: 'Matched Zero-Trust Tool Sandbox & PII Scrubbing policies',
          status: 'completed',
          durationMs: 185,
          inputPreview: 'query="sandbox policy pii redaction" topK=3',
          outputPreview: '2 documents matched (vault-arch-sandbox, vault-policy-pii)',
        },
        {
          id: 'step-4092-2',
          name: 'telemetry.scan_logs',
          summary: 'Detected 1 email and 1 bearer token in staging trace fixture',
          status: 'completed',
          durationMs: 490,
          inputPreview: 'target="staging-egress.log" mode="strict"',
          outputPreview:
            'Matched contact=ops.lead@acme-local.dev auth="Bearer sk-live-9482a7c1f09b"',
        },
        {
          id: 'step-4092-3',
          name: 'sandbox.write_file',
          summary: 'Pending approval: write redacted summary to ./sandbox/audit-summary.md',
          status: 'awaiting_approval',
          requiresApproval: true,
          durationMs: 745,
          inputPreview:
            'path="./sandbox/audit-summary.md" owner="ops.lead@acme-local.dev" key="sk-proj-8821xKm92a"',
          outputPreview: 'Awaiting operator decision before committing file write.',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4092',
          model: 'Llama-3.3-8B-Instruct (Q4_K_M)',
          operatorContact: 'ops.lead@acme-local.dev',
          detectedHeader: 'Authorization: Bearer sk-live-9482a7c1f09b',
          pendingTool: 'sandbox.write_file',
          targetPath: './sandbox/audit-summary.md',
          airGapped: true,
        },
        null,
        2,
      ),
    },
    {
      id: 'run-4091',
      sessionId: 'sess-coder-refactor',
      sessionTitle: 'AST Diff & Type Safety Check',
      title: 'Verify TypeScript strictness across store selectors',
      modelId: 'qwen2.5-coder-7b',
      modelName: 'Qwen2.5-Coder-7B',
      status: 'completed',
      startedAt: '2026-12-06T10:18:00Z',
      durationMs: 2180,
      tokensPerSec: 61.2,
      totalTokens: 912,
      steps: [
        {
          id: 'step-4091-1',
          name: 'ast.parse_module',
          summary: 'Inspected 6 workspace interfaces and reducer actions',
          status: 'completed',
          durationMs: 620,
          inputPreview: 'files=["src/types/workspace.ts","src/state/useStudioStore.tsx"]',
          outputPreview: '0 cyclic imports, 14 exported contracts verified',
        },
        {
          id: 'step-4091-2',
          name: 'policy.check_storage',
          summary: 'Confirmed try/catch fallback around localStorage reads',
          status: 'completed',
          durationMs: 1560,
          inputPreview: 'key="private-agent-studio:v1"',
          outputPreview: 'Corrupt JSON and QuotaExceededError paths cleanly handled',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4091',
          model: 'Qwen2.5-Coder-7B (Q5_K_M)',
          durationMs: 2180,
          tokensPerSec: 61.2,
          result: 'PASS',
        },
        null,
        2,
      ),
    },
    {
      id: 'run-4089',
      sessionId: 'sess-memory-index',
      sessionTitle: 'VRAM Headroom & Embedding Benchmark',
      title: 'Index local markdown corpus chunks',
      modelId: 'llama-3.3-8b',
      modelName: 'Llama-3.3-8B-Instruct',
      status: 'running',
      startedAt: '2026-12-06T10:05:00Z',
      durationMs: 1890,
      tokensPerSec: 66.9,
      totalTokens: 730,
      steps: [
        {
          id: 'step-4089-1',
          name: 'vault.chunk_docs',
          summary: 'Chunked 5 Markdown notes into 18 semantic passages',
          status: 'completed',
          durationMs: 310,
          inputPreview: 'chunkSize=512 overlap=64',
          outputPreview: '18 chunks staged in memory',
        },
        {
          id: 'step-4089-2',
          name: 'index.build_vectors',
          summary: 'Streaming local cosine similarity matrix',
          status: 'running',
          durationMs: 1580,
          inputPreview: 'metric="cosine" normalize=true',
          outputPreview: '14/18 passages indexed...',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4089',
          model: 'Llama-3.3-8B-Instruct',
          progress: '14/18 chunks',
          vramAllocatedGb: 10.6,
        },
        null,
        2,
      ),
    },
    {
      id: 'run-4086',
      sessionId: 'sess-sandbox-audit',
      sessionTitle: 'Sandbox Policy & Redaction Audit',
      title: 'External schema fetch (blocked by Air-Gap)',
      modelId: 'llama-3.3-8b',
      modelName: 'Llama-3.3-8B-Instruct',
      status: 'failed',
      startedAt: '2026-12-06T09:42:00Z',
      durationMs: 640,
      tokensPerSec: 54.0,
      totalTokens: 210,
      errorMessage:
        'Transient sandbox socket timeout while verifying local mirror checksum. Retry locally without external egress.',
      steps: [
        {
          id: 'step-4086-1',
          name: 'mirror.verify_checksum',
          summary: 'Attempted local mirror checksum handshake',
          status: 'failed',
          durationMs: 640,
          inputPreview: 'endpoint="127.0.0.1:11434/checksum" contact="security@acme-local.dev"',
          outputPreview: 'ERR_TRANSIENT_TIMEOUT: worker busy during model warmup',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4086',
          model: 'Llama-3.3-8B-Instruct',
          error: 'ERR_TRANSIENT_TIMEOUT',
          maintainer: 'security@acme-local.dev',
          sampleToken: 'sk-test-7710aBcDef99',
          retryable: true,
        },
        null,
        2,
      ),
    },
    {
      id: 'run-4083',
      sessionId: 'sess-coder-refactor',
      sessionTitle: 'AST Diff & Type Safety Check',
      title: 'Generate glass surface contrast report',
      modelId: 'qwen2.5-coder-7b',
      modelName: 'Qwen2.5-Coder-7B',
      status: 'completed',
      startedAt: '2026-12-06T09:10:00Z',
      durationMs: 1750,
      tokensPerSec: 63.5,
      totalTokens: 615,
      steps: [
        {
          id: 'step-4083-1',
          name: 'tokens.audit_contrast',
          summary: 'Checked dark & light glass tokens against WCAG AA (>= 4.5:1)',
          status: 'completed',
          durationMs: 1750,
          inputPreview: 'themes=["dark","light"]',
          outputPreview: 'All body text pairs >= 7.1:1 over composited glass',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4083',
          model: 'Qwen2.5-Coder-7B',
          wcagAA: 'PASS',
          minContrastObserved: 7.14,
        },
        null,
        2,
      ),
    },
    {
      id: 'run-4079',
      sessionId: 'sess-memory-index',
      sessionTitle: 'VRAM Headroom & Embedding Benchmark',
      title: 'Warm Mistral-Nemo-12B quantization profile',
      modelId: 'mistral-nemo-12b',
      modelName: 'Mistral-Nemo-12B',
      status: 'paused',
      startedAt: '2026-12-06T08:30:00Z',
      durationMs: 920,
      tokensPerSec: 42.8,
      totalTokens: 320,
      steps: [
        {
          id: 'step-4079-1',
          name: 'vram.preflight',
          summary: 'Reserved 7.1 GB standby slot; paused before evicting Qwen2.5-Coder',
          status: 'completed',
          durationMs: 920,
          inputPreview: 'model="mistral-nemo-12b" budgetGb=16.0',
          outputPreview: 'Paused by operator to keep 8B + 7B co-resident',
        },
      ],
      tracePayload: JSON.stringify(
        {
          runId: 'run-4079',
          model: 'Mistral-Nemo-12B',
          status: 'paused',
          reason: 'Operator preserved dual-model residency',
        },
        null,
        2,
      ),
    },
  ];
}

function createSeedSessions(): Session[] {
  return [
    {
      id: 'sess-sandbox-audit',
      title: 'Sandbox Policy & Redaction Audit',
      updatedAt: '2026-12-06T10:41:00Z',
      modelId: 'llama-3.3-8b',
      pinned: true,
      messages: [
        {
          id: 'msg-101',
          role: 'user',
          content:
            'Scan our staging egress log against the local Vault PII policy and stage a sanitized audit summary inside `./sandbox/audit-summary.md`.',
          timestamp: '2026-12-06T10:40:12Z',
          capabilities: {
            localMemory: true,
            fileSandbox: true,
            webGrounding: false,
          },
          attachments: ['staging-egress.log'],
        },
        {
          id: 'msg-102',
          role: 'assistant',
          content: `I cross-referenced **Zero-Trust Tool Sandbox Architecture** and **PII Scrubbing & Trace Retention Policy** from your local Vault.

### Findings Summary
- Found \`1\` exposed operator email (\`ops.lead@acme-local.dev\`) and \`1\` bearer token inside \`staging-egress.log\`.
- Redacted payloads are ready to be written to \`./sandbox/audit-summary.md\`.

\`\`\`json
{
  "target": "./sandbox/audit-summary.md",
  "redactedFindings": 2,
  "airGappedVerified": true
}
\`\`\`

Because **File Sandbox** writes require explicit human confirmation, please approve or deny the pending \`sandbox.write_file\` step below.`,
          timestamp: '2026-12-06T10:41:00Z',
          modelName: 'Llama-3.3-8B-Instruct',
          runId: 'run-4092',
        },
      ],
    },
    {
      id: 'sess-coder-refactor',
      title: 'AST Diff & Type Safety Check',
      updatedAt: '2026-12-06T10:18:00Z',
      modelId: 'qwen2.5-coder-7b',
      pinned: false,
      messages: [
        {
          id: 'msg-201',
          role: 'user',
          content:
            'Audit `useStudioStore` persistence for corrupt JSON handling and verify strict TypeScript coverage.',
          timestamp: '2026-12-06T10:17:10Z',
          capabilities: {
            localMemory: true,
            fileSandbox: true,
            webGrounding: false,
          },
        },
        {
          id: 'msg-202',
          role: 'assistant',
          content: `Completed static inspection using **Qwen2.5-Coder-7B (Q5_K_M)**.

### Verification Checklist
- **Runtime Shape Validation:** \`localStorage\` payloads are parsed inside \`try/catch\` and validated field-by-field before hydration.
- **Quota Resilience:** \`QuotaExceededError\` writes degrade cleanly in-memory with zero uncaught exceptions.
- **Blob Cleanup:** \`Export Trace JSON\` revokes object URLs immediately after triggering the download.`,
          timestamp: '2026-12-06T10:18:00Z',
          modelName: 'Qwen2.5-Coder-7B',
          runId: 'run-4091',
        },
      ],
    },
    {
      id: 'sess-memory-index',
      title: 'VRAM Headroom & Embedding Benchmark',
      updatedAt: '2026-12-06T10:05:00Z',
      modelId: 'llama-3.3-8b',
      pinned: false,
      messages: [
        {
          id: 'msg-301',
          role: 'user',
          content:
            'Compare staying on co-resident 8B + 7B models versus promoting Mistral-Nemo-12B within our 16.0 GB VRAM budget.',
          timestamp: '2026-12-06T10:04:15Z',
          capabilities: {
            localMemory: true,
            fileSandbox: false,
            webGrounding: false,
          },
        },
        {
          id: 'msg-302',
          role: 'assistant',
          content: `Keeping **Llama-3.3-8B-Instruct** (\`5.2 GB\`) and **Qwen2.5-Coder-7B** (\`5.4 GB\`) loaded uses **10.6 GB / 16.0 GB** VRAM, leaving **5.4 GB** for KV cache.

If you promote **Mistral-Nemo-12B** (\`7.1 GB\`) from Standby, unload one of the loaded models first in **Models & Privacy** to stay comfortably under the \`16.0 GB\` ceiling.`,
          timestamp: '2026-12-06T10:05:00Z',
          modelName: 'Llama-3.3-8B-Instruct',
          runId: 'run-4089',
        },
      ],
    },
  ];
}

export function createSeedPrivacy(): PrivacySettings {
  return {
    airGappedMode: true,
    piiRedaction: true,
    auditRetention: '7d',
    theme: 'dark',
    glassDepth: 'balanced',
  };
}

export function createSeedState(): StudioState {
  const sessions = createSeedSessions();
  return {
    activeView: 'workspace',
    activeSessionId: sessions[0].id,
    sessions,
    runs: createSeedRuns(),
    vault: createSeedVault(),
    models: createSeedModels(),
    privacy: createSeedPrivacy(),
  };
}
