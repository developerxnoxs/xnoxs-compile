# PyCompiler - Python to Native C Extension Compiler

## Overview
PyCompiler is an advanced tool that compiles Python code to native C extensions (.so on Linux/Mac, .pyd on Windows) using Cython. The compiled code:
- Can be imported and executed by Python just like regular modules
- Cannot be decompiled by tools like uncompyle6 or decompyle3
- Runs faster than interpreted Python code
- Supports multiple optimization levels and obfuscation options

## Project Structure
```
├── pycompiler.py   # Main compiler tool
├── example.py      # Example Python file for testing
├── src/            # Additional test files
│   ├── utils.py
│   └── math_ops.py
├── output/         # Compiled extensions output directory
└── replit.md       # This file
```

## Features
- **Single & Batch Compilation** - Compile one file or many at once
- **Recursive Directory** - Compile entire folders with subdirectories
- **Optimization Levels** - 4 levels from debug to maximum performance
- **Obfuscation** - Strip docstrings, comments, and line info
- **Parallel Compilation** - Use multiple CPU cores
- **Clean Mode** - Remove build artifacts easily
- **Verification** - Test that compiled modules can be imported

## Usage

### Basic Compilation
```bash
python pycompiler.py script.py
```

### With Options
```bash
# Compile with custom output directory
python pycompiler.py script.py -o ./compiled

# Compile with verbose output
python pycompiler.py script.py -v

# Compile and verify the module can be imported
python pycompiler.py script.py --verify

# Keep the generated C source file
python pycompiler.py script.py --keep-c
```

### Batch Compilation
```bash
# Compile multiple files
python pycompiler.py file1.py file2.py file3.py -o ./dist

# Compile all Python files in a directory
python pycompiler.py ./src -o ./dist

# Recursive compilation (include subdirectories)
python pycompiler.py ./src -r -o ./dist

# Exclude specific paths
python pycompiler.py ./src -r --exclude ./src/tests -o ./dist
```

### Optimization Levels
```bash
# Debug mode (no optimization)
python pycompiler.py script.py -O0

# Basic optimization
python pycompiler.py script.py -O1

# Standard optimization (default)
python pycompiler.py script.py -O2

# Maximum optimization
python pycompiler.py script.py -O3
```

### Obfuscation Options
```bash
# No obfuscation (default)
python pycompiler.py script.py --obfuscate none

# Strip docstrings and comments
python pycompiler.py script.py --obfuscate light

# Light + disable line numbers
python pycompiler.py script.py --obfuscate medium

# Maximum obfuscation
python pycompiler.py script.py --obfuscate heavy
```

### Parallel Compilation
```bash
# Use 4 parallel workers
python pycompiler.py ./src -r -o ./dist -j4
```

### Clean Mode
```bash
# Clean build artifacts in current directory
python pycompiler.py --clean

# Clean specific directory
python pycompiler.py --clean ./output

# Clean recursively
python pycompiler.py --clean ./project -r
```

### Full Example
```bash
# Maximum protection: O3 optimization + heavy obfuscation
python pycompiler.py ./src -r -o ./dist -O3 --obfuscate heavy -j4 --verify
```

## Command Line Options
| Option | Description |
|--------|-------------|
| `sources` | Python source file(s) or directory |
| `-o, --output` | Output directory (default: same as source) |
| `-v, --verbose` | Show detailed output |
| `-r, --recursive` | Recursively compile directories |
| `-O, --optimize` | Optimization level (0-3, default: 2) |
| `--obfuscate` | Obfuscation level (none/light/medium/heavy) |
| `-j, --jobs` | Parallel compilation workers |
| `--keep-c` | Keep generated C source file |
| `--verify` | Verify compiled modules can be imported |
| `--exclude` | Exclude paths from compilation |
| `--clean` | Clean build artifacts |

## Optimization Levels Explained
| Level | Description | Use Case |
|-------|-------------|----------|
| O0 | Debug mode | Debugging, development |
| O1 | Basic | Testing |
| O2 | Standard | Normal usage (default) |
| O3 | Maximum | Production, performance critical |

## Obfuscation Levels Explained
| Level | What it removes |
|-------|-----------------|
| none | Nothing |
| light | Docstrings, comments |
| medium | + Line number info |
| heavy | Maximum obfuscation |

## Using Compiled Modules
After compilation, import the module directly:

```python
import sys
sys.path.insert(0, './output')
import example

print(example.greet("World"))
print(example.calculate_factorial(10))
```

## Dependencies
- Python 3.11+
- Cython
- setuptools
- GCC/Clang (C compiler)

## Recent Changes
- Enhanced with batch compilation support (December 2025)
- Added 4 optimization levels
- Added obfuscation options
- Added parallel compilation
- Added recursive directory support
- Added clean mode
