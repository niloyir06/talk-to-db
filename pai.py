import pandasai as pai
import os
from dotenv import load_dotenv, dotenv_values 


load_dotenv() 
print(os.getenv("PANDASAI_API_KEY"))


# Load your data
# df = pai.read_csv("data/drc_mv_cfm_stock_of_lmis_2025_06_24.csv")

# Create the data layer
# companies = pai.create(
#   path="noeticx/drc-mv-cfm-stock-of-lmis",
#   df=df,
#   description="Stock data"
# )

# stock_data = pai.load("noeticx/drc-mv-cfm-stock-of-lmis")
# stock_data.push()
