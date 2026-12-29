"""Read pattern sheets as text. Row markers are vocabulary, not punctuation."""
from collections import Counter
from pathlib import Path
from statistics import mean, median, pstdev
from unicodedata import normalize
import re

# Figure 1, COMM034 Coursework 2026, Andrew Crossan.
STOP = frozenset("""
i me my myself we our ours ourselves you your yours yourself yourselves
he him his himself she her hers herself it its itself they them their
theirs themselves what which who whom this that these those am is are
was were be been being have has had having do does did doing a an the
and but if or because as until while of at by for with about against
between into through during before after above below to from up down in
out on off over under again further then once here there when where why
how all any both each few more most other some such no nor not only own
same so than too very s t can will just don should now
""".split())
CUT = re.compile(r"(?<!\d)\.+|\.+(?!\d)|[!?…]+|\n[ \t]*\n+")
WORD = re.compile(r"\d+(?:\.\d+)+|[^\W_]+(?:[-'][^\W_]+)*")
ROW = re.compile(r"(?im)^[ \t]*row[ \t]+([0-9]{1,5})[ \t]*:")


def ranking(counts, limit):
    keys = sorted(counts, key=lambda k: (-counts[k], k))
    return [[k, counts[k]] for k in keys[:limit]]


def sequence(text):
    """Flag jumps in an explicit list, without guessing the omitted prose."""
    numbers = [int(n) for n in ROW.findall(text)]
    jumps = [[a, b] for a, b in zip(numbers, numbers[1:]) if b != a + 1]
    return {"count": len(numbers), "issues": len(jumps), "examples": jumps[:8]}


def scan(payload):
    text = normalize("NFKC", payload.decode("utf-8-sig")).casefold()
    text = text.replace("’", "'").replace("\r\n", "\n").replace("\r", "\n")
    vocab, starts, sizes = Counter(), Counter(), []
    for section in CUT.split(text):
        terms = WORD.findall(section)
        if terms:
            sizes.append(len(terms))
            starts[terms[0]] += 1
            vocab.update(t for t in terms if t not in STOP)
    lengths = {"mean": None, "median": None, "sd": None, "maximum": 0}
    if sizes:
        lengths.update(mean=round(mean(sizes), 3), median=median(sizes),
                       sd=round(pstdev(sizes), 3), maximum=max(sizes))
    lengths["histogram"] = sorted(Counter(sizes).items())
    return {"words": ranking(vocab, 50), "starts": ranking(starts, 30),
            "lengths": lengths, "rows": sequence(text),
            "tokens": sum(sizes), "sentences": len(sizes)}


def frequent_words(filename):
    return scan(Path(filename).read_bytes())["words"]


def sentence_starts(filename):
    return scan(Path(filename).read_bytes())["starts"]


def sentence_lengths(filename):
    return scan(Path(filename).read_bytes())["lengths"]
