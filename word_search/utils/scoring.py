import math

def base_points(word_len: int) -> int:
    return max(10, 10 + (word_len - 3) * 3)

def score_for_word(word_len: int, mult: float) -> int:
    return int(math.floor(base_points(word_len) * mult))
