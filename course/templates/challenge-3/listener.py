"""
Challenge 3: The Listener
=========================

Can your receiver find the beginning and the end of a message all by itself?

This is your file from Challenge 2, one level up again. Everything from
word.py stays as it was: COLORS, the sensor settings, SYMBOL_RATE, CODEBOOK,
LENGTH, calibrate, send_symbol, receive_symbol, encode_letter, send_text
and decode_letter (copy yours over). receive_text is not needed any more,
because the receiver no longer learns how long a message is. New are two
functions you write:

- send_message(text) marks the beginning, sends the letters with your
  send_text and marks the end, so that the receiver can tell where the
  message begins and where it ends.
- receive_message() gets no length any more. It is already running before
  the sender starts, waits until a message begins, reads it until it ends
  and returns the text.

run_test at the bottom starts receive_message first. The sender begins a
few seconds later, and nobody tells the receiver when. Then the next message
comes, and run_test calls receive_message again.

Run it with:  python listener.py   (on a Mac: python3)

For a quick test with your own text and both devices on one laptop, add
text="HELLO WORLD" to the last line. To try your logic without any device,
add simulate=True as well. Such runs never count.
"""

import time

from lifi_hardware import receiver, run_test, sender

# Your alphabet from Challenge 2, one colour per line, each with a name
# TODO: copy your own COLORS over from word.py
COLORS = {
    "off":     (0, 0, 0),
    "white":   (255, 255, 255),
}

# The two settings of the receiving sensor, as in Challenge 2
# TODO: copy your own settings over from word.py
GAIN = 16
INTEGRATION_TIME = 154

# How many colours you send per second, as in Challenge 2
# TODO: copy your own SYMBOL_RATE over from word.py
SYMBOL_RATE = 2

# Which colours stand for which character, as in Challenge 2
# TODO: copy your own CODEBOOK and LENGTH over from word.py
CODEBOOK = {
    " ": ["off",   "off",   "off",   "off",   "off"],
    "A": ["off",   "off",   "off",   "off",   "white"],
    "B": ["off",   "off",   "off",   "white", "off"],
    "C": ["off",   "off",   "off",   "white", "white"],
    "D": ["off",   "off",   "white", "off",   "off"],
    "E": ["off",   "off",   "white", "off",   "white"],
    "F": ["off",   "off",   "white", "white", "off"],
    "G": ["off",   "off",   "white", "white", "white"],
    "H": ["off",   "white", "off",   "off",   "off"],
    "I": ["off",   "white", "off",   "off",   "white"],
    "J": ["off",   "white", "off",   "white", "off"],
    "K": ["off",   "white", "off",   "white", "white"],
    "L": ["off",   "white", "white", "off",   "off"],
    "M": ["off",   "white", "white", "off",   "white"],
    "N": ["off",   "white", "white", "white", "off"],
    "O": ["off",   "white", "white", "white", "white"],
    "P": ["white", "off",   "off",   "off",   "off"],
    "Q": ["white", "off",   "off",   "off",   "white"],
    "R": ["white", "off",   "off",   "white", "off"],
    "S": ["white", "off",   "off",   "white", "white"],
    "T": ["white", "off",   "white", "off",   "off"],
    "U": ["white", "off",   "white", "off",   "white"],
    "V": ["white", "off",   "white", "white", "off"],
    "W": ["white", "off",   "white", "white", "white"],
    "X": ["white", "white", "off",   "off",   "off"],
    "Y": ["white", "white", "off",   "off",   "white"],
    "Z": ["white", "white", "off",   "white", "off"],
}
LENGTH = 5

# What the receiver learns during calibration, one entry per colour name
REFERENCES = {}


def calibrate(readings):
    """Your calibrate from Challenge 2."""
    for name in readings:
        # TODO: copy your own version over from word.py
        REFERENCES[name] = readings[name][0]


def send_symbol(name):
    """Shows the colour with this name on the LED of the sending device."""
    r, g, b = COLORS[name]
    sender.led.set_color(r, g, b)


def receive_symbol():
    """Your receive_symbol from Challenge 2."""
    r, g, b, c = receiver.sensor.read()
    # TODO: copy your own version over from word.py
    return "off"


def encode_letter(letter):
    """Your encode_letter from Challenge 2."""
    # TODO: copy your own version over from word.py
    return []


def send_text(text):
    """Your send_text from Challenge 2."""
    # TODO: copy your own version over from word.py
    pass


def decode_letter(colors):
    """Your decode_letter from Challenge 2."""
    # TODO: copy your own version over from word.py
    return "?"


def send_message(text):
    """Sends a whole message, so that the receiver can find it on its own.

    The receiver is already listening, but it does not know when you start,
    and it does not know how long the message is. Before this function
    returns, the receiver must be able to tell where the message began and
    where it ended. As soon as it returns, run_test turns the LED off and
    stops the clock.
    """
    # TODO: send something that tells the receiver "a message begins here"
    send_text(text)
    # TODO: send something that tells the receiver "the message ends here"


def receive_message():
    """Waits for a message, reads it and returns it as one text.

    It is called before the sender starts and gets no length. Return as
    soon as the message has ended: run_test calls this function again right
    away for the next message.
    """
    text = ""
    # TODO: wait until a message begins
    # TODO: read letter after letter, as in receive_text of Challenge 2
    # TODO: stop when the message ends, and return what you read
    return text


run_test(send_message, receive_message, calibrate, symbols=COLORS, codebook=CODEBOOK,
         gain=GAIN, integration_time=INTEGRATION_TIME, listen=True)
