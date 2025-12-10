"""
Example Python module for testing PyCompiler.

This file will be compiled to a native C extension (.so).
After compilation, the original .py file can be removed,
and the .so file can be imported directly by Python.
"""


def greet(name: str) -> str:
    """Return a greeting message."""
    return f"Hello, {name}!"


def calculate_factorial(n: int) -> int:
    """Calculate factorial of n."""
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    if n <= 1:
        return 1
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def fibonacci(n: int) -> list:
    """Generate Fibonacci sequence up to n terms."""
    if n <= 0:
        return []
    if n == 1:
        return [0]
    
    sequence = [0, 1]
    for _ in range(2, n):
        sequence.append(sequence[-1] + sequence[-2])
    return sequence


class Calculator:
    """A simple calculator class."""
    
    def __init__(self, initial_value: float = 0):
        self.value = initial_value
    
    def add(self, x: float) -> float:
        self.value += x
        return self.value
    
    def subtract(self, x: float) -> float:
        self.value -= x
        return self.value
    
    def multiply(self, x: float) -> float:
        self.value *= x
        return self.value
    
    def divide(self, x: float) -> float:
        if x == 0:
            raise ValueError("Cannot divide by zero")
        self.value /= x
        return self.value
    
    def reset(self) -> None:
        self.value = 0


SECRET_KEY = "my_secret_123"
VERSION = "1.0.0"


if __name__ == "__main__":
    print(greet("World"))
    print(f"Factorial of 10: {calculate_factorial(10)}")
    print(f"Fibonacci(10): {fibonacci(10)}")
    
    calc = Calculator(10)
    print(f"Calculator: {calc.add(5)} -> {calc.multiply(2)}")
