import subprocess
import sys
from emulator import EmulatorController
from button_detector import ButtonDetector
import time
# 1. Get the desired filename first
macro_name = input("📁 Enter a name to save this run: ").strip()
if not macro_name:
    macro_name = "macro_data"
output_file = f"{macro_name}.json"

# 2. Connect to the game
print(f"\n⏳ Connecting to emulator and AI modules...")
emulator = EmulatorController(adb_port="16384")
emulator.connect()
button_detector = ButtonDetector()

def auto_start_recording():
    print("    → Looking for Play! button")
    emulator.capture()
    if button_detector.click_button('play_button', threshold=0.35):
        print("    ✓ Clicked Play!")
        
        print("    🔄 Spamming Pause button during loading screen...")
        spam_cmd = "i=0; while [ $i -lt 50 ]; do input tap 1778 46; sleep 0.1; i=$((i+1)); done"
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", spam_cmd])
        
        print("    ⏸️ Game paused! Clicking Continue...")
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "input tap 934 432"])
        
        print("    ⏳ 2-second countdown... Get ready!")
        time.sleep(0.1)
        '''
        start_time = time.time()
        print("    → Waiting 6.1 seconds...")
        while time.time() - start_time < 1.5:
            time.sleep(0.1)
                                
        print("    → Tapping middle screen")
        emulator.tap(1920/2, 1080/2)
        '''
        print("    🚀 Handing over control to C++ Recorder...\n")
        # Clock starts the exact millisecond this runs
        subprocess.run(["recorder.exe", output_file])
        return True
        
    print("    ⚠️ Could not find Play! button.")
    return False
if __name__ == "__main__":
    auto_start_recording()