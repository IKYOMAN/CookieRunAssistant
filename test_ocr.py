import cv2
import numpy as np
from paddleocr import PaddleOCR
import logging
import time
from emulator import EmulatorController
from button_detector import ButtonDetector

# Suppress debug logs
logging.getLogger("ppocr").setLevel(logging.ERROR)

print("⏳ Connecting to emulator...")
emulator = EmulatorController(adb_port="16384")
emulator.connect()

# Initialize Button Detector for finding images
button_detector = ButtonDetector()

print("⏳ Loading PaddleOCR AI model...")
ocr = PaddleOCR(use_angle_cls=False, lang='en', show_log=False)

def read_number_at(screen, center_x, center_y, box_width=80, box_height=40, save_name="debug_crop.png"):
    """Crops a specific area and uses OCR to read a number."""
    x1 = int(center_x - (box_width / 2))
    x2 = int(center_x + (box_width / 2))
    y1 = int(center_y - (box_height / 2))
    y2 = int(center_y + (box_height / 2))
    
    crop = screen[y1:y2, x1:x2]
    
    # Save a debug image for the specific coordinate we are checking
    cv2.imwrite(save_name, crop)
    
    result = ocr.ocr(crop, cls=False)
    
    try:
        if result and result[0]:
            raw_text = result[0][0][1][0]
            clean_text = ''.join(filter(str.isdigit, raw_text))
            if clean_text:
                return int(clean_text)
    except Exception:
        pass
    return None

def process_send_hearts():
    """Loops to send hearts, scrolling when necessary, until none are left."""
    print("\n  → Starting Send Hearts Routine...")
    
    # We track empty swipes. If we swipe and still find nothing, we've hit the bottom of the list.
    empty_swipes = 0
    max_empty_swipes = 5 
    
    while empty_swipes < max_empty_swipes:
        emulator.capture() # Take a fresh screenshot for the button detector
        
        print("    🔍 Looking for 'send_heart_button'...")
        # Looks for the send heart button (make sure your ButtonDetector is looking in the 'buttons' folder!)
        if button_detector.click_button('send_heart_button', threshold=0.75):
            print("    ✓ Clicked Send Heart!")
            time.sleep(1.0) # Wait for the first confirmation pop-up to appear
            
            # --- NEW LOGIC: Look for and click Confirm 2 times ---
            for confirm_count in range(1, 3):
                emulator.capture() # Take a new screenshot for each confirm check
                print(f"    🔍 Looking for 'confirm_button' ({confirm_count}/2)...")
                
                if button_detector.click_button('confirm_button', threshold=0.75):
                    print(f"    ✓ Clicked Confirm ({confirm_count}/2)!")
                else:
                    print(f"    ⚠️ Could not find confirm button ({confirm_count}/2).")
                
                # Wait a moment for the second pop-up to appear (or for the menu to settle)
                time.sleep(1.0) 
            # ------------------------------------------------------
            
            empty_swipes = 0 # Reset swipe counter since we successfully found a heart button
            
        else:
            print("    No 'send heart' button found on screen.")
            print("    📜 Swiping to scroll down...")
            # To scroll a list down, we start at 590,530 and drag our finger UP to 590,0
            emulator.swipe(590, 530, 590, 0, 800)
            time.sleep(1.5) # Wait for the scrolling animation to come to a complete stop
            empty_swipes += 1
            
    print("  ⏹️ Finished sending hearts. Reached the end of the list.")

def click_until_gone(button_name, max_attempts=999):
    """Loops to click a button until it can no longer be found on screen."""
    print(f"    🔍 Starting loop: Clicking '{button_name}' until gone...")
    for _ in range(max_attempts):
        emulator.capture()
        if button_detector.click_button(button_name, threshold=0.75):
            print(f"    ✓ Clicked '{button_name}'")
            time.sleep(0.5) # Wait for UI reaction
        else:
            print(f"    ✓ '{button_name}' no longer found. Done.")
            emulator.capture()
            if button_detector.click_button('x_button', threshold=0.75):
                print("    ✓ Clicked X button!")
                time.sleep(1.5)
            else:
                print("    ⚠️ Could not find X button.")
            return True
    return False

def check_and_manage_hearts(target_x):
    """Main logic block for checking and managing hearts."""
    print("\n📸 Capturing screen...")
    img_pil = emulator.capture()
    if img_pil is None:
        return

    screen = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

    print("🔍 Reading Heart Count at (1508, 47)...")
    hearts = read_number_at(screen, 1508, 47, save_name="debug_hearts_crop.png")
    
    if hearts is not None and hearts < target_x:
        print(f"    ⚠️  Hearts ({hearts}) < Target ({target_x}).")
        
        print("    🔍 Checking for number at (1068, 976)...")
        number_at_1068 = read_number_at(screen, 1068, 976, save_name="debug_1068_crop.png")
        
        if number_at_1068 is not None:
            # 1. Tap the area
            print(f"    ✓ Found number '{number_at_1068}'. Clicking it!")
            emulator.tap(1068, 976)
            time.sleep(2.0) # Wait for the menu to open
            
            # 2. Find and click "Quick Receive and Send Lives"
            print("    🔍 Looking for 'quick_receive_send_lives' button...")
            emulator.capture()
            if button_detector.click_button('quick_receive_send_lives', threshold=0.75):
                print("    ✓ Clicked 'Quick Receive and Send Lives'!")
                time.sleep(1.5)
                
                # 3. Loop finding 'confirm_button' until it's gone
                click_until_gone('confirm_button')
            else:
                print("    ⚠️ Could not find 'quick_receive_send_lives' button.")
                
        else:
            print("    ⚠️  No number found at (1068, 976). Initiating Manual Heart Sending.")
            process_send_hearts()
    else:
        print(f"    ✅  Hearts sufficient or OCR failed.")

if __name__ == "__main__":
    # SET YOUR 'X' VARIABLE HERE
    MINIMUM_HEARTS = 250
    check_and_manage_hearts(target_x=MINIMUM_HEARTS)