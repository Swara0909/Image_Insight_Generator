import google.generativeai as genai
from PIL import Image
import io

model_name = 'models/gemini-1.5-flash-latest'
try:
    m = genai.GenerativeModel(model_name)
    # create a tiny image
    img = Image.new('RGB', (10,10), color='white')
    print('Attempting to call generate_content...')
    res = m.generate_content(img)
    print('Response:', res)
except Exception as e:
    print('ERROR:', type(e), e)
