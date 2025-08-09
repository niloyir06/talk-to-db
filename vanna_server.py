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

vn = MyVanna(config={'api_key': os.getenv("OPENAI_API_KEY"), 'model': 'gpt-4o'})

vn.connect_to_mysql(host='159.223.42.140', dbname='Northwind', user='dataviewer', password='76d48392_6hM43224P_32', port=3306)


### Need to run only once to create the vector store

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

from vanna.flask import VannaFlaskApp
app = VannaFlaskApp(vn)
app.run()