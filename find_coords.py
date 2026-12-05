import cv2

def click_event(event, x, y, flags, param):
    # Check if the left mouse button was clicked
    if event == cv2.EVENT_LBUTTONDOWN:
        print(f"🎯 Clicked at ->  X: {x:4d} | Y: {y:4d}")
        
        # Optional: draw a tiny circle where you clicked so you know it registered
        cv2.circle(img, (x, y), 3, (0, 0, 255), -1)
        cv2.imshow('Coordinate Finder', img)

print("Loading 1.png...")
img = cv2.imread('screen.png')

if img is None:
    print("Error: Could not load 1.png. Make sure it's in the same folder!")
else:
    print("\n--- INSTRUCTIONS ---")
    print("1. Click on the EXACT CENTER of the Top-Left card to get col1_x and row1_y.")
    print("2. Click on the EXACT CENTER of the Top-Middle card to get col2_x.")
    print("3. Click on the EXACT CENTER of the Top-Right card to get col3_x.")
    print("4. Click on the EXACT CENTER of the Bottom-Left card to get row2_y.")
    print("Press any key on your keyboard (or close the window) to exit.\n")

    # 1. Create the window first
    cv2.namedWindow('Coordinate Finder', cv2.WINDOW_NORMAL)
    
    # 2. Force the display window size (Width=960, Height=540)
    # You can change these numbers if you want it even smaller or larger!
    cv2.resizeWindow('Coordinate Finder', 960, 540)

    # 3. Show the image and set the click hook
    cv2.imshow('Coordinate Finder', img)
    cv2.setMouseCallback('Coordinate Finder', click_event)
    
    # Wait until a key is pressed, then close
    cv2.waitKey(0)
    cv2.destroyAllWindows()