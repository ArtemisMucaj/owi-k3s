"""The voices of voices.yaml: each has an engine and a speaker per language."""
import yaml

LANGUAGES = ("fr", "en")


class Voices:
    def __init__(self, path, engines):
        """`engines` tells how to start each engine, with its people and their language. Only the ones in use are."""
        with open(path) as file:
            self.pairs = yaml.safe_load(file)
        wanted = {}
        for name, speakers in self.pairs.items():
            if set(speakers) != set(LANGUAGES):
                raise ValueError(f"The voice {name} needs one speaker for each of: {', '.join(LANGUAGES)}.")
            for language, speaker in speakers.items():
                engine, _, person = speaker.partition("/")
                if engine not in engines:
                    raise ValueError(f"The voice {name} has an unknown engine: {speaker}. There are: {', '.join(engines)}.")
                wanted.setdefault(engine, set()).add((person, language))
        self.engines = {engine: engines[engine](sorted(people)) for engine, people in wanted.items()}
        for engine, people in wanted.items():
            if missing := {person for person, _ in people} - set(self.engines[engine].voices):
                raise ValueError(f"{engine} has no speaker {', '.join(sorted(missing))}. "
                                 f"It has: {', '.join(self.engines[engine].voices)}.")

    @property
    def names(self):
        """The voices of the file, then the people in them."""
        people = [speaker.partition("/")[2] for speakers in self.pairs.values() for speaker in speakers.values()]
        return list(dict.fromkeys([*self.pairs, *people]))

    def speak(self, text, voice, language):
        """16-bit mono samples, as they are made. A single speaker works too, and an unknown voice is the first pair."""
        for engine in self.engines.values():
            if voice in engine.voices and voice not in self.pairs:
                return engine.speak(text, voice, language)
        engine, _, person = self.pairs.get(voice, next(iter(self.pairs.values())))[language].partition("/")
        return self.engines[engine].speak(text, person, language)
