"""Token counting using tiktoken for LLM compatibility."""
import tiktoken

# Use cl100k_base encoding (GPT-4, Claude compatible)
_encoding = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken cl100k_base encoding.

    Args:
        text: String to tokenize

    Returns:
        Integer token count
    """
    return len(_encoding.encode(text))
