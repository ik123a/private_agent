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
    
    // Update details panel
    const detailsWorkspacePath = document.getElementById('detailsWorkspacePath');
    if (detailsWorkspacePath) {
        detailsWorkspacePath.innerText = relativePath.substring(0, relativePath.lastIndexOf('/')) || folderName;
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

const metaLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M6.897 4h-.024l-.031 2.615h.022c1.715 0 3.046 1.357 5.94 6.246l.175.297.012.02 1.62-2.438-.012-.019a48.763 48.763 0 00-1.098-1.716 28.01 28.01 0 00-1.175-1.629C10.413 4.932 8.812 4 6.896 4z" fill="url(#meta_gradient-a)" /> <path d="M6.873 4C4.95 4.01 3.247 5.258 2.02 7.17a4.352 4.352 0 00-.01.017l2.254 1.231.011-.017c.718-1.083 1.61-1.774 2.568-1.785h.021L6.896 4h-.023z" fill="url(#meta_gradient-b)" /> <path d="M2.019 7.17l-.011.017C1.2 8.447.598 9.995.274 11.664l-.005.022 2.534.6.004-.022c.27-1.467.786-2.828 1.456-3.845l.011-.017L2.02 7.17z" fill="url(#meta_gradient-c)" /> <path d="M2.807 12.264l-2.533-.6-.005.022c-.177.918-.267 1.851-.269 2.786v.023l2.598.233v-.023a12.591 12.591 0 01.21-2.44z" fill="url(#meta_gradient-d)" /> <path d="M2.677 15.537a5.462 5.462 0 01-.079-.813v-.022L0 14.468v.024a8.89 8.89 0 00.146 1.652l2.535-.585a4.106 4.106 0 01-.004-.022z" fill="url(#meta_gradient-e)" /> <path d="M3.27 16.89c-.284-.31-.484-.756-.589-1.328l-.004-.021-2.535.585.004.021c.192 1.01.568 1.85 1.106 2.487l.014.017 2.018-1.745a2.106 2.106 0 01-.015-.016z" fill="url(#meta_gradient-f)" /> <path d="M10.78 9.654c-1.528 2.35-2.454 3.825-2.454 3.825-2.035 3.2-2.739 3.917-3.871 3.917a1.545 1.545 0 01-1.186-.508l-2.017 1.744.014.017C2.01 19.518 3.058 20 4.356 20c1.963 0 3.374-.928 5.884-5.33l1.766-3.13a41.283 41.283 0 00-1.227-1.886z" fill="#0082FB" /> <path d="M13.502 5.946l-.016.016c-.4.43-.786.908-1.16 1.416.378.483.768 1.024 1.175 1.63.48-.743.928-1.345 1.367-1.807l.016-.016-1.382-1.24z" fill="url(#meta_gradient-g)" /> <path d="M20.918 5.713C19.853 4.633 18.583 4 17.225 4c-1.432 0-2.637.787-3.723 1.944l-.016.016 1.382 1.24.016-.017c.715-.747 1.408-1.12 2.176-1.12.826 0 1.6.39 2.27 1.075l.015.016 1.589-1.425-.016-.016z" fill="#0082FB" /> <path d="M23.998 14.125c-.06-3.467-1.27-6.566-3.064-8.396l-.016-.016-1.588 1.424.015.016c1.35 1.392 2.277 3.98 2.361 6.971v.023h2.292v-.022z" fill="url(#meta_gradient-h)" /> <path d="M23.998 14.15v-.023h-2.292v.022c.004.14.006.282.006.424 0 .815-.121 1.474-.368 1.95l-.011.022 1.708 1.782.013-.02c.62-.96.946-2.293.946-3.91 0-.083 0-.165-.002-.247z" fill="url(#meta_gradient-i)" /> <path d="M21.344 16.52l-.011.02c-.214.402-.519.67-.917.787l.778 2.462a3.493 3.493 0 00.438-.182 3.558 3.558 0 001.366-1.218l.044-.065.012-.02-1.71-1.784z" fill="url(#meta_gradient-j)" /> <path d="M19.92 17.393c-.262 0-.492-.039-.718-.14l-.798 2.522c.449.153.927.222 1.46.222.492 0 .943-.073 1.352-.215l-.78-2.462c-.167.05-.341.075-.517.073z" fill="url(#meta_gradient-k)" /> <path d="M18.323 16.534l-.014-.017-1.836 1.914.016.017c.637.682 1.246 1.105 1.937 1.337l.797-2.52c-.291-.125-.573-.353-.9-.731z" fill="url(#meta_gradient-l)" /> <path d="M18.309 16.515c-.55-.642-1.232-1.712-2.303-3.44l-1.396-2.336-.011-.02-1.62 2.438.012.02.989 1.668c.959 1.61 1.74 2.774 2.493 3.585l.016.016 1.834-1.914a2.353 2.353 0 01-.014-.017z" fill="url(#meta_gradient-m)" /> <defs> <linearGradient id="meta_gradient-a" x1="75.897%" x2="26.312%" y1="89.199%" y2="12.194%"> <stop offset=".06%" stopColor="#0867DF" /> <stop offset="45.39%" stopColor="#0668E1" /> <stop offset="85.91%" stopColor="#0064E0" /> </linearGradient> <linearGradient id="meta_gradient-b" x1="21.67%" x2="97.068%" y1="75.874%" y2="23.985%"> <stop offset="13.23%" stopColor="#0064DF" /> <stop offset="99.88%" stopColor="#0064E0" /> </linearGradient> <linearGradient id="meta_gradient-c" x1="38.263%" x2="60.895%" y1="89.127%" y2="16.131%"> <stop offset="1.47%" stopColor="#0072EC" /> <stop offset="68.81%" stopColor="#0064DF" /> </linearGradient> <linearGradient id="meta_gradient-d" x1="47.032%" x2="52.15%" y1="90.19%" y2="15.745%"> <stop offset="7.31%" stopColor="#007CF6" /> <stop offset="99.43%" stopColor="#0072EC" /> </linearGradient> <linearGradient id="meta_gradient-e" x1="52.155%" x2="47.591%" y1="58.301%" y2="37.004%"> <stop offset="7.31%" stopColor="#007FF9" /> <stop offset="100%" stopColor="#007CF6" /> </linearGradient> <linearGradient id="meta_gradient-f" x1="37.689%" x2="61.961%" y1="12.502%" y2="63.624%"> <stop offset="7.31%" stopColor="#007FF9" /> <stop offset="100%" stopColor="#0082FB" /> </linearGradient> <linearGradient id="meta_gradient-g" x1="34.808%" x2="62.313%" y1="68.859%" y2="23.174%"> <stop offset="27.99%" stopColor="#007FF8" /> <stop offset="91.41%" stopColor="#0082FB" /> </linearGradient> <linearGradient id="meta_gradient-h" x1="43.762%" x2="57.602%" y1="6.235%" y2="98.514%"> <stop offset="0%" stopColor="#0082FB" /> <stop offset="99.95%" stopColor="#0081FA" /> </linearGradient> <linearGradient id="meta_gradient-i" x1="60.055%" x2="39.88%" y1="4.661%" y2="69.077%"> <stop offset="6.19%" stopColor="#0081FA" /> <stop offset="100%" stopColor="#0080F9" /> </linearGradient> <linearGradient id="meta_gradient-j" x1="30.282%" x2="61.081%" y1="59.32%" y2="33.244%"> <stop offset="0%" stopColor="#027AF3" /> <stop offset="100%" stopColor="#0080F9" /> </linearGradient> <linearGradient id="meta_gradient-k" x1="20.433%" x2="82.112%" y1="50.001%" y2="50.001%"> <stop offset="0%" stopColor="#0377EF" /> <stop offset="99.94%" stopColor="#0279F1" /> </linearGradient> <linearGradient id="meta_gradient-l" x1="40.303%" x2="72.394%" y1="35.298%" y2="57.811%"> <stop offset=".19%" stopColor="#0471E9" /> <stop offset="100%" stopColor="#0377EF" /> </linearGradient> <linearGradient id="meta_gradient-m" x1="32.254%" x2="68.003%" y1="19.719%" y2="84.908%"> <stop offset="27.65%" stopColor="#0867DF" /> <stop offset="100%" stopColor="#0471E9" /> </linearGradient> </defs> </svg>`;
const googleLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M20.616 10.835a14.147 14.147 0 01-4.45-3.001 14.111 14.111 0 01-3.678-6.452.503.503 0 00-.975 0 14.134 14.134 0 01-3.679 6.452 14.155 14.155 0 01-4.45 3.001c-.65.28-1.318.505-2.002.678a.502.502 0 000 .975c.684.172 1.35.397 2.002.677a14.147 14.147 0 014.45 3.001 14.112 14.112 0 013.679 6.453.502.502 0 00.975 0c.172-.685.397-1.351.677-2.003a14.145 14.145 0 013.001-4.45 14.113 14.113 0 016.453-3.678.503.503 0 000-.975 13.245 13.245 0 01-2.003-.678z" fill="#3186FF" /> <path d="M20.616 10.835a14.147 14.147 0 01-4.45-3.001 14.111 14.111 0 01-3.678-6.452.503.503 0 00-.975 0 14.134 14.134 0 01-3.679 6.452 14.155 14.155 0 01-4.45 3.001c-.65.28-1.318.505-2.002.678a.502.502 0 000 .975c.684.172 1.35.397 2.002.677a14.147 14.147 0 014.45 3.001 14.112 14.112 0 013.679 6.453.502.502 0 00.975 0c.172-.685.397-1.351.677-2.003a14.145 14.145 0 013.001-4.45 14.113 14.113 0 016.453-3.678.503.503 0 000-.975 13.245 13.245 0 01-2.003-.678z" fill="url(#gemini-a)" /> <path d="M20.616 10.835a14.147 14.147 0 01-4.45-3.001 14.111 14.111 0 01-3.678-6.452.503.503 0 00-.975 0 14.134 14.134 0 01-3.679 6.452 14.155 14.155 0 01-4.45 3.001c-.65.28-1.318.505-2.002.678a.502.502 0 000 .975c.684.172 1.35.397 2.002.677a14.147 14.147 0 014.45 3.001 14.112 14.112 0 013.679 6.453.502.502 0 00.975 0c.172-.685.397-1.351.677-2.003a14.145 14.145 0 013.001-4.45 14.113 14.113 0 016.453-3.678.503.503 0 000-.975 13.245 13.245 0 01-2.003-.678z" fill="url(#gemini-b)" /> <path d="M20.616 10.835a14.147 14.147 0 01-4.45-3.001 14.111 14.111 0 01-3.678-6.452.503.503 0 00-.975 0 14.134 14.134 0 01-3.679 6.452 14.155 14.155 0 01-4.45 3.001c-.65.28-1.318.505-2.002.678a.502.502 0 000 .975c.684.172 1.35.397 2.002.677a14.147 14.147 0 014.45 3.001 14.112 14.112 0 013.679 6.453.502.502 0 00.975 0c.172-.685.397-1.351.677-2.003a14.145 14.145 0 013.001-4.45 14.113 14.113 0 016.453-3.678.503.503 0 000-.975 13.245 13.245 0 01-2.003-.678z" fill="url(#gemini-c)" /> <defs> <linearGradient gradientUnits="userSpaceOnUse" id="gemini-a" x1="7" x2="11" y1="15.5" y2="12"> <stop stopColor="#08B962" /> <stop offset="1" stopColor="#08B962" stopOpacity="0" /> </linearGradient> <linearGradient gradientUnits="userSpaceOnUse" id="gemini-b" x1="8" x2="11.5" y1="5.5" y2="11"> <stop stopColor="#F94543" /> <stop offset="1" stopColor="#F94543" stopOpacity="0" /> </linearGradient> <linearGradient gradientUnits="userSpaceOnUse" id="gemini-c" x1="3.5" x2="17.5" y1="13.5" y2="12" > <stop stopColor="#FABC12" /> <stop offset=".46" stopColor="#FABC12" stopOpacity="0" /> </linearGradient> </defs> </svg>`;
const nvidiaLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M10.212 8.976V7.62c.127-.01.256-.017.388-.021 3.596-.117 5.957 3.184 5.957 3.184s-2.548 3.647-5.282 3.647a3.227 3.227 0 01-1.063-.175v-4.109c1.4.174 1.681.812 2.523 2.258l1.873-1.627a4.905 4.905 0 00-3.67-1.846 6.594 6.594 0 00-.729.044m0-4.476v2.025c.13-.01.259-.019.388-.024 5.002-.174 8.261 4.226 8.261 4.226s-3.743 4.69-7.643 4.69c-.338 0-.675-.031-1.007-.092v1.25c.278.038.558.057.838.057 3.629 0 6.253-1.91 8.794-4.169.421.347 2.146 1.193 2.501 1.564-2.416 2.083-8.048 3.763-11.24 3.763-.308 0-.603-.02-.894-.048V19.5H24v-15H10.21zm0 9.756v1.068c-3.356-.616-4.287-4.21-4.287-4.21a7.173 7.173 0 014.287-2.138v1.172h-.005a3.182 3.182 0 00-2.502 1.178s.615 2.276 2.507 2.931m-5.961-3.3c1.436-1.935 3.604-3.148 5.961-3.336V6.523C5.81 6.887 2 10.723 2 10.723s2.158 6.427 8.21 7.015v-1.166C5.77 16 4.25 10.958 4.25 10.958h-.002z" fill="#74B71B" fill-rule="nonzero" /> </svg>`;
const openaiLogo = `<?xml version="1.0" encoding="UTF-8"?><svg id="logosandtypes_com" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 150"><defs><style>.cls-1{fill:none;}</style></defs><g id="Layer_3"><path id="Layer_3-2" class="cls-1" d="M0,0H150V150H0V0Z"/></g><path d="M132.17,62.55c3.02-9.09,1.97-19.04-2.87-27.3-7.28-12.67-21.91-19.19-36.19-16.12-12.45-13.85-33.77-14.98-47.62-2.53-4.4,3.95-7.67,8.99-9.51,14.61-9.38,1.92-17.48,7.8-22.23,16.12-7.36,12.65-5.69,28.61,4.13,39.46-3.03,9.09-1.99,19.04,2.84,27.3,7.29,12.67,21.93,19.19,36.22,16.12,6.36,7.16,15.49,11.23,25.07,11.18,14.64,.01,27.62-9.44,32.09-23.38,9.38-1.93,17.48-7.8,22.23-16.12,7.27-12.63,5.59-28.5-4.16-39.33Zm-50.16,70.1c-5.85,0-11.51-2.04-15.99-5.79l.79-.45,26.57-15.34c1.35-.79,2.17-2.23,2.18-3.79v-37.46l11.23,6.5c.11,.06,.19,.16,.21,.29v31.04c-.03,13.79-11.2,24.96-24.99,24.99Zm-53.71-22.94c-2.93-5.06-3.98-10.99-2.97-16.76l.79,.47,26.59,15.34c1.34,.79,3,.79,4.34,0l32.49-18.73v12.97c0,.14-.07,.26-.18,.34l-26.91,15.52c-11.96,6.89-27.24,2.79-34.14-9.15Zm-7-57.87c2.95-5.09,7.61-8.98,13.15-10.97v31.57c-.02,1.55,.81,2.99,2.16,3.76l32.33,18.65-11.23,6.5c-.12,.07-.27,.07-.39,0l-26.86-15.49c-11.93-6.92-16.03-22.18-9.15-34.14v.13Zm92.28,21.44l-32.43-18.83,11.21-6.47c.12-.07,.27-.07,.39,0l26.86,15.52c11.95,6.9,16.05,22.18,9.15,34.13-2.9,5.03-7.47,8.9-12.92,10.93v-31.57c-.05-1.55-.91-2.96-2.26-3.71Zm11.18-16.81l-.79-.47-26.54-15.47c-1.35-.79-3.02-.79-4.37,0l-32.46,18.73v-12.97c-.01-.13,.05-.27,.16-.34l26.86-15.49c11.97-6.9,27.27-2.78,34.16,9.19,2.91,5.06,3.97,10.97,2.98,16.72v.11Zm-70.29,22.99l-11.23-6.47c-.11-.07-.19-.18-.21-.32v-30.96c.02-13.82,11.23-25,25.05-24.98,5.83,0,11.48,2.05,15.96,5.78l-.79,.45-26.57,15.34c-1.35,.79-2.17,2.23-2.18,3.79l-.03,37.38Zm6.1-13.15l14.47-8.34,14.49,8.34v16.68l-14.44,8.34-14.49-8.34-.03-16.68Z"/></svg>`;
const deepseekLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M23.748 4.482c-.254-.124-.364.113-.512.234-.051.039-.094.09-.137.136-.372.397-.806.657-1.373.626-.829-.046-1.537.214-2.163.848-.133-.782-.575-1.248-1.247-1.548-.352-.156-.708-.311-.955-.65-.172-.241-.219-.51-.305-.774-.055-.16-.11-.323-.293-.35-.2-.031-.278.136-.356.276-.313.572-.434 1.202-.422 1.84.027 1.436.633 2.58 1.838 3.393.137.093.172.187.129.323-.082.28-.18.552-.266.833-.055.179-.137.217-.329.14a5.526 5.526 0 01-1.736-1.18c-.857-.828-1.631-1.742-2.597-2.458a11.365 11.365 0 00-.689-.471c-.985-.957.13-1.743.388-1.836.27-.098.093-.432-.779-.428-.872.004-1.67.295-2.687.684a3.055 3.055 0 01-.465.137 9.597 9.597 0 00-2.883-.102c-1.885.21-3.39 1.102-4.497 2.623C.082 8.606-.231 10.684.152 12.85c.403 2.284 1.569 4.175 3.36 5.653 1.858 1.533 3.997 2.284 6.438 2.14 1.482-.085 3.133-.284 4.994-1.86.47.234.962.327 1.78.397.63.059 1.236-.03 1.705-.128.735-.156.684-.837.419-.961-2.155-1.004-1.682-.595-2.113-.926 1.096-1.296 2.746-2.642 3.392-7.003.05-.347.007-.565 0-.845-.004-.17.035-.237.23-.256a4.173 4.173 0 001.545-.475c1.396-.763 1.96-2.015 2.093-3.517.02-.23-.004-.467-.247-.588zM11.581 18c-2.089-1.642-3.102-2.183-3.52-2.16-.392.024-.321.471-.235.763.09.288.207.486.371.739.114.167.192.416-.113.603-.673.416-1.842-.14-1.897-.167-1.361-.802-2.5-1.86-3.301-3.307-.774-1.393-1.224-2.887-1.298-4.482-.02-.386.093-.522.477-.592a4.696 4.696 0 011.529-.039c2.132.312 3.946 1.265 5.468 2.774.868.86 1.525 1.887 2.202 2.891.72 1.066 1.494 2.082 2.48 2.914.348.292.625.514.891.677-.802.09-2.14.11-3.054-.614zm1-6.44a.306.306 0 01.415-.287.302.302 0 01.2.288.306.306 0 01-.31.307.303.303 0 01-.304-.308zm3.11 1.596c-.2.081-.399.151-.59.16a1.245 1.245 0 01-.798-.254c-.274-.23-.47-.358-.552-.758a1.73 1.73 0 01.016-.588c.07-.327-.008-.537-.239-.727-.187-.156-.426-.199-.688-.199a.559.559 0 01-.254-.078c-.11-.054-.2-.19-.114-.358.028-.054.16-.186.192-.21.356-.202.767-.136 1.146.016.352.144.618.408 1.001.782.391.451.462.576.685.914.176.265.336.537.445.848.067.195-.019.354-.25.452z" fill="#4D6BFE" /> </svg>`;
const mistralLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M3.428 3.4h3.429v3.428H3.428V3.4zm13.714 0h3.43v3.428h-3.43V3.4z" fill="gold" /> <path d="M3.428 6.828h6.857v3.429H3.429V6.828zm10.286 0h6.857v3.429h-6.857V6.828z" fill="#FFAF00" /> <path d="M3.428 10.258h17.144v3.428H3.428v-3.428z" fill="#FF8205" /> <path d="M3.428 13.686h3.429v3.428H3.428v-3.428zm6.858 0h3.429v3.428h-3.429v-3.428zm6.856 0h3.43v3.428h-3.43v-3.428z" fill="#FA500F" /> <path d="M0 17.114h10.286v3.429H0v-3.429zm13.714 0H24v3.429H13.714v-3.429z" fill="#E10500" /> </svg>`;
const microsoftLogo = `<svg viewBox="0 0 23 23" width="16" height="16"><rect x="0" y="0" width="11" height="11" fill="#F25022"/><rect x="12" y="0" width="11" height="11" fill="#7FBA00"/><rect x="0" y="12" width="11" height="11" fill="#00A4EF"/><rect x="12" y="12" width="11" height="11" fill="#FFB900"/></svg>`;
const anthropicLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M4.709 15.955l4.72-2.647.08-.23-.08-.128H9.2l-.79-.048-2.698-.073-2.339-.097-2.266-.122-.571-.121L0 11.784l.055-.352.48-.321.686.06 1.52.103 2.278.158 1.652.097 2.449.255h.389l.055-.157-.134-.098-.103-.097-2.358-1.596-2.552-1.688-1.336-.972-.724-.491-.364-.462-.158-1.008.656-.722.881.06.225.061.893.686 1.908 1.476 2.491 1.833.365.304.145-.103.019-.073-.164-.274-1.355-2.446-1.446-2.49-.644-1.032-.17-.619a2.97 2.97 0 01-.104-.729L6.283.134 6.696 0l.996.134.42.364.62 1.414 1.002 2.229 1.555 3.03.456.898.243.832.091.255h.158V9.01l.128-1.706.237-2.095.23-2.695.08-.76.376-.91.747-.492.584.28.48.685-.067.444-.286 1.851-.559 2.903-.364 1.942h.212l.243-.242.985-1.306 1.652-2.064.73-.82.85-.904.547-.431h1.033l.76 1.129-.34 1.166-1.064 1.347-.881 1.142-1.264 1.7-.79 1.36.073.11.188-.02 2.856-.606 1.543-.28 1.841-.315.833.388.091.395-.328.807-1.969.486-2.309.462-3.439.813-.042.03.049.061 1.549.146.662.036h1.622l3.02.225.79.522.474.638-.079.485-1.215.62-1.64-.389-3.829-.91-1.312-.329h-.182v.11l1.093 1.068 2.006 1.81 2.509 2.33.127.578-.322.455-.34-.049-2.205-1.657-.851-.747-1.926-1.62h-.128v.17l.444.649 2.345 3.521.122 1.08-.17.353-.608.213-.668-.122-1.374-1.925-1.415-2.167-1.143-1.943-.14.08-.674 7.254-.316.37-.729.28-.607-.461-.322-.747.322-1.476.389-1.924.315-1.53.286-1.9.17-.632-.012-.042-.14.018-1.434 1.967-2.18 2.945-1.726 1.845-.414.164-.717-.37.067-.662.401-.589 2.388-3.036 1.44-1.882.93-1.086-.006-.158h-.055L4.132 18.56l-1.13.146-.487-.456.061-.746.231-.243 1.908-1.312-.006.006z" fill="#D97757" fill-rule="nonzero" /> </svg>`;
const bytedanceLogo = `<svg viewBox="0 0 24 24" width="16" height="16"><g fill-rule="evenodd"><rect x="3" y="6" width="3.2" height="12" rx="1.6" fill="#3D5AFE" /><rect x="13.4" y="6" width="3.2" height="12" rx="1.6" fill="#3D5AFE" /><rect x="8.2" y="3" width="3.2" height="18" rx="1.6" fill="#00E676" /><rect x="18.6" y="9" width="3.2" height="9" rx="1.6" fill="#00E676" /></g></svg>`;
const databricksLogo = `<svg viewBox="0 0 24 24" width="16" height="16" fill="#FF3621"><path d="M12 3L2 19h5l5-9 5 9h5L12 3zm0 5.5l2.5 4.5h-5l2.5-4.5z"/></svg>`;
const ollamaLogo = `<svg fill="currentColor" fill-rule="evenodd" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M7.905 1.09c.216.085.411.225.588.41.295.306.544.744.734 1.263.191.522.315 1.1.362 1.68a5.054 5.054 0 012.049-.636l.051-.004c.87-.07 1.73.087 2.48.474.101.053.2.11.297.17.05-.569.172-1.134.36-1.644.19-.52.439-.957.733-1.264a1.67 1.67 0 01.589-.41c.257-.1.53-.118.796-.042.401.114.745.368 1.016.737.248.337.434.769.561 1.287.23.934.27 2.163.115 3.645l.053.04.026.019c.757.576 1.284 1.397 1.563 2.35.435 1.487.216 3.155-.534 4.088l-.018.021.002.003c.417.762.67 1.567.724 2.4l.002.03c.064 1.065-.2 2.137-.814 3.19l-.007.01.01.024c.472 1.157.62 2.322.438 3.486l-.006.039a.651.651 0 01-.747.536.648.648 0 01-.54-.742c.167-1.033.01-2.069-.48-3.123a.643.643 0 01.04-.617l.004-.006c.604-.924.854-1.83.8-2.72-.046-.779-.325-1.544-.8-2.273a.644.644 0 01.18-.886l.009-.006c.243-.159.467-.565.58-1.12a4.229 4.229 0 00-.095-1.974c-.205-.7-.58-1.284-1.105-1.683-.595-.454-1.383-.673-2.38-.61a.653.653 0 01-.632-.371c-.314-.665-.772-1.141-1.343-1.436a3.288 3.288 0 00-1.772-.332c-1.245.099-2.343.801-2.67 1.686a.652.652 0 01-.61.425c-1.067.002-1.893.252-2.497.703-.522.39-.878.935-1.066 1.588a4.07 4.07 0 00-.068 1.886c.112.558.331 1.02.582 1.269l.008.007c.212.207.257.53.109.785-.36.622-.629 1.549-.673 2.44-.05 1.018.186 1.902.719 2.536l.016.019a.643.643 0 01.095.69c-.576 1.236-.753 2.252-.562 3.052a.652.652 0 01-1.269.298c-.243-1.018-.078-2.184.473-3.498l.014-.035-.008-.012a4.339 4.339 0 01-.598-1.309l-.005-.019a5.764 5.764 0 01-.177-1.785c.044-.91.278-1.842.622-2.59l.012-.026-.002-.002c-.293-.418-.51-.953-.63-1.545l-.005-.024a5.352 5.352 0 01.093-2.49c.262-.915.777-1.701 1.536-2.269.06-.045.123-.09.186-.132-.159-1.493-.119-2.73.112-3.67.127-.518.314-.95.562-1.287.27-.368.614-.622 1.015-.737.266-.076.54-.059.797.042zm4.116 9.09c.936 0 1.8.313 2.446.855.63.527 1.005 1.235 1.005 1.94 0 .888-.406 1.58-1.133 2.022-.62.375-1.451.557-2.403.557-1.009 0-1.871-.259-2.493-.734-.617-.47-.963-1.13-.963-1.845 0-.707.398-1.417 1.056-1.946.668-.537 1.55-.849 2.485-.849zm0 .896a3.07 3.07 0 00-1.916.65c-.461.37-.722.835-.722 1.25 0 .428.21.829.61 1.134.455.347 1.124.548 1.943.548.799 0 1.473-.147 1.932-.426.463-.28.7-.686.7-1.257 0-.423-.246-.89-.683-1.256-.484-.405-1.14-.643-1.864-.643zm.662 1.21l.004.004c.12.151.095.37-.056.49l-.292.23v.446a.375.375 0 01-.376.373.375.375 0 01-.376-.373v-.46l-.271-.218a.347.347 0 01-.052-.49.353.353 0 01.494-.051l.215.172.22-.174a.353.353 0 01.49.051zm-5.04-1.919c.478 0 .867.39.867.871a.87.87 0 01-.868.871.87.87 0 01-.867-.87.87.87 0 01.867-.872zm8.706 0c.48 0 .868.39.868.871a.87.87 0 01-.868.871.87.87 0 01-.867-.87.87.87 0 01.867-.872zM7.44 2.3l-.003.002a.659.659 0 00-.285.238l-.005.006c-.138.189-.258.467-.348.832-.17.692-.216 1.631-.124 2.782.43-.128.899-.208 1.404-.237l.01-.001.019-.034c.046-.082.095-.161.148-.239.123-.771.022-1.692-.253-2.444-.134-.364-.297-.65-.453-.813a.628.628 0 00-.107-.09L7.44 2.3zm9.174.04l-.002.001a.628.628 0 00-.107.09c-.156.163-.32.45-.453.814-.29.794-.387 1.776-.23 2.572l.058.097.008.014h.03a5.184 5.184 0 011.466.212c.086-1.124.038-2.043-.128-2.722-.09-.365-.21-.643-.349-.832l-.004-.006a.659.659 0 00-.285-.239h-.004z" /> </svg>`;
const groqLogo = `<svg xmlns="http://www.w3.org/2000/svg" aria-label="groq logo" role="img" width="24" height="24" fill="none" class="fill-foreground"><path fill="#F55036" d="M24 12c0 6.627-5.373 12-12 12S0 18.627 0 12 5.373 0 12 0s12 5.373 12 12Z"></path><path fill="#fff" d="M12.002 6a4.118 4.118 0 0 0-4.118 4.108 4.118 4.118 0 0 0 4.118 4.109h1.354v-1.541h-1.354a2.574 2.574 0 0 1-2.574-2.568 2.574 2.574 0 0 1 2.574-2.568c1.42 0 2.58 1.152 2.58 2.568v3.784a2.58 2.58 0 0 1-2.555 2.567 2.558 2.558 0 0 1-1.791-.752l-1.092 1.09a4.095 4.095 0 0 0 2.855 1.202l.028.001h.029a4.118 4.118 0 0 0 4.061-4.09l.002-3.903A4.119 4.119 0 0 0 12.002 6Z"></path></svg>`;
const grokLogo = `<svg fill="currentColor" fill-rule="evenodd" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path d="M9.27 15.29l7.978-5.897c.391-.29.95-.177 1.137.272.98 2.369.542 5.215-1.41 7.169-1.951 1.954-4.667 2.382-7.149 1.406l-2.711 1.257c3.889 2.661 8.611 2.003 11.562-.953 2.341-2.344 3.066-5.539 2.388-8.42l.006.007c-.983-4.232.242-5.924 2.75-9.383.06-.082.12-.164.179-.248l-3.301 3.305v-.01L9.267 15.292M7.623 16.723c-2.792-2.67-2.31-6.801.071-9.184 1.761-1.763 4.647-2.483 7.166-1.425l2.705-1.25a7.808 7.808 0 00-1.829-1A8.975 8.975 0 005.984 5.83c-2.533 2.536-3.33 6.436-1.962 9.764 1.022 2.487-.653 4.246-2.34 6.022-.599.63-1.199 1.259-1.682 1.925l7.62-6.815" /> </svg>`;
const cohereLogo = `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="16" height="16"> <path clip-rule="evenodd" d="M8.128 14.099c.592 0 1.77-.033 3.398-.703 1.897-.781 5.672-2.2 8.395-3.656 1.905-1.018 2.74-2.366 2.74-4.18A4.56 4.56 0 0018.1 1H7.549A6.55 6.55 0 001 7.55c0 3.617 2.745 6.549 7.128 6.549z" fill="#39594D" fill-rule="evenodd" /> <path clip-rule="evenodd" d="M9.912 18.61a4.387 4.387 0 012.705-4.052l3.323-1.38c3.361-1.394 7.06 1.076 7.06 4.715a5.104 5.104 0 01-5.105 5.104l-3.597-.001a4.386 4.386 0 01-4.386-4.387z" fill="#D18EE2" fill-rule="evenodd" /> <path d="M4.776 14.962A3.775 3.775 0 001 18.738v.489a3.776 3.776 0 007.551 0v-.49a3.775 3.775 0 00-3.775-3.775z" fill="#FF7759" /> </svg>`;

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
    const p = (provider || 'unknown').toLowerCase().trim();
    if (p.includes('meta')) return '#58a6ff'; // Accent blue
    if (p.includes('google') || p.includes('gemma')) return '#38bdf8'; // Light blue
    if (p.includes('nvidia') || p.includes('nv-')) return '#76B900'; // Nvidia Green
    if (p.includes('openai') || p.includes('gpt')) return '#10a37f'; // OpenAI Green
    if (p.includes('deepseek')) return '#3D5AFE';
    if (p.includes('mistral')) return '#FF5722';
    if (p.includes('microsoft')) return '#00A4EF';
    if (p.includes('anthropic') || p.includes('claude')) return '#CC9966';
    if (p.includes('bytedance')) return '#00E676';
    if (p.includes('databricks')) return '#FF3621';
    if (p.includes('ollama')) return '#ECECF1';
    if (p.includes('groq')) return '#F55036';
    if (p.includes('grok') || p.includes('xai')) return '#FFFFFF';
    if (p.includes('cohere')) return '#0c8464';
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
    if (p.includes('ollama')) return ollamaLogo;
    if (p.includes('groq')) return groqLogo;
    if (p.includes('grok') || p.includes('xai')) return grokLogo;
    if (p.includes('cohere')) return cohereLogo;
    
    // Default bullet dot
    const color = getProviderColor(p);
    return `<span style="color: ${color}; font-size: 0.85rem; margin-right: 4px;">●</span>`;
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
                        <img src="${data.relative_url}" style="max-width:100%; max-height:480px; border-radius:12px; box-shadow:0 8px 32px rgba(0,0,0,0.5); display:block;" alt="${escapeHtml(data.prompt)}">
                        <div style="margin-top:12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
                            <span style="font-size:11.5px; opacity:0.7;"><i class="fa-solid fa-circle-check" style="color:#10b981;"></i> Saved to Desktop: <code>${escapeHtml(data.filename)}</code></span>
                            <a href="${data.relative_url}" download="${data.filename}" class="btn-primary" style="padding:5px 14px; font-size:12px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; border-radius:6px;"><i class="fa-solid fa-download"></i> Download PNG</a>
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
                        <video controls autoplay loop src="${data.relative_url}" style="max-width:100%; max-height:480px; border-radius:12px; box-shadow:0 8px 32px rgba(0,0,0,0.5); display:block;"></video>
                        <div style="margin-top:12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
                            <span style="font-size:11.5px; opacity:0.7;"><i class="fa-solid fa-circle-check" style="color:#06b6d4;"></i> Saved to Desktop: <code>${escapeHtml(data.filename)}</code></span>
                            <a href="${data.relative_url}" download="${data.filename}" class="btn-primary" style="padding:5px 14px; font-size:12px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; border-radius:6px;"><i class="fa-solid fa-download"></i> Download MP4</a>
                        </div>
                    </div>
                `;
                loadingWrapper.innerHTML = cardHtml;
            }

            if (typeof window.loadMediaGallery === 'function') {
                window.loadMediaGallery();
            }
        } catch (err) {
            loadingWrapper.innerHTML = `<div style="color:#ef4444; font-size:13px;"><i class="fa-solid fa-triangle-exclamation"></i> <strong>Generation Error:</strong> ${escapeHtml(err.message)}</div>`;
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

    appendMessage(text, 'user', false, null, engineeredPromptToSend);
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
                            // Legacy drafts have no supported reasoning/permission contract.
                            loadingWrapper.textContent = 'Request in progress.';
                        }
                        
                        if (jsonData.done) {
                            // Reset right details panel status
                            const detailsStatusDot = document.getElementById('detailsStatusDot');
                            const detailsStatusText = document.getElementById('detailsStatusText');
                            if (detailsStatusDot) {
                                detailsStatusDot.className = 'status-dot idle';
                            }
                            if (detailsStatusText) {
                                detailsStatusText.innerText = 'Idle';
                            }
                            
                            // Refresh tasks and memories lists
                            if (typeof window.loadDetailsTasks === 'function') window.loadDetailsTasks();
                            if (typeof window.loadDetailsMemory === 'function') window.loadDetailsMemory();

                            // Finished streaming. Clear thought indicator and render final response.
                            if (loadingMsg.parentNode) messagesDiv.removeChild(loadingMsg);
                            renderAgentResponse(jsonData, selectedModel);
                            window.PrivateAgentHermes?.onTurnFinished?.();
                        }
                    } catch (e) {
                        console.error('Failed to parse SSE event data:', e);
                    }
                }
            }
        }
    } catch (e) {
        // Reset right details panel status
        const detailsStatusDot = document.getElementById('detailsStatusDot');
        const detailsStatusText = document.getElementById('detailsStatusText');
        if (detailsStatusDot) {
            detailsStatusDot.className = 'status-dot idle';
        }
        if (detailsStatusText) {
            detailsStatusText.innerText = 'Idle';
        }
        
        // Refresh tasks and memories lists
        if (typeof window.loadDetailsTasks === 'function') window.loadDetailsTasks();
        if (typeof window.loadDetailsMemory === 'function') window.loadDetailsMemory();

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
            } else {
                finalText = data.response;
            }
        }

        if (data.error) finalText = `Error: ${data.error}`;

        if (typeof draftText === 'string') draftText = draftText.trim();
        if (typeof finalText === 'string') finalText = finalText.trim();

        if (typeof finalText === 'string') {
            finalText = finalText.replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, '').trim();
        }
    }

    return { finalText: finalText || "No response returned.", draftText };
}

function renderAgentResponse(data, modelId = null) {
    const { finalText, draftText } = normalizeChatResponse(data);
    let html = "";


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
        if (data.command?.execution_uncertain) resultDiv.innerText += '\nOutcome uncertain. Inspect side effects before requesting another action; this approval cannot be retried.';
        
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
    
    window.saveConversations();
    localStorage.setItem('activeConversationId', newId);
    
    messagesDiv.innerHTML = newConv.html;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    
    renderChatHistoryList();
    window.dispatchEvent(new Event('private-agent-conversation-change'));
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
    
    window.saveConversations();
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
                                Hello! I am your private, self-healing agent. How can I help you today?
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
window.selectedModelId = localStorage.getItem('selectedModelId') || "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b";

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
        const shortName = window.selectedModelId.split('/').pop() || window.selectedModelId;
        headerModelName.innerText = shortName;
        
        // Color code the indicator dot based on the active provider
        const indicatorDot = document.querySelector('.active-model-indicator .indicator-dot');
        const provider = getProviderFromModel(window.selectedModelId);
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
    if (p.includes('ollama')) return ollamaLogo;
    if (p.includes('groq')) return groqLogo;
    if (p.includes('grok') || p.includes('xai')) return grokLogo;
    if (p.includes('cohere')) return cohereLogo;
    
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
        else if (provider.toLowerCase() === 'ollama') provider = 'Ollama';
        else if (provider.toLowerCase() === 'groq') provider = 'Groq';
        else if (provider.toLowerCase() === 'grok' || provider.toLowerCase() === 'xai') provider = 'Grok';
        else if (provider.toLowerCase() === 'cohere') provider = 'Cohere';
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
                        return `
                            <div class="model-item-row ${isSelected ? 'selected' : ''}" onclick="selectModel(${escapeHtml(jsString(m.id))}, event)">
                                <div class="model-item-left">
                                    <div class="model-logo-wrapper">${logoHtml}</div>
                                    <span class="model-name" title="${escapeHtml(m.shortName)}">${escapeHtml(m.shortName)}</span>
                                    <span class="model-provider" title="Configured provider">${escapeHtml(provider)}</span>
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
        const data = await apiFetch('/api/research/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, model: window.selectedModelId || 'ollama/llama3.2' })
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
        bg: '#101216',
        panel: '#15181D',
        text: '#F2EFE8',
        accent: '#BBA780',
        border: '#34373D',
        success: '#82BC9B',
        warning: '#D7B477',
        error: '#E69191'
    },
    light: {
        name: 'Light',
        bg: '#F8F5EF',
        panel: '#EFECE5',
        text: '#28292D',
        accent: '#806638',
        border: '#D7D2C8',
        success: '#266143',
        warning: '#805719',
        error: '#9C3535'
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
                model: 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b',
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
        'settingKeyNvidia', 'settingKeyOpenai', 'settingKeyAnthropic',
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
    const keyNvidia = document.getElementById('settingKeyNvidia');
    if (keyNvidia) keyNvidia.value = localStorage.getItem('settingKeyNvidia') || '';
    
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

window.saveCredentials = function() {
    localStorage.setItem('settingKeyNvidia', document.getElementById('settingKeyNvidia')?.value || '');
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
        localStorage.setItem('sidebarCollapsed', isCollapsed);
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
    if (run.parent_id || run.worker) return false;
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
        if (info) info.innerText = 'Pause a root run from the Runs panel first. A paused run becomes the parent and children inherit its model, routing and remaining budget; nothing is started automatically.';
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
        : '<button class="icon-btn" title="Cancel this durable worker" onclick="cancelSubagentChild(\'' + escapeHtml(workerId) + '\')" style="font-size:10px;"><i class="fa-solid fa-stop"></i></button>';
    return `
        <div class="subagent-card" data-durable-worker="1" data-state="${escapeHtml(state)}">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; gap:8px;">
                <span style="font-weight:700; font-size:12px;">${escapeHtml(role)}</span>
                <span style="display:flex; align-items:center; gap:6px;">${subagentStateBadge(state)}${cancel}</span>
            </div>
            <div style="font-size:11px; opacity:0.7; margin-bottom:6px;">${escapeHtml(prompt)}</div>
            <div style="font-size:10px; opacity:0.5;">Durable · run ${escapeHtml(String(entry.run_id || workerId).slice(0, 8))}</div>
            <div style="font-size:10px; opacity:0.5; margin-top:4px;">Log: ${escapeHtml(log)}</div>
            ${result ? `<div style="font-size:10px; opacity:0.55; margin-top:4px;">Result: ${escapeHtml(result)}</div>` : ''}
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
        <div class="subagent-card" data-history-only="${historyOnly ? '1' : '0'}"${historyOnly ? ' style="opacity:0.75;"' : ''}>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; gap:8px;">
                <span style="font-weight:700; font-size:12px;">${escapeHtml(role)}</span>
                <span class="badge" style="font-size:10px; background:${badgeStyle.background}; color:${badgeStyle.color};">${escapeHtml(status)}</span>
            </div>
            ${note ? `<div style="font-size:10px; opacity:0.55; margin-bottom:6px;">${escapeHtml(note)}</div>` : ''}
            <div style="font-size:11px; opacity:0.7; margin-bottom:6px;">${escapeHtml(prompt)}</div>
            <div style="font-size:10px; opacity:0.5;">Legacy log: ${escapeHtml(log)}</div>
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
        sections.push('<div style="font-size:11px; opacity:0.6; margin-bottom:8px;">Workers unavailable: ' + escapeHtml(listError) + '</div>');
    } else if (durable.length === 0) {
        sections.push('<div style="font-size:11px; opacity:0.5; margin-bottom:8px;">No durable child workers yet.</div>');
    } else {
        sections.push('<div style="font-size:11px; opacity:0.6; margin:0 0 8px;">Durable children (' + durable.length + ')</div>');
        sections.push(durable.map(subagentDurableCard).join(''));
    }
    sections.push('<div style="font-size:11px; opacity:0.6; margin:12px 0 4px;">Legacy history — not durable</div>');
    if (legacy.length === 0) {
        sections.push('<div style="font-size:11px; opacity:0.5;">No legacy worker history.</div>');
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

window.toggleCreativeDropdown = function(e) {
    if (e) e.stopPropagation();
    const dropdown = document.getElementById('creativeDropdown');
    if (!dropdown) return;
    const isHidden = dropdown.style.display === 'none';
    // Close other dropdowns
    const toolsDrop = document.getElementById('toolsDropdown');
    const modelDrop = document.getElementById('modelDropdown');
    if (toolsDrop) toolsDrop.style.display = 'none';
    if (modelDrop) modelDrop.style.display = 'none';
    dropdown.style.display = isHidden ? 'block' : 'none';
};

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
    const dropdown = document.getElementById('creativeDropdown');
    const btn = document.getElementById('creativeToolsBtn');
    if (dropdown && dropdown.style.display === 'block' && !dropdown.contains(e.target) && (!btn || !btn.contains(e.target))) {
        dropdown.style.display = 'none';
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
