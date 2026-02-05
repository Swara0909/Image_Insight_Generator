import streamlit as st
try:
    import google.generativeai as genai
except Exception as e:
    genai = None
    st.error("Required package `google-generativeai` is not available in the Python environment running Streamlit.")
    st.markdown(
        """**Quick fixes:**

- Run Streamlit with the project's venv Python: `& .venv/Scripts/python.exe -m streamlit run app.py`
- Or install the package into the environment used to run Streamlit: `pip install google-generativeai`

If you'd like, I can add a `.vscode/launch` task or a short README snippet showing the exact command."""
    )
    st.stop()
from dotenv import load_dotenv
import os
import PIL.Image
import pandas as pd

# Load .env if present and set API key
load_dotenv()
os.environ["GOOGLE_API_KEY"] = os.environ.get("GOOGLE_API_KEY", "")
if not os.environ["GOOGLE_API_KEY"]:
    # Prefer using an environment variable for the API key instead of hard-coding it.
    st.sidebar.error("GOOGLE_API_KEY is not set in environment. Please set it before using the app.")
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])


# custom funtions
def fetch_models():
    """Try to fetch available models from the client. Returns list of (name, methods)."""
    try:
        res = genai.list_models()
    except Exception:
        return []
    models = []
    # `res` may be a generator of Model objects, or a dict/list
    items = None
    if isinstance(res, dict) and "models" in res:
        items = res["models"]
    else:
        items = res

    for m in items or []:
        # support both Model objects and dicts
        if hasattr(m, 'name'):
            name = getattr(m, 'name')
            methods = getattr(m, 'supported_generation_methods', None) or getattr(m, 'supportedMethods', None) or []
            display = getattr(m, 'display_name', None)
            desc = getattr(m, 'description', None)
        elif isinstance(m, dict):
            name = m.get('name') or m.get('model')
            methods = m.get('supportedMethods') or m.get('methods') or []
            display = m.get('display_name') or m.get('displayName')
            desc = m.get('description')
        else:
            # fallback to str
            name = str(m)
            methods = []
            display = None
            desc = None
        models.append({'name': name, 'methods': methods, 'display': display, 'description': desc})
    return models


def image_to_text(img, model_name):
    # Try selected model first. On quota (429) errors, try other image-capable models returned by the API.
    last_exc = None
    # build candidate list: selected first, then others that support generateContent or have 'image' in name/display
    candidates = [model_name]
    available = models or fetch_models()
    for m in (available or []):
        name = m.get('name')
        methods = ' '.join(m.get('methods') or []).lower()
        disp = (m.get('display') or '') or ''
        if name and name not in candidates and (('generatecontent' in methods) or ('image' in name.lower()) or ('image' in disp.lower())):
            candidates.append(name)

    for candidate in candidates[:6]:
        try:
            gen = genai.GenerativeModel(candidate)
            response = gen.generate_content(img)
            if candidate != model_name:
                st.info(f"Used fallback model: {candidate}")
            return response.text
        except Exception as e:
            last_exc = e
            err = str(e)
            # if quota problem, try next candidate; otherwise re-raise immediately
            if 'quota' in err.lower() or '429' in err or 'quota exceeded' in err.lower():
                continue
            raise
    # If all candidates failed, raise the last exception so the caller can show it
    raise last_exc


def image_and_query(img, query, model_name):
    last_exc = None
    candidates = [model_name]
    available = models or fetch_models()
    for m in (available or []):
        name = m.get('name')
        methods = ' '.join(m.get('methods') or []).lower()
        disp = (m.get('display') or '') or ''
        if name and name not in candidates and (('generatecontent' in methods) or ('image' in name.lower()) or ('image' in disp.lower())):
            candidates.append(name)

    for candidate in candidates[:6]:
        try:
            gen = genai.GenerativeModel(candidate)
            response = gen.generate_content([query, img])
            if candidate != model_name:
                st.info(f"Used fallback model: {candidate}")
            return response.text
        except Exception as e:
            last_exc = e
            err = str(e)
            if 'quota' in err.lower() or '429' in err or 'quota exceeded' in err.lower():
                continue
            raise
    raise last_exc





## --- Inject custom CSS for coloring and spacious UI ---
with open("style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# --- Sidebar for branding and info ---
st.sidebar.markdown("<h2 style='color:#4338ca;font-weight:700;'>AI Image to Text</h2>", unsafe_allow_html=True)
st.sidebar.markdown("""
<div style='font-size:1.1em;'>
<b>Instructions:</b><br>
1. <span style='color:#6366f1;'>Upload an image (JPG/PNG).</span><br>
2. <span style='color:#6366f1;'>Optionally, ask a question about the image.</span><br>
3. <span style='color:#6366f1;'>Click <b>Generate</b> to extract and generate details.</span><br>
4. <span style='color:#6366f1;'>Download results as CSV.</span>
</div>
""", unsafe_allow_html=True)
st.sidebar.info("Powered by Google Gemini & Streamlit")
# Optional: allow user to provide an API key at runtime (useful for quick testing)
key_input = st.sidebar.text_input("API key (optional)", type="password", key="api_key_input")
if key_input:
    genai.configure(api_key=key_input)

# Fetch models and let user pick one (helps if default isn't available)
models = []
if os.environ.get("GOOGLE_API_KEY") or key_input:
    try:
        models = fetch_models()
    except Exception:
        models = []

# Prefer image-capable models as default when available
if models:
    model_names = [m['name'] for m in models if m.get('name')]
    # pick first model with 'image' in name/display if available
    preferred_index = 0
    for i, m in enumerate(models):
        nm = (m.get('name') or '').lower()
        disp = (m.get('display') or '').lower() if m.get('display') else ''
        if 'image' in nm or 'image' in disp:
            preferred_index = i
            break
else:
    model_names = [
        "models/gemini-flash-latest",
        "models/gemini-2.5-flash",
        "models/gemini-2.5-flash-image",
        "models/text-bison-001",
    ]
    preferred_index = 0

selected_model = st.sidebar.selectbox("Model", options=model_names, index=preferred_index, key="model_select")
st.sidebar.caption("If a model doesn't support image input you'll see an error — try another model.")

# --- Main Title and Description ---



st.markdown("<h1 style='color:#4338ca;font-weight:800;'>🖼 Image to Text Extractor & Generator</h1>", unsafe_allow_html=True)
st.markdown("<p style='font-size:1.1em;'>Upload an image to get detailed analysis. Optionally add a query to get specific information about the image.</p>", unsafe_allow_html=True)
st.markdown("💡 <span style='color:#6366f1;'>Tip:</span> You can upload an image without a query to get general analysis, or add a query for specific information.", unsafe_allow_html=True)

# --- Layout: Columns for input and preview ---
col1, col2 = st.columns([1,2], gap="large")
with col1:
    upload_image = st.file_uploader("Upload an Image", type=['png','jpg','jpeg'], key="upload_image")
    query = st.text_input("Ask a question about the image (optional)", key="image_query")
    generate = st.button("✨ Generate", use_container_width=True)
with col2:
    st.markdown("<h4 style='color:#4338ca;font-weight:700;'>Image Preview</h4>", unsafe_allow_html=True)
    if upload_image is not None:
        try:
            img = PIL.Image.open(upload_image)
            st.image(img, caption='Uploaded Image', use_container_width=True)
        except:
            st.warning("Invalid image file.")
    else:
        st.info("No image is uploaded.")

# --- Main Logic ---
if 'generate' in locals() and generate:
    if upload_image is not None:
        try:
            img = PIL.Image.open(upload_image)

            # Extract details
            with st.spinner("Analyzing image..."):
                try:
                    extracted_details = image_to_text(img, selected_model)
                except Exception as e:
                    err = str(e)
                    st.error(f"An error occurred while calling the model: {err}")
                        # Helpful troubleshooting tips for the common 404 / unsupported-model case
                    if 'not found' in err.lower() or 'not supported' in err.lower():
                        st.info('Tip: The selected model may not exist for the configured API version or may not support image inputs. Use the Model selector in the sidebar to try another model.')
                        st.info('You can also call ListModels (if your API key has permission) to see which models and methods are available.')
                        # Recommend an alternative model automatically
                        recommended = None
                        for m in models:
                            nm = (m.get('name') or '').lower()
                            disp = (m.get('display') or '').lower() if m.get('display') else ''
                            if 'image' in nm or 'image' in disp:
                                recommended = m.get('name')
                                break
                        if not recommended and models:
                            for m in models:
                                methods = ' '.join(m.get('methods') or []).lower()
                                if 'generatecontent' in methods:
                                    recommended = m.get('name')
                                    break
                        if recommended:
                            st.info(f"Recommended model: {recommended}")
                            if st.button(f"Try recommended model: {recommended}"):
                                st.session_state['model_select'] = recommended
                                st.experimental_rerun()
                    # Helpful troubleshooting tips for quota errors
                    if 'quota' in err.lower() or '429' in err or 'quota exceeded' in err.lower():
                        st.error('Quota exceeded: your project has run out of allowed free-tier requests for this model.')
                        st.markdown("- Check your Google Cloud billing and quota: https://console.cloud.google.com/iam-admin/quotas")
                        st.markdown("- Gemini API quotas and rate-limits: https://ai.google.dev/gemini-api/docs/rate-limits")
                        st.markdown("- Monitor your usage: https://ai.dev/usage?tab=rate-limit")
                    if models:
                        st.info("Available models from the API:")
                        for name, methods in models:
                            st.write(f"- {name} — supported methods: {', '.join(methods) if methods else 'unknown'}")
                    else:
                        st.info("Could not fetch model list from the API. Make sure `GOOGLE_API_KEY` is set and has access to the Models API, then try again.")
                    raise
            st.markdown("---")
            st.subheader("Extracted Details")
            st.success(extracted_details)

            # Generate details if query is provided
            if query and query.strip():
                with st.spinner("Generating response based on your query..."):
                    try:
                        generated_details = image_and_query(img, query, selected_model)
                    except Exception as e:
                        err = str(e)
                        st.error(f"An error occurred while calling the model for your query: {err}")
                        raise
                st.subheader("Generated Details")
                st.info(generated_details)
                data = {"Extracted details":[extracted_details], "Generated Details":[generated_details]}
            else:
                data = {"Extracted details":[extracted_details]}

            # Download button
            df = pd.DataFrame(data)
            csv = df.to_csv(index=False)
            st.download_button(
                label="Download as CSV",
                data=csv,
                file_name="details.csv",
                mime="text/csv"
            )
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
            st.info("Please make sure your image is valid and try again.")
    else:
        st.warning("Please upload an image first.")