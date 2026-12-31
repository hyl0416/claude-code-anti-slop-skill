"""Deterministic Anti-AI-Slop & Cadence Engine (Zero-dependency Python 3.8+ core)."""
from __future__ import annotations
import math
import re
import statistics
from collections import Counter

EN_SLOP_PATTERNS: list[tuple[str, str]] = [
    (r"\bdelve(?:s|d)?\s+into\b", "Replace 'delve into' with a concrete verb (examine, trace, test)."),
    (r"\brich\s+tapestry\b|\btapestry\s+of\b", "Remove 'tapestry' metaphor; name the concrete components."),
    (r"\btestament\s+to\b", "Cut 'testament to'; show the evidence directly."),
    (r"\bfast-paced\s+(?:digital\s+)?(?:world|landscape|era)\b", "Delete generic throat-clearing opening cliché."),
    (r"\bever-evolving\s+landscape\b|\bdigital\s+landscape\b", "Specify the exact market or domain instead of 'landscape'."),
    (r"\bit'?s\s+not\s+just\s+[^.,;!?]{2,40}[,—-]\s*it'?s\b", "Rewrite antithetical AI slogan ('not just X—it's Y') into a plain factual statement."),
    (r"\bunlock(?:ing)?\s+the\s+(?:full\s+)?potential\b", "State the measurable capability gained instead of 'unlock potential'."),
    (r"\bgame-changer\b|\bparadigm\s+shift\b", "Replace hype label with concrete before/after metrics."),
    (r"\bseamlessly\s+integrat", "Drop 'seamlessly'; explain how the integration connects."),
    (r"\bin\s+conclusion\b|\bto\s+sum\s+up\b|\ball\s+in\s+all\b", "Cut summary signpost; end on your strongest concrete point."),
    (r"\bmoreover\b|\bfurthermore\b|\badditionally\b", "Reduce stacked formal transitions; let paragraph logic carry flow."),
    (r"\bcrucial\s+role\b|\bpivotal\s+role\b|\bunderscore(?:s|d)?\s+the\s+importance\b", "Say directly what breaks or changes."),
    (r"\blet'?s\s+dive\s+in\b|\bwithout\s+further\s+ado\b", "Delete filler intro transition."),
    (r"\ba\s+symphony\s+of\b|\bbeacon\s+of\b|\bcatalyst\s+for\b", "Remove purple-prose AI metaphor."),
]

ZH_SLOP_PATTERNS: list[tuple[str, str]] = [
    (r"嘴角勾起一抹", "删掉网文 AI 高频套话，改用具体动作细节。"),
    (r"空气仿佛凝固|时间仿佛静止", "删掉陈旧氛围套话，直接描写人物反应或环境声响。"),
    (r"心中掀起惊涛骇浪|瞳孔骤缩|眼神微眯", "避免情绪模板词，用反常举动体现心理震动。"),
    (r"不仅如此[，,]|总而言之[，,]|综上所述[，,]", "去掉公文式过渡连接词，直接推进事实。"),
    (r"不是[^，。！？]{1,20}而是[^，。！？]{1,25}", "减少高频 AI 对仗句式（'不是X，而是Y'），直接陈述核心结论。"),
    (r"赋能|抓手|闭环|生态位|降维打击", "减少互联网黑话堆砌，换成具体业务动作与结果。"),
]

STOPWORDS_EN = {
    "the", "and", "for", "that", "this", "with", "from", "have", "has", "had", "not", "but",
    "are", "was", "were", "will", "would", "can", "could", "should", "into", "your", "their",
    "they", "them", "what", "when", "where", "which", "who", "how", "why", "about", "than",
    "then", "also", "just", "more", "some", "such", "only", "very", "over", "after", "before",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。！？…])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) >= 3]


def audit_text(text: str, strictness: str = "standard", custom_banned: list[str] | None = None) -> dict:
    raw = (text or "").strip()
    if not raw:
        return {"passed": False, "score": 0, "error": "Empty input text."}

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", raw))
    lang = "zh" if cjk_chars > max(15, len(raw) * 0.15) else "en"

    # 1. Slop Phrase Scan
    hits = []
    patterns = (ZH_SLOP_PATTERNS + EN_SLOP_PATTERNS) if lang == "zh" else (EN_SLOP_PATTERNS + ZH_SLOP_PATTERNS)
    for pat, fix in patterns:
        for m in re.finditer(pat, raw, flags=re.IGNORECASE):
            hits.append({
                "phrase": m.group(0),
                "offset": m.start(),
                "directive": fix,
            })
    for custom in (custom_banned or []):
        c = custom.strip()
        if c:
            for m in re.finditer(re.escape(c), raw, flags=re.IGNORECASE):
                hits.append({"phrase": m.group(0), "offset": m.start(), "directive": f"Remove forbidden brand phrase '{c}'."})

    # 2. Sentence Cadence & Burstiness Analysis
    sents = split_sentences(raw)
    if lang == "zh":
        lengths = [len(s) for s in sents]
    else:
        lengths = [max(1, len(re.findall(r"[A-Za-z0-9']+", s))) for s in sents]

    mean_len = round(statistics.mean(lengths), 2) if lengths else 0.0
    stdev_len = round(statistics.pstdev(lengths), 2) if len(lengths) >= 2 else 0.0
    cv = round(stdev_len / mean_len, 3) if mean_len > 0 else 0.0  # Humans typically >= 0.42; monotone AI ~ 0.15-0.28

    # 3. Proximity Repetition Radar (120-word sliding window)
    rep_clusters = []
    if lang == "en":
        words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", raw)]
        filtered = [w for w in words if w not in STOPWORDS_EN]
        window = filtered[:150]
        for w, cnt in Counter(window).most_common(6):
            if cnt >= 4:
                rep_clusters.append({"token": w, "count_in_window": cnt})
    else:
        grams = re.findall(r"[\u4e00-\u9fff]{2,3}", raw[:600])
        for g, cnt in Counter(grams).most_common(6):
            if cnt >= 5:
                rep_clusters.append({"token": g, "count_in_window": cnt})

    # 4. Em-dash / Exclamation Overuse Check
    em_dashes = raw.count("—") + raw.count("--")
    word_equiv = cjk_chars if lang == "zh" else max(1, len(re.findall(r"\S+", raw)))
    em_dash_per_1000 = round(em_dashes * 1000.0 / max(100, word_equiv), 1)

    # Deterministic 0-100 Score Calculation
    score = 100.0
    score -= min(55.0, len(hits) * 11.0)
    if len(sents) >= 4 and cv < 0.34:
        score -= round((0.34 - cv) * 65.0, 1)
    score -= min(20.0, len(rep_clusters) * 6.0)
    if em_dash_per_1000 > 14.0:
        score -= min(12.0, (em_dash_per_1000 - 14.0) * 0.8)
    score = max(0, min(100, round(score)))

    threshold = 85 if strictness == "strict" else 75
    directives = [h["directive"] for h in hits[:6]]
    if len(sents) >= 4 and cv < 0.34:
        directives.append(
            f"Break monotonous cadence (CV={cv}): mix 4-7 word punchy sentences with longer analytical clauses."
        )
    if rep_clusters:
        top_rep = ", ".join(f"{r['token']} ({r['count_in_window']}x)" for r in rep_clusters[:3])
        directives.append(f"Eliminate near-range lexical repetition: {top_rep}.")
    if em_dash_per_1000 > 14.0:
        directives.append(f"Reduce em-dash density ({em_dash_per_1000}/1k words); use periods or colons instead.")

    return {
        "passed": score >= threshold,
        "score": score,
        "threshold": threshold,
        "language_detected": lang,
        "metrics": {
            "sentence_count": len(sents),
            "mean_sentence_length": mean_len,
            "sentence_length_stdev": stdev_len,
            "burstiness_cv": cv,
            "slop_phrase_hits": len(hits),
            "em_dashes_per_1k": em_dash_per_1000,
        },
        "flagged_phrases": hits,
        "repetition_clusters": rep_clusters,
        "agent_rewrite_directives": directives,
    }
