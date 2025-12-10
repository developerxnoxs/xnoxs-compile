"""Advanced math operations."""
import math

def circle_area(radius):
    """Calculate circle area."""
    return math.pi * radius ** 2

def factorial(n):
    """Calculate factorial."""
    if n <= 1:
        return 1
    return n * factorial(n - 1)

def is_prime(n):
    """Check if number is prime."""
    if n < 2:
        return False
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0:
            return False
    return True

API_KEY = "my_api_key_xyz"
