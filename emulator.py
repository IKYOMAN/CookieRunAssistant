# Cookie Run Classic Assistant
import time
from PIL import Image
import subprocess

class EmulatorController:
    def __init__(self, adb_port="16384"):
        self.adb_port = adb_port
        self.connected = False
    
    def connect(self):
        try:
            print(f"Connecting to 127.0.0.1:{self.adb_port}...")
            result = subprocess.run(
                ["adb", "connect", f"127.0.0.1:{self.adb_port}"], 
                capture_output=True, 
                text=True
            )
            print(result.stdout)
        except Exception as e:
            print(f"Connection Error: {e}")
    
    def capture(self):
        try:
            subprocess.run(
                ["adb", "-s", f"127.0.0.1:{self.adb_port}", "shell", 
                 "screencap", "-p", "/sdcard/screen.png"], 
                check=True
            )
            subprocess.run(
                ["adb", "-s", f"127.0.0.1:{self.adb_port}", "pull", 
                 "/sdcard/screen.png", "screen.png"], 
                check=True
            )
            return Image.open("screen.png")
        except Exception as e:
            print(f"Screenshot failed: {e}")
            return None
    
    def tap(self, x, y):
        try:
            subprocess.run(
                ["adb", "-s", f"127.0.0.1:{self.adb_port}", "shell", 
                 "input", "tap", str(x), str(y)]
            )
            print(f"Tapped at ({x}, {y})")
        except Exception as e:
            print(f"Tap failed: {e}")
            
    def swipe(self, x1, y1, x2, y2, duration_ms):
        try:
            subprocess.run(
                ["adb", "-s", f"127.0.0.1:{self.adb_port}", "shell", 
                 "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)]
            )
        except Exception as e:
            print(f"Swipe/Hold failed: {e}")

if __name__ == "__main__":
    PORT = "16384"
    
    controller = EmulatorController(adb_port=PORT)
    controller.connect()
    
    img = controller.capture()
    if img:
        print("Screenshot saved!")
        img.show()
    else:
        print("Failed to capture")
