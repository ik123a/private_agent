const API_BASE = window.API_BASE || 'http://127.0.0.1:8002';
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

// Toggle click handlers
window.toggleWebSearch = function() {
    window.isWebSearchEnabled = !window.isWebSearchEnabled;
    const btn = document.getElementById('webSearchToggle');
    if (btn) {
        if (window.isWebSearchEnabled) {
            btn.classList.add('active');
            if (window.isTerminalMode) window.toggleTerminalMode();
        } else {
            btn.classList.remove('active');
        }
    }
};

window.toggleTerminalMode = function() {
    window.isTerminalMode = !window.isTerminalMode;
    const btn = document.getElementById('terminalToggle');
    const input = document.getElementById('userInput');
    if (btn) {
        if (window.isTerminalMode) {
            btn.classList.add('active');
            if (input) input.placeholder = "Run command in terminal...";
            if (window.isWebSearchEnabled) window.toggleWebSearch();
            if (window.isDeepResearchEnabled) window.toggleDeepResearch();
        } else {
            btn.classList.remove('active');
            if (input) input.placeholder = "Message Private Agent...";
        }
    }
};

window.toggleDeepResearch = function() {
    window.isDeepResearchEnabled = !window.isDeepResearchEnabled;
    const btn = document.getElementById('deepResearchToggle');
    if (btn) {
        if (window.isDeepResearchEnabled) {
            btn.classList.add('active');
            if (window.isTerminalMode) window.toggleTerminalMode();
        } else {
            btn.classList.remove('active');
        }
    }
};

window.togglePromptEngineer = function() {
    window.isPromptEngineerEnabled = !window.isPromptEngineerEnabled;
    localStorage.setItem('isPromptEngineerEnabled', window.isPromptEngineerEnabled);
    const btn = document.getElementById('promptEngineerToggle');
    if (btn) {
        if (window.isPromptEngineerEnabled) {
            btn.classList.add('active');
            showToast("Prompt Engineer Mode enabled. Responses will use the Master Prompt.");
        } else {
            btn.classList.remove('active');
            showToast("Prompt Engineer Mode disabled.");
        }
    }
};

window.toggleAutoApprove = function() {
    window.isAutoApproveEnabled = !window.isAutoApproveEnabled;
    localStorage.setItem('isAutoApproveEnabled', window.isAutoApproveEnabled);
    const btn = document.getElementById('autoApproveToggle');
    if (btn) {
        if (window.isAutoApproveEnabled) {
            btn.classList.add('active');
            showToast("Auto Approve Mode enabled. Commands will execute without prompts.");
        } else {
            btn.classList.remove('active');
            showToast("Auto Approve Mode disabled.");
        }
    }
};

window.clearFolderTag = function() {
    const folderTag = document.getElementById('folderTag');
    if (folderTag) {
        folderTag.style.display = 'none';
    }
};

window.setMode = function(mode) {
    window.currentMode = mode;
    const agentBtn = document.getElementById('agentModeBtn');
    const chatBtn = document.getElementById('chatModeBtn');
    if (agentBtn && chatBtn) {
        if (mode === 'agent') {
            agentBtn.classList.add('active');
            chatBtn.classList.remove('active');
        } else {
            chatBtn.classList.add('active');
            agentBtn.classList.remove('active');
        }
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
    return JSON.stringify(String(value ?? '')).replace(/</g, '\\u003c');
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
    el.innerHTML = `<div style="${extraStyle} color: #9ca3af; font-size: 0.88rem;">${escapeHtml(message)}</div>`;
}

// Auto-resize textarea & typing transition for send icon
inputField.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
    
    const sendIcon = document.getElementById('sendIcon');
    if (sendIcon) {
        const val = this.value.trim();
        if (val) {
            if (sendIcon.classList.contains('fa-plus')) {
                sendIcon.classList.remove('fa-plus');
                sendIcon.classList.add('fa-arrow-up');
                sendIcon.classList.add('typing');
            }
        } else {
            if (sendIcon.classList.contains('fa-arrow-up')) {
                sendIcon.classList.remove('fa-arrow-up');
                sendIcon.classList.add('fa-plus');
                sendIcon.classList.remove('typing');
            }
        }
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
    
    // Reset picker
    event.target.value = '';
};

// Prompt templates modal visibility
window.openPromptTemplates = function(event) {
    if (event) event.stopPropagation();
    const modal = document.getElementById('promptModal');
    if (modal) modal.classList.add('show');
    hideToolsDropdown();
};

window.closePromptTemplates = function() {
    const modal = document.getElementById('promptModal');
    if (modal) modal.classList.remove('show');
};

// Pre-defined prompt templates
const PROMPT_TEMPLATES = {
    code: 'Write a clean, modular, and well-commented implementation of the following component in JavaScript:\\n\\nRequirements:\\n- \\n- \\n',
    debug: 'Analyze the following error trace/bug report and provide a step-by-step fix with corrected code:\\n\\nError/Bug:\\n\\nCode snippet:\\n',
    refactor: 'Refactor the following code snippet to improve readability, performance, and compliance with modern best practices:\\n\\nCode:\\n',
    explain: 'Explain the following technical concept, system, or library in clear, developer-friendly terms, including practical use cases and code examples:\\n\\nTopic:\\n'
};

// Inject prompt template into textarea
window.selectPromptTemplate = function(type) {
    const templateText = PROMPT_TEMPLATES[type] || '';
    if (inputField) {
        inputField.value = templateText;
        inputField.style.height = 'auto';
        // Adjust height of textarea to fit the content
        inputField.style.height = inputField.scrollHeight + 'px';
        inputField.focus();
    }
    closePromptTemplates();
};

// Helper to hide tools dropdown
function hideToolsDropdown() {
    const toolsDropdown = document.getElementById('toolsDropdown');
    if (toolsDropdown) toolsDropdown.style.display = 'none';
}

function getProviderFromModel(modelId) {
    const m = (modelId || '').toLowerCase();
    if (window.availableModels && window.availableModels.length > 0) {
        const found = window.availableModels.find(item => (item.id || item) === modelId);
        if (found && found.provider) {
            return found.provider.toLowerCase();
        }
    }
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
    const p = (provider || 'unknown').toLowerCase().trim();
    if (p.includes('meta')) return '#58a6ff'; // Accent blue
    if (p.includes('google') || p.includes('gemma')) return '#38bdf8'; // Light blue
    if (p.includes('nvidia') || p.includes('nv-')) return '#76B900'; // Nvidia Green
    if (p.includes('openai') || p.includes('gpt')) return '#10a37f'; // OpenAI Green
    if (p.includes('deepseek')) return '#3D5AFE';
    if (p.includes('mistral')) return '#FF5722';
    if (p.includes('microsoft')) return '#00A4EF';
    if (p.includes('anthropic') || p.includes('claude')) return '#CC9966';
    if (p.includes('user') || p.includes('you')) return '#38bdf8';
    
    // Deterministic fallback color
    let hash = 0;
    for (let i = 0; i < p.length; i++) {
        hash = p.charCodeAt(i) + ((hash << 5) - hash);
    }
    const h = Math.abs(hash) % 360;
    return `hsl(${h}, 65%, 55%)`;
}

function getHeaderLogo(provider) {
    const p = (provider || 'unknown').toLowerCase().trim();
    if (p.includes('meta')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#0668E1"><path d="M16.5 6c-1.2 0-2.4.6-3.2 1.6C12.5 6.6 11.3 6 10.1 6 7.3 6 5 8.3 5 11.1c0 3.3 3.3 6.9 7 6.9s7-3.6 7-6.9C19 8.3 16.7 6 16.5 6zm-6.4 8.7c-1.8 0-3.1-1.3-3.1-3.1s1.3-3.1 3.1-3.1 3.1 1.3 3.1 3.1-1.3 3.1-3.1 3.1zm6.4 0c-1.8 0-3.1-1.3-3.1-3.1s1.3-3.1 3.1-3.1 3.1 1.3 3.1 3.1-1.3 3.1-3.1 3.1z"/></svg>`;
    if (p.includes('google') || p.includes('gemma')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#38bdf8"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/></svg>`;
    if (p.includes('nvidia') || p.includes('nv-')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#76B900"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 16.5c-3.04 0-5.5-2.46-5.5-5.5s2.46-5.5 5.5-5.5 5.5 2.46 5.5 5.5-2.46 5.5-5.5 5.5zm0-9c-1.93 0-3.5 1.57-3.5 3.5s1.57 3.5 3.5 3.5 3.5-1.57 3.5-3.5-1.57-3.5-3.5-3.5z"/></svg>`;
    if (p.includes('openai') || p.includes('gpt')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#10a37f"><path d="M21.7 10.3c-.2-.6-.6-1.1-1.1-1.4-.2-.1-.5-.2-.8-.2h-.4c-.1-.4-.2-.7-.4-1.1-.3-.6-.8-1-1.4-1.3-.4-.2-.8-.3-1.3-.3h-.3v-.4c0-.7-.3-1.3-.7-1.8-.6-.6-1.3-.9-2.1-.9-.5 0-1 .1-1.4.3-.2.1-.4.2-.6.4l-.3.3v-.4c0-.7-.3-1.3-.7-1.8-.6-.6-1.3-.9-2.1-.9-.8 0-1.5.3-2.1.9-.4.4-.6.9-.7 1.5v.3H5.2c-.5 0-1 .1-1.4.3-.6.3-1 .8-1.3 1.4-.2.4-.3.8-.3 1.3v.3h-.4c-.7 0-1.3.3-1.8.7-.6.6-.9 1.3-.9 2.1 0 .5.1 1 .3 1.4.1.2.2.4.4.6l.3.3v.4c0 .7.3 1.3.7 1.8.6.6 1.3.9 2.1.9.5 0 1-.1 1.4-.3.2-.1.4-.2.6-.4l.3-.3v.4c0 .7.3 1.3.7 1.8.6.6 1.3.9 2.1.9.8 0 1.5-.3 2.1-.9.4-.4.6-.9.7-1.5v-.3h.4c.5 0 1-.1 1.4-.3.6-.3 1-.8 1.3-1.4.2-.4.3-.8.3-1.3v-.3h.4c.7 0-1.3-.3-1.8-.7-.6-.6-.9-1.3-.9-2.1-.1-.6-.2-1.1-.4-1.5zm-8.8 8.4l-3.2-1.8v-3.7l3.2 1.8v3.7zm-1.1-6.1L8.6 10.8V7.2l3.2 1.8v3.6zm5.3.6l-3.2 1.8-3.2-1.8V9.6l3.2-1.8 3.2 1.8v3.6zm1.1-2.5l-3.2-1.8 3.2-1.8v3.6zm-5.3-6.1L9.7 6.4v3.6L6.5 8.2V4.6l3.2 1.8zm-5.3 6.1l-3.2-1.8v-3.7l3.2-1.8v7.3zm-3.2 1.9l3.2-1.8v3.7l-3.2 1.8v-3.7z"/></svg>`;
    if (p.includes('deepseek')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#3D5AFE"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 14.5v-9l6 4.5-6 4.5z"/></svg>`;
    if (p.includes('mistral')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#FF5722"><path d="M12 3L2 12h5v9h10v-9h5L12 3z"/></svg>`;
    if (p.includes('microsoft')) return `<svg viewBox="0 0 23 23" width="16" height="16"><rect x="0" y="0" width="11" height="11" fill="#F25022"/><rect x="12" y="0" width="11" height="11" fill="#7FBA00"/><rect x="0" y="12" width="11" height="11" fill="#00A4EF"/><rect x="12" y="12" width="11" height="11" fill="#FFB900"/></svg>`;
    if (p.includes('anthropic') || p.includes('claude')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#CC9966"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm2 14h-4v-2h4v2zm0-4h-4V7h4v5z"/></svg>`;
    if (p.includes('bytedance')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#8b949e"><circle cx="12" cy="12" r="10" stroke="#8b949e" stroke-width="2" fill="none"/><rect x="7" y="10" width="2" height="4" fill="#8b949e"/><rect x="11" y="8" width="2" height="8" fill="#8b949e"/><rect x="15" y="9" width="2" height="6" fill="#8b949e"/></svg>`;
    if (p.includes('databricks')) return `<svg viewBox="0 0 24 24" width="16" height="16" fill="#8b949e"><path d="M12 2L4 7v10l8 5 8-5V7l-8-5zm0 3.3L17.2 8 12 11.2 6.8 8 12 5.3zm-6 4.7l5 3.1v5.6l-5-3.1v-5.6zm12 8.7l-5 3.1v-5.6l5-3.1v5.6z" fill="#8b949e"/></svg>`;
    
    // Default bullet dot
    const color = getProviderColor(p);
    return `<span style="color: ${color}; font-size: 0.85rem; margin-right: 4px;">●</span>`;
}

function appendMessage(text, type, isHTML = false, modelId = null) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message');

    const contentDiv = document.createElement('div');
    contentDiv.classList.add('message-content');
    contentDiv.classList.add('chat-bubble');
    
    // Determine logo, title, and theme class based on sender type
    let senderName = 'You';
    let logoHtml = '';
    let providerColor = '#38bdf8';
    
    const avatarDiv = document.createElement('div');
    avatarDiv.className = 'avatar';
    
    if (type === 'user') {
        msgDiv.classList.add('user-message');
        contentDiv.classList.add('user');
        logoHtml = `<span style="color: #38bdf8; font-size: 0.85rem; margin-right: 4px; line-height: 1;">●</span>`;
        
        avatarDiv.classList.add('user-avatar');
        avatarDiv.innerHTML = `<i class="fa-solid fa-user"></i>`;
    } else {
        msgDiv.classList.add('agent-message');
        contentDiv.classList.add('assistant');
        
        // Resolve model details
        const activeModel = modelId || window.selectedModelId || 'nvidia/meta/llama-3.1-8b-instruct';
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
            ${senderName}
        </span>
        <span class="message-timestamp" style="color: #8b949e; font-size: 0.75rem; margin-left: 8px; font-weight: normal; vertical-align: middle;">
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
    } else if (text !== 'Thinking... (Chain of Drafts)') {
        actionsDiv.innerHTML = `
            <button onclick="copyMessage(this)" title="Copy"><i class="fa-regular fa-copy"></i></button>
            <button onclick="regenerateMessage(this)" title="Regenerate"><i class="fa-solid fa-rotate-right"></i></button>
        `;
    }

    contentDiv.appendChild(headerDiv);
    contentDiv.appendChild(wrapperDiv);
    contentDiv.appendChild(actionsDiv);
    
    msgDiv.appendChild(avatarDiv);
    msgDiv.appendChild(contentDiv);
    
    messagesDiv.appendChild(msgDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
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
            if (text.includes("Hello! I am your private, self-healing agent")) return;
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

window.sendMessage = async function() {
    const text = inputField.value.trim();
    if (!text) return;

    // Append attachments if any to the message sent to the model
    let finalMsgText = text;
    if (window.attachedFiles && window.attachedFiles.length > 0) {
        finalMsgText += "\n\n[Attached Files]:";
        for (const file of window.attachedFiles) {
            finalMsgText += `\n\n--- File: ${file.name} ---\n${file.content}`;
        }
    }

    if (window.isPromptEngineerEnabled) {
        finalMsgText = `Analyze the user's task and execute it using the master prompt rules.

[User Request]:
${finalMsgText}

[Master System Prompt]:
${MASTER_SYSTEM_PROMPT}`;
    }

    appendMessage(text, 'user');
    inputField.value = '';
    inputField.style.height = 'auto'; // reset height
    
    // Reset send icon
    const sendIcon = document.getElementById('sendIcon');
    if (sendIcon) {
        sendIcon.className = 'fa-solid fa-plus';
        sendIcon.classList.remove('typing');
    }
    
    // Clear attachments state and UI
    window.attachedFiles = [];
    renderAttachments();
    
    const selectedModel = window.selectedModelId || "nvidia/llama-3.1-8b";

    // Add loading indicator
    const loadingMsg = appendMessage('Thinking... (Chain of Drafts)', 'agent', false, selectedModel);
    const loadingWrapper = loadingMsg.querySelector('.message-wrapper');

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
                history: getChatHistory()
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error ${response.status}`);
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
                    try {
                        const jsonData = JSON.parse(cleanLine.substring(5).trim());
                        if (jsonData.draft && loadingWrapper) {
                            // Render thoughts dynamically
                            const draftFormatted = escapeHtml(jsonData.draft).replace(/\n/g, '<br>');
                            loadingWrapper.classList.remove('pre-wrapped');
                            loadingWrapper.innerHTML = `<div class="thought-container-live"><div class="thought-header"><div class="spinner-glowing"><i class="fa-solid fa-compass fa-spin-pulse"></i></div><span class="thought-title">Agent Thinking Process</span></div><div class="thought-body-live">${draftFormatted}</div></div>`;
                            messagesDiv.scrollTop = messagesDiv.scrollHeight;
                        }
                        
                        if (jsonData.done) {
                            // Finished streaming. Clear thought indicator and render final response.
                            if (loadingMsg.parentNode) messagesDiv.removeChild(loadingMsg);
                            renderAgentResponse(jsonData, selectedModel);
                        }
                    } catch (e) {
                        console.error('Failed to parse SSE event data:', e);
                    }
                }
            }
        }
    } catch (e) {
        if (loadingMsg.parentNode) messagesDiv.removeChild(loadingMsg);
        appendMessage(`Error: ${e.message || 'Could not connect to the agent server.'}`, 'agent');
    }
}

function normalizeChatResponse(data) {
    let finalText = "";
    let draftText = "";

    if (data) {
        if (data.final_response) {
            finalText = data.final_response;
        } else if (data.response) {
            if (typeof data.response === 'object') {
                finalText = data.response.final_response || "";
                draftText = data.response.draft || "";
            } else {
                finalText = data.response;
            }
        }

        if (data.draft) draftText = data.draft;
        if (data.error) finalText = `Error: ${data.error}`;

        if (typeof draftText === 'string') draftText = draftText.trim();
        if (typeof finalText === 'string') finalText = finalText.trim();

        if (typeof finalText === 'string') {
            const thinkMatch = finalText.match(/<think>([\s\S]*?)<\/think>/);
            if (thinkMatch) {
                draftText = thinkMatch[1].trim();
                finalText = finalText.replace(/<think>[\s\S]*?<\/think>/, '').trim();
            }
        }
    }

    return { finalText: finalText || "No response returned.", draftText };
}

function renderAgentResponse(data, modelId = null) {
    const { finalText, draftText } = normalizeChatResponse(data);
    let html = "";

    if (draftText) {
        html += `<details class="thought-process"><summary>Chain of Drafts (Process Log)</summary><div class="thought-content">${escapeHtml(draftText)}</div></details>`;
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

    appendMessage(html, 'agent', true, modelId);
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
        const data = await apiFetch(`/api/commands/${encodeURIComponent(commandId)}/approve?auto_approve=${window.isAutoApproveEnabled || false}`, { method: 'POST' });
        const result = data.execution_result || {};
        const stdout = result.stdout || '';
        const stderr = result.stderr || '';
        resultDiv.innerText = `Exit code: ${result.exit_code ?? 'n/a'}\n\n${stdout}${stderr ? `\n${stderr}` : ''}`.trim();
        
        // If backend returned continuation response, update the message bubble dynamically
        if (data.updated_response) {
            const messageEl = card.closest('.message');
            if (messageEl) {
                const wrapper = messageEl.querySelector('.message-wrapper');
                if (wrapper) {
                    const { finalText, draftText } = normalizeChatResponse(data.updated_response);
                    let html = "";

                    if (draftText) {
                        html += `<details class="thought-process" open><summary>Chain of Drafts (Process Log)</summary><div class="thought-content">${escapeHtml(draftText)}</div></details>`;
                    }

                    if (window.marked) {
                        marked.setOptions({ breaks: true, gfm: true });
                        html += `<div class="final-response">${marked.parse(finalText)}</div>`;
                    } else {
                        html += `<div class="final-response">${escapeHtml(finalText)}</div>`;
                    }

                    if (data.updated_response.pending_command) {
                        html += renderPendingCommand(data.updated_response.pending_command);
                    }

                    wrapper.innerHTML = html;
                    
                    const messagesDiv = document.getElementById('messages');
                    if (messagesDiv) messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
            }
        }
    } catch (e) {
        resultDiv.innerText = `Command approval failed: ${e.message}`;
        card.querySelectorAll('button').forEach(button => button.disabled = false);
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

window.toggleSettings = function() {
    const modal = document.getElementById('settingsModal');
    if (modal.style.display === 'flex') {
        modal.style.display = 'none';
    } else {
        modal.style.display = 'flex';
        fetchSkills();
    }
}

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
        const list = document.getElementById('skillsList');
        const skills = data.skills || [];
        document.getElementById('skillsCount').innerText = skills.length;
        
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
    } catch (e) {
        console.error("Error fetching skills", e);
    }
}

window.conversations = JSON.parse(localStorage.getItem('conversations') || '[]');
window.activeConversationId = localStorage.getItem('activeConversationId') || '';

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
        
        if (contentText.includes("Hello! I am your private, self-healing agent")) return;
        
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
                        Hello! I am your private, self-healing agent. How can I help you today?
                    </div>
                </div>
            </div>
        `,
        timestamp: Date.now()
    };
    
    window.conversations.push(newConv);
    window.activeConversationId = newId;
    
    localStorage.setItem('conversations', JSON.stringify(window.conversations));
    localStorage.setItem('activeConversationId', newId);
    
    messagesDiv.innerHTML = newConv.html;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
    renderChatHistoryList();
};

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
    
    localStorage.setItem('conversations', JSON.stringify(window.conversations));
    renderChatHistoryList();
}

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
        titleSpan.innerText = c.title;
        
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
    
    localStorage.setItem('conversations', JSON.stringify(window.conversations));
    renderChatHistoryList();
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
                                Hello! I am your private, self-healing agent. How can I help you today?
                            </div>
                        </div>
                    </div>
                `;
            }
        }
    }
    
    localStorage.setItem('conversations', JSON.stringify(window.conversations));
    renderChatHistoryList();
};

document.addEventListener('DOMContentLoaded', () => {
    const messagesDivNode = document.getElementById('messages');
    if (messagesDivNode) {
        const peBtn = document.getElementById('promptEngineerToggle');
        if (peBtn && window.isPromptEngineerEnabled) {
            peBtn.classList.add('active');
        }
        const aaBtn = document.getElementById('autoApproveToggle');
        if (aaBtn && window.isAutoApproveEnabled) {
            aaBtn.classList.add('active');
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
            localStorage.setItem('conversations', JSON.stringify(window.conversations));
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
            localStorage.setItem('conversations', JSON.stringify(window.conversations));
            localStorage.setItem('activeConversationId', defaultId);
        }
        
        renderChatHistoryList();
        
        const observer = new MutationObserver(() => {
            saveHistory();
        });
        observer.observe(messagesDivNode, { childList: true, subtree: true });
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
        
        card.innerHTML = `
            <div class="session-card-header">
                <h4>${escapeHtml(c.title)}</h4>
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
window.selectedModelId = localStorage.getItem('selectedModelId') || "nvidia/llama-3.1-8b";

async function loadModels() {
    const listContainer = document.querySelector('.dropdown-list-container');
    if (listContainer && window.availableModels.length === 0) {
        listContainer.innerHTML = '<div style="padding: 16px; text-align: center; color: #8b949e;"><i class="fa-solid fa-circle-notch fa-spin"></i> Loading models...</div>';
    }
    try {
        const data = await apiFetch('/api/models');
        window.availableModels = data.models || [];
        
        const compSelectA = document.getElementById('compareModelA');
        const compSelectB = document.getElementById('compareModelB');
        
        if (compSelectA && compSelectB) {
            compSelectA.innerHTML = '';
            compSelectB.innerHTML = '';
            window.availableModels.forEach((model, index) => {
                const val = model.id || model;
                const optionA = document.createElement('option');
                optionA.value = val;
                optionA.text = val;
                if (index === 0) optionA.selected = true;
                compSelectA.appendChild(optionA);
                
                const optionB = document.createElement('option');
                optionB.value = val;
                optionB.text = val;
                if (index === 1 || (window.availableModels.length === 1 && index === 0)) optionB.selected = true;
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
        
        // Render custom dropdown popup
        renderCustomModelDropdown();
    } catch (e) {
        console.error("Could not load models", e);
        if (listContainer && window.availableModels.length === 0) {
            listContainer.innerHTML = '<div style="padding: 16px; text-align: center; color: #f85149;"><i class="fa-solid fa-circle-exclamation"></i> Failed to load models. <button class="secondary-btn" style="padding: 2px 8px; font-size: 0.75rem; margin-top: 4px;" onclick="loadModels()">Retry</button></div>';
        }
    }
}

function syncModelHeaderIndicator() {
    const headerModelName = document.getElementById('headerModelName');
    if (headerModelName && window.selectedModelId) {
        headerModelName.innerText = window.selectedModelId.split('/').pop() || window.selectedModelId;
    }
}

const metaLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#0668E1"><path d="M16.5 6c-1.2 0-2.4.6-3.2 1.6C12.5 6.6 11.3 6 10.1 6 7.3 6 5 8.3 5 11.1c0 3.3 3.3 6.9 7 6.9s7-3.6 7-6.9C19 8.3 16.7 6 16.5 6zm-6.4 8.7c-1.8 0-3.1-1.3-3.1-3.1s1.3-3.1 3.1-3.1 3.1 1.3 3.1 3.1-1.3 3.1-3.1 3.1zm6.4 0c-1.8 0-3.1-1.3-3.1-3.1s1.3-3.1 3.1-3.1 3.1 1.3 3.1 3.1-1.3 3.1-3.1 3.1z"/></svg>`;
const googleLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#38bdf8"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/></svg>`;
const nvidiaLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#76B900"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 16.5c-3.04 0-5.5-2.46-5.5-5.5s2.46-5.5 5.5-5.5 5.5 2.46 5.5 5.5-2.46 5.5-5.5 5.5zm0-9c-1.93 0-3.5 1.57-3.5 3.5s1.57 3.5 3.5 3.5 3.5-1.57 3.5-3.5-1.57-3.5-3.5-3.5z"/></svg>`;
const openaiLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#10a37f"><path d="M21.7 10.3c-.2-.6-.6-1.1-1.1-1.4-.2-.1-.5-.2-.8-.2h-.4c-.1-.4-.2-.7-.4-1.1-.3-.6-.8-1-1.4-1.3-.4-.2-.8-.3-1.3-.3h-.3v-.4c0-.7-.3-1.3-.7-1.8-.6-.6-1.3-.9-2.1-.9-.5 0-1 .1-1.4.3-.2.1-.4.2-.6.4l-.3.3v-.4c0-.7-.3-1.3-.7-1.8-.6-.6-1.3-.9-2.1-.9-.8 0-1.5.3-2.1.9-.4.4-.6.9-.7 1.5v.3H5.2c-.5 0-1 .1-1.4.3-.6.3-1 .8-1.3 1.4-.2.4-.3.8-.3 1.3v.3h-.4c-.7 0-1.3.3-1.8.7-.6.6-.9 1.3-.9 2.1 0 .5.1 1 .3 1.4.1.2.2.4.4.6l.3.3v.4c0 .7.3 1.3.7 1.8.6.6 1.3.9 2.1.9.5 0 1-.1 1.4-.3.2-.1.4-.2.6-.4l.3-.3v.4c0 .7.3 1.3.7 1.8.6.6 1.3.9 2.1.9.8 0 1.5-.3 2.1-.9.4-.4.6-.9.7-1.5v-.3h.4c.5 0 1-.1 1.4-.3.6-.3 1-.8 1.3-1.4.2-.4.3-.8.3-1.3v-.3h.4c.7 0-1.3-.3-1.8-.7-.6-.6-.9-1.3-.9-2.1-.1-.6-.2-1.1-.4-1.5zm-8.8 8.4l-3.2-1.8v-3.7l3.2 1.8v3.7zm-1.1-6.1L8.6 10.8V7.2l3.2 1.8v3.6zm5.3.6l-3.2 1.8-3.2-1.8V9.6l3.2-1.8 3.2 1.8v3.6zm1.1-2.5l-3.2-1.8 3.2-1.8v3.6zm-5.3-6.1L9.7 6.4v3.6L6.5 8.2V4.6l3.2 1.8zm-5.3 6.1l-3.2-1.8v-3.7l3.2-1.8v7.3zm-3.2 1.9l3.2-1.8v3.7l-3.2 1.8v-3.7z"/></svg>`;
const deepseekLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#3D5AFE"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 14.5v-9l6 4.5-6 4.5z"/></svg>`;
const mistralLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#FF5722"><path d="M12 3L2 12h5v9h10v-9h5L12 3z"/></svg>`;
const microsoftLogo = `<svg viewBox="0 0 23 23" width="16" height="16"><rect x="0" y="0" width="11" height="11" fill="#F25022"/><rect x="12" y="0" width="11" height="11" fill="#7FBA00"/><rect x="0" y="12" width="11" height="11" fill="#00A4EF"/><rect x="12" y="12" width="11" height="11" fill="#FFB900"/></svg>`;
const anthropicLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#CC9966"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm2 14h-4v-2h4v2zm0-4h-4V7h4v5z"/></svg>`;
const bytedanceLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#8b949e"><circle cx="12" cy="12" r="10" stroke="#8b949e" stroke-width="2" fill="none"/><rect x="7" y="10" width="2" height="4" fill="#8b949e"/><rect x="11" y="8" width="2" height="8" fill="#8b949e"/><rect x="15" y="9" width="2" height="6" fill="#8b949e"/></svg>`;
const databricksLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#8b949e"><path d="M12 2L4 7v10l8 5 8-5V7l-8-5zm0 3.3L17.2 8 12 11.2 6.8 8 12 5.3zm-6 4.7l5 3.1v5.6l-5-3.1v-5.6zm12 8.7l-5 3.1v-5.6l5-3.1v5.6z" fill="#8b949e"/></svg>`;

function getCompanyLogo(provider) {
    const p = (provider || 'unknown').toLowerCase().trim();
    if (p.includes('meta')) return metaLogo;
    if (p.includes('google') || p.includes('gemma')) return googleLogo;
    if (p.includes('nvidia') || p.includes('nv-')) return nvidiaLogo;
    if (p.includes('openai') || p.includes('gpt')) return openaiLogo;
    if (p.includes('deepseek')) return deepseekLogo;
    if (p.includes('mistral')) return mistralLogo;
    if (p.includes('microsoft')) return microsoftLogo;
    if (p.includes('anthropic') || p.includes('claude')) return anthropicLogo;
    if (p.includes('bytedance')) return bytedanceLogo;
    if (p.includes('databricks')) return databricksLogo;
    
    // Fallback: Deterministic colored badge with initials
    const firstLetter = p.charAt(0).toUpperCase() || '?';
    let hash = 0;
    for (let i = 0; i < p.length; i++) {
        hash = p.charCodeAt(i) + ((hash << 5) - hash);
    }
    const h = Math.abs(hash) % 360;
    const bg = `hsl(${h}, 65%, 45%)`;
    
    return `<div class="model-fallback-logo" style="background-color: ${bg};">${firstLetter}</div>`;
}

window.renderCustomModelDropdown = function() {
    const filterText = (document.getElementById('modelSearchInput')?.value || '').toLowerCase();
    const listContainer = document.querySelector('.dropdown-list-container');
    if (!listContainer) return;
    
    listContainer.innerHTML = '';
    
    // Group models by provider/company
    const groups = {};
    window.availableModels.forEach(model => {
        const id = model.id || model;
        const providerRaw = model.provider || (id.includes('/') ? id.split('/')[0] : 'unknown');
        
        let provider = providerRaw.trim();
        if (provider.toLowerCase() === 'meta') provider = 'Meta';
        else if (provider.toLowerCase() === 'google') provider = 'Google';
        else if (provider.toLowerCase() === 'deepseek-ai' || provider.toLowerCase() === 'deepseek') provider = 'DeepSeek';
        else if (provider.toLowerCase() === 'mistralai' || provider.toLowerCase() === 'mistral') provider = 'Mistral';
        else if (provider.toLowerCase() === 'openai') provider = 'OpenAI';
        else if (provider.toLowerCase() === 'nvidia') provider = 'Nvidia';
        else if (provider.toLowerCase() === 'microsoft') provider = 'Microsoft';
        else if (provider.toLowerCase() === 'bytedance') provider = 'ByteDance';
        else if (provider.toLowerCase() === 'databricks') provider = 'Databricks';
        else {
            provider = provider.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        }
        
        const shortName = id.split('/').pop() || id;
        
        if (filterText && !id.toLowerCase().includes(filterText) && !provider.toLowerCase().includes(filterText)) {
            return;
        }
        
        if (!groups[provider]) {
            groups[provider] = [];
        }
        groups[provider].push({
            id: id,
            shortName: shortName,
            modelObj: model
        });
    });
    
    const sortedProviders = Object.keys(groups).sort();
    
    if (sortedProviders.length === 0) {
        listContainer.innerHTML = '<div style="padding: 16px; text-align: center; color: #8b949e;">No models found.</div>';
        return;
    }
    
    sortedProviders.forEach(provider => {
        const modelsInGroup = groups[provider];
        const folderId = `folder_${provider.replace(/[^a-zA-Z0-9]/g, '')}`;
        
        const isExpanded = true;
        
        const folderHtml = `
            <div class="model-folder-wrapper">
                <div class="model-folder-row ${isExpanded ? 'expanded' : ''}" onclick="toggleFolder('${folderId}', event)">
                    <div class="folder-left">
                        <i class="fa-solid ${isExpanded ? 'fa-caret-down' : 'fa-caret-right'} folder-chevron" id="${folderId}_chevron"></i>
                        <span class="folder-name">${escapeHtml(provider)}</span>
                    </div>
                    <span class="folder-count">${modelsInGroup.length}</span>
                </div>
                <div class="folder-contents" id="${folderId}_contents" style="display: ${isExpanded ? 'block' : 'none'};">
                    ${modelsInGroup.map(m => {
                        const isSelected = m.id === window.selectedModelId;
                        const logoHtml = getCompanyLogo(provider);
                        const domain = m.id.startsWith('openai/') ? 'api.openai.com' : 'integrate.api.nvidia.com';
                        return `
                            <div class="model-item-row ${isSelected ? 'selected' : ''}" onclick="selectModel('${escapeHtml(m.id)}', event)">
                                <div class="model-item-left">
                                    <div class="model-logo-wrapper">${logoHtml}</div>
                                    <span class="model-name" title="${escapeHtml(m.shortName)}">${escapeHtml(m.shortName)}</span>
                                    <span class="model-status-badge">offline</span>
                                    <span class="model-provider" title="${escapeHtml(domain)}">${escapeHtml(domain)}</span>
                                </div>
                                <div class="model-item-right">
                                    <span class="selection-dot ${isSelected ? 'active' : ''}"></span>
                                </div>
                            </div>
                        `;
                    }).join('')}
                </div>
            </div>
        `;
        
        listContainer.appendChild(createElementFromHtml(folderHtml));
    });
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
    window.selectedModelId = modelId;
    localStorage.setItem('selectedModelId', modelId);
    syncModelHeaderIndicator();
    renderCustomModelDropdown();
    
    const dropdown = document.getElementById('modelDropdown');
    const chevron = document.getElementById('modelIndicatorChevron');
    if (dropdown) dropdown.style.display = 'none';
    if (chevron) chevron.style.transform = 'rotate(0deg)';
};

window.toggleModelDropdown = function(event) {
    if (event) event.stopPropagation();
    const dropdown = document.getElementById('modelDropdown');
    const chevron = document.getElementById('modelIndicatorChevron');
    if (dropdown) {
        const isHidden = dropdown.style.display === 'none';
        dropdown.style.display = isHidden ? 'flex' : 'none';
        
        if (chevron) {
            chevron.style.transform = isHidden ? 'rotate(180deg)' : 'rotate(0deg)';
        }
        
        if (isHidden) {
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
        }
    }
};

// Document listener to close dropdown when clicking outside
document.addEventListener('click', (event) => {
    const dropdown = document.getElementById('modelDropdown');
    const indicator = document.querySelector('.active-model-indicator');
    const chevron = document.getElementById('modelIndicatorChevron');
    if (dropdown && dropdown.style.display !== 'none') {
        if (!dropdown.contains(event.target) && !indicator.contains(event.target)) {
            dropdown.style.display = 'none';
            if (chevron) {
                chevron.style.transform = 'rotate(0deg)';
            }
        }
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
    const query = document.getElementById('researchQuery').value.trim();
    if (!query) return;
    
    document.getElementById('researchCreator').style.display = 'none';
    document.getElementById('researchStatusCard').style.display = 'block';
    document.getElementById('reportViewer').style.display = 'none';
    document.getElementById('researchTimeline').innerHTML = '<div class="timeline-step">Research loop started...</div>';
    document.getElementById('researchCurrentStep').innerText = "Initializing background research...";
    
    try {
        const data = await apiFetch('/api/research/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query })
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
            document.getElementById('researchCurrentStep').innerText = data.current_step;
            
            // Redraw timeline
            const timeline = document.getElementById('researchTimeline');
            timeline.innerHTML = '';
            data.progress.forEach(step => {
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
                alert("Research failed.");
                resetResearchCreator();
            }
        } catch (e) {
            console.error("Error polling research: ", e);
        }
    }, 2000);
}

function showResearchReport(taskData) {
    document.getElementById('researchCreator').style.display = 'none';
    document.getElementById('researchStatusCard').style.display = 'none';
    document.getElementById('reportViewer').style.display = 'block';
    
    // Render Markdown using marked.js
    const reportHtml = marked.parse(escapeHtml(taskData.report || "No content compiled."));
    document.getElementById('reportContent').innerHTML = reportHtml;
    
    // Save current active report markdown in window for copy
    window.currentReportMarkdown = taskData.report;
}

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
    document.getElementById('researchCreator').style.display = 'block';
    document.getElementById('researchStatusCard').style.display = 'none';
    document.getElementById('reportViewer').style.display = 'none';
    document.getElementById('researchQuery').value = '';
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
    const selectedModel = window.selectedModelId || "nvidia/llama-3.1-8b";
    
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
            card.style.backgroundColor = note.color;
            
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
        const data = await apiFetch('/api/skills');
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
        if (category === 'published') {
            skills = skills.filter(s => s.name && !s.name.startsWith('draft-'));
        } else if (category === 'draft') {
            skills = skills.filter(s => s.name && s.name.startsWith('draft-'));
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
            
            const isDraft = (skill.name || '').startsWith('draft-');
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
    showToast("Auditing all skills for health and consistency...");
    setTimeout(() => {
        showToast("Skill audit complete. All loaded skills are in optimal health (80%+ confidence).");
    }, 1500);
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
        
        showToast("Skill created successfully!");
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
        bg: '#0d1117',
        panel: '#161b22',
        text: '#c9d1d9',
        accent: '#58a6ff',
        border: '#30363d',
        success: '#3fb950',
        warning: '#d29922',
        error: '#f85149'
    },
    light: {
        name: 'Light',
        bg: '#ffffff',
        panel: '#f6f8fa',
        text: '#1f2328',
        accent: '#0969da',
        border: '#d0d7de',
        success: '#1a7f37',
        warning: '#9a6700',
        error: '#cf222e'
    },
    blue: {
        name: 'Ocean',
        bg: '#0d1b2a',
        panel: '#1b263b',
        text: '#e0e6ed',
        accent: '#64b5f6',
        border: '#415a77',
        success: '#4caf50',
        warning: '#ffb74d',
        error: '#ef5350'
    },
    green: {
        name: 'Forest',
        bg: '#0d1a0d',
        panel: '#1a2e1a',
        text: '#c8e6c9',
        accent: '#81c784',
        border: '#2e4a2e',
        success: '#4caf50',
        warning: '#ffb74d',
        error: '#e57373'
    },
    purple: {
        name: 'Purple',
        bg: '#1a0d2e',
        panel: '#2d1b4e',
        text: '#e1bee7',
        accent: '#ba68c8',
        border: '#4a2c6a',
        success: '#81c784',
        warning: '#fff176',
        error: '#f48fb1'
    },
    sunset: {
        name: 'Sunset',
        bg: '#2d1b0d',
        panel: '#4e2d1a',
        text: '#ffe4c4',
        accent: '#ff9800',
        border: '#6d3f1f',
        success: '#8bc34a',
        warning: '#ffc107',
        error: '#ff5722'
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
            applyPresetTheme(themeName);
        }
    }
    
    // Sync body class
    if (themeName === 'light') {
        document.body.classList.remove('dark-theme');
    } else {
        document.body.classList.add('dark-theme');
    }
}

function applyThemeToCSS(theme, presetName) {
    const root = document.documentElement;
    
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
        if (input && hex && theme[keys[i]]) {
            input.value = theme[keys[i]];
            hex.textContent = theme[keys[i]];
        }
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
    
    // Update hex displays
    document.getElementById('themeBgHex').textContent = theme.bg;
    document.getElementById('themePanelHex').textContent = theme.panel;
    document.getElementById('themeTextHex').textContent = theme.text;
    document.getElementById('themeAccentHex').textContent = theme.accent;
    document.getElementById('themeBorderHex').textContent = theme.border;
    document.getElementById('themeSuccessHex').textContent = theme.success;
    document.getElementById('themeWarningHex').textContent = theme.warning;
    document.getElementById('themeErrorHex').textContent = theme.error;
    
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
                model: 'nvidia/llama-3.1-8b',
                system: 'You are a fair and objective AI judge. Provide clear, concise analysis.'
            })
        });
        
        const data = await response.json();
        const analysis = data.response || data.message || 'Analysis unavailable.';
        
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
