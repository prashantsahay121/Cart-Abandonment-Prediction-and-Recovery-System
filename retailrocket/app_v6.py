import streamlit as st
import pandas as pd
import pickle
import random
import time
from datetime import datetime, timedelta
import subprocess

# Load model
with open("xgboost_model.pkl", "rb") as f:
    model = pickle.load(f)

st.set_page_config(page_title="🧠 Cart Recovery – v6 (Hybrid Logic)", layout="centered")
st.title("🛒 Cart Abandonment Project")

# Reusable Summary Block
def show_recovery_summary(placeholder):
    try:
        total_offered = len(pd.read_csv("offered_users.csv"))
    except:
        total_offered = 0

    total_recovered = len(st.session_state.hot_leads_data)
    recovery_percentage = (total_recovered / total_offered) * 100 if total_offered > 0 else 0

    with placeholder.container():
        st.markdown("### 📈 Live Recovery Summary")
        st.metric(label="🎯 Recovery Rate", value=f"{recovery_percentage:.2f}%", delta=f"{total_recovered} users")

# Session state for hot leads
if 'hot_leads_data' not in st.session_state:
    st.session_state.hot_leads_data = pd.DataFrame()

uploaded = st.file_uploader("📄 Upload session CSV", type=["csv"])

if uploaded:
    uploaded_name = "uploaded_sessions.csv"
    with open(uploaded_name, "wb") as f:
        f.write(uploaded.getbuffer())
    st.success(f"✅ File saved locally as '{uploaded_name}'")

    df = pd.read_csv(uploaded_name)
    expected_cols = ['num_views', 'num_addtocart', 'num_transactions', 'unique_items', 'session_duration']

    if not all(col in df.columns for col in expected_cols):
        st.error(f"⚠️ Required columns: {expected_cols}")
    else:
        df['visitor_id'] = ['U' + str(1000 + i) for i in range(len(df))]
        df['session_time'] = [datetime.now() - timedelta(minutes=random.randint(5, 120)) for _ in range(len(df))]
        df['abandoned'] = model.predict(df[expected_cols])
        abandoners = df[df['abandoned'] == 1].copy().reset_index(drop=True)

        st.success("✅ Prediction complete!")
        st.markdown(f"👥 Total Sessions: **{len(df)}**")
        st.markdown(f"❌ Predicted Abandoners: **{len(abandoners)}**")

        st.subheader("🔍 Predicted Abandoners (Model Output)")
        if 'Email' not in abandoners.columns:
            abandoners['Email'] = ['user'+str(i)+'@example.com' for i in abandoners.index]
        st.dataframe(abandoners[['visitor_id', 'session_time', 'Email'] + expected_cols])

        st.subheader("🏱 Offer Strategy")
        offer_list = ['Reminder Email', 'Free Shipping', '10% Discount', '20% + Loyalty Points']
        selected_offer = st.selectbox("Choose Offer", ["-- Select Offer --"] + offer_list)

        send_to_all = st.checkbox("📬 Send Offer to ALL Abandoners", value=False)

        if not send_to_all:
            offer_percent = st.slider("📦 % of abandoners to send offer", 0, 100, 30)
        else:
            offer_percent = 100

        avg_order = 1200
        profit_per_order = 200

        offer_count = int((offer_percent / 100) * len(abandoners))

        if selected_offer != "-- Select Offer --" and offer_count > 0:
            if send_to_all:
                offered = abandoners.copy()
            else:
                offered = abandoners.sample(n=offer_count, random_state=42).copy()

            offered.reset_index(drop=True, inplace=True)

            def get_recovery_rate(row, offer_type):
                base = 0.1
                if row['num_addtocart'] >= 2:
                    base += 0.15
                if row['session_duration'] > 600:
                    base += 0.10
                if row['unique_items'] >= 3:
                    base += 0.10
                offer_weight = {
                    'Reminder Email': 0.0,
                    'Free Shipping': 0.05,
                    '10% Discount': 0.15,
                    '20% + Loyalty Points': 0.25
                }
                base += offer_weight.get(offer_type, 0)
                return min(base, 0.9)

            recovered = []
            revenue = []
            profit = []
            message = []
            recovery_rate_list = []

            for _, row in offered.iterrows():
                rate = get_recovery_rate(row, selected_offer)
                recovery_rate_list.append(f"{int(rate * 100)}%")
                if random.random() < rate:
                    recovered.append("✅ Recovered")
                    revenue.append(avg_order)
                    profit.append(profit_per_order)
                    message.append(f"🌟 {selected_offer} sent → User clicked & purchased.")
                else:
                    recovered.append("❌ No Response")
                    revenue.append(0)
                    profit.append(0)
                    message.append(f"📬 {selected_offer} sent → User ignored the offer.")

            offered['offer_sent'] = selected_offer
            offered['recovery_rate'] = recovery_rate_list
            offered['recovered'] = recovered
            offered['revenue'] = revenue
            offered['profit'] = profit
            offered['message'] = message

            # ✅ Correct Email assignment
            offered['Email'] = abandoners.loc[offered.index, 'Email'].values

            offered_csv_path = "offered_users.csv"
            offered.to_csv(offered_csv_path, index=False)
            st.success(f"📁 Saved offered users to '{offered_csv_path}'")

            template_map = {
                'Reminder Email': 'reminder',
                'Free Shipping': 'free_shipping',
                '10% Discount': 'discount10',
                '20% + Loyalty Points': 'loyalty20'
            }
            template_key = template_map.get(selected_offer)

            st.markdown("🚀 Sending emails using selected template...")
            try:
                result = subprocess.run(
                    ["python", "send_email.py", offered_csv_path, template_key],
                    capture_output=True, text=True
                )
                st.code(result.stdout + result.stderr)
                st.success("✅ Emails sent successfully via send_email.py")
            except Exception as e:
                st.error(f"❌ Failed to run send_email.py: {e}")

            # Monitor Section
            st.markdown("---")
            st.subheader("🔁 Live Hot Lead Recovery Monitor (Every 5 sec)")
            monitor = st.checkbox("🟢 Start Monitoring (uncheck to stop)", value=False)

            data_placeholder = st.empty()
            summary_placeholder = st.empty()

            if monitor:
                st.info("📡 Monitoring is running... Press Stop to halt.")
                while monitor:
                    time.sleep(5)
                    try:
                        subprocess.run(["python", "HLCL.py"], capture_output=True, text=True)
                        hlcl_data = pd.read_csv("Advanced_Lead_Scoring_Report.csv")
                        hot_emails = hlcl_data[hlcl_data['Lead Status (Predicted)'] == 'Hot Lead']['Email ID'].tolist()
                        offered_fresh = pd.read_csv("offered_users.csv")
                        hot_offered = offered_fresh[offered_fresh['Email'].isin(hot_emails)].copy()

                        hot_offered['recovered'] = "✅ Recovered"
                        hot_offered['message'] = "🔥 Hot Lead – Recovered (Live update)"
                        hot_offered['revenue'] = avg_order
                        hot_offered['profit'] = profit_per_order

                        st.session_state.hot_leads_data = pd.concat(
                            [st.session_state.hot_leads_data, hot_offered]
                        ).drop_duplicates(subset='Email')

                        data_placeholder.dataframe(
                            st.session_state.hot_leads_data[['visitor_id', 'session_time', 'Email', 'offer_sent',
                                                             'recovery_rate', 'recovered', 'revenue', 'profit', 'message']]
                        )

                        st.session_state.hot_leads_data.to_csv("hot_leads_only.csv", index=False)

                        show_recovery_summary(summary_placeholder)

                    except Exception as e:
                        st.error(f"❌ Error in live HLCL update: {e}")
                        break
            else:
                if not st.session_state.hot_leads_data.empty:
                    st.success("📋 Previously Collected Hot Leads:")
                    data_placeholder.dataframe(
                        st.session_state.hot_leads_data[['visitor_id', 'session_time', 'Email', 'offer_sent',
                                                         'recovery_rate', 'recovered', 'revenue', 'profit', 'message']]
                    )
                    show_recovery_summary(summary_placeholder)
                else:
                    st.info("ℹ️ No hot leads collected yet. Start monitoring to begin.")

            st.markdown("### 📥 Download Final Hot Leads")
            if not st.session_state.hot_leads_data.empty:
                st.download_button("⬇️ Download Only Hot Leads",
                                   st.session_state.hot_leads_data.to_csv(index=False),
                                   file_name="hot_leads_only.csv")

            st.markdown("### 📥 Full Recovery Data")
            with open("offered_users.csv", "rb") as f:
                st.download_button("⬇️ Download All Offered Users", f, file_name="all_offered_users.csv")
        else:
            st.warning("⚠️ Please select a valid offer and make sure at least one user is eligible.")
            st.write(f"📊 Debug Info: Offer Selected: `{selected_offer}`, Offer Count: `{offer_count}`")
