# Quick Start Guide - Running SnapQuery

## Step 1: Install Python Dependencies

Open PowerShell or Command Prompt in the project directory and run:

```bash
pip install -r requirements.txt
```

This will install:
- PyQt6 (GUI framework)
- Pillow (Image processing)
- mss (Screenshot library)
- openai (OpenAI API)
- pyyaml (Config file support)

## Step 2: Configure API Key

1. Open `config/config.json` in a text editor
2. Add your OpenAI API key:
   ```json
   {
       "api_provider": "openai",
       "api_key": "sk-your-actual-api-key-here",
       "model": "gpt-4-vision-preview",
       "max_tokens": 1000,
       "temperature": 0.7,
       "allow_text_only_queries": true,
       "screenshot_quality": 0.85
   }
   ```

**Getting an OpenAI API Key:**
- Visit https://platform.openai.com/api-keys
- Sign up or log in
- Create a new API key
- Copy and paste it into the config file

## Step 3: Run the Application

From the project root directory, run:

```bash
python main.py
```

Or on some systems:

```bash
python3 main.py
```

## Step 4: Using the Application

1. **Capture Screenshot**: Click "📷 Capture Screenshot" button (or use **"💬 Ask Text Question"** to skip screenshots if enabled)
2. **Enter Prompt**: Type your question about the screenshot or the topic you want to ask about
3. **Analyze**: Click "🔍 Analyze with AI" button
4. **View Response**: Read the AI response in the output area
5. **Copy**: Click "📋 Copy" to copy response to clipboard

## Troubleshooting

### "No module named 'PyQt6'"
- Make sure you ran `pip install -r requirements.txt`
- Try: `pip install PyQt6 Pillow mss openai pyyaml`

### "API key not configured"
- Make sure `config/config.json` has your API key
- Check that the key starts with "sk-"

### "Failed to capture screenshot"
- Make sure the app has necessary permissions
- Try running as administrator

### Python not found
- Make sure Python 3.8+ is installed
- Check with: `python --version`
- If needed, use `python3` instead of `python`

## Alternative: Using Virtual Environment (Recommended)

For cleaner dependency management:

```bash
# Create virtual environment
python -m venv venv

# Activate it (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate it (Windows CMD)
venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt

# Run application
python main.py
```

