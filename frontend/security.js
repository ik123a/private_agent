/* Same-origin bootstrap and transient credential inputs. No persisted browser keys. */
(() => {
    const secretNames = new Set(['settingKeyNvidia', 'settingKeyOpenai', 'settingKeyAnthropic',
        'settingKeyCustom', 'settingKeyOpenCode', 'settingBackendToken', 'tgBotToken', 'discordBotToken', 'discordWebhook']);
    const originalGet = Storage.prototype.getItem;
    const originalSet = Storage.prototype.setItem;
    const transient = new Map();
    const legacy = {};
    // NVIDIA key replacement is explicit. A stale browser value must never be restored.
    localStorage.removeItem('settingKeyNvidia');
    secretNames.forEach(key => {
        const value = originalGet.call(localStorage, key);
        if (value) legacy[key] = value;
    });
    Storage.prototype.getItem = function(key) {
        return secretNames.has(key) ? transient.get(key) || null : originalGet.call(this, key);
    };
    Storage.prototype.setItem = function(key, value) {
        if (secretNames.has(key)) transient.set(key, String(value));
        else originalSet.call(this, key, value);
    };
    window.isCredentialField = key => secretNames.has(key);
    const nativeFetch = window.fetch.bind(window);
    window.privateAgentReady = nativeFetch('/api/session', {method: 'POST', credentials: 'same-origin'})
        .then(async response => {
            if (response.status === 401) {
                const token = window.prompt('Private Agent API access token');
                if (!token) throw new Error('API token required.');
                response = await nativeFetch('/api/session', {method:'POST', credentials:'same-origin',
                    headers:{Authorization:'Bearer ' + token}});
            }
            if (!response.ok) throw new Error('Local session unavailable.');
            if (Object.keys(legacy).length) {
                const saved = await nativeFetch('/api/settings', {method: 'POST', credentials: 'same-origin',
                    headers: {'Content-Type': 'application/json'}, body: JSON.stringify(legacy)});
                if (!saved.ok) throw new Error('Credential migration failed; original browser records retained.');
                secretNames.forEach(key => localStorage.removeItem(key));
            }
        });
    window.fetch = async (input, init = {}) => {
        await window.privateAgentReady;
        const url = new URL(typeof input === 'string' ? input : input.url, location.href);
        if (url.origin !== location.origin) throw new Error('External frontend requests are disabled.');
        const response = await nativeFetch(input, {...init, credentials: 'same-origin'});
        if (url.pathname === '/api/settings' && init.method === 'POST' && response.ok) transient.clear();
        return response;
    };
})();
