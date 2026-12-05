# state_detector.py
import cv2
import numpy as np
import os
from enum import Enum

class GameState(Enum):
    UNKNOWN = "unknown"
    LOBBY = "lobby"
    IN_GAME = "in_game"
    SCORE_SCREEN = "score"
    REWARD_BOX = "reward"
    BUY_BOOST = "buy_boost"
    BOT_CHECK = "bot_check"

class StateDetector:
    def __init__(self, templates_dir='templates'):
        self.templates = {}
        self.load_templates(templates_dir)
    
    def load_templates(self, templates_dir):
        '''Load all template images for state detection'''
        if not os.path.exists(templates_dir):
            print(f"Creating {templates_dir}...")
            os.makedirs(templates_dir)
            return
        
        for filename in os.listdir(templates_dir):
            if filename.endswith(('.png', '.jpg')):
                path = os.path.join(templates_dir, filename)
                template = cv2.imread(path)
                if template is not None:
                    self.templates[filename] = template
                    print(f"✓ Loaded: {filename}")
    
    def match_template(self, screen, template_name, threshold=0.85):
        '''Find if template exists in screen'''
        if template_name not in self.templates:
            return {'found': False, 'position': None, 'confidence': 0}
        
        template = self.templates[template_name]
        screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        
        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        if max_val >= threshold:
            h, w = template_gray.shape
            center_x = max_loc[0] + w // 2
            center_y = max_loc[1] + h // 2
            confidence = float(max_val)
            return {
                'found': True,
                'position': (center_x, center_y),
                'confidence': confidence,
                'bounds': (max_loc[0], max_loc[1], max_loc[0] + w, max_loc[1] + h)
            }
        
        return {'found': False, 'position': None, 'confidence': 0}
    
    def detect_state(self, screen):
        '''Detect current game state'''
        print("  Detecting state...")
        
        # Check states in order of priority
        
        # 1. Bot check (highest priority - must handle first)
        if self.match_template(screen, 'bot_check.png', threshold=0.80)['found']:
            print("  ⚠️  BOT_CHECK detected")
            return GameState.BOT_CHECK
        
        # 2. In game
        if self.match_template(screen, 'in_game_ui.png', threshold=0.70)['found']:
            print("  IN_GAME")
            return GameState.IN_GAME
        
        # 3. Buy boost screen
        if self.match_template(screen, 'buy_boost_screen.png', threshold=0.80)['found']:
            print("  BUY_BOOST")
            return GameState.BUY_BOOST
        
        # 4. Score screen
        if self.match_template(screen, 'score_screen.png', threshold=0.80)['found']:
            print("  SCORE_SCREEN")
            return GameState.SCORE_SCREEN
        
        # 5. Reward box
        if self.match_template(screen, 'reward_box.png', threshold=0.80)['found']:
            print("  REWARD_BOX")
            return GameState.REWARD_BOX
        
        # 6. Lobby
        if self.match_template(screen, 'lobby_screen.png', threshold=0.80)['found']:
            print("  LOBBY")
            return GameState.LOBBY
        
        print("  UNKNOWN")
        return GameState.UNKNOWN
    
    def print_all_matches(self, screen, threshold=0.75):
        '''Debug: show all template matches'''
        print("\n--- All Template Matches ---")
        for template_name in self.templates.keys():
            result = self.match_template(screen, template_name, threshold=threshold)
            if result['found']:
                print(f"  ✓ {template_name}: {result['confidence']:.2%}")
            else:
                print(f"  ✗ {template_name}: {result['confidence']:.2%}")

if __name__ == '__main__':
    print("State Detector initialized")
