from sqlalchemy import create_engine
import json

with open('/database.json', 'r', encoding='utf-8') as f:
    db_config = json.load(f)

db_host = db_config["host"]
db_user = db_config["user"]
db_password = db_config["password"]

engine = create_engine(f"postgresql+psycopg2://{db_user}:{db_password}@localhost")

