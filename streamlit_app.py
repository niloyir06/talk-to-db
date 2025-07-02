import streamlit as st
import pandasai as pai
from pandasai_openai import OpenAI
import os
from dotenv import load_dotenv
import pandas as pd
from PIL import Image


# Load environment variables
load_dotenv()

# Configure the page
st.set_page_config(
    page_title="Chat with Database",
    page_icon="💬",
    layout="wide"
)

# Initialize session state
if 'df' not in st.session_state:
    st.session_state.df = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def initialize_pandasai():
    """Initialize PandasAI with API keys"""
    try:
        llm = OpenAI(api_token=os.getenv("OPENAI_API_KEY"))
        pai.api_key.set(os.getenv("PANDASAI_API_KEY"))
        
        pai.config.set({
            "llm": llm,
            "verbose": True,
            "save_logs": True,
        })
        return True
    except Exception as e:
        st.error(f"Error initializing PandasAI: {str(e)}")
        return False

def load_data():
    """Load the CSV data"""
    try:
        df = pai.read_csv("data/drc_mv_cfm_stock_of_lmis_2025_06_24.csv")
        return df
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None

def display_response(response):
    """Display the response based on its type"""
    if hasattr(response, 'type') and hasattr(response, 'value'):
        response_type = response.type
        response_value = response.value
        
        st.write(f"**Response Type:** {response_type}")
        
        if response_type == "dataframe":
            st.dataframe(response_value)
        elif response_type == "chart":
            try:
                # Response value should be the path to the plot
                if os.path.exists(response_value):
                    # image = Image.open(response_value)
                    st.image(response_value, caption="Generated Plot")
                else:
                    st.error(f"Plot file not found: {response_value}")
            except Exception as e:
                st.error(f"Error displaying plot: {str(e)}")
        elif response_type in ["string", "number"]:
            st.write(response_value)
        else:
            st.write(response_value)
    else:
        # Fallback for different response formats
        st.write(response)

# Main app
def main():
    st.title("💬 Chat with Database")
    st.markdown("Ask questions about your data using natural language!")
    
    # Initialize PandasAI
    if not initialize_pandasai():
        st.stop()
    
    # Load data if not already loaded
    if st.session_state.df is None:
        with st.spinner("Loading data..."):
            st.session_state.df = load_data()
    
    if st.session_state.df is None:
        st.error("Failed to load data. Please check your data file and try again.")
        st.stop()
    
    # Display data info
    with st.expander("📊 Dataset Information"):
        st.write(f"**Shape:** {st.session_state.df.shape}")
        st.write("**First 5 rows:**")
        # Convert to pandas DataFrame for display if needed
        if hasattr(st.session_state.df, 'head'):
            st.dataframe(st.session_state.df.head())
        else:
            st.write("Data loaded successfully")
    
    # Chat interface
    st.markdown("---")
    st.subheader("🤖 Chat Interface")
    
    # Display chat history
    for i, (question, response) in enumerate(st.session_state.chat_history):
        with st.container():
            st.markdown(f"**You:** {question}")
            with st.container():
                st.markdown("**AI:**")
                display_response(response)
            st.markdown("---")
    
    # Input for new question
    question = st.text_input("Ask a question about the data:", placeholder="e.g., What is the total stock value?")
    
    if st.button("Send", type="primary") and question:
        with st.spinner("Processing your question..."):
            try:
                response = st.session_state.df.chat(question)
                
                # Add to chat history
                st.session_state.chat_history.append((question, response))
                
                # Display the latest response
                st.markdown("**AI:**")
                display_response(response)
                
                # Rerun to update the chat history display
                st.rerun()
                
            except Exception as e:
                st.error(f"Error processing question: {str(e)}")
    
    # Clear chat history button
    if st.button("Clear Chat History"):
        st.session_state.chat_history = []
        st.rerun()

if __name__ == "__main__":
    main()
