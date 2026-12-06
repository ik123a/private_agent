param([Parameter(Mandatory=$true)][int]$ServerPid)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Windows.Forms;

public sealed class PrivateAgentShortcut : NativeWindow, IDisposable
{
    [DllImport("user32.dll")]
    private static extern bool RegisterHotKey(IntPtr window, int id, uint modifiers, uint key);

    [DllImport("user32.dll")]
    private static extern bool UnregisterHotKey(IntPtr window, int id);

    private const int HotkeyId = 1;
    private const int WmHotkey = 0x0312;
    private const uint CtrlAltNoRepeat = 0x4003;
    public bool Registered { get; private set; }
    public event EventHandler Pressed;

    public PrivateAgentShortcut()
    {
        CreateHandle(new CreateParams());
        Registered = RegisterHotKey(Handle, HotkeyId, CtrlAltNoRepeat, (uint)Keys.Space);
    }

    protected override void WndProc(ref Message message)
    {
        if (message.Msg == WmHotkey && message.WParam.ToInt32() == HotkeyId)
        {
            if (Pressed != null) Pressed(this, EventArgs.Empty);
            return;
        }
        base.WndProc(ref message);
    }

    public void Dispose()
    {
        if (Registered) UnregisterHotKey(Handle, HotkeyId);
        DestroyHandle();
    }
}
'@

function Open-Assistant {
    try {
        Start-Process -FilePath 'http://127.0.0.1:8002/'
    } catch {
        [void][System.Windows.Forms.MessageBox]::Show(
            'Open http://127.0.0.1:8002/ in your browser.', 'Private Agent'
        )
    }
}

$server = [System.Diagnostics.Process]::GetProcessById($ServerPid)
$null = $server.Handle
$tray = [System.Windows.Forms.NotifyIcon]::new()
$menu = [System.Windows.Forms.ContextMenuStrip]::new()
$timer = [System.Windows.Forms.Timer]::new()
$shortcut = $null
try {
    $shortcut = [PrivateAgentShortcut]::new()
    $shortcut.add_Pressed({ Open-Assistant })
    $openLabel = if ($shortcut.Registered) { 'Open Private Agent (Ctrl+Alt+Space)' } else { 'Open Private Agent' }
    $menu.Items.Add($openLabel).add_Click({ Open-Assistant })
    $menu.Items.Add('Exit Private Agent').add_Click({ [System.Windows.Forms.Application]::ExitThread() })
    $tray.Icon = [System.Drawing.SystemIcons]::Application
    $tray.Text = $openLabel
    $tray.ContextMenuStrip = $menu
    $tray.add_DoubleClick({ Open-Assistant })
    $tray.Visible = $true
    $timer.Interval = 500
    $timer.add_Tick({
        if ($server.HasExited) { [System.Windows.Forms.Application]::ExitThread() }
    })
    $timer.Start()
    [System.Windows.Forms.Application]::Run()
} finally {
    $timer.Dispose()
    $tray.Dispose()
    $menu.Dispose()
    if ($null -ne $shortcut) { $shortcut.Dispose() }
    $server.Dispose()
}
