import json
import time
import sys
import msvcrt
from emulator import EmulatorController
from button_detector import ButtonDetector

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
MACRO_FILE = "gold.json"  
START_OFFSET = 0.0
# ==========================================

print(f"\n⏳ Connecting to emulator and AI modules...")
emulator = EmulatorController(adb_port="16384")
emulator.connect()
button_detector = ButtonDetector()

def check_f10():
    if msvcrt.kbhit():
        key = msvcrt.getch()
        if key in (b'\x00', b'\xe0'):
            special_key = msvcrt.getch()
            if special_key == b'D': return True
    return False

def auto_start_game():
    print("    → Looking for Play! button")
    emulator.capture()
    if button_detector.click_button('play_button', threshold=0.35):
        print("    ✓ Clicked Play!")
        return True
    return False

def play_macro():
    try:
        with open(MACRO_FILE, 'r') as f:
            sequence = json.load(f)
    except FileNotFoundError:
        print(f"❌ ERROR: Could not find '{MACRO_FILE}'.")
        sys.exit()

    if not auto_start_game(): return

    print("\n🚀 Starting playback (Press F10 to stop)...")
    expected_timeline_time = time.time()
    
    for i, step in enumerate(sequence, 1):
        if check_f10(): return

        delay = step.get("delay", 0)
        if i == 1: delay = max(0.0, delay - START_OFFSET)
        
        expected_timeline_time += delay

        # Sync Loop
        while time.time() < expected_timeline_time:
            if check_f10(): return
            time.sleep(0.001)

        # Execute Action
        start_exec = time.time()
        
        if step["action"] == "tap":
            print(f"  [{i}] 👆 Tap ({step['x']}, {step['y']})")
            emulator.tap(step["x"], step["y"])
            
        elif step["action"] == "hold":
            hold_sec = step.get("hold_time", 0.5)
            print(f"  [{i}] ⬇️ Holding ({step['x']}, {step['y']}) for {hold_sec}s")
            
            # Perform hold
            emulator.swipe(step["x"], step["y"], step["x"], step["y"], int(hold_sec * 1000))
            
            # --- FORCE RELEASE SIGNAL ---
            # Send a micro-tap at the end to force the emulator to clear the input
            emulator.tap(step["x"], step["y"]) 
            
            expected_timeline_time += hold_sec
        
        # --- COMMAND COOL-DOWN ---
        # Force a small gap to clear ADB socket buffer
        time.sleep(0.05)
        
        # Account for execution time and cool-down in the timeline
        exec_duration = time.time() - start_exec
        expected_timeline_time += exec_duration

    print("\n✅ Macro finished!")

if __name__ == "__main__":
    play_macro()