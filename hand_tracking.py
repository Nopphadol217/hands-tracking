import cv2
import mediapipe as mp

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5)
mp_draw = mp.solutions.drawing_utils

def count_fingers(hand_landmarks):
    """
    Counts the number of fingers open.
    Logic assumes the hand is facing the camera (palm or back).
    This is a simplified version checking tip vs pip (joint) y-coordinates.
    """
    cnt = 0
    # Finger tips IDs: Thumb: 4, Index: 8, Middle: 12, Ring: 16, Pinky: 20
    # Finger PIP IDs: Thumb: 2, Index: 6, Middle: 10, Ring: 14, Pinky: 18
    
    # Thresholds can be adjusted.
    # Note: MediaPipe origin (0,0) is top-left.
    # So, for fingers (except thumb), tip < pip (y-coordinate) means open.
    
    # Thumb: Check x-coordinate (simplistic, assumes right hand/left hand diffs)
    # This is tricky for generic pose. Let's use a simpler heuristic for thumb:
    # If tip is further from palm center than IP joint? 
    # Or just check x-diff based on handedness.
    # For now, let's just do 4 fingers (Index to Pinky) based on Y, 
    # and Thumb based on X relative to Index Finger MCP (5) or Wrist (0).
    
    # Let's count Index, Middle, Ring, Pinky first
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]
    
    for t, p in zip(tips, pips):
        if hand_landmarks.landmark[t].y < hand_landmarks.landmark[p].y:
            cnt += 1
            
    # Thumb logic (ID 4 vs ID 3 or 2)
    # This depends on hand orientation. 
    # A simple robust check: is the thumb tip to the left or right of the knuckle?
    # We'll skip thumb complex logic for a basic "1 finger" check which usually refers to Index.
    # But if the user wants "1 finger" meaning *any* 1 finger, we should try.
    # Let's assume standard "open palm" facing camera.
    # If thumb tip x is > thumb ip x (for right hand context)?
    
    # Let's try a distance based approach for thumb to be safe? 
    # Or just check if thumb tip is "above" the index finger MCP line? No.
    
    # Simple check for right/left hand provided by MediaPipe MultiHandLandmarks?
    # Actually, let's simpler: 
    # Thumb is open if tip x is Outside the hand bounding box of the other fingers?
    # Let's stick to the 4 fingers for now for robustness, or add a simple thumb check.
    
    # Thumb tip (4) vs IP (3). 
    # If hand is vertical, thumb is horizontal-ish.
    # Let's simplified: Check if thumb tip is far from index MCP (5).
    # If distance(4, 5) > distance(3, 5)?
    
    return cnt

# But wait, user asked for "1 finger" (index usually). 
# Let's implement a standard 5-finger counter including thumb.
# We can determine handedness from results.multi_handedness if needed.
# But for simplicity, let's treat thumb based on X coordinate relative to MCP.

def count_fingers_robust(hand_landmarks, handedness_label):
    cnt = 0
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18] # PIP joints
    
    # 4 fingers (y-axis check) works well for upright hand
    for t, p in zip(tips, pips):
        if hand_landmarks.landmark[t].y < hand_landmarks.landmark[p].y:
            cnt += 1
            
    # Thumb (x-axis check)
    # Right Hand: Thumb is on the Left side of the screen (if mirrored) or Right side (if not mirrored)?
    # MediaPipe assumes mirrored input by default? No, it's just coordinates.
    # But often webcam is mirrored.
    # Let's assume webcam feed.
    
    thumb_tip = hand_landmarks.landmark[4]
    thumb_ip = hand_landmarks.landmark[3]
    
    # Logic: if thumb tip is 'outside' relative to the rest of hand.
    # Left Hand (on screen): Thumb is on Right. x_tip > x_ip
    # Right Hand (on screen): Thumb is on Left. x_tip < x_ip
    
    if handedness_label == 'Left': # Label 'Left' means it looks like a left hand? 
        # MediaPipe handedness is tricky with selfie view.
        # Let's just assume:
        if thumb_tip.x > thumb_ip.x:
            cnt += 1
    else: # Right
        if thumb_tip.x < thumb_ip.x:
            cnt += 1
            
    return cnt

cap = cv2.VideoCapture(0)

print("Starting Hand Tracking. Press 'q' to exit.")

while True:
    success, img = cap.read()
    if not success:
        print("Ignoring empty camera frame.")
        continue

    # Convert to RGB
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)
    
    # Draw logic
    if results.multi_hand_landmarks:
        for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Get handedness
            label = "Right"
            if results.multi_handedness:
                label = results.multi_handedness[idx].classification[0].label
                
            # Count fingers
            fingers = count_fingers_robust(hand_landmarks, label)
            
            # Display Count
            cv2.putText(img, f'Count: {fingers}', (10, 70), cv2.FONT_HERSHEY_PLAIN, 3, (255, 0, 255), 3)
            
            # Print to console if 1 finger (as requested primarily, or just always)
            if fingers == 1:
                print("Detected: 1 Finger")
            else:
                 print(f"Detected: {fingers} Fingers") # Continuous log can be spammy, maybe limit?

    cv2.imshow("Hand Tracking", img)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
