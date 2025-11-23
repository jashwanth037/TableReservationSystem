import streamlit as st
from datetime import datetime, timedelta, date
import pandas as pd
import plotly.express as px
from restaurant_core import RestaurantSystem
import time
from typing import List
from pkg_resources import parse_version
import heapq

# Initialize system
if 'system' not in st.session_state:
    st.session_state.system = RestaurantSystem()

# Version-compatible rerun
def refresh():
    if parse_version(st.__version__) >= parse_version("1.12.0"):
        st.rerun()
    else:
        st.experimental_rerun()

# Custom CSS for professional UI
st.markdown("""
<style>
    .header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #2c3e50;
        margin-bottom: 1rem;
    }
    .subheader {
        font-size: 1.5rem;
        color: #3498db;
        margin-bottom: 1rem;
    }
    .card {
        background-color: #f8f9fa;
        border-radius: 0.5rem;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .success { color: #27ae60; }
    .warning { color: #f39c12; }
    .error { color: #e74c3c; }
    .info { color: #3498db; }
    .stButton>button {
        background-color: #3498db;
        color: white;
        border-radius: 0.25rem;
        padding: 0.5rem 1rem;
        font-weight: 500;
    }
    .stDateInput, .stTimeInput, .stNumberInput, .stTextInput {
        margin-bottom: 1rem;
    }
    .plot-container {
        background-color: white;
        border-radius: 0.5rem;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar Navigation
st.sidebar.title("🍽️ Navigation")
menu_options = [
    "Dashboard", "New Reservation", 
    "Manage Reservations", "Reports", 
    "Table Management"
]
page = st.sidebar.selectbox("Menu", menu_options)

# Main Content
st.markdown('<div class="header">Restaurant Reservation System</div>', unsafe_allow_html=True)

if page == "Dashboard":
    st.markdown('<div class="subheader">System Overview</div>', unsafe_allow_html=True)
    
    # Get current system status
    report = st.session_state.system.get_occupancy_report()
    today_reservations = st.session_state.system.get_reservations_by_date(datetime.now())
    waiting_list = list(st.session_state.system.waiting_list)
    
    # Stats Cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="card">
            <h3>Total Tables</h3>
            <p style="font-size: 2rem;">{report['Total Tables']}</p>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="card">
            <h3>Occupied</h3>
            <p style="font-size: 2rem; color: #e74c3c;">{report['Occupied Tables']}</p>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="card">
            <h3>Available</h3>
            <p style="font-size: 2rem; color: #27ae60;">{report['Available Tables']}</p>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="card">
            <h3>Waiting</h3>
            <p style="font-size: 2rem; color: #f39c12;">{report['Waiting Customers']}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Today's Reservations
    st.markdown('<div class="subheader">Today\'s Reservations</div>', unsafe_allow_html=True)
    if today_reservations:
        res_data = []
        for r in today_reservations:
            res_data.append({
                "ID": r.reservation_id[:8],
                "Customer": r.customer_name,
                "Time": r.reservation_time.strftime("%H:%M"),
                "Party": r.party_size,
                "Table": r.table_id or "Waiting",
                "Status": r.status
            })
        st.dataframe(
            pd.DataFrame(res_data),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No reservations for today")

elif page == "New Reservation":
    st.markdown('<div class="subheader">New Reservation</div>', unsafe_allow_html=True)
    
    with st.form("reservation_form"):
        col1, col2 = st.columns(2)
        with col1:
            customer_name = st.text_input("Customer Name*")
        with col2:
            party_size = st.number_input("Party Size*", min_value=1, max_value=20, value=2)
        
        col1, col2 = st.columns(2)
        with col1:
            res_date = st.date_input("Date*", min_value=date.today())
        with col2:
            res_time = st.time_input("Time*", value=datetime.strptime("19:00", "%H:%M").time())
        
        # Show available tables
        available_tables = st.session_state.system.get_available_tables(party_size)
        if available_tables:
            table_options = {f"Table {t.table_id} ({t.capacity} seats)": t.table_id for t in available_tables}
            selected_table = st.selectbox("Preferred Table (optional)", ["Auto-assign"] + list(table_options.keys()))
        else:
            st.warning("No available tables for this party size")
            selected_table = "Auto-assign"
        
        submitted = st.form_submit_button("Make Reservation")
        
        if submitted:
            if not customer_name:
                st.error("Please enter customer name")
            else:
                reservation_time = datetime.combine(res_date, res_time)
                
                # Handle table selection
                table_id = None
                if selected_table != "Auto-assign":
                    table_id = table_options[selected_table]
                
                # Make reservation
                reservation = st.session_state.system.make_reservation(
                    customer_name, reservation_time, party_size
                )
                
                if reservation.table_id:
                    st.success(f"""
                    ✅ Reservation confirmed!
                    - Table: {reservation.table_id}
                    - Time: {reservation_time.strftime("%Y-%m-%d %H:%M")}
                    """)
                    st.balloons()
                else:
                    st.warning("""
                    ⚠️ No tables available. Customer added to waiting list.
                    We'll notify you when a table becomes available.
                    """)

elif page == "Manage Reservations":
    st.markdown('<div class="subheader">Manage Reservations</div>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Current Reservations", "Cancel Reservation"])
    
    with tab1:
        all_reservations = list(st.session_state.system.reservations.values())
        if all_reservations:
            res_data = []
            for r in all_reservations:
                res_data.append({
                    "ID": r.reservation_id[:8],
                    "Customer": r.customer_name,
                    "Date": r.reservation_time.strftime("%Y-%m-%d"),
                    "Time": r.reservation_time.strftime("%H:%M"),
                    "Party": r.party_size,
                    "Table": r.table_id or "Waiting",
                    "Status": r.status
                })
            st.dataframe(
                pd.DataFrame(res_data),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No active reservations")
    
    with tab2:
        st.markdown("### Cancel Reservation")
        reservation_id = st.text_input("Enter Reservation ID to cancel")
        
        if st.button("Cancel Reservation", key="cancel_btn"):
            if reservation_id:
                # Find full reservation ID
                full_id = None
                for rid in st.session_state.system.reservations.keys():
                    if rid.startswith(reservation_id):
                        full_id = rid
                        break
                
                if full_id and st.session_state.system.cancel_reservation(full_id):
                    st.success("Reservation cancelled successfully")
                    time.sleep(0.5)
                    refresh()
                else:
                    st.error("Reservation not found or already cancelled")
            else:
                st.warning("Please enter a reservation ID")

elif page == "Reports":
    st.markdown('<div class="subheader">Reports & Analytics</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=date.today())
    with col2:
        end_date = st.date_input("End Date", value=date.today() + timedelta(days=7))
    
    if st.button("Generate Report"):
        reservations_in_range = [
            r for r in st.session_state.system.reservations.values()
            if start_date <= r.reservation_time.date() <= end_date
        ]
        
        if reservations_in_range:
            # Create detailed report
            report_data = []
            for r in reservations_in_range:
                report_data.append({
                    "Date": r.reservation_time.strftime("%Y-%m-%d"),
                    "Time": r.reservation_time.strftime("%H:%M"),
                    "Customer": r.customer_name,
                    "Party Size": r.party_size,
                    "Table": r.table_id or "Waiting",
                    "Status": r.status
                })
            
            st.dataframe(
                pd.DataFrame(report_data),
                use_container_width=True,
                hide_index=True
            )
            
            # Show statistics
            st.markdown("### Statistics")
            total_reservations = len(reservations_in_range)
            confirmed = sum(1 for r in reservations_in_range if r.status == "Confirmed")
            cancelled = sum(1 for r in reservations_in_range if r.status == "Cancelled")
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Reservations", total_reservations)
            col2.metric("Confirmed", confirmed, delta_color="off")
            col3.metric("Cancelled", cancelled, delta_color="off")
        else:
            st.info("No reservations in selected date range")

elif page == "Table Management":
    st.markdown('<div class="subheader">Table Management</div>', unsafe_allow_html=True)
    
    # Table status
    st.markdown("### Table Status")
    table_data = []
    for table in st.session_state.system.tables:
        reservation = "Available"
        if table.is_occupied:
            for r in st.session_state.system.reservations.values():
                if r.table_id == table.table_id:
                    reservation = f"Reserved by {r.customer_name}"
                    break
        table_data.append({
            "Table ID": table.table_id,
            "Capacity": table.capacity,
            "Status": "Occupied" if table.is_occupied else "Available",
            "Reservation": reservation
        })
    
    st.dataframe(
        pd.DataFrame(table_data),
        use_container_width=True,
        hide_index=True
    )
    
    # Manual table management
    st.markdown("### Manual Overrides")
    col1, col2 = st.columns(2)
    with col1:
        table_id = st.selectbox(
            "Select Table",
            options=[t.table_id for t in st.session_state.system.tables]
        )
    with col2:
        action = st.selectbox(
            "Action",
            ["Mark as Available", "Mark as Occupied"]
        )
    
    if st.button("Apply Change"):
        for table in st.session_state.system.tables:
            if table.table_id == table_id:
                if action == "Mark as Available":
                    table.is_occupied = False
                    table.current_reservation = None
                    st.success(f"Table {table_id} marked as available")
                    # Re-add to available tables heap
                    heapq.heappush(
                        st.session_state.system.available_tables,
                        (table.capacity, table.table_id, table)
                    )
                else:
                    table.is_occupied = True
                    st.warning(f"Table {table_id} marked as occupied")
                time.sleep(0.5)
                refresh()
                break