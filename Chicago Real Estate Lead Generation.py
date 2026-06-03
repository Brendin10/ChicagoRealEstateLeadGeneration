import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="Chicago REI Dashboard", layout="wide", page_icon="🏙️")

st.title("🏙️ Chicago Metro Real Estate Investment Platform")
st.caption("Research Department | Portfolio & Lead Intelligence")

# ====================== LOAD DATA ======================
@st.cache_data
def load_data():
    np.random.seed(42)
    counties = ["Cook", "DuPage", "Lake", "Will", "Kane", "McHenry"]
    
    data = {
        "Property_ID": [f"CHI-{i:04d}" for i in range(101, 181)],
        "Address": ["Sample Address " + str(i) for i in range(101, 181)],
        "County": np.random.choice(counties, 80),
        "Property_Type": np.random.choice(["Multifamily", "Mixed-Use", "Single Family", "Commercial"], 80),
        "Purchase_Date": pd.date_range(end=datetime(2025, 1, 1), periods=80, freq='21D').tolist(),
        "Purchase_Price": np.random.randint(75000, 4500000, 80),
        "Est_Current_Value": np.random.randint(120000, 6200000, 80),
        "Units": np.random.randint(2, 42, 80),
        "Cap_Rate": np.round(np.random.uniform(5.2, 13.8, 80), 1),
        "Lead_Score": np.random.randint(62, 98, 80),
        "Latitude": np.random.uniform(41.4, 42.3, 80),
        "Longitude": np.random.uniform(-88.4, -87.4, 80),
    }
    
    df = pd.DataFrame(data)
    df["Holding_Years"] = ((datetime.now() - df["Purchase_Date"]).dt.days / 365.25).round(2)
    df["Equity"] = df["Est_Current_Value"] - df["Purchase_Price"]
    return df

df = load_data()

# ====================== TABS ======================
tab1, tab2 = st.tabs(["📊 Portfolio Analysis", "🔍 Lead Generation"])

# ====================== TAB 1: PORTFOLIO ANALYSIS ======================
with tab1:
    # KPI Row
    st.subheader("Portfolio Overview")
    filtered_count = len(df)
    avg_cap = df["Cap_Rate"].mean()
    total_value = df["Est_Current_Value"].sum()
    avg_holding = df["Holding_Years"].mean()

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Properties", f"{filtered_count:,}")
    kpi2.metric("Avg Cap Rate", f"{avg_cap:.2f}%")
    kpi3.metric("Total Value", f"${total_value:,.0f}")
    kpi4.metric("Avg Holding", f"{avg_holding:.1f} yrs")

    st.markdown("---")

    # Filters (exactly as requested)
    st.subheader("Filters (All 3 selections required)")
    col1, col2, col3 = st.columns(3)

    with col1:
        holding_option = st.selectbox(
            "Holding Period",
            [
                "Properties owned for less than 1 year",
                "Properties owned for less than 5 years",
                "Properties owned for less than 10 years",
                "Properties owned for less than 20 Years",
                "Properties owned for less than 30 Years",
                "Properties owned for less than 50 years"
            ]
        )

    with col2:
        price_option = st.selectbox(
            "Maximum Purchase Price",
            [
                "Less than 100k", "Less than 200k", "Less than 300k", "Less than 500k",
                "Less than 1 Million", "Less than 2 Million", "Less than 5 Million"
            ]
        )

    with col3:
        selected_county = st.selectbox(
            "County", 
            ["All Counties"] + ["Cook", "DuPage", "Lake", "Will", "Kane", "McHenry"]
        )

    # Parse selections
    holding_map = {opt: int(opt.split("less than ")[1].split()[0].replace("Years","").replace("year","")) 
                  for opt in [
                      "Properties owned for less than 1 year","Properties owned for less than 5 years",
                      "Properties owned for less than 10 years","Properties owned for less than 20 Years",
                      "Properties owned for less than 30 Years","Properties owned for less than 50 years"
                  ]}
    max_holding = holding_map[holding_option]

    price_map = {
        "Less than 100k": 100000, "Less than 200k": 200000, "Less than 300k": 300000,
        "Less than 500k": 500000, "Less than 1 Million": 1000000, "Less than 2 Million": 2000000,
        "Less than 5 Million": 5000000
    }
    max_price = price_map[price_option]

    # Apply filters
    filtered_df = df[(df["Holding_Years"] < max_holding) & 
                     (df["Purchase_Price"] < max_price)]
    
    if selected_county != "All Counties":
        filtered_df = filtered_df[filtered_df["County"] == selected_county]

    st.markdown("---")

    # Two containers: Spreadsheet + Map
    left, right = st.columns([0.58, 0.42])

    with left:
        st.subheader(f"Properties ({len(filtered_df)})")
        if filtered_df.empty:
            st.warning("No properties match the selected criteria.")
        else:
            display_cols = ["Property_ID", "Address", "County", "Property_Type", "Units",
                          "Holding_Years", "Purchase_Price", "Est_Current_Value", "Cap_Rate"]
            
            st.dataframe(
                filtered_df[display_cols].sort_values("Holding_Years"),
                use_container_width=True,
                hide_index=True,
                height=580
            )

            # Download button
            csv = filtered_df.to_csv(index=False).encode()
            st.download_button(
                label="📥 Download Filtered Spreadsheet",
                data=csv,
                file_name=f"chicago_properties_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )

    with right:
        st.subheader("📍 Property Map")
        if not filtered_df.empty:
            m = folium.Map(location=[41.8781, -87.6298], zoom_start=9, tiles="CartoDB positron")
            
            for _, row in filtered_df.iterrows():
                popup_html = f"""
                <b>{row['Address']}</b><br>
                County: {row['County']}<br>
                Type: {row['Property_Type']}<br>
                Holding: {row['Holding_Years']} years<br>
                Purchase: ${row['Purchase_Price']:,.0f}<br>
                Cap Rate: {row['Cap_Rate']}%
                """
                folium.Marker(
                    location=[row["Latitude"], row["Longitude"]],
                    popup=folium.Popup(popup_html, max_width=300),
                    icon=folium.Icon(color="red", icon="home")
                ).add_to(m)
            
            st_folium(m, width=700, height=650)
        else:
            st.info("Map will appear when filters return results.")

# ====================== TAB 2: LEAD GENERATION ======================
with tab2:
    st.subheader("🔍 High-Quality Investment Leads")
    
    lead_col1, lead_col2, lead_col3 = st.columns(3)
    with lead_col1:
        min_score = st.slider("Minimum Lead Score", 60, 95, 78)
    with lead_col2:
        lead_price_cap = st.selectbox("Max Target Acquisition Price", 
                                    ["< \$500k", "< \$1M", "< \$2M", "< \$5M"], index=2)
    with lead_col3:
        lead_county = st.selectbox("County", ["All Counties"] + ["Cook", "DuPage", "Lake", "Will", "Kane", "McHenry"])

    price_threshold = int(lead_price_cap.split("$")[1].replace("M","000000").replace("k","000"))
    
    leads_df = df[(df["Lead_Score"] >= min_score) & 
                  (df["Purchase_Price"] <= price_threshold)]
    
    if lead_county != "All Counties":
        leads_df = leads_df[leads_df["County"] == lead_county]

    lead_left, lead_right = st.columns([0.58, 0.42])

    with lead_left:
        st.subheader(f"Qualified Leads ({len(leads_df)})")
        display_leads = ["Property_ID", "Address", "County", "Property_Type", "Lead_Score",
                        "Purchase_Price", "Est_Current_Value", "Cap_Rate"]
        st.dataframe(leads_df[display_leads].sort_values("Lead_Score", ascending=False),
                    use_container_width=True, hide_index=True, height=580)
        
        csv_leads = leads_df.to_csv(index=False).encode()
        st.download_button("📥 Download Leads", csv_leads,
                          file_name=f"chicago_leads_{datetime.now().strftime('%Y%m%d')}.csv",
                          mime="text/csv")

    with lead_right:
        st.subheader("📍 Lead Locations")
        if not leads_df.empty:
            m2 = folium.Map(location=[41.8781, -87.6298], zoom_start=9, tiles="CartoDB positron")
            for _, row in leads_df.iterrows():
                popup = f"""
                <b>{row['Address']}</b><br>
                Lead Score: <b>{row['Lead_Score']}</b><br>
                Est Value: ${row['Est_Current_Value']:,.0f}<br>
                Potential Cap Rate: {row['Cap_Rate']}%
                """
                folium.Marker(
                    [row["Latitude"], row["Longitude"]],
                    popup=folium.Popup(popup, max_width=280),
                    icon=folium.Icon(color="green", icon="star")
                ).add_to(m2)
            st_folium(m2, width=700, height=650)

with st.sidebar:
    st.header("Research Tools")
    st.metric("Total Properties in Database", len(df))
    st.caption("Built for Chicago Real Estate Investment Firm\n"
               "Portfolio Analysis + Lead Generation")