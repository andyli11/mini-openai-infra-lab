from contextvars import ContextVar

# ContextVar stores a value in the current Python execution context. In this FastAPI app, each concurrent request runs in its own asyncio Task, and each Task carries its own context. That means request A and request B can both use this module-level variable without overwriting each other's value. Middleware sets this once at the start of each request and resets it when the request finishes. Logging code can then read the current request ID without passing it through every function call.
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
