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
import threading
try:
    import tkinter as tk
    from tkinter import ttk
except Exception:
    tk = None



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

    # smoothing parameters (exponential moving average)
    smooth_alpha = 0.6
    sm_x, sm_y = None, None
    # strokes for undo/redo: each stroke is dict {color, thickness, points:list[(x,y)]}
    strokes = []
    redo_stack = []
    current_stroke = None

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

    # shared controls between UI and main loop
    controls = {
        'draw_color': draw_color,
        'thickness': thickness,
        'eraser': eraser,
        'clear': False,
        'save': False,
        'undo': False,
        'redo': False,
    }

    def tk_thread():
        if tk is None:
            print('Tkinter not available; GUI disabled')
            return
        root = tk.Tk()
        root.title('Air Canvas Controls')

        def set_color(col):
            controls['draw_color'] = col
            controls['eraser'] = False

        def toggle_eraser():
            controls['eraser'] = not controls['eraser']

        def do_clear():
            controls['clear'] = True

        def do_save():
            controls['save'] = True

        def do_undo():
            controls['undo'] = True

        def do_redo():
            controls['redo'] = True

        color_frame = ttk.Frame(root)
        color_frame.pack(padx=8, pady=8)
        ttk.Button(color_frame, text='Red', command=lambda: set_color((0,0,255))).pack(side='left')
        ttk.Button(color_frame, text='Green', command=lambda: set_color((0,255,0))).pack(side='left')
        ttk.Button(color_frame, text='Blue', command=lambda: set_color((255,0,0))).pack(side='left')
        ttk.Button(color_frame, text='Yellow', command=lambda: set_color((0,255,255))).pack(side='left')

        controls_frame = ttk.Frame(root)
        controls_frame.pack(padx=8, pady=8)
        ttk.Button(controls_frame, text='Eraser', command=toggle_eraser).pack(side='left')
        ttk.Button(controls_frame, text='Clear', command=do_clear).pack(side='left')
        ttk.Button(controls_frame, text='Save', command=do_save).pack(side='left')
        ttk.Button(controls_frame, text='Undo', command=do_undo).pack(side='left')
        ttk.Button(controls_frame, text='Redo', command=do_redo).pack(side='left')

        size_frame = ttk.Frame(root)
        size_frame.pack(padx=8, pady=8, fill='x')
        ttk.Label(size_frame, text='Brush size').pack(side='left')
        size_var = tk.IntVar(value=controls['thickness'])

        def on_size(v):
            controls['thickness'] = int(v)

        size_slider = ttk.Scale(size_frame, from_=1, to=80, orient='horizontal', variable=size_var, command=on_size)
        size_slider.pack(side='left', fill='x', expand=True)

        root.mainloop()

    # start UI thread
    ui_thread = threading.Thread(target=tk_thread, daemon=True)
    ui_thread.start()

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
            # Pinch detection: distance between thumb_tip(4) and index_tip(8)
            thumb_x = int(hand.landmark[4].x * w)
            thumb_y = int(hand.landmark[4].y * h)
            idx_x = int(hand.landmark[8].x * w)
            idx_y = int(hand.landmark[8].y * h)
            pinch_dist = np.hypot(thumb_x - idx_x, thumb_y - idx_y)

            # Pinch to adjust thickness: when thumb and index are close, use vertical movement to change size
            pinch_active = pinch_dist < 40

            if pinch_active:
                # while pinched, map vertical movement to thickness
                # use the y position of the midpoint between thumb and index
                mid_y = int((thumb_y + idx_y) / 2)
                # invert so moving up makes brush smaller
                thickness = max(1, int((h - mid_y) / (h / 40)))

            if index_up and not middle_up and not pinch_active:
                drawing = True
                # get index fingertip coords (landmark 8)
                x = idx_x
                y = idx_y

                # smoothing (exponential moving average)
                if sm_x is None:
                    sm_x, sm_y = x, y
                else:
                    sm_x = int(smooth_alpha * x + (1 - smooth_alpha) * sm_x)
                    sm_y = int(smooth_alpha * y + (1 - smooth_alpha) * sm_y)

                if prev_x is None or prev_y is None:
                    prev_x, prev_y = sm_x, sm_y
                    # start a new stroke
                    current_stroke = {'color': (0,0,0) if eraser else draw_color, 'thickness': thickness, 'points': [(sm_x, sm_y)]}
                else:
                    current_stroke['points'].append((sm_x, sm_y))

                prev_x, prev_y = sm_x, sm_y
            else:
                # when drawing stops, finalize current stroke
                if current_stroke is not None:
                    strokes.append(current_stroke)
                    redo_stack.clear()
                    current_stroke = None
                prev_x, prev_y = None, None

        else:
            prev_x, prev_y = None, None

        # rebuild canvas from strokes (so undo/redo works)
        canvas[:] = 0
        for s in strokes:
            pts = s['points']
            for i in range(1, len(pts)):
                cv2.line(canvas, pts[i-1], pts[i], s['color'], s['thickness'])
        # draw current stroke on top
        if current_stroke is not None:
            pts = current_stroke['points']
            for i in range(1, len(pts)):
                cv2.line(canvas, pts[i-1], pts[i], current_stroke['color'], current_stroke['thickness'])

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
        elif key == ord('+') or key == ord('='):
            thickness = min(100, thickness + 1)
            print('Thickness', thickness)
        elif key == ord('-') or key == ord('_'):
            thickness = max(1, thickness - 1)
            print('Thickness', thickness)
        elif key == ord('e'):
            eraser = not eraser
            print('Eraser', 'on' if eraser else 'off')
        elif key == ord('u'):
            # undo
            if strokes:
                redo_stack.append(strokes.pop())
                print('Undo')
        elif key == ord('y'):
            # redo
            if redo_stack:
                strokes.append(redo_stack.pop())
                print('Redo')

        # apply UI control flags
        # color and thickness and eraser are polling updates
        draw_color = controls.get('draw_color', draw_color)
        thickness = controls.get('thickness', thickness)
        eraser = controls.get('eraser', eraser)
        if controls.get('clear'):
            canvas[:] = 0
            strokes.clear()
            redo_stack.clear()
            controls['clear'] = False
            print('Canvas cleared (UI)')
        if controls.get('save'):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            fname = os.path.join(save_dir, f'air_canvas_{timestamp}.png')
            save_img = cv2.addWeighted(frame, 0.5, canvas, 0.5, 0)
            cv2.imwrite(fname, save_img)
            controls['save'] = False
            print('Saved (UI)', fname)
        if controls.get('undo'):
            if strokes:
                redo_stack.append(strokes.pop())
                print('Undo (UI)')
            controls['undo'] = False
        if controls.get('redo'):
            if redo_stack:
                strokes.append(redo_stack.pop())
                print('Redo (UI)')
            controls['redo'] = False

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
