"""Small text helpers shared by search, chat and PDF code."""
import re

_TOKEN = re.compile(r"\w+", re.UNICODE)

STOPWORDS = {
    # English
    "a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "is", "are", "was", "be", "i",
    "me", "my", "we", "you", "it", "this", "that", "with", "about", "from", "by", "at", "as",
    "can", "do", "does", "how", "what", "which", "where", "who", "why", "some", "any",
    "need", "want", "looking", "find", "recommend", "suggest", "please", "help", "book", "books",
    "good", "best", "there", "get", "give", "tell", "explain", "difference", "between",
    # Arabic
    "في", "من", "على", "إلى", "عن", "هل", "ما", "ماذا", "كيف", "أين", "هذا", "هذه", "أو", "و",
    "أحتاج", "اريد", "أريد", "كتاب", "كتب", "لي", "مع",
}


def tokenize(text):
    return _TOKEN.findall((text or "").lower())


def stem(word):
    """Very light plural handling so 'networks' matches 'network'."""
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def content_tokens(text):
    """Lower-cased words without stopwords (used for keyword matching)."""
    return [stem(w) for w in tokenize(text) if w not in STOPWORDS and len(w) > 1]


def words_match(query_word, field_words):
    """True if query_word equals (or is a prefix of) any word in field_words."""
    for w in field_words:
        if w == query_word or (len(query_word) >= 4 and w.startswith(query_word)):
            return True
    return False
