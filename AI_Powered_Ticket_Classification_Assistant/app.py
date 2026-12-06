import os
import requests
import streamlit as st

st.set_page_config(page_title="BMW Helpdesk Ticket Assistant", page_icon="🎫")

DEFAULT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/analyze")
DEFAULT_MODE = os.getenv("LLM_MODE", "mock")
DEFAULT_VERSION = os.getenv("PROMPT_VERSION", "v2")

st.title("BMW Helpdesk Ticket Assistant")
st.caption(
    "Happy to help organize incoming tickets with a suggested category and a clear, factual summary "
    "for your team to review. No real-world actions or account changes are made automatically."
)

with st.sidebar:
    st.subheader("Assistant Settings")
    api_url = st.text_input("Service Endpoint", value=DEFAULT_API_URL)
    mode = st.selectbox(
        "Operating Mode",
        options=["mock", "live"],
        index=0 if DEFAULT_MODE != "live" else 1,
    )
    version = st.selectbox(
        "Prompt Style",
        options=["v2", "v1"],
        index=0 if DEFAULT_VERSION != "v1" else 1,
    )
    if mode == "live":
        st.info(
            "Live mode uses your configured model credentials (`OPENAI_API_KEY` and `LLM_MODEL`, "
            "plus `LLM_BASE_URL` if using a custom endpoint)."
        )
    else:
        st.caption("Mock mode is active for smooth local testing without needing an external API key.")

ticket_text = st.text_area(
    "Customer Support Ticket",
    height=140,
    placeholder="Type or paste a fictional ticket note here whenever you're ready...",
)

if st.button("Analyze Ticket", type="primary"):
    if not ticket_text or not ticket_text.strip():
        st.info(
            "Whenever you're ready, pop a short ticket note into the box above and I'll help take a look."
        )
    else:
        endpoint = api_url.strip()
        if not endpoint:
            st.info(
                "Add a service endpoint URL in the sidebar whenever you're ready to connect the assistant."
            )
        else:
            payload = {
                "ticket": ticket_text.strip(),
                "version": version,
                "mode": mode,
            }
            try:
                with st.spinner("Taking a look at your ticket..."):
                    response = requests.post(endpoint, json=payload, timeout=20)

                if response.status_code == 200:
                    data = response.json()
                    st.success("Here's what I put together for your review:")
                    st.markdown(f"**Suggested Category:** `{data.get('category', 'others')}`")
                    st.markdown("**Factual Summary:**")
                    st.write(data.get("summary", "A summary wasn't available for this note."))
                elif response.status_code == 422:
                    st.info(
                        "A brief text note of 1 to 1,000 characters helps me give the best suggestion—feel free to try again."
                    )
                else:
                    st.info(
                        "I hit a brief pause while processing that ticket. Please try again in a moment, "
                        "or pass it straight to a team member."
                    )

            except requests.exceptions.ConnectionError:
                st.info(
                    "The ticket service isn't reachable at the moment. Once the backend server is running, "
                    "we can try again right away."
                )
            except requests.exceptions.Timeout:
                st.info(
                    "That took a little longer than usual and timed out. Please try again whenever you're ready."
                )
            except requests.exceptions.RequestException:
                st.info(
                    "Something got in the way while reaching the service. Please give it another try in a moment."
                )