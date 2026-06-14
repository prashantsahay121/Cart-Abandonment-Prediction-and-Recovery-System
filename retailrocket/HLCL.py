import pandas as pd

# 1. Load the data
data = pd.read_csv('email_tracking_data.csv')

# 2. Preprocessing
# Convert Yes/No to binary 1/0
data['Email Opened (Yes/No)'] = data['Email Opened (Yes/No)'].map({'Yes': 1, 'No': 0}).fillna(0).astype(int)
data['Link Clicked (Yes/No)'] = data['Link Clicked (Yes/No)'].map({'Yes': 1, 'No': 0}).fillna(0).astype(int)

# Handle missing columns if they don't exist
for col in ['Number of Opens', 'Time to First Open (seconds)', 'Number of Clicks', 'Time on Page (seconds)']:
    if col not in data.columns:
        data[col] = 0
    else:
        data[col] = pd.to_numeric(data[col], errors='coerce').fillna(0)

# 3. Calculate Score (only if email opened)
def calculate_score(row):
    if row['Email Opened (Yes/No)'] == 0:
        return 0
    score = 1  # Base score for opening
    if row['Number of Opens'] > 2:
        score += 1
    if row['Link Clicked (Yes/No)'] == 1:
        score += 1
    if row['Time to First Open (seconds)'] < 60:
        score += 1
    if row['Number of Clicks'] > 1:
        score += 1
    if row['Time on Page (seconds)'] > 30:
        score += 1
    return score

data['Score'] = data.apply(calculate_score, axis=1)

# 4. Lead Classification
def classify_lead(score):
    if score >= 3:
        return 'Hot Lead'
    elif score >= 1:
        return 'Warm Lead'
    else:
        return 'Cold Lead'

data['Lead Status (Predicted)'] = data['Score'].apply(classify_lead)

# 5. Save Report
report = data[['Email ID', 'Number of Opens', 'Time to First Open (seconds)', 'Lead Status (Predicted)']]
report.to_csv('Advanced_Lead_Scoring_Report.csv', index=False)
print("✅ Report generated: 'Advanced_Lead_Scoring_Report.csv'")
