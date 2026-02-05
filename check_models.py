import os, json
from dotenv import load_dotenv
import google.generativeai as genai
load_dotenv()
print('GOOGLE_API_KEY present:', bool(os.environ.get('GOOGLE_API_KEY')))
if os.environ.get('GOOGLE_API_KEY'):
    genai.configure(api_key=os.environ.get('GOOGLE_API_KEY'))
print('genai module version:', getattr(genai, '__version__', 'n/a'))
try:
    res = genai.list_models()
    print('list_models returned type:', type(res))
    # `res` may be a generator or iterable
    if isinstance(res, dict) and 'models' in res:
        items = res['models']
    else:
        items = res
    # items may be a generator; iterate safely
    count = 0
    for m in (items or []):
        print('\n--- model entry ---')
        print(m)
        count += 1
        if count >= 200:
            break
    print('\nTotal printed:', count)
except Exception as e:
    print('ERROR calling list_models:', type(e), e)
    import traceback
    traceback.print_exc()
