"""Step E browser assertions; called inside the isolated activity fixture."""


def check_shell(page, screenshots):
    before=screenshots/'step-e-before.png'
    if not before.exists():
        page.screenshot(path=str(before),full_page=True)
    assert page.locator('body').evaluate('n=>getComputedStyle(n).backgroundColor')=='rgb(22, 19, 15)'
    assert page.locator('#shellCommandButton').is_visible()
    more = page.locator('#shellMoreNav')
    assert not more.evaluate('n=>n.open')
    assert not page.locator('#shellResearchButton').is_visible()
    page.locator('#creativeToolsBtn').focus()
    page.keyboard.press('Enter')
    assert page.locator('#creativeToolsBtn').get_attribute('aria-expanded') == 'true'
    # Opening moves focus to the first menu item (currently #multiModelToggle).
    assert page.locator('#creativeDropdown .creative-menu-item').first.evaluate('n=>document.activeElement===n')
    page.locator('#webSearchToggle').focus()
    page.keyboard.press('Space')
    assert page.locator('#webSearchToggle').get_attribute('aria-pressed') == 'true'
    assert page.locator('#composerToolCount').inner_text() == '1'
    page.keyboard.press('Space')
    assert not page.locator('#composerToolCount').is_visible()
    page.keyboard.press('Escape')
    assert not page.locator('#creativeDropdown').is_visible()
    assert page.locator('#creativeToolsBtn').get_attribute('aria-expanded') == 'false'
    assert page.locator('#creativeToolsBtn').evaluate('n=>document.activeElement===n')
    more.locator('summary').click()
    assert page.locator('#shellResearchButton').is_visible()
    automatic=[]
    page.on('request',lambda request:automatic.append(request.url) if request.url.endswith('/api/chat') else None)
    page.evaluate('window.onerror("Synthetic diagnostic");window.dispatchEvent(new PromiseRejectionEvent("unhandledrejection",{promise:Promise.resolve(),reason:"Synthetic rejection"}))')
    assert not automatic,automatic
    page.locator('#shellCommandButton').click()
    page.locator('#shellCommandSearch').fill('Documents')
    page.keyboard.press('Enter')
    page.locator('#documentsView').wait_for(state='visible')
    assert not page.locator('#shellCommandDialog').is_visible()
    page.evaluate('switchTab("chat")')
    page.evaluate('''() => {
        window.__shellCopy='';navigator.clipboard.writeText=async text=>{window.__shellCopy=text;};
        appendMessage(marked.parse('## Synthetic workspace review\\n\\nVerified local fixture.\\n\\n```js\\nconst result = "safe";\\n```'),'agent',true);
    }''')
    page.locator('#messages .shell-code-copy').last.click()
    page.wait_for_function('window.__shellCopy.includes("const result")')
    page.evaluate('document.getElementById("shellToast").hidden=true')
    page.evaluate('document.getElementById("messages").innerHTML=document.getElementById("messages").innerHTML;window.__shellCopy=""')
    page.locator('#messages .shell-code-copy').last.click()
    page.wait_for_function('window.__shellCopy.includes("const result")')
    page.evaluate('document.getElementById("shellToast").hidden=true')
    page.evaluate('''() => {
        for(let i=0;i<25;i++)appendMessage('Synthetic long conversation '+i+' / '+('Verified text. '.repeat(20)),'agent');
        const m=document.getElementById('messages');m.scrollTop=0;
        appendMessage('New response must not move the reader.','agent');
    }''')
    assert page.locator('#messages').evaluate('n=>n.scrollTop')==0
    for theme in ['dark','light']:
        page.evaluate('(t)=>applyPresetTheme(t)',theme)
        assert page.locator('#themeAccent').input_value()==('#bba780' if theme=='dark' else '#806638')
        contrast=page.evaluate('''() => {
            const c=getComputedStyle(document.body),rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(Number);
            const lum=s=>rgb(s).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
            const ratio=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            const probe=document.createElement('span');probe.style.color='var(--pa-text-secondary)';document.body.append(probe);
            const secondary=lum(getComputedStyle(probe).color);probe.remove();
            const button=getComputedStyle(document.getElementById('sendBtn'));
            return [ratio(lum(c.color),lum(c.backgroundColor)),ratio(secondary,lum(c.backgroundColor)),ratio(lum(button.color),lum(button.backgroundColor))];
        }''')
        assert min(contrast)>=4.5,contrast
        print(theme+' shell text/secondary/action contrast: '+str([round(c,2) for c in contrast]),flush=True)
        for width in [1440,1024,768,390]:
            page.set_viewport_size({'width':width,'height':900 if width>390 else 844})
            page.evaluate('switchTab("chat")')
            assert page.locator('#userInput').is_visible()
            bounds=page.locator('#userInput').bounding_box()
            assert bounds['x']>=0 and bounds['x']+bounds['width']<=width+.5,bounds
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(theme,width)
            page.screenshot(path=str(screenshots/f'step-e-chat-{theme}-{width}.png'),full_page=True)
            if width == 390:
                page.locator('#sidebarCollapseBtn').click()
                assert page.locator('#sidebarBackdrop').is_visible()
                assert page.locator('.main-content').evaluate('n=>n.inert')
                assert page.locator('#chatHistorySection').is_visible()
                teams = page.locator('#shellTeams')
                teams.locator('summary').click()
                assert page.locator('#mausRosterSection').is_visible()
                teams.locator('summary').click()
                page.keyboard.press('Escape')
                assert not page.locator('#sidebarBackdrop').is_visible()
                assert not page.locator('.main-content').evaluate('n=>n.inert')
                page.locator('#creativeToolsBtn').click()
                menu = page.locator('#creativeDropdown').bounding_box()
                assert menu['x'] >= 0 and menu['x'] + menu['width'] <= width + .5, menu
                page.keyboard.press('Escape')
            for route,view in [('media-studio','mediaStudioView'),('compare','compareView'),('documents','documentsView'),('notes-tasks','notesTasksView'),('memory-skills','memorySkillsView')]:
                page.evaluate('(r)=>switchTab(r)',route)
                assert page.locator('#'+view).is_visible(),route
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(theme,width,route)
                if (theme,width) in [('dark',1440),('light',390)]:
                    page.screenshot(path=str(screenshots/f'step-e-{route}-{theme}-{width}.png'),full_page=True)
            page.locator('#shellResearchButton').click()
            assert page.locator('#researchTabPanel').is_visible()
            if (theme,width) in [('dark',1440),('light',390)]:
                page.screenshot(path=str(screenshots/f'step-e-research-{theme}-{width}.png'),full_page=True)
            page.evaluate('toggleSettings()')
            modal=page.locator('#settingsModal')
            assert modal.is_visible()
            assert modal.evaluate('n=>getComputedStyle(n).opacity')=='1'
            modal.locator('[data-settings-tab="models"]').click()
            assert page.locator('#settings-models').is_visible()
            page.keyboard.press('Tab')
            assert page.evaluate('document.getElementById("settingsModal").contains(document.activeElement)')
            if width==390 and theme=='light':
                page.screenshot(path=str(screenshots/'step-e-settings-mobile-light.png'),full_page=True)
            box=modal.locator('.modal-content').bounding_box()
            assert box['x']>=0 and box['x']+box['width']<=width+.5,box
            page.keyboard.press('Escape')
            assert not modal.is_visible()
    page.set_viewport_size({'width':1440,'height':1000})
    page.evaluate('applyPresetTheme("dark");switchTab("chat")')
    page.locator('#shellModelsButton').click()
    page.locator('#modelSearchInput').wait_for(state='visible')
    page.locator('#modelRefresh').click()
    assert page.locator('#modelSearchInput').is_visible()
    assert not page.locator('#settingsModal').is_visible()
    page.locator('#modelSearchInput').fill('activity-fixture')
    page.locator('.model-item-row').filter(has_text='activity-fixture').first.click()
    assert 'activity-fixture' in page.evaluate('window.selectedModelId')
    page.locator('.active-model-indicator').focus();page.keyboard.press('Enter')
    page.locator('#modelSearchInput').wait_for(state='visible')
    page.keyboard.press('Escape')
    page.locator('#shellInspectorToggle').click()
    handle=page.locator('#shellInspectorResize')
    handle.focus();page.keyboard.press('ArrowLeft')
    assert page.locator('#detailsPanel').evaluate('n=>n.getBoundingClientRect().width')>=280
    page.locator('#shellInspectorToggle').click()
    page.evaluate('document.getElementById("messages").replaceChildren()')
    page.evaluate('toggleSettings()')
    page.screenshot(path=str(screenshots/'step-e-settings.png'),full_page=True)
    page.keyboard.press('Escape')
    page.evaluate('switchTab("media-studio")')
    page.screenshot(path=str(screenshots/'step-e-media.png'),full_page=True)
    page.evaluate('switchTab("chat")')
    stored=page.evaluate('localStorage.getItem("private-agent-theme")')
    page.evaluate('applyThemeToCSS({bg:"#222222",panel:"#333333",text:"#eeeeee",accent:"#aabbcc",border:"#555555",success:"#88bb99",warning:"#ddbb77",error:"#dd9999"},null)')
    assert page.locator('body').evaluate('n=>getComputedStyle(n).backgroundColor')=='rgb(34, 34, 34)'
    assert page.evaluate('localStorage.getItem("private-agent-theme")')==stored
    page.evaluate('applyPresetTheme("dark")')
    print('PASS: Step E shell/routes, 4 widths x 2 themes, composer, settings Escape, command search, code copy, reading-position stability and keyboard inspector resize.',flush=True)
