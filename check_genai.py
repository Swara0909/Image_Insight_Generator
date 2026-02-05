import os
import google.generativeai as genai

print('genai module attributes:')
print('\n'.join([a for a in dir(genai) if not a.startswith('_')]))

candidates = ['list_models','ListModels','listModels','models','list_available_models','list']
for name in candidates:
    if hasattr(genai, name):
        print(f"\nFOUND: {name}, callable={callable(getattr(genai,name))}")
        try:
            print('calling', name)
            print(getattr(genai,name)())
        except Exception as e:
            print('call error', e)

# Try creating a GenerativeModel with a common model name
try:
    m = genai.GenerativeModel('models/gemini-1.5')
    print('\nCreated GenerativeModel for models/gemini-1.5', m)
except Exception as e:
    print('\nCould not create GenerativeModel for gemini-1.5:', e)

try:
    m = genai.GenerativeModel('models/text-bison-001')
    print('\nCreated GenerativeModel for models/text-bison-001', m)
except Exception as e:
    print('\nCould not create GenerativeModel for text-bison-001:', e)
