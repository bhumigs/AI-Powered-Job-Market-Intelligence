
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import uuid

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("🇮🇳 Indian Job Market Intelligence")
st.caption("Add, manage and analyse job openings.")

DATA_DIR = Path("app_data")
DATA_DIR.mkdir(exist_ok=True)

DATA_FILE = DATA_DIR / "job_openings.csv"
INITIAL_FILE = Path("data/processed/jobs_cleaned.csv")

COLUMNS = [
    "job_id", "title", "companyName", "jobLocation",
    "tagsAndSkills", "minimumExperience", "maximumExperience",
    "minimumSalary", "maximumSalary", "currency", "jobDescription"
]

LOCATION_ALIASES = [
    "location", "job_location", "city", "job_city",
    "joblocation", "jobLocation"
]


def load_data():

    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)
    elif INITIAL_FILE.exists():
        df = pd.read_csv(INITIAL_FILE)
    else:
        df = pd.DataFrame(columns=COLUMNS)

    # Automatically detect location column
    column_lookup = {
        str(col).strip().lower(): col for col in df.columns
    }

    location_col = next(
        (column_lookup[name.lower()]
         for name in LOCATION_ALIASES
         if name.lower() in column_lookup
         and df[column_lookup[name.lower()]].notna().any()),
        None
    )

    if location_col and location_col != "jobLocation":
        if "jobLocation" not in df.columns:
            df["jobLocation"] = df[location_col]
        else:
            existing = df["jobLocation"].fillna("").astype(str).str.strip()
            df["jobLocation"] = existing.where(
                existing != "", df[location_col]
            )

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    return df[COLUMNS].copy()


def save_data(df):
    df.to_csv(DATA_FILE, index=False)


if "jobs" not in st.session_state:
    st.session_state.jobs = load_data()

df = st.session_state.jobs

menu = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Job Opening", "Manage Jobs", "Search Jobs"]
)


# ---------------- DASHBOARD ----------------

if menu == "Dashboard":

    st.header("Job Market Dashboard")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Job Openings", len(df))
    c2.metric("Companies", df["companyName"].nunique())
    c3.metric("Locations", df["jobLocation"].nunique())

    if not df.empty:

        left, right = st.columns(2)

        with left:
            st.subheader("Top Job Roles")

            roles = df["title"].value_counts().head(10).reset_index()
            roles.columns = ["Role", "Openings"]

            fig = px.bar(
                roles,
                x="Openings",
                y="Role",
                orientation="h"
            )

            st.plotly_chart(fig, use_container_width=True)

        with right:
            st.subheader("Top Hiring Locations")

            locations_chart = (
                df["jobLocation"]
                .dropna()
                .astype(str)
                .str.strip()
            )

            locations_chart = locations_chart[
                locations_chart != ""
            ]

            locations_chart = (
                locations_chart.value_counts()
                .head(10)
                .reset_index()
            )

            locations_chart.columns = ["Location", "Openings"]

            fig = px.bar(
                locations_chart,
                x="Location",
                y="Openings"
            )

            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Latest Job Records")

        st.dataframe(df.head(20), use_container_width=True)

    else:
        st.info("No job records available. Add your first job opening.")


# ---------------- ADD JOB OPENING ----------------

elif menu == "Add Job Opening":

    st.header("Add a New Job Opening")

    with st.form("job_form"):

        title = st.text_input("Job Title")
        company = st.text_input("Company Name")
        location = st.text_input("Job Location")
        skills = st.text_area("Required Skills")

        col1, col2 = st.columns(2)

        min_exp = col1.number_input(
            "Minimum Experience (years)", 0, 50
        )

        max_exp = col2.number_input(
            "Maximum Experience (years)", 0, 50
        )

        col3, col4 = st.columns(2)

        min_salary = col3.number_input(
            "Minimum Salary", min_value=0
        )

        max_salary = col4.number_input(
            "Maximum Salary", min_value=0
        )

        currency = st.selectbox("Currency", ["INR", "USD"])

        description = st.text_area("Job Description")

        submitted = st.form_submit_button("Add Job")

        if submitted:

            if not title or not company or not location:
                st.error("Please enter job title, company and location.")

            elif max_exp < min_exp or max_salary < min_salary:
                st.error("Maximum values cannot be lower than minimum values.")

            else:

                new_job = {
                    "job_id": str(uuid.uuid4())[:8],
                    "title": title,
                    "companyName": company,
                    "jobLocation": location,
                    "tagsAndSkills": skills,
                    "minimumExperience": min_exp,
                    "maximumExperience": max_exp,
                    "minimumSalary": min_salary,
                    "maximumSalary": max_salary,
                    "currency": currency,
                    "jobDescription": description
                }

                df = pd.concat(
                    [df, pd.DataFrame([new_job])],
                    ignore_index=True
                )

                st.session_state.jobs = df
                save_data(df)

                st.success("Job opening added successfully!")
                st.rerun()


# ---------------- MANAGE JOBS ----------------

elif menu == "Manage Jobs":

    st.header("Manage Job Openings")

    if df.empty:

        st.info("No jobs available.")

    else:

        st.dataframe(df, use_container_width=True)

        job_ids = df["job_id"].astype(str).tolist()

        selected_id = st.selectbox("Select Job ID", job_ids)

        selected = df[
            df["job_id"].astype(str) == selected_id
        ].iloc[0]

        st.subheader("Edit Selected Job")

        with st.form("edit_form"):

            new_title = st.text_input(
                "Job Title", str(selected["title"])
            )

            new_company = st.text_input(
                "Company", str(selected["companyName"])
            )

            new_location = st.text_input(
                "Location", str(selected["jobLocation"])
            )

            new_skills = st.text_area(
                "Skills", str(selected["tagsAndSkills"])
            )

            update = st.form_submit_button("Save Changes")

            if update:

                idx = df.index[
                    df["job_id"].astype(str) == selected_id
                ][0]

                df.loc[idx, "title"] = new_title
                df.loc[idx, "companyName"] = new_company
                df.loc[idx, "jobLocation"] = new_location
                df.loc[idx, "tagsAndSkills"] = new_skills

                st.session_state.jobs = df
                save_data(df)

                st.success("Job updated successfully!")
                st.rerun()

        if st.button("Delete Selected Job", type="primary"):

            df = df[
                df["job_id"].astype(str) != selected_id
            ]

            st.session_state.jobs = df
            save_data(df)

            st.success("Job deleted.")
            st.rerun()


# ---------------- SEARCH JOBS ----------------

elif menu == "Search Jobs":

    st.header("Search and Filter Jobs")

    search = st.text_input(
        "Search by job title, company or skills"
    )

    filtered = df.copy()

    if search:

        mask = (
            filtered["title"].astype(str).str.contains(
                search, case=False, na=False
            )
            |
            filtered["companyName"].astype(str).str.contains(
                search, case=False, na=False
            )
            |
            filtered["tagsAndSkills"].astype(str).str.contains(
                search, case=False, na=False
            )
        )

        filtered = filtered[mask]

    # Get every unique non-empty location

    locations = sorted(
        df["jobLocation"]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda x: x != ""]
        .unique()
        .tolist()
    )

    if locations:

        selected_location = st.selectbox(
            "Filter by Location",
            ["All"] + locations
        )

        if selected_location != "All":

            filtered = filtered[
                filtered["jobLocation"].astype(str).str.strip()
                == selected_location
            ]

    else:

        st.warning(
            "No location data found. Check the location column "
            "in your original dataset."
        )

    st.write(f"Matching jobs: {len(filtered)}")

    st.dataframe(filtered, use_container_width=True)

    # CSV Download

    csv_data = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download Job Records as CSV",
        data=csv_data,
        file_name="job_openings.csv",
        mime="text/csv",
        key="download_jobs_csv"
    )
