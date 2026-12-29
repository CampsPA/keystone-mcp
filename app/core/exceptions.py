# Domain exceptions


# Custom error handling for missing data, takes resource name and id as parameters
class ResourceNotFound(Exception): # HTTP 404
    """Raised when a specific resource is missing."""
    def __init__(self, resource, id):
        self.message = f"Resource {resource} with {id} not found"
        super().__init__(self.message)


# Custom error handling for external service call error, takes service and reason as parameters
class ExternalServiceError(Exception): # HTTP 502
    """Raised for external service error handling."""
    def __init__(self, service, reason):
        self.message = f"An error occurred calling service {service} due to {reason}"
        super().__init__(self.message)