from PIL import Image
import random
import time

class WebcamPuzzle:
    def __init__(self, grid_size=3):
        self.grid_size = grid_size
        self.image = None
        self.pieces = []
        self.current_order = []
        self.moves = 0
        self.start_time = None
        self.elapsed_time = 0
        self.is_solved = False

    def set_image(self, image):
        self.image = image
        self.create_pieces()

    def create_pieces(self):
        self.pieces = []

        img = self.image.copy()
        width, height = img.size

        piece_w = width // self.grid_size
        piece_h = height // self.grid_size

        for row in range(self.grid_size):
            for col in range(self.grid_size):
                left = col * piece_w
                top = row * piece_h
                right = left + piece_w
                bottom = top + piece_h

                piece = img.crop((left, top, right, bottom))
                self.pieces.append(piece)

        self.current_order = list(range(len(self.pieces)))

    def shuffle(self):
        self.current_order = list(range(len(self.pieces)))

        while True:
            random.shuffle(self.current_order)

            if self.current_order != list(range(len(self.pieces))):
                break

        self.moves = 0
        self.start_time = time.time()
        self.is_solved = False

    def swap_pieces(self, idx1, idx2):
        self.current_order[idx1], self.current_order[idx2] = (
            self.current_order[idx2],
            self.current_order[idx1]
        )

        self.moves += 1

        if self.check_win():
            self.is_solved = True
            self.elapsed_time = int(time.time() - self.start_time)
            return True

        return False

    def check_win(self):
        return self.current_order == list(range(len(self.pieces)))

    def reset(self):
        self.current_order = list(range(len(self.pieces)))
        self.moves = 0
        self.elapsed_time = 0
        self.is_solved = False

    def get_elapsed_time(self):
        if self.start_time:
            return int(time.time() - self.start_time)
        return self.elapsed_time

    def calculate_score(self):
        elapsed = self.get_elapsed_time()

        if elapsed <= 0:
            return 0

        score = max(
            1000 - (self.moves * 5) - elapsed,
            0
        )

        return score