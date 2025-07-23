import logging
import time
import uuid

logger = logging.getLogger("api.request")

class RequestResponseLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = str(uuid.uuid4())
        request.start_time = time.time()
        request.request_id = request_id
        logger.info(f"Request {request_id} {request.method} {request.path}")
        response = self.get_response(request)
        duration = time.time() - request.start_time
        logger.info(f"Response {request_id} {response.status_code} {duration:.3f}s")
        response['X-Request-ID'] = request_id
        return response 