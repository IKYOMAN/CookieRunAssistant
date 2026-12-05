# state_action_bot.py
import cv2
import time
import msvcrt
import numpy as np
import logging
from paddleocr import PaddleOCR
from state_detector import StateDetector, GameState
from button_detector import ButtonDetector
from emulator import EmulatorController
import json # <--- ADD THIS
import subprocess # <--- MAKE SURE THIS IS HERE

# Suppress debug logs globally
logging.getLogger("ppocr").setLevel(logging.ERROR)

class StateActionBot:
    def __init__(self, adb_port="16384", skip_hearts=False, use_relay=False, buy_boost=False, use_fast=False):
        self.emulator = EmulatorController(adb_port=adb_port)
        self.skip_hearts = skip_hearts
        self.use_relay = use_relay
        self.buy_boost = buy_boost
        self.use_fast = use_fast
        self.emulator.connect()
        print(f"🧠 BOT BOOTUP CHECK -> Skip Hearts is set to: {self.skip_hearts}")
        
        self.state_detector = StateDetector()
        self.button_detector = ButtonDetector()
        
        # --- NEW: Initialize PaddleOCR ---
        print("⏳ Loading PaddleOCR AI model...")
        self.ocr = PaddleOCR(use_angle_cls=False, lang='en', show_log=False)
        self.minimum_hearts = 0 
        self.last_heart_process_time = 0
        self.coin_count = 0
        self.box_count = 0
        self.game_cycle = 0
        
        # --- NEW: Macro Configuration ---
        self.macro_file = "gold.json"
        self.sh_file = "macro.sh"
        self.start_offset = 0.0
        self.macro_process = None
        # ---------------------------------
        
        self.previous_state = None
        self.stop_requested = False
        
        print("✓ Bot initialized\n")
    
    def print_all_state_confidence(self, screen):
        print("\n  All State Confidence Levels:")
        states_to_check = [
            ('lobby_screen.png', 'LOBBY'),
            ('in_game_ui.png', 'IN_GAME'),
            ('buy_boost_screen.png', 'BUY_BOOST'),
            ('score_screen.png', 'SCORE_SCREEN'),
            ('reward_box.png', 'REWARD_BOX'),
            ('bot_check.png', 'BOT_CHECK'),
        ]
        
        for template_name, state_name in states_to_check:
            result = self.state_detector.match_template(screen, template_name, threshold=0.0)
            confidence = result['confidence'] * 100
            
            if confidence >= 80:
                marker = "✓"
            elif confidence >= 50:
                marker = "≈"
            else:
                marker = "✗"
            
            print(f"    {marker} {state_name:12} : {confidence:6.2f}%")
        print()
    
    def check_stop_key(self):
        if msvcrt.kbhit():
            key = msvcrt.getch()
            
            # 1. Check if the key is a "special" key (Function key, arrow key, etc.)
            if key in (b'\x00', b'\xe0'):
                # 2. Read the second byte to see exactly which special key it is
                special_key = msvcrt.getch()
                
                # 3. F10 corresponds to the byte b'D'
                if special_key == b'D':
                    self.stop_requested = True
                    return True
                    
        return False
    
    def get_screen_center(self):
        img = cv2.imread('screen.png')
        h, w = img.shape[:2]
        return (w // 2, h // 2)
    
    def read_number_at(self, screen, center_x, center_y, box_width=110, box_height=40, save_name="debug_crop.png"):
        x1 = int(center_x - (box_width / 2)) 
        # Add the extension specifically to the right boundary
        x2 = int(center_x + (box_width / 2))  
        y1 = int(center_y - (box_height / 2)) 
        y2 = int(center_y + (box_height / 2))
        
        crop = screen[y1:y2, x1:x2]
        cv2.imwrite(save_name, crop)
        
        result = self.ocr.ocr(crop, cls=False)
        
        try:
            if result and result[0]:
                raw_text = result[0][0][1][0]
                clean_text = ''.join(filter(str.isdigit, raw_text))
                if clean_text:
                    return int(clean_text)
        except Exception:
            pass
        return None
    
    def force_kill_all_operations(self):
        """Violently terminates all known background ADB commands and subprocesses."""
        print("    🛑 FORCE KILL: Wiping background processes...")
        self.stop_macro()
        
        # FIX: Replaced self.adb_port with the hardcoded address to match the rest of the script
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "pkill -f 'input tap 1778 46'"])
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "pkill -f sleep"])

    def read_coin_at(self, screen, center_x, center_y, box_width=210, box_height=55, save_name="debug_crop.png"):
            x1 = int(center_x - (box_width / 2)) 
            # Add the extension specifically to the right boundary
            x2 = int(center_x + (box_width / 2))  
            y1 = int(center_y - (box_height / 2)) 
            y2 = int(center_y + (box_height / 2))
            
            crop = screen[y1:y2, x1:x2]
            cv2.imwrite(save_name, crop)
            
            result = self.ocr.ocr(crop, cls=False)
            
            try:
                if result and result[0]:
                    raw_text = result[0][0][1][0]
                    clean_text = ''.join(filter(str.isdigit, raw_text))
                    if clean_text:
                        return int(clean_text)
            except Exception:
                pass
            return None

    def click_until_gone(self, button_name, max_attempts=999):
        print(f"    🔍 Starting loop: Clicking '{button_name}' until gone...")
        for _ in range(max_attempts):
            if self.check_stop_key(): 
                return False
            self.emulator.capture()
            if self.button_detector.click_button(button_name, threshold=0.75):
                print(f"    ✓ Clicked '{button_name}'")
                time.sleep(1.5)
            else:
                print(f"    ✓ '{button_name}' no longer found. Done.")
                self.emulator.capture()
                if self.button_detector.click_button('x_button', threshold=0.75):
                    print("    ✓ Clicked X button!")
                    time.sleep(1.5)
                else:
                    print("    ⚠️ Could not find X button.")
                return True
        return False

    def process_send_hearts(self):
        print("\n  → Starting Send Hearts Routine...")
        empty_swipes = 0
        max_empty_swipes = 7 
        
        while empty_swipes < max_empty_swipes:
            self.emulator.capture()
            if self.check_stop_key():
                print("  ⏹️ Heart sending aborted by user.")
                return False
            print("    🔍 Looking for 'send_heart_button'...")
            
            if self.button_detector.click_button('send_heart_button', threshold=0.75):
                print("    ✓ Clicked Send Heart!")
                time.sleep(1.0)
                
                successful_confirms = 0
                attempts = 0
                max_attempts = 8  # Safety net to prevent infinite loops
                
                while successful_confirms < 2 and attempts < max_attempts:
                    self.emulator.capture()
                    print(f"    🔍 Looking for 'confirm_button' (Got {successful_confirms}/2)...")
                    
                    if self.button_detector.click_button('confirm_button', threshold=0.75):
                        successful_confirms += 1
                        print(f"    ✓ Clicked Confirm ({successful_confirms}/2)!")
                    else:
                        print("    ⚠️ Could not find confirm button. Retrying...")
                    
                    attempts += 1
                    time.sleep(0.35)
                
                if successful_confirms < 2:
                    print("    ⚠️ Warning: Moved on without getting 2 confirms to prevent getting stuck.")
                
                empty_swipes = 0 
            else:
                print("    No 'send heart' button found on screen.")
                print("    📜 Swiping to scroll down...")
                empty_swipes += 1
                print(f"    ✓ Swipe count : ({empty_swipes})!")
                self.emulator.swipe(590, 530, 590, 0, 800)
                time.sleep(1.0)
                
        print("  ⏹️ Finished sending hearts. Reached the end of the list.")

    def compile_to_shell(self):
        try:
            with open(self.macro_file, 'r') as f:
                sequence = json.load(f)
        except FileNotFoundError:
            print(f"    ❌ ERROR: Could not find '{self.macro_file}'")
            return False

        sh_lines = ["#!/system/bin/sh", "echo '▶️ Macro started inside emulator'"]
        previous_execution_time = 0.0 

        for i, step in enumerate(sequence):
            delay = step.get("delay", 0)
            
            if i == 0 and delay > 0:
                delay = max(0.0, delay - self.start_offset)
                
            adjusted_delay = max(0.0, delay - previous_execution_time)
            
            if adjusted_delay > 0:
                micro_delay = int(adjusted_delay * 1000000)
                sh_lines.append(f"usleep {micro_delay}")

            if step["action"] == "tap":
                sh_lines.append(f"input swipe {step['x']} {step['y']} {step['x']} {step['y']} 1")
                previous_execution_time = 0.014 
                
            elif step["action"] == "hold":
                hold_ms = int(step.get("hold_time", 0.5) * 1000)
                sh_lines.append(f"input swipe {step['x']} {step['y']} {step['x']} {step['y']} {hold_ms}")
                previous_execution_time = step.get("hold_time", 0.5) + 0.014

        with open(self.sh_file, 'w', newline='\n', encoding='utf-8') as f:
            f.write("\n".join(sh_lines) + "\n")
            
        print(f"    ✅ Compiled {len(sequence)} steps into {self.sh_file}")
        return True

    def start_macro(self):
        print("    ⏳ Pushing script to emulator...")
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "push", self.sh_file, "/data/local/tmp/macro.sh"])
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "chmod", "777", "/data/local/tmp/macro.sh"])
        
        print("    🚀 Firing macro in the background!")
        # Use Popen so Python doesn't freeze!
        self.macro_process = subprocess.Popen(
            ["adb", "-s", "127.0.0.1:16384", "shell", "sh", "/data/local/tmp/macro.sh"]
        )

    def stop_macro(self):
        if self.macro_process:
            print("    🛑 Terminating Python background process...")
            self.macro_process.terminate()
            self.macro_process = None
            
        # Hard-kill the script inside Android to stop it jumping instantly
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "pkill -f macro.sh"])
        subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "pkill -f sleep"])

    def take_action(self, state):
        if state == GameState.LOBBY:
            return self.action_lobby()
        elif state == GameState.IN_GAME:
            return self.action_in_game()
        elif state == GameState.SCORE_SCREEN:
            return self.action_score_screen()
        elif state == GameState.BUY_BOOST:
            return self.action_buy_boost()
        elif state == GameState.REWARD_BOX:
            return self.action_reward_box()
        elif state == GameState.BOT_CHECK:
            return self.action_bot_check()
        elif state == GameState.UNKNOWN:
            return self.action_unknown()
        else:
            return False

    def action_bot_check(self):
        print("  → Handling BOT_CHECK: Sliding Window Search (3 Rounds)")
        
        for round_num in range(1, 4):
            print(f"\n    --- Bot Check Round {round_num}/3 ---")
            
            self.emulator.capture()
            screen = cv2.imread('screen.png')
            
            if screen is None:
                print("    ✗ Error: Could not read screen.")
                return False
                
            screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
            
            row1_y = 470
            row2_y = 860
            col1_x = 658
            col2_x = 952
            col3_x = 1245
            
            centers = [
                (col1_x, row1_y), (col2_x, row1_y), (col3_x, row1_y),
                (col1_x, row2_y), (col2_x, row2_y), (col3_x, row2_y)
            ]
            
            # 1. Extract Large Search Areas for all cards
            search_size = 80 
            search_areas = []
            
            for x, y in centers:
                crop = screen_gray[y-search_size:y+search_size, x-search_size:x+search_size]
                search_areas.append(crop)
                
            # 2. Create a TIGHT template from Card 0
            template_size = 60 
            x0, y0 = centers[0]
            card_0_template = screen_gray[y0-template_size:y0+template_size, x0-template_size:x0+template_size]

            # 3. Calculate and store scores once
            scores = {}
            for i in range(1, 6):
                result = cv2.matchTemplate(search_areas[i], card_0_template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, _ = cv2.minMaxLoc(result)
                scores[i] = max_val

            # 4. Two-Pass Evaluation
            thresholds_to_try = [0.70, 0.82]
            target_indices = []
            
            for threshold in thresholds_to_try:
                matches_with_0 = [i for i, score in scores.items() if score >= threshold]
                
                # Determine which cards are the odd ones out
                if len(matches_with_0) == 1:
                    target_indices = [0, matches_with_0[0]]
                    break # Success, exit threshold loop
                elif len(matches_with_0) == 3:
                    all_indices = set(range(1, 6))
                    target_indices = list(all_indices - set(matches_with_0))
                    break # Success, exit threshold loop
            
            if not target_indices:
                print(f"    ✗ Error: Unexpected match count in Round {round_num} after all passes.")
                print("      Assuming the bot check ended early or failed. Returning to main loop.")
                return False
                
            # 5. Tap the target cards
            if len(target_indices) == 2:
                for idx in target_indices:
                    x, y = centers[idx]
                    print(f"    ✓ Tapping target card at ({x}, {y})")
                    self.emulator.tap(x, y)
                    time.sleep(0.5) 
                
                print(f"    ✓ Round {round_num} completed.")
                
                if round_num < 3:
                    print("    → Waiting 2 seconds for next round to load...")
                    time.sleep(2.0) 
            
        print("\n    ✓ Successfully completed all 3 bot check rounds.")
        time.sleep(2) 
        return True
    
    def action_lobby(self):
        print("  → Handling LOBBY State")
        self.emulator.capture()
        screen = cv2.imread('screen.png')
        if screen is None:
            return False
            
        # 1. OCR: Check the mailbox number first
        print("    🔍 Checking for number at (1068, 976)...")
        number_at_1068 = self.read_number_at(screen, 1068, 976, save_name="debug_1068_crop.png")

        # 2. OCR: Check current hearts
        print("    🔍 Reading Heart Count at (1508, 47)...")
        hearts = self.read_number_at(screen, 1508, 47, save_name="debug_hearts_crop.png")
        if hearts is not None:
            print(f"    ❤️  Current Hearts: {hearts}")
        else:
            print("    ⚠️  OCR failed to read heart count.")

        # 3. Evaluate Triggers (1 Hour Passed OR Low Hearts)
        current_time = time.time()
        time_elapsed = current_time - self.last_heart_process_time
        one_hour_passed = time_elapsed >= 7200  #  4 hour
        
        hearts_low = (hearts is not None and hearts < self.minimum_hearts)

        if number_at_1068 is not None:
                print(f"    ✓ Found number '{number_at_1068}'. Clicking it!")
                self.emulator.tap(1068, 976)
                time.sleep(2.0) 
                
                print("    🔍 Looking for 'quick_receive_send_lives' button...")
                self.emulator.capture()
                if self.button_detector.click_button('quick_receive_send_lives', threshold=0.75):
                    print("    ✓ Clicked 'Quick Receive and Send Lives'!")
                    time.sleep(1.5)
                    self.click_until_gone('confirm_button')
                else:
                    print("    ⚠️ Could not find 'quick_receive_send_lives' button.")
    
        if one_hour_passed or hearts_low:
            if one_hour_passed:
                print("    ⏰ 2 Hour passed (or first run). Initiating Heart Routine.")
            else:
                print(f"    ⚠️ Hearts ({hearts}) < Target ({self.minimum_hearts}). Initiating Heart Routine.")

            # Reset the timer since we are processing hearts now
            self.last_heart_process_time = current_time

            print("    ⚠️ No number found at (1068, 976). Initiating Manual Heart Sending.")
            self.process_send_hearts()
        else:
            # Tell the user how long until the next forced check
            time_left = int(7200 - time_elapsed)
            mins_left = time_left // 60
            print(f"    ✅  Hearts sufficient. Next periodic check in ~{mins_left} minutes.")

        # 5. Finally, look for the Play button to start the game
        print("    → Looking for Play! button")
        self.emulator.capture()
        time.sleep(2)
        if self.button_detector.click_button('play_button', threshold=0.35):
            print("    ✓ Clicked Play!")
            time.sleep(2)
            return True
            
        return False
    
    def action_in_game(self):
        print("  → Game is auto-playing. Monitoring for Relay button and state changes...")
        
        while True:
            # Check manual kill switch
            if self.check_stop_key():
                self.stop_macro()
                return False
              
            self.emulator.capture()

            if self.use_relay:
                # Check for relay button (Make sure 'relay_button.png' is in your templates folder!)
                if self.button_detector.click_button('relay_button', threshold=0.75): 
                    print("    🔄 Relay button detected! Stopping macro...")
                    self.stop_macro()
                    
                    
                    #center_x, center_y = self.get_screen_center()
                    #print(f"    → Tapping middle screen at ({center_x}, {center_y})")
                    #self.emulator.tap(center_x, center_y)
                    
                    # Give it a second to register before continuing to monitor the relay cookie
                    #time.sleep(1)
                    
                    self.emulator.tap(1792, 46)
                    self.emulator.tap(1792, 46)
                    time.sleep(1)
                    self.emulator.tap(936, 638)
                    time.sleep(1)
                    self.emulator.tap(940, 568)
        
            # Check if the game state naturally ended (Game Over / Score Screen)
            screen = cv2.cvtColor(cv2.imread('screen.png'), cv2.COLOR_BGR2RGB)
            current_state = self.state_detector.detect_state(screen)
            
            if current_state != GameState.IN_GAME:
                print(f"    ← State changed to {current_state.value}. Exiting in-game loop.")
                self.stop_macro() # Failsafe: Ensure macro dies when game ends
                return True
            #print(f"     → 🤖 Game cycle : {self.game_cycle}")
            #print(f"     → 🪙 Coin count : {self.coin_count}")    
            #print(f"     → 📦 Box count : {self.box_count}")    
            time.sleep(1.0) # Wait 1 sec between checks so we don't lag the emulator
    
    def action_score_screen(self):
        print("  → Looking for OK button")
        time.sleep(1)
        self.emulator.capture()
        screen = cv2.imread('screen.png')
        if screen is None:
            return False
        center_x, center_y = 1538, 342
        search_size = 120  # This creates a 160x160 pixel search area (adjust if box.png is larger)
            
        y1 = center_y - search_size
        y2 = center_y + search_size
        x1 = center_x - search_size
        x2 = center_x + search_size
    
        search_area = screen[y1:y2, x1:x2]
        box_template = cv2.imread('box.png') 
            
        if box_template is not None:
                # 5. Run template matching on the tiny cropped area
            result = cv2.matchTemplate(search_area, box_template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
                
                # 6. If the image is found with 60%+ confidence, increment your counter
            if max_val >= 0.6:
                self.box_count += 1
                print(f"    📦 Box found at ({center_x}, {center_y})! Total boxes: {self.box_count}")
        else:
            print("    ⚠️ Error: Could not load 'box.png' from disk.")

        coin_number = self.read_coin_at(screen, 1575, 605, save_name="debug_coin_crop.png")       
        if coin_number is not None:
            self.coin_count += coin_number

        self.game_cycle += 1

        if self.button_detector.click_button('ok_button', threshold=0.35):
            print("    ✓ Clicked OK")
            time.sleep(2)
            return True
        return False
    
    def action_buy_boost(self):
        print("  → Handling BUY_BOOST State")
        if self.use_relay:     
            # 1. Buy Relay (if needed)
            print("    🔍 Checking relay amount at (634, 820)...")
            self.emulator.tap(634, 820)
            time.sleep(1.0)
            self.emulator.tap(634, 820)
            
            self.emulator.capture() 
            if self.button_detector.click_button('buy_button', threshold=0.75):
                print("    ✓ Clicked Buy (Relay)!")
                time.sleep(1.5) 
            else:
                print("    ℹ️ No 'buy_button' found for Relay (might already have enough).")

        if self.use_fast:
            # 2. Buy Relay (if needed)
                        print("    🔍 Checking relay amount at (400, 820)...")
                        self.emulator.tap(400, 820)
                        time.sleep(1.0)
                        self.emulator.tap(400, 820)
                        
                        self.emulator.capture() 
                        if self.button_detector.click_button('buy_button', threshold=0.75):
                            print("    ✓ Clicked Buy (Fast Start)!")
                            time.sleep(1.5) 
                        else:
                            print("    ℹ️ No 'buy_button' found for Fast Start (might already have enough).")

        if self.buy_boost:   
            
            # 3. Open Random Boost Menu
            print("    → Opening Random Boost menu...")     
            self.emulator.tap(804, 892)
            time.sleep(1.5)
            self.emulator.tap(804, 892)

            # 4. Select Multi-Buy Option (WITH RETRY)
            print("    🔍 Looking for 'Multi_button'...")
            for attempt in range(5):
                self.emulator.capture() 
                if self.button_detector.click_button('Multi_button', threshold=0.75):
                    print(f"    ✓ Clicked Multi_button! (Attempt {attempt + 1})")
                    time.sleep(1.0) 
                    break # Exit the retry loop once successful
                else:
                    print(f"      ... Retrying 'Multi_button' ({attempt + 1}/5)")
                    time.sleep(1.0)

            # 5. Initiate Multi-Buy (WITH RETRY)
            print("    🔍 Looking for 'Multi_buy_button'...")
            for attempt in range(5):
                self.emulator.capture() 
                if self.button_detector.click_button('Multi_buy_button', threshold=0.75):
                    print(f"    ✓ Clicked Multi_buy_button! (Attempt {attempt + 1})")
                    time.sleep(1.5) 
                    break # Exit the retry loop once successful
                else:
                    print(f"      ... Retrying 'Multi_buy_button' ({attempt + 1}/5)")
                    time.sleep(1.0)

            # 6. Wait for Double Coin (With Safety Timeout)
            print("    ⏳ Waiting for Double Coin boost to roll...")
            max_attempts = 30
            found_double_coin = False
            
            for attempt in range(max_attempts):
                self.emulator.capture()
                if self.button_detector.click_button('Double_coin', threshold=0.75):
                    print(f"    ✓ Found Double Coin on attempt {attempt + 1}!")
                    found_double_coin = True
                    break
                    
                print(f"      ... still rolling (Attempt {attempt + 1}/{max_attempts})")
                time.sleep(2.0)
                
            if not found_double_coin:
                print("    ❌ Timed out waiting for Double Coin! Proceeding anyway to avoid getting stuck.")

        # 7. Start the Game
        print("    → Looking for Play! button")
        time.sleep(1.0) # Small buffer to allow UI to settle
        
        self.emulator.capture() 
        if self.button_detector.click_button('play_button', threshold=0.35):
            print("    ✓ Clicked Play!")
            
            # --- START MACRO INSTEAD OF WAITING ---
            print("    🔄 Spamming Pause button during loading screen...")
            spam_cmd = "i=0; while [ $i -lt 50 ]; do input tap 1778 46; sleep 0.1; i=$((i+1)); done"
            subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", spam_cmd])
            
            print("    ⏸️ Game paused! Clicking Continue...")
            subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "input tap 934 432"])
            
            print("    ⏳ 2-second countdown...")
            time.sleep(2.0)
            if self.use_fast:
                start_time = time.time()
                print("    → Waiting 1 seconds...")
                while time.time() - start_time < 1:
                    if self.check_stop_key():
                        return False
                    time.sleep(0.1)
                               
                print("    → Tapping middle screen")
                center_x, center_y = self.get_screen_center()
                self.emulator.tap(center_x, center_y) 

            if self.compile_to_shell():
                self.start_macro()
                
            return True
            
        print("    ❌ Failed to find Play button.")
        return False
    
    def action_reward_box(self):
        print("  → Looking for Open all button")
        self.emulator.capture()
        button_pos = self.button_detector.find_button('screen.png', 'open_all_button', threshold=0.35)
        if button_pos:
            x, y = button_pos['position']
            print(f"    ✓ Found Open all at ({x}, {y})")
            self.emulator.tap(x, y)
            print("    ✓ Clicked Open all (1/2)")
            time.sleep(2)
            self.emulator.tap(x, y)
            print("    ✓ Clicked Open all (2/2)")
            time.sleep(1)
            return True
        return False
    
    def action_unknown(self):
        
        print("  → Looking for X button → Looking for Confirm button ")
        self.emulator.capture()
        if self.button_detector.click_button('x_button', threshold=0.75):
            print("    ✓ Clicked confirm")
            time.sleep(1)
            return True
        else:
            if self.button_detector.click_button('confirm_button', threshold=0.75):
                print("    ✓ Clicked confirm")
                time.sleep(1)
                return True

        time.sleep(1)
        return False
    
    def run_loop(self, max_cycles=None):
        print("\n" + "="*60)
        print("🤖 COOKIE RUN BOT - STATE CHANGE TRIGGER")
        print("="*60)
        print("Press F10 to stop\n")
        
        cycle_count = 0
        error_count = 0
        max_errors = 3
        
        try:
            print("🎮 Starting state action bot loop...")
        
            # --- NEW: The Logic Gate ---
            if not self.skip_hearts:
                print("💖 Executing initial heart sending routine...")
                # Replace 'self.process_send_hearts()' with whatever your actual method is named!
                self.process_send_hearts() 
            else:
                self.last_heart_process_time = time.time()
                print("⏭️ Skipping initial heart sending (GUI Override).")
            
            while True:
                if self.check_stop_key():
                    break
                
                cycle_count += 1
                if max_cycles and cycle_count > max_cycles:
                    print(f"\n✅ Reached max cycles ({max_cycles})")
                    break
                
                try:
                    self.emulator.capture()
                    screen = cv2.cvtColor(cv2.imread('screen.png'), cv2.COLOR_BGR2RGB)
                    current_state = self.state_detector.detect_state(screen)

                    if hasattr(self, 'gui_state_callback'):
                        self.gui_state_callback(current_state.value.upper())
                    if hasattr(self, 'gui_stats_callback'):
                        self.gui_stats_callback(self.game_cycle, self.coin_count, self.box_count)
                    #print(f"[Cycle {cycle_count}] 📊 State: {current_state.value.upper()}", end="")
                    #self.print_all_state_confidence(screen)
                    
                    if current_state != self.previous_state:
                        print(f"  ← STATE CHANGED!")
                        print(f"  Transition: {self.previous_state.value if self.previous_state else 'INIT'} → {current_state.value}")
                        self.take_action(current_state)
                        self.previous_state = current_state
                    #else:
                        #print(f"  (no change)")
                    
                    error_count = 0
                    
                except Exception as e:
                    print(f"\n❌ Error: {e}")
                    import traceback
                    traceback.print_exc()
                    error_count += 1
                    if error_count >= max_errors:
                        print(f"\n❌ Too many errors ({max_errors}). Stopping.")
                        break
                    time.sleep(2)
                
                print()
                time.sleep(1)
        
        except KeyboardInterrupt:
            print("\n\n⏹️  Bot stopped by user")
        finally:
            print(f"\n{'='*60}")
            print(f"Total cycles: {cycle_count}")
            if self.stop_requested:
                print("Status: Stopped by user (F10 pressed)")
            print(f"{'='*60}\n")

if __name__ == '__main__':
    bot = StateActionBot()
    
    print("\n" + "="*60)
    # Ask the user if they want to skip the startup heart send
    skip_hearts = input("⏭️ Do you want to skip the initial heart sending routine? (y/n): ").strip().lower()
    
    if skip_hearts == 'y' or skip_hearts == 'yes':
        print("    ✓ Skipping initial heart send. Will check again in 1 hour or if hearts are low.")
        bot.last_heart_process_time = time.time()
    else:
        print("    ✓ Initial heart send will run on the first lobby check.")
        
    # Start the main bot loop
    bot.run_loop(max_cycles=None)