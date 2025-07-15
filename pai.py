import pandasai as pai
from pandasai_openai import OpenAI
import os
from dotenv import load_dotenv, dotenv_values 


load_dotenv() 
llm = OpenAI(api_token=os.getenv("OPENAI_API_KEY"))
pai.api_key.set(os.getenv("PANDASAI_API_KEY"))
# Set your OpenAI API key
pai.config.set({"llm": llm,
                "verbose": True,
                "save_logs": True,
                })

# Load your data
df = pai.create(
    path="noeticx/mysql-dataset",
    description="monthly reports submitted from all facilities of DRC Ministry of Health",
    source={
        "type": "mysql",
        "connection": {
            "host": "localhost",
            "port": 3306,
            "user": "dataviewer",
            "password": "76d48392_6hM43224P_32",
            "database": "infomedrdcnew_db"
        },
        "table": "mv_cfm_stock"
    }
)

# while True:
question = input("Ask a question about the data: ")
# if question.lower() in ["exit", "quit"]:
#     break

response = df.chat(question)
print("Response:", response.type)
