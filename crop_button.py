# crop_button.py
import cv2
import os
from emulator import EmulatorController

class ButtonCropper:
    def __init__(self, scale=0.5):
        self.emulator = EmulatorController(adb_port="16384")
        self.emulator.connect()
        self.screenshot = None
        self.screenshot_path = 'screen.png'
        self.crop_coords = []
        self.scale = scale  # 0.5 = 50%, 0.75 = 75%, etc
    
    def capture_and_display(self):
        '''Capture screen and display scaled for cropping'''
        print("Capturing screen...")
        self.emulator.capture()
        self.screenshot = cv2.imread(self.screenshot_path)
        
        if self.screenshot is None:
            print("Failed to load screenshot")
            return False
        
        # Show original size info
        h, w = self.screenshot.shape[:2]
        print(f"Original size: {w}x{h}")
        print(f"Display scale: {self.scale*100}%")
        
        return True
    
    def interactive_crop(self, button_name):
        '''Let user draw rectangle to crop button'''
        print(f"\n=== Cropping Button: {button_name} ===")
        
        # Capture screen
        if not self.capture_and_display():
            return False
        
        # Create scaled copy for display
        h, w = self.screenshot.shape[:2]
        scaled_w = int(w * self.scale)
        scaled_h = int(h * self.scale)
        display_img = cv2.resize(self.screenshot, (scaled_w, scaled_h))
        display_copy = display_img.copy()
        
        self.crop_coords = []
        window_name = f'Crop {button_name} - Click corners, SPACE=save, ESC=cancel'
        
        def draw_rectangle(event, x, y, flags, param):
            '''Mouse callback to draw rectangle (coordinates in scaled space)'''
            if event == cv2.EVENT_LBUTTONDOWN:
                self.crop_coords.clear()
                self.crop_coords.append((x, y))
                print(f"  Start point: ({x}, {y})")
            
            elif event == cv2.EVENT_LBUTTONUP:
                self.crop_coords.append((x, y))
                print(f"  End point: ({x}, {y})")
                
                # Draw rectangle on copy
                cv2.rectangle(display_copy, self.crop_coords[0], self.crop_coords[1], (0, 255, 0), 2)
                cv2.imshow(window_name, display_copy)
        
        # CREATE WINDOW FIRST, then set callback
        cv2.imshow(window_name, display_copy)
        cv2.setMouseCallback(window_name, draw_rectangle)
        
        print("\nInstructions:")
        print("  1. Click at TOP-LEFT corner of button")
        print("  2. Click at BOTTOM-RIGHT corner of button")
        print("  3. Press SPACE to save, ESC to cancel")
        
        while True:
            key = cv2.waitKey(0)
            
            if key == 27:  # ESC
                print("❌ Cancelled")
                cv2.destroyAllWindows()
                return False
            
            elif key == 32:  # SPACE
                if len(self.crop_coords) == 2:
                    break
                else:
                    print("⚠️  Please click both corners first")
        
        # Convert scaled coordinates back to original size
        x1, y1 = self.crop_coords[0]
        x2, y2 = self.crop_coords[1]
        
        # Scale back to original
        x1 = int(x1 / self.scale)
        y1 = int(y1 / self.scale)
        x2 = int(x2 / self.scale)
        y2 = int(y2 / self.scale)
        
        # Ensure coordinates are in correct order
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        
        # Crop from original screenshot
        cropped = self.screenshot[y1:y2, x1:x2]
        
        if cropped.size == 0:
            print("❌ Invalid crop area")
            return False
        
        # Save button
        os.makedirs('buttons', exist_ok=True)
        save_path = f'buttons/{button_name}.png'
        cv2.imwrite(save_path, cropped)
        
        print(f"\n✓ Saved: {save_path}")
        print(f"  Size: {cropped.shape[1]}x{cropped.shape[0]} pixels")
        
        # Show cropped button
        cv2.imshow(f'Cropped: {button_name}', cropped)
        print("Press any key to continue...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        
        return True

if __name__ == '__main__':
    # Adjust window size here
    SCALE = 0.5  # 0.25, 0.5, 0.75, or 1.0
    
    cropper = ButtonCropper(scale=SCALE)
    
    buttons_to_crop = [
        'start_button',
        'claim_reward',
        'retry_button',
        'lobby_button'
    ]
    
    print(f"Window scale: {SCALE*100}%\n")
    
    for button in buttons_to_crop:
        response = input(f"\nCrop '{button}'? (y/n): ")
        if response.lower() == 'y':
            cropper.interactive_crop(button)
        else:
            print("Skipped")
    
    print("\n✅ Done!")
