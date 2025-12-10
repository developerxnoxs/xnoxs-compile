"""Utility functions for demonstration."""

def add(a, b):
    """Add two numbers."""
    return a + b

def multiply(a, b):
    """Multiply two numbers."""
    return a * b

def power(base, exp):
    """Calculate base raised to exp."""
    result = 1
    for _ in range(exp):
        result *= base
    return result

SECRET_TOKEN = "secret_token_12345"
