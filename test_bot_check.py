import cv2
import os
import numpy as np

def test_bot_check_sliding(image_path):
    print(f"Loading test image: {image_path}")
    screen = cv2.imread(image_path)
    
    if screen is None:
        print("Error: Could not load image.")
        return

    screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
    
    # 1. Coordinates for the centers
    row1_y = 460
    row2_y = 860
    col1_x = 665
    col2_x = 950
    col3_x = 1250
    
    centers = [
        (col1_x, row1_y), (col2_x, row1_y), (col3_x, row1_y),
        (col1_x, row2_y), (col2_x, row2_y), (col3_x, row2_y)
    ]
    
    # Create the debug output folder
    output_folder = "extracted_cards"
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # 2. Extract Large Search Areas
    search_size = 90
    search_areas = []
    
    print("\n--- Extracting Search Areas ---")
    for i, (x, y) in enumerate(centers):
        crop = screen_gray[y-search_size:y+search_size, x-search_size:x+search_size]
        search_areas.append(crop)
        # Save each search area image for debugging
        cv2.imwrite(os.path.join(output_folder, f"search_area_{i}.jpg"), crop)
        
    # 3. Create a TIGHT template from Card 0
    template_size = 35 
    x0, y0 = centers[0]
    card_0_template = screen_gray[y0-template_size:y0+template_size, x0-template_size:x0+template_size]
    # Save the tight template image
    cv2.imwrite(os.path.join(output_folder, "tighter_template_0.jpg"), card_0_template)

    # 4. Calculate and store scores (only done once!)
    print("\n--- Sliding Window Comparison ---")
    scores = {}
    for i in range(1, 6):
        result = cv2.matchTemplate(search_areas[i], card_0_template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, _ = cv2.minMaxLoc(result)
        scores[i] = max_val
        print(f"Card 0 vs Card {i} Match Confidence: {max_val:.2%}")

    # 5. Two-Pass Evaluation
    thresholds_to_try = [0.70, 0.82]
    target_indices = []
    
    for attempt, threshold in enumerate(thresholds_to_try, 1):
        print(f"\n--- Evaluation Pass {attempt} (Threshold: {threshold}) ---")
        
        # Filter the scores based on the current threshold
        matches_with_0 = [i for i, score in scores.items() if score >= threshold]
        
        for i in range(1, 6):
            status = "MATCHES" if i in matches_with_0 else "DIFFERENT"
            print(f"  -> Card {i} {status} Card 0")
            
        # Check if the result makes sense
        if len(matches_with_0) == 1:
            target_indices = [0, matches_with_0[0]]
            print(f"✓ Success! Card 0 is an odd-one-out.")
            break  # Exit the threshold loop
            
        elif len(matches_with_0) == 3:
            all_indices = set(range(1, 6))
            target_indices = list(all_indices - set(matches_with_0))
            print(f"✓ Success! Card 0 is part of the majority.")
            break  # Exit the threshold loop
            
        else:
            print(f"✗ Failed: Unexpected match count ({len(matches_with_0)}).")
            if attempt < len(thresholds_to_try):
                print("  Raising threshold and trying again...")

    # 6. Final Target Output
    if not target_indices:
        print("\n❌ Error: Could not determine targets after all passes.")
        return False
        
    print(f"\n🎯 TARGET CARDS TO CLICK: Indices {target_indices}")
    return True

if __name__ == "__main__":
    test_bot_check_sliding("1.png")