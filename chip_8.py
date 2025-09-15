from pathlib import Path
from threading import Thread
from time import sleep
from pygame import mixer
import keyboard


def nibbles(inst: int):
    nibble_1 = (inst & 0xf000) >> 12
    nibble_2 = (inst & 0x0f00) >> 8
    nibble_3 = (inst & 0x00f0) >> 4
    nibble_4 = inst & 0x000f
    return nibble_1, nibble_2, nibble_3, nibble_4


key_map = {
    0: 'x',
    1: '1',
    2: '2',
    3: '3',
    4: 'q',
    5: 'w',
    6: 'e',
    7: 'a',
    8: 's',
    9: 'd',
    0xa: 'z',
    0xb: 'c',
    0xc: '4',
    0xd: 'r',
    0xe: 'f',
    0xf: 'v'
}


class Chip8:
    # 4k of RAM
    # should have a 0x200 shift for compatibility? Not 100% sure
    ram: list[int] = [0] * 0x0fff
    pc: int = 0x200

    # I register, 16-bit
    i_reg: int = 0

    # 16-bit
    stack: list[int] = []

    # all bellow are 8-bit
    delay_timer: int = 0
    sound_timer: int = 0
    # variable registers, v0-vf
    v_regs = [0] * 16

    def __init__(self, graphics):
        self.set_chars()

        self.clean = graphics["clean"]
        self.set_pixel = graphics["set_pixel"]
        self.get_pixel = graphics["get_pixel"]

        mixer.init()
        self.plays=mixer.Sound("beep-01a.wav")

        self.timer = Thread(target=self.ticker)
        self.beep = Thread(target=self.beeper)
        self.timer.start()
        self.beep.start()

    def load(self, rom: Path):
        with open(rom, 'rb') as f:
            address = self.pc
            while (byte := f.read(1)):
                self.ram[address] = int.from_bytes(byte)
                address += 1

    def beeper(self):
        while True:
            if self.sound_timer > 0:
                self.plays.play()
    
    def ticker(self):
        while True:
            if self.delay_timer > 0:
                self.delay_timer -= 1
            if self.sound_timer > 0:
                self.delay_timer -= 1
            sleep(1/60)

    def start(self):
        while True:
            inst = self.fetch()
            self.decode_and_execute(inst)

    def set_chars(self):
        self.ram[0x50:0x9f] = [
            0xF0, 0x90, 0x90, 0x90, 0xF0,  # 0
            0x20, 0x60, 0x20, 0x20, 0x70,  # 1
            0xF0, 0x10, 0xF0, 0x80, 0xF0,  # 2
            0xF0, 0x10, 0xF0, 0x10, 0xF0,  # 3
            0x90, 0x90, 0xF0, 0x10, 0x10,  # 4
            0xF0, 0x80, 0xF0, 0x10, 0xF0,  # 5
            0xF0, 0x80, 0xF0, 0x90, 0xF0,  # 6
            0xF0, 0x10, 0x20, 0x40, 0x40,  # 7
            0xF0, 0x90, 0xF0, 0x90, 0xF0,  # 8
            0xF0, 0x90, 0xF0, 0x10, 0xF0,  # 9
            0xF0, 0x90, 0xF0, 0x90, 0x90,  # a
            0xE0, 0x90, 0xE0, 0x90, 0xE0,  # b
            0xF0, 0x80, 0x80, 0x80, 0xF0,  # c
            0xE0, 0x90, 0x90, 0x90, 0xE0,  # d
            0xF0, 0x80, 0xF0, 0x80, 0xF0,  # e
            0xF0, 0x80, 0xF0, 0x80, 0x80   # f
        ]

    def fetch(self):
        """Fetches two bytes, joins them and returns it"""
        byte_1 = self.ram[self.pc]
        byte_2 = self.ram[self.pc + 1]
        self.pc += 2
        return (byte_1 << 8) + byte_2

    def draw_sprite(self, x, y, sprite):
        for shift in range(8):
            sprite_bit = ((sprite << shift) & 0x80) >> 7
            value = self.get_pixel(x + shift, y)
            self.set_pixel(x + shift, y, value ^ sprite_bit)

    def decode_and_execute(self, inst: int):
        print(f"{hex(self.pc)}: {hex(inst)}")
        n1, n2, n3, n4 = nibbles(inst)
        # clean screen (00E0)
        if inst == 0x00E0:
            self.clean()
        # call return
        elif inst == 0x00EE:
            self.pc = self.stack.pop()
        # jump (1NNN)
        elif n1 == 0x1:
            self.pc = inst & 0x0fff
        # call
        elif n1 == 0x2:
            self.stack.append(self.pc)
            self.pc = inst & 0x0fff
        # cond. jump 1 (3XNN)
        elif n1 == 0x3:
            if self.v_regs[n2] == inst & 0x00ff:
                self.pc += 2
        # cond. jump 2 (4XNN)
        elif n1 == 0x4:
            if self.v_regs[n2] != inst & 0x00ff:
                self.pc += 2
        # cond. jump 3 (5XY0)
        elif n1 == 0x5:
            if self.v_regs[n2] == self.v_regs[n3]:
                self.pc += 2
        # set (6XNN)
        elif n1 == 0x6:
            self.v_regs[n2] = inst & 0x00ff
        # add (7XNN)
        elif n1 == 0x7:
            self.v_regs[n2] += inst & 0x00ff
            self.v_regs[n2] &= 0xff
            self.v_regs[n2] %= 0x100
        # set (8XY0)
        elif n1 == 0x8 and n4 == 0:
            self.v_regs[n2] = self.v_regs[n3]
        # OR (8XY1)
        elif n1 == 0x8 and n4 == 1:
            self.v_regs[n2] |= self.v_regs[n3]
        # AND (8XY2)
        elif n1 == 0x8 and n4 == 2:
            self.v_regs[n2] &= self.v_regs[n3]
        # XOR (8XY3)
        elif n1 == 0x8 and n4 == 3:
            self.v_regs[n2] ^= self.v_regs[n3]
        # add (8XY4)
        elif n1 == 0x8 and n4 == 4:
            addition = self.v_regs[n2] + self.v_regs[n3]
            # limit to 8bits
            self.v_regs[n2] &= 0xff
            if addition > 255:
                self.v_regs[0xf] = 1
            else:
                self.v_regs[0xf] = 0
        # subtract 1 (8XY5)
        elif n1 == 0x8 and n4 == 5:
            if self.v_regs[n2] >= self.v_regs[n3]:
                self.v_regs[0xf] = 1
                self.v_regs[n2] -= self.v_regs[n3]
            else:
                # subtraction should yield a negative number here
                self.v_regs[0xf] = 0
                diff = self.v_regs[n2] - self.v_regs[n3]
                self.v_regs[n2] = 256 + diff
        # subtract 2 (8XY7)
        elif n1 == 0x8 and n4 == 7:
            if self.v_regs[n3] >= self.v_regs[n2]:
                self.v_regs[0xf] = 1
                self.v_regs[n2] = self.v_regs[n3] - self.v_regs[n2]
            else:
                # subtraction should yield a negative number here
                self.v_regs[0xf] = 0
                diff = self.v_regs[n3] - self.v_regs[n2]
                self.v_regs[n2] = 256 + diff
        # shift right (8XY6)
        elif n1 == 0x8 and n4 == 6:
            bit = self.v_regs[n2] & 0b1
            self.v_regs[n2] >>= 1
            self.v_regs[n2] &= 0xff
            self.v_regs[0xf] = bit
        # shift left (8XYE)
        elif n1 == 0x8 and n4 == 0xe:
            bit = (self.v_regs[n2] & 0x80) >> 7
            self.v_regs[n2] <<= 1
            self.v_regs[n2] &= 0xff
            self.v_regs[0xf] = bit
        # cond. jump 4 (9XY0)
        elif n1 == 0x9:
            if self.v_regs[n2] != self.v_regs[n3]:
                self.pc += 2
        # set index (ANNN)
        elif n1 == 0xA:
            self.i_reg = inst & 0x0fff
        # jump with offset (BNNN)
        elif n1 == 0xB:
            self.pc = (inst & 0x0fff) + self.v_regs[0]
        # random (CXNN)
        elif n1 == 0xC:
            from random import randint
            self.v_regs[n2] = randint(0, 255) & (inst & 0xff)
        # display (DXYN)
        elif n1 == 0xD:
            x = self.v_regs[n2] % 64
            y = self.v_regs[n3] % 32
            for offset in range(n4):
                sprite = self.ram[self.i_reg + offset]
                self.draw_sprite(x, y + offset, sprite)
        elif n1 == 0xE and n4 == 0xE:
            if keyboard.is_pressed(key_map[self.v_regs[n2]]):
                self.pc += 2
        elif n1 == 0xE and n4 == 0x1:
            if not keyboard.is_pressed(key_map[self.v_regs[n2]]):
                self.pc += 2
        elif n1 == 0xF and n4 == 0x7:
            self.v_regs[n2] = self.delay_timer
        elif n1 == 0xF and inst & 0xff == 0x15:
            self.delay_timer = self.v_regs[n2]
        elif n1 == 0xF and n4 == 0x8:
            self.sound_timer = self.v_regs[n2]
        elif n1 == 0xF and n4 == 0xe:
            self.i_reg += self.v_regs[n2]
            if self.i_reg > 0xfff:
                self.v_regs[0xf] = 1
            self.i_reg &= 0xfff
        elif n1 == 0xF and n4 == 0xa:
            while True:
                pressed = keyboard.read_key()
                if pressed in key_map.values():
                    self.v_regs[n2] == pressed
        elif n1 == 0xF and inst & 0xff == 0x29:
            self.i_reg = 0x50 + 5 * n2
        elif n1 == 0xF and inst & 0xff == 0x33:
            value = self.v_regs[n2]
            for i in range(3):
                div = 10 ** (2 - i)
                self.ram[self.i_reg + i] = value // div
                value %= div
        elif n1 == 0xf and inst & 0xff == 0x55:
            if n2 == 0:
                self.ram[self.i_reg] = self.v_regs[n2]
            else:
                for i in range(16):
                    self.ram[self.i_reg + i] = self.v_regs[i]

        elif n1 == 0xf and inst & 0xff == 0x65:
            if n2 == 0:
                self.v_regs[n2] = self.ram[self.i_reg]
            else:
                for i in range(16):
                    self.v_regs[i] = self.ram[self.i_reg + i]