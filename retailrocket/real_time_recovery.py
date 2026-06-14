import pandas as pd
import pickle

# ✅ Load model
with open("xgboost_model.pkl", "rb") as f:
    model = pickle.load(f)

# ✅ Load session data
df = pd.read_csv("test_sessions.csv")

# ✅ Load visitor-email mapping
mapping_df = pd.read_csv("user_mapping.csv")

# ✅ Predict abandonment
features = ['num_views', 'num_addtocart', 'num_transactions', 'unique_items', 'session_duration']
df['abandoned'] = model.predict(df[features])

# ✅ Match email for each abandoner
for index, row in df.iterrows():
    if row['abandoned'] == 1:
        visitor_id = row['visitor_id']
        email_row = mapping_df[mapping_df['visitor_id'] == visitor_id]
        
        if not email_row.empty:
            email = email_row['email'].values[0]
            print(f"🛑 Abandoner Detected: {visitor_id} → 📧 {email}")
        else:
            print(f"❌ Email not found for {visitor_id}")
