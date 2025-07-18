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

def initialize_pandasai():
    """Initialize PandasAI with API keys - only if not already initialized"""
    if st.session_state.get('initialized', False):
        return True
        
    try:
        llm = OpenAI(api_token=os.getenv("OPENAI_API_KEY"))
        pai.api_key.set(os.getenv("PANDASAI_API_KEY")) # type: ignore
        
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

def load_data():
    """Load multiple tables from the database - only if not already loaded"""
    if st.session_state.get('data_loaded', False) and st.session_state.get('dataframes', {}):
        print("Data already loaded. Returning cached dataframes.")
        return st.session_state.dataframes

    try:
        # Get list of tables from environment variable
        tables = os.getenv("DB_TABLE", "").split(",")
        tables = [table.strip() for table in tables if table.strip()]  # Remove whitespace and empty entries
        print(f"Tables to load: {tables}")

        dataframes = {}

        for table in tables:
            # Convert table name to lowercase and replace underscores with hyphens for dataset path
            dataset_path = f"noeticx/{table.lower().replace('_', '-')}"
            print(f"Processing table: {table}, dataset path: {dataset_path}")
            try:
                # Try to load the dataset
                print(f"Attempting to load dataset for table: {table}")
                df = pai.load(dataset_path)
                dataframes[table] = df
                print(f"Successfully loaded dataset for table: {table}")
            except Exception as load_error:
                # If loading fails, create the dataset
                print(f"Dataset for table {table} not found. Attempting to create it.")
                try:
                    df = pai.create(
                        path=dataset_path,
                        description=f"Data from {table} table",
                        source={
                            "type": "mysql",
                            "connection": {
                                "host": os.getenv("DB_HOST"),
                                "port": os.getenv("DB_PORT"),
                                "user": os.getenv("DB_USER"),
                                "password": os.getenv("DB_PASSWORD"),
                                "database": os.getenv("DB_NAME")
                            },
                            "table": table
                        }
                    )
                    dataframes[table] = df
                    print(f"Successfully created dataset for table: {table}")
                except Exception as create_error:
                    print(f"Failed to create dataset for table {table}: {str(create_error)}")
                    st.warning(f"Could not create dataset for table '{table}': {str(create_error)}")
                    continue

        if not dataframes:
            print("No tables could be loaded or created.")
            raise Exception("No tables could be loaded or created")

        st.session_state.dataframes = dataframes
        st.session_state.data_loaded = True
        print("All tables loaded successfully.")
        return dataframes

    except Exception as e:
        print(f"Error loading data: {str(e)}")
        st.error(f"Error loading data: {str(e)}")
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
    # Header
    st.title("Database Analytics Platform")
    st.markdown("Professional data analysis and insights generation")
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.markdown("### System Control Panel")
        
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
            st.markdown("### � Dataset Overview")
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
    
    # Load data if not already loaded
    if st.session_state.df is None:
        with st.spinner("Loading dataset..."):
            st.session_state.df = load_data()
            if st.session_state.df is not None:
                # Don't rerun after loading to preserve state
                pass
    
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
                # st.session_state.df is a dict of DataFrames, show the selected one
                if isinstance(st.session_state.df, dict) and st.session_state.df:
                    table_names = list(st.session_state.df.keys())
                    selected_table = st.selectbox("Select a table to preview:", table_names)
                    st.markdown(f"**Preview of table: {selected_table}**")
                    st.dataframe(st.session_state.df[selected_table].head(), use_container_width=True)
                else:
                    st.success("Dataset loaded and ready for analysis")
            except Exception as e:
                st.warning(f"Preview not available: {str(e)}")
    
    # Query interface
    st.markdown("---")
    
    # Query input
    st.markdown("### Data Query Interface")
    
    # Use a form to handle the input and submission
    with st.form("question_form", clear_on_submit=True):
        question = st.text_input(
            "Enter your data analysis query:",
            placeholder="e.g., Show me a chart of stock trends over time, Calculate total inventory value...",
            key="question_input"
        )
        
        send_button = st.form_submit_button("Execute Query", type="primary")
    
    # Process question
    if send_button and question:
        with st.spinner("Processing query..."):
            try:
                # Pass all loaded DataFrames to the chat function
                dataframes = list(st.session_state.dataframes.values())
                response = pai.chat(question, *dataframes)

                # Get the generated code
                generated_code = getattr(response, 'last_code_executed', 'No code available')

                # Save to database for future reference
                save_query_to_db(question, response, generated_code)

                # Add to current session chat history
                st.session_state.chat_history.insert(0, (question, response))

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
