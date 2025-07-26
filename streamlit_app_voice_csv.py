import streamlit as st
import pandasai as pai
from pandasai_openai import OpenAI
import os
from dotenv import load_dotenv
import sqlite3
import json
from datetime import datetime
import pandas as pd



# Load environment variables
load_dotenv()

# Function to get available CSV files
def get_available_csv_files():
    """Get list of CSV files from the data folder"""
    data_folder = "data"
    try:
        if os.path.exists(data_folder):
            files = [f for f in os.listdir(data_folder) if f.endswith('.csv')]
            return sorted(files)  # Sort alphabetically
        return []
    except Exception as e:
        st.error(f"Error reading data folder: {e}")
        return []

# Configure the page
st.set_page_config(
    page_title="Database Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'df' not in st.session_state:
    st.session_state.df = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'initialized' not in st.session_state:
    st.session_state.initialized = False
if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False
if 'selected_csv' not in st.session_state:
    # Get available CSV files and select the first one by default
    available_files = get_available_csv_files()
    st.session_state.selected_csv = available_files[0] if available_files else None
if 'user_id' not in st.session_state:
    # Try to get user_id from URL parameters first (for persistence across reloads)
    user_id_from_url = st.query_params.get('user_id', None)
    if user_id_from_url:
        st.session_state.user_id = user_id_from_url
    else:
        # Generate a new unique user ID and add it to URL
        import uuid
        new_user_id = str(uuid.uuid4())[:8]
        st.session_state.user_id = new_user_id
        # Update URL to include user_id for reload persistence
        st.query_params['user_id'] = new_user_id

# Database functions
def init_database():
    """Initialize SQLite database for storing query history"""
    conn = sqlite3.connect('query_history.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS query_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            query TEXT NOT NULL,
            response_type TEXT NOT NULL,
            response_data TEXT,  -- JSON or string data
            generated_code TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def save_query_to_db(query, response, generated_code):
    """Save a query and its response to the database"""
    try:
        conn = sqlite3.connect('query_history.db')
        cursor = conn.cursor()
        
        # Process response based on type
        if hasattr(response, 'type') and hasattr(response, 'value'):
            response_type = response.type
            response_value = response.value
            
            if response_type == "dataframe":
                # Convert DataFrame to JSON for storage
                response_data = response_value.to_json(orient='records')
            elif response_type == "chart":
                # Store chart path in response_data
                response_data = str(response_value)
            else:
                # String, number, or other types
                response_data = str(response_value)
        else:
            response_type = "unknown"
            response_data = str(response)
            
        cursor.execute('''
            INSERT INTO query_history 
            (user_id, timestamp, query, response_type, response_data, generated_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            st.session_state.user_id,
            datetime.now().isoformat(),
            query,
            response_type,
            response_data,
            generated_code
        ))
        
        conn.commit()
        conn.close()
        return True
        
    except Exception as e:
        st.error(f"Error saving to database: {e}")
        return False

# Initialize database on startup
init_database()

# Load Whisper model on startup
from faster_whisper import WhisperModel

@st.cache_resource
def load_faster_whisper_model():
    """Load Faster Whisper model with caching"""
    try:
        # Use base model for good balance of speed and accuracy
        # Options: tiny, base, small, medium, large-v2, large-v3
        model = WhisperModel("base", device="cpu", compute_type="int8")
        return model
    except Exception as e:
        st.error(f"Error loading Faster Whisper model: {e}")
        return None

# Load the model at startup
whisper_model = load_faster_whisper_model()

def transcribe_audio():
    """Callback function for audio input changes"""
    try:
        audio_data = st.session_state.get('audio_input')
        if audio_data is not None and whisper_model is not None:
            # Transcribe with faster-whisper directly from the file-like object
            segments, info = whisper_model.transcribe(audio_data, beam_size=5)
            transcript = " ".join(segment.text for segment in segments).strip()
            
            if transcript:
                st.session_state.voice_transcript = transcript
            else:
                st.warning("No speech detected in the audio.")
        elif audio_data is not None and whisper_model is None:
            st.error("Whisper model not loaded. Please restart the application.")
    except Exception as e:
        st.error(f"Transcription failed: {e}")

def initialize_pandasai():
    """Initialize PandasAI with API keys - only if not already initialized"""
    if st.session_state.get('initialized', False):
        return True
        
    try:
        llm = OpenAI(api_token=os.getenv("OPENAI_API_KEY"))
        pai.api_key.set(os.getenv("PANDASAI_API_KEY"))
        
        pai.config.set({
            "llm": llm,
            "verbose": True,
            "save_logs": True,
        })
        st.session_state.initialized = True
        return True
    except Exception as e:
        st.error(f"Error initializing PandasAI: {str(e)}")
        return False

@st.cache_data(persist="disk")
def load_data(file_name):
    """Load the selected CSV data with caching based on file name"""
    if not file_name:
        st.error("No CSV file selected")
        return None
        
    try:
        file_path = f"data/{file_name}"
        df = pai.read_csv(file_path)
        return df
    
    except Exception as e:
        st.error(f"Error loading data from {file_name}: {str(e)}")
        return None

def display_response(response):
    """Display the response based on its type"""
    if hasattr(response, 'type') and hasattr(response, 'value'):
        response_type = response.type
        response_value = response.value
        
        # Create a nice info box for response type
        col1, col2 = st.columns([1, 4])
        with col1:
            if response_type == "dataframe":
                st.info("Data Table")
            elif response_type == "chart":
                st.info("Visualization")
            elif response_type == "string":
                st.info("Text Response")
            elif response_type == "number":
                st.info("Numeric Result")
            else:
                st.info(f"{response_type.title()}")
        
        with col2:
            if response_type == "dataframe":
                st.dataframe(response_value, use_container_width=True)
            elif response_type == "chart":
                try:
                    # Response value should be the path to the plot
                    if os.path.exists(response_value):
                        st.image(response_value, caption="Generated Visualization", use_container_width=True)
                        with st.expander("View Details"):
                            st.caption(f"File path: `{response_value}`")
                    else:
                        st.error("Visualization file not found: " + str(response_value))
                except Exception as e:
                    st.error("Error displaying visualization: " + str(e))
                    st.code(f"Debug info: {response_value}")
            elif response_type in ["string", "number"]:
                if response_type == "number":
                    # Display numbers in a nice metric format
                    st.metric("Result", response_value)
                else:
                    st.markdown(f"**Answer:** {response_value}")
            else:
                st.write(response_value)
    else:
        # Fallback for different response formats
        st.write(response)

# Main app
def main():
    # Check if any CSV files are available
    if not st.session_state.get('selected_csv'):
        available_files = get_available_csv_files()
        if not available_files:
            st.error("No CSV files found in the data folder. Please add CSV files to the 'data' directory.")
            st.stop()
        else:
            st.session_state.selected_csv = available_files[0]
    
    # Header
    st.title("Database Analytics Platform")
    st.markdown("Professional data analysis and insights generation")
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.markdown("### System Control Panel")

        # CSV File Selection
        st.markdown("### 📁 Data Source")
        available_files = get_available_csv_files()

        if available_files:
            selected_file = st.selectbox(
                "Select CSV file:",
                options=available_files,
                index=available_files.index(st.session_state.selected_csv) if st.session_state.selected_csv in available_files else 0,
                help="Choose a CSV file from the data folder to analyze"
            )

            # Check if file selection changed
            if selected_file != st.session_state.selected_csv:
                st.session_state.selected_csv = selected_file
                # Reset data loading state to force reload
                st.session_state.data_loaded = False
                st.session_state.df = None
                st.session_state.current_loaded_file = None
                st.session_state.chat_history = []  # Clear chat history for new dataset
                st.rerun()

            st.success(f"✓ Selected: {selected_file}")
        else:
            st.error("No CSV files found in data folder")
            st.stop()
        
        st.markdown("---")
        
        # User session info
        with st.expander("User Session", expanded=False):
            st.info(f"Session ID: {st.session_state.user_id}")
            
            # Optional: Allow user to set custom identifier
            custom_id = st.text_input("Custom User ID (optional):", 
                                    placeholder="Enter your name or ID",
                                    help="This will be used to identify your queries in the database")
            if custom_id and custom_id != st.session_state.user_id:
                st.session_state.user_id = custom_id
                st.query_params['user_id'] = custom_id
                st.rerun()
        
        # Status indicators
        if st.session_state.get('initialized', False):
            st.success("✓ System Operational")
        else:
            st.warning("⚬ System Initializing")
        
        if st.session_state.df is not None:
            st.success("✓ Dataset Loaded")
            
            # Dataset stats
            st.markdown("### 📊 Dataset Overview")
            st.info(f"Current file: {st.session_state.get('current_loaded_file', 'Unknown')}")
            try:
                if hasattr(st.session_state.df, 'shape'):
                    rows, cols = st.session_state.df.shape
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Records", f"{rows:,}")
                    with col2:
                        st.metric("Fields", cols)
            except:
                st.info("Dataset successfully loaded")
        
        st.markdown("---")
        
        # Chat history count
        chat_count = len(st.session_state.chat_history)
        st.metric("Query History", chat_count)
    
    # Main content area
    # Initialize PandasAI (only once)
    if not st.session_state.get('initialized', False):
        with st.spinner("Initializing system..."):
            if initialize_pandasai():
                # Don't rerun after initialization to preserve state
                pass
            else:
                st.stop()
    
    # Load data if not already loaded or if file changed
    if (st.session_state.df is None or 
        st.session_state.get('current_loaded_file') != st.session_state.get('selected_csv')):
        with st.spinner("Loading dataset..."):
            st.session_state.df = load_data(st.session_state.selected_csv)
            if st.session_state.df is not None:
                st.session_state.data_loaded = True
                st.session_state.current_loaded_file = st.session_state.selected_csv
    
    if st.session_state.df is None:
        st.error("Failed to load dataset. Please verify the data file path and try again.")
        st.stop()
    
    # Dataset preview
    if st.session_state.df is not None:
        with st.expander("Dataset Preview", expanded=False):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown("**Sample data (first 5 records):**")
            with col2:
                if st.button("Refresh Preview"):
                    # Only refresh the preview, don't reload everything
                    pass
            
            try:
                if hasattr(st.session_state.df, 'head'):
                    st.dataframe(st.session_state.df.head(), use_container_width=True)
                else:
                    st.success("Dataset loaded and ready for analysis")
            except Exception as e:
                st.warning(f"Preview not available: {str(e)}")
    
    # Query interface
    st.markdown("---")
    
    # Query input
    st.markdown("### Data Query Interface")

    # State for voice transcription
    if 'voice_transcript' not in st.session_state:
        st.session_state.voice_transcript = ""

    col1, col2 = st.columns([4,1])
    with col1:
        with st.form("question_form", clear_on_submit=True):
            question = st.text_input(
                "Enter your data analysis query:",
                value=st.session_state.voice_transcript,
                placeholder="e.g., Show me a chart of stock trends over time, Calculate total inventory value...",
                key="question_input"
            )
            send_button = st.form_submit_button("Execute Query", type="primary")
    with col2:
        st.markdown("**Or use your voice:**")
        
        # Audio input with callback-based transcription
        audio_data = st.audio_input(
            "Record your query", 
            key="audio_input",
            on_change=transcribe_audio
        )
        
        if audio_data is not None:
            st.audio(audio_data, format="audio/wav")

    # Process question
    if send_button and question:
        with st.spinner("Processing query..."):
            try:
                response = st.session_state.df.chat(question)
                # Get the generated code
                generated_code = getattr(response, 'last_code_executed', 'No code available')
                # Save to database for future reference
                save_query_to_db(question, response, generated_code)
                # Add to current session chat history
                st.session_state.chat_history.insert(0, (question, response))
                # Clear transcript after successful query
                st.session_state.voice_transcript = ""
            except Exception as e:
                st.error("Error processing query: " + str(e))
    
    # Display query history
    if st.session_state.chat_history:
        st.markdown("---")
        st.markdown("### Query History")
        
        # Show latest first
        for i, (q, r) in enumerate(st.session_state.chat_history):
            with st.container():
                # User question
                st.markdown(f"**Query:** {q}")
                
                # AI response
                st.markdown("**Result:**")
                display_response(r)
                
                if i < len(st.session_state.chat_history) - 1:
                    st.markdown("---")
    else:
        st.markdown("### Welcome to Database Analytics Platform")
        st.info("Enter a query above to begin analyzing your data. You can ask for visualizations, calculations, summaries, and more.")

if __name__ == "__main__":
    main()
