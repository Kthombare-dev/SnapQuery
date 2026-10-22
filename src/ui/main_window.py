"""Main window UI for SnapQuery application."""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLabel, QMessageBox,
    QScrollArea, QProgressBar, QFrame, QApplication,
    QSystemTrayIcon, QMenu, QTabWidget, QTabBar
)

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer, QEvent, QPoint
import sys
from PyQt6.QtGui import (
    QPixmap, QImage, QFont, QIcon, QAction, 
    QKeySequence, QShortcut, QKeyEvent
)
from PIL import Image
import io

from ..core.screenshot import ScreenshotCapture
from ..core.scrolling_screenshot import ScrollingScreenshotCapture
from ..core.ai_factory import AIFactory
from ..config.settings import ConfigManager
from ..utils.capture_blocker import (
    block_window_from_capture,
    get_window_handle,
    is_windows_version_supported
)

from ..utils.global_hotkeys import GlobalHotkeyManager
from ..utils.code_extractor import extract_code_block, parse_solution_sections
from .animated_logo import AnimatedLogo
from .app_icon import get_app_icon
from .region_selector import RegionSelector



class ScrollingCaptureThread(QThread):
    """Thread for running auto-scrolling full-page website screenshot capture."""
    
    finished = pyqtSignal(object)  # Emits PIL Image object
    progress = pyqtSignal(int, int) # Emits current_step, total_steps
    error = pyqtSignal(str)     # Emits error message

    def __init__(self, max_scrolls=12, scroll_delay=0.45):
        super().__init__()
        self.max_scrolls = max_scrolls
        self.scroll_delay = scroll_delay

    def run(self):
        try:
            capturer = ScrollingScreenshotCapture()
            
            def on_progress(curr, total):
                self.progress.emit(curr, total)
                
            img = capturer.capture_scrolling_fullpage(
                max_scrolls=self.max_scrolls,
                scroll_delay=self.scroll_delay,
                progress_callback=on_progress
            )
            if img:
                self.finished.emit(img)
            else:
                self.error.emit("Failed to capture scrolling full-page screenshot.")
        except Exception as e:
            self.error.emit(f"Scrolling capture error: {str(e)}")


class AIAnalysisThread(QThread):
    """Thread for running AI analysis to keep UI responsive."""
    
    finished = pyqtSignal(str)  # Emits the response text
    error = pyqtSignal(str)  # Emits error message
    
    def __init__(self, ai_client, image: Image.Image | None, prompt: str, config: ConfigManager):
        super().__init__()
        self.ai_client = ai_client
        self.image = image
        self.prompt = prompt
        self.config = config
    
    def run(self):
        """Run AI analysis in background thread."""
        try:
            if not self.ai_client:
                self.error.emit("AI client is not initialized. Please check configuration.")
                return
            
            response = self.ai_client.analyze_image(
                self.image,
                self.prompt,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature
            )
            if response:
                self.finished.emit(response)
            else:
                self.error.emit("Failed to get response from AI. Check your API key and connection.")
        except Exception as e:
            import traceback
            error_msg = f"Analysis error: {str(e)}\n\n{traceback.format_exc()}"
            print(f"AIAnalysisThread error: {error_msg}")
            self.error.emit(f"Error: {str(e)}")


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self, show_window=False):
        super().__init__()
        self.config = ConfigManager()
        self.screenshot_capture = ScreenshotCapture()
        self.region_selector = None
        self.ai_client = None
        self.current_image = None
        self.analysis_thread = None
        self.tray_icon = None
        self.current_step = 1  # 1: Capture, 2: Prompt, 3: Response
        self._last_followup_question = None

        
        self._allow_text_only = self.config.get("allow_text_only_queries", True)
        self._text_only_mode = False
        stealth_config = self.config.get("stealth_mode", {})
        self._notifications_disabled = stealth_config.get("disable_notifications", False)
        self._dialogs_disabled = stealth_config.get("suppress_error_dialogs", False)

        self._init_ai_client()
        self._init_ui()
        self._init_system_tray()
        self._init_global_hotkeys()
        self._check_configuration()
        self._is_mini_mode = False
        self._normal_geometry = None
        
        # Keep window minimized by default, not hidden
        # Window will stay minimized in taskbar or system tray
        if not show_window:
            self.showMinimized()  # Minimize instead of hide
        else:
            self.show()
    
    def _init_ai_client(self):
        """Initialize AI client from configuration."""
        try:
            self.ai_client = AIFactory.create_client(self.config)
        except Exception as e:
            try:
                cfg_path = str(self.config.config_path)
            except Exception:
                cfg_path = "your config file"
            self._show_dialog(
                "warning",
                "Configuration Error",
                f"Failed to initialize AI client: {str(e)}\n\nPlease set your API key in:\n{cfg_path}"
            )
    
    def _init_ui(self):
        """Initialize UI components."""
        self.setWindowTitle("SnapQuery - AI Screenshot Analysis")
        
        # Start with compact size for step 1
        self.setMinimumSize(350, 200)
        self.resize(400, 250)
        
        # Position window in top-left corner
        self._position_top_left()
        
        # Apply stealth mode window flags
        stealth_config = self.config.get("stealth_mode", {})
        invisible_taskbar = stealth_config.get("invisible_in_taskbar", True)
        invisible_alt_tab = stealth_config.get("invisible_in_alt_tab", True)
        hide_screen_share = stealth_config.get("hide_from_screen_share", True)
        
        # Build window flags based on stealth configuration
        flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        if invisible_taskbar or invisible_alt_tab:
            flags |= Qt.WindowType.Tool  # Hide from taskbar and Alt+Tab
        if hide_screen_share:
            # Additional flags to hide from screen recording
            flags |= Qt.WindowType.WindowStaysOnTopHint
        # Make the window click-through if enabled
        if stealth_config.get("click_through_windows", False):
            flags |= Qt.WindowType.WindowTransparentForInput
        
        self.setWindowFlags(flags)
        
        # Make window transparent with semi-transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Apply dark glass styling: blackish translucent panel with rounded corners
        self.setStyleSheet("""
            QMainWindow {
                background-color: transparent;
                border: none;
            }
            QWidget {
                background-color: transparent;
            }
            QFrame#backgroundFrame {
                background-color: rgba(15, 15, 20, 180);
                border: 1px solid rgba(255, 255, 255, 25);
                border-radius: 12px;
            }
            QFrame {
                background-color: transparent;
                border: none;
            }
            QPushButton {
                background-color: rgba(70, 130, 180, 180);
                color: white;
                border: 1px solid rgba(100, 150, 200, 150);
                border-radius: 5px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(70, 130, 180, 220);
                border: 1px solid rgba(100, 150, 200, 200);
            }
            QPushButton:pressed {
                background-color: rgba(50, 100, 150, 240);
            }
            QTextEdit {
                background-color: rgba(0, 0, 0, 0);
                color: white;
                border: 1px solid rgba(150, 150, 150, 100);
                border-radius: 3px;
            }
            QTextEdit:focus {
                border: 1px solid rgba(100, 150, 200, 150);
            }
            QLabel {
                background-color: transparent;
                color: white;
            }
            QProgressBar {
                background-color: transparent;
                border: 1px solid rgba(150, 150, 150, 80);
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background-color: rgba(70, 130, 180, 200);
            }
        """)
        
        # Block window from screen capture/sharing (Zoom, Teams, Meet, etc.)
        # This must be done after window is created
        self._block_from_screen_capture()
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Create background glass frame container
        outer_layout = QVBoxLayout(central_widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        self.background_frame = QFrame()
        self.background_frame.setObjectName("backgroundFrame")
        outer_layout.addWidget(self.background_frame)

        # Main layout inside glass frame
        main_layout = QVBoxLayout(self.background_frame)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Compact title with minimize button
        title_layout = QHBoxLayout()
        # Animated logo + title
        logo = AnimatedLogo()
        title_layout.addWidget(logo)
        title_label = QLabel("SnapQuery")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        # Minimize to tray button (smaller)
        minimize_btn = QPushButton("⊖")
        minimize_btn.setMaximumWidth(30)
        minimize_btn.setMaximumHeight(25)
        minimize_btn.clicked.connect(self._toggle_mini_mode)
        title_layout.addWidget(minimize_btn)
        
        # Close / Quit button
        close_btn = QPushButton("✕")
        close_btn.setMaximumWidth(30)
        close_btn.setMaximumHeight(25)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(200, 60, 60, 160);
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: rgba(220, 50, 50, 220);
            }
            QPushButton:pressed {
                background-color: rgba(180, 30, 30, 255);
            }
        """)
        close_btn.clicked.connect(QApplication.quit)
        title_layout.addWidget(close_btn)
        
        main_layout.addLayout(title_layout)
        self.minimize_btn = minimize_btn
        self.close_btn = close_btn

        
        # Step 1: Screenshot section (visible initially)
        self.screenshot_frame = QFrame()
        self.screenshot_frame.setFrameStyle(QFrame.Shape.NoFrame)  # No frame for transparency
        screenshot_layout = QVBoxLayout(self.screenshot_frame)
        
        if self._allow_text_only:
            step1_text = "Step 1: Capture Screenshot or Ask a Question"
        else:
            step1_text = "Step 1: Capture Screenshot"
        step1_label = QLabel(step1_text)
        step1_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        screenshot_layout.addWidget(step1_label)
        
        capture_btn_layout = QHBoxLayout()
        
        scroll_btn = QPushButton("📜 Full Page Auto-Scroll (Ctrl+Shift+A)")
        scroll_btn.setMinimumHeight(45)
        scroll_btn.clicked.connect(self._capture_scrolling_screenshot)
        capture_btn_layout.addWidget(scroll_btn)
        self.scroll_btn = scroll_btn  # Store reference
        
        screenshot_btn = QPushButton("📷 Full Screen (Ctrl+S)")
        screenshot_btn.setMinimumHeight(45)
        screenshot_btn.clicked.connect(self._capture_screenshot)
        capture_btn_layout.addWidget(screenshot_btn)
        self.screenshot_btn = screenshot_btn
        
        screenshot_layout.addLayout(capture_btn_layout)


        
        # Screenshot preview (hidden initially, shown after capture)
        self.screenshot_label = QLabel()
        self.screenshot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.screenshot_label.setMinimumHeight(120)
        self.screenshot_label.setMaximumHeight(150)
        self.screenshot_label.setText("No screenshot captured")
        self.screenshot_label.setStyleSheet("border: 1px solid rgba(150, 150, 150, 100); background-color: transparent;")
        self.screenshot_label.setVisible(False)
        screenshot_layout.addWidget(self.screenshot_label)
        
        # Action buttons after capture (hidden initially)
        step1_actions = QHBoxLayout()
        
        # Skip to analysis (no prompt)
        self.analyze_direct_btn = QPushButton("🔍 Analyze Directly (Ctrl+Enter)")
        self.analyze_direct_btn.setMinimumHeight(35)
        self.analyze_direct_btn.clicked.connect(self._analyze_without_prompt)
        self.analyze_direct_btn.setVisible(False)
        step1_actions.addWidget(self.analyze_direct_btn)
        
        # Or enter prompt
        self.next_to_prompt_btn = QPushButton("✏️ Add Prompt (Ctrl+N)")
        self.next_to_prompt_btn.setMinimumHeight(35)
        self.next_to_prompt_btn.clicked.connect(self._move_to_prompt_step)
        self.next_to_prompt_btn.setVisible(False)
        step1_actions.addWidget(self.next_to_prompt_btn)
        
        if self._allow_text_only:
            self.text_only_btn = QPushButton("💬 Ask Text Question (Ctrl+N)")
            self.text_only_btn.setMinimumHeight(35)
            self.text_only_btn.clicked.connect(self._start_text_only_flow)
            step1_actions.addWidget(self.text_only_btn)
        else:
            self.text_only_btn = None
        
        screenshot_layout.addLayout(step1_actions)
        
        main_layout.addWidget(self.screenshot_frame)
        
        # Step 2: Prompt section (hidden initially)
        self.prompt_frame = QFrame()
        self.prompt_frame.setFrameStyle(QFrame.Shape.NoFrame)  # No frame for transparency
        self.prompt_frame.setVisible(False)
        prompt_layout = QVBoxLayout(self.prompt_frame)
        
        step2_label = QLabel("Step 2: Enter Your Question")
        step2_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        prompt_layout.addWidget(step2_label)
        
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Type your question here...")
        self.prompt_input.setMinimumHeight(80)
        self.prompt_input.setMaximumHeight(100)
        prompt_layout.addWidget(self.prompt_input)
        
        # Submit button (in prompt section)
        submit_btn = QPushButton("🔍 Analyze (Ctrl+Enter)")
        submit_btn.setMinimumHeight(40)
        submit_btn.clicked.connect(self._analyze_screenshot)
        prompt_layout.addWidget(submit_btn)
        self.submit_btn = submit_btn  # Store reference
        
        main_layout.addWidget(self.prompt_frame)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # Step 3: Response / Solution section (hidden initially)
        self.response_frame = QFrame()
        self.response_frame.setFrameStyle(QFrame.Shape.NoFrame)
        self.response_frame.setVisible(False)
        response_layout = QVBoxLayout(self.response_frame)
        
        step3_label = QLabel("Step 3: Solution & Problem Analysis")
        step3_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        response_layout.addWidget(step3_label)
        
        # Tabbed Solution Viewer matching Interview Coder
        self.solution_tabs = QTabWidget()
        self.solution_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(255, 255, 255, 30);
                background-color: rgba(10, 10, 15, 200);
                border-radius: 6px;
            }
            QTabBar::tab {
                background: rgba(30, 30, 40, 180);
                color: #ddd;
                padding: 8px 14px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: rgba(70, 130, 180, 220);
                color: white;
            }
        """)

        # Tab 1: Solution Code
        self.code_tab = QWidget()
        code_layout = QVBoxLayout(self.code_tab)
        self.code_output = QTextEdit()
        self.code_output.setReadOnly(True)
        self.code_output.setPlaceholderText("Solution code will appear here...")
        self.code_output.setStyleSheet("font-family: Consolas, monospace; font-size: 13px; color: #a6e22e; background-color: rgba(5, 5, 10, 220);")
        code_layout.addWidget(self.code_output)
        
        copy_code_btn = QPushButton("📋 Copy Solution Code (Ctrl+Shift+C)")
        copy_code_btn.setMinimumHeight(32)
        copy_code_btn.clicked.connect(self._copy_code_only)
        self.copy_code_btn = copy_code_btn  # Store reference for responsive text
        code_layout.addWidget(copy_code_btn)

        
        self.solution_tabs.addTab(self.code_tab, "💻 Solution Code")

        # Tab 2: Approach & Explanation
        self.approach_tab = QWidget()
        approach_layout = QVBoxLayout(self.approach_tab)
        self.approach_output = QTextEdit()
        self.approach_output.setReadOnly(True)
        self.approach_output.setPlaceholderText("Thought process & approach explanation...")
        self.approach_output.setStyleSheet("font-size: 12px; color: #f8f8f2;")
        approach_layout.addWidget(self.approach_output)
        self.solution_tabs.addTab(self.approach_tab, "🧠 Approach & Talking Points")

        # Tab 3: Complexity Analysis
        self.complexity_tab = QWidget()
        complexity_layout = QVBoxLayout(self.complexity_tab)
        self.complexity_output = QTextEdit()
        self.complexity_output.setReadOnly(True)
        self.complexity_output.setPlaceholderText("Time & Space Complexity analysis...")
        self.complexity_output.setStyleSheet("font-size: 13px; font-weight: bold; color: #66d9ef;")
        complexity_layout.addWidget(self.complexity_output)
        self.solution_tabs.addTab(self.complexity_tab, "⏱️ Complexity Analysis")

        # Tab 4: Full Response Transcript
        self.transcript_tab = QWidget()
        transcript_layout = QVBoxLayout(self.transcript_tab)
        self.response_output = QTextEdit()
        self.response_output.setReadOnly(True)
        self.response_output.setPlaceholderText("Full AI response transcript...")
        self.response_output.setStyleSheet("font-size: 12px; color: #f8f8f2;")
        transcript_layout.addWidget(self.response_output)
        self.solution_tabs.addTab(self.transcript_tab, "📝 Full Transcript")

        response_layout.addWidget(self.solution_tabs)

        
        # Follow-up prompt area to continue from the same response
        followup_label = QLabel("Continue: Ask a follow-up question")
        followup_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        response_layout.addWidget(followup_label)

        self.followup_input = QTextEdit()
        self.followup_input.setPlaceholderText("Type a follow-up prompt and click Analyze")
        self.followup_input.setMinimumHeight(70)
        self.followup_input.setMaximumHeight(120)
        response_layout.addWidget(self.followup_input)

        followup_actions = QHBoxLayout()
        self.followup_analyze_btn = QPushButton("🔁 Analyze Follow-up")
        self.followup_analyze_btn.setMinimumHeight(32)
        self.followup_analyze_btn.clicked.connect(lambda: self._analyze_screenshot_from_followup())
        followup_actions.addWidget(self.followup_analyze_btn)
        response_layout.addLayout(followup_actions)

        # Action buttons for response
        response_buttons = QHBoxLayout()
        copy_btn = QPushButton("📋 Copy (Ctrl+C)")
        copy_btn.clicked.connect(self._copy_response)
        self.copy_btn = copy_btn  # Store reference
        response_buttons.addWidget(copy_btn)
        
        # Reset button to start over
        self.reset_btn = QPushButton("🔄 Start Over")
        self.reset_btn.clicked.connect(self._reset_workflow)
        response_buttons.addWidget(self.reset_btn)
        
        response_layout.addLayout(response_buttons)
        
        main_layout.addWidget(self.response_frame)
        
        # Status bar
        self.statusBar().showMessage(self._step1_status_message())
        
        # Set tab order for keyboard navigation
        self._set_tab_order()
        
        # Initialize keyboard shortcuts
        self._init_keyboard_shortcuts()

        # Enable drag-to-move across the interface (post-UI setup)
        try:
            self.installEventFilter(self)
            self.setMouseTracking(True)
            self.background_frame.installEventFilter(self)
            self.background_frame.setMouseTracking(True)
            self._drag_active = False
            self._drag_offset = None
            # Resizing state
            self._resize_active = False
            self._resize_edges = {"left": False, "right": False, "top": False, "bottom": False}
            self._resize_start_geom = None
            self._resize_start_pos = None
            # Extend to most child widgets for easy dragging
            self._enable_drag_anywhere()
        except Exception:
            pass

    def _analyze_screenshot_from_followup(self):
        """Trigger analysis from the follow-up prompt while staying on step 3."""
        prompt_text = ""
        try:
            prompt_text = self.followup_input.toPlainText().strip()
        except Exception:
            pass
        if not prompt_text:
            return

        # Include recent conversation context
        recent_context = ""
        try:
            recent_context = self.response_output.toPlainText().strip()
        except Exception:
            pass

        if recent_context:
            augmented_prompt = (
                f"Context of Previous Conversation and Recent Answer:\n{recent_context}\n\n"
                f"User Follow-up Question: {prompt_text}\n\n"
                f"Please answer the user's follow-up question directly referring to the previous conversation and recent answer."
            )
        else:
            augmented_prompt = prompt_text

        self._last_followup_question = prompt_text
        try:
            self.followup_input.clear()
        except Exception:
            pass

        # Run analysis using the follow-up text with context
        self._analyze_screenshot(use_default_prompt=False, override_prompt=augmented_prompt)


    def _enable_drag_anywhere(self):
        try:
            # Install event filters on non-text interactive children to allow dragging
            exclude_types = (QTextEdit, QPushButton, QProgressBar, QScrollArea, QTabWidget, QTabBar)
            root = self.centralWidget()
            if root is None:
                return
            for w in root.findChildren(QWidget):
                if isinstance(w, exclude_types):
                    continue
                try:
                    w.installEventFilter(self)
                    w.setMouseTracking(True)
                except Exception:
                    pass
        except Exception:
            pass

    def eventFilter(self, obj, event):
        try:
            if isinstance(obj, (QTextEdit, QPushButton, QProgressBar, QScrollArea, QTabWidget, QTabBar)):
                return False

            RESIZE_MARGIN = 8
            if event.type() == QEvent.Type.MouseButtonPress:

                if hasattr(event, 'button') and event.button() == Qt.MouseButton.LeftButton:
                    gp = getattr(event, 'globalPosition', None)
                    if gp is not None:
                        gpt = gp().toPoint()
                        # Determine if starting resize (near edges)
                        edges = self._detect_resize_edges(gpt, RESIZE_MARGIN)
                        if any(edges.values()):
                            self._resize_active = True
                            self._resize_edges = edges
                            self._resize_start_geom = self.frameGeometry()
                            self._resize_start_pos = gpt
                            return True
                        # Otherwise start dragging
                        top_left = self.frameGeometry().topLeft()
                        self._drag_offset = gpt - top_left
                        self._drag_active = True
                        return True
            if event.type() == QEvent.Type.MouseMove:
                gp = getattr(event, 'globalPosition', None)
                if gp is not None:
                    gpt = gp().toPoint()
                    # Update cursor when hovering near edges (not dragging/resizing)
                    if not self._drag_active and not self._resize_active:
                        self._update_resize_cursor(gpt, RESIZE_MARGIN)
                    # Handle resizing
                    if self._resize_active and self._resize_start_geom is not None and self._resize_start_pos is not None:
                        self._perform_resize(gpt)
                        return True
                    # Handle dragging
                    if self._drag_active and self._drag_offset is not None:
                        new_top_left = gpt - self._drag_offset
                        self.move(new_top_left)
                        return True
            if event.type() == QEvent.Type.MouseButtonRelease:
                if self._drag_active:
                    self._drag_active = False
                    self._drag_offset = None
                    return True
                if self._resize_active:
                    self._resize_active = False
                    self._resize_start_geom = None
                    self._resize_start_pos = None
                    return True
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def _detect_resize_edges(self, global_pos: QPoint, margin: int):
        geom = self.frameGeometry()
        left = abs(global_pos.x() - geom.left()) <= margin
        right = abs(global_pos.x() - geom.right()) <= margin
        top = abs(global_pos.y() - geom.top()) <= margin
        bottom = abs(global_pos.y() - geom.bottom()) <= margin
        return {"left": left, "right": right, "top": top, "bottom": bottom}

    def _update_resize_cursor(self, global_pos: QPoint, margin: int):
        edges = self._detect_resize_edges(global_pos, margin)
        cursor = None
        if (edges["left"] and edges["top"]) or (edges["right"] and edges["bottom"]):
            cursor = Qt.CursorShape.SizeFDiagCursor
        elif (edges["right"] and edges["top"]) or (edges["left"] and edges["bottom"]):
            cursor = Qt.CursorShape.SizeBDiagCursor
        elif edges["left"] or edges["right"]:
            cursor = Qt.CursorShape.SizeHorCursor
        elif edges["top"] or edges["bottom"]:
            cursor = Qt.CursorShape.SizeVerCursor
        if cursor is not None:
            self.setCursor(cursor)
        else:
            self.unsetCursor()

    def _perform_resize(self, global_pos: QPoint):
        geom = self._resize_start_geom
        start = self._resize_start_pos
        dx = global_pos.x() - start.x()
        dy = global_pos.y() - start.y()

        new_left = geom.left()
        new_top = geom.top()
        new_right = geom.right()
        new_bottom = geom.bottom()

        if self._resize_edges.get("left"):
            new_left = geom.left() + dx
        if self._resize_edges.get("right"):
            new_right = geom.right() + dx
        if self._resize_edges.get("top"):
            new_top = geom.top() + dy
        if self._resize_edges.get("bottom"):
            new_bottom = geom.bottom() + dy

        min_w = max(self.minimumWidth(), 200)
        min_h = max(self.minimumHeight(), 120)

        # Compute new rect while enforcing minimum size
        new_x = min(new_left, new_right)
        new_y = min(new_top, new_bottom)
        new_w = abs(new_right - new_left)
        new_h = abs(new_bottom - new_top)

        if new_w < min_w:
            if self._resize_edges.get("left"):
                new_x = geom.right() - min_w
            new_w = min_w
        if new_h < min_h:
            if self._resize_edges.get("top"):
                new_y = geom.bottom() - min_h
            new_h = min_h

        self.setGeometry(new_x, new_y, new_w, new_h)

    def _init_global_hotkeys(self):
        """Register global hotkeys (Windows-only) so shortcuts work without focus."""
        self._hotkeys = GlobalHotkeyManager()
        ks = self.config.get("keyboard_shortcuts", {})

        # Interview Coder Stealth Toggle: Ctrl+B (Show/Hide Window Overlay)
        self._hotkeys.register("Ctrl+B", lambda: QTimer.singleShot(0, self._toggle_visibility))

        # Capture screenshot: Ctrl+S or Ctrl+H (Interview Coder shortcut)
        self._hotkeys.register(ks.get("capture_screenshot", "Ctrl+S"), lambda: self._capture_screenshot())
        self._hotkeys.register("Ctrl+H", lambda: self._capture_screenshot())

        # Auto-scroll full page capture: Ctrl+Shift+A
        self._hotkeys.register("Ctrl+Shift+A", lambda: self._capture_scrolling_screenshot())

        # Analyze / Generate Solution: Ctrl+Enter / Ctrl+Return
        self._hotkeys.register(ks.get("analyze", "Ctrl+Enter"), lambda: self._analyze_screenshot(use_default_prompt=(self.current_step == 1)))
        self._hotkeys.register("Ctrl+Return", lambda: self._analyze_screenshot(use_default_prompt=(self.current_step == 1)))

        # 1-Click Copy Code: Ctrl+Shift+C
        self._hotkeys.register("Ctrl+Shift+C", lambda: QTimer.singleShot(0, self._copy_code_only))

        # Reset Workflow: Ctrl+R
        self._hotkeys.register("Ctrl+R", lambda: QTimer.singleShot(0, self._reset_workflow))

        # Next step / text-only question: Ctrl+N
        self._hotkeys.register(ks.get("next_step", "Ctrl+N"), self._handle_global_next_step)
        if self._allow_text_only:
            self._hotkeys.register(
                ks.get("ask_text_question", "Ctrl+Shift+T"),
                lambda: QTimer.singleShot(0, self._trigger_text_only_mode)
            )
        # Analyze follow-up while on response step
        self._hotkeys.register(
            ks.get("analyze_followup", "Ctrl+Shift+F"),
            lambda: QTimer.singleShot(0, self._trigger_followup_analysis)
        )
        # Focus prompt
        self._hotkeys.register(ks.get("focus_prompt", "Ctrl+P"), lambda: self._move_to_prompt_step() if self.current_step == 1 else self._focus_prompt())
        # Hide window: Esc
        self._hotkeys.register(ks.get("hide_window", "Esc"), lambda: self.hide_window())
        # Quit: Ctrl+Q
        self._hotkeys.register(ks.get("quit", "Ctrl+Q"), lambda: QApplication.quit())
        # Help: F1
        self._hotkeys.register(ks.get("help", "F1"), lambda: self._show_keyboard_help())

    def _toggle_visibility(self):
        """Toggle window show/hide overlay (Interview Coder Ctrl+B feature)."""
        try:
            if self.isVisible() and not self.isMinimized():
                self.hide_window()
            else:
                self.show_window()
        except Exception as e:
            print(f"Error toggling visibility: {e}")


    def _focus_prompt(self):
        try:
            self.prompt_input.setFocus()
        except Exception:
            pass
    
    def _position_top_left(self):
        """Position window in top-left corner of screen."""
        screen = self.screen().availableGeometry()
        # Position at top-left with small margin
        self.move(10, 10)
    
    def _position_center(self):
        """Center window on the current screen."""
        screen_geom = self.screen().availableGeometry()
        frame_geom = self.frameGeometry()
        center_point = screen_geom.center()
        frame_geom.moveCenter(center_point)
        self.move(frame_geom.topLeft())
    
    def _move_to_prompt_step(self):
        """Move to step 2: Show prompt input, via screenshot or text-only."""
        if self.current_step != 1:
            return
        
        if self.current_image:
            self._text_only_mode = False
            self.current_step = 2
            
            # Hide step 1, show step 2
            self.screenshot_frame.setVisible(False)
            self.prompt_frame.setVisible(True)
            
            # Resize window for step 2
            self.resize(450, 220)
            self._position_top_left()
            
            self.prompt_input.setFocus()
            self.statusBar().showMessage("Step 2: Enter your question about the screenshot")
            
            # Activate window
            QTimer.singleShot(100, lambda: self.activateWindow())
        elif self._allow_text_only:
            self._start_text_only_flow()
    
    def _start_text_only_flow(self):
        """Enter step 2 without requiring a screenshot."""
        if not self._allow_text_only:
            return
        
        self._text_only_mode = True
        self.current_image = None
        self.current_step = 2
        
        self.screenshot_frame.setVisible(False)
        self.prompt_frame.setVisible(True)
        self.response_frame.setVisible(False)
        
        self.resize(450, 220)
        self._position_top_left()
        
        self.prompt_input.clear()
        self.prompt_input.setFocus()
        self.statusBar().showMessage("Step 2: Enter your text-only question")
        
        QTimer.singleShot(100, lambda: self.activateWindow())
    
    def _trigger_text_only_mode(self):
        """Ensure window is visible and start text-only flow."""
        if not self._allow_text_only:
            return
        try:
            if not self.isVisible():
                self.show_window()
        except Exception:
            pass
        self._start_text_only_flow()
    
    def _trigger_followup_analysis(self):
        """Run follow-up analysis via shortcut or hotkey."""
        if self.current_step == 3:
            self._analyze_screenshot_from_followup()
        else:
            self._analyze_screenshot()
    
    def _handle_global_next_step(self):
        """Trigger next-step/text-only flow from global Ctrl+N."""
        try:
            if not self.isVisible():
                self.show_window()
        except Exception:
            pass
        QTimer.singleShot(0, self._handle_next_step_action)

    def _handle_next_step_action(self):
        """Logic for next step action, separated for safer timer execution."""
        if self.current_step == 1 and self._allow_text_only and not self.current_image:
            # If in step 1 with no image, Ctrl+N means 'Open Text Chat'
            self._start_text_only_flow()
        else:
            self._next_step()
    
    def _analyze_without_prompt(self):
        """Analyze screenshot directly without a prompt (uses default prompt)."""
        if not self.current_image and not self._text_only_mode:
            if self._allow_text_only:
                if self.current_step == 1:
                    # Move into text-only flow before analyzing
                    self._start_text_only_flow()
                    # Wait for user to enter text before analyzing
                    return
                else:
                    # Already in prompt step - just mark as text-only
                    self._text_only_mode = True
            else:
                self._show_dialog("warning", "No Screenshot", "Please capture a screenshot first (Step 1).")
                return
        
        # Use empty prompt, which will trigger default behavior
        self._analyze_screenshot(use_default_prompt=True)
    
    def _next_step(self):
        """Move to next step based on current step."""
        if self.current_step == 1:
            self._move_to_prompt_step()
        elif self.current_step == 2:
            # Check if prompt has text, then analyze (or allow empty)
            if self.prompt_input.toPlainText().strip():
                self._analyze_screenshot()
            else:
                # Allow analyzing without prompt from step 2 as well
                self._analyze_screenshot(use_default_prompt=True)
    
    def _reset_workflow(self):
        """Reset to step 1 and start over."""
        self.current_step = 1
        self.current_image = None
        self._text_only_mode = False
        
        # Hide step 2 and 3, show step 1
        self.prompt_frame.setVisible(False)
        self.response_frame.setVisible(False)
        self.screenshot_frame.setVisible(True)
        
        # Reset step 1
        self.screenshot_label.setVisible(False)
        self.screenshot_label.clear()
        self.analyze_direct_btn.setVisible(False)
        self.next_to_prompt_btn.setVisible(False)
        self.prompt_input.clear()
        self.response_output.clear()
        
        # Resize window back to step 1 size
        self.resize(400, 250)
        self._position_top_left()
        
        # Focus on capture button
        self.screenshot_btn.setFocus()
        self.statusBar().showMessage(self._step1_status_message())
    
    def _step1_status_message(self) -> str:
        """Return the dynamic status bar message for step 1."""
        if self._allow_text_only:
            return "Step 1: Capture a screenshot (Ctrl+S) or Press Ctrl+N for Text Chat"
        return "Step 1: Capture a screenshot (Ctrl+S) - Press F1 for help"
    
    def _set_tab_order(self):
        """Set tab order for keyboard navigation."""
        if hasattr(self, 'screenshot_btn'):
            # Tab order based on current step visibility
            first_target = self.next_to_prompt_btn if hasattr(self, 'next_to_prompt_btn') else self.prompt_input
            self.setTabOrder(self.screenshot_btn, first_target)
            current = first_target
            if self.text_only_btn:
                self.setTabOrder(current, self.text_only_btn)
                current = self.text_only_btn
            self.setTabOrder(current, self.prompt_input)
            self.setTabOrder(self.prompt_input, self.submit_btn)
            self.setTabOrder(self.submit_btn, self.response_output)
            self.setTabOrder(self.response_output, self.copy_btn)
            self.setTabOrder(self.copy_btn, self.reset_btn)
            if hasattr(self, 'minimize_btn'):
                self.setTabOrder(self.reset_btn, self.minimize_btn)
                self.setTabOrder(self.minimize_btn, self.screenshot_btn)  # Loop back
            else:
                self.setTabOrder(self.reset_btn, self.screenshot_btn)  # Loop back
    
    def _init_keyboard_shortcuts(self):
        """Initialize all keyboard shortcuts."""
        # Capture screenshot: Ctrl+S
        capture_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        capture_shortcut.activated.connect(self._capture_screenshot)
        
        # Auto-scrolling full page capture: Ctrl+Shift+A
        scroll_shortcut = QShortcut(QKeySequence("Ctrl+Shift+A"), self)
        scroll_shortcut.activated.connect(self._capture_scrolling_screenshot)

        
        # Analyze with AI: Ctrl+Enter (works from any step)
        analyze_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        analyze_shortcut.activated.connect(lambda: self._analyze_screenshot(use_default_prompt=(self.current_step == 1)))
        
        # Alternative: Ctrl+Enter (same as above)
        analyze_shortcut2 = QShortcut(QKeySequence("Ctrl+Enter"), self)
        analyze_shortcut2.activated.connect(lambda: self._analyze_screenshot(use_default_prompt=(self.current_step == 1)))
        
        # Copy response: Ctrl+Shift+C (to avoid conflict with standard Ctrl+C in text fields)
        # Also handle Ctrl+C when response area has focus but no selection
        copy_shortcut = QShortcut(QKeySequence("Ctrl+Shift+C"), self)
        copy_shortcut.activated.connect(self._copy_response)
        
        # Standard Ctrl+C - copy response if in response area without selection, otherwise standard copy
        standard_copy_shortcut = QShortcut(QKeySequence("Ctrl+C"), self)
        standard_copy_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        standard_copy_shortcut.activated.connect(self._smart_copy)
        
        # Focus prompt input: Ctrl+P (or move to step 2 if at step 1)
        focus_prompt_shortcut = QShortcut(QKeySequence("Ctrl+P"), self)
        def focus_or_move_to_prompt():
            if self.current_step == 1:
                self._move_to_prompt_step()
            else:
                self.prompt_input.setFocus()
        focus_prompt_shortcut.activated.connect(focus_or_move_to_prompt)
        
        # Next step shortcut: Ctrl+N
        next_step_shortcut = QShortcut(QKeySequence("Ctrl+N"), self)
        next_step_shortcut.activated.connect(self._next_step)
        
        # Ask Text Question shortcut: Ctrl+Shift+T
        if self._allow_text_only:
            ask_text_shortcut = QShortcut(QKeySequence("Ctrl+Shift+T"), self)
            ask_text_shortcut.activated.connect(self._trigger_text_only_mode)
        
        # Analyze follow-up shortcut: Ctrl+Shift+F
        followup_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        followup_shortcut.activated.connect(self._trigger_followup_analysis)
        
        # Focus response area: Ctrl+R
        focus_response_shortcut = QShortcut(QKeySequence("Ctrl+R"), self)
        focus_response_shortcut.activated.connect(lambda: self.response_output.setFocus())
        
        # Hide window: Esc or Ctrl+H
        hide_shortcut = QShortcut(QKeySequence("Escape"), self)
        hide_shortcut.activated.connect(self.hide_window)
        
        hide_shortcut2 = QShortcut(QKeySequence("Ctrl+H"), self)
        hide_shortcut2.activated.connect(self.hide_window)
        
        # Show window: Ctrl+Shift+S (global - would need system-wide hotkey)
        show_shortcut = QShortcut(QKeySequence("Ctrl+Shift+S"), self)
        show_shortcut.activated.connect(self.show_window)
        
        # Quit application: Ctrl+Q
        quit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        quit_shortcut.activated.connect(QApplication.quit)
        
        # Help: F1
        help_shortcut = QShortcut(QKeySequence("F1"), self)
        help_shortcut.activated.connect(self._show_keyboard_help)
    
    def _show_keyboard_help(self):
        """Show keyboard shortcuts help dialog."""
        help_text = """
Interview Coder Shortcuts & Features:

Stealth & Overlay:
  Ctrl+B                   - Toggle Show/Hide Overlay Window (Stealth Toggle)
  Esc                      - Minimize Overlay Window

Screen Capture:
  Ctrl+H / Ctrl+S         - Capture Problem Statement Screenshot
  Ctrl+Shift+A             - Auto-Scroll Full Page Website Capture (till end section)
  Ctrl+Shift+R             - Interactive Region Snipping Tool

Solution & Execution:
  Ctrl+Enter / Ctrl+Return - Process & Generate AI Solution
  Ctrl+Shift+C             - 1-Click Copy Clean Solution Code (for LeetCode/CoderPad)
  Ctrl+Shift+F             - Ask Follow-up Question
  Ctrl+R                   - Reset Application / Clear Solution
  Ctrl+Q                   - Quit Application
  F1                       - Show Help
        """
        QMessageBox.information(self, "Interview Coder Shortcuts", help_text.strip())


    def _show_tray_notification(
        self,
        title: str,
        message: str,
        icon: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.MessageIcon.Information,
        duration_ms: int = 2000
    ):
        """Display a tray notification if notifications are allowed."""
        if self._notifications_disabled:
            return
        if not self.tray_icon:
            return
        try:
            self.tray_icon.showMessage(title, message, icon, duration_ms)
        except Exception as exc:
            print(f"Tray notification failed: {exc}")

    def _show_dialog(self, level: str, title: str, message: str):
        """Show a QMessageBox unless dialogs are suppressed."""
        if self._dialogs_disabled:
            print(f"[{level.upper()}] {title}: {message}")
            return
        try:
            if level == "info":
                QMessageBox.information(self, title, message)
            elif level == "warning":
                QMessageBox.warning(self, title, message)
            else:
                QMessageBox.critical(self, title, message)
        except Exception as exc:
            print(f"Dialog display failed ({level}): {exc} -- {title}: {message}")
    
    def _init_system_tray(self):
        """Initialize system tray icon and menu."""
        # Check if stealth mode hides system tray
        stealth_config = self.config.get("stealth_mode", {})
        hide_tray = stealth_config.get("hide_system_tray", False)
        
        if hide_tray:
            # Completely skip tray icon initialization in stealth mode
            self.tray_icon = None
            return
        
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self._show_dialog(
                "critical",
                "System Tray",
                "System tray is not available on this system."
            )
            return
        
        # Create tray icon
        self.tray_icon = QSystemTrayIcon(self)
        
        # Use app icon for tray
        try:
            self.tray_icon.setIcon(get_app_icon())
        except Exception:
            # Fallback to a standard icon
            icon = self.style().standardIcon(self.style().StandardPixmap.SP_ComputerIcon)
            self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("SnapQuery - AI Screenshot Analysis")
        
        # Create tray menu - simplified to just Open and Close
        tray_menu = QMenu()
        
        # Open/Show window action
        self.show_action = QAction("Open", self)
        self.show_action.triggered.connect(self.show_window)
        tray_menu.addAction(self.show_action)
        
        tray_menu.addSeparator()
        
        # Close/Quit action
        quit_action = QAction("Close", self)
        quit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        
        # Handle tray icon activation (double-click)
        self.tray_icon.activated.connect(self._tray_icon_activated)
        
        # Show tray icon
        self.tray_icon.show()
    
    def _tray_icon_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window()
    
    def show_window(self):
        """Show and bring window to front with transparent background."""
        # Apply stealth settings when showing window
        stealth_config = self.config.get("stealth_mode", {})
        invisible_taskbar = stealth_config.get("invisible_in_taskbar", True)
        invisible_alt_tab = stealth_config.get("invisible_in_alt_tab", True)
        hide_screen_share = stealth_config.get("hide_from_screen_share", True)
        
        # Build window flags with frameless for transparency
        flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        if invisible_taskbar or invisible_alt_tab:
            flags |= Qt.WindowType.Tool  # Keep hidden from taskbar and Alt+Tab
        if hide_screen_share:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        # Apply click-through if enabled
        if stealth_config.get("click_through_windows", False):
            flags |= Qt.WindowType.WindowTransparentForInput
        
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Position depending on step
        if self.current_step == 3:
            self._position_center()
        else:
            self._position_top_left()
        
        # Resize based on current step
        if self.current_step == 1:
            self.resize(400, 250)
        elif self.current_step == 2:
            self.resize(450, 220)
        elif self.current_step == 3:
            self.resize(900, 650)
        
        self.show()
        self.showNormal()  # Restore from minimized
        self.raise_()
        self.activateWindow()
        if hasattr(self, 'show_action'):
            self.show_action.setText("Open")
    
    def hide_window(self):
        """Minimize window instead of hiding."""
        self.showMinimized()
        if hasattr(self, 'show_action'):
            self.show_action.setText("Open")

    def _toggle_mini_mode(self):
        """Toggle between mini mode (top-left small view) and normal view."""
        try:
            if not self._is_mini_mode:
                # Enter mini mode: store current geometry and shrink
                self._normal_geometry = self.geometry()
                # Small, always on top, top-left
                self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
                self.show()  # reapply flags
                self.resize(260, 80)
                self._position_top_left()
                self._is_mini_mode = True
                self.statusBar().showMessage("Mini mode: click ⊖ to restore")
            else:
                # Restore
                if self._normal_geometry is not None:
                    self.setGeometry(self._normal_geometry)
                # Remove explicit on-top if not required by stealth config
                stealth_config = self.config.get("stealth_mode", {})
                flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
                if stealth_config.get("invisible_in_taskbar", True) or stealth_config.get("invisible_in_alt_tab", True):
                    flags |= Qt.WindowType.Tool
                if stealth_config.get("hide_from_screen_share", True):
                    flags |= Qt.WindowType.WindowStaysOnTopHint
                if stealth_config.get("click_through_windows", False):
                    flags |= Qt.WindowType.WindowTransparentForInput
                self.setWindowFlags(flags)
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.show()
                self._is_mini_mode = False
                self.statusBar().clearMessage()
        except Exception as e:
            print(f"Error toggling mini mode: {e}")
    
    def _ensure_hidden_state(self):
        """Ensure window is completely hidden from taskbar and Alt+Tab."""
        # Set window flags to make it invisible to taskbar and Alt+Tab
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |  # Keep on top when shown
            Qt.WindowType.Tool                     # Hide from taskbar and Alt+Tab
        )
        # Call show() to apply flags, then hide again
        self.show()
        self.hide()
        # Re-apply capture blocking after flag changes
        if sys.platform == "win32":
            self._block_from_screen_capture()
    
    def _block_from_screen_capture(self):
        """Block this window from appearing in screen shares/captures."""
        if not is_windows_version_supported():
            return
        
        try:
            # Wait a bit for window to be fully created
            QTimer.singleShot(100, self._apply_capture_block)
        except Exception as e:
            print(f"Error scheduling capture block: {e}")
    
    def _apply_capture_block(self):
        """Actually apply the capture blocking after window is ready."""
        try:
            hwnd = get_window_handle(self)
            if hwnd:
                success = block_window_from_capture(hwnd)
                if success:
                    print("Window successfully excluded from screen capture")
                else:
                    print("Warning: Failed to exclude window from screen capture")
        except Exception as e:
            print(f"Error applying capture block: {e}")
    
    def showEvent(self, event):
        """Handle window show event - reapply capture blocking."""
        super().showEvent(event)
        # Re-apply capture blocking when window is shown
        if sys.platform == "win32":
            QTimer.singleShot(50, self._apply_capture_block)
        self._update_responsive_button_texts()

    def resizeEvent(self, event):
        """Handle window resize event to keep all button texts readable."""
        super().resizeEvent(event)
        self._update_responsive_button_texts()

    def _update_responsive_button_texts(self):
        """Adapt button labels while ensuring keyboard shortcuts are always clearly visible."""
        w = self.width()

        # 1. Scroll Button
        if getattr(self, 'scroll_btn', None):
            if w >= 420:
                self.scroll_btn.setText("📜 Full Page Auto-Scroll (Ctrl+Shift+A)")
            else:
                self.scroll_btn.setText("📜 Auto-Scroll (Ctrl+Shift+A)")

        # 2. Screenshot Button
        if getattr(self, 'screenshot_btn', None):
            if w >= 420:
                self.screenshot_btn.setText("📷 Full Screen (Ctrl+S)")
            else:
                self.screenshot_btn.setText("📷 Capture (Ctrl+S)")

        # 3. Analyze Directly Button
        if getattr(self, 'analyze_direct_btn', None):
            if w >= 420:
                self.analyze_direct_btn.setText("🔍 Analyze Directly (Ctrl+Enter)")
            else:
                self.analyze_direct_btn.setText("🔍 Analyze (Ctrl+Enter)")

        # 4. Add Prompt Button
        if getattr(self, 'next_to_prompt_btn', None):
            if w >= 420:
                self.next_to_prompt_btn.setText("✏️ Add Prompt (Ctrl+N)")
            else:
                self.next_to_prompt_btn.setText("✏️ Prompt (Ctrl+N)")

        # 5. Text Only Button
        if getattr(self, 'text_only_btn', None):
            if w >= 420:
                self.text_only_btn.setText("💬 Ask Text Question (Ctrl+N)")
            else:
                self.text_only_btn.setText("💬 Text Chat (Ctrl+N)")

        # 6. Copy Code Button
        if getattr(self, 'copy_code_btn', None):
            if w >= 420:
                self.copy_code_btn.setText("📋 Copy Solution Code (Ctrl+Shift+C)")
            else:
                self.copy_code_btn.setText("📋 Copy Code (Ctrl+Shift+C)")

        # 7. Follow-up Button
        if getattr(self, 'followup_analyze_btn', None):
            if w >= 420:
                self.followup_analyze_btn.setText("🔁 Analyze Follow-up (Ctrl+Shift+F)")
            else:
                self.followup_analyze_btn.setText("🔁 Follow-up (Ctrl+Shift+F)")

        # 8. Copy Response Button
        if getattr(self, 'copy_btn', None):
            if w >= 420:
                self.copy_btn.setText("📋 Copy Response (Ctrl+C)")
            else:
                self.copy_btn.setText("📋 Copy (Ctrl+C)")

        # 9. Reset Button
        if getattr(self, 'reset_btn', None):
            if w >= 420:
                self.reset_btn.setText("🔄 Start Over (Ctrl+R)")
            else:
                self.reset_btn.setText("🔄 Reset (Ctrl+R)")


    
    def _check_configuration(self):
        """Check if API key is configured."""
        if not self.ai_client or not self.ai_client.is_configured():
            # Only show warning if window is visible
            if self.isVisible():
                try:
                    cfg_path = str(self.config.config_path)
                except Exception:
                    cfg_path = "your config file"
                self._show_dialog(
                    "warning",
                    "API Key Required",
                    f"Please configure your API key in:\n{cfg_path}\n\nSet the 'api_key' field."
                )
            # Show tray notification if window is hidden
            elif self.tray_icon:
                try:
                    cfg_path = str(self.config.config_path)
                except Exception:
                    cfg_path = "your config file"
                self._show_tray_notification(
                    "SnapQuery - Configuration",
                    f"API key not configured. Please set it in: {cfg_path}",
                    QSystemTrayIcon.MessageIcon.Warning,
                    5000
                )
    
    def _capture_scrolling_screenshot(self):
        """Auto-scroll website down to capture full page till end section."""
        if self._text_only_mode or self.current_step != 1:
            self._text_only_mode = False

        try:
            stealth_config = self.config.get("stealth_mode", {})
            auto_hide = stealth_config.get("auto_hide_on_capture", True)

            was_visible = self.isVisible()
            self._was_visible_before_capture = was_visible

            if auto_hide and was_visible:
                self.statusBar().showMessage("Hiding window and starting full-page website auto-scroll...")
                self.hide()
                QApplication.processEvents()
                QTimer.singleShot(250, self._start_scrolling_capture_thread)
            else:
                self._start_scrolling_capture_thread()
        except Exception as e:
            print(f"Error initiating scrolling capture: {e}")
            self.statusBar().showMessage("Scrolling capture failed")

    def _start_scrolling_capture_thread(self):
        """Launch background ScrollingCaptureThread."""
        try:
            self.scrolling_thread = ScrollingCaptureThread(max_scrolls=15, scroll_delay=0.45)
            self.scrolling_thread.progress.connect(self._on_scrolling_progress)
            self.scrolling_thread.finished.connect(self._on_scrolling_complete)
            self.scrolling_thread.error.connect(self._on_scrolling_error)
            self.scrolling_thread.finished.connect(self.scrolling_thread.deleteLater)
            self.scrolling_thread.error.connect(self.scrolling_thread.deleteLater)
            self.scrolling_thread.start()
        except Exception as e:
            print(f"Error starting scrolling capture thread: {e}")
            if getattr(self, '_was_visible_before_capture', False):
                self.show_window()
            self._show_dialog("critical", "Capture Error", f"Failed to start scrolling capture: {e}")

    def _on_scrolling_progress(self, current: int, total: int):
        """Update progress during auto-scrolling capture."""
        self.statusBar().showMessage(f"Auto-scrolling website page... (Segment {current} of {total})")

    def _on_scrolling_complete(self, image):
        """Handle completion of scrolling full-page capture."""
        try:
            self.current_image = image
            if self.current_image:
                self._text_only_mode = False
                self._display_screenshot(self.current_image)
                self.statusBar().showMessage(f"Full-page website screenshot captured! (Size: {image.width}x{image.height}px)")
            else:
                self._show_dialog("warning", "Error", "Failed to capture scrolling full-page screenshot.")
        except Exception as e:
            print(f"Error processing scrolling screenshot: {e}")
        finally:
            if getattr(self, '_was_visible_before_capture', False):
                self.show_window()

    def _on_scrolling_error(self, error_message: str):
        """Handle error in scrolling capture."""
        try:
            if getattr(self, '_was_visible_before_capture', False):
                self.show_window()
            self._show_dialog("warning", "Scrolling Capture Error", error_message)
            self.statusBar().showMessage("Scrolling full-page capture failed")
        except Exception:
            pass

    def _capture_region_screenshot(self):

        """Start interactive region capture overlay."""
        if self._text_only_mode or self.current_step != 1:
            self._text_only_mode = False
        
        try:
            stealth_config = self.config.get("stealth_mode", {})
            auto_hide = stealth_config.get("auto_hide_on_capture", True)
            
            was_visible = self.isVisible()
            self._was_visible_before_capture = was_visible
            
            if auto_hide and was_visible:
                self.statusBar().showMessage("Hiding window for region selection...")
                self.hide()
                QApplication.processEvents()
                QTimer.singleShot(150, self._launch_region_selector)
            else:
                self._launch_region_selector()
        except Exception as e:
            print(f"Error initiating region capture: {e}")
            self.statusBar().showMessage("Region capture failed")

    def _launch_region_selector(self):
        """Create and display RegionSelector overlay."""
        try:
            if not getattr(self, 'region_selector', None):
                self.region_selector = RegionSelector()
                self.region_selector.region_selected.connect(self._on_region_selected)
                self.region_selector.cancelled.connect(self._on_region_cancelled)
            self.region_selector.start_selection()
        except Exception as e:
            print(f"Error launching region selector: {e}")
            if getattr(self, '_was_visible_before_capture', False):
                self.show_window()

    def _on_region_selected(self, x: int, y: int, w: int, h: int):
        """Handle region selection event."""
        try:
            self.current_image = self.screenshot_capture.capture_region(x, y, w, h)
            if self.current_image:
                self._text_only_mode = False
                self._display_screenshot(self.current_image)
                self.statusBar().showMessage("Region captured successfully!")
            else:
                self._show_dialog("warning", "Error", "Failed to capture selected region.")
                self.statusBar().showMessage("Region capture failed")
        except Exception as e:
            print(f"Error capturing region: {e}")
            self.statusBar().showMessage("Region capture failed")
        finally:
            if getattr(self, '_was_visible_before_capture', False):
                self.show_window()

    def _on_region_cancelled(self):
        """Handle region selection cancellation."""
        if getattr(self, '_was_visible_before_capture', False):
            self.show_window()
        self.statusBar().showMessage("Region selection cancelled")

    def _capture_screenshot(self):

        """Capture full screen screenshot, hiding this window first."""
        # If in text-only mode or step 2/3, reset flags to allow capture flow
        if self._text_only_mode or self.current_step != 1:
            self._text_only_mode = False
            # We don't necessarily reset current_step yet, as we might keep the prompt if they typed one
        
        try:
            # Check if auto-hide on capture is enabled
            stealth_config = self.config.get("stealth_mode", {})
            auto_hide = stealth_config.get("auto_hide_on_capture", True)
            
            # Store window state
            was_visible = self.isVisible()
            self._was_visible_before_capture = was_visible
            
            if auto_hide and was_visible:
                self.statusBar().showMessage("Hiding window and capturing screenshot...")
                # Hide window immediately to avoid capturing itself
                self.hide()
                # Process events to ensure window is actually hidden
                QApplication.processEvents()
                # Small delay to ensure window is fully hidden and screen updated
                QTimer.singleShot(200, self._do_capture_after_hide)
            else:
                # Capture without hiding (if auto_hide is disabled or window already hidden)
                self.statusBar().showMessage("Capturing screenshot...")
                self.current_image = self.screenshot_capture.capture_fullscreen()
                if self.current_image:
                    self._text_only_mode = False
                    self._display_screenshot(self.current_image)
                    self.statusBar().showMessage("Screenshot captured successfully")
                else:
                    self._show_dialog("warning", "Error", "Failed to capture screenshot")
                    self.statusBar().showMessage("Screenshot capture failed")
        except Exception as e:
            import traceback
            error_msg = f"Error capturing screenshot: {str(e)}"
            print(f"{error_msg}\n{traceback.format_exc()}")
            self._show_dialog("critical", "Capture Error", error_msg)
            self.statusBar().showMessage("Screenshot capture failed")
    
    def _do_capture_after_hide(self):
        """Actually capture screenshot after window is hidden."""
        try:
            # Store if window was visible before hiding
            was_visible = hasattr(self, '_was_visible_before_capture') and self._was_visible_before_capture
            
            # Capture screenshot while window is hidden
            self.current_image = self.screenshot_capture.capture_fullscreen()
            if self.current_image:
                self._text_only_mode = False
            
            if self.current_image:
                # Display screenshot preview
                self._display_screenshot(self.current_image)
                
                # Show action buttons (analyze directly or add prompt)
                self.analyze_direct_btn.setVisible(True)
                self.next_to_prompt_btn.setVisible(True)
                self.current_step = 1  # Keep at step 1 until user chooses
                
                # Check configuration for whether to stay hidden or show window
                stealth_config = self.config.get("stealth_mode", {})
                stay_hidden = stealth_config.get("stay_hidden_after_capture", False)
                
                if stay_hidden:
                    # Stay hidden and show notification
                    self.statusBar().showMessage("Screenshot captured - Window hidden")
                    if self.tray_icon:
                        self._show_tray_notification(
                            "SnapQuery",
                            "Screenshot captured successfully! Window remains hidden.",
                            QSystemTrayIcon.MessageIcon.Information,
                            2000
                        )
                elif was_visible:
                    # Restore window if it was visible before
                    try:
                        self.show_window()
                    except Exception as e:
                        print(f"Error restoring window: {e}")
                    self.statusBar().showMessage("Step 1: Screenshot captured! Click 'Continue to Prompt' or press Ctrl+N for Step 2")
                else:
                    # Window was already hidden, just show notification
                    if self.tray_icon:
                        self._show_tray_notification(
                            "SnapQuery",
                            "Screenshot captured successfully!",
                            QSystemTrayIcon.MessageIcon.Information,
                            2000
                        )
            else:
                # Restore window on error so user can see the message
                if was_visible:
                    try:
                        self.show_window()
                    except Exception as e:
                        print(f"Error restoring window: {e}")
                self._show_dialog("warning", "Error", "Failed to capture screenshot")
                self.statusBar().showMessage("Screenshot capture failed")
        except Exception as e:
            import traceback
            error_msg = f"Error in capture after hide: {str(e)}"
            print(f"{error_msg}\n{traceback.format_exc()}")
            # Try to restore window and show error
            try:
                if hasattr(self, '_was_visible_before_capture') and self._was_visible_before_capture:
                    self.show_window()
                self._show_dialog("critical", "Capture Error", error_msg)
            except:
                pass
            self.statusBar().showMessage("Screenshot capture failed")
    
    def _display_screenshot(self, image: Image.Image):
        """Display screenshot in preview label."""
        try:
            # Show screenshot label
            self.screenshot_label.setVisible(True)
            self.analyze_direct_btn.setVisible(True)
            self.next_to_prompt_btn.setVisible(True)
            
            # Switch back to step 1 look if we were in text mode
            self.screenshot_frame.setVisible(True)
            self.prompt_frame.setVisible(False)
            self.current_step = 1

            # Resize for preview
            preview_size = QSize(400, 200)
            image.thumbnail((preview_size.width(), preview_size.height()), Image.Resampling.LANCZOS)
            
            # Convert PIL Image to QPixmap
            buffer = io.BytesIO()
            if image.mode == 'RGBA':
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=image.split()[3])
                image = rgb_image
            image.save(buffer, format='JPEG')
            
            qimage = QImage.fromData(buffer.getvalue())
            pixmap = QPixmap.fromImage(qimage)
            
            self.screenshot_label.setPixmap(pixmap)
            self.screenshot_label.setText("")
        except Exception as e:
            print(f"Error displaying screenshot: {e}")
            self.screenshot_label.setText("Error displaying screenshot")
            self.screenshot_label.setVisible(True)
    
    def _analyze_screenshot(self, use_default_prompt=False, override_prompt: str | None = None):
        """Analyze an image or a text-only prompt with AI."""
        if not self.current_image and not self._text_only_mode:
            self._show_dialog("warning", "No Screenshot", "Please capture a screenshot first (Step 1).")
            return
        
        default_prompt = (
            "Please analyze this screenshot/problem and provide a complete solution formatted with the following sections:\n\n"
            "### 1. Optimal Solution Code\n"
            "```python\n"
            "# Clean, production-grade code\n"
            "```\n\n"
            "### 2. Approach & Talking Points\n"
            "- Explain the core intuition, key steps, and logic to talk through in an interview.\n\n"
            "### 3. Time and Space Complexity\n"
            "- Time Complexity: O(...)\n"
            "- Space Complexity: O(...)\n"
        )
        
        # Get prompt or use default
        if override_prompt is not None and override_prompt.strip():
            prompt = override_prompt.strip()
        elif use_default_prompt:
            prompt = default_prompt
        elif self.current_step == 2:
            prompt = self.prompt_input.toPlainText().strip()
            if not prompt:
                prompt = default_prompt
        elif self.current_step == 3:
            prompt = ""
            try:
                prompt = self.followup_input.toPlainText().strip()
            except Exception:
                prompt = ""
            if not prompt:
                prompt = default_prompt
        else:
            prompt = default_prompt

        
        # Store current step before changing it
        previous_step = self.current_step
        
        # Move to step 3: Show only response area
        self.current_step = 3
        
        # Hide current step, show step 3
        if previous_step == 2:
            self.prompt_frame.setVisible(False)
        else:
            # Coming from step 1, hide step 1 frame
            self.screenshot_frame.setVisible(False)
        
        self.response_frame.setVisible(True)
        
        # Resize window for step 3 (larger for response) and center
        self.resize(900, 650)
        try:
            # Allow the response area to expand vertically
            self.response_output.setMaximumHeight(16777215)
        except Exception:
            pass
        self._position_center()
        
        if not self.ai_client or not self.ai_client.is_configured():
            self._show_dialog(
                "warning",
                "Configuration Error",
                f"AI client is not properly configured. Please check your API key in:\n{str(self.config.config_path)}"
            )
            return
        
        # Disable UI during analysis
        try:
            self.progress_bar.setVisible(True)
            # Only clear on first response; keep history during follow-ups
            if previous_step != 3:
                self.response_output.clear()
            self.statusBar().showMessage("Step 3: Analyzing... Please wait")
            
            # Clean up any existing thread first (handle deleted wrapper safely)
            try:
                if getattr(self, 'analysis_thread', None) is not None and self.analysis_thread.isRunning():
                    self.analysis_thread.quit()
                    self.analysis_thread.wait(1000)
            except RuntimeError:
                # Wrapped C++ object was deleted; clear reference
                self.analysis_thread = None
            
            # Remember prompt for appending into the conversation
            try:
                self._last_prompt = prompt
            except Exception:
                pass

            # Start analysis in background thread
            self.analysis_thread = AIAnalysisThread(
                self.ai_client,
                self.current_image,
                prompt,
                self.config
            )
            th = self.analysis_thread  # bind to local to avoid races when clearing attribute
            th.finished.connect(self._on_analysis_complete)
            th.error.connect(self._on_analysis_error)
            th.finished.connect(th.deleteLater)
            th.error.connect(th.deleteLater)
            # Ensure we clear reference when thread ends or errors
            th.finished.connect(self._cleanup_analysis_thread)
            th.error.connect(self._cleanup_analysis_thread)
            th.start()
        except Exception as e:
            import traceback
            print(f"Error starting analysis thread: {e}\n{traceback.format_exc()}")
            self.progress_bar.setVisible(False)
            self._show_dialog("critical", "Error", f"Failed to start analysis: {str(e)}")
            self.statusBar().showMessage("Failed to start analysis")
    
    def _copy_code_only(self):
        """1-click copy clean solution code directly to clipboard for pasting into LeetCode/CoderPad."""
        code = ""
        try:
            code = self.code_output.toPlainText().strip()
        except Exception:
            pass
        if not code:
            try:
                full_text = self.response_output.toPlainText()
                code = extract_code_block(full_text)
            except Exception:
                code = ""
        if code:
            clipboard = QApplication.clipboard()
            clipboard.setText(code)
            self.statusBar().showMessage("Solution code copied to clipboard!")
        else:
            self._copy_response()

    def _on_analysis_complete(self, response: str):
        """Handle successful AI analysis completion."""
        self.progress_bar.setVisible(False)
        
        followup_q = getattr(self, '_last_followup_question', None)
        self._last_followup_question = None

        try:
            existing = self.response_output.toPlainText().strip()
        except Exception:
            existing = ""

        if followup_q and existing:
            new_text = f"{existing}\n\n---\n[Follow-up Question]: {followup_q}\n[AI Answer]:\n{response}"

        elif existing:
            try:
                prompt_text = getattr(self, '_last_prompt', '') or ''
            except Exception:
                prompt_text = ''
            new_text = f"{existing}\n\n---\nUser: {prompt_text}\nAI: {response}"
        else:
            try:
                prompt_text = getattr(self, '_last_prompt', '') or ''
            except Exception:
                prompt_text = ''
            if prompt_text:
                new_text = f"User Question: {prompt_text}\n\nAI Answer:\n{response}"
            else:
                new_text = response

        self.response_output.setPlainText(new_text)

        # Parse sections for Interview Coder tabs
        try:
            sections = parse_solution_sections(response)
            if sections.get("code"):
                self.code_output.setPlainText(sections["code"])
            if sections.get("approach"):
                self.approach_output.setPlainText(sections["approach"])
            if sections.get("complexity"):
                self.complexity_output.setPlainText(sections["complexity"])
        except Exception as e:
            print(f"Error parsing solution sections: {e}")

        # Scroll text view to bottom to bring the recent answer into focus immediately
        try:
            from PyQt6.QtGui import QTextCursor
            cursor = self.response_output.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.response_output.setTextCursor(cursor)
        except Exception:
            pass

        try:
            # Keep follow-up input focused for quick continuation
            self.followup_input.setFocus()
        except Exception:
            pass

        self.statusBar().showMessage("Step 3: Solution complete! Code, Approach & Complexity ready.")
        
        # Clear thread reference
        try:
            self.analysis_thread = None
        except Exception:
            pass


    
    def _on_analysis_error(self, error_message: str):
        """Handle AI analysis error."""
        self.progress_bar.setVisible(False)
        # Make sure response frame is visible to show error
        self.prompt_frame.setVisible(False)
        self.response_frame.setVisible(True)
        self.resize(900, 650)
        try:
            self.response_output.setMaximumHeight(16777215)
        except Exception:
            pass
        self._position_center()
        self.response_output.setPlainText(f"Error: {error_message}")
        self.statusBar().showMessage("Step 3: Analysis failed")
        self._show_dialog("warning", "Analysis Error", error_message)
        # Clear thread reference
        try:
            self.analysis_thread = None
        except Exception:
            pass

    def _cleanup_analysis_thread(self):
        """Ensure analysis_thread reference is cleared when the thread ends."""
        try:
            self.analysis_thread = None
        except Exception:
            pass
    
    def _smart_copy(self):
        """Smart copy - copies selection if available, otherwise copies full response."""
        # If response output has focus and has selection, use standard copy
        if self.response_output.hasFocus():
            if self.response_output.textCursor().hasSelection():
                # Let default copy behavior work
                return
            else:
                # No selection, copy full response
                self._copy_response()
        elif self.prompt_input.hasFocus():
            # If prompt has selection, let default copy work
            if self.prompt_input.textCursor().hasSelection():
                return
        # Otherwise copy full response
        self._copy_response()
    
    def _copy_response(self):
        """Copy response to clipboard."""
        text = self.response_output.toPlainText()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.statusBar().showMessage("Response copied to clipboard")
        else:
            self._show_dialog("info", "Empty", "No response to copy")
    
    def changeEvent(self, event):
        """Handle window state changes."""
        if event.type() == event.Type.WindowStateChange:
            if self.isMinimized():
                # Hide to system tray instead of taskbar
                self.hide()
                self.show_action.setText("Show Window")
                if self.tray_icon:
                    self._show_tray_notification(
                        "SnapQuery",
                        "Application minimized to system tray",
                        QSystemTrayIcon.MessageIcon.Information,
                        2000
                    )
        super().changeEvent(event)
    
    def closeEvent(self, event):
        """Handle window close event."""
        try:
            # Clean up analysis thread if running
            if self.analysis_thread and self.analysis_thread.isRunning():
                self.analysis_thread.terminate()
                self.analysis_thread.wait(1000)
            # Unregister global hotkeys
            if hasattr(self, '._hotkeys'):
                pass
            try:
                if hasattr(self, '_hotkeys') and self._hotkeys:
                    self._hotkeys.unregister_all()
            except Exception:
                pass
            
            # Accept close event and quit application cleanly
            event.accept()
            QApplication.quit()
        except Exception as e:
            print(f"Error in closeEvent: {e}")
            event.accept()
            QApplication.quit()
