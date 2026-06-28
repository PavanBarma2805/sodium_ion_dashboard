# app.py

import streamlit as st
import pandas as pd
from mp_api.client import MPRester

# We are now telling Streamlit to fetch the key from a secure cloud vault
API_KEY = st.secrets["MP_API_KEY"]

# 1. Page Configuration (Makes the app wide and gives it a title)
st.set_page_config(page_title="Battery Informatics Dashboard", layout="wide")

st.title("🔋 Na-ion Cathode Screener")
st.write("Welcome to your custom Materials Project dashboard! Enter elements below to find stable candidate materials.")

# 2. The Sidebar (For User Inputs)
st.sidebar.header("Search Parameters")
# This creates a text box on the left side of the screen. Default is our Na, Mn, O system.
user_elements = st.sidebar.text_input("Enter elements (comma-separated):", "Na, Mn, O")

# 3. The Data Engine Function
# @st.cache_data is a superpower. It tells Streamlit to "remember" the results of a search. 
# If you search for "Na, Mn, O" twice, it uses the memory instead of redownloading, saving you time!
@st.cache_data
def fetch_and_process_data(elements_string):
    # This turns a string like "Na, Mn, O" into a Python list: ["Na", "Mn", "O"]
    elements_list = [el.strip() for el in elements_string.split(",")]
    
    with MPRester(API_KEY) as mpr:
        results = mpr.materials.summary.search(
            elements=elements_list,
            is_stable=True,
            fields=["material_id", "formula_pretty", "density", "energy_above_hull"]
        )
        
        # If no materials exist, return an empty table
        if len(results) == 0:
            return pd.DataFrame()
            
        # Process into Pandas (Just like Phase 3!)
        processed_data = []
        for material in results:
            row = {
                "Material ID": str(material.material_id),
                "Formula": material.formula_pretty,
                "Density (g/cm³)": round(material.density, 2),
                "Stability (eV/atom)": round(material.energy_above_hull, 4)
            }
            processed_data.append(row)
            
        return pd.DataFrame(processed_data)

# 4. The Action Button and Visualization
if st.sidebar.button("Search Materials"):
    
    # Shows a loading spinner while the API works
    with st.spinner(f"Querying Materials Project for {user_elements}..."):
        df = fetch_and_process_data(user_elements)
    
    # Check if the dataframe is empty
    if df.empty:
        st.warning("No stable materials found for that chemistry. Try different elements!")
    else:
        st.success(f"Success! Found {len(df)} candidate materials.")
        
        # Layout: We create two side-by-side columns on the screen
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Data Table")
            # This renders our Pandas dataframe as an interactive, scrollable web table
            st.dataframe(df, use_container_width=True)
            
        with col2:
            st.subheader("Density Comparison")
            # We map Formula to Density to create a quick bar chart
            chart_data = df.set_index("Formula")["Density (g/cm³)"]
            st.bar_chart(chart_data)