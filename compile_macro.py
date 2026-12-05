import json
import subprocess
import time
from emulator import EmulatorController
from button_detector import ButtonDetector

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
MACRO_FILE = "gold.json"
SH_FILE = "macro.sh"
START_OFFSET = 0.0
# ==========================================

print(f"\n⏳ Connecting to emulator and AI modules...")
emulator = EmulatorController(adb_port="16384")
emulator.connect()
button_detector = ButtonDetector()

def auto_start_game():
    print("    → Looking for Play! button")
    emulator.capture()
    if button_detector.click_button('play_button', threshold=0.35):
        print("    ✓ Clicked Play!")
        
        print("    🔄 Spamming Pause button during loading screen...")
        # Spam X=1778 Y=46 inside Android for ~6 seconds
        # We use a shell loop so it runs at maximum speed natively
        spam_cmd = "i=0; while [ $i -lt 50 ]; do input tap 1778 46; sleep 0.1; i=$((i+1)); done"
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", spam_cmd])
        
        print("    ⏸️ Game paused! Clicking Continue...")
        # Tap Continue button
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "input tap 934 432"])
        
        print("    ⏳ 2-second countdown...")
        
        return True
        
    print("    ⚠️ Could not find Play! button.")
    return False
def compile_to_shell():
    try:
        with open(MACRO_FILE, 'r') as f:
            sequence = json.load(f)
    except FileNotFoundError:
        print(f"❌ ERROR: Could not find '{MACRO_FILE}'")
        return False

    sh_lines = ["#!/system/bin/sh", "echo '▶️ Macro started inside emulator'"]

    previous_execution_time = 0.0 # Track the time Android spends tapping/swiping

    for i, step in enumerate(sequence):
        delay = step.get("delay", 0)
        
        if i == 0 and delay > 0:
            delay = max(0.0, delay - START_OFFSET)
            
        # Subtract the time the previous action took (overhead + hold duration)
        adjusted_delay = max(0.0, delay - previous_execution_time)
        
        if adjusted_delay > 0:
            micro_delay = int(adjusted_delay * 1000000)
            sh_lines.append(f"usleep {micro_delay}")

        if step["action"] == "tap":
            sh_lines.append(f"input swipe {step['x']} {step['y']} {step['x']} {step['y']} 1")
            previous_execution_time = 0.014 # Your 14ms tap overhead
            
        elif step["action"] == "hold":
            hold_ms = int(step.get("hold_time", 0.5) * 1000)
            sh_lines.append(f"input swipe {step['x']} {step['y']} {step['x']} {step['y']} {hold_ms}")
            # Slide took hold_ms PLUS the 14ms overhead!
            previous_execution_time = step.get("hold_time", 0.5) + 0.014

    sh_lines.append("echo '✅ Macro finished'")

    # Using utf-8 so Windows doesn't crash on the emoji symbols
    with open(SH_FILE, 'w', newline='\n', encoding='utf-8') as f:
        f.write("\n".join(sh_lines) + "\n")
        
    print(f"✅ Compiled {len(sequence)} steps into {SH_FILE}")
    return True

def run_on_emulator():
    print("⏳ Pushing script to emulator...")
    subprocess.run(["adb", "-s", "127.0.0.1:16384", "push", SH_FILE, "/data/local/tmp/macro.sh"])
    subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "chmod", "777", "/data/local/tmp/macro.sh"])
    
    print("🚀 Firing full sequence internally! (Look at the emulator)")
    subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "sh", "/data/local/tmp/macro.sh"])

if __name__ == "__main__":
    if compile_to_shell():
        # First, let Python click the play button using Computer Vision
        if auto_start_game():
            # Immediately trigger the shell script right after the click
            run_on_emulator()
        else:
            print("\n❌ Playback aborted because Play button was not found.")