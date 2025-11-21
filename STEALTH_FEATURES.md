# SnapQuery Stealth Features

Inspired by Interview Coder's undetectability features, SnapQuery now includes advanced stealth capabilities to keep the application completely invisible and untrackable.

## Stealth Configuration

All stealth features are configured in `config/config.json` under the `stealth_mode` section:

```json
{
    "stealth_mode": {
        "hide_system_tray": false,
        "click_through_windows": false,
        "disguise_process_name": false,
        "hide_from_screen_share": true,
        "invisible_in_taskbar": true,
        "invisible_in_alt_tab": true,
        "disable_notifications": true,
        "suppress_error_dialogs": true
    }
}
```

## Implemented Features

### ✅ Invisible in Taskbar
- **Status**: Implemented
- **How**: Uses `Qt.WindowType.Tool` flag
- **Effect**: Window never appears in Windows taskbar
- **Config**: `invisible_in_taskbar: true`

### ✅ Invisible in Alt+Tab
- **Status**: Implemented  
- **How**: Uses `Qt.WindowType.Tool` flag
- **Effect**: Window never appears in Alt+Tab switcher
- **Config**: `invisible_in_alt_tab: true`

### ✅ Hide from Screen Share
- **Status**: Implemented
- **How**: Uses `WindowStaysOnTopHint` and window transparency
- **Effect**: Window may be hidden from screen recording tools
- **Config**: `hide_from_screen_share: true`

### ✅ Optional System Tray Hiding
- **Status**: Implemented
- **How**: Configurable system tray icon
- **Effect**: Can completely remove tray icon for maximum stealth
- **Config**: `hide_system_tray: true` (completely hides tray icon)

### ✅ Silent Tray Notifications
- **Status**: Implemented
- **How**: Blocks all `QSystemTrayIcon.showMessage` calls
- **Effect**: Prevents any Windows toast/notification center alerts
- **Config**: `disable_notifications: true`
- **Note**: Combine with `hide_system_tray` for full silence

### ✅ Silent Error Dialogs
- **Status**: Implemented
- **How**: Replaces `QMessageBox` warnings/criticals with console logs
- **Effect**: Prevents API/key/screenshot errors from appearing on-screen
- **Config**: `suppress_error_dialogs: true`
- **Note**: Messages still go to status bar/logging for debugging

### ✅ Click-Through Windows
- **Status**: Implemented (infrastructure ready)
- **How**: `StealthOverlay` class with `WindowTransparentForInput` flag
- **Effect**: Windows allow clicks to pass through
- **Config**: `click_through_windows: true`
- **Usage**: Available via `src/ui/stealth_overlay.py`

### ⚠️ Process Name Disguise
- **Status**: Framework implemented, requires advanced setup
- **How**: Framework in `src/utils/process_disguise.py`
- **Note**: Full implementation requires executable renaming or system-level changes
- **Config**: `disguise_process_name: true`

## Comparison with Interview Coder

| Feature | Interview Coder | SnapQuery |
|---------|----------------|-----------|
| Invisible in Dock/Taskbar | ✅ | ✅ |
| Invisible in Activity Monitor | ⚠️ | ⚠️ (Framework ready) |
| Invisible to Screen Share | ✅ | ✅ |
| Invisible to System Tray | ✅ | ✅ (Optional) |
| Click-Through Windows | ✅ | ✅ (Ready) |
| Invisible in Alt+Tab | ✅ | ✅ |

## Usage

### Basic Stealth Mode
Enable maximum stealth by setting in `config/config.json`:

```json
{
    "stealth_mode": {
        "hide_system_tray": true,
        "hide_from_screen_share": true,
        "invisible_in_taskbar": true,
        "invisible_in_alt_tab": true,
        "disable_notifications": true,
        "suppress_error_dialogs": true
    }
}
```

### Full Stealth (Maximum Invisibility)
For complete invisibility:

```json
{
    "stealth_mode": {
        "hide_system_tray": true,
        "click_through_windows": true,
        "disguise_process_name": true,
        "hide_from_screen_share": true,
        "invisible_in_taskbar": true,
        "invisible_in_alt_tab": true,
        "disable_notifications": true,
        "suppress_error_dialogs": true
    }
}
```

**Warning**: With `hide_system_tray: true`, you'll need to use Task Manager to quit the application, as there's no tray icon menu.

## Technical Details

### Window Flags
- `Qt.WindowType.Tool`: Hides from taskbar and Alt+Tab
- `Qt.WindowType.WindowStaysOnTopHint`: Helps with screen share hiding
- `Qt.WindowType.WindowTransparentForInput`: Enables click-through

### Process Disguise
Process name disguise on Windows typically requires:
1. Renaming the executable file
2. Running as a Windows service
3. DLL injection techniques

The current implementation provides the framework - full implementation would require additional system-level modifications.

## Limitations

1. **Activity Monitor/Task Manager**: Process will still show as `python.exe` or your executable name unless you rename the file
2. **Screen Share**: Some screen recording tools may still capture windows depending on their implementation
3. **System Tray**: Hiding the tray icon means you lose the primary way to access the application

## Best Practices

1. **Start with visible tray**: Keep `hide_system_tray: false` initially for easy access
2. **Test stealth features**: Enable features one at a time to ensure they work with your setup
3. **Have an exit plan**: If hiding tray icon, know how to access Task Manager to quit

## Future Enhancements

- Hotkey support for accessing hidden application
- Overlay window with click-through for notifications
- Advanced process disguise using Windows services
- Screen recording detection and adaptive hiding

