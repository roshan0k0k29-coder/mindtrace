import os

from worker.celery_app import app

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
if count <= tonumber(ARGV[2]) then
    return 0
end
return math.max(1, redis.call('TTL', KEYS[1]))
"""


class SharedLLMRateLimitExceeded(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after
        super().__init__(f"Shared LLM rate limit reached; retry in {retry_after} seconds")


def acquire_llm_slot(model, client=None, limit=None):
    if client is None:
        client = app.backend.client
    if limit is None:
        limit = int(os.getenv("LLM_RATE_LIMIT_PER_MINUTE", "30"))
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("LLM_RATE_LIMIT_PER_MINUTE must be a positive integer")

    key = f"mindtrace:llm-rate:{model}"
    retry_after = int(client.eval(RATE_LIMIT_SCRIPT, 1, key, 60, limit))
    if retry_after:
        raise SharedLLMRateLimitExceeded(retry_after)
