# Challenge 3: The Listener

Can your receiver find the beginning and the end of a message all by itself?

Think of a radio that you leave switched on all day. Most of the time there is only noise, and then somebody speaks. You notice at once that something has begun, you follow the words, and you know when the sentence is over. Your receiver has to learn exactly that. In Challenge 2 it was told when to start and how many characters were coming. Now it is told nothing: it listens, and the light alone has to say "a message begins here" and "it ends here".

## What you implement

Everything stays in one file, `listener.py`. It is your `word.py` one level up, so most of it you copy over:

| Part | What goes in |
|---|---|
| `COLORS`, `GAIN`, `INTEGRATION_TIME`, `SYMBOL_RATE` | your alphabet, the sensor settings and the rate, copied over from `word.py` |
| `CODEBOOK`, `LENGTH` | your codebook, copied over |
| `calibrate`, `send_symbol`, `receive_symbol`, `encode_letter`, `send_text`, `decode_letter` | your functions from Challenge 2, copied over |
| `send_message(text)` | marks the beginning, sends the letters with your `send_text` and marks the end; the call to `send_text` is already there, the two markers are yours to write |
| `receive_message()` | gets no length, waits until a message begins, reads it until it ends and returns the text; yours to write |
| `run_test(...)` | the last line; it runs the test and you do not change it |

On the sending side, your `send_text` stays exactly as it was and simply gets wrapped: something before the first letter, something after the last one. On the receiving side, `receive_text` is gone, because it needs to know how many characters are coming, and that is exactly what the receiver no longer learns. Its loop moves into `receive_message`, which after every letter has to ask whether the message has ended. How you mark the beginning and the end is your decision, and it is the actual work of this challenge.

## What is new

**Nobody says when.** `run_test` calls `receive_message` first. The sender starts a few seconds later, after a pause that only the sender knows: between 3 and 15 seconds before the first message, between 2 and 6 seconds before each of the others. Your receiver has to keep reading the whole time and notice by itself that something is happening. During the pause the LED is off, so the receiver sees whatever "off" looks like on your sensor, plus the light of the room.

**Nobody says how long.** A message is one to five real words in capital letters with spaces between them, such as `BIG CALM SMILE OLD` or just `HELLO`, fresh from the course server for every run. The receiver does not learn how many characters are coming, so it has to recognise the end from the light, too. When it has, `receive_message` returns the text, and `run_test` calls it again right away for the next message.

**Something has to mark the beginning and the end.** Here is the question you will run into: whatever pattern of colours you choose as the start marker, could it also turn up in the middle of a message? And if it could, how would your receiver tell the two apart? There is more than one good answer, and no rule tells you which to take.

## Running the test

```bash
python listener.py
```

On a Mac use `python3` instead of `python` if needed. As in Challenge 2, the same file works with both devices on one laptop and with one device on each of two laptops; at the start, the module asks which device sends. Both laptops need WLAN.

A run has four parts. First the calibration, as before: `run_test` shows every colour of `COLORS` once and calls your `calibrate`. Then three messages. For each one, `receive_message` starts on the receiving device, and the sending device calls `send_message` after its secret pause. When `send_message` returns, the LED goes off.

If the receiver has not returned 15 seconds after the sender finished, the run stops there. That is what happens when your receiver does not recognise the end: it would otherwise wait forever. The run is stored, but it cannot count.

At the end both sides show each message as sent and as received, with every wrong character in red, and the speed of the run. Below that, the test says what the mistakes suggest: a missing beginning means the receiver started reading too late, extra text at the end means it missed the end, a message not received at all means `receive_message` never returned. The run appears in your [team cockpit](https://lifi.hsos.uber.space/cockpit).

## Testing without waiting

Three things in the last line make testing quicker. None of these runs ever counts.

- `messages=1` sends just one message instead of three.
- `text="HELLO WORLD"` sends your own text instead of words from the server, with both devices on one laptop; a list such as `text=["HI", "HELLO WORLD"]` sends several messages one after the other. Your texts may only hold characters that are in your `CODEBOOK`.
- `simulate=True` runs the whole test without any device. A simulated LED shines into a simulated sensor inside your program, with some room light and a little noise. Use it to try out your logic for beginning and end in seconds instead of minutes.

The simulation tells you whether your idea works in principle. It does not tell you how your real devices behave: only measuring does that. Once a message comes through in the simulation, go back to the devices.

## How the speed is measured

The secret pause does not count. The clock starts when the sender begins and stops when `send_message` returns, so your markers for beginning and end are part of the time. **Characters per second** is the number of characters in the three messages divided by that time; the ranking on the [challenge board](https://lifi.hsos.uber.space/challenges) goes by it. Next to it stands **bit per second**: all colours you sent, divided by the same time, times log2 of the number of colours in `COLORS`. A long start marker makes your receiver safer and your run slower; that trade is yours to weigh.

## An approach that works

Start with the rate and the codebook that worked in Challenge 2, and with `simulate=True`. First make the receiver find the beginning of one message, then the end, then three messages in a row. Only then switch to the devices, and only then make it faster.

Keep the question "which colours do I send" apart from the question "how do I find a message in a stream of colours". If `receive_message` collects colours with `receive_symbol` and a separate function decides whether the colours so far contain a start or an end, you can test that function with a list of colour names you write by hand, without any device and without waiting.

## Two teams, one protocol

After this first step comes a second one, the interop test: your receiver reads the messages of another team's sender, and theirs reads yours. For that, each team writes down its method in `protocol-template.md` and hands it to the other. Nicolas announces when the pairs are formed.

The template asks exactly the things you forget when you describe your own protocol: what happens if the start pattern happens to appear inside the message, which characters are allowed at all, how the end is recognised. The most useful part is section 8, the complete example. Whoever does not understand your text usually understands the example.

**Building the receiver for the other team.** Copy your `listener.py` to a new file in the same folder, named after the other team, for example `listener_team_07.py`. In it, take over the other team's `COLORS` (the same colours in the same order), `SYMBOL_RATE`, `CODEBOOK` and `LENGTH` from their specification, and write `receive_message` and whatever it needs for their method. Your own `listener.py` stays as it is: it is the sender the other team reads.

**Running the interop test.** It takes two laptops, one device on each, and both need WLAN. Each side adds the other team's name to its last line, as it appears on the challenge board:

```python
run_test(send_message, receive_message, calibrate, symbols=COLORS, codebook=CODEBOOK,
         gain=GAIN, integration_time=INTEGRATION_TIME, listen=True, partner="team-07")
```

The sending team starts its own `listener.py` and answers `s`; the receiving team starts the file it built from the specification and answers `r`. The course server pairs the two laptops and runs the test as usual: calibration, three messages from the server, the secret pause. Then you swap: the other team sends, your team receives. `text=` and `simulate=True` do not work with `partner=`.

**Testing before the interop run.** Your own sender cannot test the new receiver, because it speaks your protocol and not theirs. So write `send_message` in the new file as well, following the other team's specification, and run that file on its own as usual, without `partner=`: with `simulate=True`, with `text=`, with both devices on one laptop. If your receiver reads your version of their sender, you have understood their specification; if the interop run then still fails, the difference between your `send_message` and theirs shows you where the specification was unclear.

When all three messages of a run arrive without a mistake, the [challenge board](https://lifi.hsos.uber.space/challenges) ticks "read another team" for the receiving team and "was read" for the sending team, by itself. The interop runs show up in both teams' cockpits; they do not count for the ranking of Challenge 3. If a message comes out wrong, the mistake can sit in the specification as well as in the code: compare section 8 with what the receiver read, and talk to the other team.

## What to keep

Optional and only for your team, with one exception: the protocol specification, because another team builds a receiver from it.

- Your completed `protocol-template.md`
- Measurement log: how long are your markers, and at which rates does it still work?
- Log of mistakes

## At the acceptance test

As before, you run the test at your own place, and Nicolas shows your run live on the projector. While your receiver is listening, he can make the sender start at once, so nobody waits through a long pause. **To pass, all three messages of one run have to arrive without a single mistake**, with beginning and end found by your receiver alone, at any speed; Nicolas then confirms the acceptance. The fastest teams by characters per second show their run in front of everyone at the competition.
