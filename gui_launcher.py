import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QTextEdit, QLabel, QCheckBox
from PyQt6.QtCore import QThread, pyqtSignal, QObject, Qt, QTimer, QTime
from PyQt6.QtGui import QFont, QTextCursor

# Import your actual bot class!
from state_action_bot import StateActionBot 

# ==========================================
# 1. Console Output Redirector
# ==========================================
class StreamRedirector(QObject):
    new_text = pyqtSignal(str)

    def write(self, text):
        self.new_text.emit(str(text))

    def flush(self):
        pass

# ==========================================
# 2. The Background Bot Thread (UPDATED)
# ==========================================
class BotWorkerThread(QThread):
    # NEW: Signal to safely pass the state string to the main window
    state_update_signal = pyqtSignal(str) 
    stats_update_signal = pyqtSignal(int, int, int)

    def __init__(self, skip_hearts_value, use_relay_value, buy_boost_value, use_fast_value):
        super().__init__()
        # Save the value to the thread
        self.skip_hearts = skip_hearts_value
        self.use_relay = use_relay_value # Save relay setting
        self.buy_boost = buy_boost_value
        self.use_fast = use_fast_value
    def run(self):
        print("\n" + "="*40)
        print("▶️ BOT ENGINE INITIALIZING")
        print("="*40)
        
        try:
            self.bot_instance = StateActionBot(
                adb_port="16384", 
                skip_hearts=self.skip_hearts,
                use_relay=self.use_relay,
                buy_boost=self.buy_boost,
                use_fast=self.use_fast
            )
            self.bot_instance.check_stop_key = lambda: self.isInterruptionRequested()
            
            # NEW: Link the bot's state check to our PyQt signal
            self.bot_instance.gui_state_callback = lambda state_str: self.state_update_signal.emit(state_str)
            self.bot_instance.gui_stats_callback = lambda cyc, coin, box: self.stats_update_signal.emit(cyc, coin, box)
            print("🚀 Launching main bot loop...")
            self.bot_instance.run_loop(max_cycles=None)
            
        except Exception as e:
            print(f"\n❌ FATAL THREAD ERROR: {e}")
            import traceback
            traceback.print_exc()
            
        print("✅ Bot engine safely terminated.")

# ==========================================
# 3. The Main User Interface
# ==========================================
class BotDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("CODE VIBING COOKIE RUN")
        self.setGeometry(100, 100, 800, 500)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # --- Top Button Panel ---
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("▶ START BOT")
        self.start_btn.setMinimumHeight(40)
        self.start_btn.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")
        self.start_btn.clicked.connect(self.start_bot)
        
        self.stop_btn = QPushButton("⏹ STOP BOT")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setStyleSheet("background-color: #c62828; color: white; font-weight: bold;")
        self.stop_btn.setEnabled(False) 
        self.stop_btn.clicked.connect(self.stop_bot)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.stop_btn)

        button_layout.addStretch()
        self.clock_label = QLabel("🕒 00:00:00")
        self.clock_label.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        self.clock_label.setStyleSheet("color: #00e676; padding-right: 10px;") # Bright green text
        self.clock_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        button_layout.addWidget(self.clock_label)

        layout.addLayout(button_layout)
        
        # --- Big State Display Label ---
        self.state_label = QLabel("📊 STATE: IDLE")
        self.state_label.setFont(QFont("Consolas", 18, QFont.Weight.Bold))
        self.state_label.setStyleSheet(
            "background-color: #2b2b2b; "
            "color: #ffeb3b; " # Yellow text
            "padding: 15px; "
            "border-radius: 8px; "
            "border: 2px solid #555555;"
        )
        self.state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.state_label)

        # --- NEW: Live Stats Display Label ---
        self.stats_label = QLabel("🤖 Cycle: 0  |  🪙 Coins: 0  |  📦 Boxes: 0")
        self.stats_label.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        self.stats_label.setStyleSheet(
            "background-color: #2b2b2b; "
            "color: #4fc3f7; " # Light blue text
            "padding: 10px; "
            "margin-bottom: 10px; "
            "border-radius: 8px; "
            "border: 2px solid #555555;"
        )
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.stats_label)

        # --- Feature Flags Panel ---
        self.skip_hearts_cb = QCheckBox("⏭️ Skip Initial Heart Sending")
        self.skip_hearts_cb.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.skip_hearts_cb.setStyleSheet("color: white; padding: 5px;")
        self.skip_hearts_cb.setChecked(True) # Set it to True by default if you want
        layout.addWidget(self.skip_hearts_cb)

        # --- NEW: Relay Checkbox ---
        self.use_relay_cb = QCheckBox("🔄 Use Relay")
        self.use_relay_cb.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.use_relay_cb.setStyleSheet("color: white; padding: 5px;")
        self.use_relay_cb.setChecked(False) # Default to off
        layout.addWidget(self.use_relay_cb)

        # --- NEW: Random Boost Checkbox ---
        self.buy_boost_cb = QCheckBox("🪙 Auto-Roll Double Coin Boost")
        self.buy_boost_cb.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.buy_boost_cb.setStyleSheet("color: white; padding: 5px;")
        self.buy_boost_cb.setChecked(False) # Change to True if you want it on by default
        layout.addWidget(self.buy_boost_cb)

        # --- NEW: Fast Start Checkbox ---
        self.use_fast_cb = QCheckBox("🚀 Use Fast Start")
        self.use_fast_cb.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.use_fast_cb.setStyleSheet("color: white; padding: 5px;")
        self.use_fast_cb.setChecked(False) # Default to off
        layout.addWidget(self.use_fast_cb)

        # --- Terminal Console Setup ---
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setFont(QFont("Consolas", 10))
        self.console_output.setStyleSheet("background-color: #1e1e1e; color: #00ff00; padding: 5px;")
        self.console_output.document().setMaximumBlockCount(1000)
        layout.addWidget(self.console_output)
        
        # --- Hijack the Python Console ---
        self.redirector = StreamRedirector()
        self.redirector.new_text.connect(self.update_console)
        sys.stdout = self.redirector 
        #sys.stderr = self.redirector 
        
        self.bot_thread = None
        
        print("🖥️ System Initialized. Ready to start.")
        self.elapsed_seconds = 0 
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        # Notice we removed self.timer.start(1000) from here!

    def update_state_ui(self, current_state):
        self.state_label.setText(f"📊 STATE: {current_state}")

    def update_stats_ui(self, cycle, coins, boxes):
        self.stats_label.setText(f"🤖 Cycle: {cycle}  |  🪙 Coins: {coins}  |  📦 Boxes: {boxes}")

    def update_console(self, text):
        """Appends text to the console, but only auto-scrolls if the user is already at the bottom."""
        scrollbar = self.console_output.verticalScrollBar()
        
        # 1. Check if the user is currently looking at the bottom of the log
        # (We add a small 5-pixel buffer just in case the sizing is slightly off)
        at_bottom = scrollbar.value() >= (scrollbar.maximum() - 5)
        
        # 2. Use a local cursor copy to insert text strictly at the very end.
        cursor = self.console_output.textCursor()
        # FIX: Correct PyQt6 Enum usage
        cursor.movePosition(QTextCursor.MoveOperation.End) 
        cursor.insertText(text)
        
        # 3. Decision: Scroll or stay locked
        if at_bottom:
            # If they were at the bottom, smoothly follow the new text down
            scrollbar.setValue(scrollbar.maximum())
        else:
            # If they scrolled up to read, DO NOT alter the scrollbar position!
            pass

    def update_clock(self):
        """Increments the elapsed time and updates the stopwatch label."""
        self.elapsed_seconds += 1
        
        # Calculate hours, minutes, and seconds
        hours = self.elapsed_seconds // 3600
        minutes = (self.elapsed_seconds % 3600) // 60
        seconds = self.elapsed_seconds % 60
        
        # Format the text with leading zeros (e.g., 01:05:09)
        self.clock_label.setText(f"⏱️ {hours:02d}:{minutes:02d}:{seconds:02d}")

    def start_bot(self):
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.state_label.setText("📊 STATE: INITIALIZING...")

        self.elapsed_seconds = 0
        self.clock_label.setText("⏱️ 00:00:00")
        self.timer.start(1000) # Start ticking every 1 second

        use_relay_value = self.use_relay_cb.isChecked()
        skip_hearts_value = self.skip_hearts_cb.isChecked()
        buy_boost_value = self.buy_boost_cb.isChecked()
        use_fast_value = self.use_fast_cb.isChecked()
        self.bot_thread = BotWorkerThread(skip_hearts_value, use_relay_value, buy_boost_value, use_fast_value)
        
        self.bot_thread.state_update_signal.connect(self.update_state_ui)
        self.bot_thread.stats_update_signal.connect(self.update_stats_ui)
        self.bot_thread.finished.connect(self.on_bot_finished)
        self.bot_thread.start()

    def stop_bot(self):
        print("\n⚠️ Sending stop command to engine... Forcing cleanup.")
        self.stop_btn.setEnabled(False)
        
        if self.bot_thread and self.bot_thread.isRunning():
            self.bot_thread.requestInterruption()
            
            # Safely trigger the hard kill without crashing the GUI
            if hasattr(self.bot_thread, 'bot_instance'):
                try:
                    self.bot_thread.bot_instance.force_kill_all_operations()
                except Exception as e:
                    pass # Ignore errors if nothing was running

    def on_bot_finished(self):
        print("\n🔄 Engine fully stopped. Ready for new session.")
        
        # 1. Reset the UI buttons
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.timer.stop()
        # 2. Delete the old thread from memory to prevent ghost processes
        if self.bot_thread:
            self.bot_thread.deleteLater()
            self.bot_thread = None

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = BotDashboard()
    window.show()
    sys.exit(app.exec())