from math import sqrt
from random import choice, randint

from ..color import RGB, Color

#
# Constants
#
maxColor = 1536
maxDir = 6


#
# Common random functions
#
def oneIn(chance):
    """Random chance. Returns True if Number is 1"""
    return randint(1, chance) == 1


def plusORminus():
    """Return either 1 or -1."""
    return choice((-1, 1))


def upORdown(value, amount, min, max):
    """Increase or Decrease a counter with a range"""
    value += amount * plusORminus()
    return bounds(value, min, max)


def bounds(value, min, max):
    if value < min:
        return min
    if value > max:
        return max
    return value


def turn_left(dir):
    """Return the left direction"""
    return (maxDir + dir - 1) % maxDir


def turn_right(dir):
    """Return the right direction"""
    return (dir + 1) % maxDir


#
# Distance Functions
#
def distance(coord1, coord2):
    (x1, y1) = coord1
    (x2, y2) = coord2
    return sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


#
# Color Functions
#
def randColor():
    """Pick a random color"""
    return randint(0, maxColor - 1)


def randColorRange(color, window):
    """
    Returns a random color around a given color within a particular range.
    Function is good for selecting blues, for example.
    """
    window = int(window)
    return (maxColor + color + randint(-window, window)) % maxColor


def gradient_wheel(color: int, intense: float = 1.0) -> Color:
    """
    Picks a color in which one rgb channel is off and the other two channels revolve around a color wheel.
    """
    color %= maxColor  # just in case color is out of bounds
    channel = color // 256
    value = color % 256

    if channel == 0:
        r = 255
        g = value
        b = 0
    elif channel == 1:
        r = 255 - value
        g = 255
        b = 0
    elif channel == 2:
        r = 0
        g = 255
        b = value
    elif channel == 3:
        r = 0
        g = 255 - value
        b = 255
    elif channel == 4:
        r = value
        g = 0
        b = 255
    else:
        r = 255
        g = 0
        b = 255 - value
    return RGB(float(r) * float(intense), float(g) * float(intense), float(b) * float(intense))
