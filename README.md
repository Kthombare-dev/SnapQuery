# SnapQuery 🕵️⚡

> **Stealth AI Coding Assistant & Problem Solver** (Interview Coder Alternative)

SnapQuery is a fast, stealthy, frameless Windows desktop application built with Python and PyQt6. It captures problem statements, auto-scrolls websites, and generates clean solutions split into solution code, talking points, and complexity analysis using free Google Gemini AI models.

---

## 🌟 Key Features

- 🥷 **Stealth & Screen-Share Exclusion**: Excludes window capture from Zoom, Teams, Meet, and Discord screen sharing using `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)`.
- 📜 **Full-Page Website Auto-Scroll (`Ctrl+Shift+A`)**: Automatically scrolls web pages down to capture long problem statements till the end section.
- 💻 **Interview Coder Tabbed Solution Viewer**:
  - **Tab 1: 💻 Solution Code**: Formatted code + 1-click `📋 Copy Code (Ctrl+Shift+C)` for LeetCode/CoderPad.
  - **Tab 2: 🧠 Approach & Talking Points**: Step-by-step logic to speak out loud during interviews.
  - **Tab 3: ⏱️ Complexity Analysis**: Big-O Time & Space breakdown ($O(N)$, $O(1)$).
  - **Tab 4: 📝 Full Transcript**: Complete response log with follow-up Q&A input.
- 🔒 **Secure `.env` Architecture**: API keys are loaded via `.env` and kept 100% private from git repositories.
- 🤖 **Free Gemini AI Tier**: Standardized on Google Gemini 3.1 Flash Lite (1,500 requests/day free quota).

---

## ⌨️ Interview Coder Keyboard Shortcuts

| Shortcut | Feature |
|---|---|
| **`Ctrl+B`** | **Toggle Show/Hide Overlay Window (Stealth Toggle)** |
| **`Ctrl+H`** or **`Ctrl+S`** | **Capture Problem Screenshot** |
| **`Ctrl+Shift+A`** | **Auto-Scroll Full Page Website Capture** |
| **`Ctrl+Enter`** | **Generate AI Solution** |
| **`Ctrl+Shift+C`** | **1-Click Copy Clean Solution Code (for LeetCode/CoderPad)** |
| **`Ctrl+Shift+F`** | **Ask Follow-up Question** |
| **`Ctrl+R`** | **Reset Application / Clear Solution** |
| **`Ctrl+Q`** | **Quit Application** |
| **`F1`** | **Show Shortcuts Help** |

---

## 🚀 Quick Start & Installation

### Option A: Standalone Windows App (No Python Required)
1. Go to [GitHub Releases](https://github.com/your-username/SnapQuery/releases).
2. Download `SnapQuery-v1.0-Windows.zip`.
3. Extract the folder and launch `SnapQuery.exe`.

### Option B: Run from Source (Developers)

1. **Clone Repository**:
   ```bash
   git clone https://github.com/your-username/SnapQuery.git
   cd SnapQuery
   ```

2. **Set up Virtual Environment & Dependencies**:
   ```bash
   uv venv
   .venv\Scripts\activate
   uv pip install -r requirements.txt
   ```

3. **Configure API Key (`.env`)**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) and add it to `.env`:
     ```env
     GEMINI_API_KEY=your_gemini_api_key_here
     ```

4. **Launch Application**:
   ```bash
   python main.py
   ```

---

## 🔒 Security & Privacy Notice
Your `.env` file containing API keys is excluded by `.gitignore` and is **never** committed or uploaded.

---

## 📜 License
Open-source under the MIT License.
