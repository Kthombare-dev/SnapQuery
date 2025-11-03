# Keyboard Shortcuts Guide

SnapQuery can be operated entirely with the keyboard - no mouse required!

## Navigation

| Shortcut | Action |
|----------|--------|
| **Tab** | Move to next control |
| **Shift+Tab** | Move to previous control |
| **Ctrl+P** | Focus prompt input field |
| **Ctrl+R** | Focus response area |

## Main Actions

| Shortcut | Action |
|----------|--------|
| **Ctrl+S** | Capture screenshot |
| **Ctrl+Enter** or **Ctrl+Return** | Analyze screenshot with AI |
| **Ctrl+C** | Copy response to clipboard |

## Window Control

| Shortcut | Action |
|----------|--------|
| **Esc** or **Ctrl+H** | Hide window to tray |
| **Ctrl+Shift+S** | Show window (when hidden) |
| **Ctrl+Q** | Quit application |

## Help

| Shortcut | Action |
|----------|--------|
| **F1** | Show keyboard shortcuts help |

## Complete Workflow (Keyboard Only)

1. **Show window**: `Ctrl+Shift+S` (if hidden) or click tray icon
2. **Capture screenshot**: `Ctrl+S`
3. **Focus prompt**: `Ctrl+P`
4. **Type your question**: Type normally
5. **Analyze**: `Ctrl+Enter`
6. **Focus response**: `Ctrl+R` (optional, to scroll/read)
7. **Copy response**: `Ctrl+C`
8. **Hide window**: `Esc` or `Ctrl+H`

## Tab Navigation Order

When using Tab key, the focus moves in this order:
1. Capture Screenshot button
2. Prompt input field
3. Analyze with AI button
4. Response output area
5. Copy button
6. Hide to Tray button
7. (Loops back to Capture Screenshot)

## Tips

- All buttons can be activated with **Space** or **Enter** when focused
- Text fields work normally (typing, selection, etc.)
- Use **Tab** to quickly move between controls
- **F1** always shows the full list of shortcuts

## Customization

Keyboard shortcuts can be customized in `config/config.json`:

```json
{
    "keyboard_shortcuts": {
        "capture_screenshot": "Ctrl+S",
        "analyze": "Ctrl+Enter",
        "copy_response": "Ctrl+C",
        "focus_prompt": "Ctrl+P",
        "focus_response": "Ctrl+R",
        "hide_window": "Esc",
        "show_window": "Ctrl+Shift+S",
        "quit": "Ctrl+Q",
        "help": "F1"
    }
}
```

**Note**: Currently, shortcuts are configured in code. Custom key combinations from config will be supported in a future update.

