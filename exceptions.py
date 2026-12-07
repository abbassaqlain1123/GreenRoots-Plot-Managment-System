"""
exceptions.py
Custom error classes for the GreenRoots Allotment System.

All our errors inherit from GreenRootsError, so the menu can catch
every "expected" problem with one except block.
"""


class GreenRootsError(Exception):
    """Base class for all errors in this application."""


class ValidationError(GreenRootsError):
    """Raised when the user enters data that is not valid."""


class NotFoundError(GreenRootsError):
    """Raised when an ID does not exist in the system."""


class OperationNotAllowedError(GreenRootsError):
    """Raised when an action would break a business rule."""


class PaymentFailedError(GreenRootsError):
    """Raised when the (simulated) payment processor declines a payment."""
