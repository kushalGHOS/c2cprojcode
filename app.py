import streamlit as st
import pandas as pd
import qrcode
from io import BytesIO
from datetime import datetime
import random
import plotly.express as px

# --------------------------------
# Streamlit Page Configuration
# --------------------------------
st.set_page_config(page_title="Speed Logistics - Cargo Tracking", layout="wide")

st.markdown(
    """
    <h1 style="text-align:center; color:#003366; font-size:40px; margin-bottom:0;">Speed Logistics</h1>
    <h4 style="text-align:center; color:#666;">QR-Based Cargo Tracking and Management System</h4>
    <hr>
    """,
    unsafe_allow_html=True
)

# --------------------------------
# Initialize app state
# --------------------------------
if "orders" not in st.session_state:
    st.session_state.orders = pd.DataFrame(columns=[
        "Order ID", "Customer", "Origin", "Destination",
        "Stage", "Location", "Transport", "ETA"
    ])

# --------------------------------
# Sidebar Role Selector
# --------------------------------
role = st.sidebar.selectbox(
    "Select Interface",
    ["Landing Page", "Admin", "Scanner", "User"]
)

# --------------------------------
# Helper Functions
# --------------------------------
def generate_qr_code(data: str):
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def get_stages():
    return [
        "Order Received", "Packed", "In Warehouse",
        "Loaded on Vehicle", "In Transit",
        "Arrived at Destination", "Out for Delivery", "Delivered"
    ]

# --------------------------------
# LANDING PAGE
# --------------------------------
if role == "Landing Page":
    st.markdown(
        """
        <div style="text-align:center; padding:30px;">
            <h2>Welcome to Speed Logistics Tracking System</h2>
            <p style="font-size:18px; color:#333;">
            This prototype demonstrates a QR-based cargo tracking system with three user roles:
            <br><br>
            <b>Admin:</b> Create orders and generate QR codes for shipments.<br>
            <b>Scanner:</b> Simulate checkpoint updates by scanning QR codes.<br>
            <b>User:</b> Track cargo delivery status and route progress in real-time.<br><br>
            </p>
            <p style="font-size:16px; color:#555;">Use the left sidebar to select your interface.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

# --------------------------------
# ADMIN INTERFACE
# --------------------------------
elif role == "Admin":
    st.header("Administrator Dashboard")
    st.write("Create new cargo orders, generate QR codes, and manage existing deliveries.")

    with st.form("order_form"):
        customer = st.text_input("Customer Name:")
        origin = st.selectbox("Origin", ["Delhi", "Mumbai", "Chennai", "Kolkata"])
        destination = st.selectbox("Destination", ["Bengaluru", "Hyderabad", "Pune", "Ahmedabad"])
        transport = st.selectbox("Transport Type", ["Flight", "Truck"])
        submitted = st.form_submit_button("Create Order")

    if submitted and customer:
        order_id = f"ORD{random.randint(1000,9999)}"
        new_order = {
            "Order ID": order_id,
            "Customer": customer,
            "Origin": origin,
            "Destination": destination,
            "Stage": "Order Received",
            "Location": origin,
            "Transport": transport,
            "ETA": (datetime.now()).strftime("%Y-%m-%d %H:%M")
        }

        st.session_state.orders = pd.concat(
            [st.session_state.orders, pd.DataFrame([new_order])],
            ignore_index=True
        )

        qr_data = f"{order_id}|{customer}|{origin}->{destination}"
        qr_img = generate_qr_code(qr_data)

        st.image(qr_img, caption=f"QR Code for Order {order_id}")
        st.download_button("Download QR", qr_img, file_name=f"{order_id}.png", mime="image/png")
        st.success(f"Order {order_id} has been successfully created.")

    if not st.session_state.orders.empty:
        st.subheader("Current Orders Overview")
        st.dataframe(st.session_state.orders, use_container_width=True)

        # Delete delivered orders option
        delivered_orders = st.session_state.orders[st.session_state.orders["Stage"] == "Delivered"]
        if not delivered_orders.empty:
            if st.button("Delete All Delivered Orders"):
                st.session_state.orders = st.session_state.orders[
                    st.session_state.orders["Stage"] != "Delivered"
                ]
                st.success("All delivered orders have been removed.")

# --------------------------------
# SCANNER INTERFACE
# --------------------------------
elif role == "Scanner":
    st.header("Checkpoint Scanner Interface")
    st.write("Update cargo shipment progress at each delivery checkpoint.")

    if st.session_state.orders.empty:
        st.warning("No orders available. The admin must create orders first.")
    else:
        order_id = st.selectbox("Select Order to Scan:", st.session_state.orders["Order ID"])
        order_idx = st.session_state.orders[st.session_state.orders["Order ID"] == order_id].index[0]

        current_stage = st.session_state.orders.loc[order_idx, "Stage"]
        stages = get_stages()
        current_index = stages.index(current_stage)

        if current_index < len(stages) - 1:
            next_stage = stages[current_index + 1]
            if st.button(f"Update to Next Stage: {next_stage}"):
                st.session_state.orders.loc[order_idx, "Stage"] = next_stage
                st.session_state.orders.loc[order_idx, "Location"] = random.choice([
                    "Warehouse", "Airport", "Highway", "Delivery Center", "Destination Hub"
                ])
                st.success(f"Order {order_id} has been updated to stage '{next_stage}'.")
        else:
            st.info("This order has already been delivered.")

        st.subheader("Current Order Details")
        st.json(st.session_state.orders.loc[order_idx].to_dict())

# --------------------------------
# USER INTERFACE
# --------------------------------
elif role == "User":
    st.header("Customer Cargo Tracking Portal")
    st.write("Enter your order ID below to track the delivery status and route progress.")

    if st.session_state.orders.empty:
        st.warning("There are no active orders yet.")
    else:
        query = st.text_input("Enter Order ID (e.g., ORD1234):")
        match = st.session_state.orders[st.session_state.orders["Order ID"] == query]

        if not match.empty:
            order = match.iloc[0]
            st.success(f"Tracking Order {order['Order ID']} — Current Stage: {order['Stage']}")

            # Progress bar
            stages = get_stages()
            progress = (stages.index(order["Stage"]) + 1) / len(stages)
            st.progress(progress)
            st.caption(f"Progress: {int(progress * 100)}%")

            # Display order info
            st.subheader("Shipment Information")
            st.json(order.to_dict())

            # Map visualization
            map_df = pd.DataFrame({
                "City": ["Delhi", "Mumbai", "Chennai", "Kolkata", "Bengaluru", "Hyderabad", "Pune", "Ahmedabad"],
                "Latitude": [28.61, 19.07, 13.08, 22.57, 12.97, 17.38, 18.52, 23.03],
                "Longitude": [77.23, 72.87, 80.27, 88.36, 77.59, 78.48, 73.86, 72.58],
            })

            origin_point = map_df[map_df["City"] == order["Origin"]]
            dest_point = map_df[map_df["City"] == order["Destination"]]

            if order["Stage"] != "Delivered":
                current_point = map_df.sample(1).iloc[0]  # random checkpoint
            else:
                current_point = dest_point.iloc[0]

            plot_df = pd.DataFrame({
                "City": [order["Origin"], current_point["City"], order["Destination"]],
                "Latitude": [origin_point["Latitude"].values[0], current_point["Latitude"], dest_point["Latitude"].values[0]],
                "Longitude": [origin_point["Longitude"].values[0], current_point["Longitude"], dest_point["Longitude"].values[0]],
                "Type": ["Origin", "Current", "Destination"]
            })

            fig = px.scatter_mapbox(
                plot_df,
                lat="Latitude", lon="Longitude", color="Type", hover_name="City",
                zoom=4, mapbox_style="open-street-map",
                title="Shipment Route Progress"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Please enter a valid Order ID to view shipment details.")
