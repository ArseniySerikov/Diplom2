from typing import Sequence

from openai import OpenAI

from app.config import get_settings


def build_short_answer(query: str, contexts: Sequence[str]) -> tuple[str | None, bool]:
    """Return short grounded answer based only on retrieved contexts."""
    s = get_settings()
    if not s.openai_api_key:
        return None, False
    if not contexts:
        return None, False

    ctx = "\n\n---\n\n".join(contexts[:3])
    prompt = (
        "Відповідай українською. Використовуй ТІЛЬКИ контекст нижче. "
        "Якщо точної відповіді немає — напиши: 'У завантажених документах немає точної відповіді.' "
        "Максимум 2 короткі речення, без вигадок.\n\n"
        f"Питання: {query}\n\n"
        f"Контекст:\n{ctx}"
    )
    client = OpenAI(api_key=s.openai_api_key)
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        messages=[
            {"role": "system", "content": "Ти точний асистент семантичного пошуку."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=120,
    )
    txt = (r.choices[0].message.content or "").strip()
    if not txt:
        return None, False
    grounded = "немає точної відповіді" not in txt.lower()
    return txt, grounded
