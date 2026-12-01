"""Settings shared across core."""

MODEL = "claude-haiku-5-5"
USER_AGENT = "nasa-post-generator/0.1"
HTTP_TIMEOUT_SECONDS = 20.0

# Extracted text shorter than this is treated as a failed extraction.
MIN_ARTICLE_CHARS = 200
# Upper bound on article text sent to the model, to keep each call cheap.
MAX_ARTICLE_CHARS = 30_000

MAX_GENERATION_ATTEMPTS = 3
