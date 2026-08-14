from rest_framework.response import Response


def envelope(data=None, message="", success=True, status_code=200):
    return Response(
        {"success": success, "data": data, "message": message},
        status=status_code,
    )


def error_envelope(message, status_code=400, data=None):
    return envelope(data=data, message=message, success=False, status_code=status_code)


class EnvelopeMixin:
    """
    Mixin for DRF views/viewsets: wraps list/retrieve/create/update output
    in the {success, data, message} envelope without having to touch DRF's
    internal pagination/serialization machinery.
    """

    def finalize_response(self, request, response, *args, **kwargs):
        if hasattr(response, "data") and not isinstance(response.data, dict) or (
            isinstance(getattr(response, "data", None), dict) and "success" not in response.data
        ):
            is_error = response.status_code >= 400
            message = "" if not is_error else _default_error_message(response.data)
            response.data = {
                "success": not is_error,
                "data": None if is_error else response.data,
                "message": message,
            }
        return super().finalize_response(request, response, *args, **kwargs)


def _default_error_message(data):
    if isinstance(data, dict) and "detail" in data:
        return str(data["detail"])
    return "Request failed."
