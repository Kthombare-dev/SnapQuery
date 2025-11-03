# Screen Sharing Stealth Mode

SnapQuery now includes advanced screen sharing stealth capabilities to make the application completely invisible during video calls on platforms like Zoom, Google Meet, Microsoft Teams, WebEx, and others.

## How It Works

### Windows API Integration

The application uses Windows-specific APIs to exclude windows from screen capture:

1. **SetWindowDisplayAffinity API**
   - Uses `WDA_EXCLUDED_FROM_CAPTURE` flag (0x11)
   - Marks windows as excluded from screen capture APIs
   - Supported on Windows 10 version 2004 (build 19041) and later
   - Works with most screen sharing/capture applications

2. **Window Flag Optimization**
   - Combines with `Qt.WindowType.Tool` flag
   - Uses transparency and overlay techniques
   - Hides from taskbar and Alt+Tab simultaneously

## Supported Platforms

The screen sharing exclusion works with:
- ✅ Zoom
- ✅ Microsoft Teams
- ✅ Google Meet
- ✅ WebEx
- ✅ Discord
- ✅ Skype
- ✅ Any application using Windows Screen Capture API

## Configuration

Enable/disable screen sharing stealth in `config/config.json`:

```json
{
    "stealth_mode": {
        "hide_from_screen_sharing": true,
        "hide_from_zoom_teams_meet": true,
        "hide_from_screen_share": true
    }
}
```

## Technical Implementation

### Windows API Call

```python
SetWindowDisplayAffinity(hwnd, WDA_EXCLUDED_FROM_CAPTURE)
```

This API tells Windows to exclude the window from:
- Screen capture APIs
- Screen sharing applications
- Screen recording tools
- Screenshot tools that use Windows capture APIs

### When Applied

The exclusion is applied:
- On window creation
- When window is shown
- After window flags are changed
- On window state changes

## Limitations

1. **Windows Version**: Requires Windows 10 version 2004 or later
2. **Screen Recording Tools**: Some advanced tools may bypass this
3. **Manual Recording**: Hardware screen capture (external devices) still works
4. **Application Compatibility**: Some older applications may not respect this flag

## Testing

To test if it works:

1. Open SnapQuery
2. Start a Zoom/Teams/Meet call
3. Share your screen
4. The SnapQuery window should not appear in the shared screen
5. Try taking a screenshot - SnapQuery window should be excluded

## Best Practices

1. **Keep stealth enabled**: Leave `hide_from_screen_sharing: true` enabled
2. **Test before important calls**: Verify it works with your video platform
3. **Monitor updates**: Windows updates may affect compatibility
4. **Use in combination**: Works best with other stealth features enabled

## Troubleshooting

### Window still appears in screen share

1. Check Windows version (must be 10 version 2004+)
2. Verify configuration: `hide_from_screen_sharing: true`
3. Restart the application
4. Check if video platform is using latest screen capture methods

### Error messages

If you see "Error setting window display affinity":
- Your Windows version may not support this API
- Update Windows to latest version
- The window handle may not be valid yet (normal on startup)

## Security Notes

- This feature is designed for legitimate privacy needs
- Use responsibly and in accordance with platform terms of service
- Some organizations may have policies regarding screen sharing tools
- Always respect your organization's IT policies

