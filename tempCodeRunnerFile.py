from pymongo import MongoClient

#pip install beautifulsoup4

client = MongoClient("mongodb://localhost:27017/")
db = client["amazon"]
collection = db["prices"]
