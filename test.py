#importing required modules
from pygame import mixer
mixer.init()
plays=mixer.Sound("beep-01a.wav")
while True:
    plays.play()