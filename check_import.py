import sys, pkgutil
print('PY', sys.executable)
loader = pkgutil.find_loader('google.generativeai')
print('loader=', loader)
try:
    import google.generativeai as genai
    import inspect
    print('module file:', genai.__file__)
except Exception as e:
    print('import error:', type(e).__name__, e)
