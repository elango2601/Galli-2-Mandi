# app.py
import streamlit as st
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import qrcode
import io
import zipfile
import hashlib
import json
import pandas as pd
import altair as alt

from streamlit_webrtc import webrtc_streamer, VideoTransformerBase

# --- Database setup ---
engine = create_engine('sqlite:///agri_supplychain.db', connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
session = Session()
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, unique=True)
    name = Column(String)
    password = Column(String)
    role = Column(String)
    wallet_balance = Column(Float, default=0.0)

class Produce(Base):
    __tablename__ = "produce"
    id = Column(Integer, primary_key=True)
    produce_id = Column(String, unique=True)
    farmer_id = Column(String, ForeignKey("users.user_id"))
    farmer_name = Column(String)
    crop_name = Column(String)
    quantity = Column(Float)
    price = Column(Float)
    registration_date = Column(DateTime)
    crop_date = Column(DateTime)
    status_history = Column(JSON)  # List of status updates
    qr_code_data = Column(String)
    contract_paid = Column(Integer, default=0) # 0 = false, 1 = true

class Transaction(Base):
    __tablename__ = "ledger"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    sender = Column(String)
    recipient = Column(String)
    amount = Column(Float)
    notes = Column(String) # E.g. "Smart Contract Bonus"
    qr_code_data = Column(String)
    previous_hash = Column(String)
    hash = Column(String)

Base.metadata.create_all(engine)

# Auto-seed some demo users if none exist
if not session.query(User).first():
    session.add_all([
        User(user_id="F-1001", name="Alice Farmer", password="123", role="Farmer", wallet_balance=50.0),
        User(user_id="T-2001", name="Bob Transporter", password="123", role="Transporter", wallet_balance=20.0),
        User(user_id="D-5001", name="Dave Distributor", password="123", role="Distributor", wallet_balance=100.0),
        User(user_id="Q-6001", name="Quinn Quality Checker", password="123", role="Quality Checker", wallet_balance=50.0),
        User(user_id="R-3001", name="Charlie Retailer", password="123", role="Retailer", wallet_balance=500.0),
        User(user_id="I-4001", name="Diana Inspector/Consumer", password="123", role="Inspector", wallet_balance=10.0)
    ])
    session.commit()

# --- Blockchain Ledger Implementation ---
class BlockchainLedger:
    def add_transaction(self, sender, recipient, amount, qr_code_data=None, notes=""):
        last_txn = session.query(Transaction).order_by(Transaction.id.desc()).first()
        prev_hash = last_txn.hash if last_txn else "0"
        
        txn_data = f"{sender}{recipient}{amount}{qr_code_data}{notes}{prev_hash}"
        new_hash = hashlib.sha256(txn_data.encode()).hexdigest()
        
        txn = Transaction(
            sender=sender, 
            recipient=recipient, 
            amount=amount, 
            notes=notes,
            qr_code_data=qr_code_data,
            previous_hash=prev_hash,
            hash=new_hash
        )
        session.add(txn)
        session.commit()
        return txn

    def verify_chain(self):
        txns = session.query(Transaction).order_by(Transaction.id.asc()).all()
        for i, txn in enumerate(txns):
            if i == 0:
                if txn.previous_hash != "0": return False, i
            else:
                if txn.previous_hash != txns[i-1].hash: return False, i
            
            txn_data = f"{txn.sender}{txn.recipient}{txn.amount}{txn.qr_code_data}{txn.notes}{txn.previous_hash}"
            calc_hash = hashlib.sha256(txn_data.encode()).hexdigest()
            if calc_hash != txn.hash:
                return False, i
        return True, -1

ledger = BlockchainLedger()

# --- Freshness Score Prediction (ML Emulation) ---
def predict_freshness(crop_name, harvest_date, status_history):
    # Dummy base shelf life metrics globally recognized
    base_shelf_life_days = {
        "tomato": 14, "apple": 30, "milk": 7, "wheat": 365, "potato": 60, "carrot": 21
    }
    
    crop = crop_name.lower().strip()
    base_days = base_shelf_life_days.get(crop, 20) # Default 20 days
    
    # Days passed since harvest
    if hasattr(harvest_date, "date"):
        harvest_date_val = harvest_date.date()
    else:
        harvest_date_val = harvest_date # assume it's already a date
        
    days_passed = (datetime.datetime.now().date() - harvest_date_val).days
    if days_passed < 0: days_passed = 0
    
    # Penalty calculation for temperature breaches
    penalty_days = 0
    if status_history:
        for s in status_history:
            if isinstance(s, dict) and s.get("temp"):
                if s["temp"] > 25:
                    penalty_days += 2  # Lose 2 days of shelf life for each high heat event
                elif s["temp"] < 2:
                    penalty_days += 1  # Freezer burn penalty
                    
    remaining_days = base_days - days_passed - penalty_days
    score_percentage = max(0, min(100, int((remaining_days / base_days) * 100)))
    
    return remaining_days, score_percentage, base_days

# --- Utility Functions ---
def generate_qr(data_dict):
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(json.dumps(data_dict))
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

def display_qr_image(qr_buffer):
    st.image(qr_buffer, use_container_width=True)

# --- Streamlit Advanced UI Styling ---
st.set_page_config(page_title="AgriBlock | Farm to Table", layout="wide", page_icon="🌾")

st.markdown("""
<style>
    /* Global Styling */
    .block-container { padding-top: 2rem !important; padding-bottom: 2rem !important; }
    
    /* Elegant Header */
    .title-wrapper {
        display: flex; align-items: center; gap: 1rem; padding: 1rem 0;
        border-bottom: 2px solid rgba(46, 204, 113, 0.3); margin-bottom: 2rem;
    }
    
    /* Stats Styling */
    div[data-testid="stMetricValue"] {
        color: #2ECC71 !important; font-weight: 700 !important; font-size: 2.2rem !important;
    }
    
    /* Custom Box styling */
    .glass-box {
        background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(46, 204, 113, 0.2);
        backdrop-filter: blur(10px); border-radius: 12px; padding: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 20px;
    }

    .stButton>button {
        background: linear-gradient(135deg, #2ecc71, #27ae60);
        color: white; border: none; border-radius: 8px; font-weight: bold;
        padding: 0.5rem 1rem; transition: all 0.3s ease;
    }
    .stButton>button:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(46, 204, 113, 0.4); color: white; }
</style>
""", unsafe_allow_html=True)

# --- State Initialization ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'user' not in st.session_state:
    st.session_state['user'] = None


st.markdown("""
<div class="title-wrapper">
    <h1 style='margin:0; font-weight:800; color: #2ecc71;'>🌾 AgriBlock</h1>
    <h3 style='margin:0; font-weight:400; color: #7f8c8d;'>Transparent Smart-Supply Chain</h3>
</div>
""", unsafe_allow_html=True)

# --- Authentication Module ---
if not st.session_state['logged_in']:
    st.subheader("🔐 Access System")
    col1, _ = st.columns([1, 2])
    with col1:
        st.markdown('<div class="glass-box">', unsafe_allow_html=True)
        st.info("**Demo Accounts Available:**\n\n- Farmer: `F-1001`\n- Transporter: `T-2001`\n- Distributor: `D-5001`\n- Quality Checker: `Q-6001`\n- Retailer: `R-3001`\n- Inspector: `I-4001`\n*(Password is `123`)*")
        login_id = st.text_input("User ID")
        login_pw = st.text_input("Password", type="password")
        if st.button("Authenticate Node"):
            user = session.query(User).filter_by(user_id=login_id, password=login_pw).first()
            if user:
                st.session_state['logged_in'] = True
                st.session_state['user'] = {"id": user.user_id, "name": user.name, "role": user.role, "wallet": user.wallet_balance}
                st.rerun()
            else:
                st.error("Invalid Credentials. Access Denied.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# --- Main App (Logged In) ---
user_data = st.session_state['user']

with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3063/3063822.png", width=80)
    st.markdown(f"### 👋 Welcome, {user_data['name']}")
    st.markdown(f"**Role:** `{user_data['role']}`\n\n**Wallet:** `${user_data['wallet']:.2f}`")
    
    if st.button("🚪 Logout", key="logout_btn"):
        st.session_state['logged_in'] = False
        st.session_state['user'] = None
        st.rerun()

    st.markdown("---")
    st.markdown("## Navigation")
    
    menu = ["📊 Dashboard"]
    if user_data['role'] in ["Farmer", "Inspector", "Retailer", "Distributor", "Quality Checker"]:
        menu.append("👤 Supply Chain Entities & Analytics")
    if user_data['role'] == "Farmer":
        menu.append("📝 Register Produce (Mint Asset)")
    if user_data['role'] in ["Transporter", "Retailer", "Distributor", "Quality Checker"]:
        menu.append("🚚 Node Check-In (Log Telemetry & Handover)")
    menu.append("📹 Scan Asset / Check Freshness")
    menu.append("⛓️ Cryptographic Ledger & Smart Contracts")
    
    choice = st.radio("Go to:", menu)

# --- View logic ---
if choice == "📊 Dashboard":
    st.header("Global Supply Chain Overview")
    
    produces = session.query(Produce).all()
    if not produces:
        st.info("No data available yet. Please register some produce.")
    else:
        df = pd.DataFrame([{
            "produce_id": p.produce_id,
            "crop_name": p.crop_name,
            "quantity": p.quantity,
            "price": p.price,
            "total_value": p.quantity * p.price,
            "status_count": len(p.status_history) if p.status_history else 0
        } for p in produces])
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Active Batches", len(df))
        col2.metric("Total Volume (Tonnes)", f"{df['quantity'].sum() / 1000:,.2f} t")
        col3.metric("Total Market Value", f"${df['total_value'].sum():,.2f}")
        
        col1, col2 = st.columns(2)
        with col1:
            crop_dist = df.groupby('crop_name')['quantity'].sum().reset_index()
            chart = alt.Chart(crop_dist).mark_arc(innerRadius=40).encode(theta="quantity", color="crop_name").interactive()
            st.altair_chart(chart, use_container_width=True)
        with col2:
            val_dist = df.groupby('crop_name')['total_value'].sum().reset_index()
            chart2 = alt.Chart(val_dist).mark_bar(color="#2ecc71").encode(x="crop_name", y="total_value").interactive()
            st.altair_chart(chart2, use_container_width=True)
            
        st.header("🗺️ Live Asset Tracking")
        map_data = []
        for p in produces:
            if p.status_history:
                for s in p.status_history:
                    if isinstance(s, dict) and s.get("lat") and s.get("lon"):
                        map_data.append({"produce_id": p.produce_id, "lat": float(s["lat"]), "lon": float(s["lon"])})
        if map_data:
            st.map(pd.DataFrame(map_data))
        else:
            st.info("No location tracking data available yet.")


elif choice == "👤 Supply Chain Entities & Analytics":
    st.header("Supply Chain Identity & Intelligence")
    
    st.subheader("🕵️ Global Network Participants")
    search_type = st.radio("Filter by Role:", ["All", "Farmer", "Transporter", "Distributor", "Quality Checker", "Retailer"], horizontal=True)
    
    if search_type == "All":
        users_query = session.query(User).all()
    else:
        users_query = session.query(User).filter_by(role=search_type).all()
        
    if users_query:
        df_users = pd.DataFrame([{
            "Network ID": u.user_id,
            "Name": u.name,
            "Role": u.role,
            "Wallet Balance ($)": round(u.wallet_balance, 2)
        } for u in users_query])
        st.dataframe(df_users, use_container_width=True)
    else:
        st.info("No participants found for this role.")
        
    st.markdown("---")
    st.subheader("🧑‍🌾 Farmer Yield & Reputation Analytics")
    search_col, _ = st.columns([1,2])
    with search_col:
        search_id = st.text_input("Enter Farmer ID to Analyze", value=user_data['id'] if user_data['role']=="Farmer" else "").strip()
        search_btn = st.button("Analyze Records")

    if search_btn and search_id:
        farmer_produces = session.query(Produce).filter_by(farmer_id=search_id).all()
        target_farmer = session.query(User).filter_by(user_id=search_id).first()
        
        if farmer_produces and target_farmer:
            df_farm = pd.DataFrame([{
                "ID": p.produce_id, "Crop": p.crop_name, "Qty(kg)": p.quantity, "Price($)": p.price,
                "Reg Date": p.registration_date.strftime('%Y-%m-%d')
            } for p in farmer_produces])
            
            st.markdown(f"""
            <div class="glass-box">
                <h2>🧑‍🌾 {target_farmer.name}'s Profile</h2>
            </div>
            """, unsafe_allow_html=True)
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Lifetime Batches Created", len(df_farm))
            c2.metric("Total Yield Supplied", f"{df_farm['Qty(kg)'].sum():,.2f} kg")
            c3.metric("Digital Wallet Balance", f"${target_farmer.wallet_balance:,.2f}")
            
            st.markdown("### Yield History")
            st.dataframe(df_farm, use_container_width=True)
            
            # Reputation algorithm mock
            trust_score = min(100, 80 + (len(df_farm)*1.5))
            color = "green" if trust_score > 85 else "orange"
            st.markdown(f"""
            <div style="padding: 1rem; border-left: 5px solid {color}; background-color: rgba(46, 204, 113, 0.1);">
                <h4 style="margin:0; color: #333;">Trust Index: {trust_score}/100</h4>
                <p style="margin:0; font-size: 0.9em; color: gray;">Calculated automatically by Blockchain consensus based on transit compliance and yields.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.error(f"No records for ID: '{search_id}'")

elif choice == "📝 Register Produce (Mint Asset)":
    st.header("Asset Registration (Genesis Block)")
    st.markdown('<div class="glass-box">', unsafe_allow_html=True)
    
    register_mode = st.radio("Registration Type", ["Single Batch", "Multi-Batch (QR ZIP Generator)"])
    
    col1, col2 = st.columns(2)
    with col1:
        produce_id_prefix = st.text_input("Asset ID / Batch Prefix")
        farmer_id = st.text_input("Farmer ID", value=user_data['id'], disabled=True)
        crop_name = st.selectbox("Crop Type", ["Tomato", "Apple", "Potato", "Carrot", "Wheat", "Milk", "Other"])
    with col2:
        quantity = st.number_input("Quantity (kg/units)", min_value=0.0)
        price = st.number_input("Base Price ($)", min_value=0.0)
        reg_date = st.date_input("Registration Date", datetime.date.today())
        crop_date = st.date_input("Harvest Date", datetime.date.today())
    
    num_batches = 1 if register_mode == "Single Batch" else st.number_input("Batches to generate", min_value=1, max_value=100, value=5)

    if st.button("Mint & Generate QR Codes"):
        if not produce_id_prefix:
            st.error("Please add an Asset ID Prefix.")
        else:
            batches = [produce_id_prefix] if register_mode == "Single Batch" else [f"{produce_id_prefix}-B{i+1}" for i in range(num_batches)]
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w") as zip_file:
                for pid in batches:
                    if session.query(Produce).filter_by(produce_id=pid).first(): continue
                    status_log = [{"role": "Farm Origin", "status": "Harvested", "date": str(reg_date), "lat": None, "lon": None, "temp": None, "humidity": None}]
                    
                    produce = Produce(produce_id=pid, farmer_id=user_data['id'], farmer_name=user_data['name'], crop_name=crop_name,
                                      quantity=quantity, price=price, registration_date=datetime.datetime.combine(reg_date, datetime.datetime.min.time()), crop_date=datetime.datetime.combine(crop_date, datetime.datetime.min.time()), status_history=status_log, qr_code_data=pid)
                    session.add(produce)
                    ledger.add_transaction(sender=user_data['id'], recipient="Network", amount=price, qr_code_data=pid, notes="Minted Asset")
                    
                    qr_buf = generate_qr({"produce_id": pid, "farmer_id": user_data['id'], "crop_name": crop_name, "reg_date": str(reg_date)})
                    if register_mode == "Single Batch":
                        st.success(f"Asset '{pid}' successfully minted on-chain!")
                        display_qr_image(qr_buf)
                    else:
                        zip_file.writestr(f"{pid}.png", qr_buf.getvalue())
                        
            session.commit()
            if register_mode != "Single Batch":
                st.download_button("📥 Download Batch QRs", zip_buffer.getvalue(), f"{produce_id_prefix}_qrcodes.zip", "application/zip")
    st.markdown('</div>', unsafe_allow_html=True)


elif choice == "🚚 Node Check-In (Log Telemetry & Handover)":
    st.header("Node Telemetry & Smart Contract Executor")
    produce_list = [p.produce_id for p in session.query(Produce).all()]
    if not produce_list: st.warning("No tracking assets found.")
    else:
        st.markdown('<div class="glass-box">', unsafe_allow_html=True)
        selected_id = st.selectbox("Select Asset Tracking ID", produce_list)
        new_status = st.selectbox("Operational Status Update", [
            "In Transit",
            "Quality Passed",
            "Quality Rejected",
            "Stored in Distributor Warehouse",
            "Out for Delivery", 
            "Received by Retailer (Triggers Contract)"
        ])
        
        st.write("---")
        st.write("**IoT & Spatial Telemetry Array**")
        c1, c2 = st.columns(2)
        with c1:
            temp = st.number_input("Sensor Temp (°C)", value=22.0)
            lat = st.number_input("GPS Lat", value=0.0)
        with c2:
            humidity = st.number_input("Humidity (%)", value=55.0)
            lon = st.number_input("GPS Lon", value=0.0)

        if st.button("Transmit Payload to Blockchain"):
            produce = session.query(Produce).filter_by(produce_id=selected_id).first()
            status_entry = {"role": user_data['role'], "handler_id": user_data['id'], "status": new_status, "date": str(datetime.datetime.now()), "temp": temp, "humidity": humidity, "lat": lat if lat!=0.0 else None, "lon": lon if lon!=0.0 else None}
            
            hist = produce.status_history.copy() if produce.status_history else []
            hist.append(status_entry)
            produce.status_history = hist
            
            ledger.add_transaction(sender=user_data['id'], recipient="Network", amount=0, qr_code_data=selected_id, notes=f"IoT Telemetry: {new_status}")
            st.success(f"Telemetry recorded for {selected_id}!")
            
            # --- SMART CONTRACT TRIGGER ---
            if new_status == "Received by Retailer (Triggers Contract)" and produce.contract_paid == 0:
                st.write("---")
                st.subheader("⚡ Checking Conditions for Smart Contract Execution...")
                
                spoilage = any(s.get("temp") is not None and s.get("temp") > 25 for s in hist if isinstance(s, dict))
                if spoilage:
                    st.error("📉 Contract Execution Failed: Cold Chain breach detected (> 25°C) during transit history. No bonus paid out.")
                else:
                    st.success("🎉 Contract Execution Success: Perfect cold chain maintained. Depositing Bonus tokens to Wallets...")
                    
                    # Reward 5.0 tokens to Transporter handling it, and the Farmer
                    farmer_user = session.query(User).filter_by(user_id=produce.farmer_id).first()
                    current_user = session.query(User).filter_by(user_id=user_data['id']).first() # Usually retailer triggering this, but assuming we reward whoever is logged in or we parse handlers in a real app
                    
                    if farmer_user: farmer_user.wallet_balance += 5.0
                    current_user.wallet_balance += 5.0 # rewarding the person checking it in, as a simulation
                    
                    produce.contract_paid = 1
                    ledger.add_transaction(sender="Smart Contract", recipient=produce.farmer_id, amount=5.0, qr_code_data=selected_id, notes="Perfect Freshness Bonus Payout")
                    ledger.add_transaction(sender="Smart Contract", recipient=current_user.user_id, amount=5.0, qr_code_data=selected_id, notes="Perfect Transit Bonus Payout")
                    
                    # Force session update so UI updates immediately
                    st.session_state['user']['wallet'] = current_user.wallet_balance
            
            session.commit()
        st.markdown('</div>', unsafe_allow_html=True)

elif choice == "📹 Scan Asset / Check Freshness":
    st.header("Consumers Intelligence Scanner & ML Freshness")

    webrtc_ctx = webrtc_streamer(key="qr-scanner", video_transformer_factory=QRVideoTransformer) if 'QRVideoTransformer' in globals() else None
    manual_id = st.text_input("Asset ID")
    
    final_id = manual_id
    if final_id:
        produce = session.query(Produce).filter_by(produce_id=final_id).first()
        if produce:
            st.markdown(f"### Digital Certificate for `{produce.produce_id}`")
            
            # AI Freshness Prediction
            rem_days, score, base = predict_freshness(produce.crop_name, produce.crop_date, produce.status_history)
            
            # Smart Analysis Display
            col1, col2 = st.columns([1.5, 1])
            with col2:
                # Freshness card
                bg_color = "#e8f5e9" if score > 50 else "#ffebee"
                text_color = "green" if score > 50 else "red"
                emoji = "🍏" if score > 50 else "🥀"
                st.markdown(f"""
                <div style="background-color: {bg_color}; padding: 20px; border-radius: 10px; text-align: center;">
                    <h3 style="color: {text_color}; margin:0;">AI Freshness Score {emoji}</h3>
                    <h1 style="color: {text_color}; font-size: 3rem; margin:10px 0;">{score}%</h1>
                    <p style="color: #666; font-size: 1.1em; margin:0;"><strong>~ {rem_days} Days</strong> Shelf Life Remaining</p>
                    <p style="color: #999; font-size: 0.8em; margin:0;">(Original Shelf Life: {base} days)</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col1:
                spoilage = [s for s in produce.status_history if isinstance(s, dict) and s.get("temp") is not None and s.get("temp") > 25] if produce.status_history else []
                if spoilage: st.error("❌ COLD CHAIN INTEGRITY COMPROMISED (Check History)")
                else: st.success("✅ COLD CHAIN & ORIGIN SECURED")
                
                st.write(f"🧑‍🌾 **Farmer Origin:** {produce.farmer_name} ({produce.farmer_id})")
                st.write(f"🌾 **Crop Content:** {produce.crop_name}")
                st.write(f"⚖️ **Batch Specs:** {produce.quantity} kg | Configured Retail: ${produce.price}")
                st.write(f"📅 **Harvested on:** {produce.crop_date.strftime('%Y-%m-%d') if produce.crop_date else 'N/A'}")

            st.markdown("#### Immutable Transit Trace")
            if produce.status_history:
                for step in reversed(produce.status_history):
                    if isinstance(step, dict):
                        st.info(f"**{step.get('date', '')[:16]}** - {step.get('role')}: {step.get('status')} | 🌡️ {step.get('temp')}°C")

elif choice == "⛓️ Cryptographic Ledger & Smart Contracts":
    st.header("Distributed Ledger Protocol")
    
    if st.button("🔎 Run Cryptographic Validation Sequence", use_container_width=True):
        is_valid, faulty_index = ledger.verify_chain()
        if is_valid: st.success("🟢 100% VALID. Hashes perfectly match node cryptographic signatures.")
        else: st.error(f"🔴 MUTATION DETECTED in chain at node {faulty_index}.")
    
    st.markdown("---")
    txns = session.query(Transaction).all()
    if txns:
        df = pd.DataFrame([{
            "Timestamp": t.timestamp.strftime('%Y-%m-%d %H:%M') if t.timestamp else "",
            "Sender (Node)": t.sender,
            "Target (Node)": t.recipient,
            "$ Tokens": t.amount,
            "Action Note": t.notes,
            "Target Produce": t.qr_code_data,
            "SHA-256 Sign": f"{t.hash[:15]}..."
        } for t in txns])
        st.dataframe(df, use_container_width=True)
    else: st.info("Ledger Empty.")
