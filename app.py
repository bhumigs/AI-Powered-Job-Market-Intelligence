
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import uuid

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("🇮🇳 Indian Job Market Intelligence")
st.caption("Add, manage and analyse job openings.")

# ---------------- FILE PATHS ----------------

DATA_DIR = Path("app_data")
DATA_DIR.mkdir(exist_ok=True)

DATA_FILE = DATA_DIR / "job_openings.csv"
INITIAL_FILE = Path("data/processed/jobs_cleaned.csv")

COLUMNS = [
    "job_id",
    "title",
    "companyName",
    "jobLocation",
    "tagsAndSkills",
    "minimumExperience",
    "maximumExperience",
    "minimumSalary",
    "maximumSalary",
    "currency",
    "jobDescription"
]


# ---------------- LOAD DATA ----------------

def load_data():

    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)

    elif INITIAL_FILE.exists():
        df = pd.read_csv(INITIAL_FILE)

    else:
        df = pd.DataFrame(columns=COLUMNS)

    # Detect alternative location column names

    column_lookup = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    location_aliases = [
        "joblocation",
        "job_location",
        "location",
        "city",
        "job_city"
    ]

    location_col = next(
        (
            column_lookup[name]
            for name in location_aliases
            if name in column_lookup
            and df[column_lookup[name]].notna().any()
        ),
        None
    )

    if location_col and location_col != "jobLocation":

        if "jobLocation" not in df.columns:
            df["jobLocation"] = df[location_col]

        else:
            existing = (
                df["jobLocation"]
                .fillna("")
                .astype(str)
                .str.strip()
            )

            df["jobLocation"] = existing.where(
                existing != "",
                df[location_col]
            )

    # Create missing columns

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    # Generate IDs for missing or duplicate job IDs

    df["job_id"] = df["job_id"].fillna("").astype(str).str.strip()

    duplicate_ids = df["job_id"].duplicated(keep="first")

    missing_ids = df["job_id"].eq("")

    ids_to_generate = missing_ids | duplicate_ids

    df.loc[ids_to_generate, "job_id"] = [
        str(uuid.uuid4())[:8]
        for _ in range(ids_to_generate.sum())
    ]

    df = df[COLUMNS].copy()

    # Save IDs permanently to the app's data file

    df.to_csv(DATA_FILE, index=False)

    return df


def save_data(df):
    df.to_csv(DATA_FILE, index=False)


# ---------------- SESSION STATE ----------------

if "jobs" not in st.session_state:
    st.session_state.jobs = load_data()

df = st.session_state.jobs


# ---------------- NAVIGATION ----------------

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Job Opening",
        "Manage Jobs",
        "Search Jobs"
    ]
)


# ==================================================
# DASHBOARD
# ==================================================

if menu == "Dashboard":

    st.header("Job Market Dashboard")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Job Openings", len(df))

    c2.metric(
        "Companies",
        df["companyName"].nunique()
    )

    valid_locations = (
        df["jobLocation"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    c3.metric(
        "Locations",
        valid_locations[valid_locations != ""].nunique()
    )

    if not df.empty:

        left, right = st.columns(2)

        with left:

            st.subheader("Top Job Roles")

            roles = (
                df["title"]
                .value_counts()
                .head(10)
                .reset_index()
            )

            roles.columns = ["Role", "Openings"]

            fig = px.bar(
                roles,
                x="Openings",
                y="Role",
                orientation="h",
                title="Top 10 Job Roles"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with right:

            st.subheader("Top Hiring Locations")

            location_data = (
                df["jobLocation"]
                .fillna("")
                .astype(str)
                .str.strip()
            )

            location_data = location_data[
                location_data != ""
            ]

            location_counts = (
                location_data
                .value_counts()
                .head(10)
                .reset_index()
            )

            location_counts.columns = [
                "Location",
                "Openings"
            ]

            fig = px.bar(
                location_counts,
                x="Location",
                y="Openings",
                title="Top 10 Hiring Locations"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.subheader("Latest Job Records")

        st.dataframe(
            df.head(20),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No job records available. Add your first job opening."
        )


# ==================================================
# ADD JOB OPENING
# ==================================================

elif menu == "Add Job Opening":

    st.header("Add a New Job Opening")

    with st.form("job_form"):

        title = st.text_input("Job Title")

        company = st.text_input("Company Name")

        location = st.text_input("Job Location")

        skills = st.text_area("Required Skills")

        col1, col2 = st.columns(2)

        min_exp = col1.number_input(
            "Minimum Experience (years)",
            min_value=0,
            max_value=50
        )

        max_exp = col2.number_input(
            "Maximum Experience (years)",
            min_value=0,
            max_value=50
        )

        col3, col4 = st.columns(2)

        min_salary = col3.number_input(
            "Minimum Salary",
            min_value=0
        )

        max_salary = col4.number_input(
            "Maximum Salary",
            min_value=0
        )

        currency = st.selectbox(
            "Currency",
            ["INR", "USD"]
        )

        description = st.text_area(
            "Job Description"
        )

        submitted = st.form_submit_button("Add Job")

        if submitted:

            if not title or not company or not location:

                st.error(
                    "Please enter job title, company and location."
                )

            elif max_exp < min_exp or max_salary < min_salary:

                st.error(
                    "Maximum values cannot be lower than minimum values."
                )

            else:

                new_job = {
                    "job_id": str(uuid.uuid4())[:8],
                    "title": title,
                    "companyName": company,
                    "jobLocation": location.strip(),
                    "tagsAndSkills": skills,
                    "minimumExperience": min_exp,
                    "maximumExperience": max_exp,
                    "minimumSalary": min_salary,
                    "maximumSalary": max_salary,
                    "currency": currency,
                    "jobDescription": description
                }

                df = pd.concat(
                    [
                        df,
                        pd.DataFrame([new_job])
                    ],
                    ignore_index=True
                )

                st.session_state.jobs = df

                save_data(df)

                st.success(
                    "Job opening added successfully!"
                )

                st.rerun()


# ==================================================
# MANAGE JOBS
# ==================================================

elif menu == "Manage Jobs":

    st.header("Manage Job Openings")

    if df.empty:

        st.info("No jobs available.")

    else:

        st.subheader("All Job Records")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        job_ids = df["job_id"].astype(str).tolist()

        selected_id = st.selectbox(
            "Select Job ID",
            job_ids
        )

        selected = df[
            df["job_id"].astype(str) == selected_id
        ].iloc[0]

        st.subheader("Edit Selected Job")

        with st.form("edit_form"):

            new_title = st.text_input(
                "Job Title",
                str(selected["title"])
            )

            new_company = st.text_input(
                "Company",
                str(selected["companyName"])
            )

            new_location = st.text_input(
                "Location",
                str(selected["jobLocation"])
            )

            new_skills = st.text_area(
                "Skills",
                str(selected["tagsAndSkills"])
            )

            update = st.form_submit_button(
                "Save Changes"
            )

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

                st.success(
                    "Job updated successfully!"
                )

                st.rerun()

        st.divider()

        if st.button(
            "Delete Selected Job",
            type="primary"
        ):

            df = df[
                df["job_id"].astype(str) != selected_id
            ].copy()

            st.session_state.jobs = df

            save_data(df)

            st.success("Job deleted successfully!")

            st.rerun()


# ==================================================
# SEARCH AND FILTER JOBS
# ==================================================

elif menu == "Search Jobs":

    st.header("Search and Filter Jobs")

    search = st.text_input(
        "Search by job title, company or skills"
    )

    filtered = df.copy()

    # Search functionality

    if search:

        mask = (
            filtered["title"]
            .astype(str)
            .str.contains(search, case=False, na=False)

            |

            filtered["companyName"]
            .astype(str)
            .str.contains(search, case=False, na=False)

            |

            filtered["tagsAndSkills"]
            .astype(str)
            .str.contains(search, case=False, na=False)
        )

        filtered = filtered[mask]

    # Get every unique location

    all_locations = (
        df["jobLocation"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    locations = sorted(
        all_locations[
            all_locations != ""
        ].unique().tolist()
    )

    # Location filter

    if locations:

        selected_location = st.selectbox(
            "Filter by Location",
            ["All"] + locations
        )

        if selected_location != "All":

            filtered = filtered[
                filtered["jobLocation"]
                .fillna("")
                .astype(str)
                .str.strip()
                == selected_location
            ]

    else:

        st.warning(
            "No location information found in the dataset."
        )

    # Display results

    st.write(
        f"Matching jobs: {len(filtered)}"
    )

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    # Download CSV

    csv_data = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="📥 Download Job Records as CSV",
        data=csv_data,
        file_name="job_openings.csv",
        mime="text/csv",
        key="download_jobs_csv"
    )
