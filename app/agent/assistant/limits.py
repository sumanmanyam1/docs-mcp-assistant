"""Hard caps for one assistant request (R6.2)."""

MAX_MODEL_CALLS = 6
MAX_TOOL_CALLS = 8
MAX_QUESTION_CHARS = 1500
REQUEST_TIMEOUT_S = 90
MAX_TOOL_RESULT_CHARS = 6000  # defensive bound on what is fed back to the model (R6.1)
