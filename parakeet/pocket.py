"""Turns text into speech, with Pocket TTS. Each of its voices speaks both languages."""
import tempfile
from pathlib import Path

import pocket_tts
import torch
import yaml

import english_text
import french_text
from speak import silence, to_pcm
from turns import Turns

LANGUAGES = {"en": "english", "fr": "french"}
IN_WORDS = {"en": english_text.only_words, "fr": french_text.only_words}


class PocketSpeaker:
    def __init__(self, model_path, people, threads):
        torch.set_num_threads(threads)
        self.path = Path(model_path)
        self.voices = sorted(file.stem for file in (self.path / "english" / "embeddings").glob("*.safetensors"))
        self.models = {language: load(self.path / name, name) for language, name in LANGUAGES.items()}
        self.states = {}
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
            for chunk in self.models[language].generate_audio_stream(self.state(voice, language), text):
                yield to_pcm(chunk.numpy())

    def state(self, voice, language):
        if (voice, language) not in self.states:
            file = self.path / LANGUAGES[language] / "embeddings" / f"{voice}.safetensors"
            self.states[voice, language] = self.models[language].get_state_for_audio_prompt(file)
        return self.states[voice, language]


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
