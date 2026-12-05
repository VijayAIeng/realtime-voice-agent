import numpy as np

from mybot.audio.endpointing import Endpointer, Event
from mybot.audio.pcm import FrameSplitter, float_to_pcm16, pcm16_to_float


FRAME = np.zeros(512, dtype=np.float32)


def run(endpointer, probabilities):

    return [event for value in probabilities for event in endpointer.push(FRAME, value)]


def test_short_noise_does_not_start():

    assert run(Endpointer(), [0.9, 0.9, 0.0, 0.9, 0.0]) == []


def test_speculates_before_it_ends():

    events = run(Endpointer(), [0.9] * 10 + [0.0] * 14)

    assert events.index(Event.START) < events.index(Event.SPECULATE) < events.index(Event.END)

    assert events.count(Event.SPECULATE) == 1


def test_speaking_again_cancels_the_guess():

    events = run(Endpointer(), [0.9] * 5 + [0.0] * 6 + [0.9])

    assert Event.RESUME in events

    assert Event.END not in events


def test_frames_are_split_and_pcm_round_trips():

    splitter = FrameSplitter()

    assert len(list(splitter.push(np.zeros(700, dtype=np.float32)))) == 1

    assert len(list(splitter.push(np.zeros(400, dtype=np.float32)))) == 1

    restored = pcm16_to_float(float_to_pcm16(np.array([0.5, -0.5])))

    assert np.allclose(restored, [0.5, -0.5], atol=0.001)
