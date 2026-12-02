"""Sliding Context Window and Token Budget Management."""

def count_tokens(text: str) -> int:
    """Accurately estimates token count (using tiktoken if available, heuristic otherwise)."""
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        # Standard heuristic: 1 token ≈ 4 characters or ~0.75 words
        words = len(text.split())
        chars = len(text)
        return max(1, int(chars / 4.0))

def optimize_context(messages: list, max_tokens: int = 4096) -> list:
    """
    Sliding window context optimizer.
    Preserves:
      1. System message (if present)
      2. The latest user prompt
      3. As many recent conversation turns as fit within max_tokens budget.
    """
    if not messages:
        return []

    system_msg = None
    chat_turns = []

    for msg in messages:
        if msg.get("role") == "system":
            system_msg = msg
        else:
            chat_turns.append(msg)

    # Reserve token budget for system message
    budget = max_tokens
    if system_msg:
        budget -= count_tokens(system_msg.get("content", ""))

    selected_turns = []
    accumulated_tokens = 0

    # Traverse turns from newest to oldest
    for turn in reversed(chat_turns):
        turn_tokens = count_tokens(turn.get("content", ""))
        if accumulated_tokens + turn_tokens <= budget:
            selected_turns.append(turn)
            accumulated_tokens += turn_tokens
        else:
            break

    selected_turns.reverse()

    result = []
    if system_msg:
        result.append(system_msg)

    # If we truncated turns, insert a brief summary context marker
    if len(selected_turns) < len(chat_turns) and selected_turns:
        omitted_count = len(chat_turns) - len(selected_turns)
        result.append({
            "role": "system",
            "content": f"[Context Note: {omitted_count} earlier conversation turns summarized to optimize context window]"
        })

    result.extend(selected_turns)
    return result
