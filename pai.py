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
df = pai.read_csv("data/drc_mv_cfm_stock_of_lmis_2025_06_24.csv")

# # Create the data layer
# companies = pai.create(
#   path="noeticx/drc-mv-cfm-stock-of-lmis",
#   df=df,
#   description="Stock data"
# )

# stock_data = pai.load("noeticx/drc-mv-cfm-stock-of-lmis")
# # stock_data.push()

# while True:
question = input("Ask a question about the data: ")
# if question.lower() in ["exit", "quit"]:
#     break

response = df.chat(question)
print("Response:", response.type)
