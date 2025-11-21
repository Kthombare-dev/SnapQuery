# SnapQuery

A Windows desktop application built with Python that lets you capture screenshots, add prompts, and get AI-generated answers based on screenshot content using AI Vision APIs (OpenAI, Gemini, etc.).

## Features

### MVP Features ✅
- **Screenshot Capture**: Capture full screen screenshots with one click
- **AI Analysis**: Send screenshots with custom prompts to AI Vision models
- **Clean UI**: Modern PyQt6 interface with organized sections
- **Response Display**: Scrollable response view with copy functionality
- **Error Handling**: Comprehensive error handling and user feedback
- **Configuration**: Easy configuration via JSON file
- **Text-Only Questions**: Skip screenshots entirely and ask pure text prompts

### Planned Features
- 🔜 Hotkey for instant screenshot capture
- 🔜 Region selection for partial screenshots
- 🔜 Conversation history
- 🔜 Multiple AI provider support (Gemini, etc.)
- 🔜 System tray support

## Requirements

- Python 3.8 or higher
- Windows 10/11
- OpenAI API key (or other supported provider)

## Installation

1. **Clone or download this repository**

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API key:**
   - Open `config/config.json`
   - Add your OpenAI API key:
     ```json
     {
         "api_provider": "openai",
         "api_key": "your-api-key-here",
         "model": "gpt-4-vision-preview",
         "max_tokens": 1000,
         "temperature": 0.7,
         "allow_text_only_queries": true,
         "screenshot_quality": 0.85
     }
     ```

## Usage

1. **Run the application:**
   ```bash
   python main.py
   ```

2. **Capture a screenshot:**
   - Click the "📷 Capture Screenshot" button
   - Or click **"💬 Ask Text Question"** to skip screenshots (if enabled)
   - A preview will appear when a screenshot is captured

3. **Enter your prompt:**
   - Type your question or prompt about the screenshot
   - Example: "What's on this screen?" or "Explain this error message"

4. **Analyze:**
   - Click "🔍 Analyze with AI"
   - Wait for the AI response

5. **Copy response:**
   - Click "📋 Copy" to copy the response to clipboard

## Configuration

The `config/config.json` file contains all configuration options:

- `api_provider`: AI provider to use (currently "openai")
- `api_key`: Your API key (keep this secure!)
- `model`: Model name (e.g., "gpt-4-vision-preview")
- `max_tokens`: Maximum response length
- `temperature`: Sampling temperature (0.0-1.0)
- `allow_text_only_queries`: Set to `true` to enable text-only questions (no screenshot required)
- `screenshot_quality`: JPEG quality for screenshots (0.0-1.0)

## Project Structure

```
SnapQuery/
├── src/
│   ├── ui/
│   │   ├── __init__.py
│   │   └── main_window.py       # Main PyQt6 window
│   ├── core/
│   │   ├── __init__.py
│   │   ├── screenshot.py        # Screenshot capture logic
│   │   ├── ai_client.py         # Abstract AI client base
│   │   ├── openai_client.py    # OpenAI implementation
│   │   └── ai_factory.py        # AI client factory
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py          # Configuration management
│   └── utils/
│       └── __init__.py
├── config/
│   └── config.json              # User configuration
├── requirements.txt
├── main.py                      # Application entry point
└── README.md
```

## Technology Stack

- **Python 3.8+**: Core language
- **PyQt6**: Modern GUI framework
- **Pillow (PIL)**: Image processing
- **mss**: Fast screenshot capture
- **OpenAI API**: AI Vision capabilities

## Getting an OpenAI API Key

1. Visit [OpenAI Platform](https://platform.openai.com/)
2. Sign up or log in
3. Go to API Keys section
4. Create a new API key
5. Copy and paste it into `config/config.json`

**Note**: Keep your API key secure! Don't commit it to version control.

## Troubleshooting

### "Failed to capture screenshot"
- Make sure the application has necessary permissions
- Try running as administrator if needed

### "API client is not properly configured"
- Check that your API key is correctly set in `config/config.json`
- Ensure the API key is valid and has credits

### "Error loading config"
- Make sure `config/config.json` exists and is valid JSON
- The app will create a default config if missing

## Contributing

This is a modular project designed for easy extension:
- Add new AI providers by implementing the `AIClient` interface
- Add new UI features in the `ui` module
- Extend screenshot capabilities in `core/screenshot.py`

## License

This project is open source and available for modification and personal use.

## Future Enhancements

- Region selection for partial screenshots
- Global hotkey support
- Conversation history
- Multiple AI provider support (Gemini, Claude, etc.)
- Image annotation tools
- Export conversations
- System tray integration

