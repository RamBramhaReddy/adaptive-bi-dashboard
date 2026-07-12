"""
Drop-in helper for your existing Streamlit dashboard.
Attach to any plotly fig: get_ai_insight(fig_trend, "region_chart")
"""
import io
import hashlib
import requests
import streamlit as st

API_URL = "http://localhost:8000/analyze"


def fig_to_png_bytes(fig) -> bytes:
    # requires: pip install -U kaleido
    return fig.to_image(format="png", scale=2)


def get_ai_insight(fig, key: str, provider: str = "gemini", question: str = None):
    """Renders a button under a chart; on click, sends chart image to backend,
    shows structured JSON insight."""
    
    question_text = question or "Analyze this chart and give business insights."
    
    # Initialize cache in session state if not exists
    if "insight_cache" not in st.session_state:
        st.session_state.insight_cache = {}
        
    # Generate cache key based on data + question + provider
    fig_json = fig.to_json()
    hash_str = f"{fig_json}|{question_text}|{provider}"
    cache_key = hashlib.md5(hash_str.encode("utf-8")).hexdigest()

    if st.button(f"🤖 AI Insight ({provider})", key=f"btn_{key}"):
        is_cached = cache_key in st.session_state.insight_cache
        
        if is_cached:
            data = st.session_state.insight_cache[cache_key]
        else:
            img_bytes = fig_to_png_bytes(fig)
            with st.spinner("Analyzing chart..."):
                try:
                    resp = requests.post(
                        API_URL,
                        files={"file": ("chart.png", img_bytes, "image/png")},
                        data={
                            "question": question_text,
                            "provider": provider,
                        },
                        timeout=30,
                    )
                    if resp.ok:
                        data = resp.json()
                        if not data.get("error") and not data.get("parse_error"):
                            # Store successful response in cache
                            st.session_state.insight_cache[cache_key] = data
                    else:
                        st.error(f"API error: {resp.status_code}")
                        return
                except Exception as e:
                    st.error(f"Request failed: {e}")
                    return

        if data.get("parse_error"):
            st.warning("Model returned non-JSON:")
            st.write(data["raw_output"])
        elif data.get("error"):
            st.error(f"Error: {data['error']}")
        else:
            cached_badge = " (Cached)" if is_cached else ""
            st.success(f"Insight (via {data.get('_provider_used')}){cached_badge}")
            st.write(f"**Key insight:** {data.get('key_insight')}")
            st.write(f"**Trend:** {data.get('trend')}")
            if data.get("anomalies"):
                st.write(f"**Anomalies:** {', '.join(data['anomalies'])}")
            if data.get("top_values"):
                st.write(f"**Top values:** {', '.join(data['top_values'])}")
            st.info(f"**Recommendation:** {data.get('recommendation')}")
