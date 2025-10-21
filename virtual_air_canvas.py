"""Virtual Air Canvas

Run this script to open your webcam and draw by moving your index fingertip in the air.

Controls:
  - 'c' : clear canvas
  - 's' : save canvas to PNG
  - '1','2','3','4' : change drawing color
  - 'e' : toggle eraser
  - 'q' or 'ESC' : quit

Dependencies:
  pip install -r requirements.txt
"""
import cv2
import mediapipe as mp
import numpy as np
import time
from datetime import datetime
import os


def fingers_up(hand_landmarks):
    """Return simple detection for index and middle finger up (True/False).

    Uses y-coordinate comparison: fingertip y < pip y means finger is up (screen coords).
    """
    # landmark indices: index_tip=8, index_pip=6, middle_tip=12, middle_pip=10
    lm = hand_landmarks
    index_up = lm.landmark[8].y < lm.landmark[6].y
    middle_up = lm.landmark[12].y < lm.landmark[10].y
    return index_up, middle_up


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print('Error: Could not open webcam.')
        return

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    hands = mp_hands.Hands(static_image_mode=False,
                           max_num_hands=1,
                           model_complexity=1,
                           min_detection_confidence=0.6,
                           min_tracking_confidence=0.6)

    # Canvas will match webcam frame size once first frame is read
    canvas = None
    prev_x, prev_y = None, None

    # drawing settings
    draw_color = (0, 0, 255)  # BGR: red
    color_map = {
        ord('1'): (0, 0, 255),   # red
        ord('2'): (0, 255, 0),   # green
        ord('3'): (255, 0, 0),   # blue
        ord('4'): (0, 255, 255), # yellow
    }
    thickness = 6
    eraser = False

    save_dir = os.path.join(os.getcwd(), 'captures')
    os.makedirs(save_dir, exist_ok=True)

    last_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print('Warning: empty frame.')
            break

        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        if canvas is None:
            canvas = np.zeros((h, w, 3), dtype=np.uint8)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(frame_rgb)

        drawing = False

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

            index_up, middle_up = fingers_up(hand)

            # Use index finger up alone for drawing
            if index_up and not middle_up:
                drawing = True
                # get index fingertip coords (landmark 8)
                x = int(hand.landmark[8].x * w)
                y = int(hand.landmark[8].y * h)

                if prev_x is None or prev_y is None:
                    prev_x, prev_y = x, y

                # choose color (eraser paints black on canvas)
                color = (0, 0, 0) if eraser else draw_color

                cv2.line(canvas, (prev_x, prev_y), (x, y), color, thickness)
                prev_x, prev_y = x, y
            else:
                prev_x, prev_y = None, None

        else:
            prev_x, prev_y = None, None

        # overlay the canvas on the frame
        overlay = cv2.addWeighted(frame, 0.5, canvas, 0.5, 0)

        # FPS counter
        now = time.time()
        fps = 1 / (now - last_time) if last_time else 0
        last_time = now
        cv2.putText(overlay, f'FPS: {int(fps)}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)
        cv2.putText(overlay, f'Mode: {"Eraser" if eraser else "Draw"}', (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

        cv2.imshow('Virtual Air Canvas', overlay)

        key = cv2.waitKey(1) & 0xFF
        if key == 27 or key == ord('q'):
            break
        elif key == ord('c'):
            canvas[:] = 0
            print('Canvas cleared')
        elif key == ord('s'):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            fname = os.path.join(save_dir, f'air_canvas_{timestamp}.png')
            # combine frame and canvas for saving
            save_img = cv2.addWeighted(frame, 0.5, canvas, 0.5, 0)
            cv2.imwrite(fname, save_img)
            print('Saved', fname)
        elif key in color_map:
            draw_color = color_map[key]
            eraser = False
            print('Color changed')
        elif key == ord('e'):
            eraser = not eraser
            print('Eraser', 'on' if eraser else 'off')

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
