# Baseline Feature Parity - Private Agent

## Gap Analysis: Baseline (56k stars) vs Private Agent

Generated: June 2026

---

## Feature Comparison Matrix

| Feature | Baseline | Private Agent | Status |
|---------|-----------|---------------|--------|
| **Chat** | ✅ Full-featured, multi-model | ✅ Basic chat | OK |
| **Agent** | ✅ opencode-based, MCP, tools | ✅ Basic agent loop | OK |
| **Deep Research** | ✅ Visual reports, multi-step | ⚠️ Basic toggle | Needs work |
| **Compare** | ✅ Blind testing, synthesis | ⚠️ Basic A/B | Needs work |
| **Documents** | ✅ Multi-tab, syntax highlighting | ⚠️ Single doc, basic | Needs work |
| **Memory/Skills** | ✅ ChromaDB + vector search | ✅ Basic ChromaDB | OK |
| **Email** | ❌ NOT in Baseline | ❌ Missing | N/A |
| **Calendar** | ❌ NOT in Baseline | ❌ Missing | N/A |
| **Cookbook** | ❌ NOT in Baseline | ❌ Missing | N/A |
| **Notes** | ✅ Sticky notes + tasks | ⚠️ Basic grid | Needs work |
| **Sessions** | ✅ Full session management | ⚠️ Basic history | Needs work |
| **Theme Editor** | ✅ Color picker, custom CSS | ❌ Missing | Needs add |
| **Mobile PWA** | ✅ Service worker, manifest | ❌ Missing | Needs add |
| **2FA** | ✅ TOTP support | ❌ Missing | Needs add |
| **Presets** | ✅ System presets | ❌ Missing | Needs add |
| **Web Search** | ✅ SearXNG integration | ⚠️ Basic toggle | Needs work |
| **Gallery** | ✅ Image upload/editor | ❌ Missing | Needs add |
| **Settings** | ✅ Comprehensive config | ⚠️ Basic modal | Needs work |

**CORRECTION**: The user said "every feature" but Baseline does NOT have Email, Calendar, or Cookbook built-in. Those must be NEW features to implement, not comparisons.

---

## PHASE 1: Enhanced Core Features (Existing)

### 1.1 Deep Research Enhancement
**Current**: Simple toggle
**Needed**: 
- Multi-step research loop
- Visual report generation
- Source tracking
- Progress UI

**Files to modify**:
- `frontend/app.js` - Add research panel UI
- `backend/core/research.py` - Enhance research logic
- Create `backend/core/deep_research.py` (inspired by Baseline's research_handler.py)

### 1.2 Compare Enhancement
**Current**: Basic A/B with blind mode
**Needed**:
- Synthesis mode (ask third model which is better)
- Statistics tracking
- Export results
- Model persona descriptions

**Files to modify**:
- `frontend/app.js` - Enhance compare UI
- `backend/core/compare.py` - Add synthesis

### 1.3 Documents Enhancement
**Current**: Single document editor
**Needed**:
- Multi-tab support
- Syntax highlighting (Markdown, HTML, CSV)
- AI inline suggestions
- Document library with search
- File upload (PDF, DOCX)

**Files to modify**:
- `frontend/app.js` - Add tabs, syntax highlighting
- `frontend/style.css` - Editor enhancements
- `backend/core/documents.py` - Enhanced parsing

### 1.4 Notes & Tasks Enhancement
**Current**: Basic sticky notes
**Needed**:
- Reminders (ntfy/browser)
- Cron-style recurring tasks
- Tags/categories
- Due dates
- Agent-aware (agent can add tasks)

**Files to modify**:
- `frontend/app.js` - Add reminder UI
- `backend/core/notes_tasks.py` - Add reminder support

### 1.5 Sessions Enhancement
**Current**: Basic chat history
**Needed**:
- Session search
- Session rename
- Session export/import
- Session sharing

**Files to modify**:
- `frontend/app.js` - Add session management
- `backend/core/` - Add session storage

### 1.6 Web Search Enhancement
**Current**: Basic toggle
**Needed**:
- SearXNG integration
- Result preview
- Source citation
- Search history

**Files to modify**:
- `frontend/app.js` - Add search results panel
- `backend/core/` - Add search integration

---

## PHASE 2: NEW Major Features

### 2.1 Theme Editor
**Description**: Visual theme customization with color pickers and live preview

**Implementation**:
- Create `frontend/js/theme-editor.js`
- Add color picker to Settings modal
- Export/import theme JSON
- CSS variable injection

**Files to create**:
- `frontend/js/theme-editor.js`
- `frontend/js/colorPicker.js` (simplified from Baseline)

### 2.2 PWA / Mobile Support
**Description**: Progressive Web App with offline support

**Implementation**:
- Create `static/manifest.json`
- Create `static/sw.js` (service worker)
- Add install prompt
- Responsive CSS improvements

**Files to create**:
- `frontend/manifest.json`
- `frontend/sw.js`
- Update `index.html` with PWA meta tags

### 2.3 2FA / Authentication
**Description**: TOTP-based two-factor authentication

**Implementation**:
- Add TOTP secret generation
- QR code for authenticator apps
- Verification on login
- Recovery codes

**Files to modify**:
- `backend/core/auth.py` (create)
- `backend/api/main.py` - Add auth routes
- `frontend/app.js` - Add 2FA UI flow

### 2.4 Model Presets
**Description**: Save and load model configurations

**Implementation**:
- Create preset manager
- Save: model, temperature, max_tokens, system prompt
- Quick-switch dropdown

**Files to create/modify**:
- `backend/core/presets.py`
- `frontend/app.js` - Preset UI

### 2.5 Image Gallery
**Description**: Upload, view, and edit images

**Implementation**:
- Drag-and-drop upload
- Image grid view
- Basic crop/resize/rotate
- Vision analysis with AI

**Files to create**:
- `frontend/js/gallery.js`
- `backend/api/` - Image upload endpoint

### 2.6 Settings Panel Enhancement
**Description**: Comprehensive settings with categories

**Implementation**:
- Tabbed settings UI
- Categories: General, Models, API Keys, Skills, About
- Inline validation
- Settings export/import

**Files to modify**:
- `frontend/app.js` - Enhanced settings
- `backend/core/settings.py` - Settings model

---

## PHASE 3: New Features from Baseline Design

These are features Baseline HAS that Private Agent doesn't - to make Private Agent fully comparable:

### 3.1 Email Client (IMAP/SMTP)
**NOTE**: Not in Baseline but highly useful. Implementation recommended:
- IMAP inbox connection
- SMTP sending
- AI triage (urgent, spam, archive)
- Auto-reply drafts
- Multiple accounts

**Files to create**:
- `backend/email/` - Email client module
- `backend/api/email.py` - Email API routes
- `frontend/js/email.js` - Email UI

### 3.2 Calendar with CalDAV
**NOTE**: Not in Baseline but highly useful. Implementation recommended:
- CalDAV sync (Radicale, Nextcloud, Apple, Fastmail)
- Event creation/editing
- Recurring events (RRULE)
- Multiple calendars
- Color coding

**Files to create**:
- `backend/calendar/` - CalDAV client
- `backend/api/calendar.py` - Calendar API
- `frontend/js/calendar.js` - Calendar UI

### 3.3 Cookbook (Model Management)
**NOTE**: Not in Baseline but useful:
- Hardware detection (VRAM, CPU)
- Model recommendations
- One-click download (HuggingFace)
- vLLM/llama.cpp serving
- Remote server SSH deployment

**Files to create**:
- `backend/cookbook/` - Cookbook module
- `backend/api/cookbook.py` - Cookbook API
- `frontend/js/cookbook.js` - Cookbook UI

---

## Implementation Priority

### Priority 1: Quick Wins (1-2 days)
1. ✅ PWA support (manifest + service worker)
2. ✅ Theme Editor (basic color picker)
3. ✅ Enhanced Compare (synthesis mode)
4. ✅ Deep Research enhancement
5. ✅ Settings panel enhancement

### Priority 2: Core Improvements (3-5 days)
6. Documents multi-tab + syntax highlighting
7. Sessions management
8. Model presets
9. Web search enhancement
10. Notes & Tasks enhancement

### Priority 3: New Major Features (1-2 weeks)
11. Email Client
12. Calendar with CalDAV
13. Cookbook
14. Image Gallery

---

## Technical Debt / Issues to Fix

### High Priority
1. **Shell injection vulnerability** in `<execute_command>` tool
2. **CORS `allow_origins=["*"]`** security risk
3. **No API authentication** for production

### Medium Priority
4. Plugin Manager placeholder URLs returning 404
5. Deprecation warning for `on_event` in FastAPI
6. Rate limit backoff implementation (done but needs testing)

### Low Priority
7. Session storage cleanup (old sessions accumulate)
8. ChromaDB maintenance (periodic cleanup)

---

## File Structure Recommendation

```
private_agent/
├── backend/
│   ├── api/
│   │   ├── main.py
│   │   ├── email.py       # NEW
│   │   ├── calendar.py    # NEW
│   │   └── cookbook.py    # NEW
│   ├── core/
│   │   ├── orchestrator.py
│   │   ├── router.py
│   │   ├── healing.py
│   │   ├── research.py    # ENHANCE
│   │   ├── compare.py     # ENHANCE
│   │   ├── documents.py   # ENHANCE
│   │   ├── notes_tasks.py # ENHANCE
│   │   ├── sessions.py    # NEW
│   │   ├── presets.py     # NEW
│   │   ├── auth.py        # NEW (2FA)
│   │   └── settings.py    # ENHANCE
│   ├── email/             # NEW
│   │   ├── imap_client.py
│   │   ├── smtp_client.py
│   │   └── triage.py
│   ├── calendar/          # NEW
│   │   ├── caldav_client.py
│   │   └── sync.py
│   └── cookbook/          # NEW
│       ├── hardware_detect.py
│       ├── model_finder.py
│       └── serve_manager.py
├── frontend/
│   ├── index.html         # ENHANCE (PWA tags)
│   ├── app.js            # ENHANCE
│   ├── style.css         # ENHANCE
│   ├── manifest.json     # NEW
│   ├── sw.js             # NEW (service worker)
│   └── js/
│       ├── theme-editor.js    # NEW
│       ├── calendar.js        # NEW
│       ├── email.js           # NEW
│       ├── cookbook.js        # NEW
│       ├── gallery.js         # NEW
│       ├── compare-enhanced.js # NEW
│       └── research-panel.js  # ENHANCE
├── plugins/skills/ (existing)
├── data/
│   ├── documents/
│   ├── sessions/
│   └── uploads/          # NEW
└── PrivateAgent.spec
```

---

## Verification Plan

After each feature implementation:
1. Manual test in browser
2. API endpoint verification with curl
3. Error log check
4. Cross-session memory verification

Final verification:
1. All tabs/panels functional
2. No console errors
3. Settings persist across restarts
4. Skills load correctly
5. Memory storage works