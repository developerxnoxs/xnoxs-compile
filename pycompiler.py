#!/usr/bin/env python3
"""
PyCompiler - Python to Native C Extension Compiler

Compiles Python code to C extensions (.so/.pyd) using Cython.
The compiled code can be imported by Python but cannot be decompiled
by tools like uncompyle6 or decompyle3.

Features:
- Single file and batch compilation
- Directory recursive compilation
- Multiple optimization levels
- Obfuscation options for extra protection
- Clean mode for removing build artifacts
- Config file support (YAML/TOML)
- Watch mode for auto-compilation
- Incremental compilation
- Progress bar for batch operations
- JSON output for CI/CD
- Logging system
- Dry-run mode
- Pre/post compilation hooks
- Type hints preservation (.pyi stub files)
- Performance reporting
- Enhanced obfuscation
- Wheel package generation
"""

import os
import sys
import re
import ast
import glob
import json
import time
import shutil
import hashlib
import logging
import argparse
import tempfile
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False


OPTIMIZATION_LEVELS = {
    0: {
        "description": "No optimization (debug)",
        "compile_args": ["-O0", "-g", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": True,
            "wraparound": True,
            "cdivision": False,
        }
    },
    1: {
        "description": "Basic optimization",
        "compile_args": ["-O1", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": True,
            "wraparound": True,
        }
    },
    2: {
        "description": "Standard optimization (default)",
        "compile_args": ["-O2", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": False,
            "wraparound": True,
        }
    },
    3: {
        "description": "Maximum optimization",
        "compile_args": ["-O3", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": False,
            "wraparound": True,
            "cdivision": True,
        }
    }
}

OBFUSCATION_PRESETS = {
    "none": {
        "description": "No obfuscation",
        "strip_docstrings": False,
        "strip_comments": False,
        "rename_variables": False,
        "encrypt_strings": False,
    },
    "light": {
        "description": "Remove docstrings and comments",
        "strip_docstrings": True,
        "strip_comments": True,
        "rename_variables": False,
        "encrypt_strings": False,
    },
    "medium": {
        "description": "Light + line info disabled",
        "strip_docstrings": True,
        "strip_comments": True,
        "emit_linenums": False,
        "rename_variables": False,
        "encrypt_strings": False,
    },
    "heavy": {
        "description": "Maximum obfuscation + embedsig disabled",
        "strip_docstrings": True,
        "strip_comments": True,
        "emit_linenums": False,
        "embedsig": False,
        "rename_variables": False,
        "encrypt_strings": False,
    },
}

CONFIG_FILE_NAMES = ["pycompiler.yaml", "pycompiler.yml", "pycompiler.toml", "pycompiler.json"]

logger = logging.getLogger("pycompiler")


class CompilationResult:
    """Result of a single file compilation."""
    def __init__(self, source_path: str, success: bool, message: str, 
                 output_path: str = None, compile_time: float = 0,
                 original_size: int = 0, compiled_size: int = 0):
        self.source_path = source_path
        self.success = success
        self.message = message
        self.output_path = output_path
        self.compile_time = compile_time
        self.original_size = original_size
        self.compiled_size = compiled_size
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source_path,
            "success": self.success,
            "message": self.message,
            "output": self.output_path,
            "compile_time_seconds": round(self.compile_time, 3),
            "original_size_bytes": self.original_size,
            "compiled_size_bytes": self.compiled_size,
        }


class CompilationReport:
    """Report for batch compilation."""
    def __init__(self):
        self.results: List[CompilationResult] = []
        self.start_time = time.time()
        self.end_time = None
        self.config = {}
    
    def add_result(self, result: CompilationResult):
        self.results.append(result)
    
    def finalize(self):
        self.end_time = time.time()
    
    @property
    def success_count(self) -> int:
        return sum(1 for r in self.results if r.success)
    
    @property
    def fail_count(self) -> int:
        return sum(1 for r in self.results if not r.success)
    
    @property
    def total_compile_time(self) -> float:
        return sum(r.compile_time for r in self.results)
    
    @property
    def total_original_size(self) -> int:
        return sum(r.original_size for r in self.results)
    
    @property
    def total_compiled_size(self) -> int:
        return sum(r.compiled_size for r in self.results)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": datetime.now().isoformat(),
            "total_files": len(self.results),
            "success": self.success_count,
            "failed": self.fail_count,
            "total_time_seconds": round(self.end_time - self.start_time, 3) if self.end_time else 0,
            "total_compile_time_seconds": round(self.total_compile_time, 3),
            "total_original_size_bytes": self.total_original_size,
            "total_compiled_size_bytes": self.total_compiled_size,
            "size_ratio": round(self.total_compiled_size / self.total_original_size, 2) if self.total_original_size > 0 else 0,
            "config": self.config,
            "files": [r.to_dict() for r in self.results]
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)
    
    def print_summary(self):
        print(f"\n{'='*60}")
        print("COMPILATION REPORT")
        print(f"{'='*60}")
        print(f"Total files:     {len(self.results)}")
        print(f"Succeeded:       {self.success_count}")
        print(f"Failed:          {self.fail_count}")
        print(f"Total time:      {self.end_time - self.start_time:.2f}s" if self.end_time else "")
        if self.total_original_size > 0:
            ratio = self.total_compiled_size / self.total_original_size
            print(f"Size ratio:      {ratio:.2f}x ({self.total_original_size:,} -> {self.total_compiled_size:,} bytes)")
        print(f"{'='*60}\n")


def setup_logging(level: str = "INFO", log_file: str = None):
    """Setup logging system."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    logger.setLevel(log_level)
    logger.handlers = []
    
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)


def load_config(config_path: str = None) -> Dict[str, Any]:
    """Load configuration from file."""
    if config_path:
        config_files = [config_path]
    else:
        config_files = CONFIG_FILE_NAMES
    
    for config_file in config_files:
        path = Path(config_file)
        if path.exists():
            logger.info(f"Loading config from {path}")
            
            with open(path, 'r') as f:
                content = f.read()
            
            if path.suffix in ['.yaml', '.yml']:
                if not YAML_AVAILABLE:
                    logger.warning("PyYAML not installed, skipping YAML config")
                    continue
                return yaml.safe_load(content)
            
            elif path.suffix == '.json':
                return json.loads(content)
            
            elif path.suffix == '.toml':
                try:
                    import tomllib
                    return tomllib.loads(content)
                except ImportError:
                    try:
                        import toml
                        return toml.loads(content)
                    except ImportError:
                        logger.warning("No TOML parser available, skipping TOML config")
                        continue
    
    return {}


def save_config(config: Dict[str, Any], path: str):
    """Save configuration to file."""
    path = Path(path)
    
    with open(path, 'w') as f:
        if path.suffix in ['.yaml', '.yml']:
            if YAML_AVAILABLE:
                yaml.dump(config, f, default_flow_style=False)
            else:
                raise ImportError("PyYAML required for YAML config")
        elif path.suffix == '.json':
            json.dump(config, f, indent=2)
        else:
            raise ValueError(f"Unsupported config format: {path.suffix}")


def get_file_hash(file_path: str) -> str:
    """Calculate MD5 hash of a file."""
    hasher = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_hash_cache(cache_file: str = ".pycompiler_cache.json") -> Dict[str, str]:
    """Load file hash cache for incremental compilation."""
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_hash_cache(cache: Dict[str, str], cache_file: str = ".pycompiler_cache.json"):
    """Save file hash cache."""
    with open(cache_file, 'w') as f:
        json.dump(cache, f, indent=2)


def needs_recompile(file_path: str, output_dir: str, cache: Dict[str, str]) -> bool:
    """Check if a file needs recompilation."""
    file_path = str(Path(file_path).resolve())
    current_hash = get_file_hash(file_path)
    
    module_name = Path(file_path).stem
    if output_dir:
        output_path = Path(output_dir)
    else:
        output_path = Path(file_path).parent
    
    so_files = list(output_path.glob(f"{module_name}*.so")) + list(output_path.glob(f"{module_name}*.pyd"))
    
    if not so_files:
        return True
    
    if file_path in cache and cache[file_path] == current_hash:
        return False
    
    return True


class VariableRenamer(ast.NodeTransformer):
    """AST transformer to rename local variables."""
    
    def __init__(self):
        self.var_counter = 0
        self.var_map = {}
        self.preserved_names = {
            'self', 'cls', 'args', 'kwargs', 'super',
            '__init__', '__new__', '__del__', '__repr__', '__str__',
            '__eq__', '__ne__', '__lt__', '__le__', '__gt__', '__ge__',
            '__hash__', '__bool__', '__len__', '__iter__', '__next__',
            '__getitem__', '__setitem__', '__delitem__', '__contains__',
            '__call__', '__enter__', '__exit__', '__add__', '__sub__',
            '__mul__', '__truediv__', '__floordiv__', '__mod__', '__pow__',
            'print', 'len', 'range', 'str', 'int', 'float', 'list', 'dict',
            'set', 'tuple', 'bool', 'type', 'isinstance', 'issubclass',
            'hasattr', 'getattr', 'setattr', 'delattr', 'open', 'file',
            'input', 'raw_input', 'map', 'filter', 'reduce', 'zip', 'enumerate',
            'sorted', 'reversed', 'min', 'max', 'sum', 'abs', 'round',
            'True', 'False', 'None',
        }
    
    def _get_new_name(self, old_name: str) -> str:
        if old_name in self.preserved_names or old_name.startswith('_'):
            return old_name
        if old_name.isupper():
            return old_name
        
        if old_name not in self.var_map:
            self.var_map[old_name] = f"_v{self.var_counter}"
            self.var_counter += 1
        
        return self.var_map[old_name]
    
    def visit_FunctionDef(self, node):
        new_args = []
        for arg in node.args.args:
            if arg.arg not in self.preserved_names:
                new_name = self._get_new_name(arg.arg)
                arg.arg = new_name
            new_args.append(arg)
        node.args.args = new_args
        
        self.generic_visit(node)
        return node
    
    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Load)):
            node.id = self._get_new_name(node.id)
        return node


def encrypt_string(s: str, key: int = 42) -> str:
    """Simple XOR encryption for strings."""
    encrypted = ''.join(chr(ord(c) ^ key) for c in s)
    return encrypted


def create_string_decryptor() -> str:
    """Create decryption function to be prepended to source."""
    return '''
def _d(s, k=42):
    return ''.join(chr(ord(c) ^ k) for c in s)
'''


class StringEncryptor(ast.NodeTransformer):
    """AST transformer to encrypt string literals."""
    
    def __init__(self, key: int = 42):
        self.key = key
        self.has_strings = False
        self.in_fstring = False
    
    def visit_JoinedStr(self, node):
        """Skip f-strings - they can't have encrypted components."""
        old_in_fstring = self.in_fstring
        self.in_fstring = True
        self.generic_visit(node)
        self.in_fstring = old_in_fstring
        return node
    
    def visit_Constant(self, node):
        if self.in_fstring:
            return node
        if isinstance(node.value, str) and len(node.value) > 3:
            self.has_strings = True
            encrypted = encrypt_string(node.value, self.key)
            return ast.Call(
                func=ast.Name(id='_d', ctx=ast.Load()),
                args=[ast.Constant(value=encrypted)],
                keywords=[]
            )
        return node


def apply_obfuscation(source_code: str, obfuscation: str) -> str:
    """Apply obfuscation transformations to source code."""
    obf = OBFUSCATION_PRESETS.get(obfuscation, OBFUSCATION_PRESETS["none"])
    
    if obf.get("strip_docstrings") or obf.get("strip_comments"):
        source_code = strip_docstrings_and_comments(source_code)
    
    if obf.get("rename_variables") or obf.get("encrypt_strings"):
        try:
            tree = ast.parse(source_code)
            
            if obf.get("rename_variables"):
                renamer = VariableRenamer()
                tree = renamer.visit(tree)
            
            if obf.get("encrypt_strings"):
                encryptor = StringEncryptor()
                tree = encryptor.visit(tree)
                if encryptor.has_strings:
                    source_code = create_string_decryptor() + ast.unparse(tree)
                else:
                    source_code = ast.unparse(tree)
            else:
                source_code = ast.unparse(tree)
                
        except (SyntaxError, ValueError) as e:
            logger.warning(f"Could not apply obfuscation: {e}")
    
    return source_code


def strip_docstrings_and_comments(source_code: str) -> str:
    """Remove docstrings and comments from Python source code."""
    import tokenize
    import io
    
    result = []
    last_lineno = -1
    last_col = 0
    
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source_code).readline)
        
        for tok in tokens:
            token_type = tok.type
            token_string = tok.string
            start_line, start_col = tok.start
            end_line, end_col = tok.end
            
            if token_type == tokenize.COMMENT:
                continue
            
            if token_type == tokenize.STRING:
                if last_lineno < start_line:
                    if not result or result[-1].endswith('\n') or result[-1].endswith(':'):
                        continue
            
            if start_line > last_lineno:
                last_col = 0
                if last_lineno != -1:
                    result.append('\n' * (start_line - last_lineno))
            
            if start_col > last_col:
                result.append(' ' * (start_col - last_col))
            
            result.append(token_string)
            last_lineno = end_line
            last_col = end_col
        
        return ''.join(result)
    except:
        return source_code


def generate_stub_file(source_path: str, output_dir: str = None) -> Optional[str]:
    """Generate .pyi stub file for type hints preservation."""
    source_path = Path(source_path).resolve()
    
    if output_dir:
        output_path = Path(output_dir).resolve()
    else:
        output_path = source_path.parent
    
    stub_path = output_path / f"{source_path.stem}.pyi"
    
    try:
        with open(source_path, 'r') as f:
            source_code = f.read()
        
        tree = ast.parse(source_code)
        
        stub_lines = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    stub_lines.append(f"import {alias.name}")
            
            elif isinstance(node, ast.ImportFrom):
                names = ", ".join(alias.name for alias in node.names)
                stub_lines.append(f"from {node.module} import {names}")
        
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.FunctionDef):
                stub_lines.append(generate_function_stub(node))
            
            elif isinstance(node, ast.ClassDef):
                stub_lines.append(generate_class_stub(node))
            
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        stub_lines.append(f"{target.id}: ...")
        
        stub_content = "\n".join(stub_lines)
        
        with open(stub_path, 'w') as f:
            f.write(stub_content)
        
        logger.info(f"Generated stub file: {stub_path}")
        return str(stub_path)
        
    except Exception as e:
        logger.warning(f"Could not generate stub file: {e}")
        return None


def generate_function_stub(node: ast.FunctionDef) -> str:
    """Generate stub for a function."""
    args = []
    for arg in node.args.args:
        arg_str = arg.arg
        if arg.annotation:
            arg_str += f": {ast.unparse(arg.annotation)}"
        args.append(arg_str)
    
    returns = ""
    if node.returns:
        returns = f" -> {ast.unparse(node.returns)}"
    
    return f"def {node.name}({', '.join(args)}){returns}: ..."


def generate_class_stub(node: ast.ClassDef) -> str:
    """Generate stub for a class."""
    lines = [f"class {node.name}:"]
    
    for item in node.body:
        if isinstance(item, ast.FunctionDef):
            lines.append(f"    {generate_function_stub(item)}")
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            annotation = ast.unparse(item.annotation) if item.annotation else "..."
            lines.append(f"    {item.target.id}: {annotation}")
    
    if len(lines) == 1:
        lines.append("    ...")
    
    return "\n".join(lines)


def run_hook(hook_cmd: str, context: Dict[str, Any]) -> bool:
    """Run a pre/post compilation hook."""
    if not hook_cmd:
        return True
    
    env = os.environ.copy()
    for key, value in context.items():
        env[f"PYCOMPILER_{key.upper()}"] = str(value)
    
    try:
        logger.info(f"Running hook: {hook_cmd}")
        result = subprocess.run(
            hook_cmd,
            shell=True,
            env=env,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            logger.error(f"Hook failed: {result.stderr}")
            return False
        
        if result.stdout:
            logger.debug(f"Hook output: {result.stdout}")
        
        return True
        
    except Exception as e:
        logger.error(f"Hook error: {e}")
        return False


def create_setup_py(
    module_name: str, 
    source_file: str, 
    build_dir: str,
    opt_level: int = 2,
    obfuscation: str = "none"
) -> str:
    """Generate setup.py for building C extension."""
    opt = OPTIMIZATION_LEVELS.get(opt_level, OPTIMIZATION_LEVELS[2])
    obf = OBFUSCATION_PRESETS.get(obfuscation, OBFUSCATION_PRESETS["none"])
    
    compile_args = opt["compile_args"]
    directives = opt["cython_directives"].copy()
    
    if obf.get("emit_linenums") is False:
        directives["emit_code_comments"] = False
        directives["linetrace"] = False
    
    if obf.get("embedsig") is False:
        directives["embedsignature"] = False
    
    compile_args_str = str(compile_args)
    directives_str = str(directives)
    
    setup_content = f'''
from setuptools import setup
from Cython.Build import cythonize
from setuptools.extension import Extension

extensions = [
    Extension(
        "{module_name}",
        ["{source_file}"],
        extra_compile_args={compile_args_str},
    )
]

setup(
    name="{module_name}",
    ext_modules=cythonize(
        extensions,
        compiler_directives={directives_str},
        annotate=False,
    ),
    zip_safe=False,
)
'''
    setup_path = os.path.join(build_dir, "setup.py")
    with open(setup_path, "w") as f:
        f.write(setup_content)
    return setup_path


def compile_python_to_native(
    source_path: str,
    output_dir: str = None,
    keep_c: bool = False,
    verbose: bool = False,
    opt_level: int = 2,
    obfuscation: str = "none",
    generate_stub: bool = False,
    dry_run: bool = False,
    pre_hook: str = None,
    post_hook: str = None,
) -> CompilationResult:
    """
    Compile a Python file to a native C extension.
    
    Returns:
        CompilationResult object
    """
    start_time = time.time()
    source_path = Path(source_path).resolve()
    
    if not source_path.exists():
        return CompilationResult(
            str(source_path), False, f"Source file not found: {source_path}"
        )
    
    if source_path.suffix != ".py":
        return CompilationResult(
            str(source_path), False, f"Source file must be a .py file: {source_path}"
        )
    
    original_size = source_path.stat().st_size
    module_name = source_path.stem
    
    if output_dir is None:
        output_dir = source_path.parent
    else:
        output_dir = Path(output_dir).resolve()
        if not dry_run:
            output_dir.mkdir(parents=True, exist_ok=True)
    
    hook_context = {
        "source": str(source_path),
        "output_dir": str(output_dir),
        "module": module_name,
        "opt_level": opt_level,
        "obfuscation": obfuscation,
    }
    
    if pre_hook and not run_hook(pre_hook, hook_context):
        return CompilationResult(
            str(source_path), False, "Pre-compilation hook failed"
        )
    
    if dry_run:
        compile_time = time.time() - start_time
        return CompilationResult(
            str(source_path), True, f"[DRY-RUN] Would compile to {output_dir}",
            str(output_dir / f"{module_name}.so"), compile_time, original_size, 0
        )
    
    if generate_stub:
        generate_stub_file(str(source_path), str(output_dir))
    
    with tempfile.TemporaryDirectory() as build_dir:
        temp_source = os.path.join(build_dir, f"{module_name}.pyx")
        
        with open(source_path, 'r') as f:
            source_code = f.read()
        
        processed_code = apply_obfuscation(source_code, obfuscation)
        
        with open(temp_source, 'w') as f:
            f.write(processed_code)
        
        create_setup_py(module_name, f"{module_name}.pyx", build_dir, opt_level, obfuscation)
        
        if verbose:
            logger.info(f"Compiling {source_path.name}...")
            logger.info(f"Optimization: Level {opt_level} ({OPTIMIZATION_LEVELS[opt_level]['description']})")
            logger.info(f"Obfuscation: {obfuscation} ({OBFUSCATION_PRESETS[obfuscation]['description']})")
        
        cmd = [
            sys.executable, "setup.py",
            "build_ext", "--inplace"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=build_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                error_msg = result.stderr if result.stderr else "Unknown error"
                return CompilationResult(
                    str(source_path), False, f"Compilation failed: {error_msg[:200]}"
                )
            
            for file in os.listdir(build_dir):
                if file.endswith((".so", ".pyd")):
                    src = os.path.join(build_dir, file)
                    dst = os.path.join(output_dir, file)
                    shutil.copy2(src, dst)
                    
                    compiled_size = os.path.getsize(dst)
                    compile_time = time.time() - start_time
                    
                    if keep_c:
                        c_file = os.path.join(build_dir, f"{module_name}.c")
                        if os.path.exists(c_file):
                            c_dst = os.path.join(output_dir, f"{module_name}.c")
                            shutil.copy2(c_file, c_dst)
                    
                    if post_hook:
                        hook_context["output"] = dst
                        run_hook(post_hook, hook_context)
                    
                    return CompilationResult(
                        str(source_path), True, dst, dst,
                        compile_time, original_size, compiled_size
                    )
            
            return CompilationResult(
                str(source_path), False, "No compiled extension found"
            )
            
        except Exception as e:
            return CompilationResult(str(source_path), False, str(e))


def find_python_files(path: str, recursive: bool = False, exclude: List[str] = None) -> List[Path]:
    """Find Python files in a path."""
    path = Path(path).resolve()
    exclude = exclude or []
    exclude_patterns = [Path(e).resolve() for e in exclude]
    
    if path.is_file():
        if path.suffix == ".py":
            return [path]
        return []
    
    if recursive:
        pattern = "**/*.py"
    else:
        pattern = "*.py"
    
    files = []
    for f in path.glob(pattern):
        if f.name.startswith("__"):
            continue
        skip = False
        for excl in exclude_patterns:
            try:
                f.relative_to(excl)
                skip = True
                break
            except ValueError:
                pass
        if not skip:
            files.append(f)
    
    return sorted(files)


def compile_batch(
    sources: List[str],
    output_dir: str = None,
    keep_c: bool = False,
    verbose: bool = False,
    opt_level: int = 2,
    obfuscation: str = "none",
    recursive: bool = False,
    exclude: List[str] = None,
    parallel: int = 1,
    incremental: bool = False,
    generate_stubs: bool = False,
    dry_run: bool = False,
    pre_hook: str = None,
    post_hook: str = None,
    show_progress: bool = True,
) -> CompilationReport:
    """
    Compile multiple Python files.
    
    Returns:
        CompilationReport object
    """
    report = CompilationReport()
    report.config = {
        "opt_level": opt_level,
        "obfuscation": obfuscation,
        "parallel": parallel,
        "incremental": incremental,
        "dry_run": dry_run,
    }
    
    all_files = []
    for source in sources:
        all_files.extend(find_python_files(source, recursive, exclude))
    
    if not all_files:
        print("No Python files found to compile.")
        report.finalize()
        return report
    
    hash_cache = {}
    if incremental:
        hash_cache = load_hash_cache()
        original_count = len(all_files)
        all_files = [f for f in all_files if needs_recompile(str(f), output_dir, hash_cache)]
        skipped = original_count - len(all_files)
        if skipped > 0:
            print(f"Incremental mode: skipping {skipped} unchanged file(s)")
    
    if not all_files:
        print("All files are up to date.")
        report.finalize()
        return report
    
    print(f"Found {len(all_files)} Python file(s) to compile")
    if verbose:
        for f in all_files:
            print(f"  - {f}")
    print()
    
    def compile_one(file_path: Path) -> CompilationResult:
        if output_dir:
            out = output_dir
        else:
            out = str(file_path.parent)
        
        result = compile_python_to_native(
            str(file_path), out, keep_c, verbose, opt_level, obfuscation,
            generate_stubs, dry_run, pre_hook, post_hook
        )
        return result
    
    use_tqdm = show_progress and TQDM_AVAILABLE and len(all_files) > 1
    
    if parallel > 1:
        with ThreadPoolExecutor(max_workers=parallel) as executor:
            futures = {executor.submit(compile_one, f): f for f in all_files}
            
            if use_tqdm:
                iterator = tqdm(as_completed(futures), total=len(futures), desc="Compiling")
            else:
                iterator = as_completed(futures)
            
            for future in iterator:
                result = future.result()
                report.add_result(result)
                
                if incremental and result.success:
                    hash_cache[result.source_path] = get_file_hash(result.source_path)
                
                if not use_tqdm:
                    status = "[OK]" if result.success else "[FAIL]"
                    print(f"{status} {Path(result.source_path).name}")
    else:
        if use_tqdm:
            iterator = tqdm(all_files, desc="Compiling")
        else:
            iterator = all_files
        
        for file_path in iterator:
            result = compile_one(file_path)
            report.add_result(result)
            
            if incremental and result.success:
                hash_cache[result.source_path] = get_file_hash(result.source_path)
            
            if not use_tqdm:
                status = "[OK]" if result.success else "[FAIL]"
                print(f"{status} {file_path.name}")
    
    if incremental:
        save_hash_cache(hash_cache)
    
    report.finalize()
    return report


def verify_module(module_path: str) -> bool:
    """Verify that a compiled module can be imported."""
    module_path = Path(module_path).resolve()
    module_dir = str(module_path.parent)
    module_name = module_path.stem.split(".")[0]
    
    original_path = sys.path.copy()
    
    try:
        if module_dir not in sys.path:
            sys.path.insert(0, module_dir)
        
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        __import__(module_name)
        print(f"Verification: Module '{module_name}' imported successfully")
        return True
        
    except ImportError as e:
        print(f"Verification failed: Cannot import module - {e}")
        return False
    finally:
        sys.path = original_path


def clean_artifacts(path: str, recursive: bool = False, verbose: bool = False) -> int:
    """Clean build artifacts and compiled files."""
    path = Path(path).resolve()
    
    if not path.exists():
        print(f"Path not found: {path}")
        return 0
    
    patterns = [
        "*.so",
        "*.pyd",
        "*.pyc",
        "*.pyo",
        "*.c",
        "*.pyi",
        "__pycache__",
        "*.egg-info",
        "build",
        "dist",
        ".eggs",
        ".pycompiler_cache.json",
    ]
    
    removed_count = 0
    
    if path.is_dir():
        for pattern in patterns:
            if recursive:
                matches = list(path.glob(f"**/{pattern}"))
            else:
                matches = list(path.glob(pattern))
            
            for match in matches:
                if verbose:
                    print(f"Removing: {match}")
                if match.is_dir():
                    shutil.rmtree(match)
                else:
                    match.unlink()
                removed_count += 1
    
    return removed_count


def create_wheel(
    sources: List[str],
    output_dir: str,
    package_name: str = "compiled_package",
    version: str = "1.0.0",
    recursive: bool = False,
    opt_level: int = 2,
    obfuscation: str = "none",
) -> Optional[str]:
    """Create a wheel package from compiled sources."""
    
    all_files = []
    for source in sources:
        all_files.extend(find_python_files(source, recursive))
    
    if not all_files:
        print("No Python files found for wheel creation.")
        return None
    
    with tempfile.TemporaryDirectory() as temp_dir:
        pkg_dir = Path(temp_dir) / package_name
        pkg_dir.mkdir()
        
        init_file = pkg_dir / "__init__.py"
        init_file.write_text(f'"""Compiled package: {package_name}"""\n__version__ = "{version}"\n')
        
        report = compile_batch(
            sources,
            str(pkg_dir),
            opt_level=opt_level,
            obfuscation=obfuscation,
            recursive=recursive,
            show_progress=True,
        )
        
        if report.fail_count > 0:
            print(f"Warning: {report.fail_count} files failed to compile")
        
        setup_py = Path(temp_dir) / "setup.py"
        setup_py.write_text(f'''
from setuptools import setup, find_packages

setup(
    name="{package_name}",
    version="{version}",
    packages=find_packages(),
    package_data={{"{package_name}": ["*.so", "*.pyd"]}},
    include_package_data=True,
)
''')
        
        result = subprocess.run(
            [sys.executable, "setup.py", "bdist_wheel"],
            cwd=temp_dir,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"Wheel creation failed: {result.stderr}")
            return None
        
        dist_dir = Path(temp_dir) / "dist"
        wheel_files = list(dist_dir.glob("*.whl"))
        
        if wheel_files:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            dst = output_path / wheel_files[0].name
            shutil.copy2(wheel_files[0], dst)
            print(f"Created wheel: {dst}")
            return str(dst)
    
    return None


class PyCompilerWatcher(FileSystemEventHandler if WATCHDOG_AVAILABLE else object):
    """Watch for file changes and trigger recompilation."""
    
    def __init__(self, compile_func: Callable, debounce_seconds: float = 1.0):
        self.compile_func = compile_func
        self.debounce_seconds = debounce_seconds
        self.last_compile = {}
    
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('.py'):
            self._handle_change(event.src_path)
    
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.py'):
            self._handle_change(event.src_path)
    
    def _handle_change(self, path: str):
        now = time.time()
        if path in self.last_compile:
            if now - self.last_compile[path] < self.debounce_seconds:
                return
        
        self.last_compile[path] = now
        print(f"\nFile changed: {path}")
        
        try:
            self.compile_func(path)
        except Exception as e:
            print(f"Compilation error: {e}")


def watch_and_compile(
    paths: List[str],
    output_dir: str = None,
    opt_level: int = 2,
    obfuscation: str = "none",
    verbose: bool = False,
):
    """Watch paths for changes and recompile automatically."""
    
    if not WATCHDOG_AVAILABLE:
        print("Error: watchdog package required for watch mode")
        print("Install with: pip install watchdog")
        sys.exit(1)
    
    def compile_file(path: str):
        result = compile_python_to_native(
            path, output_dir, verbose=verbose,
            opt_level=opt_level, obfuscation=obfuscation
        )
        if result.success:
            print(f"[OK] {Path(path).name} -> {Path(result.output_path).name}")
        else:
            print(f"[FAIL] {Path(path).name}: {result.message}")
    
    handler = PyCompilerWatcher(compile_file)
    observer = Observer()
    
    for path in paths:
        path = Path(path).resolve()
        if path.is_file():
            watch_path = str(path.parent)
        else:
            watch_path = str(path)
        
        observer.schedule(handler, watch_path, recursive=True)
        print(f"Watching: {watch_path}")
    
    print("\nPress Ctrl+C to stop watching...\n")
    
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


def init_config(path: str = "pycompiler.yaml"):
    """Create a sample configuration file."""
    config = {
        "sources": ["./src"],
        "output": "./dist",
        "recursive": True,
        "optimize": 2,
        "obfuscate": "none",
        "parallel": 4,
        "incremental": True,
        "generate_stubs": False,
        "verbose": False,
        "exclude": ["./src/tests", "./src/__pycache__"],
        "hooks": {
            "pre_compile": "",
            "post_compile": "",
        },
        "logging": {
            "level": "INFO",
            "file": "",
        }
    }
    
    save_config(config, path)
    print(f"Created configuration file: {path}")


def main():
    parser = argparse.ArgumentParser(
        description="Compile Python files to native C extensions (.so/.pyd)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s script.py                      # Compile single file
  %(prog)s script.py -o ./compiled        # Output to directory
  %(prog)s *.py -o ./compiled             # Compile multiple files
  %(prog)s ./src -r -o ./dist             # Recursive directory compile
  %(prog)s script.py -O3 --obfuscate heavy  # Max optimization + obfuscation
  %(prog)s --clean ./output               # Clean build artifacts
  %(prog)s script.py -j4                  # Parallel compilation (4 workers)
  %(prog)s --watch ./src -o ./dist        # Watch mode
  %(prog)s --init                         # Create config file
  %(prog)s --config pycompiler.yaml       # Use config file
  %(prog)s ./src --wheel -o ./dist        # Create wheel package

Optimization Levels:
  -O0  Debug mode (no optimization)
  -O1  Basic optimization
  -O2  Standard optimization (default)
  -O3  Maximum optimization (fastest)

Obfuscation Presets:
  none     No obfuscation (default)
  light    Strip docstrings and comments
  medium   Light + disable line numbers
  heavy    Maximum obfuscation + embedsig disabled

The compiled .so/.pyd files can be imported in Python like normal modules,
but cannot be decompiled by tools like uncompyle6 or decompyle3.
        """
    )
    
    parser.add_argument(
        "sources",
        nargs="*",
        help="Python source file(s) or directory to compile"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output directory (default: same as source)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed output"
    )
    parser.add_argument(
        "--keep-c",
        action="store_true",
        help="Keep generated C source file"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify compiled modules can be imported"
    )
    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Recursively compile directories"
    )
    parser.add_argument(
        "-O", "--optimize",
        type=int,
        choices=[0, 1, 2, 3],
        default=2,
        metavar="LEVEL",
        help="Optimization level (0-3, default: 2)"
    )
    parser.add_argument(
        "--obfuscate",
        choices=["none", "light", "medium", "heavy"],
        default="none",
        help="Obfuscation level (default: none)"
    )
    parser.add_argument(
        "-j", "--jobs",
        type=int,
        default=1,
        help="Number of parallel compilation jobs (default: 1)"
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude paths from compilation (can be used multiple times)"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean build artifacts instead of compiling"
    )
    
    parser.add_argument(
        "--config",
        help="Path to configuration file (YAML, JSON, or TOML)"
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Create a sample configuration file"
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch for file changes and recompile automatically"
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Only compile files that have changed"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be compiled without actually compiling"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output compilation report as JSON"
    )
    parser.add_argument(
        "--json-file",
        help="Save compilation report to JSON file"
    )
    parser.add_argument(
        "--stubs",
        action="store_true",
        help="Generate .pyi stub files for type hints"
    )
    parser.add_argument(
        "--wheel",
        action="store_true",
        help="Create a wheel package from compiled files"
    )
    parser.add_argument(
        "--package-name",
        default="compiled_package",
        help="Package name for wheel creation (default: compiled_package)"
    )
    parser.add_argument(
        "--package-version",
        default="1.0.0",
        help="Package version for wheel creation (default: 1.0.0)"
    )
    parser.add_argument(
        "--pre-hook",
        help="Command to run before each file compilation"
    )
    parser.add_argument(
        "--post-hook",
        help="Command to run after each file compilation"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    parser.add_argument(
        "--log-file",
        help="Log file path"
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable progress bar"
    )
    
    args = parser.parse_args()
    
    setup_logging(args.log_level, args.log_file)
    
    if args.init:
        init_config()
        sys.exit(0)
    
    config = load_config(args.config)
    
    if config:
        if not args.sources and "sources" in config:
            args.sources = config["sources"]
        if not args.output and "output" in config:
            args.output = config["output"]
        if "recursive" in config and not args.recursive:
            args.recursive = config["recursive"]
        if "optimize" in config and args.optimize == 2:
            args.optimize = config["optimize"]
        if "obfuscate" in config and args.obfuscate == "none":
            args.obfuscate = config["obfuscate"]
        if "parallel" in config and args.jobs == 1:
            args.jobs = config["parallel"]
        if "incremental" in config and not args.incremental:
            args.incremental = config["incremental"]
        if "exclude" in config:
            args.exclude.extend(config["exclude"])
        if "generate_stubs" in config and not args.stubs:
            args.stubs = config["generate_stubs"]
        if "hooks" in config:
            if not args.pre_hook and "pre_compile" in config["hooks"]:
                args.pre_hook = config["hooks"]["pre_compile"]
            if not args.post_hook and "post_compile" in config["hooks"]:
                args.post_hook = config["hooks"]["post_compile"]
    
    if args.clean:
        if not args.sources:
            args.sources = ["."]
        
        print("Cleaning build artifacts...")
        total_removed = 0
        for source in args.sources:
            count = clean_artifacts(source, args.recursive, args.verbose)
            total_removed += count
        
        print(f"Removed {total_removed} artifact(s)")
        sys.exit(0)
    
    if args.watch:
        if not args.sources:
            args.sources = ["."]
        
        watch_and_compile(
            args.sources,
            args.output,
            args.optimize,
            args.obfuscate,
            args.verbose
        )
        sys.exit(0)
    
    if args.wheel:
        if not args.sources:
            print("Error: No source files specified for wheel creation")
            sys.exit(1)
        
        if not args.output:
            args.output = "./dist"
        
        wheel_path = create_wheel(
            args.sources,
            args.output,
            args.package_name,
            args.package_version,
            args.recursive,
            args.optimize,
            args.obfuscate
        )
        
        sys.exit(0 if wheel_path else 1)
    
    if not args.sources:
        parser.print_help()
        sys.exit(1)
    
    if not args.json:
        print(f"PyCompiler - Python to Native Extension Compiler")
        print(f"Optimization: Level {args.optimize} ({OPTIMIZATION_LEVELS[args.optimize]['description']})")
        print(f"Obfuscation: {args.obfuscate} ({OBFUSCATION_PRESETS[args.obfuscate]['description']})")
        if args.incremental:
            print("Mode: Incremental compilation")
        if args.dry_run:
            print("Mode: Dry-run (no actual compilation)")
        print()
    
    report = compile_batch(
        args.sources,
        args.output,
        args.keep_c,
        args.verbose,
        args.optimize,
        args.obfuscate,
        args.recursive,
        args.exclude,
        args.jobs,
        args.incremental,
        args.stubs,
        args.dry_run,
        args.pre_hook,
        args.post_hook,
        not args.no_progress,
    )
    
    if args.json:
        print(report.to_json())
    elif args.json_file:
        with open(args.json_file, 'w') as f:
            f.write(report.to_json())
        print(f"Report saved to: {args.json_file}")
        report.print_summary()
    else:
        report.print_summary()
    
    if args.verify and report.success_count > 0:
        print("Verifying compiled modules...")
        for result in report.results:
            if result.success and result.output_path:
                verify_module(result.output_path)
    
    sys.exit(0 if report.fail_count == 0 else 1)


if __name__ == "__main__":
    main()
