"""Turns text into speech, with Pocket TTS. Each of its voices speaks both languages."""
import tempfile
from pathlib import Path

import numpy as np
import pocket_tts
import torch
import yaml

import english_text
import french_text
from audio import silence, to_pcm
from turns import Turns

# How loud NeuTTS is, so that the engines sound alike. A quiet voice makes people turn the volume up, and then
# a phone hears its own voice.
LOUDNESS = 0.158  # -16 dB
MOST_GAIN = 2.0
SAMPLE = {"en": "The train leaves at noon, and it will be sunny all day.", "fr": "Le train part à midi, et il fera beau toute la journée."}
LANGUAGES = {"en": "english", "fr": "french"}
IN_WORDS = {"en": english_text.only_words, "fr": french_text.only_words}


class PocketSpeaker:
    def __init__(self, model_path, people, threads):
        torch.set_num_threads(threads)
        self.path = Path(model_path)
        self.voices = sorted(file.stem for file in (self.path / "english" / "embeddings").glob("*.safetensors"))
        self.models = {language: load(self.path / name, name) for language, name in LANGUAGES.items()}
        self.states = {}
        self.gains = {}
        self.turns = Turns()
        for name, language in people:
            if name in self.voices:
                self.state(name, language)  # the first use of a voice is slower

    def speak(self, text, voice, language):
        """16-bit mono samples, as they are made."""
        text = IN_WORDS[language](text)
        if not any(character.isalnum() for character in text):
            yield silence(0.1)  # callers take no audio at all for a failure
            return
        with self.turns.take(len(text)):
            state = self.state(voice, language)
            for chunk in self.models[language].generate_audio_stream(state, text):
                yield to_pcm(chunk.numpy() * self.gains[voice, language])

    def state(self, voice, language):
        if (voice, language) not in self.states:
            file = self.path / LANGUAGES[language] / "embeddings" / f"{voice}.safetensors"
            state = self.models[language].get_state_for_audio_prompt(file)
            said = self.models[language].generate_audio(state, SAMPLE[language]).numpy()
            self.gains[voice, language] = min(MOST_GAIN, LOUDNESS / loudness(said))
            self.states[voice, language] = state
        return self.states[voice, language]


def loudness(samples):
    """The level of its loud parts, so that pauses do not count."""
    parts = samples[: len(samples) // 2400 * 2400].reshape(-1, 2400)
    return max(float(np.percentile(np.sqrt(np.square(parts).mean(axis=1)), 80)), 1e-4)


def load(folder, name):
    """The settings that come with the package, but with the files of this folder instead of a download."""
    settings = yaml.safe_load((Path(pocket_tts.__file__).parent / "config" / f"{name}.yaml").read_text())
    settings["weights_path"] = str(folder / "model.safetensors")
    settings["weights_path_without_voice_cloning"] = None
    settings["flow_lm"]["lookup_table"]["tokenizer_path"] = str(folder / "tokenizer.json")
    with tempfile.NamedTemporaryFile("w", suffix=".yaml") as file:
        yaml.safe_dump(settings, file)
        file.flush()
        # Half the memory and 1.5 times the speed. With torchao installed, it is slower than without.
        return pocket_tts.TTSModel.load_model(config=file.name, quantize=True)
