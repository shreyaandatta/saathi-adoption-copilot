"""Understanding short, common messages without a model.

This parser handles taps on the suggestion chips and everyday phrases for free.
When a message contains words it does not know, it says so (`sure=False`) and the
caller can ask Gemini. Its best guess is still returned, for when Gemini is off.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

INTENTS = ("recommend", "product", "adjust", "confirm", "decline", "balance", "question", "greet", "offtopic", "unclear")


@dataclass
class Understanding:
    intent: str
    product: str | None = None
    amount: float | None = None
    years: float | None = None
    answer: str = ""
    sure: bool = True


def _set(text: str) -> set[str]:
    return {w.strip() for w in text.split("|")}


CONFIRM = _set("yes|yeah|yep|ok|okay|haan|han|haan ji|ji|karo|kardo|kar do|sure|go ahead|do it|proceed|set it up"
               "|set up|theek hai|thik hai|confirm|chalo|shuru karo|book it|हाँ|हां|जी|ठीक है|कर दो|करो|शुरू करो|चलो")
DECLINE = _set("no|nope|nahi|nahin|mat|don't|dont|do not|not now|cancel|cancel it|stop|later|changed my mind"
               "|never mind|rehne do|baad mein|नहीं|मत|रद्द|कैंसल|बाद में|रहने दो")
BALANCE = _set("balance|how much do i have|how much money do i have|kitna paisa hai|kitne paise hain|kitna hai"
               "|बैलेंस|कितना पैसा है|कितने पैसे हैं")
FD = _set("fd|f.d|fixed deposit|deposit|एफडी|फिक्स्ड डिपॉज़िट|फिक्स्ड डिपॉजिट|जमा")
SIP = _set("sip|s.i.p|mutual fund|mutual funds|invest|investment|grow my money|systematic investment plan|एसआईपी|म्यूचुअल फंड|निवेश")
TERM = _set("insurance|term insurance|term plan|term cover|life cover|life insurance|suraksha|bima|बीमा|टर्म इंश्योरेंस|इंश्योरेंस|सुरक्षा")
EXPLORE = _set("idle|sitting|sitting there|sitting idle|what can i do|options|suggest|suggestion|something else|show me"
               "|kya karu|kya karun|money|savings|extra|spare|paisa|paise|paison|bachat|kuch aur|dikhao"
               "|क्या करूँ|क्या करूं|पैसा|पैसे|बचत|कुछ और|दिखाओ")
GREET = _set("hi|hello|hey|namaste|namaskar|नमस्ते|नमस्कार|what can you do|who are you|help|madad|मदद")
STOP = _set(
    "a|an|the|i|i'd|i'm|me|my|to|for|of|in|on|it|is|are|am|some|have|with|and|do|can|you|please|about|tell|what|what's"
    "|there|just|this|that|want|would|like|start|book|make|change|set|up|need|get|take|one|account|bank|open|put|instead"
    "|year|years|yr|yrs|month|months|rs|rupees|rupee|inr|only|now|per|every|each|let's|then|but|amount|sir|much|how|should"
    "|mera|mere|meri|mujhe|ka|ki|ke|ko|hai|hain|mein|main|se|kya|baare|bare|batao|bataiye|chahiye|karna|karni|karein|liye|aur"
    "|saal|sal|mahina|mahine|rupaye|rupay|wala|ek|lo|do|kar|hun|hoon|par|rakam|samay|badal|badlo|kijiye|kariye|bhi|to|cover"
    "|मेरा|मेरे|मेरी|मुझे|का|की|के|को|है|हैं|में|मैं|से|क्या|बारे|बताओ|बताइए|चाहिए|करना|करनी|लिए|और|साल|महीना|महीने|रुपये|रुपए"
    "|हूँ|हूं|पर|एक|यह|तो|भी|बदलो|दो|कवर")

_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_SCALE = {"k": 1e3, "thousand": 1e3, "hazar": 1e3, "hazaar": 1e3, "हज़ार": 1e3, "हजार": 1e3,
          "l": 1e5, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "लाख": 1e5,
          "cr": 1e7, "crore": 1e7, "crores": 1e7, "करोड़": 1e7, "करोड": 1e7}
_YEAR_WORDS = r"(years?|yrs?|saal|sal|साल|वर्ष)"
_MONTH_WORDS = r"(months|mahine|महीने)"
_NUMBER = r"(\d+(?:\.\d+)?)"
_END = r"(?=$|\s)"


def normalise(message: str) -> str:
    text = message.lower().translate(_DIGITS).replace("\u2019", "'")
    text = re.sub(r"(?<=\d),(?=\d)", "", text).replace("₹", " ")
    text = re.sub(r"\.(?=\s|$)", " ", text)
    text = re.sub(r"[,!?।…\"“”();:/&+-]+", " ", text)
    return " ".join(text.split())


def _find(text: str, phrases: set[str]) -> set[str]:
    """Whole-phrase matches, so "han" is not seen in "change". Split on spaces and not
    on \\b, which breaks Hindi words apart at their vowel signs."""
    return {p for p in phrases if f" {p} " in f" {text} "}


def _numbers(text: str) -> tuple[str, float | None, float | None]:
    """Take the amount and the years out of the text."""
    amount = years = None
    if m := re.search(_NUMBER + r"\s*" + _YEAR_WORDS + _END, text):
        years, text = float(m[1]), text.replace(m[0], " ", 1)
    elif m := re.search(_NUMBER + r"\s*" + _MONTH_WORDS + _END, text):
        years, text = float(m[1]) / 12, text.replace(m[0], " ", 1)
    scales = "|".join(sorted(_SCALE, key=len, reverse=True))
    if m := re.search(rf"(?:rs\.?\s*)?{_NUMBER}\s*({scales}){_END}", text):
        amount, text = float(m[1]) * _SCALE[m[2]], text.replace(m[0], " ", 1)
    elif (m := re.search(rf"(?:rs\.?\s*)?{_NUMBER}{_END}", text)) and float(m[1]) >= 100:
        amount, text = float(m[1]), text.replace(m[0], " ", 1)
    return " ".join(text.split()), amount, years


def refuses(message: str) -> bool:
    return bool(_find(normalise(message), DECLINE))


def parse(message: str, *, waiting: bool = False) -> Understanding:
    """`waiting` means an offer or a staged action is open, so yes and no have a meaning."""
    text, amount, years = _numbers(normalise(message))
    groups = {name: _find(text, words) for name, words in (
        ("decline", DECLINE), ("confirm", CONFIRM), ("balance", BALANCE), ("FD", FD), ("SIP", SIP),
        ("TERM", TERM), ("explore", EXPLORE), ("greet", GREET))}
    rest = f" {text} "
    for phrase in sorted(set().union(*groups.values()), key=len, reverse=True):
        rest = rest.replace(f" {phrase} ", "  ")
    sure = all(word in STOP for word in rest.split())
    product = next((code for code in ("FD", "SIP", "TERM") if groups[code]), None)
    changes = amount is not None or years is not None

    def result(intent: str) -> Understanding:
        return Understanding(intent, product, amount, years, sure=sure)

    if waiting and groups["decline"] and not changes:
        return result("decline")
    if product:
        return result("product")
    if waiting and changes:
        return result("adjust")
    if groups["confirm"] and not changes and sure:  # a yes must be plain, never guessed
        return result("confirm")
    if groups["balance"]:
        return result("balance")
    if groups["greet"] and not groups["explore"]:
        return result("greet")
    if groups["explore"]:
        return result("recommend")
    if groups["decline"]:
        return result("decline")
    return Understanding("unclear", None, amount, years, sure=False)
