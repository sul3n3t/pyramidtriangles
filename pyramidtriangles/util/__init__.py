import random

from ..color import HSV


def choose_random_hsv():
    return HSV(random.uniform(0.0, 1.0), random.uniform(0.0, 1.0), random.uniform(0.0, 1.0))
