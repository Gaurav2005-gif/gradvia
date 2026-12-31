"""Spelling help for the text boxes (offline, uses the pyspellchecker library).

Conservative on purpose: research text is full of technical words and acronyms, so we only suggest a fix when
- the word is not known, is not a name, acronym or compound of known words, and
- a known word is exactly one edit away.
Nothing is changed until the user clicks the button.
"""
import re

try:
    from spellchecker import SpellChecker
except ImportError:  # the app still works without it
    SpellChecker = None

TECH = """
llm llms slm slms nlp rag lora qlora peft rlhf gpt bert cnn cnns rnn rnns lstm gan gans gnn gnns gpu gpus cpu tpu tpus
transformer transformers tokenization tokenizer tokenizers tokenize embeddings embedding finetuning finetune finetuned
pretraining pretrained pretrain multimodal chatbot chatbots backpropagation onnx pytorch tensorflow huggingface
hyperparameter hyperparameters autoencoder autoencoders autoregressive overfitting underfitting dataset datasets
benchmarking benchmarked preprocessing postprocessing misinformation onboard ondevice llama mistral gemma qwen
openai deepseek langchain vllm fp16 int8 int4 mlops devops iot nlg nlu asr tts ocr vqa xai segmentation upsampling
downsampling subword wordpiece sentencepiece perplexity logits softmax relu gelu dropout batchnorm
""".split()
PREFIXES = ("pre", "post", "multi", "self", "semi", "non", "sub", "over", "under", "co", "inter", "intra", "cross",
            "anti", "auto", "bi", "micro", "macro", "meta", "mono", "poly", "re", "un", "de", "hyper", "ultra", "zero",
            "few", "fine", "end", "in")

_sp = None


def _checker():
    global _sp
    if _sp is None and SpellChecker is not None:
        _sp = SpellChecker()
        _sp.distance = 1
        _sp.word_frequency.load_words(TECH)
    return _sp


def available():
    return SpellChecker is not None


def _known_compound(w, sp):
    for i in range(3, len(w) - 2):
        if w[:i] in sp and w[i:] in sp:
            return True
    for p in PREFIXES:
        if w.startswith(p) and len(w) - len(p) >= 4 and w[len(p):] in sp:
            return True
    return False


def find_typos(text, extra_known=()):
    """List of dicts: start, end, word, fix. Empty if everything looks fine or the library is missing."""
    sp = _checker()
    if sp is None or not text:
        return []
    words = list(re.finditer(r"[A-Za-z]+", text))
    caps_text = sum(1 for m in words if m.group(0).isupper() and len(m.group(0)) > 1) > 0.5 * max(1, len(words))
    known_extra = {w.lower() for w in extra_known}
    out = []
    for m in words:
        w = m.group(0)
        lw = w.lower()
        if len(w) < 4 or lw in known_extra or lw in sp:
            continue
        before = text[m.start() - 1] if m.start() > 0 else " "
        after = text[m.end()] if m.end() < len(text) else " "
        if before in "@/._#" or after in "@/_#" or (after == "." and text[m.end():m.end() + 2][1:2].isalpha()):
            continue                                       # email, URL, file name
        if w.isupper():
            if not caps_text:
                continue                                   # acronym such as SLM, NLP
        elif w[0].isupper():
            sentence_start = re.search(r"(^|[.!?]\s+|\n)\s*$", text[:m.start()]) is not None
            if not sentence_start or w[1:] != w[1:].lower():
                continue                                   # a name, or CamelCase such as LoRA
        elif any(c.isupper() for c in w[1:]):
            continue
        fix = sp.correction(lw)
        if not fix or fix == lw or len(fix) < 3:
            continue
        if _known_compound(lw, sp) and sp.word_usage_frequency(fix) < 1e-6:
            continue                                       # looks like a technical compound, fix is a rare word
        fix = fix.upper() if w.isupper() else fix.capitalize() if w[0].isupper() else fix
        out.append({"start": m.start(), "end": m.end(), "word": w, "fix": fix})
    return out


def apply_fixes(text, typos):
    for t in sorted(typos, key=lambda x: x["start"], reverse=True):
        text = text[:t["start"]] + t["fix"] + text[t["end"]:]
    return text
