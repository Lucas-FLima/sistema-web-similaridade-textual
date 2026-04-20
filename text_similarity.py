from __future__ import annotations

import html
import math
import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterable

import pandas as pd

# Stopwords enxutas em PT-BR para manter o projeto leve.
STOPWORDS_PT = {
    "a", "à", "agora", "ainda", "além", "algo", "algum", "alguma", "algumas", "alguns",
    "ampla", "amplas", "amplo", "amplos", "ano", "anos", "ao", "aos", "apenas", "apoio",
    "após", "aquela", "aquelas", "aquele", "aqueles", "aquilo", "as", "até", "através",
    "cada", "coisa", "coisas", "com", "como", "contra", "contudo", "da", "das", "de",
    "dela", "delas", "dele", "deles", "depois", "dessa", "dessas", "desse", "desses",
    "desta", "destas", "deste", "destes", "do", "dos", "e", "é", "ela", "elas", "ele",
    "eles", "em", "entre", "era", "eram", "essa", "essas", "esse", "esses", "esta",
    "está", "estão", "estar", "estas", "estava", "este", "esteja", "estejam", "estejamos",
    "estes", "eu", "foi", "foram", "há", "isso", "isto", "já", "la", "lá", "lhe", "lhes",
    "mais", "mas", "me", "mesma", "mesmas", "mesmo", "mesmos", "meu", "meus", "minha",
    "minhas", "muito", "muitos", "na", "não", "nas", "nem", "no", "nos", "nós", "nossa",
    "nossas", "nosso", "nossos", "num", "numa", "o", "os", "ou", "para", "pela", "pelas",
    "pelo", "pelos", "por", "porque", "qual", "quando", "que", "quem", "se", "sem", "seu",
    "seus", "só", "sua", "suas", "também", "te", "tem", "tendo", "tenho", "ter", "teu",
    "teus", "toda", "todas", "todo", "todos", "tu", "tua", "tuas", "um", "uma", "umas",
    "uns", "vai", "vão", "você", "vocês", "vos", "às"
}

TOKEN_PATTERN = re.compile(r"\b[\wÀ-ÿ]{2,}\b", flags=re.UNICODE)


@dataclass
class ComparisonResult:
    similarity_jaccard: float
    similarity_overlap: float
    similarity_sequence: float
    common_terms: list[str]
    unique_terms_text1: int
    unique_terms_text2: int
    common_fragments: list[str]
    normalized_text1: str
    normalized_text2: str
    token_count_text1: int
    token_count_text2: int


def read_text_file(uploaded_file) -> str:
    """Lê arquivo do Streamlit com fallback de encoding."""
    raw = uploaded_file.getvalue()
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def normalize_text(text: str, remove_stopwords: bool = False) -> str:
    text = text.lower()
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"[^\wÀ-ÿ\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()

    if not remove_stopwords:
        return text

    tokens = [token for token in TOKEN_PATTERN.findall(text) if token not in STOPWORDS_PT]
    return " ".join(tokens)


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text)


def get_common_terms(tokens1: Iterable[str], tokens2: Iterable[str]) -> list[str]:
    common = sorted(set(tokens1).intersection(tokens2))
    return common


def get_common_fragments(text1: str, text2: str, min_size: int = 20, max_fragments: int = 8) -> list[str]:
    """Extrai fragmentos coincidentes a partir de matching blocks."""
    matcher = SequenceMatcher(None, text1, text2)
    fragments: list[str] = []
    seen = set()

    for block in matcher.get_matching_blocks():
        fragment = text1[block.a : block.a + block.size].strip()
        if block.size < min_size or not fragment:
            continue
        fragment = re.sub(r"\s+", " ", fragment)
        if fragment and fragment not in seen:
            fragments.append(fragment)
            seen.add(fragment)
        if len(fragments) >= max_fragments:
            break
    return fragments


def jaccard_similarity(tokens1: Iterable[str], tokens2: Iterable[str]) -> float:
    set1 = set(tokens1)
    set2 = set(tokens2)
    union = set1.union(set2)
    if not union:
        return 0.0
    return len(set1.intersection(set2)) / len(union) * 100


def overlap_similarity(tokens1: Iterable[str], tokens2: Iterable[str]) -> float:
    set1 = set(tokens1)
    set2 = set(tokens2)
    smaller = min(len(set1), len(set2))
    if smaller == 0:
        return 0.0
    return len(set1.intersection(set2)) / smaller * 100


def sequence_similarity(text1: str, text2: str) -> float:
    if not text1 and not text2:
        return 0.0
    return SequenceMatcher(None, text1, text2).ratio() * 100


def compare_texts(text1: str, text2: str, remove_stopwords: bool = False) -> ComparisonResult:
    normalized_text1 = normalize_text(text1, remove_stopwords=remove_stopwords)
    normalized_text2 = normalize_text(text2, remove_stopwords=remove_stopwords)

    tokens1 = tokenize(normalized_text1)
    tokens2 = tokenize(normalized_text2)

    common_terms = get_common_terms(tokens1, tokens2)
    common_fragments = get_common_fragments(normalized_text1, normalized_text2)

    return ComparisonResult(
        similarity_jaccard=round(jaccard_similarity(tokens1, tokens2), 2),
        similarity_overlap=round(overlap_similarity(tokens1, tokens2), 2),
        similarity_sequence=round(sequence_similarity(normalized_text1, normalized_text2), 2),
        common_terms=common_terms,
        unique_terms_text1=len(set(tokens1)),
        unique_terms_text2=len(set(tokens2)),
        common_fragments=common_fragments,
        normalized_text1=normalized_text1,
        normalized_text2=normalized_text2,
        token_count_text1=len(tokens1),
        token_count_text2=len(tokens2),
    )


def highlight_terms_html(original_text: str, common_terms: list[str], max_terms: int = 200) -> str:
    """Destaca termos em comum no texto original, preservando segurança HTML."""
    escaped = html.escape(original_text)
    terms = sorted({term for term in common_terms if len(term) > 1}, key=len, reverse=True)[:max_terms]
    for term in terms:
        pattern = re.compile(rf"(?i)\b({re.escape(html.escape(term))})\b")
        escaped = pattern.sub(r"<mark>\1</mark>", escaped)
    return escaped.replace("\n", "<br>")


def build_history_row(title1: str, title2: str, result: ComparisonResult) -> dict:
    return {
        "arquivo_ou_texto_1": title1,
        "arquivo_ou_texto_2": title2,
        "similaridade_jaccard": result.similarity_jaccard,
        "similaridade_overlap": result.similarity_overlap,
        "similaridade_sequence": result.similarity_sequence,
        "qtd_tokens_texto_1": result.token_count_text1,
        "qtd_tokens_texto_2": result.token_count_text2,
        "qtd_termos_unicos_texto_1": result.unique_terms_text1,
        "qtd_termos_unicos_texto_2": result.unique_terms_text2,
        "qtd_termos_comuns": len(result.common_terms),
        "trechos_coincidentes": " | ".join(result.common_fragments),
    }


def append_history(csv_path: str | Path, row: dict) -> pd.DataFrame:
    csv_path = Path(csv_path)
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame()

    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    return df


def load_history(csv_path: str | Path) -> pd.DataFrame:
    csv_path = Path(csv_path)
    if not csv_path.exists():
        columns = [
            "arquivo_ou_texto_1",
            "arquivo_ou_texto_2",
            "similaridade_jaccard",
            "similaridade_overlap",
            "similaridade_sequence",
            "qtd_tokens_texto_1",
            "qtd_tokens_texto_2",
            "qtd_termos_unicos_texto_1",
            "qtd_termos_unicos_texto_2",
            "qtd_termos_comuns",
            "trechos_coincidentes",
        ]
        return pd.DataFrame(columns=columns)
    return pd.read_csv(csv_path)
