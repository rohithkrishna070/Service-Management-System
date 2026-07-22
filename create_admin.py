from werkzeug.security import generate_password_hash
import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()

db = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    passwd=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME")
)

cursor = db.cursor()

username = input("Enter admin username: ")
password = input("Enter admin password: ")

hashed = generate_password_hash(password)

cursor.execute(
    "INSERT INTO users(username,password,role) VALUES(%s,%s,%s)",
    (username, hashed, "admin")
)

db.commit()

print("Admin created successfully!")

db.close()