import streamlit as st
import requests
import os
from datetime import datetime

st.title("RAG HR Chatbot")

# Initialize session state for chat history if it doesn't exist
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

# Read FastAPI URL from environment variable or use default fallback
api_url = os.getenv("FASTAPI_API_URL", "http://localhost:8000/query")

# Add a sidebar for chat history controls
st.sidebar.title("Chat History")
if st.sidebar.button("Clear History"):
    st.session_state.chat_history = []

user_question = st.text_input("Ask your HR question:")

# Display chat history
for chat in st.session_state.chat_history:
    with st.container():
        st.write(f"**Question** ({chat['timestamp']}):")
        st.write(chat['question'])
        st.write("**Answer:**")
        st.write(chat['answer'])
        if chat['sources']:
            with st.expander("View Sources"):
                for source in chat['sources']:
                    st.write(f"- {source}")
        st.markdown("---")

if st.button("Submit"):
    if not user_question.strip():
        st.warning("Please enter a question")
    else:
        with st.spinner("Getting your answer..."):
            try:
                response = requests.post(
                    api_url,
                    json={"query": user_question},
                    timeout=60
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if not data.get("answer"):
                        st.warning("Received empty response from the server")
                    else:
                        # Add to chat history
                        chat_entry = {
                            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            'question': user_question,
                            'answer': data.get("answer"),
                            'sources': data.get("sources", [])
                        }
                        st.session_state.chat_history.append(chat_entry)
                        
                        # Display the new answer
                        st.subheader("Latest Answer")
                        st.write(data.get("answer"))
                        
                        if data.get("sources"):
                            with st.expander("View Sources"):
                                for source in data["sources"]:
                                    st.write(f"- {source}")
                        else:
                            st.info("No source documents found for this query")
                        
                        # Clear the input
                        st.experimental_rerun()
                            
                elif response.status_code >= 500:
                    st.error("Server error. Please try again later.")
                elif response.status_code == 400:
                    st.warning("Invalid query. Please rephrase your question.")
                else:
                    st.error(f"API error: {response.status_code} - {response.text}")
                    
            except requests.Timeout:
                st.error("Request timed out. Please try again.")
            except requests.ConnectionError:
                st.error("Could not connect to the server. Please check your internet connection.")
            except Exception as e:
                st.error(f"An unexpected error occurred: {str(e)}")
