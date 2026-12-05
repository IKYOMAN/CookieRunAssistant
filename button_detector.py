# button_detector.py
import cv2
import numpy as np
from emulator import EmulatorController
import os

class ButtonDetector:
    def __init__(self, adb_port="16384"):
        self.emulator = EmulatorController(adb_port=adb_port)
        self.emulator.connect()
        self.buttons = {}
        self.load_buttons()
    
    def load_buttons(self, buttons_dir='buttons'):
        '''Load all cropped button templates'''
        if not os.path.exists(buttons_dir):
            print(f"Creating {buttons_dir}...")
            os.makedirs(buttons_dir)
            return
        
        for filename in os.listdir(buttons_dir):
            if filename.endswith(('.png', '.jpg')):
                path = os.path.join(buttons_dir, filename)
                button_img = cv2.imread(path)
                if button_img is not None:
                    # Strip extension from key (jump_button.png -> jump_button)
                    button_name = os.path.splitext(filename)[0]
                    self.buttons[button_name] = button_img
                    print(f"✓ Loaded: {button_name}")
    
    def find_button(self, screenshot_path, button_name, threshold=0.35):
        '''Find a button in screenshot and return its position'''
        if button_name not in self.buttons:
            print(f"❌ Button not found: {button_name}")
            print(f"   Available: {', '.join(self.buttons.keys())}")
            return None
        
        screen = cv2.imread(screenshot_path)
        button_template = self.buttons[button_name]
        
        screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        button_gray = cv2.cvtColor(button_template, cv2.COLOR_BGR2GRAY)
        
        # Match template
        result = cv2.matchTemplate(screen_gray, button_gray, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        if max_val >= threshold:
            h, w = button_gray.shape
            center_x = max_loc[0] + w // 2
            center_y = max_loc[1] + h // 2
            
            print(f"✓ Found '{button_name}' at ({center_x}, {center_y}) - {max_val:.2%}")
            return {
                'position': (center_x, center_y),
                'confidence': max_val,
                'bounds': (max_loc[0], max_loc[1], max_loc[0] + w, max_loc[1] + h)
            }
        
        print(f"✗ Not found '{button_name}' - confidence: {max_val:.2%}")
        return None
    
    def click_button(self, button_name, screenshot_path='screen.png', threshold=0.35):
        '''Find and click a button'''
        button_pos = self.find_button(screenshot_path, button_name, threshold=threshold)
        if button_pos:
            x, y = button_pos['position']
            self.emulator.tap(x, y)
            return True
        return False
    
    def find_all_buttons(self, screenshot_path, threshold=0.35):
        '''Find all buttons in current screenshot'''
        print(f"\n=== Scanning for buttons (threshold: {threshold}) ===")
        found = []
        
        for button_name in self.buttons.keys():
            result = self.find_button(screenshot_path, button_name, threshold=threshold)
            if result:
                found.append((button_name, result))
        
        print(f"\n✓ Found {len(found)} buttons\n")
        return found

if __name__ == '__main__':
    detector = ButtonDetector()
    print(f"\nLoaded {len(detector.buttons)} buttons:")
    for btn in detector.buttons.keys():
        print(f"  • {btn}")
