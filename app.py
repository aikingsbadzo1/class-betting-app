import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# --- CONFIGURATION ---
st.set_page_config(page_title="Class Betting App", page_icon="🎲")
st.title("🎲 Class Prediction League")

# --- 1. CONNECT TO DATABASE ---
# We use st.connection to grab data from Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

# Function to fetch data to ensure we always have the latest
def load_data():
    users_df = conn.read(worksheet="Users", usecols=[0, 1], ttl=0)
    events_df = conn.read(worksheet="Events", usecols=[0, 1, 2, 3], ttl=0)
    bets_df = conn.read(worksheet="Bets", ttl=0)
    return users_df, events_df, bets_df

users_df, events_df, bets_df = load_data()

# --- 2. SIDEBAR: LOGIN ---
st.sidebar.header("🔑 Login")
user_list = users_df["Username"].tolist()
current_user = st.sidebar.selectbox("Select your name", user_list)

# Get current user's balance
# We filter the dataframe to find the row where Username matches
user_row = users_df[users_df["Username"] == current_user].iloc[0]
current_balance = int(user_row["Balance"])

st.sidebar.metric("Your Balance", f"{current_balance} pts")

# --- 3. PLACE A BET ---
st.subheader("📅 Active Events")

# Filter for 'Open' events only
active_events = events_df[events_df["Status"] == "Open"]

if active_events.empty:
    st.info("No active events right now. Check back later!")
else:
    # selectbox to choose event
    selected_event_name = st.selectbox("Choose an Event to Bet On", active_events["EventName"])
    
    # Get options for that event
    event_data = active_events[active_events["EventName"] == selected_event_name].iloc[0]
    options = [event_data["Option1"], event_data["Option2"]]
    
    with st.form("bet_form"):
        col1, col2 = st.columns(2)
        with col1:
            prediction = st.radio("I predict...", options)
        with col2:
            wager = st.number_input("Wager Amount", min_value=10, max_value=current_balance, step=10)
        
        submitted = st.form_submit_button("Place Bet 🚀")
        
        if submitted:
            if wager > current_balance:
                st.error("You don't have enough points!")
            else:
                # 1. Update Balance in Users Data
                # We subtract the wager from the specific user in the dataframe
                users_df.loc[users_df["Username"] == current_user, "Balance"] -= wager
                
                # 2. Add New Bet to Bets Data
                new_bet = pd.DataFrame([{
                    "User": current_user,
                    "Event": selected_event_name,
                    "Prediction": prediction,
                    "Wager": wager,
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }])
                updated_bets = pd.concat([bets_df, new_bet], ignore_index=True)
                
                # 3. WRITE BACK TO GOOGLE SHEETS
                conn.update(worksheet="Users", data=users_df)
                conn.update(worksheet="Bets", data=updated_bets)
                
                st.success(f"Bet placed! {wager} points deducted.")
                st.rerun()

# --- 4. LEADERBOARD ---
st.divider()
st.subheader("🏆 Leaderboard")
# Sort users by balance
leaderboard = users_df.sort_values(by="Balance", ascending=False)
st.dataframe(leaderboard, hide_index=True, use_container_width=True)

# --- 5. RECENT ACTIVITY ---
with st.expander("See Recent Bets"):
    st.dataframe(bets_df.tail(10), hide_index=True)
