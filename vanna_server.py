from vanna.openai import OpenAI_Chat
from vanna.chromadb import ChromaDB_VectorStore
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class MyVanna(ChromaDB_VectorStore, OpenAI_Chat):
    def __init__(self, config=None):
        ChromaDB_VectorStore.__init__(self, config=config)
        OpenAI_Chat.__init__(self, config=config)

vn = MyVanna(config={'api_key': os.getenv("OPENAI_API_KEY"),
                     'model': 'gpt-4o'}
                     )

vn.connect_to_mysql(host=os.getenv("DB_HOST"), 
                    dbname=os.getenv("DB_NAME"), 
                    user=os.getenv("DB_USER"), 
                    password=os.getenv("DB_PASSWORD"), 
                    port=int(os.getenv("DB_PORT")),
                    )



from vanna.flask import VannaFlaskApp
app = VannaFlaskApp(vn)
app.run()