import contextvars
import uuid

request_id_ctx_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id",
    default="",
)


def get_request_id() -> str:
    value = request_id_ctx_var.get()
    if value:
        return value
    new_value = str(uuid.uuid4())
    request_id_ctx_var.set(new_value)
    return new_value
