# Protocol specification of team ___

> You fill in this file and hand it to another team at the interop test. With it, that team should be able to build a receiver for **your** method without talking to you.
>
> The check is simple: in your mind, cross out everything you know but have not written down. Is what remains enough?

## 1. The symbols

How many symbols do you use, and which ones are they? List them in the order of your `COLORS`: `run_test` shows them in this order during the calibration, so the other team's `COLORS` needs the same colours in the same order.

| Symbol | Name in `COLORS` | Colour values (r, g, b) |
|---|---|---|
| 0 | | |
| 1 | | |

## 2. Calibration

`run_test` shows every colour of `COLORS` once and hands the readings to `calibrate`; that part is the same for everybody. What does your `calibrate` make of the readings, and how does your `receive_symbol` decide which colour it sees? Which `GAIN` and `INTEGRATION_TIME` work for you?

## 3. Time

How many symbols per second (`SYMBOL_RATE`)? How long is a symbol shown, and are there pauses in between?

How do you make sure that sender and receiver still match up even after many symbols?

## 4. Beginning of a message

Which pattern comes at the beginning, and how long is it?

What happens if this pattern happens to appear in the middle of a message as well?

## 5. The message itself

How does a letter become a sequence of symbols? Give the complete mapping, not just an example.

Which characters are allowed? Only capital letters, digits too, spaces too?

Are all characters coded with the same length?

## 6. End of a message

How does the receiver recognise that the message is over?

## 7. When something goes wrong

What does the receiver do if the end never comes, say because somebody put a hand into the beam? After how many symbols or after how much time does it give up, and what does it do with what it has read up to that point?

This question is the one most often overlooked, because in normal operation it never shows. A receiver without an answer to it gets stuck in its reading state at the first interruption and afterwards misses **every** following message, not just the interrupted one.

## 8. A complete example

Write down a short message, for example `HI`, and next to it the complete sequence of symbols that goes across the link, including the start and end patterns.

This example is the most useful part of the whole specification. Whoever does not understand your text usually understands the example.

## 9. What else the other team should know

Everything you noticed yourselves: quirks, limits, things that can go wrong.
