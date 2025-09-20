import re
import spacy
import nltk
from nltk.corpus import stopwords

_nlp = None
_stop = None

def load():
    global _nlp, _stop
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    if _stop is None:
        try:
            _stop = set(stopwords.words("english"))
        except LookupError:
            nltk.download("stopwords")
            _stop = set(stopwords.words("english"))
    return _nlp, _stop

def clean_tokens(text: str):
    nlp, stop = load()
    doc = nlp(text or "")
    toks = [t.lemma_.lower().strip() for t in doc if t.is_alpha and t.lemma_.lower() not in stop]
    return toks
