import os
import pandas as pd
import ast
from pymongo import MongoClient
import gridfs
from dotenv import load_dotenv
from PIL import Image
import io

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "backend", ".env"), override=True)

# MongoDB connection
client = MongoClient(os.getenv("MONGODB_URI"))
db = client[os.getenv("DB_NAME", "fashion_recommend")]
fs = gridfs.GridFS(db)
products_col = db["products"]

# Load CSV
df = pd.read_csv("Fashion_Dataset_Cleaned.csv")

# Clean and prepare data
df = df.reset_index(drop=True)
# Parse p_attributes from string to dict
df["p_attributes"] = df["p_attributes"].apply(lambda x: ast.literal_eval(x) if pd.notna(x) else {})

# Image folder path
image_base = r"D:\Games\clothing_recommendation\Images\Images"

for idx, row in df.iterrows():
    if idx >= 500:
        break
    # Prepare product document without image yet
    product = {
        "p_id": row["p_id"],
        "name": row["name"],
        "description": row.get("description", ""),
        "brand": row.get("brand", ""),
        "colour": row.get("colour", ""),
        "price": float(row["price"]) if pd.notna(row["price"]) else 0.0,
        "ratingCount": int(row["ratingCount"]) if pd.notna(row["ratingCount"]) else 0,
        "avg_rating": float(row["avg_rating"]) if pd.notna(row["avg_rating"]) else 0.0,
        "p_attributes": row["p_attributes"],
        "feature_index": idx  # critical for later lookup
    }

    # Handle image
    img_path = row["local_img_path"]
    full_path = os.path.join(image_base, os.path.basename(img_path))  # adjust if path is relative
    if os.path.exists(full_path):
        with open(full_path, "rb") as f:
            image_data = f.read()
        # Store in GridFS
        file_id = fs.put(image_data, filename=os.path.basename(full_path), contentType="image/jpeg")
        product["image_id"] = file_id
    else:
        print(f"Image not found: {full_path}")

    # Insert product (upsert by p_id)
    products_col.update_one({"p_id": row["p_id"]}, {"$set": product}, upsert=True)

print("Data loaded successfully.")