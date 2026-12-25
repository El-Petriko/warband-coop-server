"""Run the Python 2 Warband compiler (process_*.py) under Python 3.
usage: py2run.py <dir with module_system> <script.py> [args]"""
import sys, re, ast, builtins, types, string, os, io
import importlib.abc, importlib.util
MS = os.path.abspath(sys.argv[1])

def py2div(a, b):
    return a // b if isinstance(a, int) and isinstance(b, int) else a / b

class Div(ast.NodeTransformer):
    def visit_BinOp(self, n):
        self.generic_visit(n)
        if isinstance(n.op, ast.Div):
            return ast.copy_location(ast.Call(ast.Name('_py2div', ast.Load()), [n.left, n.right], []), n)
        return n

def convert(path):
    out = []
    for l in open(path, encoding='latin-1', newline=None).read().removeprefix('ï»¿').split('\n'):
        ws = re.match(r'[ \t]*', l).group()
        l = ws.expandtabs(8) + l[len(ws):]
        l = re.sub(r'^(\s*)print[ \t]*$', r'\1print()', l)
        l = re.sub(r'^(\s*)print[ \t]+(?!\()(.*?),?[ \t]*$', r'\1print(\2)', l)
        l = re.sub(r'^(\s*(?:if|else|for|except)\b[^#"\']*:\s*)print[ \t]+(.*)$', r'\1print(\2)', l)
        l = re.sub(r'^(\s*except\s+[\w., ()]+?),\s*(\w+)\s*:', r'\1 as \2:', l)
        l = re.sub(r'([\w.]+)\.has_key\(', r'_has(\1,', l)
        out.append(l)
    return Div().visit(ast.parse('\n'.join(out), path))

def load(path):
    return compile(ast.fix_missing_locations(convert(path)), path, 'exec')

class Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path, target=None):
        f = os.path.join(MS, name + '.py')
        return importlib.util.spec_from_loader(name, self, origin=f) if os.path.exists(f) else None
    def create_module(self, spec): return None
    def exec_module(self, m):
        m.__file__ = m.__spec__.origin
        exec(load(m.__spec__.origin), m.__dict__)
sys.meta_path.insert(0, Finder())

b = builtins
b._py2div, b._has = py2div, lambda d, k: k in d
b.xrange, b.long, b.unicode, b.raw_input = range, int, str, input
for n in ('map', 'filter', 'zip', 'range'):
    setattr(b, n, (lambda f: lambda *a: list(f(*a)))(getattr(b, n)))
_open = open
def open2(p, mode='r', *a, **k):
    if 'b' not in mode and not a and not k: k = dict(encoding='latin-1', newline='\r\n' if 'w' in mode or 'a' in mode else None)
    return _open(p, mode, *a, **k)
b.open = b.file = open2
for f in 'replace lower upper strip split join find rstrip lstrip'.split():
    if f == 'join': string.join = lambda l, s=' ': s.join(l)
    else: setattr(string, f, (lambda f: lambda s, *a: getattr(s, f)(*a))(f))
types.ListType, types.TupleType, types.StringType, types.IntType, types.FloatType, types.LongType = list, tuple, str, int, float, int
import unittest
unittest.TestCase.assertRegexpMatches = unittest.TestCase.assertRegex
if __name__ == '__main__':
    s = sys.argv[2]; sys.argv = sys.argv[2:]
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    os.chdir(MS); m = types.ModuleType('__main__'); m.__file__ = s; sys.modules['__main__'] = m
    exec(load(s), m.__dict__)
