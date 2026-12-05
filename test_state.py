# test_state.py
import cv2
from emulator import EmulatorController
from state_detector import StateDetector, GameState
import time

def main():
    print("=== State Detection Tester ===\n")
    
    emulator = EmulatorController(adb_port="16384")
    emulator.connect()
    
    detector = StateDetector()
    
    print(f"\nLoaded {len(detector.templates)} templates")
    print("-" * 40)
    
    while True:
        print("\nCapturing screen...")
        screen_img = emulator.capture()
        
        if screen_img is None:
            print("Failed to capture!")
            break
        
        # Convert PIL to OpenCV format
        screen = cv2.cvtColor(cv2.imread('screen.png'), cv2.COLOR_BGR2RGB)
        
        # Detect state
        state = detector.detect_state(screen)
        print(f"Detected State: {state.value}")
        
        # Special warning for bot verify
        if state == GameState.BOT_VERIFY:
            print("\n⚠️  BOT VERIFICATION DETECTED!")
            print("   Action: Will need to solve CAPTCHA")
        
        # Show all matches
        print("\nAll template matches:")
        detector.print_all_matches(screen, threshold=0.75)
        
        # Wait before next capture
        time.sleep(2)
        
        response = input("\nCapture again? (y/n): ")
        if response.lower() != 'y':
            break

if __name__ == '__main__':
    main()
