import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Indian Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("Indian Job Market Intelligence Platform")
st.write("Explore job market trends, salary patterns and hiring insights.")

df = pd.read_csv("data/processed/jobs_cleaned.csv")

col1, col2 = st.columns(2)

col1.metric("Total Job Postings", f"{len(df):,}")
col2.metric("Companies", df["companyName"].nunique())

st.subheader("Top 10 Job Roles")

roles = df["title"].value_counts().head(10).reset_index()
roles.columns = ["Job Role", "Postings"]

fig = px.bar(roles, x="Postings", y="Job Role", orientation="h")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Top Hiring Locations")

locations = df["jobLocation"].value_counts().head(10).reset_index()
locations.columns = ["Location", "Postings"]

fig = px.bar(locations, x="Postings", y="Location", orientation="h")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Dataset Preview")
st.dataframe(df.head(100), use_container_width=True)