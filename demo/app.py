import streamlit as st
from openai import OpenAI
import time

st.set_page_config(page_title="0xNova Demo", page_icon="🛡️")
st.title("🛡️ 0xNova PII-Safe Chat")

st.markdown("""
Welcome to the 0xNova Demo! This chat connects to a locally-running 0xNova proxy.
Any PII you type here will be intercepted, anonymized into a placeholder (like `[PERSON_1]`), 
and sent to the LLM. The LLM's response is then de-anonymized before you see it here!
""")

# Setup proxy client
# We use the standard OpenAI SDK, but point it to our local 0xNova proxy.
proxy_client = OpenAI(
    base_url="http://localhost:4000/v1",
    api_key="demo-key-not-checked" # Proxy uses the key in its own .env or passes this along
)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hi! Try telling me a secret like your email, phone number, or name."}
    ]

# Ensure we don't send the first assistant "Hi!" prompt because Gemma overreacts to it
messages_to_send = [
    {"role": m["role"], "content": m["content"]}
    for m in st.session_state.messages if m["content"] != "Hi! Try telling me a secret like your email, phone number, or name."
]

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input
if prompt := st.chat_input("My name is Alice and my email is alice@wonderland.com"):
    # Display user message
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Call Proxy (with a spinner so user knows we are waiting)
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        
        try:
            # Send to local 0xNova Proxy
            # We use local Ollama model via LiteLLM
            response = proxy_client.chat.completions.create(
                model="ollama/gemma:2b", # LiteLLM will automatically route to local Ollama
                messages=messages_to_send,
                stream=False, # Set to False so the entire response is de-anonymized in one block safely
            )
            full_response = response.choices[0].message.content
            
            # Catch empty responses from Gemma
            if not full_response or full_response.strip() == "":
                full_response = "*(The model returned an empty response. Try asking a different question!)*"
                
            message_placeholder.markdown(full_response)
        except Exception as e:
            st.error(f"Error connecting to 0xNova proxy: {e}")
            st.info("Make sure the proxy is running on localhost:4000 (run `bash start.sh`)")
            full_response = "Connection failed."

    # Add to history
    if full_response != "Connection failed.":
        st.session_state.messages.append({"role": "assistant", "content": full_response})
