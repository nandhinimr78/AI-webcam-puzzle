import cv2

try:
    import mediapipe as mp
    MEDIAPIPE_OK = hasattr(mp, "solutions")
except Exception:
    mp = None
    MEDIAPIPE_OK = False


class HandTracker:

    def __init__(self):

        if not MEDIAPIPE_OK:
            self.mp_hands = None
            self.mp_draw = None
            self.hands = None
            return

        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

    def find_hands(self, frame, draw=True):

        if self.hands is None:
            return None, frame

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        results = self.hands.process(rgb)

        hand_landmarks = None

        if results.multi_hand_landmarks:

            for hand in results.multi_hand_landmarks:

                hand_landmarks = hand

                if draw:
                    self.mp_draw.draw_landmarks(
                        frame,
                        hand,
                        self.mp_hands.HAND_CONNECTIONS
                    )

        return hand_landmarks, frame