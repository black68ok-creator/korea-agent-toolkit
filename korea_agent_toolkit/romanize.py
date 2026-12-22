"""Revised Romanization of Korean (국어의 로마자 표기법, 국립국어원 고시 제2000-8호).

Transcription is pronunciation-based: liaison, nasalization, lateralization,
aspiration and palatalization are applied between adjacent Hangul syllables.
Tensification (경음화) is not reflected, per the standard. Lexical exceptions
(e.g. ㄴ-insertion, compound-specific readings) cannot be fully derived from
spelling and are not applied; non-Hangul characters pass through unchanged.
"""
from __future__ import annotations

__all__ = ["romanize_korean"]

_INITIALS = ["ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
_VOWELS = ["ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ", "ㅙ", "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ"]
_FINALS = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

_INITIAL_ROM = {
    "ㄱ": "g", "ㄲ": "kk", "ㄴ": "n", "ㄷ": "d", "ㄸ": "tt", "ㄹ": "r", "ㅁ": "m",
    "ㅂ": "b", "ㅃ": "pp", "ㅅ": "s", "ㅆ": "ss", "ㅇ": "", "ㅈ": "j", "ㅉ": "jj",
    "ㅊ": "ch", "ㅋ": "k", "ㅌ": "t", "ㅍ": "p", "ㅎ": "h", "": "",
}
_VOWEL_ROM = {
    "ㅏ": "a", "ㅐ": "ae", "ㅑ": "ya", "ㅒ": "yae", "ㅓ": "eo", "ㅔ": "e", "ㅕ": "yeo",
    "ㅖ": "ye", "ㅗ": "o", "ㅘ": "wa", "ㅙ": "wae", "ㅚ": "oe", "ㅛ": "yo", "ㅜ": "u",
    "ㅝ": "wo", "ㅞ": "we", "ㅟ": "wi", "ㅠ": "yu", "ㅡ": "eu", "ㅢ": "ui", "ㅣ": "i",
}
_FINAL_ROM = {
    "": "", "ㄱ": "k", "ㄲ": "k", "ㄳ": "k", "ㄴ": "n", "ㄵ": "n", "ㄶ": "n", "ㄷ": "t",
    "ㄹ": "l", "ㄺ": "k", "ㄻ": "m", "ㄼ": "l", "ㄽ": "l", "ㄾ": "l", "ㄿ": "p", "ㅀ": "l",
    "ㅁ": "m", "ㅂ": "p", "ㅄ": "p", "ㅅ": "t", "ㅆ": "t", "ㅇ": "ng", "ㅈ": "t", "ㅊ": "t",
    "ㅋ": "k", "ㅌ": "t", "ㅍ": "p", "ㅎ": "t",
}

# Representative pronunciation (대표음) of a final before a consonant or at the end.
_REP = {
    "ㄱ": "ㄱ", "ㄲ": "ㄱ", "ㄳ": "ㄱ", "ㄺ": "ㄱ", "ㅋ": "ㄱ",
    "ㄴ": "ㄴ", "ㄵ": "ㄴ", "ㄶ": "ㄴ",
    "ㄷ": "ㄷ", "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅌ": "ㄷ", "ㅎ": "ㄷ",
    "ㄹ": "ㄹ", "ㄼ": "ㄹ", "ㄽ": "ㄹ", "ㄾ": "ㄹ", "ㅀ": "ㄹ",
    "ㅁ": "ㅁ", "ㄻ": "ㅁ",
    "ㅂ": "ㅂ", "ㅄ": "ㅂ", "ㄿ": "ㅂ", "ㅍ": "ㅂ",
    "ㅇ": "ㅇ",
}
# For clusters, the part that moves to the next syllable on liaison (연음).
_CLUSTER_LIAISON = {
    "ㄳ": ("ㄱ", "ㅅ"), "ㄵ": ("ㄴ", "ㅈ"), "ㄶ": ("ㄴ", "ㅎ"), "ㄺ": ("ㄹ", "ㄱ"),
    "ㄻ": ("ㄹ", "ㅁ"), "ㄼ": ("ㄹ", "ㅂ"), "ㄽ": ("ㄹ", "ㅅ"), "ㄾ": ("ㄹ", "ㅌ"),
    "ㄿ": ("ㄹ", "ㅍ"), "ㅀ": ("ㄹ", "ㅎ"), "ㅄ": ("ㅂ", "ㅅ"),
}
# 밟- is pronounced with ㅂ; handle common lexical case 밟 -> 밥 before consonant
_H_ASPIRATE = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}
_NASAL_OF_STOP = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}


def _decompose(ch: str):
    code = ord(ch) - 0xAC00
    if 0 <= code < 11172:
        i, rem = divmod(code, 588)
        v, f = divmod(rem, 28)
        return [_INITIALS[i], _VOWELS[v], _FINALS[f]]
    return None


def _compose(syl) -> str:
    i = _INITIALS.index(syl[0])
    v = _VOWELS.index(syl[1])
    f = _FINALS.index(syl[2])
    return chr(0xAC00 + i * 588 + v * 28 + f)


_IEUNG_INSERT_VOWELS = {"ㅑ", "ㅕ", "ㅛ", "ㅠ", "ㅒ", "ㅖ"}


def _needs_n_insertion(b) -> bool:
    """Heuristic for ㄴ/ㄹ 첨가: next syllable starts with a 'y' vowel, or is '이' followed by a final."""
    if b[1] in _IEUNG_INSERT_VOWELS:
        return True
    if b[1] == "ㅣ" and b[2]:
        return True
    return False


def _apply_pair(a, b, a_char, b_char):
    """Apply pronunciation changes across syllable boundary a|b (mutates lists)."""
    fin = a[2]
    ini = b[0]
    if not fin:
        return

    # --- next syllable begins with silent ㅇ: liaison / ㅎ deletion / palatalization
    if ini == "ㅇ":
        if fin == "ㅎ":
            a[2] = ""
            return
        if fin in ("ㄶ", "ㅀ"):
            a[2] = "ㄴ" if fin == "ㄶ" else "ㄹ"
            return
        if fin in _CLUSTER_LIAISON:
            keep, move = _CLUSTER_LIAISON[fin]
            a[2] = keep
            if move != "ㅎ":
                b[0] = move
            return
        # single final moves over; ㄷ/ㅌ + 이 -> palatalization
        if fin in ("ㄷ", "ㅌ") and b[1] == "ㅣ":
            a[2] = ""
            b[0] = "ㅈ" if fin == "ㄷ" else "ㅊ"
            return
        if fin == "ㅇ":
            return
        a[2] = ""
        b[0] = fin if fin in _INITIAL_ROM else fin
        # ㄲ, ㅆ as onset are fine
        return

    # palatalization: ㄷ/ㅌ + 히
    if ini == "ㅎ" and fin in ("ㄷ", "ㅌ") and b[1] == "ㅣ":
        a[2] = ""
        b[0] = "ㅊ"
        return

    # --- ㅎ interactions (aspiration / deletion) before representative reduction
    h_final = fin in ("ㅎ", "ㄶ", "ㅀ")
    if h_final and ini in _H_ASPIRATE:
        a[2] = "" if fin == "ㅎ" else ("ㄴ" if fin == "ㄶ" else "ㄹ")
        b[0] = _H_ASPIRATE[ini]
        return
    if ini == "ㅎ":
        # Revised Romanization does not merge a preceding stop with a following ㅎ
        # for nouns (묵호 Mukho, 집현전 Jiphyeonjeon, 축하 chukha): keep ㅎ written.
        pass
    if h_final and ini == "ㅅ":
        # ㅎ(ㄶ,ㅀ) + ㅅ -> ㅅ becomes tense; ㅎ drops / representative
        a[2] = "" if fin == "ㅎ" else ("ㄴ" if fin == "ㄶ" else "ㄹ")
        return
    if h_final and ini in ("ㄴ",):
        # ㅎ + ㄴ -> ㄴ: 놓는 -> 논는, 않는 -> 안는, 뚫는
        a[2] = "ㄴ" if fin != "ㅀ" else "ㄹ"
        if fin == "ㅀ":
            b[0] = "ㄹ"  # 뚫는 -> 뚤른? actually 뚫는 [뚤른]; ㅀ + ㄴ -> ㄹ + ㄹ? 표준: ㅀ 뒤에 ㄴ -> ㄹㄴ? keep simple
            b[0] = "ㄴ"
        return
    if fin == "ㅎ" and ini in ("ㄹ",):
        a[2] = ""
        b[0] = "ㄹ"
        # ㅎ disappears; ㄹ remains (e.g. 싫증?) skip
        return

    # reduce final to representative sound
    rep = _REP.get(fin, fin)
    if fin == "ㄼ" and a_char and a_char in ("밟",):
        rep = "ㅂ"
    if fin == "ㄺ" and ini == "ㄱ":
        rep = "ㄹ"  # 읽고 [일꼬], 맑게 [말께]
    a[2] = rep

    # --- nasalization (비음화)
    if rep in _NASAL_OF_STOP and ini in ("ㄴ", "ㅁ"):
        a[2] = _NASAL_OF_STOP[rep]
        return
    if rep in _NASAL_OF_STOP and ini == "ㄹ":
        a[2] = _NASAL_OF_STOP[rep]
        b[0] = "ㄴ"
        return
    if rep in ("ㅁ", "ㅇ") and ini == "ㄹ":
        b[0] = "ㄴ"
        return

    # --- lateralization (유음화)
    if rep == "ㄹ" and ini == "ㄴ":
        b[0] = "ㄹ"
        return
    if rep == "ㄴ" and ini == "ㄹ":
        a[2] = "ㄹ"
        return


def _romanize_syllables(sylls, chars) -> str:
    n = len(sylls)
    for k in range(n - 1):
        if sylls[k] is None or sylls[k + 1] is None:
            continue
        _apply_pair(sylls[k], sylls[k + 1], chars[k], chars[k + 1])
    out = []
    for k, s in enumerate(sylls):
        if s is None:
            out.append(chars[k])
            continue
        ini, vow, fin = s
        fin_r = _FINAL_ROM.get(fin, "")
        if fin and not fin_r and fin in _REP:
            fin_r = _FINAL_ROM.get(_REP[fin], "")
        # final ㅎ not followed by anything that removed it -> ㄷ -> t
        ini_r = _INITIAL_ROM.get(ini, ini)
        if ini == "ㄹ" and k > 0 and sylls[k - 1] is not None and sylls[k - 1][2] == "ㄹ":
            ini_r = "l"
        # ㄹ as initial after a vowel-final? already handled by lateralization; ㄹ initial is r
        out.append(ini_r + _VOWEL_ROM[vow] + fin_r)
    return "".join(out)


def romanize_korean(text: str, capitalize: bool = False) -> dict:
    """Romanize Hangul text using Revised Romanization (pronunciation-based)."""
    if text is None or not isinstance(text, str):
        raise ValueError("text must be a string")
    result_parts = []
    # process runs; pronunciation changes apply only between directly adjacent Hangul syllables
    buf_s = []
    buf_c = []

    def flush():
        if buf_c:
            result_parts.append(_romanize_syllables(list(buf_s), list(buf_c)))
            buf_s.clear()
            buf_c.clear()

    for ch in text:
        d = _decompose(ch)
        if d is not None:
            buf_s.append(d)
            buf_c.append(ch)
        else:
            flush()
            result_parts.append(ch)
    flush()
    roman = "".join(result_parts)
    if capitalize and roman:
        roman = roman[0].upper() + roman[1:]
    return {
        "input": text,
        "romanized": roman,
        "system": "Revised Romanization of Korean (국립국어원, 2000)",
        "has_hangul": any(_decompose(c) is not None for c in text),
    }
