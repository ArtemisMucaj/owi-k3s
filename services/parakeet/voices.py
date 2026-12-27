"""The voices of voices.yaml: each has an engine and a speaker, for one language or more."""
import yaml

LANGUAGES = ("fr", "en")


class Voices:
    def __init__(self, path, engines):
        """`engines` tells how to start each engine, with its people and their language. Only the ones in use are."""
        with open(path) as file:
            voices = yaml.safe_load(file)
        wanted, people = {}, {}
        for name, speakers in voices.items():
            for language, speaker in speakers.items():
                engine, _, person = speaker.partition("/")
                if language not in LANGUAGES:
                    raise ValueError(f"The voice {name} has an unknown language: {language}. There are: {', '.join(LANGUAGES)}.")
                if engine not in engines:
                    raise ValueError(f"The voice {name} has an unknown engine: {speaker}. There are: {', '.join(engines)}.")
                wanted.setdefault(engine, set()).add((person, language))
                people.setdefault(person, {})[language] = speaker
        self.voices = {**people, **voices}
        self.names = list(dict.fromkeys([*voices, *people]))
        # For a voice without the language: speaking it well matters more than who does.
        self.first = {}
        for speakers in voices.values():
            self.first = {**speakers, **self.first}
        if missing := set(LANGUAGES) - set(self.first):
            raise ValueError(f"No voice speaks: {', '.join(sorted(missing))}.")
        self.engines = {engine: engines[engine](sorted(people)) for engine, people in wanted.items()}
        for engine, people in wanted.items():
            if missing := {person for person, _ in people} - set(self.engines[engine].voices):
                raise ValueError(f"{engine} has no speaker {', '.join(sorted(missing))}. "
                                 f"It has: {', '.join(self.engines[engine].voices)}.")

    def speaker(self, voice, language):
        return self.voices.get(voice, {}).get(language) or self.first[language]

    def speak(self, text, voice, language):
        """16-bit mono samples, as they are made."""
        engine, _, person = self.speaker(voice, language).partition("/")
        return self.engines[engine].stream("speak", text, person, language)
