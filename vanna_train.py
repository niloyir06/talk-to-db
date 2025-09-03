from vanna.openai import OpenAI_Chat
from vanna.chromadb import ChromaDB_VectorStore
import os
from dotenv import load_dotenv
import re


# Load environment variables
load_dotenv()

INPUT_TXT = "infomed_questions_v1.txt"


def parse_q_sql_blocks(text: str):
    """
    Parses blocks labeled with 'question:' and 'sql:' (case-insensitive).
    - Allows multi-line question and SQL.
    - SQL is everything up to the next 'question:' or EOF.
    """
    # Normalize newlines
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    entries = []
    # Find each 'question:' anchor
    for qm in re.finditer(r'(?im)^question:\s*', text):
        q_start = qm.end()

        # The 'sql:' that belongs to this question
        sm = re.search(r'(?im)^sql:\s*', text[q_start:])
        if not sm:
            continue  # no sql for this question; skip

        s_abs = q_start + sm.start()
        s_start = q_start + sm.end()

        # Question is everything between 'question:' and 'sql:'
        question = text[q_start:s_abs].strip()

        # SQL ends at the next 'question:' or EOF (blank lines inside SQL are allowed)
        next_qm = re.search(r'(?im)^question:\s*', text[s_start:])
        if next_qm:
            s_end = s_start + next_qm.start()
        else:
            s_end = len(text)

        sql = text[s_start:s_end].rstrip()

        if question and sql:
            entries.append((question, sql))

    return entries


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


### Need to run only once to create the initial vector store

df_information_schema = vn.run_sql("SELECT * FROM INFORMATION_SCHEMA.COLUMNS where TABLE_SCHEMA='infomedrdcnew_db'")
plan = vn.get_training_plan_generic(df_information_schema)
vn.train(plan=plan)
vn.train(ddl="""CREATE TABLE `mv_cfm_stock` (
  `Id` bigint NOT NULL AUTO_INCREMENT,
  `CFMStockId` int NOT NULL,
  `Year` varchar(10) NOT NULL,
  `MonthName` varchar(25) NOT NULL,
  `ProvinceName` varchar(255) NOT NULL,
  `BCZName` varchar(100) NOT NULL,
  `FacilityName` varchar(200) NOT NULL,
  `FacilityLevel` varchar(50) NOT NULL,
  `FacilityType` varchar(50) NOT NULL,
  `ProductGroup` varchar(100) NOT NULL,
  `ProductCode` varchar(100) NOT NULL,
  `ProductName` varchar(150) NOT NULL,
  `UnitName` varchar(100) NOT NULL,
  `OpeningStock` int DEFAULT NULL,
  `ReceiveQty` int DEFAULT NULL,
  `DispenseQty` int DEFAULT NULL,
  `QtyAdministrees` int DEFAULT NULL,
  `QtyLoss` int DEFAULT NULL,
  `LossRate` decimal(12,1) DEFAULT NULL,
  `PerteQty` int DEFAULT NULL,
  `AdjustQty` int DEFAULT NULL,
  `StockoutDays` int DEFAULT NULL,
  `ClosingStock` int DEFAULT NULL,
  `AMC` int DEFAULT NULL,
  `AdjustAMC` int DEFAULT NULL,
  `MOS` float(12,1) DEFAULT NULL,
  `StockMax` int DEFAULT NULL,
  `OrderQty` int DEFAULT NULL,
  `Observation` varchar(100) DEFAULT NULL,
  `Price` float(12,2) DEFAULT NULL,
  `MosTypeName` varchar(50) DEFAULT NULL,
  `ColorCode` varchar(20) DEFAULT NULL,
  `IconMos` varchar(50) DEFAULT NULL,
  `Latitude` varchar(50) DEFAULT NULL,
  `Longitude` varchar(50) DEFAULT NULL,
  `ReportedDate` date NOT NULL,
  `Supplier` varchar(200) DEFAULT NULL,
  `FacilityId` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`Id`),
  KEY `CFMStockId` (`CFMStockId`),
  KEY `UK_MV_CFM_Stock_YM` (`Year`,`MonthName`),
  KEY `Idx_ProductGroup` (`ProductGroup`),
  KEY `idx_mv_cfm_facilityid` (`FacilityId`)
) ENGINE=InnoDB AUTO_INCREMENT=254183108 DEFAULT CHARSET=utf8mb3;""")

with open(INPUT_TXT, "r", encoding="utf-8") as f:
    text = f.read()

pairs = parse_q_sql_blocks(text)
print(f"Found {len(pairs)} pairs")

for i, (q, s) in enumerate(pairs, start=1):
    # Call your training function
    vn.train(question=q, sql=s)  # noqa: F821  (make sure vn is imported)
    print(f"Trained on pair #{i}")