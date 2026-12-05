# test_button_click.py
from button_detector import ButtonDetector
from emulator import EmulatorController
import time

def main():
    print("=== Button Detection & Click Test ===\n")
    
    detector = ButtonDetector()
    emulator = EmulatorController(adb_port="16384")
    emulator.connect()
    
    print(f"Loaded {len(detector.buttons)} buttons")
    for btn in detector.buttons.keys():
        print(f"  • {btn}")
    
    # Lower threshold for better detection
    DETECTION_THRESHOLD = 0.35  # Lowered to 0.35
    
    while True:
        print("\n--- Options ---")
        print("1. Capture screen")
        print("2. Find all buttons (threshold 0.35)")
        print("3. Click jump button")
        print("4. Click slide button")
        print("5. Click start_run button")
        print("6. Click claim_reward button")
        print("7. Adjust threshold")
        print("8. Exit")
        
        choice = input("\nChoice: ")
        
        if choice == '1':
            print("Capturing...")
            emulator.capture()
            print("✓ Screen saved")
        
        elif choice == '2':
            print(f"\nScanning for buttons (threshold: {DETECTION_THRESHOLD})...")
            detector.find_all_buttons('screen.png', threshold=DETECTION_THRESHOLD)
        
        elif choice == '3':
            print("Clicking jump button...")
            if detector.click_button('jump_button', threshold=DETECTION_THRESHOLD):
                print("✓ Jumped!")
                time.sleep(0.3)
            else:
                print("✗ Jump button not found")
        
        elif choice == '4':
            print("Clicking slide button...")
            if detector.click_button('slide_button', threshold=DETECTION_THRESHOLD):
                print("✓ Slid!")
                time.sleep(0.3)
            else:
                print("✗ Slide button not found")
        
        elif choice == '5':
            print("Clicking start_run button...")
            if detector.click_button('start_run', threshold=DETECTION_THRESHOLD):
                print("✓ Run started!")
                time.sleep(1)
            else:
                print("✗ Start button not found")
        
        elif choice == '6':
            print("Clicking claim_reward button...")
            if detector.click_button('claim_reward', threshold=DETECTION_THRESHOLD):
                print("✓ Reward claimed!")
                time.sleep(1)
            else:
                print("✗ Claim button not found")
        
        elif choice == '7':
            try:
                new_threshold = float(input("Enter new threshold (0.2-0.95): "))
                if 0.2 <= new_threshold <= 0.95:
                    DETECTION_THRESHOLD = new_threshold
                    print(f"✓ Threshold set to {DETECTION_THRESHOLD}")
                else:
                    print("Invalid range")
            except:
                print("Invalid input")
        
        elif choice == '8':
            break

if __name__ == '__main__':
    main()
