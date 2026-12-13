CRITERIA = 9


def review_text(verdict: str = "PASS", ng: tuple[int, ...] = ()) -> str:
    sections = "".join(
        f"## C{n:02d} title\n- Status: {'ng' if n in ng else 'ok'}\n- Evidence: none\n\n"
        for n in range(1, CRITERIA + 1)
    )
    return f"## Verdict\n{verdict}\n\n{sections}"
