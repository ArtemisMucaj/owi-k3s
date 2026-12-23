"""Tells French from English by their common words. Names, like Hugging Face, say nothing about the language."""
import re

FRENCH = set("""
le la les un une des du de d l et est sont été était c ce cet cette ces ça cela qu que qui quoi dont où
je j tu il elle nous vous ils elles se s n ne pas m t moi toi lui leur leurs mon ma mes ta tes sa ses notre nos votre vos
ai as avons avez ont suis es sommes êtes sera serait fait faire peut peux pouvez veux voulez faut
au aux avec sans dans pour par sur sous chez vers entre depuis pendant mais donc car si comme quand comment pourquoi
très trop peu aussi alors encore déjà toujours jamais ici là voici voilà bien bon bonne tout tous toute toutes
oui non merci bonjour bonsoir salut bientôt accord sûr parfait désolé plaisir
""".split())
ENGLISH = set("""
the an and is are was were be been being it its this that these those there here
i you he she we they my your his her our their him them us what which who where when why how
do does did don doesn didn isn aren won can could should would will ll ve re have has had
of to in at by for from with without into about than then but not if so because while
very just also only more most some any all each let get got go going know think want need see
yes no sure okay thanks thank hello hi please sorry great good right perfect
""".split())


def detect(text, previous):
    """"fr" or "en", or the previous language when the text does not tell."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    french = sum(word in FRENCH for word in words)
    english = sum(word in ENGLISH for word in words)
    if french == english:
        return previous
    return "fr" if french > english else "en"
