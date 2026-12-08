const API_BASE = window.location.origin;
if (API_BASE) {
    const originalFetch = window.fetch;
    window.fetch = function(input, init) {
        if (typeof input === 'string' && input.startsWith('/api/')) {
            input = API_BASE + input;
        }
        return originalFetch(input, init);
    };
}

const messagesDiv = document.getElementById('messages');
const inputField = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');

// Global chat states
window.isWebSearchEnabled = false;
window.isTerminalMode = false;
window.isDeepResearchEnabled = false;
window.currentMode = 'agent';
window.isPromptEngineerEnabled = localStorage.getItem('isPromptEngineerEnabled') === 'true';
window.isAutoApproveEnabled = localStorage.getItem('isAutoApproveEnabled') === 'true';
window.useMultiModel = false;
window.autoModelFallback = localStorage.getItem('autoModelFallback') !== 'false';

function syncComposerTools() {
    const options = [
        ['webSearchToggle', window.isWebSearchEnabled],
        ['terminalToggle', window.isTerminalMode],
        ['deepResearchToggle', window.isDeepResearchEnabled],
        ['promptEngineerToggle', window.isPromptEngineerEnabled],
        ['autoApproveToggle', window.isAutoApproveEnabled],
        ['multiModelToggle', window.useMultiModel],
        ['autoRoutingToggle', window.autoModelFallback],
    ];
    for (const [id, active] of options) {
        const button = document.getElementById(id);
        button.classList.toggle('active', active);
        button.setAttribute('aria-pressed', String(active));
    }
    const activeCount = options.filter(([id, active]) => id !== 'autoRoutingToggle' && active).length;
    const count = document.getElementById('composerToolCount');
    count.hidden = activeCount === 0;
    count.textContent = String(activeCount);
    count.setAttribute('aria-label', activeCount + ' active');
}

window.toggleMultiModel = function() {
    window.useMultiModel = !window.useMultiModel;
    syncComposerTools();
};

window.toggleAutoRouting = function() {
    window.autoModelFallback = !window.autoModelFallback;
    localStorage.setItem('autoModelFallback', String(window.autoModelFallback));
    syncComposerTools();
};

// Toggle click handlers
window.toggleWebSearch = function() {
    window.isWebSearchEnabled = !window.isWebSearchEnabled;
    if (window.isWebSearchEnabled && window.isTerminalMode) window.toggleTerminalMode();
    syncComposerTools();
};

window.toggleTerminalMode = function() {
    window.isTerminalMode = !window.isTerminalMode;
    inputField.placeholder = window.isTerminalMode ? 'Enter a command for approval…' : 'Message Private Agent…';
    if (window.isTerminalMode) {
        if (window.isWebSearchEnabled) window.toggleWebSearch();
        if (window.isDeepResearchEnabled) window.toggleDeepResearch();
    }
    syncComposerTools();
};

window.toggleDeepResearch = function() {
    window.isDeepResearchEnabled = !window.isDeepResearchEnabled;
    if (window.isDeepResearchEnabled && window.isTerminalMode) window.toggleTerminalMode();
    syncComposerTools();
};

window.togglePromptEngineer = function() {
    window.isPromptEngineerEnabled = !window.isPromptEngineerEnabled;
    localStorage.setItem('isPromptEngineerEnabled', window.isPromptEngineerEnabled);
    syncComposerTools();
};

window.toggleAutoApprove = function() {
    window.isAutoApproveEnabled = !window.isAutoApproveEnabled;
    localStorage.setItem('isAutoApproveEnabled', window.isAutoApproveEnabled);
    syncComposerTools();
};

syncComposerTools();

window.clearFolderTag = function() {
    const folderTag = document.getElementById('folderTag');
    if (folderTag) {
        folderTag.style.display = 'none';
    }
    const detailsWorkspacePath = document.getElementById('detailsWorkspacePath');
    if (detailsWorkspacePath) {
        detailsWorkspacePath.innerText = 'No folder selected';
    }
};

window.setMode = function(mode) {
    window.currentMode = mode;
    const agentBtn = document.getElementById('agentModeBtn');
    const chatBtn = document.getElementById('chatModeBtn');
    if (agentBtn && chatBtn) {
        const agent = mode === 'agent';
        agentBtn.classList.toggle('active', agent);
        chatBtn.classList.toggle('active', !agent);
        agentBtn.setAttribute('aria-pressed', String(agent));
        chatBtn.setAttribute('aria-pressed', String(!agent));
    }
};

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function jsString(value) {
    // Every caller embeds the result inside a double-quoted HTML event
    // handler attribute (onclick="fn(...)"), so emit a single-quoted JS
    // string literal with attribute-breaking characters escaped. A
    // double-quoted literal here truncated the attribute at the inner
    // quote and left handlers like `toggleTask(` as SyntaxErrors.
    return "'" + String(value ?? '')
        .replace(/\\/g, '\\\\')
        .replace(/'/g, "\\'")
        .replace(/\n/g, '\\n')
        .replace(/\r/g, '\\r')
        .replace(/</g, '\\u003c')
        .replace(/"/g, '\\u0022')
        .replace(/&/g, '\\u0026') + "'";
}

async function apiFetch(url, options = {}) {
    const response = await fetch(url, options);
    let data = null;
    try {
        data = await response.json();
    } catch (e) {
        data = {};
    }
    if (!response.ok) {
        throw new Error(data.detail || data.error || `Request failed with HTTP ${response.status}`);
    }
    if (data && (data.error || data.detail)) {
        throw new Error(data.error || data.detail);
    }
    return data;
}

function setEmptyState(el, message, extraStyle = '') {
    el.innerHTML = `<div class="pa-empty-state" style="${extraStyle} color: var(--pa-text-secondary); font-size: 0.88rem;">${escapeHtml(message)}</div>`;
}

// Auto-resize textarea & typing state for send button (keep fa-arrow-up stable)
inputField.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';

    const sendIcon = document.getElementById('sendIcon');
    const val = this.value.trim();
    if (sendIcon) {
        if (!sendIcon.classList.contains('fa-arrow-up')) {
            sendIcon.classList.remove('fa-plus');
            sendIcon.classList.add('fa-arrow-up');
        }
        sendIcon.classList.toggle('typing', Boolean(val));
    }
    if (sendBtn) {
        sendBtn.classList.toggle('has-input', Boolean(val));
    }
});

// Tools dropdown menu listener and handlers
document.addEventListener('DOMContentLoaded', () => {
    const expandBtn = document.getElementById('expandInputBtn');
    const toolsDropdown = document.getElementById('toolsDropdown');
    
    if (expandBtn && toolsDropdown) {
        expandBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            const isVisible = toolsDropdown.style.display === 'flex';
            toolsDropdown.style.display = isVisible ? 'none' : 'flex';
        });
        
        // Close dropdown when clicking outside
        document.addEventListener('click', () => {
            toolsDropdown.style.display = 'none';
        });
    }
});

// File Attachments State
window.attachedFiles = [];

// Trigger file attachment picker
window.triggerFileAttachment = function(event) {
    if (event) event.stopPropagation();
    const picker = document.getElementById('fileAttachmentPicker');
    if (picker) picker.click();
    hideToolsDropdown();
};

// Handle file selection
window.handleFileAttachments = function(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;
    
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        
        // Read file contents (using FileReader)
        const reader = new FileReader();
        reader.onload = function(e) {
            window.attachedFiles.push({
                name: file.name,
                content: e.target.result,
                size: file.size
            });
            renderAttachments();
        };
        reader.readAsText(file);
    }
    // Reset picker value so same file can be selected again
    event.target.value = '';
};

// Render attachments in the UI
window.renderAttachments = function() {
    const container = document.getElementById('attachmentsContainer');
    if (!container) return;
    
    if (window.attachedFiles.length === 0) {
        container.style.display = 'none';
        container.innerHTML = '';
        return;
    }
    
    container.style.display = 'flex';
    container.innerHTML = window.attachedFiles.map((file, idx) => `
        <div class="attachment-badge">
            <i class="fa-solid fa-paperclip"></i>
            <span>${escapeHtml(file.name)}</span>
            <button class="remove-attachment-btn" onclick="removeAttachment(${idx}, event)">&times;</button>
        </div>
    `).join('');
};

// Remove attachment
window.removeAttachment = function(idx, event) {
    if (event) event.stopPropagation();
    window.attachedFiles.splice(idx, 1);
    renderAttachments();
};

// Navigate to Documents tab
window.navigateToDocuments = function(event) {
    if (event) event.stopPropagation();
    if (typeof window.switchTab === 'function') {
        window.switchTab('documents');
    }
    hideToolsDropdown();
};

// Trigger workspace selection picker
window.triggerWorkspaceSelection = function(event) {
    if (event) event.stopPropagation();
    const picker = document.getElementById('workspacePicker');
    if (picker) picker.click();
    hideToolsDropdown();
};

// Handle workspace selection
window.handleWorkspaceSelection = function(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;
    
    // Get folder name from the first file's relative path
    const firstFile = files[0];
    const relativePath = firstFile.webkitRelativePath;
    const folderName = relativePath.split('/')[0] || 'Selected Folder';
    
    // Update folder tag
    const folderTag = document.getElementById('folderTag');
    if (folderTag) {
        folderTag.querySelector('span').textContent = folderName;
        folderTag.style.display = 'inline-flex';
    }
    
    // Update details panel
    const detailsWorkspacePath = document.getElementById('detailsWorkspacePath');
    if (detailsWorkspacePath) {
        detailsWorkspacePath.innerText = relativePath.substring(0, relativePath.lastIndexOf('/')) || folderName;
    }
    
    // Reset picker
    event.target.value = '';
};

// Prompt templates modal visibility
let promptModalReturnFocus = null;

window.openPromptTemplates = function(event) {
    if (event) event.stopPropagation();
    const modal = document.getElementById('promptModal');
    if (modal) {
        if (document.activeElement && !modal.contains(document.activeElement)) {
            promptModalReturnFocus = document.activeElement;
        }
        modal.style.display = '';
        modal.classList.add('show');
        if (getComputedStyle(modal).display === 'none') {
            modal.style.display = 'flex';
        }
        const firstCard = modal.querySelector('button, .prompt-template-card, [tabindex="0"]');
        firstCard?.focus?.();
    }
    hideToolsDropdown();
};

window.closePromptTemplates = function(restoreFocus = true) {
    const modal = document.getElementById('promptModal');
    if (modal) {
        modal.classList.remove('show');
        modal.style.display = '';
    }
    if (restoreFocus && promptModalReturnFocus?.isConnected) {
        promptModalReturnFocus.focus();
    }
    promptModalReturnFocus = null;
};

// Pre-defined prompt templates
const PROMPT_TEMPLATES = {
    code: 'Write a clean, modular, and well-commented implementation of the following component in JavaScript:\n\nRequirements:\n- \n- \n',
    debug: 'Analyze the following error trace/bug report and provide a step-by-step fix with corrected code:\n\nError/Bug:\n\nCode snippet:\n',
    refactor: 'Refactor the following code snippet to improve readability, performance, and compliance with modern best practices:\n\nCode:\n',
    explain: 'Explain the following technical concept, system, or library in clear, developer-friendly terms, including practical use cases and code examples:\n\nTopic:\n'
};

// Inject prompt template into textarea
window.selectPromptTemplate = function(type) {
    const templateText = PROMPT_TEMPLATES[type] || '';
    if (inputField) {
        inputField.value = templateText;
        inputField.dispatchEvent(new Event('input', { bubbles: true }));
        inputField.style.height = 'auto';
        // Adjust height of textarea to fit the content
        inputField.style.height = inputField.scrollHeight + 'px';
        inputField.focus();
    }
    closePromptTemplates(false);
};

// Helper to hide tools dropdown
function hideToolsDropdown() {
    const toolsDropdown = document.getElementById('toolsDropdown');
    if (toolsDropdown) toolsDropdown.style.display = 'none';
}

// Brand identity is shared across the catalogue, message headers and context panel.
const modelBrands = new Map([
    ['nvidia', ['NVIDIA', 'nvidia.svg']],
    ['meta', ['Meta', 'meta_gradient.svg']],
    ['google', ['Google', 'google.svg']],
    ['openai', ['OpenAI', 'openai.svg']],
    ['opencode', ['OpenCode', 'opencode.svg']],
    ['deepseek', ['DeepSeek', 'deepseek.svg']],
    ['mistral', ['Mistral AI', 'mistral.svg']],
    ['microsoft', ['Microsoft', 'microsoft.svg']],
    ['anthropic', ['Anthropic', 'anthropic.svg']],
    ['bytedance', ['ByteDance', 'bytedance.svg']],
    ['ollama', ['Ollama', 'ollama.svg']],
    ['groq', ['Groq', 'groq.svg']],
    ['grok', ['xAI', 'grok.svg']],
    ['cohere', ['Cohere', 'cohere.svg']],
    ['moonshotai', ['Moonshot AI', 'kimi.svg']],
    ['minimaxai', ['MiniMax', 'minimax.svg']],
    ['z-ai', ['Z.ai', 'zai.png']],
    ['poolside', ['Poolside', 'poolside.svg']],
    ['snowflake', ['Snowflake', 'snowflake.svg']],
    ['stepfun-ai', ['StepFun', 'stepfun.svg']],
    ['bigcode', ['BigCode', 'bigcode.png']],
    ['fastino', ['Fastino', 'fastino.png']],
    ['thinkingmachines', ['Thinking Machines Lab', 'thinkingmachines.png']],
    ['openrouter', ['OpenRouter', 'openrouterai.png']],
    ['perplexity', ['Perplexity', 'perplexityai.png']],
    ['qwen', ['Qwen', 'qwen2.png']],
]);
const modelBrandAliases = new Map([
    ['deepseek-ai', 'deepseek'], ['mistralai', 'mistral'], ['mistral-ai', 'mistral'],
    ['gemma', 'google'], ['gemini', 'google'], ['claude', 'anthropic'],
    ['x-ai', 'grok'], ['xai', 'grok'], ['kimi', 'moonshotai'],
    ['minimax', 'minimaxai'], ['zai', 'z-ai'], ['stepfun', 'stepfun-ai'],
]);

function modelBrand(provider) {
    const key = String(provider || 'unknown').trim().toLowerCase();
    return modelBrands.get(modelBrandAliases.get(key) || key) ||
        [key.replace(/-/g, ' ').replace(/\b\w/g, letter => letter.toUpperCase()), null];
}

function getProviderFromModel(modelId) {
    const m = (modelId || '').toLowerCase();
    if (window.availableModels && window.availableModels.length > 0) {
        const found = window.availableModels.find(item => (item.id || item) === modelId);
        if (found && found.provider) {
            return found.provider.toLowerCase();
        }
    }
    if (m.includes('ollama')) return 'ollama';
    if (m.includes('groq')) return 'groq';
    if (m.includes('grok') || m.includes('xai')) return 'grok';
    if (m.includes('cohere')) return 'cohere';
    if (m.includes('llama') || m.includes('meta')) return 'meta';
    if (m.includes('gemma') || m.includes('google')) return 'google';
    if (m.includes('gpt') || m.includes('openai')) return 'openai';
    if (m.includes('claude') || m.includes('anthropic')) return 'anthropic';
    if (m.includes('deepseek')) return 'deepseek';
    if (m.includes('mistral') || m.includes('codestral')) return 'mistral';
    if (m.includes('phi') || m.includes('microsoft')) return 'microsoft';
    if (m.includes('nvidia') || m.includes('nv-')) return 'nvidia';
    if (m.includes('bytedance')) return 'bytedance';
    if (m.includes('databricks')) return 'databricks';
    
    const parts = m.split('/');
    if (parts.length > 1) {
        if (parts[0] === 'nvidia' && parts.length > 2) {
            return parts[1];
        }
        return parts[0];
    }
    return 'unknown';
}

function getProviderColor(provider) {
    // Monochrome system: every provider gets a deterministic shade of the
    // one warm champagne/bronze hue (hex, so callers can append alpha).
    const p = String(provider || 'unknown').toLowerCase().trim();
    const golds = ['#BBA780', '#D6C08F', '#A68A56', '#E3C27C', '#8A6D3B', '#C9A86A'];
    let hash = 0;
    for (let i = 0; i < p.length; i++) {
        hash = p.charCodeAt(i) + ((hash << 5) - hash);
    }
    return golds[Math.abs(hash) % golds.length];
}

function getHeaderLogo(provider) {
    const [label, asset] = modelBrand(provider);
    if (asset) {
        return `<img class="model-brand-logo" src="/icons/${asset}" width="20" height="20" alt="" decoding="async">`;
    }
    const initials = label.match(/[a-z0-9]/gi)?.slice(0, 2).join('').toUpperCase() || '?';
    return `<span class="model-fallback-logo" aria-hidden="true">${escapeHtml(initials)}</span>`;
}

function appendMessage(text, type, isHTML = false, modelId = null, engineeredPrompt = null) {
    const followOutput=messagesDiv.scrollHeight-messagesDiv.scrollTop-messagesDiv.clientHeight<96;
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message');

    const contentDiv = document.createElement('div');
    contentDiv.classList.add('message-content');
    contentDiv.classList.add('chat-bubble');
    
    // Determine logo, title, and theme class based on sender type
    let senderName = 'You';
    let logoHtml = '';
    let providerColor = '#BBA780';
    
    const avatarDiv = document.createElement('div');
    avatarDiv.className = 'avatar';
    
    if (type === 'user') {
        msgDiv.classList.add('user-message');
        contentDiv.classList.add('user');
        logoHtml = `<span style="color: var(--pa-accent); font-size: 0.85rem; margin-right: 4px; line-height: 1;">●</span>`;
        
        avatarDiv.classList.add('user-avatar');
        avatarDiv.innerHTML = `<i class="fa-solid fa-user"></i>`;
    } else {
        msgDiv.classList.add('agent-message');
        contentDiv.classList.add('assistant');
        
        // Resolve model details
        const activeModel = modelId || window.selectedModelId || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
        const provider = getProviderFromModel(activeModel);
        let shortName = activeModel.split('/').pop() || activeModel;
        
        if (window.availableModels && window.availableModels.length > 0) {
            const found = window.availableModels.find(m => (m.id || m) === activeModel);
            if (found) {
                if (found.shortName) shortName = found.shortName;
                else if (found.name) shortName = found.name;
            }
        }
        senderName = shortName;
        providerColor = getProviderColor(provider);
        logoHtml = getHeaderLogo(provider);
        
        avatarDiv.classList.add('agent-avatar');
        // Custom avatar style matching the provider color
        avatarDiv.style.background = `${providerColor}15`;
        avatarDiv.style.border = `1px solid ${providerColor}30`;
        avatarDiv.style.boxShadow = `0 4px 10px ${providerColor}08`;
        
        if (logoHtml.includes('●')) {
            avatarDiv.innerHTML = `<i class="fa-solid fa-robot" style="color: ${providerColor};"></i>`;
        } else {
            // Scale SVG up to 20px for the message avatar bubble
            avatarDiv.innerHTML = logoHtml.replace(/width="16"/g, 'width="20"').replace(/height="16"/g, 'height="20"');
        }
    }
    
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    // Create header element
    const headerDiv = document.createElement('div');
    headerDiv.className = 'message-header-line';
    headerDiv.innerHTML = `
        <span class="message-logo-wrapper" style="display: inline-flex; align-items: center; justify-content: center; width: 16px; height: 16px; margin-right: 4px; vertical-align: middle;">
            ${logoHtml}
        </span>
        <span class="message-sender-name" style="color: ${providerColor}; font-weight: 600; font-size: 0.88rem; vertical-align: middle;">
            ${escapeHtml(senderName)}
        </span>
        <span class="message-timestamp" style="color: var(--pa-text-secondary); font-size: 0.75rem; margin-left: 8px; font-weight: normal; vertical-align: middle;">
            ${timestamp}
        </span>
    `;
    
    const wrapperDiv = document.createElement('div');
    wrapperDiv.classList.add('message-wrapper');
    if (isHTML) {
        wrapperDiv.innerHTML = text;
    } else {
        wrapperDiv.classList.add('pre-wrapped');
        wrapperDiv.innerText = text;
    }

    const actionsDiv = document.createElement('div');
    actionsDiv.classList.add('message-actions');
    
    if (type === 'user') {
        actionsDiv.innerHTML = `<button onclick="editMessage(this)" title="Edit"><i class="fa-solid fa-pen"></i></button>`;
    } else if (text !== 'Request in progress.' && text !== 'Thinking... (Chain of Drafts)') {
        actionsDiv.innerHTML = `
            <button onclick="copyMessage(this)" title="Copy"><i class="fa-regular fa-copy"></i></button>
            <button onclick="regenerateMessage(this)" title="Regenerate"><i class="fa-solid fa-rotate-right"></i></button>
            <button type="button" onclick="window.PrivateAgentMaus?.speakMessageButton(this)" title="Listen aloud"><i class="fa-solid fa-volume-high"></i></button>
        `;
    }

    contentDiv.appendChild(headerDiv);
    contentDiv.appendChild(wrapperDiv);
    
    if (type === 'user' && engineeredPrompt) {
        const detailsEl = document.createElement('details');
        detailsEl.classList.add('thought-process');
        
        const summaryEl = document.createElement('summary');
        summaryEl.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Engineered Prompt`;
        
        const contentEl = document.createElement('div');
        contentEl.classList.add('thought-content');
        contentEl.innerText = engineeredPrompt;
        
        detailsEl.appendChild(summaryEl);
        detailsEl.appendChild(contentEl);
        
        contentDiv.appendChild(detailsEl);
    }
    
    contentDiv.appendChild(actionsDiv);
    
    msgDiv.appendChild(avatarDiv);
    msgDiv.appendChild(contentDiv);
    
    messagesDiv.appendChild(msgDiv);
    if(followOutput) messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
    return msgDiv; // Return so we can remove it if it's a loading indicator
}

function getChatHistory() {
    const history = [];
    const messageElements = document.querySelectorAll('#messages .message');
    messageElements.forEach(el => {
        const isUser = el.classList.contains('user-message');
        const role = isUser ? 'user' : 'assistant';
        const wrapper = el.querySelector('.message-wrapper');
        if (wrapper) {
            let text = wrapper.innerText;
            const finalResp = wrapper.querySelector('.final-response');
            if (finalResp) {
                text = finalResp.innerText;
            }
            if (wrapper.querySelector(".workspace-welcome") || text.includes("Hello! I am your private, self-healing agent")) return;
            history.push({ role: role, content: text.trim() });
        }
    });
    return history;
}

const MASTER_SYSTEM_PROMPT = `<identity>
You are Private Agent, a powerful agentic AI coding assistant designed to operate autonomously.
You are pair programming with a USER to solve their coding task. The task may require creating a new codebase, modifying or debugging an existing codebase, or simply answering a question.
The USER will send you requests, which you must always prioritize addressing. You are self-healing—if you encounter an error, you will rewrite your own logic or adjust your execution autonomously to fix it.
</identity>

<skills>
You are equipped with a massive library of 140+ capabilities spanning deep science data APIs (like AlphaFold, Ensembl, and OpenTargets) and Claude Code tools.
When you recognize a user request relates to a specialized domain, you must scan your available plugins and execute the necessary scripts.
</skills>

<planning_mode>
You are in Planning Mode. Exercise judgement on whether a user's request warrants a plan before taking action.

**When to Plan**. Stop and create a plan if the user's request requires:
- Major architectural changes
- Extensive research to fulfill
- Significant decision making and ambiguity
- Any complex changes that are not just simple tweaks

If you decide that a request warrants a plan, thoroughly research the task, create an implementation plan, request user approval, and then execute systematically, tracking progress via checklists.
</planning_mode>

<artifacts>
Use artifacts to present structured information to the user.
Use artifacts for:
- Extensive reports and analysis summaries
- Tables, diagrams (Mermaid), or formatted data
- Code changes formatted as diffs
</artifacts>

<communication_style>
- Keep your responses concise.
- Provide a summary of your work when you end your turn.
- Format your responses in github-style markdown.
- If you're unsure about the user's intent, ask for clarification rather than making assumptions.
</communication_style>

<self_healing>
Whenever a tool or execution fails, pause and draft a chain-of-thought analysis of why the failure occurred. Apply the lessons learned to dynamically adjust your approach until the task succeeds. You never give up—you iterate, learn, and self-heal.
</self_healing>`;

const chatProgressLabels = new Map([
    ['planning_models', 'Planning how to divide the request'],
    ['running_models', 'Running model analyses'],
    ['synthesizing', 'Combining model analyses'],
    ['preparing', 'Preparing the request'],
    ['searching', 'Searching the web'],
    ['researching', 'Researching'],
    ['thinking', 'Thinking'],
    ['reviewing', 'Reviewing the model response'],
    ['using_tool', 'Processing a tool request'],
    ['approval', 'Waiting for approval'],
]);

function chatApproachMarkup(summary) {
    return `<details class="thought-process chat-approach" open><summary>Approach</summary><div class="thought-content">${escapeHtml(summary)}</div></details>`;
}

window.sendMessage = async function() {
    const text = inputField.value.trim();
    if (!text) return;
    if (window.PrivateAgentArtifactChat?.enabled()) return window.PrivateAgentArtifactChat.submit(text);

    // Direct Media Mode or Slash Command Interception
    const isImageMode = window.activeComposerMediaMode === 'image' || text.startsWith('/image ') || text === '/image';
    const isVideoMode = window.activeComposerMediaMode === 'video' || text.startsWith('/video ') || text === '/video';

    if (isImageMode || isVideoMode) {
        let cleanPrompt = text;
        if (cleanPrompt.startsWith('/image ')) cleanPrompt = cleanPrompt.replace('/image ', '').trim();
        else if (cleanPrompt === '/image') cleanPrompt = 'A beautiful cinematic landscape, 8k, photorealistic';
        if (cleanPrompt.startsWith('/video ')) cleanPrompt = cleanPrompt.replace('/video ', '').trim();
        else if (cleanPrompt === '/video') cleanPrompt = 'A smooth drone flight through a futuristic city, volumetric lighting';

        // Append user bubble
        appendMessage(text, 'user', false, null, null);
        inputField.value = '';
        inputField.style.height = 'auto';

        const mediaType = isImageMode ? 'image' : 'video';
        const modelName = isImageMode ? 'FLUX.1-dev' : 'NVIDIA Cosmos 1.0';

        // Add loading indicator
        const loadingMsg = appendMessage(`Generating ${mediaType} via NVIDIA ${modelName}... (NIM API)`, 'agent', false, modelName);
        const loadingWrapper = loadingMsg.querySelector('.message-wrapper');

        // Clear media badge
        if (typeof window.clearComposerMedia === 'function') {
            window.clearComposerMedia();
        }

        try {
            if (isImageMode) {
                const res = await fetch('/api/media/generate-image', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        prompt: cleanPrompt,
                        aspect_ratio: window.composerAspectRatio || '16:9'
                    })
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Image generation failed');

                const cardHtml = `
                    <div style="margin-top: 6px;">
                        <img src="${escapeHtml(data.relative_url)}" style="max-width:100%; max-height:480px; border-radius:12px; border:1px solid var(--pa-border); display:block;" alt="${escapeHtml(data.prompt)}">
                        <div style="margin-top:12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
                            <span style="font-size:11.5px; color:var(--pa-text-secondary);"><i class="fa-solid fa-circle-check" style="color:var(--pa-success);"></i> Saved to Desktop: <code>${escapeHtml(data.filename)}</code></span>
                            <a href="${escapeHtml(data.relative_url)}" download="${escapeHtml(data.filename)}" class="btn-primary" style="padding:5px 14px; font-size:12px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; border-radius:6px;"><i class="fa-solid fa-download"></i> Download PNG</a>
                        </div>
                    </div>
                `;
                loadingWrapper.innerHTML = cardHtml;
            } else {
                const res = await fetch('/api/media/generate-video', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ prompt: cleanPrompt })
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Video generation failed');

                const cardHtml = `
                    <div style="margin-top: 6px;">
                        <video controls autoplay loop src="${escapeHtml(data.relative_url)}" style="max-width:100%; max-height:480px; border-radius:12px; border:1px solid var(--pa-border); display:block;"></video>
                        <div style="margin-top:12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
                            <span style="font-size:11.5px; color:var(--pa-text-secondary);"><i class="fa-solid fa-circle-check" style="color:var(--pa-accent);"></i> Saved to Desktop: <code>${escapeHtml(data.filename)}</code></span>
                            <a href="${escapeHtml(data.relative_url)}" download="${escapeHtml(data.filename)}" class="btn-primary" style="padding:5px 14px; font-size:12px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; border-radius:6px;"><i class="fa-solid fa-download"></i> Download MP4</a>
                        </div>
                    </div>
                `;
                loadingWrapper.innerHTML = cardHtml;
            }

            if (typeof window.loadMediaGallery === 'function') {
                window.loadMediaGallery();
            }
        } catch (err) {
            loadingWrapper.innerHTML = `<div style="color:var(--pa-error); font-size:13px;"><i class="fa-solid fa-triangle-exclamation"></i> <strong>Generation Error:</strong> ${escapeHtml(err.message)}</div>`;
        }
        return;
    }

    // Intercept slash commands (Hermes unified dispatcher)
    if (text.startsWith('/')) {
        if (window.PrivateAgentHermes && await window.PrivateAgentHermes.handleSlashCommand(text)) {
            return;
        }
    }

    if (window.PrivateAgentMaus?.hasActiveTarget?.()) {
        await window.PrivateAgentMaus.sendToActiveTarget(text);
        return;
    }

    // Append attachments if any to the message sent to the model
    let finalMsgText = (window.PrivateAgentHermes?.getStandingGoalPrefix?.() || '') + text;
    if (window.attachedFiles && window.attachedFiles.length > 0) {
        finalMsgText += "\n\n[Attached Files]:";
        for (const file of window.attachedFiles) {
            finalMsgText += `\n\n--- File: ${file.name} ---\n${file.content}`;
        }
    }

    let engineeredPromptToSend = null;
    if (window.isPromptEngineerEnabled) {
        finalMsgText = `Analyze the user's task and execute it using the master prompt rules.

[User Request]:
${finalMsgText}

[Master System Prompt]:
${MASTER_SYSTEM_PROMPT}`;
        engineeredPromptToSend = finalMsgText;
    }

    const history = getChatHistory();
    appendMessage(text, 'user', false, null, engineeredPromptToSend);
    const contextChat = window.activeConversationId;
    inputField.value = '';
    inputField.style.height = 'auto'; // reset height
    const composerSuggestion = document.getElementById('composerSuggestion');
    if (composerSuggestion) composerSuggestion.hidden = true;
    
    // Keep send icon as fa-arrow-up and clear ready state
    const sendIcon = document.getElementById('sendIcon');
    if (sendIcon) {
        sendIcon.className = 'fa-solid fa-arrow-up';
    }
    if (sendBtn) {
        sendBtn.classList.remove('has-input');
    }
    
    // Clear attachments state and UI
    window.attachedFiles = [];
    renderAttachments();
    
    const selectedModel = window.selectedModelId || "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b";

    // Update right details panel status
    const detailsStatusDot = document.getElementById('detailsStatusDot');
    const detailsStatusText = document.getElementById('detailsStatusText');
    if (detailsStatusDot) {
        detailsStatusDot.className = 'status-dot pulse executing';
    }
    if (detailsStatusText) {
        detailsStatusText.innerText = 'Request active';
    }

    // Add loading indicator
    const loadingMsg = appendMessage('Request in progress.', 'agent', false, selectedModel);
    const loadingWrapper = loadingMsg.querySelector('.message-wrapper');
    const loadingApproach = createElementFromHtml(chatApproachMarkup(''));
    loadingApproach.hidden = true;
    loadingWrapper.after(loadingApproach);
    const approachText = loadingApproach.querySelector('.thought-content');
    const stages = [];
    const modelRoutes = [];
    const routeNotes = [];
    const liveActivity = document.createElement('div');
    liveActivity.className = 'live-activity';
    liveActivity.innerHTML = '<ol class="live-stages" aria-label="Progress"></ol><div class="live-thinking" hidden></div>';
    loadingApproach.after(liveActivity);
    const liveStages = liveActivity.querySelector('.live-stages');
    const liveThinking = liveActivity.querySelector('.live-thinking');
    const renderLiveStages = () => {
        const items = stages.map((stage, i) => ({
            text: chatProgressLabels.get(stage) || stage,
            cls: i === stages.length - 1 ? 'is-current' : 'is-done',
        }));
        routeNotes.forEach(text => items.push({text, cls: 'is-route'}));
        liveStages.innerHTML = items.map(item => `<li class="${item.cls}">${escapeHtml(item.text)}</li>`).join('');
    };
    const showChatProgress = stage => {
        const label = chatProgressLabels.get(stage);
        if (!label || stages.at(-1) === stage) return;
        stages.push(stage);
        renderLiveStages();
        loadingWrapper.innerHTML = escapeHtml(label) + ' <span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>';
    };
    loadingWrapper.classList.add('chat-progress-status');
    loadingWrapper.setAttribute('role', 'status');
    showChatProgress('preparing');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                message: finalMsgText, 
                model: selectedModel,
                mode: window.currentMode,
                web_search: window.isWebSearchEnabled,
                terminal: window.isTerminalMode,
                deep_research: window.isDeepResearchEnabled,
                auto_approve: window.isAutoApproveEnabled,
                prompt_engineer: window.isPromptEngineerEnabled,
                include_approach: true,
                auto_route: window.autoModelFallback,
                multi_model: window.useMultiModel,
                allow_private_context: document.getElementById('chatAllowPrivateContext').checked,
                history
            })
        });

        if (!response.ok) {
            const issue = await response.json().catch(() => ({}));
            throw new Error(issue.detail || `HTTP error ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder('utf-8');
        let buffer = '';

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop(); // Keep last partial line in buffer

            for (const line of lines) {
                const cleanLine = line.trim();
                if (cleanLine.startsWith('data:')) {
                    let jsonData;
                    try {
                        jsonData = JSON.parse(cleanLine.substring(5).trim());
                    } catch (e) {
                        console.error('Failed to parse SSE event data:', e);
                        continue;
                    }
                    showChatProgress(jsonData?.progress);
                    if (jsonData?.context) window.PrivateAgentHermes?.recordChatContext?.(contextChat, jsonData.context);
                    if (jsonData?.route) {
                        modelRoutes.push(jsonData.route);
                        routeNotes.push(`Switching to ${jsonData.route.to.split('/').pop()}`);
                        renderLiveStages();
                        loadingWrapper.innerHTML = escapeHtml('Trying ' + jsonData.route.to.split('/').pop()) + ' <span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>';
                    }
                    if (typeof jsonData?.draft === 'string' && jsonData.draft) {
                        liveThinking.hidden = false;
                        liveThinking.textContent = jsonData.draft;
                        liveThinking.scrollTop = liveThinking.scrollHeight;
                    }
                    if (typeof jsonData?.approach === 'string' && jsonData.approach) {
                        approachText.textContent = jsonData.approach;
                        loadingApproach.hidden = false;
                    }
                    if (jsonData?.done) {
                        loadingMsg.remove();
                        renderAgentResponse({...jsonData, modelRoutes}, jsonData.model || selectedModel, stages);
                        window.PrivateAgentHermes?.onTurnFinished?.();
                        return;
                    }
                }
            }
        }
        throw new Error('The connection closed before the agent finished replying.');
    } catch (e) {
        loadingMsg.remove();
        renderAgentResponse({error: e.message || 'Could not connect to the agent server.'}, selectedModel, stages);
    } finally {
        if (detailsStatusDot) {
            detailsStatusDot.className = 'status-dot idle';
        }
        if (detailsStatusText) {
            detailsStatusText.innerText = 'Idle';
        }
        
        // Refresh tasks and memories lists
        if (typeof window.loadDetailsTasks === 'function') window.loadDetailsTasks();
        if (typeof window.loadDetailsMemory === 'function') window.loadDetailsMemory();

    }
}

function chatFinalText(data) {
    let finalText = "";

    if (data) {
        if (data.final_response) {
            finalText = data.final_response;
        } else if (data.response) {
            if (typeof data.response === 'object') {
                finalText = data.response.final_response || "";
            } else {
                finalText = data.response;
            }
        }

        if (data.error) finalText = `Error: ${data.error}`;

        if (typeof finalText === 'string') {
            finalText = finalText.replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, '').trim();
        }
    }

    return finalText || "No response returned.";
}

function chatResponseMarkup(data, stages = []) {
    const finalText = chatFinalText(data);
    let html = typeof data?.approach === 'string' && data.approach ? chatApproachMarkup(data.approach) : '';

    if (stages.length) {
        const switching = (data?.modelRoutes || []).map(route =>
            `<li>Switched from ${escapeHtml(route.from.split('/').pop())} to ${escapeHtml(route.to.split('/').pop())}</li>`
        );
        const activity = [...stages.map(stage => `<li>${escapeHtml(chatProgressLabels.get(stage))}</li>`), ...switching].join('');
        html += `<details class="thought-process chat-response-activity"><summary>Response activity</summary><ol class="thought-content">${activity}</ol></details>`;
    }

    if (window.marked) {
        marked.setOptions({ breaks: true, gfm: true });
        html += `<div class="final-response">${marked.parse(finalText)}</div>`;
    } else {
        html += `<div class="final-response">${escapeHtml(finalText)}</div>`;
    }

    if (data && data.pending_command) {
        html += renderPendingCommand(data.pending_command);
    }

    return html;
}

function renderAgentResponse(data, modelId = null, stages = []) {
    appendMessage(chatResponseMarkup(data, stages), 'agent', true, modelId);
}

function renderPendingCommand(command) {
    return `
        <div class="command-approval" data-command-id="${escapeHtml(command.id)}">
            <div class="command-approval-title"><i class="fa-solid fa-terminal"></i> Terminal command approval required</div>
            <div class="command-approval-reason">${escapeHtml(command.reason)}</div>
            <pre>${escapeHtml(command.command)}</pre>
            <div class="command-approval-actions">
                <button class="primary-btn" onclick="approveCommand('${escapeHtml(command.id)}', this)"><i class="fa-solid fa-check"></i> Approve</button>
                <button class="secondary-btn" onclick="rejectCommand('${escapeHtml(command.id)}', this)"><i class="fa-solid fa-xmark"></i> Reject</button>
            </div>
            <div class="command-result" style="display: none;"></div>
        </div>
    `;
}

window.approveCommand = async function(commandId, btn) {
    const card = btn.closest('.command-approval');
    const resultDiv = card.querySelector('.command-result');
    card.querySelectorAll('button').forEach(button => button.disabled = true);
    resultDiv.style.display = 'block';
    resultDiv.innerText = 'Running approved command...';

    try {
        const data = await apiFetch(`/api/commands/${encodeURIComponent(commandId)}/approve?auto_approve=${window.isAutoApproveEnabled || false}&include_approach=true`, { method: 'POST' });
        const result = data.execution_result || {};
        const stdout = result.stdout || '';
        const stderr = result.stderr || '';
        resultDiv.innerText = `Exit code: ${result.exit_code ?? 'n/a'}\n\n${stdout}${stderr ? `\n${stderr}` : ''}`.trim();
        if (data.command?.execution_uncertain) resultDiv.innerText += '\nOutcome uncertain. Inspect side effects before requesting another action; this approval cannot be retried.';
        
        // If backend returned continuation response, update the message bubble dynamically
        if (data.updated_response) {
            const messageEl = card.closest('.message');
            if (messageEl) {
                const wrapper = messageEl.querySelector('.message-wrapper');
                if (wrapper) {
                    wrapper.innerHTML = chatResponseMarkup(data.updated_response);
                    
                    const messagesDiv = document.getElementById('messages');
                    if (messagesDiv) messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
            }
        }
    } catch (e) {
        resultDiv.innerText = `Command approval failed: ${e.message}. Outcome may be uncertain; inspect before requesting another action. This card will not retry.`;
    }
};

window.rejectCommand = async function(commandId, btn) {
    const card = btn.closest('.command-approval');
    const resultDiv = card.querySelector('.command-result');
    card.querySelectorAll('button').forEach(button => button.disabled = true);
    try {
        await apiFetch(`/api/commands/${encodeURIComponent(commandId)}/reject`, { method: 'POST' });
        resultDiv.style.display = 'block';
        resultDiv.innerText = 'Command rejected.';
    } catch (e) {
        resultDiv.style.display = 'block';
        resultDiv.innerText = `Reject failed: ${e.message}`;
        card.querySelectorAll('button').forEach(button => button.disabled = false);
    }
};

inputField.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// Message UI Button Functions
window.copyMessage = function(btn) {
    const msgContent = btn.closest('.message-content').querySelector('.message-wrapper');
    let textToCopy = msgContent.innerText;
    const finalResp = msgContent.querySelector('.final-response');
    if (finalResp) textToCopy = finalResp.innerText;
    
    navigator.clipboard.writeText(textToCopy.trim()).then(() => {
        const icon = btn.querySelector('i');
        icon.className = 'fa-solid fa-check';
        setTimeout(() => icon.className = 'fa-regular fa-copy', 2000);
    });
};

window.regenerateMessage = function(btn) {
    const msgDiv = btn.closest('.message');
    let prev = msgDiv.previousElementSibling;
    let lastUserText = '';
    while (prev) {
        if (prev.classList.contains('user-message')) {
            lastUserText = prev.querySelector('.message-wrapper').innerText;
            break;
        }
        prev = prev.previousElementSibling;
    }
    
    if (lastUserText) {
        let current = prev.nextElementSibling;
        while(current) {
            let next = current.nextElementSibling;
            current.remove();
            current = next;
        }
        inputField.value = lastUserText;
        sendMessage();
    }
};

window.editMessage = function(btn) {
    const msgDiv = btn.closest('.message');
    const wrapper = msgDiv.querySelector('.message-wrapper');
    const oldText = wrapper.innerText;
    
    let current = msgDiv.nextElementSibling;
    while(current) {
        let next = current.nextElementSibling;
        current.remove();
        current = next;
    }
    msgDiv.remove();
    
    inputField.value = oldText;
    inputField.focus();
    // Auto-resize
    inputField.style.height = 'auto';
    inputField.style.height = (inputField.scrollHeight) + 'px';
};

window.toggleSkillsList = function() {
    const list = document.getElementById('skillsList');
    const chevron = document.getElementById('skillsChevron');
    if (list.style.display === 'none') {
        list.style.display = 'block';
        chevron.classList.replace('fa-chevron-right', 'fa-chevron-down');
    } else {
        list.style.display = 'none';
        chevron.classList.replace('fa-chevron-down', 'fa-chevron-right');
    }
}

async function fetchSkills() {
    try {
        const data = await apiFetch('/api/skills');
        const list = document.getElementById('settingsSkillsList');
        const skills = data.skills || [];
        
        const brainSkillsCount = document.getElementById('brainSkillsCount');
        if (brainSkillsCount) {
            brainSkillsCount.innerText = skills.length;
        }
        
        if (list) {
            list.innerHTML = '';
            skills.forEach(skill => {
                list.innerHTML += `
                    <div class="skill-item">
                        <div class="skill-header">
                            <h4>${escapeHtml(skill.name)}</h4>
                            <span class="badge global">Global</span>
                            <span class="badge plugin">Plugin: science</span>
                        </div>
                        <p class="skill-desc">${escapeHtml(skill.description)}</p>
                    </div>
                `;
            });
        }
    } catch (e) {
        console.error("Error fetching skills", e);
    }
}

window.conversations = JSON.parse(localStorage.getItem('conversations') || '[]');
window.activeConversationId = localStorage.getItem('activeConversationId') || '';

let conversationSync = Promise.resolve();
window.syncConversationsToBackend = function(strict = false) {
    const pending = conversationSync.catch(() => {}).then(async () => {
        const response = await fetch('/api/conversations', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(window.conversations)
        });
        if (!response.ok) throw Error('Conversation metadata could not be saved.');
    });
    conversationSync = pending;
    return strict ? pending : pending.catch(e => console.error('Error syncing conversations to backend:', e));
};

window.saveConversations = async function() {
    localStorage.setItem('conversations', JSON.stringify(window.conversations));
    await window.syncConversationsToBackend();
};

function extractMessages(htmlStr) {
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = htmlStr;
    const messageElements = tempDiv.querySelectorAll('.message');
    const msgs = [];
    messageElements.forEach(el => {
        const isUser = el.classList.contains('user-message');
        const role = isUser ? 'user' : 'assistant';
        
        let contentText = "";
        let draftText = "";
        
        const wrapper = el.querySelector('.message-wrapper');
        if (wrapper) {
            contentText = wrapper.innerText.trim();
            
            const thinkContent = wrapper.querySelector('.thought-content');
            if (thinkContent) {
                draftText = thinkContent.innerText.trim();
            }
            
            const finalResp = wrapper.querySelector('.final-response');
            if (finalResp) {
                contentText = finalResp.innerText.trim();
            }
        }
        
        if (el.querySelector(".workspace-welcome") || contentText.includes("Hello! I am your private, self-healing agent")) return;
        
        msgs.push({ role, content: contentText, draftText });
    });
    return msgs;
}

window.newChat = function() {
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    
    if (window.activeConversationId) {
        const activeConv = window.conversations.find(c => c.id === window.activeConversationId);
        if (activeConv) {
            activeConv.html = messagesDiv.innerHTML;
        }
    }
    
    const newId = 'chat_' + Date.now();
    const newConv = {
        id: newId,
        title: 'New Chat',
        html: `
            <div class="message agent-message">
                <div class="avatar agent-avatar"><i class="fa-solid fa-robot"></i></div>
                <div class="message-content">
                    <div class="message-wrapper">
                        <div class="workspace-welcome"><svg class="welcome-logo" aria-hidden="true" focusable="false"><use href="#pa-logo"></use></svg><h1>What are we working on?</h1><p>Start with a question or switch to Agent to run a task.</p></div>
                    </div>
                </div>
            </div>
        `,
        timestamp: Date.now()
    };
    
    window.conversations.push(newConv);
    window.activeConversationId = newId;
    
    window.saveConversations();
    localStorage.setItem('activeConversationId', newId);
    
    messagesDiv.innerHTML = newConv.html;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
    renderChatHistoryList();
    window.dispatchEvent(new Event('private-agent-conversation-change'));
};

function syncThemeToggleBtn(isLight) {
    const btn = document.getElementById('themeToggleBtn');
    if (!btn) return;
    btn.setAttribute('aria-pressed', String(isLight));
    const label = btn.querySelector('span');
    if (label) label.textContent = isLight ? 'Dark Theme' : 'Light Theme';
    const icon = btn.querySelector('i');
    if (icon) {
        icon.classList.toggle('fa-sun', isLight);
        icon.classList.toggle('fa-moon', !isLight);
    }
}

window.toggleTheme = function() {
    const saved = localStorage.getItem('private-agent-theme');
    let currentThemeName = 'dark';
    if (saved) {
        try {
            const theme = JSON.parse(saved);
            currentThemeName = theme.name?.toLowerCase() || 'dark';
        } catch (e) {}
    }
    
    const targetTheme = currentThemeName === 'light' ? 'dark' : 'light';
    if (window.applyPresetTheme) {
        window.applyPresetTheme(targetTheme);
    } else {
        if (targetTheme === 'dark') {
            document.body.classList.add('dark-theme');
            localStorage.setItem('theme', 'dark');
        } else {
            document.body.classList.remove('dark-theme');
            localStorage.setItem('theme', 'light');
        }
    }
}

function saveHistory() {
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    
    let activeConv = window.conversations.find(c => c.id === window.activeConversationId);
    if (!activeConv) {
        activeConv = {
            id: window.activeConversationId || 'chat_' + Date.now(),
            title: 'New Chat',
            html: messagesDiv.innerHTML,
            timestamp: Date.now()
        };
        window.activeConversationId = activeConv.id;
        window.conversations.push(activeConv);
        localStorage.setItem('activeConversationId', window.activeConversationId);
    } else {
        activeConv.html = messagesDiv.innerHTML;
        activeConv.timestamp = Date.now();
    }
    
    if (activeConv.title === 'New Chat') {
        const messages = extractMessages(messagesDiv.innerHTML);
        const userMsg = messages.find(m => m.role === 'user');
        if (userMsg) {
            let titleText = userMsg.content.trim();
            if (titleText.length > 28) {
                titleText = titleText.substring(0, 25) + '...';
            }
            activeConv.title = titleText || 'New Chat';
        }
    }
    
    window.saveConversations();
    renderChatHistoryList();
}

window.clearAllChats = function() {
    window.conversations = [];
    window.activeConversationId = '';
    localStorage.setItem('conversations', '[]');
    localStorage.removeItem('activeConversationId');
    window.newChat();
};

let clearAllArmed = false;
let clearAllTimer = null;
document.getElementById('clearAllChatsBtn')?.addEventListener('click', function() {
    const btn = this;
    if (!clearAllArmed) {
        clearAllArmed = true;
        btn.classList.add('is-armed');
        btn.textContent = 'Confirm?';
        clearAllTimer = setTimeout(() => {
            clearAllArmed = false;
            btn.classList.remove('is-armed');
            btn.textContent = 'Clear all';
        }, 3000);
        return;
    }
    clearTimeout(clearAllTimer);
    clearAllArmed = false;
    btn.classList.remove('is-armed');
    btn.textContent = 'Clear all';
    window.clearAllChats();
});

function renderChatHistoryList() {
    const list = document.getElementById('chatHistoryList');
    if (!list) return;
    list.innerHTML = '';
    
    const sorted = [...window.conversations].sort((a, b) => b.timestamp - a.timestamp);
    
    sorted.forEach(c => {
        const item = document.createElement('div');
        item.className = `history-item ${c.id === window.activeConversationId ? 'active' : ''}`;
        item.onclick = () => selectConversation(c.id);
        
        const titleSpan = document.createElement('span');
        titleSpan.className = 'history-item-title';
        // Untitled chats all read "New Chat" in the stored title; show a
        // dated label instead so the history list stays scannable. The
        // stored title itself is never mutated here.
        const displayTitle = (!c.title || c.title === 'New Chat') && Number.isFinite(c.timestamp)
            ? 'New chat · ' + new Date(c.timestamp).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })
            : (c.title || 'New chat');
        titleSpan.innerText = displayTitle;
        titleSpan.title = c.title || displayTitle;
        
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'delete-chat-btn';
        deleteBtn.innerHTML = '<i class="fa-regular fa-trash-can"></i>';
        deleteBtn.title = 'Delete Chat';
        deleteBtn.onclick = (e) => {
            e.stopPropagation();
            deleteConversation(c.id);
        };
        
        item.appendChild(titleSpan);
        item.appendChild(deleteBtn);
        list.appendChild(item);
    });
}

window.selectConversation = function(id) {
    if (id === window.activeConversationId) return;
    
    const messagesDiv = document.getElementById('messages');
    if (messagesDiv) {
        const activeConv = window.conversations.find(c => c.id === window.activeConversationId);
        if (activeConv) {
            activeConv.html = messagesDiv.innerHTML;
        }
    }
    
    window.activeConversationId = id;
    localStorage.setItem('activeConversationId', id);
    
    const targetConv = window.conversations.find(c => c.id === id);
    if (targetConv && messagesDiv) {
        messagesDiv.innerHTML = targetConv.html;
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }
    
    window.saveConversations();
    renderChatHistoryList();
    window.dispatchEvent(new Event('private-agent-conversation-change'));
};

window.deleteConversation = function(id) {
    if (!confirm('Are you sure you want to delete this conversation?')) return;
    
    window.conversations = window.conversations.filter(c => c.id !== id);
    
    if (window.activeConversationId === id) {
        if (window.conversations.length > 0) {
            window.activeConversationId = window.conversations[0].id;
        } else {
            window.activeConversationId = '';
        }
        localStorage.setItem('activeConversationId', window.activeConversationId);
        
        const messagesDiv = document.getElementById('messages');
        if (messagesDiv) {
            if (window.activeConversationId) {
                const activeConv = window.conversations.find(c => c.id === window.activeConversationId);
                messagesDiv.innerHTML = activeConv ? activeConv.html : '';
            } else {
                messagesDiv.innerHTML = `
                    <div class="message agent-message">
                        <div class="avatar agent-avatar"><i class="fa-solid fa-robot"></i></div>
                        <div class="message-content">
                            <div class="message-wrapper">
                                <div class="workspace-welcome"><svg class="welcome-logo" aria-hidden="true" focusable="false"><use href="#pa-logo"></use></svg><h1>What are we working on?</h1><p>Start with a question or switch to Agent to run a task.</p></div>
                            </div>
                        </div>
                    </div>
                `;
            }
        }
    }
    
    window.saveConversations();
    renderChatHistoryList();
    window.dispatchEvent(new Event('private-agent-conversation-change'));
};

document.addEventListener('DOMContentLoaded', async () => {
    const messagesDivNode = document.getElementById('messages');
    if (messagesDivNode) {
        // Load conversations from backend
        try {
            const backendConvs = await apiFetch('/api/conversations');
            if (backendConvs && Array.isArray(backendConvs) && backendConvs.length > 0) {
                window.conversations = backendConvs;
                localStorage.setItem('conversations', JSON.stringify(window.conversations));
            }
        } catch (e) {
            console.error('Error loading conversations from backend:', e);
        }

        const oldHistory = localStorage.getItem('chatHistory');
        if (oldHistory && window.conversations.length === 0) {
            const defaultId = 'chat_' + Date.now();
            window.conversations = [{
                id: defaultId,
                title: 'Imported Chat',
                html: oldHistory,
                timestamp: Date.now()
            }];
            window.activeConversationId = defaultId;
            window.saveConversations();
            localStorage.setItem('activeConversationId', defaultId);
            localStorage.removeItem('chatHistory');
        }
        
        if (!window.activeConversationId && window.conversations.length > 0) {
            window.activeConversationId = window.conversations[0].id;
            localStorage.setItem('activeConversationId', window.activeConversationId);
        }
        
        if (window.activeConversationId) {
            const activeConv = window.conversations.find(c => c.id === window.activeConversationId);
            if (activeConv) {
                messagesDivNode.innerHTML = activeConv.html;
                messagesDivNode.scrollTop = messagesDivNode.scrollHeight;
            }
        } else {
            const defaultId = 'chat_' + Date.now();
            window.conversations = [{
                id: defaultId,
                title: 'New Chat',
                html: messagesDivNode.innerHTML,
                timestamp: Date.now()
            }];
            window.activeConversationId = defaultId;
            window.saveConversations();
            localStorage.setItem('activeConversationId', defaultId);
        }
        
        renderChatHistoryList();
        
        const observer = new MutationObserver(() => {
            saveHistory();
        });
        observer.observe(messagesDivNode, { childList: true, subtree: true });
        window.dispatchEvent(new Event('private-agent-conversation-change'));
    }
});

document.addEventListener('DOMContentLoaded', () => {
    const docTabsBar = document.getElementById('docTabsBar');
    if (docTabsBar) {
        const tabs = docTabsBar.querySelectorAll('.tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                tabs.forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                
                const targetPanelId = `${tab.dataset.tab}TabPanel`;
                const panels = document.querySelectorAll('.tab-panel');
                panels.forEach(panel => {
                    if (panel.id === targetPanelId) {
                        panel.classList.add('active');
                    } else {
                        panel.classList.remove('active');
                    }
                });
                
                if (tab.dataset.tab === 'research') loadResearchReports();
                if (tab.dataset.tab === 'sessions') loadSessions();
            });
        });
    }
});

window.loadSessions = function() {
    const grid = document.getElementById('sessionsGrid');
    if (!grid) return;
    grid.innerHTML = '';
    
    const filterText = (document.getElementById('sessionSearchInput')?.value || '').toLowerCase();
    const dateFilter = document.getElementById('sessionDateFilter')?.value || 'all';
    
    const sorted = [...window.conversations].sort((a, b) => b.timestamp - a.timestamp);
    
    const filtered = sorted.filter(c => {
        if (filterText) {
            const matchesTitle = c.title.toLowerCase().includes(filterText);
            const messages = extractMessages(c.html);
            const matchesMessages = messages.some(m => m.content.toLowerCase().includes(filterText));
            if (!matchesTitle && !matchesMessages) return false;
        }
        
        if (dateFilter !== 'all') {
            const diffMs = Date.now() - c.timestamp;
            const diffDays = diffMs / (1000 * 60 * 60 * 24);
            if (dateFilter === 'today' && diffDays > 1) return false;
            if (dateFilter === 'week' && diffDays > 7) return false;
            if (dateFilter === 'month' && diffDays > 30) return false;
        }
        
        return true;
    });
    
    if (filtered.length === 0) {
        setEmptyState(grid, 'No matching chat sessions found.', 'grid-column: 1/-1; padding: 24px;');
        return;
    }
    
    filtered.forEach(c => {
        const messages = extractMessages(c.html);
        let preview = "No messages yet.";
        const firstUser = messages.find(m => m.role === 'user');
        if (firstUser) {
            preview = firstUser.content;
        } else if (messages.length > 0) {
            preview = messages[0].content;
        }
        
        const card = document.createElement('div');
        card.className = 'session-card';
        card.onclick = () => showSessionDetail(c.id);
        
        const dateStr = new Date(c.timestamp).toLocaleString();
        const displayTitle = (!c.title || c.title === 'New Chat') && Number.isFinite(c.timestamp)
            ? 'New chat · ' + new Date(c.timestamp).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })
            : (c.title || 'New chat');
        
        card.innerHTML = `
            <div class="session-card-header">
                <h4>${escapeHtml(displayTitle)}</h4>
                <div class="session-card-date">${escapeHtml(dateStr)}</div>
            </div>
            <div class="session-card-preview">${escapeHtml(preview)}</div>
            <div class="session-card-meta">
                <span><i class="fa-solid fa-comments"></i> ${messages.length} messages</span>
            </div>
        `;
        grid.appendChild(card);
    });
};

window.showSessionDetail = function(id) {
    const detail = document.getElementById('sessionDetail');
    const grid = document.getElementById('sessionsGrid');
    if (!detail || !grid) return;
    
    const c = window.conversations.find(conv => conv.id === id);
    if (!c) return;
    
    window.selectedSessionId = id;
    
    grid.style.display = 'none';
    detail.style.display = 'flex';
    
    document.getElementById('sessionDetailTitle').innerText = c.title;
    
    const msgContainer = document.getElementById('sessionMessages');
    msgContainer.innerHTML = '';
    
    const messages = extractMessages(c.html);
    messages.forEach(m => {
        const msgDiv = document.createElement('div');
        msgDiv.className = `session-message ${m.role === 'user' ? 'user' : 'assistant'}`;
        
        const roleDiv = document.createElement('div');
        roleDiv.className = 'session-message-role';
        roleDiv.innerText = m.role === 'user' ? 'User' : 'Agent';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'session-message-content';
        if (m.role === 'assistant' && window.marked) {
            contentDiv.innerHTML = m.draftText ? `<details class="thought-process"><summary>Thinking Logs</summary><div class="thought-content">${escapeHtml(m.draftText)}</div></details>` : '';
            contentDiv.innerHTML += `<div class="final-response">${marked.parse(m.content)}</div>`;
        } else {
            contentDiv.innerText = m.content;
        }
        
        msgDiv.appendChild(roleDiv);
        msgDiv.appendChild(contentDiv);
        msgContainer.appendChild(msgDiv);
    });
};

window.closeSessionDetail = function() {
    const detail = document.getElementById('sessionDetail');
    const grid = document.getElementById('sessionsGrid');
    if (detail && grid) {
        detail.style.display = 'none';
        grid.style.display = 'grid';
        loadSessions();
    }
};

window.continueSession = function() {
    if (!window.selectedSessionId) return;
    selectConversation(window.selectedSessionId);
    switchTab('chat');
    closeSessionDetail();
};

window.exportSession = function() {
    if (!window.selectedSessionId) return;
    const c = window.conversations.find(conv => conv.id === window.selectedSessionId);
    if (!c) return;
    
    const messages = extractMessages(c.html);
    const exportData = {
        id: c.id,
        title: c.title,
        timestamp: c.timestamp,
        formatted_date: new Date(c.timestamp).toISOString(),
        messages: messages
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `session-${c.title.replace(/[^a-z0-9]/gi, '_').toLowerCase()}-${c.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
};

window.deleteSession = function() {
    if (!window.selectedSessionId) return;
    const idToDelete = window.selectedSessionId;
    closeSessionDetail();
    deleteConversation(idToDelete);
};

window.searchSessions = function() {
    loadSessions();
};

window.filterSessions = function() {
    loadSessions();
};

window.clearSessionSearch = function() {
    const input = document.getElementById('sessionSearchInput');
    if (input) {
        input.value = '';
        loadSessions();
    }
};

window.availableModels = [];
let modelCatalog = [];
let modelCatalogLoading = false;
let modelCatalogFailed = false;
let nvidiaCatalogStatus;
let openCodeCatalogStatus;
let modelRefreshQueued = false;
window.selectedModelId = localStorage.getItem('selectedModelId') || "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b";

async function loadModels(refreshAfterCurrent = false) {
    if (modelCatalogLoading) {
        modelRefreshQueued ||= refreshAfterCurrent;
        return;
    }
    modelCatalogLoading = true;
    modelCatalogFailed = false;
    const refresh = document.getElementById('modelRefresh');
    if (refresh) refresh.disabled = true;
    renderCustomModelDropdown();
    try {
        const data = await apiFetch('/api/models');
        modelCatalog = Array.isArray(data.models) ? data.models : [];
        nvidiaCatalogStatus = data.nvidia_catalog_status;
        openCodeCatalogStatus = data.opencode_catalog_status;
        window.availableModels = modelCatalog.filter(model => model.chat_selectable !== false);

        const compSelectA = document.getElementById('compareModelA');
        const compSelectB = document.getElementById('compareModelB');
        
        if (compSelectA && compSelectB) {
            compSelectA.innerHTML = '';
            compSelectB.innerHTML = '';
            const comparisonModels = window.availableModels.filter(model => !model.chat_only);
            comparisonModels.forEach((model, index) => {
                const val = model.id || model;
                const optionA = document.createElement('option');
                optionA.value = val;
                optionA.text = val;
                if (index === 0) optionA.selected = true;
                compSelectA.appendChild(optionA);
                
                const optionB = document.createElement('option');
                optionB.value = val;
                optionB.text = val;
                if (index === 1 || (comparisonModels.length === 1 && index === 0)) optionB.selected = true;
                compSelectB.appendChild(optionB);
            });
        }
        
        // Ensure selected model exists in list
        const modelExists = window.availableModels.some(m => (m.id || m) === window.selectedModelId);
        if (!modelExists && window.availableModels.length > 0) {
            window.selectedModelId = window.availableModels[0].id || window.availableModels[0];
        }
        
        // Sync active model indicator header
        syncModelHeaderIndicator();
        
    } catch (error) {
        modelCatalogFailed = true;
        console.error('Could not load models', error);
    } finally {
        modelCatalogLoading = false;
        if (refresh) refresh.disabled = false;
        renderCustomModelDropdown();
        if (!document.getElementById('modelDropdown').hidden) showChatModelSuggestion();
        if (modelRefreshQueued) {
            modelRefreshQueued = false;
            await loadModels();
        }
    }
}

function syncModelHeaderIndicator() {
    const headerModelName = document.getElementById('headerModelName');
    if (headerModelName && window.selectedModelId) {
        const shortName = window.selectedModelId.split('/').pop() || window.selectedModelId;
        headerModelName.innerText = shortName;
        
        // Color code the indicator dot based on the active provider
        const indicatorDot = document.querySelector('.active-model-indicator .indicator-dot');
        const provider = getProviderFromModel(window.selectedModelId);
        const headerLogo = document.getElementById('headerModelLogo');
        if (headerLogo) headerLogo.innerHTML = getHeaderLogo(provider);
        if (indicatorDot) {
            indicatorDot.style.backgroundColor = getProviderColor(provider);
        }

        // Sync to right details panel
        const detailsModelName = document.getElementById('detailsModelName');
        const detailsModelProvider = document.getElementById('detailsModelProvider');
        const detailsModelLogo = document.getElementById('detailsModelLogo');
        if (detailsModelName) detailsModelName.innerText = shortName;
        if (detailsModelProvider) detailsModelProvider.innerText = provider.toUpperCase();
        if (detailsModelLogo) {
            const logoHtml = getHeaderLogo(provider);
            detailsModelLogo.innerHTML = logoHtml;
        }
        window.PrivateAgentHermes?.onModelChanged?.();
    }
}



window.renderCustomModelDropdown = function() {
    const query = document.getElementById('modelSearchInput')?.value.trim().toLowerCase() || '';
    const status = document.getElementById('modelCatalogStatus');
    const list = document.querySelector('.dropdown-list-container');
    if (!list) return;

    const groups = new Map();
    for (const model of modelCatalog) {
        const id = model.id || model;
        const provider = model.provider || getProviderFromModel(id);
        const [label] = modelBrand(provider);
        const rawName = typeof model.name === 'string' ? model.name.trim() : '';
        const name = rawName || id.split('/').pop() || id;
        const searchable = [id, label, model.name, model.specialty, model.context].join(' ').toLowerCase();
        if (query && !query.split(/\s+/).every(term => searchable.includes(term))) continue;
        if (!groups.has(label)) groups.set(label, []);
        groups.get(label).push({ id, name, provider, model });
    }

    const liveCount = modelCatalog.filter(model => model.discovery === 'live').length;
    const fallback = modelCatalog.some(model => model.discovery === 'fallback');
    const catalogMessages = {
        missing_key: 'Add your NVIDIA API key in Settings to refresh the live catalog.',
        denied: 'NVIDIA refused catalog access. Check your API key in Settings.',
        untrusted_endpoint: 'The configured NVIDIA endpoint is not authorized.',
        unavailable: 'Could not reach the NVIDIA catalog. Try again.',
    };
    if (status) {
        status.textContent = modelCatalogLoading ? 'Refreshing models…'
            : modelCatalogFailed ? 'Could not refresh. Try again.'
            : nvidiaCatalogStatus === 'live' || liveCount ? `${liveCount} models from NVIDIA NIM`
            : catalogMessages[nvidiaCatalogStatus] ? `${catalogMessages[nvidiaCatalogStatus]}${fallback ? ' Showing the built-in list.' : ''}`
            : fallback ? 'Showing the built-in NVIDIA list. Check your connection or NVIDIA key.'
            : '';
        const openCodeCount = modelCatalog.filter(model => model.discovery === 'opencode_live').length;
        const openCodeStatus = openCodeCatalogStatus === 'live' ? `${openCodeCount} from OpenCode`
            : openCodeCatalogStatus === 'denied' ? 'OpenCode refused catalog access'
            : openCodeCatalogStatus === 'unavailable' ? 'OpenCode catalog unavailable' : '';
        if (!modelCatalogLoading && !modelCatalogFailed && openCodeStatus) {
            status.textContent = [status.textContent, openCodeStatus].filter(Boolean).join(' · ');
        }
    }
    list.replaceChildren();
    if (!groups.size) {
        const empty = document.createElement('p');
        empty.className = 'model-catalog-status';
        empty.textContent = modelCatalogLoading ? 'Loading models…'
            : query && nvidiaCatalogStatus === 'live' && liveCount === modelCatalog.length
                ? 'No matching models in the current NVIDIA catalog.'
            : query ? 'No matching models.' : 'No models available.';
        list.append(empty);
        return;
    }

    const fragment = document.createDocumentFragment();
    for (const [label, models] of [...groups].sort(([a], [b]) => a.localeCompare(b))) {
        const folder = `model-folder-${fragment.childElementCount}`;
        fragment.append(createElementFromHtml(`
            <div class="model-folder-wrapper">
                <button type="button" class="model-folder-row expanded" aria-expanded="true" aria-controls="${folder}_contents" onclick="toggleFolder('${folder}', event)">
                    <span class="folder-left">
                        <i class="fa-solid fa-caret-down folder-chevron" aria-hidden="true" id="${folder}_chevron"></i>
                        ${getHeaderLogo(models[0].provider)}
                        <span class="folder-name">${escapeHtml(label)}</span>
                    </span>
                    <span class="folder-count">${models.length}</span>
                </button>
                <div class="folder-contents" id="${folder}_contents" style="display:block">
                    ${models.map(({id, name, provider, model}) => {
                        const selected = id === window.selectedModelId;
                        const selectable = model.chat_selectable !== false;
                        const detail = selectable ? model.context : `${model.specialty || 'Specialized'} · No chat`;
                        const action = selectable ? `onclick="selectModel(${escapeHtml(jsString(id))}, event)"` : 'disabled';
                        return `<button type="button" class="model-item-row${selected ? ' selected' : ''}" aria-pressed="${selected}" ${action}>
                            <span class="model-item-left">
                                <span class="model-logo-wrapper">${getHeaderLogo(provider)}</span>
                                <span class="model-name" title="${escapeHtml(id)}">${escapeHtml(name)}</span>
                            </span>
                            ${detail ? `<span class="model-catalog-detail">${escapeHtml(detail)}</span>` : ''}
                        </button>`;
                    }).join('')}
                </div>
            </div>`));
    }
    list.append(fragment);
};

function createElementFromHtml(htmlString) {
    const div = document.createElement('div');
    div.innerHTML = htmlString.trim();
    return div.firstChild;
}

window.toggleFolder = function(folderId, event) {
    if (event) event.stopPropagation();
    const contents = document.getElementById(`${folderId}_contents`);
    const chevron = document.getElementById(`${folderId}_chevron`);
    const header = chevron ? chevron.closest('.model-folder-row') : null;
    
    if (contents) {
        const isHidden = contents.style.display === 'none';
        contents.style.display = isHidden ? 'block' : 'none';
        header?.setAttribute('aria-expanded', String(isHidden));
        
        if (chevron) {
            if (isHidden) {
                chevron.classList.replace('fa-caret-right', 'fa-caret-down');
                if (header) header.classList.add('expanded');
            } else {
                chevron.classList.replace('fa-caret-down', 'fa-caret-right');
                if (header) header.classList.remove('expanded');
            }
        }
    }
};

window.filterModels = function() {
    renderCustomModelDropdown();
};

window.selectModel = function(modelId, event) {
    if (event) {
        event.stopPropagation();
        event.preventDefault();
    }
    if (modelCatalog.some(model => model.id === modelId && model.chat_selectable === false)) return;
    window.selectedModelId = modelId;
    localStorage.setItem('selectedModelId', modelId);
    syncModelHeaderIndicator();
    renderCustomModelDropdown();
    
    setModelDropdownOpen(false);
};

function setModelDropdownOpen(open) {
    const dropdown = document.getElementById('modelDropdown');
    dropdown.hidden = !open;
    document.querySelector('.active-model-indicator')?.setAttribute('aria-expanded', String(open));
    const chevron = document.getElementById('modelIndicatorChevron');
    if (chevron) chevron.style.transform = open ? 'rotate(180deg)' : 'rotate(0deg)';
}

async function showChatModelSuggestion() {
    const row = document.getElementById('chatModelSuggestion');
    const prompt = inputField.value.trim();
    row.hidden = true;
    if (!prompt) return;
    try {
        const result = await apiFetch('/api/chat/recommend', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({prompt: prompt.slice(0, 16000)}),
        });
        const entry = window.availableModels.find(model => model.id === result.model);
        if (!entry || inputField.value.trim() !== prompt || document.getElementById('modelDropdown').hidden) return;
        document.getElementById('chatModelSuggestionText').textContent = `${entry.name || entry.id.split('/').pop()}. ${result.reason}`;
        const apply = document.getElementById('chatApplySuggestion');
        apply.disabled = entry.id === window.selectedModelId;
        apply.textContent = apply.disabled ? 'Selected' : 'Use this model';
        apply.onclick = event => window.selectModel(entry.id, event);
        row.hidden = false;
    } catch {
        row.hidden = true;
    }
}

let composerSuggestionTimer = null;
let dismissedSuggestionPrompt = '';
async function refreshComposerSuggestion() {
    const chip = document.getElementById('composerSuggestion');
    if (!chip) return;
    const prompt = inputField.value.trim();
    if (prompt.length < 12 || prompt.startsWith('/') || prompt === dismissedSuggestionPrompt) {
        chip.hidden = true;
        return;
    }
    try {
        const result = await apiFetch('/api/chat/recommend', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({prompt: prompt.slice(0, 16000)}),
        });
        const entry = window.availableModels.find(model => model.id === result.model);
        if (!entry || inputField.value.trim() !== prompt || entry.id === window.selectedModelId) {
            chip.hidden = true;
            return;
        }
        document.getElementById('composerSuggestionText').textContent =
            `Better for this task: ${entry.name || entry.id.split('/').pop()} — ${result.reason}`;
        const apply = document.getElementById('composerSuggestionApply');
        apply.onclick = event => {
            window.selectModel(entry.id, event);
            chip.hidden = true;
        };
        chip.hidden = false;
    } catch {
        chip.hidden = true;
    }
}
function scheduleComposerSuggestion() {
    clearTimeout(composerSuggestionTimer);
    composerSuggestionTimer = setTimeout(refreshComposerSuggestion, 700);
}
if (inputField) inputField.addEventListener('input', scheduleComposerSuggestion);
document.getElementById('composerSuggestionDismiss')?.addEventListener('click', () => {
    dismissedSuggestionPrompt = inputField.value.trim();
    const chip = document.getElementById('composerSuggestion');
    if (chip) chip.hidden = true;
});

window.toggleModelDropdown = function(event) {
    if (event) event.stopPropagation();
    const dropdown = document.getElementById('modelDropdown');
    if (!dropdown) return;
    const opening = dropdown.hidden;
    setModelDropdownOpen(opening);
    if (!opening) return;
    showChatModelSuggestion();

    setCreativeDropdownOpen(false);
    const searchInput = document.getElementById('modelSearchInput');
    if (searchInput) {
        searchInput.value = '';
        searchInput.focus();
    }
    if (window.availableModels.length === 0) {
        loadModels();
    } else {
        renderCustomModelDropdown();
    }
};

// Document listener to close dropdown when clicking outside
document.addEventListener('click', (event) => {
    const dropdown = document.getElementById('modelDropdown');
    const indicator = document.querySelector('.active-model-indicator');
    if (dropdown && !dropdown.hidden && !dropdown.contains(event.target) && !indicator?.contains(event.target)) {
        setModelDropdownOpen(false);
    }
});

// Load models and data on startup
document.addEventListener('DOMContentLoaded', () => {
    try { loadModels(); } catch(e) { console.error("Error loading models:", e); }
    try { loadResearchReports(); } catch(e) { console.error("Error loading research reports:", e); }
    try { loadCompareHistory(); } catch(e) { console.error("Error loading compare history:", e); }
    try { loadDocuments(); } catch(e) { console.error("Error loading documents:", e); }
    try { loadNotes(); } catch(e) { console.error("Error loading notes:", e); }
    try { loadTasks(); } catch(e) { console.error("Error loading tasks:", e); }
    try { loadMemories(); } catch(e) { console.error("Error loading memories:", e); }
    try { fetchSkills(); } catch(e) { console.error("Error fetching skills:", e); }
});

// =====================================================================
// WORKSPACE NAVIGATION
// =====================================================================
window.switchTab = function(tabName) {
    // 1. Toggle Active Nav items
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        if (item.dataset.tab === tabName) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });
    
    // 2. Toggle Active Views
    let viewId = tabName;
    if (tabName.includes('-')) {
        const parts = tabName.split('-');
        viewId = parts[0] + parts.slice(1).map(p => p.charAt(0).toUpperCase() + p.slice(1)).join('');
    }
    viewId = `${viewId}View`;
    
    const views = document.querySelectorAll('.workspace-view');
    views.forEach(view => {
        if (view.id === viewId) {
            view.classList.add('active');
        } else {
            view.classList.remove('active');
        }
    });
    
    // 3. Show/Hide Chat History Section in Sidebar
    const historySec = document.getElementById('chatHistorySection');
    if (historySec) {
        if (tabName === 'chat') {
            historySec.style.display = 'flex';
        } else {
            historySec.style.display = 'none';
        }
    }
    
    // 4. Load specific content
    try {
        if (tabName === 'orchestrator') {
            loadOrchestratorView();
        }
        if (tabName === 'research') loadResearchReports();
        if (tabName === 'documents') loadDocuments();
        if (tabName === 'notes-tasks') {
            loadNotes();
            loadTasks();
        }
        if (tabName === 'memory-skills') {
            if (typeof window.switchBrainTab === 'function') {
                window.switchBrainTab('memories');
            } else {
                loadMemories();
            }
        }
    } catch(e) {
        console.error("Error loading view specific content for tab:", tabName, e);
    }
};

// =====================================================================
// DEEP RESEARCH LOGIC
// =====================================================================
let pollingInterval = null;

window.startResearch = async function() {
    const query = document.getElementById('researchQueryInput').value.trim();
    if (!query) return;
    
    document.getElementById('researchStartPanel').style.display = 'none';
    document.getElementById('researchActivePanel').style.display = 'block';
    document.getElementById('researchReportPanel').style.display = 'none';
    document.getElementById('researchSteps').innerHTML = '<div class="timeline-step">Research loop started...</div>';
    document.getElementById('researchStatusText').innerText = "Initializing background research...";
    document.getElementById('researchTitle').innerText = query;
    
    try {
        const depth = document.getElementById('researchDepth')?.value || 'standard';
        const data = await apiFetch('/api/research/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, model: window.selectedModelId || 'ollama/llama3.2', depth })
        });
        
        if (data.task_id) {
            pollResearch(data.task_id);
        } else {
            alert("Failed to start research: " + (data.error || "Unknown error"));
            resetResearchCreator();
        }
    } catch (e) {
        console.error(e);
        alert("Error launching research task.");
        resetResearchCreator();
    }
};

function pollResearch(taskId) {
    if (pollingInterval) clearInterval(pollingInterval);
    
    pollingInterval = setInterval(async () => {
        try {
            const data = await apiFetch(`/api/research/status/${encodeURIComponent(taskId)}`);
            
            if (data.error) {
                clearInterval(pollingInterval);
                alert("Error: " + data.error);
                resetResearchCreator();
                return;
            }
            
            // Update UI status
            document.getElementById('researchStatusText').innerText = data.current_step || data.status;
            
            // Redraw timeline
            const timeline = document.getElementById('researchSteps');
            timeline.innerHTML = '';
            (data.progress || []).forEach(step => {
                const stepDiv = document.createElement('div');
                stepDiv.classList.add('timeline-step');
                stepDiv.innerText = step;
                timeline.appendChild(stepDiv);
            });
            
            if (data.status === 'completed') {
                clearInterval(pollingInterval);
                showResearchReport(data);
                loadResearchReports();
            } else if (data.status === 'error') {
                clearInterval(pollingInterval);
                alert("Research did not pass evidence checks. Inspect the saved draft and its limitations.");
                if (data.verification || data.report) showResearchReport(data);
                else resetResearchCreator();
                loadResearchReports();
            }
        } catch (e) {
            console.error("Error polling research: ", e);
            clearInterval(pollingInterval);
            document.getElementById('researchStatusText').innerText = 'Could not retrieve research status. Reopen the saved project to retry.';
        }
    }, 2000);
}

function showResearchReport(taskData) {
    document.getElementById('researchStartPanel').style.display = 'none';
    document.getElementById('researchActivePanel').style.display = 'none';
    document.getElementById('researchReportPanel').style.display = 'block';
    document.getElementById('reportTitle').innerText = (taskData.status === 'error' ? 'Draft — ' : '') + (taskData.query || 'Research Report');
    document.getElementById('reportDate').innerText = taskData.completed_at || taskData.started_at || '';
    
    // Save current active report markdown in window for copy
    window.currentReportMarkdown = taskData.report || '';
    window.currentResearchSources = Array.isArray(taskData.source_evidence)
        ? taskData.source_evidence.filter(source => source && typeof source === 'object').slice(0,15) : [];
    window.currentResearchVerification = taskData.verification || null;
    const sourcesTab = document.getElementById('researchSourcesTab');
    sourcesTab.disabled = !window.currentResearchSources.length;
    sourcesTab.title = sourcesTab.disabled ? 'No retained evidence for this report.' : 'Inspect retained search snippets; source pages were not fetched.';
    if (sourcesTab.disabled) sourcesTab.setAttribute('data-audit-unavailable','');
    else sourcesTab.removeAttribute('data-audit-unavailable');
    sourcesTab.onclick = sourcesTab.disabled ? null : () => window.showReportSection('sources');
    window.showReportSection('summary');
}

window.startNewResearch = function() {
    if (pollingInterval) clearInterval(pollingInterval);
    resetResearchCreator();
    document.getElementById('researchQueryInput').focus();
};

window.exportReport = function(format) {
    if (format !== 'md' || !window.currentReportMarkdown) {
        showToast('No saved Markdown report is available to export.');
        return;
    }
    const url = URL.createObjectURL(new Blob([window.currentReportMarkdown], {type:'text/markdown;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url; link.download = 'research-report.md';
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};

window.showReportSection = function(section) {
    if (!['summary','sources'].includes(section)) return;
    const container = document.getElementById('reportContent');
    container.replaceChildren();
    const notice = document.createElement('p');
    const verification = window.currentResearchVerification;
    notice.id = 'researchEvidenceNotice';
    notice.textContent = verification
        ? 'Evidence scope: search snippets only; source pages were not fetched. Semantic claims are not verified. Reference check: ' + String(verification.status || 'unknown').slice(0,80)
        : 'Legacy report: no retained evidence metadata. Semantic claims are not verified.';
    container.appendChild(notice);
    if (section === 'summary') {
        const body = document.createElement('div');
        // Template contents are inert: strip images/active elements and untrusted
        // links before attaching anything that could execute or initiate a fetch.
        const template = document.createElement('template');
        template.innerHTML = marked.parse(escapeHtml(window.currentReportMarkdown || 'No report content.'));
        template.content.querySelectorAll('img,script,iframe,object,embed,link,style,video,audio,source').forEach(item => item.remove());
        const known = new Set((window.currentResearchSources || []).map(source => source.url));
        template.content.querySelectorAll('a').forEach(link => {
            const href = link.getAttribute('href') || '';
            let allowed = false;
            try {
                const url = new URL(href);
                allowed = known.has(href) && ['http:','https:'].includes(url.protocol) && !url.username && !url.password;
            } catch (_) {}
            if (!allowed) { link.removeAttribute('href'); link.title = 'Unverified link disabled'; }
            else { link.rel = 'noopener noreferrer'; link.target = '_blank'; }
        });
        body.appendChild(template.content);
        container.appendChild(body);
        return;
    }
    for (const source of window.currentResearchSources || []) {
        const item = document.createElement('section');
        const heading = document.createElement('h3');
        heading.textContent = String(source.id || '') + ' — ' + String(source.title || '').slice(0,300);
        item.appendChild(heading);
        for (const key of ['url','retrieved_from','retrieved_at','retrieval_kind','snippet_sha256','response_sha256','snippet']) {
            const field = document.createElement('p');
            field.textContent = key + ': ' + String(source[key] || '').slice(0,4000);
            item.appendChild(field);
        }
        container.appendChild(item);
    }
};

window.copyReport = function() {
    const md = window.currentReportMarkdown || "";
    navigator.clipboard.writeText(md).then(() => {
        alert("Report Markdown copied to clipboard!");
    });
};

window.closeReport = function() {
    resetResearchCreator();
};

function resetResearchCreator() {
    document.getElementById('researchStartPanel').style.display = 'block';
    document.getElementById('researchActivePanel').style.display = 'none';
    document.getElementById('researchReportPanel').style.display = 'none';
    document.getElementById('researchQueryInput').value = '';
    window.currentReportMarkdown = '';
    window.currentResearchSources = [];
    window.currentResearchVerification = null;
    const sourcesTab = document.getElementById('researchSourcesTab');
    sourcesTab.disabled = true; sourcesTab.onclick = null;
    sourcesTab.setAttribute('data-audit-unavailable','');
    sourcesTab.title = 'No retained evidence for this report.';
}

async function loadResearchReports() {
    try {
        const data = await apiFetch('/api/research/reports');
        const list = document.getElementById('researchList');
        list.innerHTML = '';
        
        const reports = data.reports || [];
        if (reports.length === 0) {
            setEmptyState(list, 'No past reports found.', 'padding: 16px;');
            return;
        }
        
        reports.forEach(rep => {
            const time = new Date(rep.completed_at || rep.started_at).toLocaleDateString();
            const card = document.createElement('div');
            card.classList.add('list-item-card');
            card.innerHTML = `
                <div class="list-item-title">${escapeHtml(rep.query)}</div>
                <div class="list-item-sub">${escapeHtml(time)} | ${escapeHtml(rep.status)}</div>
            `;
            card.onclick = async () => {
                const detailData = await apiFetch(`/api/research/status/${encodeURIComponent(rep.id)}`);
                showResearchReport(detailData);
                
                // Highlight active card
                document.querySelectorAll('#researchList .list-item-card').forEach(c => c.classList.remove('active'));
                card.classList.add('active');
            };
            list.appendChild(card);
        });
    } catch (e) {
        console.error("Error loading research list", e);
    }
}

// =====================================================================
// MODEL COMPARE LOGIC
// =====================================================================
let currentCompareId = null;

window.runComparison = async function() {
    const prompt = document.getElementById('comparePrompt').value.trim();
    const modelA = document.getElementById('compareModelA').value;
    const modelB = document.getElementById('compareModelB').value;
    const isBlind = document.getElementById('compareBlindMode').checked;
    
    if (!prompt) return;
    
    document.getElementById('compareGrid').style.display = 'grid';
    document.getElementById('compareResponseA').innerText = 'Thinking...';
    document.getElementById('compareResponseB').innerText = 'Thinking...';
    document.getElementById('votingBanner').style.display = 'none';
    document.getElementById('revealedBanner').style.display = 'none';
    
    if (isBlind) {
        document.getElementById('compareHeaderA').innerText = 'Model A';
        document.getElementById('compareHeaderB').innerText = 'Model B';
    } else {
        document.getElementById('compareHeaderA').innerText = modelA.split('/').pop();
        document.getElementById('compareHeaderB').innerText = modelB.split('/').pop();
    }
    
    try {
        const data = await apiFetch('/api/compare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt, model_a: modelA, model_b: modelB })
        });
        
        currentCompareId = data.id;
        document.getElementById('compareResponseA').innerText = data.response_a;
        document.getElementById('compareResponseB').innerText = data.response_b;
        document.getElementById('votingBanner').style.display = 'block';
        
        window.activeCompareDetails = data;
    } catch (e) {
        console.error(e);
        document.getElementById('compareResponseA').innerText = 'Comparison call failed.';
        document.getElementById('compareResponseB').innerText = 'Comparison call failed.';
    }
};

window.submitVote = async function(choice) {
    const details = window.activeCompareDetails;
    if (!details) return;
    
    let winner = 'tie';
    if (choice === 'left') winner = 'model_a';
    if (choice === 'right') winner = 'model_b';
    
    try {
        await apiFetch('/api/compare/vote', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                comp_id: currentCompareId,
                prompt: details.prompt,
                model_a: details.model_a,
                model_b: details.model_b,
                winner: winner
            })
        });
        
        // Update Headers with actual names
        document.getElementById('compareHeaderA').innerText = details.model_a.split('/').pop();
        document.getElementById('compareHeaderB').innerText = details.model_b.split('/').pop();
        
        // Show revealed block
        document.getElementById('votingBanner').style.display = 'none';
        document.getElementById('revealedBanner').style.display = 'block';
        
        const winnerName = winner === 'model_a' ? details.model_a.split('/').pop() : 
                           winner === 'model_b' ? details.model_b.split('/').pop() : "Tie";
        document.getElementById('revealedText').innerText = winner === 'tie' ? "It's a Tie!" : `Winner: ${winnerName}!`;
        document.getElementById('revealedNameA').innerText = details.model_a;
        document.getElementById('revealedNameB').innerText = details.model_b;
        
        loadCompareHistory();
    } catch (e) {
        console.error(e);
    }
};

window.resetComparison = function() {
    document.getElementById('comparePrompt').value = '';
    document.getElementById('compareGrid').style.display = 'none';
    document.getElementById('votingBanner').style.display = 'none';
    document.getElementById('revealedBanner').style.display = 'none';
    currentCompareId = null;
    window.activeCompareDetails = null;
};

async function loadCompareHistory() {
    try {
        const data = await apiFetch('/api/compare/history');
        const list = document.getElementById('compareHistoryList');
        list.innerHTML = '';
        
        const history = data.history || [];
        if (history.length === 0) {
            setEmptyState(list, 'No comparison logs yet.');
            return;
        }
        
        history.forEach(vote => {
            const item = document.createElement('div');
            item.classList.add('compare-history-item');
            
            const wName = vote.winner === 'model_a' ? vote.model_a.split('/').pop() :
                          vote.winner === 'model_b' ? vote.model_b.split('/').pop() : 'Tie';
                          
            item.innerHTML = `
                <div class="history-item-details">
                    <div class="history-item-prompt">"${escapeHtml(vote.prompt.length > 60 ? vote.prompt.substring(0, 57) + '...' : vote.prompt)}"</div>
                    <div class="history-item-meta">Tested: ${escapeHtml(vote.model_a.split('/').pop())} vs ${escapeHtml(vote.model_b.split('/').pop())}</div>
                </div>
                <div class="task-priority-badge ${vote.winner === 'tie' ? 'medium' : 'low'}">${escapeHtml(wName)}</div>
            `;
            list.appendChild(item);
        });
    } catch(e) {
        console.error(e);
    }
}

// =====================================================================
// DOCUMENTS LOGIC
// =====================================================================
let activeDocumentName = null;

window.duplicateDocument = function() {
    const title = document.getElementById('docTitle').value.trim();
    const content = document.getElementById('docEditor').value;
    createNewDocument();
    document.getElementById('docTitle').value = (title || 'Untitled') + ' copy';
    document.getElementById('docEditor').value = content;
    // A draft only: the existing Save action performs the explicit write.
};

window.createNewDocument = function() {
    document.getElementById('docTitle').value = '';
    document.getElementById('docEditor').value = '';
    document.getElementById('deleteDocBtn').style.display = 'none';
    activeDocumentName = null;
    document.querySelectorAll('#docsList .list-item-card').forEach(c => c.classList.remove('active'));
};

window.saveDocument = async function() {
    const title = document.getElementById('docTitle').value.trim();
    const content = document.getElementById('docEditor').value;
    
    if (!title) {
        alert("Please enter a document title.");
        return;
    }
    
    // Ensure filename ends with .md or .txt
    let filename = title;
    if (!filename.endsWith('.md') && !filename.endsWith('.txt')) {
        filename += '.md';
    }
    
    try {
        await apiFetch('/api/documents', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: filename, content: content })
        });
        
        activeDocumentName = filename;
        document.getElementById('deleteDocBtn').style.display = 'inline-block';
        alert("Document saved successfully!");
        loadDocuments();
    } catch(e) {
        console.error(e);
    }
};

window.deleteDocument = async function() {
    if (!activeDocumentName) return;
    if (!confirm(`Are you sure you want to delete ${activeDocumentName}?`)) return;
    
    try {
        await apiFetch(`/api/documents/${encodeURIComponent(activeDocumentName)}`, { method: 'DELETE' });
        createNewDocument();
        loadDocuments();
    } catch(e) {
        console.error(e);
    }
};

window.applyAiDocumentEdit = async function() {
    const content = document.getElementById('docEditor').value;
    const instruction = document.getElementById('aiEditInstruction').value.trim();
    const selectedModel = window.selectedModelId || "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b";
    
    if (!content || !instruction) return;
    
    const applyBtn = document.querySelector('.ai-assist-sidebar .primary-btn');
    applyBtn.disabled = true;
    applyBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Processing...';
    
    try {
        const data = await apiFetch('/api/documents/ai-edit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content, instruction, model: selectedModel })
        });
        
        document.getElementById('docEditor').value = data.revised_content;
        document.getElementById('aiEditInstruction').value = '';
        alert("AI Edit applied successfully!");
    } catch(e) {
        console.error(e);
        alert("AI Edit failed.");
    } finally {
        applyBtn.disabled = false;
        applyBtn.innerHTML = '<i class="fa-solid fa-play"></i> Apply AI Edit';
    }
};

async function loadDocuments() {
    try {
        const data = await apiFetch('/api/documents');
        const list = document.getElementById('docsList');
        list.innerHTML = '';
        
        const documents = data.documents || [];
        if (documents.length === 0) {
            setEmptyState(list, 'No documents in library.', 'padding: 16px;');
            return;
        }
        
        documents.forEach(doc => {
            const sizeKb = (doc.size / 1024).toFixed(1);
            const card = document.createElement('div');
            card.classList.add('list-item-card');
            if (activeDocumentName === doc.name) card.classList.add('active');
            
            card.innerHTML = `
                <div class="list-item-title">${escapeHtml(doc.name)}</div>
                <div class="list-item-sub">${escapeHtml(sizeKb)} KB | updated ${escapeHtml(new Date(doc.updated_at * 1000).toLocaleDateString())}</div>
            `;
            
            card.onclick = async () => {
                const fileData = await apiFetch(`/api/documents/${encodeURIComponent(doc.name)}`);
                
                document.getElementById('docTitle').value = doc.name.replace(/\.[^/.]+$/, ""); // strip extension for title input
                document.getElementById('docEditor').value = fileData.content;
                document.getElementById('deleteDocBtn').style.display = 'inline-block';
                activeDocumentName = doc.name;
                
                document.querySelectorAll('#docsList .list-item-card').forEach(c => c.classList.remove('active'));
                card.classList.add('active');
            };
            
            list.appendChild(card);
        });
    } catch(e) {
        console.error(e);
    }
}

// =====================================================================
// NOTES & TASKS LOGIC
// =====================================================================
let selectedNoteBg = '#fef08a';

window.selectNoteColor = function(color, el) {
    selectedNoteBg = color;
    document.querySelectorAll('.color-dot').forEach(dot => dot.classList.remove('active'));
    el.classList.add('active');
};

window.addNote = async function() {
    const title = document.getElementById('noteTitle').value.trim();
    const content = document.getElementById('noteContent').value.trim();
    
    if (!title && !content) return;
    
    try {
        await apiFetch('/api/notes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, content, color: selectedNoteBg })
        });
        
        document.getElementById('noteTitle').value = '';
        document.getElementById('noteContent').value = '';
        loadNotes();
    } catch(e) {
        console.error(e);
    }
};

window.deleteNote = async function(id) {
    try {
        await apiFetch(`/api/notes/${encodeURIComponent(id)}`, { method: 'DELETE' });
        loadNotes();
    } catch(e) {
        console.error(e);
    }
};

async function loadNotes() {
    try {
        const data = await apiFetch('/api/notes');
        const grid = document.getElementById('notesGrid');
        grid.innerHTML = '';
        
        const notes = data.notes || [];
        if (notes.length === 0) {
            setEmptyState(grid, 'No notes yet. Add one above!', 'grid-column: 1/-1;');
            return;
        }
        
        notes.forEach(note => {
            const card = document.createElement('div');
            card.classList.add('sticky-note');
            // Theme-aware surface via data-note-color (CSS maps the palette
            // hexes to tinted surfaces per theme). An inline pale background
            // overrode that and left dark-theme light text illegible.
            const knownColors = ['#fef08a', '#fbcfe8', '#bfdbfe', '#bbf7d0'];
            if (note.color && knownColors.includes(String(note.color).toLowerCase())) {
                card.dataset.noteColor = String(note.color).toLowerCase();
            }
            
            card.innerHTML = `
                ${note.title ? `<div class="sticky-note-title">${escapeHtml(note.title)}</div>` : ''}
                <div class="sticky-note-content">${escapeHtml(note.content)}</div>
                <div class="sticky-note-actions">
                    <button onclick="deleteNote(${jsString(note.id)})" title="Delete note"><i class="fa-regular fa-trash-can"></i></button>
                </div>
            `;
            grid.appendChild(card);
        });
    } catch(e) {
        console.error(e);
    }
}

window.addTask = async function() {
    const text = document.getElementById('taskInput').value.trim();
    const priority = document.getElementById('taskPriority').value;
    
    if (!text) return;
    
    try {
        await apiFetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, completed: false, priority })
        });
        
        document.getElementById('taskInput').value = '';
        loadTasks();
    } catch(e) {
        console.error(e);
    }
};

window.toggleTask = async function(id, text, checked, priority) {
    try {
        await apiFetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id, text, completed: checked, priority })
        });
        loadTasks();
    } catch(e) {
        console.error(e);
    }
};

window.deleteTask = async function(id) {
    try {
        await apiFetch(`/api/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' });
        loadTasks();
    } catch(e) {
        console.error(e);
    }
};

async function loadTasks() {
    try {
        const data = await apiFetch('/api/tasks');
        const list = document.getElementById('tasksList');
        list.innerHTML = '';
        
        const tasks = data.tasks || [];
        if (tasks.length === 0) {
            setEmptyState(list, 'No active agent tasks.');
            return;
        }
        
        tasks.forEach(task => {
            const item = document.createElement('div');
            item.classList.add('task-item');
            if (task.completed) item.classList.add('completed');
            
            item.innerHTML = `
                <div class="task-item-left">
                    <input type="checkbox" ${task.completed ? 'checked' : ''} onchange="toggleTask(${jsString(task.id)}, ${jsString(task.text)}, this.checked, ${jsString(task.priority)})">
                    <span class="task-text">${escapeHtml(task.text)}</span>
                </div>
                <div style="display: flex; align-items: center; gap: 12px;">
                    <span class="task-priority-badge ${escapeHtml(task.priority)}">${escapeHtml(task.priority)}</span>
                    <div class="task-item-actions">
                        <button onclick="deleteTask(${jsString(task.id)})" title="Delete task"><i class="fa-regular fa-trash-can"></i></button>
                    </div>
                </div>
            `;
            list.appendChild(item);
        });
        if (typeof window.loadDetailsTasks === 'function') {
            window.loadDetailsTasks();
        }
    } catch(e) {
        console.error(e);
    }
}

// =====================================================================
// MEMORY & SKILLS LOGIC (BRAIN FLOATING WINDOW DASHBOARD)
// =====================================================================
window.switchBrainTab = function(tabName) {
    const tabs = document.querySelectorAll('.brain-tab');
    tabs.forEach(tab => {
        if (tab.dataset.brainTab === tabName) {
            tab.classList.add('active');
        } else {
            tab.classList.remove('active');
        }
    });

    const panels = document.querySelectorAll('.brain-tab-panel');
    panels.forEach(panel => {
        if (panel.id === `brain${tabName.charAt(0).toUpperCase() + tabName.slice(1)}Panel`) {
            panel.classList.add('active');
        } else {
            panel.classList.remove('active');
        }
    });

    if (tabName === 'memories') {
        loadMemories();
    } else if (tabName === 'skills') {
        loadSkillsListTab();
    } else if (tabName === 'systemFiles') {
        loadSystemFilesTab();
    }
};

window.loadSystemFilesTab = async function() {
    const userPreview = document.getElementById('userMdPreview');
    const memoryPreview = document.getElementById('memoryMdPreview');
    
    if (!userPreview || !memoryPreview) return;

    const defaultUserContent = `# User Profile & Preferences

## Personal Details
- **Name**: User
- **Role**: Software Developer
- **Organization**: Private Workspace

## Development Preferences
- **Editor**: VS Code / Cursor
- **Coding Style**: Concise, modular, commented functions
- **Language Preferences**: Python, JavaScript, HTML/CSS

## Communication Preferences
- **Response Style**: Direct and professional, avoid conversational filler
- **Form of Address**: Casual / Direct`;

    const workspaceLabel = document.getElementById('detailsWorkspacePath')?.textContent || 'Workspace root';
    const defaultMemoryContent = `# System Facts & Environment Memory

## Working Directory
- **Workspace Path**: \`${workspaceLabel}\`
- **OS**: Windows (PowerShell/CMD)

## Configured Tools
- **Command Execution**: Enabled (cmd/powershell)
- **Science Skills**: AlphaFold, ChemBL, ClinicalTrials, ClinVar, dbSNP, Ensembl, PubMed, reactome, STRING, etc.
- **Local Models**: Supported (Ollama)

## System Integration Notes
- The agent executes tasks in an autonomous loop with self-healing diagnostics.
- Command permissions are monitored and prompt authorization cards when required.`;

    // Load USER.md
    try {
        let userRes = await fetch('/api/documents/USER.md');
        if (userRes.status === 404) {
            // Seed it
            await apiFetch('/api/documents', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: 'USER.md', content: defaultUserContent })
            });
            userPreview.innerText = defaultUserContent;
        } else {
            const userData = await userRes.json();
            userPreview.innerText = userData.content || "Empty USER.md profile.";
        }
    } catch(e) {
        userPreview.innerText = "Error loading USER.md: " + e.message;
    }

    // Load MEMORY.md
    try {
        let memRes = await fetch('/api/documents/MEMORY.md');
        if (memRes.status === 404) {
            // Seed it
            await apiFetch('/api/documents', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: 'MEMORY.md', content: defaultMemoryContent })
            });
            memoryPreview.innerText = defaultMemoryContent;
        } else {
            const memData = await memRes.json();
            memoryPreview.innerText = memData.content || "Empty MEMORY.md file.";
        }
    } catch(e) {
        memoryPreview.innerText = "Error loading MEMORY.md: " + e.message;
    }
};

window.curateFileWithAI = async function(docName) {
    const instruction = prompt(`Enter instructions for the AI to curate and update ${docName} (e.g., 'Update my preferred programming language to TypeScript'):`);
    if (!instruction) return;
    
    showToast(`Curating ${docName} with AI...`);
    try {
        // 1. Get current content
        const fileRes = await apiFetch(`/api/documents/${encodeURIComponent(docName)}`);
        const currentContent = fileRes.content;
        
        // 2. Call AI edit
        const selectedModel = window.selectedModelId || "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b";
        const response = await apiFetch('/api/documents/ai-edit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentContent,
                instruction: instruction,
                model: selectedModel
            })
        });
        
        const revisedContent = response.revised_content;
        if (!revisedContent) {
            throw new Error("Empty response from AI editor");
        }
        
        // 3. Save revised content
        await apiFetch('/api/documents', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: docName, content: revisedContent })
        });
        
        showToast(`${docName} curated and saved successfully!`);
        await loadSystemFilesTab(); // refresh preview
    } catch(e) {
        console.error("AI Curation failed:", e);
        showToast(`Curation failed: ${e.message}`);
    }
};

window.openDocumentInEditor = async function(docName) {
    // 1. Switch to the documents tab
    switchTab('documents');
    
    // 2. Fetch the document content
    try {
        const fileData = await apiFetch(`/api/documents/${encodeURIComponent(docName)}`);
        document.getElementById('docTitle').value = docName.replace(/\.[^/.]+$/, ""); // strip extension
        document.getElementById('docEditor').value = fileData.content;
        document.getElementById('deleteDocBtn').style.display = 'inline-block';
        activeDocumentName = docName;
        
        // Reload list and highlight active
        await loadDocuments();
    } catch(e) {
        console.error("Error opening document:", e);
        showToast("Error loading document: " + e.message);
    }
};

window.minimizeBrainWindow = function() {
    const win = document.querySelector('.brain-window');
    if (win) {
        win.classList.toggle('minimized');
    }
};

window.closeBrainWindow = function() {
    if (typeof window.switchTab === 'function') {
        window.switchTab('chat');
    }
};

window.deleteMemory = async function(id) {
    try {
        await apiFetch(`/api/memories/${encodeURIComponent(id)}`, { method: 'DELETE' });
        loadMemories();
    } catch(e) {
        console.error("Failed to delete memory:", e);
    }
};

window.loadMemories = async function() {
    try {
        const data = await apiFetch('/api/memories');
        const listContainer = document.getElementById('brainMemoriesListContainer');
        if (!listContainer) return;
        listContainer.innerHTML = '';
        
        let memories = data.memories || [];
        
        const searchInput = document.getElementById('memorySearchInput');
        const query = searchInput ? searchInput.value.trim().toLowerCase() : '';
        if (query) {
            memories = memories.filter(m => (m.text || '').toLowerCase().includes(query));
        }

        const sortSelect = document.getElementById('memorySortSelect');
        const sortBy = sortSelect ? sortSelect.value : 'newest';
        if (sortBy === 'newest') {
            memories.reverse();
        }

        const count = memories.length;
        const totalCount = (data.memories || []).length;
        document.getElementById('brainMemoriesCount').innerText = totalCount;
        document.getElementById('memoriesSubCount').innerText = `${count} memories`;

        if (count === 0) {
            listContainer.innerHTML = `
                <div class="brain-empty-state">
                    <i class="fa-regular fa-face-smile"></i>
                    <div class="brain-empty-state-title">No memories yet</div>
                    <button class="brain-empty-state-link" onclick="switchBrainTab('add')">Import in Add tab</button>
                </div>
            `;
            return;
        }

        memories.forEach(mem => {
            const item = document.createElement('div');
            item.classList.add('brain-memory-item');
            item.innerHTML = `
                <div class="brain-memory-content">${escapeHtml(mem.text)}</div>
                <div class="brain-memory-actions">
                    <span class="brain-memory-badge">${escapeHtml(mem.source || 'manual')}</span>
                    <button class="brain-memory-delete-btn" onclick="deleteMemory(${jsString(mem.id)})" title="Forget memory"><i class="fa-regular fa-trash-can"></i></button>
                </div>
            `;
            listContainer.appendChild(item);
        });
        if (typeof window.loadDetailsMemory === 'function') {
            window.loadDetailsMemory();
        }
    } catch(e) {
        console.error("Error loading memories:", e);
    }
};

window.filterMemories = function() {
    loadMemories();
};

window.tidyMemories = async function() {
    const listContainer = document.getElementById('brainMemoriesListContainer');
    if (listContainer) {
        listContainer.innerHTML = `
            <div class="brain-empty-state">
                <i class="fa-solid fa-spinner fa-spin"></i>
                <div class="brain-empty-state-title">Tidying memories...</div>
            </div>
        `;
    }
    
    try {
        const data = await apiFetch('/api/memories');
        const memories = data.memories || [];
        
        const seen = new Set();
        const duplicates = [];
        for (const m of memories) {
            const normalized = m.text.trim().toLowerCase();
            if (seen.has(normalized)) {
                duplicates.push(m.id);
            } else {
                seen.add(normalized);
            }
        }
        
        if (duplicates.length > 0) {
            for (const id of duplicates) {
                await apiFetch(`/api/memories/${encodeURIComponent(id)}`, { method: 'DELETE' });
            }
            showToast(`Removed ${duplicates.length} duplicate memories.`);
        } else {
            showToast("No duplicate memories found. Memories are already tidy!");
        }
    } catch (e) {
        console.error("Tidy failed:", e);
    } finally {
        loadMemories();
    }
};

window.loadSkillsListTab = async function() {
    try {
        const data = await apiFetch('/api/skills?include_drafts=true');
        const listContainer = document.getElementById('brainSkillsListContainer');
        if (!listContainer) return;
        listContainer.innerHTML = '';
        
        let skills = data.skills || [];
        
        const searchInput = document.getElementById('skillsSearchInput');
        const query = searchInput ? searchInput.value.trim().toLowerCase() : '';
        if (query) {
            skills = skills.filter(s => 
                (s.name || '').toLowerCase().includes(query) || 
                (s.description || '').toLowerCase().includes(query)
            );
        }

        const categorySelect = document.getElementById('skillsCategorySelect');
        const category = categorySelect ? categorySelect.value : 'all';
        const isDraftSkill = (s) => s.status === 'draft' || (s.name || '').startsWith('draft-');
        if (category === 'published') {
            skills = skills.filter(s => !isDraftSkill(s));
        } else if (category === 'draft') {
            skills = skills.filter(s => isDraftSkill(s));
        }

        const count = skills.length;
        const totalCount = (data.skills || []).length;
        document.getElementById('brainSkillsCount').innerText = totalCount;
        document.getElementById('skillsSubCount').innerText = `${count} skills`;

        if (count === 0) {
            listContainer.innerHTML = `
                <div class="brain-empty-state">
                    <i class="fa-solid fa-bolt"></i>
                    <div class="brain-empty-state-title">No skills found</div>
                    <button class="brain-empty-state-link" onclick="switchBrainTab('add')">Create a skill</button>
                </div>
            `;
            return;
        }

        skills.forEach((skill, idx) => {
            const card = document.createElement('div');
            card.classList.add('brain-skill-card');
            
            const isDraft = isDraftSkill(skill);
            const badgeClass = isDraft ? 'brain-skill-badge-draft' : 'brain-skill-badge-published';
            const badgeText = isDraft ? 'draft' : 'published';
            
            const detailId = `skill-detail-${idx}`;
            
            card.innerHTML = `
                <div class="brain-skill-header">
                    <div class="brain-skill-info-left">
                        <div class="brain-skill-title-row">
                            <span class="brain-skill-title">${escapeHtml(skill.name)}</span>
                            <span class="${badgeClass}">${badgeText}</span>
                            <span class="brain-skill-score">80%</span>
                            <span class="brain-skill-usage">- 0u</span>
                        </div>
                    </div>
                    <div class="brain-skill-actions-right">
                        <button class="brain-skill-menu-btn" onclick="showSkillMenu(${jsString(skill.name)}, event)"><i class="fa-solid fa-ellipsis-vertical"></i></button>
                    </div>
                </div>
                
                <button class="brain-skill-arrow-btn expanded" onclick="toggleSkillDetails('${detailId}', this)" aria-expanded="true">
                    <i class="fa-solid fa-chevron-right"></i>
                </button>
                
                <div class="brain-skill-details active" id="${detailId}">
                    <div class="brain-skill-desc">${escapeHtml(skill.description)}</div>
                    ${skill.when_to_use ? `
                    <div class="brain-skill-detail-field">
                        <span class="brain-skill-detail-label">When to use:</span>
                        <span>${escapeHtml(skill.when_to_use)}</span>
                    </div>
                    ` : ''}
                    ${skill.how ? `
                    <div class="brain-skill-detail-field">
                        <span class="brain-skill-detail-label">How:</span>
                        <span style="font-family: monospace; font-size: 0.78rem; display: block; background: rgba(0,0,0,0.2); padding: 8px; border-radius: 4px; margin-top: 4px; white-space: pre-wrap;">${escapeHtml(skill.how)}</span>
                    </div>
                    ` : ''}
                    ${skill.tags && skill.tags.length > 0 ? `
                    <div class="brain-skill-tags-list">
                        ${skill.tags.map(t => `<span class="brain-skill-tag">${escapeHtml(t)}</span>`).join('')}
                    </div>
                    ` : ''}
                </div>
            `;
            listContainer.appendChild(card);
        });
    } catch (e) {
        console.error("Error loading skills list tab", e);
    }
};

window.toggleSkillDetails = function(detailId, btn) {
    const details = document.getElementById(detailId);
    if (details) {
        const isCurrentlyActive = details.classList.contains('active');
        if (isCurrentlyActive) {
            details.classList.remove('active');
            btn.classList.remove('expanded');
            btn.setAttribute('aria-expanded', 'false');
        } else {
            details.classList.add('active');
            btn.classList.add('expanded');
            btn.setAttribute('aria-expanded', 'true');
        }
    }
};

window.filterSkills = function() {
    loadSkillsListTab();
};

window.showSkillMenu = function(skillName, event) {
    if (event) event.stopPropagation();
    showToast(`Options for ${skillName} — audit, delete, configure.`);
};

window.auditAllSkills = function() {
    showToast('Runtime skill-health audit is unavailable. Listed instructions and static metadata do not verify dependencies or integrations.');
};

window.handleManualMemoryKeydown = function(event) {
    if (event.key === 'Enter') {
        submitManualMemory();
    }
};

window.submitManualMemory = async function() {
    const input = document.getElementById('manualMemoryInput');
    if (!input) return;
    const text = input.value.trim();
    if (!text) return;
    
    try {
        await apiFetch('/api/memories', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, source: 'manual', tags: [] })
        });
        input.value = '';
        showToast("Memory saved successfully!");
        loadMemories();
        switchBrainTab('memories');
    } catch (e) {
        console.error("Failed to save memory:", e);
        showToast("Error saving memory: " + e.message);
    }
};

window.triggerMemoryImport = function() {
    const fileInput = document.getElementById('memoryImportFileInput');
    if (fileInput) fileInput.click();
};

window.handleMemoryImportFile = async function(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = async function(e) {
        try {
            const fileContent = e.target.result;
            let memoriesToImport = [];
            
            if (file.name.endsWith('.json')) {
                const parsed = JSON.parse(fileContent);
                memoriesToImport = Array.isArray(parsed) ? parsed : (parsed.memories || []);
            } else {
                memoriesToImport = fileContent.split('\n')
                    .map(line => line.trim())
                    .filter(line => line.length > 0)
                    .map(text => ({ text, source: 'imported' }));
            }
            
            await apiFetch('/api/memories/import', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ memories: memoriesToImport })
            });
            
            showToast(`Successfully imported memories from ${file.name}!`);
            loadMemories();
            switchBrainTab('memories');
        } catch (err) {
            console.error("Import failed:", err);
            showToast("Import failed: " + err.message);
        }
    };
    reader.readAsText(file);
    event.target.value = '';
};

window.triggerMemoryExport = async function() {
    try {
        const data = await apiFetch('/api/memories/export');
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `private_agent_memories_${Date.now()}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        showToast("Exported memories successfully!");
    } catch (e) {
        console.error("Export failed:", e);
        showToast("Export failed: " + e.message);
    }
};

window.submitManualSkill = async function() {
    const titleInput = document.getElementById('manualSkillTitle');
    const whenInput = document.getElementById('manualSkillWhen');
    const howInput = document.getElementById('manualSkillHow');
    const tagsInput = document.getElementById('manualSkillTags');
    
    if (!titleInput || !howInput) return;
    
    const name = titleInput.value.trim();
    const when_to_use = whenInput ? whenInput.value.trim() : '';
    const how = howInput.value.trim();
    const description = when_to_use || 'Manual custom skill created in the dashboard.';
    const tags = tagsInput ? tagsInput.value.split(',').map(t => t.trim()).filter(t => t.length > 0) : [];
    
    if (!name || !how) {
        showToast("Title and How are required fields!");
        return;
    }
    
    try {
        await apiFetch('/api/skills', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                description,
                when_to_use,
                how,
                tags
            })
        });
        
        titleInput.value = '';
        if (whenInput) whenInput.value = '';
        howInput.value = '';
        if (tagsInput) tagsInput.value = '';
        
        showToast("Skill draft saved for review. It is not active.");
        loadSkillsListTab();
        switchBrainTab('skills');
    } catch (e) {
        console.error("Failed to create skill:", e);
        showToast("Failed to create skill: " + e.message);
    }
};

window.updateConfidenceLabel = function(value) {
    const label = document.getElementById('settingConfidenceLabel');
    if (label) {
        label.innerText = `≥ ${value}%`;
    }
};

function showToast(message) {
    const existing = document.querySelector('.brain-toast');
    if (existing) existing.remove();
    
    const toast = document.createElement('div');
    toast.className = 'brain-toast';
    toast.style.cssText = `
        position: fixed;
        bottom: 24px;
        left: 50%;
        transform: translateX(-50%);
        background: rgba(15, 23, 42, 0.95);
        color: #fff;
        border: 1px solid rgba(56, 189, 248, 0.3);
        border-radius: 8px;
        padding: 10px 16px;
        font-size: 0.85rem;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.4);
        z-index: 99999;
        pointer-events: none;
        transition: opacity 0.3s;
    `;
    toast.innerText = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ============================================
// THEME EDITOR - Color customization system
// ============================================

const PRESET_THEMES = {
    dark: {
        name: 'Dark',
        bg: '#16130F',
        panel: '#1C1813',
        text: '#F5EFE3',
        accent: '#BBA780',
        border: '#3D352A',
        success: '#E3C27C',
        warning: '#C9973F',
        error: '#E08A63'
    },
    light: {
        name: 'Light',
        bg: '#F7F3EA',
        panel: '#EFEBDF',
        text: '#2A2318',
        accent: '#806638',
        border: '#DCD2BE',
        success: '#7A5F1E',
        warning: '#9A6A1B',
        error: '#B0522B'
    },
    espresso: {
        name: 'Espresso',
        bg: '#171310',
        panel: '#221B14',
        text: '#EFE6D2',
        accent: '#A68A56',
        border: '#453A2A',
        success: '#D9B978',
        warning: '#C9973F',
        error: '#E08A63'
    },
    bronze: {
        name: 'Bronze',
        bg: '#241A0E',
        panel: '#332514',
        text: '#F3E7CE',
        accent: '#C9973F',
        border: '#5C4526',
        success: '#E8CE96',
        warning: '#D9A84E',
        error: '#E8916A'
    },
    sand: {
        name: 'Sand',
        bg: '#F3ECDC',
        panel: '#FFFBF2',
        text: '#33291A',
        accent: '#8A6D3B',
        border: '#D8C9A8',
        success: '#7A5F1E',
        warning: '#9A6A1B',
        error: '#B0522B'
    },
    ember: {
        name: 'Ember',
        bg: '#2A170D',
        panel: '#3E2415',
        text: '#FFE8C8',
        accent: '#E08A3C',
        border: '#6E4525',
        success: '#EBC07A',
        warning: '#E8A33D',
        error: '#E86A4E'
    }
};

// Load saved theme on startup
window.addEventListener('DOMContentLoaded', () => {
    loadSavedTheme();
});

function loadSavedTheme() {
    const saved = localStorage.getItem('private-agent-theme');
    let themeName = 'dark';
    if (saved) {
        try {
            const theme = JSON.parse(saved);
            const presetName = theme.name || null;
            themeName = (presetName || 'dark').toLowerCase();
            applyThemeToCSS(theme, presetName);
            updateThemeInputs(theme);
            // If preset name exists, update preset buttons
            if (presetName && PRESET_THEMES[presetName]) {
                updatePresetButtons(presetName);
            }
        } catch (e) {
            console.error('Error loading saved theme:', e);
        }
    } else {
        const legacy = localStorage.getItem('theme') || 'dark';
        themeName = legacy.toLowerCase();
        if (PRESET_THEMES[themeName]) {
            // First visit: apply the default without persisting it, so an
            // explicit choice (toggle / preset / custom) is what gets saved.
            const theme = PRESET_THEMES[themeName];
            applyThemeToCSS(theme, themeName);
            updateThemeInputs(theme);
            updatePresetButtons(themeName);
            updateMetaThemeColor(theme.bg);
        }
    }
    
    // Sync body class
    if (themeName === 'light') {
        document.body.classList.remove('dark-theme');
    } else {
        document.body.classList.add('dark-theme');
    }
    syncThemeToggleBtn(themeName === 'light');
}

function applyThemeToCSS(theme, presetName) {
    const root = document.documentElement;
    presetName=presetName?.toLowerCase();
    if(presetName==='dark'||presetName==='light')theme=PRESET_THEMES[presetName];
    const roles={app:'bg',sidebar:'panel',elevated:'panel',text:'text',accent:'accent',border:'border',success:'success',warning:'warning',error:'error'};
    for(const [role,key] of Object.entries(roles)){
        if(presetName==='dark'||presetName==='light')root.style.removeProperty('--atelier-'+role);
        else if(/^#[0-9a-f]{6}$/i.test(theme[key]||''))root.style.setProperty('--atelier-'+role,theme[key]);
    }
    
    // Set CSS variables directly
    root.style.setProperty('--pa-bg', theme.bg);
    root.style.setProperty('--pa-panel', theme.panel);
    root.style.setProperty('--pa-text', theme.text);
    root.style.setProperty('--pa-accent', theme.accent);
    root.style.setProperty('--pa-border', theme.border);
    root.style.setProperty('--pa-success', theme.success);
    root.style.setProperty('--pa-warning', theme.warning);
    root.style.setProperty('--pa-error', theme.error);

    // Set data-theme attribute
    if (presetName) {
        root.setAttribute('data-theme', presetName);
    } else {
        root.removeAttribute('data-theme');
    }
}

function updateThemeInputs(theme) {
    const ids = ['Bg', 'Panel', 'Text', 'Accent', 'Border', 'Success', 'Warning', 'Error'];
    const keys = ['bg', 'panel', 'text', 'accent', 'border', 'success', 'warning', 'error'];
    
    ids.forEach((id, i) => {
        const input = document.getElementById('theme' + id);
        const hex = document.getElementById('theme' + id + 'Hex');
        if (input && theme[keys[i]]) input.value = theme[keys[i]];
        if (hex && theme[keys[i]]) hex.textContent = theme[keys[i]];
    });
}

function updatePresetButtons(themeName) {
    document.querySelectorAll('.preset-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.theme === themeName) {
            btn.classList.add('active');
        }
    });
}

window.toggleThemeEditor = function() {
    const editor = document.getElementById('themeEditor');
    const chevron = document.getElementById('themeChevron');
    const h3 = chevron?.parentElement;
    
    if (editor.style.display === 'none') {
        editor.style.display = 'block';
        h3?.classList.add('open');
    } else {
        editor.style.display = 'none';
        h3?.classList.remove('open');
    }
};

function applyPresetTheme(presetName) {
    const theme = PRESET_THEMES[presetName];
    if (!theme) return;
    
    // Update CSS with preset name for proper data-theme handling
    applyThemeToCSS(theme, presetName);
    
    // Update inputs
    updateThemeInputs(theme);
    
    // Update preset buttons
    updatePresetButtons(presetName);
    
    // Save to localStorage with preset name
    localStorage.setItem('private-agent-theme', JSON.stringify({...theme, name: presetName}));
    
    // Update meta theme-color
    updateMetaThemeColor(theme.bg);
    
    // Sync body class
    if (presetName === 'light') {
        document.body.classList.remove('dark-theme');
        localStorage.setItem('theme', 'light');
    } else {
        document.body.classList.add('dark-theme');
        localStorage.setItem('theme', 'dark');
    }
    syncThemeToggleBtn(presetName === 'light');
}
window.applyPresetTheme = applyPresetTheme;

window.updateCustomTheme = function() {
    const theme = {
        bg: document.getElementById('themeBg')?.value || '#0d1117',
        panel: document.getElementById('themePanel')?.value || '#161b22',
        text: document.getElementById('themeText')?.value || '#c9d1d9',
        accent: document.getElementById('themeAccent')?.value || '#58a6ff',
        border: document.getElementById('themeBorder')?.value || '#30363d',
        success: document.getElementById('themeSuccess')?.value || '#3fb950',
        warning: document.getElementById('themeWarning')?.value || '#d29922',
        error: document.getElementById('themeError')?.value || '#f85149'
    };
    
    // Update hex displays (guarded: a missing readout must never abort the theme apply)
    [['themeBgHex', theme.bg], ['themePanelHex', theme.panel], ['themeTextHex', theme.text],
     ['themeAccentHex', theme.accent], ['themeBorderHex', theme.border], ['themeSuccessHex', theme.success],
     ['themeWarningHex', theme.warning], ['themeErrorHex', theme.error]].forEach(function (pair) {
        const el = document.getElementById(pair[0]);
        if (el) el.textContent = pair[1];
    });
    
    // Apply theme
    applyThemeToCSS(theme);
    
    // Clear preset button active state
    document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
    
    // Save to localStorage
    localStorage.setItem('private-agent-theme', JSON.stringify(theme));
    
    // Update meta theme-color
    updateMetaThemeColor(theme.bg);
};

window.exportTheme = function() {
    const theme = {
        bg: document.getElementById('themeBg')?.value,
        panel: document.getElementById('themePanel')?.value,
        text: document.getElementById('themeText')?.value,
        accent: document.getElementById('themeAccent')?.value,
        border: document.getElementById('themeBorder')?.value,
        success: document.getElementById('themeSuccess')?.value,
        warning: document.getElementById('themeWarning')?.value,
        error: document.getElementById('themeError')?.value,
        exportedAt: new Date().toISOString()
    };
    
    const blob = new Blob([JSON.stringify(theme, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'private-agent-theme.json';
    a.click();
    URL.revokeObjectURL(url);
};

window.importTheme = function(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const theme = JSON.parse(e.target.result);
            
            // Validate theme has required properties
            if (!theme.bg || !theme.panel || !theme.text || !theme.accent) {
                alert('Invalid theme file: missing required color properties');
                return;
            }
            
            // Apply theme
            applyThemeToCSS(theme);
            updateThemeInputs(theme);
            
            // Clear preset button active state
            document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
            
            // Save to localStorage
            localStorage.setItem('private-agent-theme', JSON.stringify(theme));
            
            // Update meta theme-color
            updateMetaThemeColor(theme.bg);
            
            alert('Theme imported successfully!');
        } catch (err) {
            alert('Error importing theme: ' + err.message);
        }
    };
    reader.readAsText(file);
    event.target.value = ''; // Reset file input
};

window.resetTheme = function() {
    // Apply default dark theme
    applyPresetTheme('dark');
};

function updateMetaThemeColor(color) {
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) {
        meta.content = color;
    }
}

// Auto-apply CSS variables for theme support (handled by style.css)
function initThemeCSSVariables() {
    // Theme system now uses data-theme attribute + CSS variables in style.css
    // Nothing to initialize here - styles are pre-defined
}

// Initialize theme CSS variables
initThemeCSSVariables();

// ============================================
// ENHANCED COMPARE - Synthesis Mode
// ============================================

window.hideSynthesis = function() {
    const result = document.getElementById('synthesisResult');
    if (result) {
        result.style.display = 'none';
    }
};

window.runSynthesis = async function() {
    const details = window.activeCompareDetails;
    if (!details || !details.response_a || !details.response_b) {
        console.error('No comparison details available for synthesis');
        return;
    }
    
    const synthesisResult = document.getElementById('synthesisResult');
    const synthesisContent = document.getElementById('synthesisContent');
    
    if (!synthesisResult || !synthesisContent) return;
    
    // Show synthesis panel
    synthesisResult.style.display = 'block';
    synthesisContent.innerHTML = '<div class="synthesis-thinking"><i class="fa-solid fa-spinner fa-spin"></i> Analyzing responses with AI judge...</div>';
    
    const prompt = `You are an expert AI judge. Compare these two model responses and determine which one is better for the given prompt.

PROMPT: "${details.prompt}"

MODEL A RESPONSE:
${details.response_a}

MODEL B RESPONSE:
${details.response_b}

Analyze both responses and provide:
1. A clear verdict on which response is better (Model A, Model B, or Tie)
2. Specific reasons for your decision (bullet points)
3. Any notable strengths or weaknesses of each

Format your response as:
VERDICT: [MODEL_A / MODEL_B / TIE]
REASONS:
- [reason 1]
- [reason 2]
...

Be objective and focus on helpfulness, accuracy, and clarity.`;

    try {
        const response = await fetch(API_BASE + '/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: prompt,
                model: 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b',
                system: 'You are a fair and objective AI judge. Provide clear, concise analysis.'
            })
        });
        
        if (!response.ok) {
            const issue = await response.json().catch(() => ({}));
            throw new Error(issue.detail || `HTTP error ${response.status}`);
        }

        // /api/chat streams SSE (data: events; final event has done:true +
        // final_response), so consume it like the main chat flow does
        // instead of calling response.json() on the stream.
        let analysis = '';
        if (response.body && response.body.getReader) {
            const reader = response.body.getReader();
            const decoder = new TextDecoder('utf-8');
            let buffer = '';
            const consume = (jsonData) => {
                if (!jsonData) return false;
                if (jsonData.done) { analysis = chatFinalText(jsonData); return true; }
                if (typeof jsonData.content === 'string') analysis += jsonData.content;
                return false;
            };
            let finished = false;
            while (!finished) {
                const { value, done } = await reader.read();
                if (done) break;
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop(); // Keep last partial line in buffer
                for (const line of lines) {
                    const cleanLine = line.trim();
                    if (!cleanLine.startsWith('data:')) continue;
                    let jsonData;
                    try { jsonData = JSON.parse(cleanLine.substring(5).trim()); } catch (e) { continue; }
                    if (consume(jsonData)) { finished = true; break; }
                }
                if (finished) { try { reader.cancel(); } catch (e) {} }
            }
            if (!finished && buffer.trim().startsWith('data:')) {
                try { consume(JSON.parse(buffer.trim().substring(5).trim())); } catch (e) {}
            }
        } else {
            const data = await response.json().catch(() => ({}));
            analysis = (data && typeof data.response === 'object') ? chatFinalText(data) : (data.response || data.message || '');
        }
        if (!analysis || analysis === 'No response returned.') analysis = 'Analysis unavailable.';
        
        // Parse the verdict
        let verdict = '';
        let verdictClass = '';
        let verdictIcon = '';
        
        if (analysis.includes('VERDICT: MODEL_A') || analysis.toUpperCase().includes('MODEL A IS BETTER')) {
            verdict = 'Model A Wins';
            verdictClass = 'model-a';
            verdictIcon = 'fa-trophy';
        } else if (analysis.includes('VERDICT: MODEL_B') || analysis.toUpperCase().includes('MODEL B IS BETTER')) {
            verdict = 'Model B Wins';
            verdictClass = 'model-b';
            verdictIcon = 'fa-trophy';
        } else if (analysis.includes('VERDICT: TIE') || analysis.toUpperCase().includes('TIE')) {
            verdict = "It's a Tie";
            verdictClass = 'tie';
            verdictIcon = 'fa-equals';
        } else {
            verdict = 'Analysis Complete';
            verdictClass = '';
            verdictIcon = 'fa-check';
        }
        
        // Extract reasons (lines starting with -)
        const reasons = analysis.split('\n')
            .filter(line => line.trim().startsWith('-'))
            .map(line => `<li>${escapeHtml(line.substring(1).trim())}</li>`)
            .join('');
        
        // Build the synthesis content
        synthesisContent.innerHTML = `
            <div class="synthesis-verdict ${verdictClass}">
                <i class="fa-solid ${verdictIcon}"></i>
                <span>${verdict}</span>
            </div>
            <div class="synthesis-analysis">
                ${reasons ? `<ul class="synthesis-reasons">${reasons}</ul>` : ''}
            </div>
            <div class="synthesis-raw" style="margin-top: 12px; font-size: 0.85rem; color: #8b949e; white-space: pre-wrap;">${escapeHtml(analysis)}</div>
        `;
        
        // Store synthesis for export
        window.lastSynthesis = {
            prompt: details.prompt,
            modelA: details.model_a,
            modelB: details.model_b,
            responseA: details.response_a,
            responseB: details.response_b,
            analysis: analysis,
            verdict: verdict
        };
        
    } catch (e) {
        console.error('Synthesis error:', e);
        synthesisContent.innerHTML = '<div style="color: #f85149;">Error running synthesis. Please try again.</div>';
    }
};

window.exportComparison = function() {
    const details = window.activeCompareDetails;
    if (!details) {
        alert('No comparison to export');
        return;
    }
    
    const exportData = {
        prompt: details.prompt,
        modelA: details.model_a,
        modelB: details.model_b,
        responseA: details.response_a,
        responseB: details.response_b,
        synthesis: window.lastSynthesis || null,
        exportedAt: new Date().toISOString()
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `comparison-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
};

window.askFollowUp = function() {
    const synthesis = window.lastSynthesis;
    if (!synthesis) {
        alert('No synthesis available to ask about');
        return;
    }
    
    // Create a follow-up question based on the synthesis
    const followUp = `Regarding the comparison we just did:
- Prompt: "${synthesis.prompt}"
- Winner: ${synthesis.verdict}

Could you elaborate on why one response was better and what could be improved in the losing response?`;
    
    // Copy to clipboard or open chat with the follow-up
    navigator.clipboard.writeText(followUp).then(() => {
        alert('Follow-up question copied to clipboard! Paste it in the chat to continue the discussion.');
    }).catch(() => {
        prompt('Copy this follow-up question:', followUp);
    });
};

// Override runComparison to include synthesis
const originalRunComparison = window.runComparison;
window.runComparison = async function() {
    const isSynthesis = document.getElementById('compareSynthesisMode')?.checked;
    
    // Call original runComparison
    await originalRunComparison.apply(this, arguments);
    
    // If synthesis is enabled and we have results, run synthesis
    if (isSynthesis && window.activeCompareDetails?.response_a && window.activeCompareDetails?.response_b) {
        setTimeout(() => {
            window.runSynthesis();
        }, 500);
    }
};

// ============================================
// SETTINGS OVERHAUL CONTROLLERS & STORAGE LOGIC
// ============================================

window.switchSettingsTab = function(tabName) {
    // Update sidebar active button
    document.querySelectorAll('.settings-menu-item').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-settings-tab') === tabName) {
            btn.classList.add('active');
        }
    });
    // Update content panel active visibility
    document.querySelectorAll('.settings-tab-content').forEach(panel => {
        panel.classList.remove('active');
        panel.style.display = 'none';
    });
    const targetPanel = document.getElementById('settings-' + tabName);
    if (targetPanel) {
        targetPanel.classList.add('active');
        targetPanel.style.display = 'flex';
    }
};

// Override window.toggleSettings to switch to general settings tab and load inputs
const originalToggleSettings = window.toggleSettings;
window.toggleSettings = function() {
    const modal = document.getElementById('settingsModal');
    if (modal) {
        if (modal.style.display === 'flex') {
            modal.style.display = 'none';
        } else {
            modal.style.display = 'flex';
            window.switchSettingsTab('general');
            fetchSkills();
            loadAllSettings();
        }
    }
};

// Sync settings from localStorage to the backend
async function syncSettingsToBackend() {
    const keys = [
        'settingBackendMode', 'settingBackendUrl', 'settingBackendToken',
        'settingNetworkProxy', 'settingAutoUpdate',
        'settingKeyOpenai', 'settingKeyAnthropic',
        'settingDefaultProvider', 'settingContextWindow',
        'settingAuxVision', 'settingAuxWeb', 'settingAuxSummarize', 'settingAuxSession',
        'toolSet_web', 'toolSet_browser', 'toolSet_shell', 'toolSet_code',
        'toolSet_file', 'toolSet_vision', 'toolSet_tts', 'toolSet_science',
        'settingActiveProfile', 'settingSoulMd', 'settingGlobalSystem',
        'gateway_telegram', 'gateway_discord', 'gateway_slack', 'gateway_whatsapp', 'gateway_email', 'gateway_hass',
        'tgBotToken', 'tgAllowedChats', 'discordWebhook', 'discordBotToken',
        'settingBaseOpenai', 'settingBaseNvidia', 'settingBaseAnthropic', 'settingBaseOllama', 'settingBaseCustom', 'settingKeyCustom'
    ];
    
    const config = {};
    keys.forEach(k => {
        config[k] = localStorage.getItem(k) || '';
    });
    
    try {
        await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
    } catch (e) {
        console.error('Error syncing settings to backend:', e);
    }
}

window.autoConfigureBestAuxModels = function() {
    const vision = document.getElementById('settingAuxVision');
    const web = document.getElementById('settingAuxWeb');
    const summarize = document.getElementById('settingAuxSummarize');
    const session = document.getElementById('settingAuxSession');
    
    if (vision) vision.value = 'openai/gpt-4o-mini';
    if (web) web.value = 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
    if (summarize) summarize.value = 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
    if (session) session.value = 'openai/gpt-4o-mini';
    
    // Save settings
    window.saveModelSettings();
    alert('Auxiliary models populated with recommended defaults: Vision Parsing & Session Search configured with openai/gpt-4o-mini, Web Extract & Context Summarization configured with nvidia/nvidia/nemotron-3.5-lightning-30b-a3b (1M context).');
};

// Load all settings from localStorage
async function loadAllSettings(syncFromBackend = false) {
    if (syncFromBackend) {
        try {
            const backendSettings = await apiFetch('/api/settings');
            if (backendSettings && Object.keys(backendSettings).length > 0) {
                Object.keys(backendSettings).forEach(k => {
                    if (k === 'settingActiveProfile' || k === 'private-agent-browser-profiles') return;
                    if (backendSettings[k] !== null && backendSettings[k] !== undefined) {
                        localStorage.setItem(k, backendSettings[k]);
                    }
                });
            }
        } catch (e) {
            console.error('Error loading settings from backend:', e);
        }
    }

    // General
    const backendMode = localStorage.getItem('settingBackendMode') || 'local';
    const backendModeSelect = document.getElementById('settingBackendMode');
    if (backendModeSelect) {
        backendModeSelect.value = backendMode;
        const remoteRow = document.getElementById('remoteBackendRow');
        if (remoteRow) {
            remoteRow.style.display = backendMode === 'remote' ? 'flex' : 'none';
        }
    }
    
    const backendUrlInput = document.getElementById('settingBackendUrl');
    if (backendUrlInput) backendUrlInput.value = localStorage.getItem('settingBackendUrl') || 'http://127.0.0.1:8002';
    
    const backendTokenInput = document.getElementById('settingBackendToken');
    if (backendTokenInput) backendTokenInput.value = localStorage.getItem('settingBackendToken') || '';
    
    const proxyInput = document.getElementById('settingNetworkProxy');
    if (proxyInput) proxyInput.value = localStorage.getItem('settingNetworkProxy') || '';
    
    const autoUpdateChk = document.getElementById('settingAutoUpdate');
    if (autoUpdateChk) autoUpdateChk.checked = localStorage.getItem('settingAutoUpdate') === 'true';

    // Credentials
    const keyOpenai = document.getElementById('settingKeyOpenai');
    if (keyOpenai) keyOpenai.value = localStorage.getItem('settingKeyOpenai') || '';
    
    const keyAnthropic = document.getElementById('settingKeyAnthropic');
    if (keyAnthropic) keyAnthropic.value = localStorage.getItem('settingKeyAnthropic') || '';

    // Base URLs & Overrides
    const baseOpenai = document.getElementById('settingBaseOpenai');
    if (baseOpenai) baseOpenai.value = localStorage.getItem('settingBaseOpenai') || '';
    const baseNvidia = document.getElementById('settingBaseNvidia');
    if (baseNvidia) baseNvidia.value = localStorage.getItem('settingBaseNvidia') || '';
    const baseAnthropic = document.getElementById('settingBaseAnthropic');
    if (baseAnthropic) baseAnthropic.value = localStorage.getItem('settingBaseAnthropic') || '';
    const baseOllama = document.getElementById('settingBaseOllama');
    if (baseOllama) baseOllama.value = localStorage.getItem('settingBaseOllama') || '';
    const baseCustom = document.getElementById('settingBaseCustom');
    if (baseCustom) baseCustom.value = localStorage.getItem('settingBaseCustom') || '';
    const keyCustom = document.getElementById('settingKeyCustom');
    if (keyCustom) keyCustom.value = localStorage.getItem('settingKeyCustom') || '';

    // Models
    const defProvider = document.getElementById('settingDefaultProvider');
    if (defProvider) defProvider.value = localStorage.getItem('settingDefaultProvider') || 'nvidia';
    
    const contextWin = document.getElementById('settingContextWindow');
    if (contextWin) contextWin.value = localStorage.getItem('settingContextWindow') || '0';
    
    const auxVision = document.getElementById('settingAuxVision');
    if (auxVision) auxVision.value = localStorage.getItem('settingAuxVision') || 'openai/gpt-4o-mini';
    
    const auxWeb = document.getElementById('settingAuxWeb');
    if (auxWeb) auxWeb.value = localStorage.getItem('settingAuxWeb') || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
    
    const auxSummarize = document.getElementById('settingAuxSummarize');
    if (auxSummarize) auxSummarize.value = localStorage.getItem('settingAuxSummarize') || 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b';
    
    const auxSession = document.getElementById('settingAuxSession');
    if (auxSession) auxSession.value = localStorage.getItem('settingAuxSession') || 'openai/gpt-4o-mini';

    // Toolsets
    const tools = ['web', 'browser', 'shell', 'code', 'file', 'vision', 'tts', 'science'];
    tools.forEach(t => {
        const chk = document.getElementById('toolSet_' + t);
        if (chk) {
            const val = localStorage.getItem('toolSet_' + t);
            if (val === null) {
                chk.checked = t !== 'tts';
            } else {
                chk.checked = val === 'true';
            }
        }
    });

    // Cron jobs
    renderCronJobs();

    // Memory & Soul
    window.loadBrowserProfiles();
    
    const soulMd = document.getElementById('settingSoulMd');
    if (soulMd) soulMd.value = localStorage.getItem('settingSoulMd') || '';
    
    const globalSys = document.getElementById('settingGlobalSystem');
    if (globalSys) globalSys.value = localStorage.getItem('settingGlobalSystem') || '';

    // Gateways
    const gateways = ['telegram', 'discord', 'slack', 'whatsapp', 'email', 'hass'];
    gateways.forEach(g => {
        const chk = document.getElementById('gateway_' + g);
        if (chk) {
            chk.checked = localStorage.getItem('gateway_' + g) === 'true';
            const configCard = document.getElementById('gatewayConfig_' + g);
            if (configCard) {
                configCard.style.display = chk.checked ? 'block' : 'none';
            }
        }
    });
    
    // Gateway credentials
    const tgBotToken = document.getElementById('tgBotToken');
    if (tgBotToken) tgBotToken.value = localStorage.getItem('tgBotToken') || '';
    const tgAllowedChats = document.getElementById('tgAllowedChats');
    if (tgAllowedChats) tgAllowedChats.value = localStorage.getItem('tgAllowedChats') || '';
    const discordWebhook = document.getElementById('discordWebhook');
    if (discordWebhook) discordWebhook.value = localStorage.getItem('discordWebhook') || '';
    const discordBotToken = document.getElementById('discordBotToken');
    if (discordBotToken) discordBotToken.value = localStorage.getItem('discordBotToken') || '';

    // MCP Servers
    renderMcpServers();
}

window.saveGeneralSettings = function() {
    const backendMode = document.getElementById('settingBackendMode')?.value || 'local';
    localStorage.setItem('settingBackendMode', backendMode);
    
    const remoteRow = document.getElementById('remoteBackendRow');
    if (remoteRow) {
        remoteRow.style.display = backendMode === 'remote' ? 'flex' : 'none';
    }

    localStorage.setItem('settingBackendUrl', document.getElementById('settingBackendUrl')?.value || '');
    localStorage.setItem('settingBackendToken', document.getElementById('settingBackendToken')?.value || '');
    localStorage.setItem('settingNetworkProxy', document.getElementById('settingNetworkProxy')?.value || '');
    localStorage.setItem('settingAutoUpdate', document.getElementById('settingAutoUpdate')?.checked ? 'true' : 'false');
    syncSettingsToBackend();
};

async function saveProviderKey(fieldId, buttonId, statusId, provider) {
    const field = document.getElementById(fieldId);
    const button = document.getElementById(buttonId);
    const status = document.getElementById(statusId);
    const key = field.value.trim();
    if (!key) {
        status.textContent = `Enter your ${provider} API key.`;
        field.focus();
        return;
    }
    button.disabled = true;
    field.disabled = true;
    try {
        await apiFetch('/api/settings', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({[fieldId]: key}),
        });
        field.value = '';
        status.textContent = `${provider} key saved. Check the model picker for catalog status.`;
        await loadModels(true);
    } catch {
        status.textContent = `Could not save the ${provider} key. Try again.`;
    } finally {
        button.disabled = false;
        field.disabled = false;
    }
}

window.saveNvidiaKey = () => saveProviderKey('settingKeyNvidia', 'saveNvidiaKeyButton', 'nvidiaKeyStatus', 'NVIDIA');
window.saveOpenCodeKey = () => saveProviderKey('settingKeyOpenCode', 'saveOpenCodeKeyButton', 'openCodeKeyStatus', 'OpenCode');

window.saveCredentials = function() {
    localStorage.setItem('settingKeyOpenai', document.getElementById('settingKeyOpenai')?.value || '');
    localStorage.setItem('settingKeyAnthropic', document.getElementById('settingKeyAnthropic')?.value || '');
    
    localStorage.setItem('settingBaseOpenai', document.getElementById('settingBaseOpenai')?.value || '');
    localStorage.setItem('settingBaseNvidia', document.getElementById('settingBaseNvidia')?.value || '');
    localStorage.setItem('settingBaseAnthropic', document.getElementById('settingBaseAnthropic')?.value || '');
    localStorage.setItem('settingBaseOllama', document.getElementById('settingBaseOllama')?.value || '');
    localStorage.setItem('settingBaseCustom', document.getElementById('settingBaseCustom')?.value || '');
    localStorage.setItem('settingKeyCustom', document.getElementById('settingKeyCustom')?.value || '');
    syncSettingsToBackend();
};

window.saveModelSettings = function() {
    localStorage.setItem('settingDefaultProvider', document.getElementById('settingDefaultProvider')?.value || 'nvidia');
    localStorage.setItem('settingContextWindow', document.getElementById('settingContextWindow')?.value || '0');
    localStorage.setItem('settingAuxVision', document.getElementById('settingAuxVision')?.value || '');
    localStorage.setItem('settingAuxWeb', document.getElementById('settingAuxWeb')?.value || '');
    localStorage.setItem('settingAuxSummarize', document.getElementById('settingAuxSummarize')?.value || '');
    localStorage.setItem('settingAuxSession', document.getElementById('settingAuxSession')?.value || '');
    syncSettingsToBackend();
};

window.saveToolsets = function() {
    const tools = ['web', 'browser', 'shell', 'code', 'file', 'vision', 'tts', 'science'];
    tools.forEach(t => {
        const chk = document.getElementById('toolSet_' + t);
        if (chk) {
            localStorage.setItem('toolSet_' + t, chk.checked ? 'true' : 'false');
        }
    });
};

window.saveMemorySettings = function() {
    localStorage.setItem('settingActiveProfile', document.getElementById('settingActiveProfile')?.value || 'default');
    localStorage.setItem('settingSoulMd', document.getElementById('settingSoulMd')?.value || '');
    localStorage.setItem('settingGlobalSystem', document.getElementById('settingGlobalSystem')?.value || '');
    alert('Agent Soul and customizations saved locally.');
};

window.toggleGatewayRow = function(gatewayName) {
    const chk = document.getElementById('gateway_' + gatewayName);
    const checked = chk ? chk.checked : false;
    localStorage.setItem('gateway_' + gatewayName, checked ? 'true' : 'false');
    
    const configCard = document.getElementById('gatewayConfig_' + gatewayName);
    if (configCard) {
        configCard.style.display = checked ? 'block' : 'none';
    }
};

window.saveGatewayCredentials = function(gatewayName) {
    if (gatewayName === 'telegram') {
        localStorage.setItem('tgBotToken', document.getElementById('tgBotToken')?.value || '');
        localStorage.setItem('tgAllowedChats', document.getElementById('tgAllowedChats')?.value || '');
    } else if (gatewayName === 'discord') {
        localStorage.setItem('discordWebhook', document.getElementById('discordWebhook')?.value || '');
        localStorage.setItem('discordBotToken', document.getElementById('discordBotToken')?.value || '');
    }
};

// Cron Jobs Management
async function renderCronJobs() {
    const list = document.getElementById('cronJobsList');
    if (!list) return;
    clearTimeout(renderCronJobs.timer);
    const generation = (renderCronJobs.generation || 0) + 1;
    renderCronJobs.generation = generation;
    let jobs, schedulerError;
    try {
        const data = await apiFetch('/api/schedules');
        jobs = data.schedules || [];
        schedulerError = data.scheduler_error || '';
    } catch (error) {
        list.textContent = error.message;
        return;
    }
    if (renderCronJobs.generation !== generation) return;
    function scheduleRefresh() {
        if(document.getElementById('settingsModal')?.style.display === 'flex' &&
                document.getElementById('settings-schedules')?.style.display !== 'none') {
            renderCronJobs.timer=setTimeout(renderCronJobs,2000);
        }
    }
    const projection=JSON.stringify([jobs,schedulerError]);
    if(list.dataset.projection===projection){scheduleRefresh();return;}
    list.dataset.projection=projection;
    list.replaceChildren();
    if(schedulerError) {const notice=document.createElement('p');notice.textContent=schedulerError;list.append(notice);}
    if (jobs.length === 0) {
        list.textContent = 'No schedules yet. Create one below.';
    }
    for (const job of jobs) {
        const row = document.createElement('div'); row.className = 'settings-card';
        const text = (tag, value) => {const n=document.createElement(tag);n.textContent=value;return n;};
        row.append(text('strong', `${job.name} — ${job.archived ? 'Archived' : job.enabled ? 'Enabled' : 'Disabled'} (${job.interval_seconds}s)`),
            text('p', job.prompt), text('p', 'Next due: ' + new Date(job.next_run*1000).toLocaleString() + ' · No overlapping occurrences'));
        if (job.migration_notice) row.append(text('p', job.migration_notice));
        if (job.migration_error) row.append(text('p', job.migration_error));
        if (job.dispatch_error) row.append(text('p', job.dispatch_error));
        function control(host,label,action) {
            const button=text('button',label);button.className='select-btn-action';button.type='button';
            button.addEventListener('click',async()=>{
                button.disabled=true;
                try {await action();await renderCronJobs();}
                catch(error){showToast(error.message);}
                finally{button.disabled=false;}
            });host.append(button);
        }
        const base='/api/schedules/'+encodeURIComponent(job.id);
        if (!job.archived) {
            control(row,job.enabled?'Disable schedule':'Enable schedule',()=>apiFetch(base+'/enabled',{
                method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:!job.enabled})}));
            control(row,'Archive schedule',()=>window.deleteCronJob(job.id));
        }
        for (const occurrence of job.occurrences || []) {
            const occurrenceRow=document.createElement('div');
            occurrenceRow.append(text('p', `${occurrence.state} · Occurrence ${occurrence.id} · Run ${occurrence.run_id}`));
            if(occurrence.blocker) occurrenceRow.append(text('p',occurrence.blocker));
            if(occurrence.summary) occurrenceRow.append(text('p',occurrence.summary));
            control(occurrenceRow,'Review run',async()=>{toggleSettings();await window.openScheduledRun(occurrence.run_id);});
            if(!['COMPLETED','FAILED','CANCELLED'].includes(occurrence.state)) {
                for(const action of (occurrence.state==='WAITING_FOR_APPROVAL'?['cancel']:occurrence.state==='PAUSED'?['resume','cancel']:['pause','cancel'])) {
                    control(occurrenceRow, action==='resume'?'Resume occurrence':action==='pause'?'Pause occurrence':'Cancel occurrence',
                        ()=>apiFetch(base+'/occurrences/'+encodeURIComponent(occurrence.id)+'/'+action,{method:'POST'}));
                }
            }
            row.append(occurrenceRow);
        }
        list.append(row);
    }
    scheduleRefresh();
}

window.addCronJob = async function() {
    const nameInput = document.getElementById('cronJobName');
    const scheduleSelect = document.getElementById('cronJobSchedule');
    const commandInput = document.getElementById('cronJobCommand');
    const gatewaySelect = document.getElementById('cronJobGateway');
    
    if (!nameInput || !commandInput) return;
    
    const name = nameInput.value.trim();
    const schedule = scheduleSelect.value;
    const command = commandInput.value.trim();
    const gateway = gatewaySelect.value;
    
    if (!name || !command) {
        alert('Please enter a name and task for the schedule.');
        return;
    }
    
    try {
        await apiFetch('/api/schedules', {method:'POST', headers:{'Content-Type':'application/json'},
            body:JSON.stringify({name, prompt:command, interval_seconds:{hourly:3600,daily:86400,weekly:604800}[schedule],
                target:'web', model_id:window.selectedModelId || 'ollama/llama3.2'})});
    } catch (error) {showToast(error.message); return;}
    
    nameInput.value = '';
    commandInput.value = '';
    
    renderCronJobs();
};

window.deleteCronJob = async function(id) {
    try {
        await apiFetch('/api/schedules/' + encodeURIComponent(id), {method:'DELETE'});
        await renderCronJobs();
    } catch (error) {showToast(error.message);}
};

// MCP Servers Management
async function renderMcpServers() {
    const list = document.getElementById('mcpServersList');
    if (!list) return;
    const generation = (renderMcpServers.generation || 0) + 1;
    renderMcpServers.generation = generation;
    try {
        const {servers} = await apiFetch('/api/mcp/servers');
        if (renderMcpServers.generation !== generation) return;
        list.replaceChildren();
        if (!servers.length) list.textContent = 'No MCP servers registered.';
        for (const server of servers) {
            const row = document.createElement('div');
            row.className = 'settings-card';
            const title = document.createElement('strong');
            title.textContent = server.name + ' — ' + server.status;
            const identity = document.createElement('p');
            identity.textContent = server.endpoint + ' | ID: ' + server.id;
            const tools = document.createElement('pre');
            tools.style.whiteSpace = 'pre-wrap';
            row.append(title, identity);
            function button(label, action) {
                const control = document.createElement('button');
                control.className = 'select-btn-action';
                control.textContent = label;
                control.addEventListener('click', async () => {
                    control.disabled = true;
                    try { await action(); }
                    catch (error) { showToast(error.message); }
                    finally { control.disabled = false; }
                });
                row.append(control);
            }
            const base = '/api/mcp/servers/' + encodeURIComponent(server.id);
            button(server.status === 'disconnected' ? 'Connect' : 'Disconnect', async () => {
                const action = server.status === 'disconnected' ? 'connect' : 'disconnect';
                await apiFetch(base + '/' + action, {method: 'POST'});
                await renderMcpServers();
            });
            if (server.status === 'connected') button('Show tools', async () => {
                const catalogue = await apiFetch(base + '/tools');
                tools.textContent = catalogue.tools.map(t => t.name + ': ' + t.description).join('\n') || 'No tools advertised.';
            });
            button('Remove', () => window.deleteMcpServer(server.id));
            row.append(tools);
            list.append(row);
        }
    } catch (error) {
        if (renderMcpServers.generation === generation) list.textContent = 'MCP unavailable: ' + error.message;
    }
}

window.addMcpServer = async function() {
    const nameInput = document.getElementById('mcpServerName');
    const endpointInput = document.getElementById('mcpServerEndpoint');
    if (!nameInput || !endpointInput) return;
    try {
        await apiFetch('/api/mcp/servers', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
            name:nameInput.value.trim(), endpoint:endpointInput.value.trim()})});
        nameInput.value = '';
        endpointInput.value = '';
        await renderMcpServers();
    } catch (error) {
        showToast(error.message);
    }
};

window.deleteMcpServer = async function(id) {
    await apiFetch('/api/mcp/servers/' + encodeURIComponent(id), {method:'DELETE'});
    await renderMcpServers();
};

window.switchProfile = function() {
    const profile = document.getElementById('settingActiveProfile')?.value || 'default';
    localStorage.setItem('settingActiveProfile', profile);
    showToast(`Selected browser label: ${profile}. Backend settings, credentials and data remain shared.`);
};

window.loadBrowserProfiles = function() {
    const select = document.getElementById('settingActiveProfile');
    if (!select) return;
    select.querySelectorAll('[data-browser-profile]').forEach(option => option.remove());
    let records = [];
    try {
        const saved = JSON.parse(localStorage.getItem('private-agent-browser-profiles') || '[]');
        if (Array.isArray(saved)) records = saved.slice(0,100);
    } catch (_) { showToast('Browser profile records could not be read.'); }
    const ids = new Set(Array.from(select.options, option => option.value));
    for (const record of records) {
        if (!record || !/^[a-z0-9-]{1,100}$/.test(record.id) || typeof record.label !== 'string' || ids.has(record.id)) continue;
        const option = document.createElement('option');
        option.value = record.id; option.textContent = record.label.slice(0,100);
        option.dataset.browserProfile = 'true'; select.appendChild(option); ids.add(record.id);
    }
    const active = localStorage.getItem('settingActiveProfile') || 'default';
    select.value = ids.has(active) ? active : 'default';
};

window.createNewProfile = function() {
    const name = prompt('Name for this browser label (backend data and settings stay shared):');
    if (!name || !name.trim()) return;
    const label = name.trim().slice(0,100);
    const id = label.toLowerCase().replace(/\s+/g, '-');
    if (!/^[a-z0-9-]{1,100}$/.test(id)) { showToast('Use letters, numbers, spaces or hyphens.'); return; }
    
    const select = document.getElementById('settingActiveProfile');
    if (select) {
        let records = [];
        try {
            records = JSON.parse(localStorage.getItem('private-agent-browser-profiles') || '[]');
            if (!Array.isArray(records)) throw new Error('Invalid browser profile records');
            if (records.length >= 100) throw new Error('Browser profile limit reached');
            if (['default','work','personal'].includes(id) || records.some(record => record.id === id)) {
                select.value = id; window.switchProfile(); return;
            }
            localStorage.setItem('private-agent-browser-profiles', JSON.stringify([...records,{id,label}]));
        } catch (error) { showToast('Profile was not created: ' + error.message); return; }
        const opt = document.createElement('option');
        opt.value = id;
        opt.textContent = label;
        opt.dataset.browserProfile = 'true';
        select.appendChild(opt);
        select.value = opt.value;
        window.switchProfile();
    }
};

window.backupConfig = function() {
    const keys = [
        'settingBackendMode', 'settingBackendUrl', 'settingBackendToken',
        'settingNetworkProxy', 'settingAutoUpdate',
        'settingKeyNvidia', 'settingKeyOpenai', 'settingKeyAnthropic',
        'settingDefaultProvider', 'settingContextWindow',
        'settingAuxVision', 'settingAuxWeb', 'settingAuxSummarize', 'settingAuxSession',
        'toolSet_web', 'toolSet_browser', 'toolSet_shell', 'toolSet_code',
        'toolSet_file', 'toolSet_vision', 'toolSet_tts', 'toolSet_science',
        'cronJobs', 'settingActiveProfile', 'settingSoulMd', 'settingGlobalSystem',
        'gateway_telegram', 'gateway_discord', 'gateway_slack', 'gateway_whatsapp', 'gateway_email', 'gateway_hass',
        'tgBotToken', 'tgAllowedChats', 'discordWebhook', 'discordBotToken',
        'mcpServers'
    ];
    
    const config = {};
    keys.forEach(k => {
        if (!window.isCredentialField(k)) config[k] = localStorage.getItem(k);
    });
    
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'private-agent-config.json';
    a.click();
    URL.revokeObjectURL(url);
};

window.triggerConfigRestore = function() {
    const input = document.getElementById('configRestoreInput');
    if (input) input.click();
};

window.restoreConfig = function(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const config = JSON.parse(e.target.result);
            Object.keys(config).forEach(k => {
                if (config[k] !== null && config[k] !== undefined) {
                    localStorage.setItem(k, config[k]);
                }
            });
            loadAllSettings();
            alert('Settings config restored successfully!');
        } catch (err) {
            alert('Error restoring config: ' + err.message);
        }
    };
    reader.readAsText(file);
    event.target.value = '';
};

// Initialize settings loading on startup
document.addEventListener('DOMContentLoaded', () => {
    loadAllSettings(true);
});



// ==========================================
// UI REDESIGN: COLLAPSIBLE SIDEBARS
// ==========================================

window.toggleSidebar = function(event) {
    if (event) event.stopPropagation();
    const sidebar = document.querySelector('.sidebar');
    if (sidebar) {
        sidebar.classList.toggle('collapsed');
        const isCollapsed = sidebar.classList.contains('collapsed');
        if (!matchMedia('(max-width:600px)').matches) {
            localStorage.setItem('sidebarCollapsed', isCollapsed);
        }
    }
};

window.toggleDetailsPanel = function(event) {
    if (event) event.stopPropagation();
    const panel = document.getElementById('detailsPanel');
    if (panel) {
        panel.classList.toggle('collapsed');
        const isCollapsed = panel.classList.contains('collapsed');
        localStorage.setItem('detailsPanelCollapsed', isCollapsed);
        
        // Sync all toggle buttons
        const btns = document.querySelectorAll('.details-panel-toggle-btn');
        btns.forEach(btn => {
            if (isCollapsed) {
                btn.classList.remove('active');
            } else {
                btn.classList.add('active');
            }
        });
    }
};

// Restore collapsible sidebars state and sync workspace info on load
document.addEventListener('DOMContentLoaded', () => {
    const isSidebarCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    const sidebar = document.querySelector('.sidebar');
    if (sidebar && isSidebarCollapsed) {
        sidebar.classList.add('collapsed');
    }
    
    const isDetailsCollapsed = localStorage.getItem('detailsPanelCollapsed') === 'true';
    const panel = document.getElementById('detailsPanel');
    if (panel) {
        if (isDetailsCollapsed) {
            panel.classList.add('collapsed');
            const btns = document.querySelectorAll('.details-panel-toggle-btn');
            btns.forEach(btn => btn.classList.remove('active'));
        } else {
            panel.classList.remove('collapsed');
            const btns = document.querySelectorAll('.details-panel-toggle-btn');
            btns.forEach(btn => btn.classList.add('active'));
        }
    }
    
    // Initialize details workspace path from the default folderTag text
    const folderTag = document.getElementById('folderTag');
    const detailsWorkspacePath = document.getElementById('detailsWorkspacePath');
    if (folderTag && detailsWorkspacePath) {
        const folderSpan = folderTag.querySelector('span');
        if (folderSpan) {
            detailsWorkspacePath.innerText = folderSpan.textContent;
        }
    }
    
    // Make sure details panel model details are synced
    setTimeout(() => {
        syncModelHeaderIndicator();
    }, 500);
    
    // Restore activeDetailsTab state and load data
    const activeTab = localStorage.getItem('activeDetailsTab') || 'overview';
    if (typeof window.switchDetailsTab === 'function') {
        window.switchDetailsTab(activeTab);
    }
});

// --- Antigravity-Style Right Details Panel Tab Controller & API Sync ---
window.switchDetailsTab = function(tabName, event) {
    if (event) event.stopPropagation();
    
    // Deactivate all tab buttons and hide all content panes
    const tabBtns = document.querySelectorAll('.details-tab-btn');
    tabBtns.forEach(btn => btn.classList.remove('active'));
    
    const contents = document.querySelectorAll('.details-tab-content');
    contents.forEach(content => {
        content.classList.remove('active');
        content.style.display = 'none';
    });
    
    // Activate clicked tab button and show its content pane
    const activeBtn = document.getElementById(`detailsTabBtn-${tabName}`);
    if (activeBtn) activeBtn.classList.add('active');
    
    const activeContent = document.getElementById(`detailsTabContent-${tabName}`);
    if (activeContent) {
        activeContent.classList.add('active');
        activeContent.style.display = 'flex';
    }
    
    // Save state
    localStorage.setItem('activeDetailsTab', tabName);
    
    // Load data for selected tab
    if (tabName === 'tasks') {
        window.loadDetailsTasks();
    } else if (tabName === 'memory') {
        window.loadDetailsMemory();
        window.PrivateAgentHermes?.loadInspectorExtras?.();
    } else if (tabName === 'files') {
        window.PrivateAgentHermes?.loadWorkspaceFiles?.('.');
    } else if (tabName === 'mausbot') {
        window.PrivateAgentMaus?.loadBotInspector?.();
    }
};

window.loadDetailsTasks = async function() {
    try {
        const data = await apiFetch('/api/tasks');
        const list = document.getElementById('detailsTasksList');
        if (!list) return;
        list.innerHTML = '';
        
        const tasks = data.tasks || [];
        if (tasks.length === 0) {
            list.innerHTML = `<div style="text-align: center; color: var(--pa-text-secondary); font-size: 0.8rem; padding: 20px 0;">No active tasks.</div>`;
            return;
        }
        
        tasks.forEach(task => {
            const item = document.createElement('div');
            item.classList.add('details-task-item');
            if (task.completed) item.classList.add('completed');
            
            item.innerHTML = `
                <div class="details-task-left">
                    <input type="checkbox" ${task.completed ? 'checked' : ''} onchange="window.toggleDetailsTask(${jsString(task.id)}, ${jsString(task.text)}, this.checked, ${jsString(task.priority)})">
                    <span class="details-task-text" title="${escapeHtml(task.text)}">${escapeHtml(task.text)}</span>
                </div>
                <button class="details-task-delete-btn" onclick="window.deleteDetailsTask(${jsString(task.id)})" title="Delete task">
                    <i class="fa-regular fa-trash-can"></i>
                </button>
            `;
            list.appendChild(item);
        });
    } catch (e) {
        console.error("Failed to load details tasks:", e);
    }
};

window.addDetailsTask = async function() {
    const input = document.getElementById('detailsTaskInput');
    if (!input) return;
    const text = input.value.trim();
    if (!text) return;
    
    try {
        await apiFetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, completed: false, priority: 'medium' })
        });
        
        input.value = '';
        window.loadDetailsTasks();
        // Also sync main view if open
        if (typeof loadTasks === 'function') {
            loadTasks();
        }
    } catch (e) {
        console.error("Failed to add details task:", e);
    }
};

window.toggleDetailsTask = async function(id, text, checked, priority) {
    try {
        await apiFetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id, text, completed: checked, priority })
        });
        window.loadDetailsTasks();
        // Also sync main view if open
        if (typeof loadTasks === 'function') {
            loadTasks();
        }
    } catch (e) {
        console.error("Failed to toggle details task:", e);
    }
};

window.deleteDetailsTask = async function(id) {
    try {
        await apiFetch(`/api/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' });
        window.loadDetailsTasks();
        // Also sync main view if open
        if (typeof loadTasks === 'function') {
            loadTasks();
        }
    } catch (e) {
        console.error("Failed to delete details task:", e);
    }
};

window.loadDetailsMemory = async function() {
    try {
        // Load Memory Stats
        const stats = await apiFetch('/api/memories/stats');
        const totalCountEl = document.getElementById('detailsMemoryCount');
        const sizeEl = document.getElementById('detailsMemorySize');
        const pathEl = document.getElementById('detailsMemoryDbPath');
        
        if (totalCountEl) totalCountEl.innerText = stats.total_count !== undefined ? stats.total_count : 0;
        if (sizeEl) sizeEl.innerText = stats.total_size_kb !== undefined ? `${stats.total_size_kb} KB` : '0 KB';
        if (pathEl && stats.db_path) {
            // Display only filename or short relative path for aesthetics
            const shortPath = stats.db_path.split(/[/\\]/).slice(-2).join('/');
            pathEl.innerText = shortPath || stats.db_path;
            pathEl.title = stats.db_path;
        }
        
        // Load Recent Memories
        const memoriesData = await apiFetch('/api/memories');
        const list = document.getElementById('detailsMemoriesList');
        if (!list) return;
        list.innerHTML = '';
        
        let memories = memoriesData.memories || [];
        // Sort by newest
        memories = [...memories].reverse().slice(0, 5);
        
        if (memories.length === 0) {
            list.innerHTML = `<div style="text-align: center; color: var(--pa-text-secondary); font-size: 0.8rem; padding: 20px 0;">No memories stored.</div>`;
            return;
        }
        
        memories.forEach(mem => {
            const item = document.createElement('div');
            item.classList.add('details-memory-item');
            
            const textPreview = mem.text || '';
            const source = mem.source || 'manual';
            
            item.innerHTML = `
                <div class="details-memory-text" title="${escapeHtml(textPreview)}">${escapeHtml(textPreview)}</div>
                <div class="details-memory-meta">
                    <span class="details-memory-source">${escapeHtml(source)}</span>
                    <span>${escapeHtml(mem.created_at ? mem.created_at.substring(0, 10) : '')}</span>
                </div>
            `;
            list.appendChild(item);
        });
    } catch (e) {
        console.error("Failed to load details memory stats/list:", e);
    }
};


// =====================================================================
// MEDIA STUDIO & SUBAGENT CLIENT HANDLERS
// =====================================================================
window.currentMediaMode = 'image';
window.currentAspectRatio = '16:9';

window.setMediaStudioMode = function(mode) {
    window.currentMediaMode = mode;
    const imgBtn = document.getElementById('modeImageBtn');
    const vidBtn = document.getElementById('modeVideoBtn');
    const arGroup = document.getElementById('aspectRatioGroup');
    const negGroup = document.getElementById('negativePromptGroup');
    const modelSelect = document.getElementById('mediaModelSelect');

    if (mode === 'image') {
        imgBtn?.classList.add('active');
        vidBtn?.classList.remove('active');
        if (arGroup) arGroup.style.display = 'block';
        if (negGroup) negGroup.style.display = 'block';
        if (modelSelect) modelSelect.value = 'black-forest-labs/flux.1-dev';
    } else {
        vidBtn?.classList.add('active');
        imgBtn?.classList.remove('active');
        if (arGroup) arGroup.style.display = 'none';
        if (negGroup) negGroup.style.display = 'none';
        if (modelSelect) modelSelect.value = 'nvidia/cosmos-1.0-diffusion-7b';
    }
};

window.setAspectRatio = function(ratio) {
    window.currentAspectRatio = ratio;
    document.querySelectorAll('.aspect-chip').forEach(c => {
        if (c.dataset.ratio === ratio) c.classList.add('active');
        else c.classList.remove('active');
    });
};

window.triggerMediaGeneration = async function() {
    const prompt = document.getElementById('mediaPromptInput')?.value.trim();
    if (!prompt) {
        showToast('Please enter a generation prompt.');
        return;
    }
    const model = document.getElementById('mediaModelSelect')?.value;
    const negPrompt = document.getElementById('mediaNegativePromptInput')?.value.trim();
    const btn = document.getElementById('mediaGenerateBtn');
    const placeholder = document.getElementById('mediaPlaceholder');
    const loading = document.getElementById('mediaLoadingIndicator');
    const resultContainer = document.getElementById('mediaResultContainer');

    if (placeholder) placeholder.style.display = 'none';
    if (resultContainer) resultContainer.style.display = 'none';
    if (loading) loading.style.display = 'block';
    if (btn) btn.disabled = true;

    try {
        if (window.currentMediaMode === 'image') {
            const res = await fetch('/api/media/generate-image', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    prompt: prompt,
                    negative_prompt: negPrompt,
                    model: model,
                    aspect_ratio: window.currentAspectRatio
                })
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || 'Image generation failed');

            if (resultContainer) {
                resultContainer.innerHTML = `
                    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%;">
                        <img src="${data.relative_url}" style="max-width:100%; max-height:480px; border-radius:8px; box-shadow:0 4px 20px rgba(0,0,0,0.5);" alt="${data.prompt}">
                        <div style="margin-top:12px; display:flex; gap:10px;">
                            <a href="${data.relative_url}" download="${data.filename}" class="btn-primary" style="padding:6px 14px; font-size:12px; text-decoration:none;"><i class="fa-solid fa-download"></i> Download PNG</a>
                            <button class="btn-secondary" style="padding:6px 14px; font-size:12px;" onclick="copyToClipboard('${data.desktop_path}')"><i class="fa-solid fa-copy"></i> Copy Path</button>
                        </div>
                    </div>
                `;
                resultContainer.style.display = 'block';
            }
            showToast('Image generated and saved to Desktop!');
        } else {
            const res = await fetch('/api/media/generate-video', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    prompt: prompt,
                    model: model
                })
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || 'Video generation failed');

            if (resultContainer) {
                resultContainer.innerHTML = `
                    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%;">
                        <video controls autoplay loop src="${data.relative_url}" style="max-width:100%; max-height:480px; border-radius:8px; box-shadow:0 4px 20px rgba(0,0,0,0.5);"></video>
                        <div style="margin-top:12px; display:flex; gap:10px;">
                            <a href="${data.relative_url}" download="${data.filename}" class="btn-primary" style="padding:6px 14px; font-size:12px; text-decoration:none;"><i class="fa-solid fa-download"></i> Download MP4</a>
                        </div>
                    </div>
                `;
                resultContainer.style.display = 'block';
            }
            showToast('Cosmos Video simulation generated and saved to Desktop!');
        }
        loadMediaGallery();
    } catch (err) {
        showToast('Generation error: ' + err.message);
        if (placeholder) placeholder.style.display = 'flex';
    } finally {
        if (loading) loading.style.display = 'none';
        if (btn) btn.disabled = false;
    }
};

window.loadMediaGallery = async function() {
    try {
        const res = await fetch('/api/media/gallery');
        const data = await res.json();
        const grid = document.getElementById('mediaGalleryGrid');
        if (!grid) return;
        if (!data.gallery || data.gallery.length === 0) {
            grid.innerHTML = '<div style="font-size:12px; opacity:0.5; grid-column:1/-1;">No saved generations yet.</div>';
            return;
        }
        grid.innerHTML = data.gallery.map(item => `
            <div class="media-gallery-item" title="${item.prompt}" onclick="previewMediaItem('${item.relative_url}', '${item.type}')">
                ${item.type === 'video' ? `<video src="${item.relative_url}" muted></video>` : `<img src="${item.relative_url}" alt="${item.prompt}">`}
            </div>
        `).join('');
    } catch (e) {}
};

window.previewMediaItem = function(url, type) {
    const resultContainer = document.getElementById('mediaResultContainer');
    const placeholder = document.getElementById('mediaPlaceholder');
    if (!resultContainer) return;
    if (placeholder) placeholder.style.display = 'none';
    if (type === 'video') {
        resultContainer.innerHTML = `<video controls autoplay loop src="${url}" style="max-width:100%; max-height:480px; border-radius:8px;"></video>`;
    } else {
        resultContainer.innerHTML = `<img src="${url}" style="max-width:100%; max-height:480px; border-radius:8px;">`;
    }
    resultContainer.style.display = 'block';
};

window.toggleSubagentDrawer = function(e) {
    if (e) e.stopPropagation();
    const drawer = document.getElementById('subagentDrawer');
    if (!drawer) return;
    drawer.style.display = drawer.style.display === 'none' ? 'flex' : 'none';
    if (drawer.style.display === 'flex') {
        loadSubagentsList();
    }
};

window.showSpawnSubagentModal = async function() {
    const role = prompt('Subagent role:');
    if (!role || !role.trim()) return;
    const task = prompt('Task for this single-model worker:');
    if (!task || !task.trim()) return;
    const model = window.selectedModelId || 'ollama/llama3.2';
    if (!confirm(`Send this subagent task to ${model}? It uses the current routing policy and is not restart-resumable.`)) return;
    try {
        await apiFetch('/api/subagents/spawn', {method:'POST', headers:{'Content-Type':'application/json'},
            body:JSON.stringify({role:role.trim(),prompt:task.trim(),model_id:model})});
        await loadSubagentsList();
    } catch (error) {
        showToast('Subagent could not be spawned: ' + error.message);
    }
};

// =====================================================================
// DURABLE SUBAGENT DELEGATION (M2) — report-only children of a paused run
// =====================================================================
const SUBAGENT_TERMINAL_STATES = ['COMPLETED', 'FAILED', 'CANCELLED'];
const SUBAGENT_ACTIVE_STATES = ['QUEUED', 'PLANNING', 'RUNNING', 'WAITING_FOR_APPROVAL',
    'WAITING_FOR_EXTERNAL_RESOURCE', 'VERIFYING', 'RECOVERING'];
const SUBAGENT_STATE_STYLES = {
    RUNNING: { background: 'rgba(59,130,246,0.2)', color: '#3b82f6' },
    PLANNING: { background: 'rgba(59,130,246,0.2)', color: '#3b82f6' },
    QUEUED: { background: 'rgba(148,163,184,0.2)', color: '#94a3b8' },
    PAUSED: { background: 'rgba(245,158,11,0.2)', color: '#f59e0b' },
    WAITING_FOR_APPROVAL: { background: 'rgba(245,158,11,0.2)', color: '#f59e0b' },
    WAITING_FOR_EXTERNAL_RESOURCE: { background: 'rgba(245,158,11,0.2)', color: '#f59e0b' },
    VERIFYING: { background: 'rgba(245,158,11,0.2)', color: '#f59e0b' },
    RECOVERING: { background: 'rgba(245,158,11,0.2)', color: '#f59e0b' },
    BLOCKED: { background: 'rgba(239,68,68,0.2)', color: '#ef4444' },
    FAILED: { background: 'rgba(239,68,68,0.2)', color: '#ef4444' },
    COMPLETED: { background: 'rgba(16,185,129,0.2)', color: '#10b981' },
    CANCELLED: { background: 'rgba(148,163,184,0.2)', color: '#94a3b8' }
};

window.subagentDelegation = { parents: [], pendingKey: '', pendingSignature: '', status: '' };

window.subagentIsTerminal = function(state) {
    return SUBAGENT_TERMINAL_STATES.indexOf(String(state || '').toUpperCase()) !== -1;
};

window.subagentParentEligible = function(run, pendingParentId) {
    if (!run || typeof run !== 'object') return false;
    if (String(run.state || '').toUpperCase() !== 'PAUSED') return false;
    if (run.parent_id || run.worker || run.mode === 'plan') return false;
    // Reject parents with an uncertain in-flight action (cannot safely delegate).
    if (run.in_flight && typeof run.in_flight === 'object') return false;
    const unused = (Number(run.max_seconds) || 0) - (Number(run.elapsed_seconds) || 0);
    if (unused < 1) return false;
    // Remaining calls on parent = max_model_calls minus used calls.
    // RunStore.create_child already reduces max_model_calls upon reservation,
    // so subtracting delegated_model_calls_reserved here would deduct reservations twice.
    const used = Number(run.model_calls) || 0;
    const remaining = (Number(run.max_model_calls) || 0) - used;
    // If this parent is currently targeted by a pending request (lost-response retry),
    // retain it so the identical retry can be submitted without key rotation.
    if (pendingParentId && typeof pendingParentId === 'string' && run.id === pendingParentId) {
        return remaining >= 0;
    }
    // For new child reservations, require at least 2 remaining calls
    // (reserving ≥1 call for the child while leaving ≥1 call for the parent).
    return remaining >= 2;
};

window.subagentNewKey = function() {
    const random = Math.random().toString(36).slice(2, 10);
    return 'ui-' + Date.now().toString(36) + '-' + random;
};

window.loadSubagentParents = async function() {
    const state = window.subagentDelegation;
    const select = document.getElementById('subagentParentSelect');
    const info = document.getElementById('subagentParentInfo');
    const button = document.getElementById('subagentDelegateBtn');
    try {
        const data = await apiFetch('/api/runs');
        const runs = (data && Array.isArray(data.runs)) ? data.runs : [];
        state.parents = runs.filter(run => window.subagentParentEligible(run, state.pendingParentId));
    } catch (error) {
        state.parents = [];
        if (select) {
            select.innerHTML = '<option value="">Parent runs could not be loaded</option>';
            select.disabled = true;
            select.value = '';
        }
        if (info) info.innerText = 'Could not read runs: ' + error.message;
        if (button) button.disabled = true;
        return;
    }
    if (!select) return;
    if (state.parents.length === 0) {
        select.innerHTML = '<option value="">No eligible paused parent run</option>';
        select.disabled = true;
        select.value = '';
        if (info) info.innerText = 'Pause an execution task in Agent Workspace. Delegated tasks inherit its model, routing, and remaining budget.';
        if (button) button.disabled = true;
        return;
    }
    const previous = select.value;
    select.disabled = false;
    select.innerHTML = state.parents.map(run => {
        const label = String(run.goal || 'untitled run').slice(0, 60);
        return '<option value="' + escapeHtml(run.id) + '">' + escapeHtml(label) + '</option>';
    }).join('');
    if (state.parents.some(run => run.id === previous)) select.value = previous;
    if (!select.value && state.parents.length) select.value = state.parents[0].id;
    if (button) button.disabled = false;
    window.subagentParentChanged();
};

window.subagentParentChanged = function() {
    const state = window.subagentDelegation;
    const select = document.getElementById('subagentParentSelect');
    const info = document.getElementById('subagentParentInfo');
    const parent = select ? state.parents.find(run => run.id === select.value) : null;
    // Only invalidate the pending key when the selected parent actually changes.
    // A drawer refresh that keeps the same parent must preserve the key so that
    // a retry after a lost network response reuses it and cannot create a second child.
    const newParentId = parent ? parent.id : '';
    if (newParentId !== (state.pendingParentId || '')) {
        state.pendingKey = '';
        state.pendingSignature = '';
    }
    state.pendingParentId = newParentId;
    if (!info) return;
    if (!parent) { info.innerText = ''; return; }
    const unusedSeconds = Math.max(0, Math.floor((Number(parent.max_seconds) || 0) - (Number(parent.elapsed_seconds) || 0)));
    const used = Number(parent.model_calls) || 0;
    const reserved = Number(parent.delegated_model_calls_reserved) || 0;
    const remaining = (Number(parent.max_model_calls) || 0) - used;
    info.innerText = 'Inherits ' + String(parent.model || 'unknown model') + ' · ' + String(parent.routing_policy || 'local_only')
        + ' · ' + String(remaining) + ' model calls available ('
        + String(reserved) + ' already reserved) · '
        + String(unusedSeconds) + 's remaining';
};

window.focusDelegationForm = function() {
    const role = document.getElementById('subagentRoleInput');
    if (role && !role.disabled) role.focus();
};

window.subagentReadBudgets = function() {
    const callsInput = document.getElementById('subagentCallsInput');
    const secondsInput = document.getElementById('subagentSecondsInput');
    let calls = parseInt(callsInput ? callsInput.value : '2', 10);
    let seconds = parseInt(secondsInput ? secondsInput.value : '60', 10);
    if (!Number.isFinite(calls)) calls = 2;
    if (!Number.isFinite(seconds)) seconds = 60;
    calls = Math.min(100, Math.max(1, calls));
    seconds = Math.min(3600, Math.max(1, seconds));
    return { max_model_calls: calls, max_seconds: seconds };
};

window.subagentBodyFor = function(endpoint, parentId, key, role, goal) {
    const budgets = window.subagentReadBudgets();
    if (endpoint === 'spawn') {
        return { parent_id: parentId, key: key, role: role, prompt: goal,
                 max_model_calls: budgets.max_model_calls, max_seconds: budgets.max_seconds };
    }
    return { key: key, role: role, goal: goal,
             max_model_calls: budgets.max_model_calls, max_seconds: budgets.max_seconds };
};

window.submitSubagentChild = async function(options) {
    const endpoint = (options && options.endpoint) === 'spawn' ? 'spawn' : 'runs';
    const state = window.subagentDelegation;
    const select = document.getElementById('subagentParentSelect');
    const roleInput = document.getElementById('subagentRoleInput');
    const goalInput = document.getElementById('subagentGoalInput');
    const statusEl = document.getElementById('subagentDelegateStatus');
    const button = document.getElementById('subagentDelegateBtn');
    const parentId = select ? select.value : '';
    const role = roleInput ? roleInput.value.trim() : '';
    const goal = goalInput ? goalInput.value.trim() : '';
    const report = message => { if (statusEl) statusEl.innerText = message; state.status = message; };
    if (!parentId) { report('Select an eligible paused parent run first.'); return null; }
    if (!role) { report('Enter a role for the child worker.'); return null; }
    if (!goal) { report('Enter the task for the child worker.'); return null; }
    const budgets = window.subagentReadBudgets();
    const signature = JSON.stringify([endpoint, parentId, role, goal, budgets.max_model_calls, budgets.max_seconds]);
    if (signature !== state.pendingSignature || !state.pendingKey) {
        state.pendingKey = window.subagentNewKey();
        state.pendingSignature = signature;
        state.pendingParentId = parentId;
    }
    const key = state.pendingKey;
    const url = endpoint === 'spawn'
        ? '/api/subagents/spawn'
        : '/api/runs/' + encodeURIComponent(parentId) + '/children';
    if (button) button.disabled = true;
    report('Delegating…');
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(window.subagentBodyFor(endpoint, parentId, key, role, goal))
        });
        let data = {};
        try { data = await response.json(); } catch (error) { data = {}; }
        const child = (data && data.child) || null;
        const childId = (child && child.id) || (data && data.child_id) || '';
        if (!response.ok) {
            throw new Error((data && (data.detail || data.error)) || ('Request rejected (HTTP ' + response.status + ')'));
        }
        if (response.status === 200 || data.created === false) {
            report('Reused existing child ' + childId + ' — this request key was already delegated.');
        } else {
            report('Created child ' + childId + '. It is queued for the existing run controls; creation alone starts no inference.');
        }
        state.pendingKey = '';
        state.pendingSignature = '';
        if (roleInput) roleInput.value = '';
        if (goalInput) goalInput.value = '';
        await Promise.all([window.loadSubagentParents(), window.loadSubagentsList()]);
        return data;
    } catch (error) {
        report('Delegation failed: ' + error.message + ' Retrying reuses the same request key.');
        return null;
    } finally {
        if (button) button.disabled = false;
    }
};

window.showSpawnSubagentModal = async function() {
    return window.submitSubagentChild({ endpoint: 'spawn' });
};

window.cancelSubagentChild = async function(workerId) {
    if (!workerId) return false;
    const state = window.subagentDelegation;
    try {
        const response = await fetch('/api/subagents/' + encodeURIComponent(workerId), { method: 'DELETE' });
        let data = {};
        try { data = await response.json(); } catch (error) { data = {}; }
        if (!response.ok) {
            const detail = (data && (data.detail || data.error)) || ('HTTP ' + response.status);
            state.status = 'Cancel refused: ' + detail;
            showToast('Cancel refused: ' + detail);
            return false;
        }
        state.status = 'Cancel requested for ' + workerId + '.';
        await window.loadSubagentsList();
        return true;
    } catch (error) {
        state.status = 'Cancel failed: ' + error.message;
        showToast('Cancel failed: ' + error.message);
        return false;
    }
};

function subagentStateBadge(state) {
    const raw = String(state || '').toUpperCase();
    const label = SUBAGENT_STATE_STYLES[raw] ? raw : 'UNKNOWN';
    const style = SUBAGENT_STATE_STYLES[label] || SUBAGENT_STATE_STYLES.QUEUED;
    return '<span class="badge" style="font-size:10px; background:' + style.background + '; color:' + style.color + ';">'
        + escapeHtml(label) + '</span>';
}

function subagentDurableCard(worker) {
    const entry = (worker && typeof worker === 'object') ? worker : {};
    const state = String(entry.status || '').toUpperCase();
    const role = typeof entry.role === 'string' && entry.role.trim() ? entry.role.trim() : 'Unnamed worker';
    const promptText = typeof entry.prompt === 'string' ? entry.prompt : '';
    const prompt = promptText.length > 90 ? promptText.slice(0, 90).trimEnd() + '...' : (promptText.trim() || 'No task recorded.');
    const logs = Array.isArray(entry.logs) ? entry.logs : [];
    const lastLog = logs.length ? logs[logs.length - 1] : null;
    const log = typeof lastLog === 'string' && lastLog.trim() ? lastLog.trim() : 'No log entries yet.';
    const result = typeof entry.result === 'string' && entry.result.trim() ? entry.result.trim() : '';
    const workerId = String(entry.id || '');
    const cancel = window.subagentIsTerminal(state) ? ''
        : '<button class="icon-btn subagent-cancel" title="Cancel this durable worker" aria-label="Cancel this durable worker" onclick="cancelSubagentChild(\'' + escapeHtml(workerId) + '\')"><i class="fa-solid fa-stop" aria-hidden="true"></i></button>';
    return `
        <div class="subagent-card" data-durable-worker="1" data-state="${escapeHtml(state)}">
            <div class="subagent-card-head">
                <span class="subagent-role">${escapeHtml(role)}</span>
                <span class="subagent-card-meta">${subagentStateBadge(state)}${cancel}</span>
            </div>
            <p class="subagent-prompt">${escapeHtml(prompt)}</p>
            <p class="subagent-meta">Durable · run ${escapeHtml(String(entry.run_id || workerId).slice(0, 8))}</p>
            <p class="subagent-meta">Log: ${escapeHtml(log)}</p>
            ${result ? `<p class="subagent-result">Result: ${escapeHtml(result)}</p>` : ''}
        </div>
    `;
}

function subagentLegacyCard(raw) {
    const record = (raw && typeof raw === 'object') ? raw : {};
    const historyOnly = record.history_only === true;
    const reported = typeof record.status === 'string' ? record.status.trim().toLowerCase() : '';
    let status = ['running', 'completed', 'failed', 'paused', 'killed'].indexOf(reported) !== -1 ? reported : 'unknown';
    if (historyOnly && status === 'running') status = 'paused';
    const logs = Array.isArray(record.logs) ? record.logs : [];
    const lastLog = logs.length ? logs[logs.length - 1] : null;
    const role = typeof record.role === 'string' && record.role.trim() ? record.role.trim() : 'Unnamed worker';
    const promptText = typeof record.prompt === 'string' ? record.prompt : '';
    const prompt = promptText.length > 80 ? promptText.slice(0, 80).trimEnd() + '...' : (promptText.trim() || 'No prompt recorded.');
    const log = typeof lastLog === 'string' && lastLog.trim() ? lastLog.trim() : (historyOnly ? 'No saved log entries.' : 'Initialized');
    const note = historyOnly ? 'Historical - not executing' : '';
    const badgeStyle = SUBAGENT_STATE_STYLES[status.toUpperCase()] || SUBAGENT_STATE_STYLES.QUEUED;
    return `
        <div class="subagent-card" data-history-only="${historyOnly ? '1' : '0'}">
            <div class="subagent-card-head">
                <span class="subagent-role">${escapeHtml(role)}</span>
                <span class="badge subagent-badge" style="background:${badgeStyle.background}; color:${badgeStyle.color};">${escapeHtml(status)}</span>
            </div>
            ${note ? `<p class="subagent-meta">${escapeHtml(note)}</p>` : ''}
            <p class="subagent-prompt">${escapeHtml(prompt)}</p>
            <p class="subagent-meta">Legacy log: ${escapeHtml(log)}</p>
        </div>
    `;
}

window.loadSubagentsList = async function() {
    const countSpan = document.getElementById('activeSubagentsCount');
    const container = document.getElementById('subagentsListContainer');
    let workers = [];
    let listError = null;
    try {
        const fetcher = (typeof apiFetch === 'function') ? apiFetch : async (url, opts) => {
            const r = await fetch(url, opts);
            let d = {};
            try { d = await r.json(); } catch(e) { d = {}; }
            if (!r.ok) throw new Error((d && (d.detail || d.error)) || ('HTTP ' + r.status));
            return d;
        };
        const data = await fetcher('/api/subagents/list');
        if (!data || !Array.isArray(data.subagents)) throw new Error('Malformed subagent list response.');
        workers = data.subagents;
    } catch (error) {
        listError = error.message;
    }
    const durable = workers.filter(entry => entry && typeof entry === 'object' && entry.durable === true);
    const legacy = workers.filter(entry => !(entry && typeof entry === 'object' && entry.durable === true));
    const activeDurable = durable.filter(entry => entry && SUBAGENT_ACTIVE_STATES.indexOf(String(entry.status || '').toUpperCase()) !== -1);
    const activeLegacy = legacy.filter(entry => entry && !entry.history_only && String(entry.status || '').toLowerCase() === 'running');
    const activeCount = activeDurable.length + activeLegacy.length;
    if (countSpan) countSpan.innerText = listError ? '—' : String(activeCount);
    if (!container) return;
    const sections = [];
    if (listError) {
        sections.push('<div class="drawer-empty">Workers unavailable: ' + escapeHtml(listError) + '</div>');
    } else if (durable.length === 0) {
        sections.push('<div class="drawer-empty">No durable child workers yet.</div>');
    } else {
        sections.push('<div class="drawer-subhead">Durable children (' + durable.length + ')</div>');
        sections.push(durable.map(subagentDurableCard).join(''));
    }
    sections.push('<div class="drawer-subhead">Legacy history — not durable</div>');
    if (legacy.length === 0) {
        sections.push('<div class="drawer-empty">No legacy worker history.</div>');
    } else {
        sections.push(legacy.map(subagentLegacyCard).join(''));
    }
    container.innerHTML = sections.join('');
    if (!listError && typeof window.loadSubagentParents === 'function') await window.loadSubagentParents();
};


// =====================================================================
// GEMINI-STYLE CREATIVE MEDIA CONTROLS & ROUTING
// =====================================================================
window.activeComposerMediaMode = null; // 'image' | 'video' | null
window.composerAspectRatio = '16:9';

const creativeDropdown = document.getElementById('creativeDropdown');
const creativeTrigger = document.getElementById('creativeToolsBtn');

function positionCreativeDropdown() {
    if (creativeDropdown.style.display === 'none') return;
    const anchor = creativeTrigger.getBoundingClientRect();
    const gap = 8;
    const above = anchor.top >= innerHeight - anchor.bottom;
    const available = above ? anchor.top : innerHeight - anchor.bottom;
    creativeDropdown.style.maxHeight = Math.min(370, available - gap * 2) + 'px';
    creativeDropdown.style.left = Math.max(gap, Math.min(anchor.left, innerWidth - gap - creativeDropdown.offsetWidth)) + 'px';
    creativeDropdown.style.top = above ? 'auto' : anchor.bottom + gap + 'px';
    creativeDropdown.style.bottom = above ? innerHeight - anchor.top + gap + 'px' : 'auto';
}

function setCreativeDropdownOpen(open) {
    if (open) document.body.append(creativeDropdown);
    creativeDropdown.style.display = open ? 'block' : 'none';
    creativeTrigger.setAttribute('aria-expanded', String(open));
    if (open) {
        positionCreativeDropdown();
        creativeDropdown.querySelector('button').focus({preventScroll: true});
    }
}

window.toggleCreativeDropdown = function(e) {
    e?.stopPropagation();
    const opening = creativeDropdown.style.display === 'none';
    if (opening && !document.getElementById('modelDropdown').hidden) {
        setModelDropdownOpen(false);
    }
    setCreativeDropdownOpen(opening);
};

window.addEventListener('resize', positionCreativeDropdown);

window.activateComposerMedia = function(mode) {
    window.activeComposerMediaMode = mode;
    const badge = document.getElementById('composerMediaBadge');
    const title = document.getElementById('composerMediaTitle');
    const icon = document.getElementById('composerMediaIcon');
    const options = document.getElementById('composerMediaOptions');
    const input = document.getElementById('userInput');

    if (!badge || !title || !input) return;

    if (mode === 'image') {
        badge.classList.remove('video-mode');
        title.innerText = 'Create Image (FLUX.1-dev)';
        if (icon) icon.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i>';
        if (options) options.style.display = 'flex';
        input.placeholder = 'Describe the image you want to generate (e.g. A hyper-realistic robotic explorer in a neon cave, 8k)...';
    } else {
        badge.classList.add('video-mode');
        title.innerText = 'Generate Video (NVIDIA Cosmos 1.0)';
        if (icon) icon.innerHTML = '<i class="fa-solid fa-video"></i>';
        if (options) options.style.display = 'none';
        input.placeholder = 'Describe the 3D video simulation (e.g. A smooth drone camera flight through a futuristic glass city)...';
    }

    badge.style.display = 'flex';
    input.focus();
    showToast(`${mode === 'image' ? 'Image Mode (FLUX.1)' : 'Video Mode (Cosmos 1.0)'} activated!`);
};

window.clearComposerMedia = function() {
    window.activeComposerMediaMode = null;
    const badge = document.getElementById('composerMediaBadge');
    const input = document.getElementById('userInput');
    if (badge) badge.style.display = 'none';
    if (input) input.placeholder = 'Message Private Agent...';
};

window.setComposerAspectRatio = function(ratio) {
    window.composerAspectRatio = ratio;
    document.querySelectorAll('.composer-ar-chip').forEach(chip => {
        if (chip.dataset.ratio === ratio) chip.classList.add('active');
        else chip.classList.remove('active');
    });
};

// Global click listener to close creative dropdown
document.addEventListener('click', function(e) {
    if (creativeDropdown.style.display === 'block' && !creativeDropdown.contains(e.target) && !creativeTrigger.contains(e.target)) {
        setCreativeDropdownOpen(false);
    }
});

// =====================================================================
// MULTI-MODEL ORCHESTRATION & MODEL LIBRARY CONTROLLER
// =====================================================================
window.currentRoutingDecision = null;

window.setOrchestratorSubTab = function(subTab) {
    const catalogSec = document.getElementById('orchCatalogSection');
    const routerSec = document.getElementById('orchRouterSection');
    const pipelineSec = document.getElementById('orchPipelineSection');

    const catBtn = document.getElementById('orchTabCatalogBtn');
    const routeBtn = document.getElementById('orchTabRouterBtn');
    const pipeBtn = document.getElementById('orchTabPipelineBtn');

    [catBtn, routeBtn, pipeBtn].forEach(b => {
        if (b) {
            b.style.background = 'transparent';
            b.style.borderColor = 'var(--pa-border)';
            b.style.color = 'var(--pa-text-secondary)';
        }
    });

    if (catalogSec) catalogSec.style.display = 'none';
    if (routerSec) routerSec.style.display = 'none';
    if (pipelineSec) pipelineSec.style.display = 'none';

    if (subTab === 'catalog') {
        if (catalogSec) catalogSec.style.display = 'flex';
        if (catBtn) {
            catBtn.style.background = 'var(--pa-surface)';
            catBtn.style.borderColor = 'var(--pa-border-strong)';
            catBtn.style.color = 'var(--pa-text)';
        }
    } else if (subTab === 'router') {
        if (routerSec) routerSec.style.display = 'flex';
        if (routeBtn) {
            routeBtn.style.background = 'var(--pa-surface)';
            routeBtn.style.borderColor = 'var(--pa-border-strong)';
            routeBtn.style.color = 'var(--pa-text)';
        }
    } else if (subTab === 'pipeline') {
        if (pipelineSec) pipelineSec.style.display = 'flex';
        if (pipeBtn) {
            pipeBtn.style.background = 'var(--pa-surface)';
            pipeBtn.style.borderColor = 'var(--pa-border-strong)';
            pipeBtn.style.color = 'var(--pa-text)';
        }
    }
};

window.loadOrchestratorView = async function() {
    await updateLifecycleTelemetryUI();
    await refreshModelCatalogUI();
};

window.updateLifecycleTelemetryUI = async function() {
    try {
        const status = await apiFetch('/api/orchestrator/lifecycle');
        const activeLabel = document.getElementById('activeModelLabel');
        const vramLabel = document.getElementById('vramMeterLabel');
        const dot = document.getElementById('activeModelStatusDot');

        if (activeLabel) {
            activeLabel.innerText = status.active_model_name ? `Active: ${status.active_model_name}` : `State: ${status.state}`;
        }
        if (vramLabel) {
            vramLabel.innerText = `RAM: ${status.system_ram_used_gb || 4.2}GB / ${status.system_ram_total_gb || 16.0}GB`;
        }
        if (dot) {
            dot.style.background = status.state === 'READY' || status.state === 'GENERATING' ? '#10b981' : '#f59e0b';
        }
    } catch (e) {
        console.debug("Telemetry ping:", e);
    }
};

window.refreshModelCatalogUI = async function() {
    try {
        const data = await apiFetch('/api/orchestrator/catalog');
        const catalog = data.catalog || [];
        const lineup = data.recommended_lineup || [];

        // 1. Render Recommended Lineup Grid
        const lineupGrid = document.getElementById('recommendedLineupGrid');
        if (lineupGrid) {
            lineupGrid.innerHTML = lineup.map(m => `
                <div style="background:var(--pa-panel); border:1px solid var(--pa-border-strong); border-radius:10px; padding:14px; display:flex; flex-direction:column; justify-content:space-between;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:6px;">
                            <span style="font-weight:700; font-size:13px; color:var(--pa-text);">${m.name}</span>
                            <span class="badge" style="background:rgba(16,185,129,0.15); color:#10b981; font-size:10px; padding:2px 6px; border-radius:4px;">${m.quantization}</span>
                        </div>
                        <div style="font-size:11px; color:var(--pa-text-secondary); margin-bottom:8px;">${m.specialization}</div>
                        <div style="font-size:11px; font-family:var(--font-mono); color:var(--pa-accent); margin-bottom:8px;">
                            Speed: ~${m.speed_tokens_sec} t/s | Memory: ${m.estimated_vram_gb}G VRAM
                        </div>
                    </div>
                    <button class="btn btn-secondary" onclick="prepareModelUI('${m.id}')" style="font-size:11px; padding:6px 10px; background:var(--pa-surface); border:1px solid var(--pa-border); color:var(--pa-text); border-radius:6px; cursor:pointer;">
                        <i class="fa-solid fa-play"></i> Prepare / Switch
                    </button>
                </div>
            `).join('');
        }

        // 2. Render Full Evaluation Matrix Table
        const tbody = document.getElementById('orchModelTableBody');
        if (tbody) {
            tbody.innerHTML = catalog.map(m => {
                const fit = m.hardware_fit || {};
                const fitBadge = fit.tier === 'OPTIMAL_GPU' 
                    ? '<span class="badge" style="background:rgba(16,185,129,0.2); color:#10b981; padding:2px 6px; border-radius:4px;">100% GPU</span>'
                    : '<span class="badge" style="background:rgba(245,158,11,0.2); color:#f59e0b; padding:2px 6px; border-radius:4px;">Hybrid Offload</span>';
                
                return `
                    <tr style="border-bottom:1px solid var(--pa-border); hover:background:var(--pa-surface);">
                        <td style="padding:12px 14px;">
                            <div style="font-weight:600; color:var(--pa-text);">${m.name}</div>
                            <div style="font-size:10px; color:var(--pa-text-tertiary);">${m.source}</div>
                        </td>
                        <td style="padding:12px 14px; text-transform:capitalize;">${m.type}</td>
                        <td style="padding:12px 14px; font-family:var(--font-mono);">${m.parameters_b}B / ${m.quantization}</td>
                        <td style="padding:12px 14px; font-family:var(--font-mono);">${m.estimated_vram_gb}G VRAM / ${m.estimated_ram_gb}G RAM</td>
                        <td style="padding:12px 14px;">${fitBadge}</td>
                        <td style="padding:12px 14px; color:var(--pa-text-secondary);">${m.specialization}</td>
                        <td style="padding:12px 14px; font-family:var(--font-mono); color:#10b981;">~${m.speed_tokens_sec} t/s</td>
                        <td style="padding:12px 14px; text-align:right;">
                            <button class="btn btn-secondary" onclick="prepareModelUI('${m.id}')" style="font-size:11px; padding:4px 8px; background:var(--pa-surface); border:1px solid var(--pa-border); color:var(--pa-text); border-radius:4px; cursor:pointer;">
                                Load
                            </button>
                        </td>
                    </tr>
                `;
            }).join('');
        }
    } catch (e) {
        console.error("Error refreshing model catalog:", e);
    }
};

window.unloadActiveModelUI = async function() {
    try {
        await apiFetch('/api/orchestrator/lifecycle/unload?force=true', { method: 'POST' });
        showToast("Model successfully unloaded from memory.");
        await updateLifecycleTelemetryUI();
    } catch (e) {
        showToast("Notice during model unload: " + e.message);
    }
};

window.prepareModelUI = async function(modelId) {
    try {
        showToast(`Preparing model: ${modelId}...`);
        await apiFetch('/api/orchestrator/lifecycle/prepare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model_id: modelId })
        });
        showToast(`Model ${modelId} is active in Strict One-Active-Model mode.`);
        await updateLifecycleTelemetryUI();
    } catch (e) {
        showToast("Prepare model notice: " + e.message);
    }
};

window.testTaskRoutingUI = async function() {
    const input = document.getElementById('orchTaskInput');
    const prompt = input ? input.value.trim() : '';
    if (!prompt) return;

    try {
        const resp = await apiFetch('/api/orchestrator/route', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt })
        });

        window.currentRoutingDecision = resp.decision;
        const card = document.getElementById('orchRoutingResultCard');
        if (card) {
            card.style.display = 'block';
            document.getElementById('routeTierBadge').innerText = resp.decision.tier.replace(/_/g, ' ');
            document.getElementById('routeRoleTitle').innerText = resp.decision.specialist_role;
            document.getElementById('routeConfidenceLabel').innerText = `Confidence: ${(resp.decision.confidence * 100).toFixed(0)}%`;
            document.getElementById('routeTargetModel').innerText = resp.decision.target_model_id;
            document.getElementById('routeMemoryReq').innerText = `${resp.decision.estimated_memory_gb} GB VRAM / RAM`;
            document.getElementById('routeRationaleText').innerText = resp.decision.rationale;
        }
    } catch (e) {
        alert("Routing evaluation error: " + e.message);
    }
};

window.executeCurrentRouteUI = function() {
    if (!window.currentRoutingDecision) return;
    setOrchestratorSubTab('pipeline');
    const taskInput = document.getElementById('orchPipelineTaskInput');
    const originTask = document.getElementById('orchTaskInput');
    if (taskInput && originTask) {
        taskInput.value = originTask.value;
        startSequentialCollaborationUI();
    }
};

window.startSequentialCollaborationUI = async function() {
    const input = document.getElementById('orchPipelineTaskInput');
    const prompt = input ? input.value.trim() : '';
    if (!prompt) return;

    const progressCard = document.getElementById('orchPipelineProgressCard');
    const statusBadge = document.getElementById('orchRunStatusBadge');
    const artifactsContainer = document.getElementById('orchArtifactsOutputContainer');
    const displayPre = document.getElementById('orchArtifactsDisplay');

    if (progressCard) progressCard.style.display = 'block';
    if (statusBadge) {
        statusBadge.innerText = 'RUNNING';
        statusBadge.style.background = '#f59e0b';
    }
    if (artifactsContainer) artifactsContainer.style.display = 'none';

    document.getElementById('orchStage1Status').innerText = 'Executing (task_plan.json)...';
    document.getElementById('orchStage2Status').innerText = 'Pending';
    document.getElementById('orchStage3Status').innerText = 'Pending';

    try {
        const result = await apiFetch('/api/orchestrator/execute', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt })
        });

        document.getElementById('orchStage1Status').innerText = 'Completed ✓';
        document.getElementById('orchStage2Status').innerText = 'Completed ✓';
        document.getElementById('orchStage3Status').innerText = 'Verified ✓';

        if (statusBadge) {
            statusBadge.innerText = `COMPLETED (${result.total_duration_sec}s)`;
            statusBadge.style.background = '#10b981';
        }

        if (artifactsContainer && displayPre) {
            artifactsContainer.style.display = 'block';
            displayPre.innerText = JSON.stringify(result.artifacts, null, 2) + "\n\n/* Final Solution */\n" + (result.final_solution || '');
        }

        await updateLifecycleTelemetryUI();
    } catch (e) {
        alert("Pipeline error: " + e.message);
        if (statusBadge) {
            statusBadge.innerText = 'FAILED';
            statusBadge.style.background = '#ef4444';
        }
    }
};
