
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from urllib.parse import quote_plus
import uuid

# ==========================================
# 1. CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Indian Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("🇮🇳 Indian Job Market Intelligence")
st.caption("Discover, analyse and manage job opportunities.")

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
    "jobDescription",
    "applicationURL",
    "applicationStatus"
]

STATUSES = [
    "Not Applied",
    "Applied",
    "Interview",
    "Rejected",
    "Offer Received"
]


# ==========================================
# 2. DATA MANAGEMENT
# ==========================================

def load_data():

    if DATA_FILE.exists():
        data = pd.read_csv(DATA_FILE)

    elif INITIAL_FILE.exists():
        data = pd.read_csv(INITIAL_FILE)

    else:
        data = pd.DataFrame(columns=COLUMNS)

    for col in COLUMNS:
        if col not in data.columns:
            data[col] = (
                "Not Applied"
                if col == "applicationStatus"
                else ""
            )

    data["job_id"] = (
        data["job_id"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    missing = data["job_id"].eq("")
    duplicate = data["job_id"].duplicated(keep="first")
    generate = missing | duplicate

    data.loc[generate, "job_id"] = [
        str(uuid.uuid4())[:8]
        for _ in range(generate.sum())
    ]

    data["applicationStatus"] = (
        data["applicationStatus"]
        .fillna("Not Applied")
        .replace("", "Not Applied")
    )

    return data[COLUMNS].copy()


def save_data(data):
    data.to_csv(DATA_FILE, index=False)


def safe_number(value):

    number = pd.to_numeric(value, errors="coerce")

    return 0 if pd.isna(number) else int(number)


def valid_url(url):

    return url.startswith(("https://", "http://"))


if "jobs" not in st.session_state:

    st.session_state.jobs = load_data()

df = st.session_state.jobs


# ==========================================
# 3. NAVIGATION
# ==========================================

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Job Opening",
        "Manage Jobs",
        "Search & Apply",
        "Application Tracker"
    ]
)


# ==========================================
# 4. DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.header("Job Market Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Job Openings", len(df))

    c2.metric(
        "Companies",
        df["companyName"].replace("", pd.NA).nunique()
    )

    c3.metric(
        "Locations",
        df["jobLocation"].replace("", pd.NA).nunique()
    )

    applications = df[
        df["applicationStatus"].isin(
            ["Applied", "Interview", "Rejected", "Offer Received"]
        )
    ]

    c4.metric("My Applications", len(applications))

    if not df.empty:

        left, right = st.columns(2)

        with left:

            st.subheader("Top Job Roles")

            roles = (
                df["title"]
                .replace("", pd.NA)
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )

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

            locations = (
                df["jobLocation"]
                .replace("", pd.NA)
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )

            locations.columns = ["Location", "Openings"]

            fig = px.bar(
                locations,
                x="Openings",
                y="Location"
            )

            st.plotly_chart(fig, use_container_width=True)

        st.subheader("My Application Status Overview")

        if not applications.empty:

            status_counts = (
                applications["applicationStatus"]
                .value_counts()
                .reset_index()
            )

            status_counts.columns = ["Status", "Applications"]

            fig = px.pie(
                status_counts,
                names="Status",
                values="Applications",
                hole=0.4
            )

            st.plotly_chart(fig, use_container_width=True)

        else:

            st.info(
                "Your application statistics will appear "
                "when you start tracking applications."
            )

        st.subheader("Latest Job Records")

        st.dataframe(
            df.head(20),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No job records available.")


# ==========================================
# 5. ADD JOB OPENING
# ==========================================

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

        currency = st.selectbox("Currency", ["INR", "USD"])

        description = st.text_area("Job Description")

        application_url = st.text_input(
            "Application URL",
            placeholder="https://company.com/careers"
        )

        application_status = st.selectbox(
            "Application Status",
            STATUSES
        )

        submitted = st.form_submit_button("Add Job Opening")

        if submitted:

            if not title.strip() or not company.strip() or not location.strip():

                st.error("Please enter title, company and location.")

            elif max_exp < min_exp or max_salary < min_salary:

                st.error("Maximum values cannot be lower than minimum values.")

            elif application_url.strip() and not valid_url(application_url.strip()):

                st.error("Enter a valid application URL.")

            else:

                new_job = {
                    "job_id": str(uuid.uuid4())[:8],
                    "title": title.strip(),
                    "companyName": company.strip(),
                    "jobLocation": location.strip(),
                    "tagsAndSkills": skills,
                    "minimumExperience": min_exp,
                    "maximumExperience": max_exp,
                    "minimumSalary": min_salary,
                    "maximumSalary": max_salary,
                    "currency": currency,
                    "jobDescription": description,
                    "applicationURL": application_url.strip(),
                    "applicationStatus": application_status
                }

                df = pd.concat(
                    [df, pd.DataFrame([new_job])],
                    ignore_index=True
                )

                st.session_state.jobs = df
                save_data(df)

                st.success("Job opening added successfully!")

                st.rerun()


# ==========================================
# 6. MANAGE JOBS
# ==========================================

elif menu == "Manage Jobs":

    st.header("Manage Job Openings")

    if df.empty:

        st.info("No jobs available.")

    else:

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        selected_id = st.selectbox(
            "Select Job ID",
            df["job_id"].astype(str).tolist()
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

            new_min_exp = st.number_input(
                "Minimum Experience",
                min_value=0,
                value=safe_number(selected["minimumExperience"])
            )

            new_max_exp = st.number_input(
                "Maximum Experience",
                min_value=0,
                value=safe_number(selected["maximumExperience"])
            )

            new_min_salary = st.number_input(
                "Minimum Salary",
                min_value=0,
                value=safe_number(selected["minimumSalary"])
            )

            new_max_salary = st.number_input(
                "Maximum Salary",
                min_value=0,
                value=safe_number(selected["maximumSalary"])
            )

            new_currency = st.selectbox(
                "Currency",
                ["INR", "USD"],
                index=0 if str(selected["currency"]) != "USD" else 1
            )

            new_description = st.text_area(
                "Job Description",
                str(selected["jobDescription"])
            )

            new_url = st.text_input(
                "Application URL",
                str(selected["applicationURL"])
            )

            current_status = str(selected["applicationStatus"])

            status_index = (
                STATUSES.index(current_status)
                if current_status in STATUSES else 0
            )

            new_status = st.selectbox(
                "Application Status",
                STATUSES,
                index=status_index
            )

            update = st.form_submit_button("Save Changes")

            if update:

                if not new_title.strip() or not new_company.strip() or not new_location.strip():

                    st.error("Title, company and location are required.")

                elif new_max_exp < new_min_exp or new_max_salary < new_min_salary:

                    st.error("Maximum values cannot be lower than minimum values.")

                elif new_url.strip() and not valid_url(new_url.strip()):

                    st.error("Enter a valid application URL.")

                else:

                    idx = df.index[
                        df["job_id"].astype(str) == selected_id
                    ][0]

                    df.loc[idx, "title"] = new_title
                    df.loc[idx, "companyName"] = new_company
                    df.loc[idx, "jobLocation"] = new_location
                    df.loc[idx, "tagsAndSkills"] = new_skills
                    df.loc[idx, "minimumExperience"] = new_min_exp
                    df.loc[idx, "maximumExperience"] = new_max_exp
                    df.loc[idx, "minimumSalary"] = new_min_salary
                    df.loc[idx, "maximumSalary"] = new_max_salary
                    df.loc[idx, "currency"] = new_currency
                    df.loc[idx, "jobDescription"] = new_description
                    df.loc[idx, "applicationURL"] = new_url.strip()
                    df.loc[idx, "applicationStatus"] = new_status

                    st.session_state.jobs = df
                    save_data(df)

                    st.success("Job updated successfully!")

                    st.rerun()

        st.divider()

        if st.button("Delete Selected Job", type="primary"):

            df = df[
                df["job_id"].astype(str) != selected_id
            ].copy()

            st.session_state.jobs = df
            save_data(df)

            st.success("Job deleted successfully!")

            st.rerun()


# ==========================================
# 7. SEARCH & APPLY
# ==========================================

elif menu == "Search & Apply":

    st.header("Discover and Apply for Jobs")

    search = st.text_input(
        "Search by job title, company or skills"
    )

    filtered = df.copy()

    if search:

        mask = (
            filtered["title"].astype(str).str.contains(
                search, case=False, na=False, regex=False
            )
            |
            filtered["companyName"].astype(str).str.contains(
                search, case=False, na=False, regex=False
            )
            |
            filtered["tagsAndSkills"].astype(str).str.contains(
                search, case=False, na=False, regex=False
            )
        )

        filtered = filtered[mask]

    # Show every available location

    locations = sorted(
        df["jobLocation"]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda x: x != ""]
        .unique()
        .tolist()
    )

    selected_location = st.selectbox(
        "Filter by Location",
        ["All"] + locations
    )

    if selected_location != "All":

        filtered = filtered[
            filtered["jobLocation"].astype(str).str.strip()
            == selected_location
        ]

    st.write(f"Matching jobs: {len(filtered)}")

    if not filtered.empty:

        st.dataframe(
            filtered[
                [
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
                    "applicationStatus"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("View Job Details and Apply")

        selected_id = st.selectbox(
            "Select a job",
            filtered["job_id"].astype(str).tolist(),
            format_func=lambda x: (
                f"{filtered.loc[filtered['job_id'].astype(str) == x, 'title'].iloc[0]}"
                f" - {filtered.loc[filtered['job_id'].astype(str) == x, 'companyName'].iloc[0]}"
            )
        )

        job = filtered[
            filtered["job_id"].astype(str) == selected_id
        ].iloc[0]

        st.subheader(str(job["title"]))

        st.write("**Company:**", job["companyName"])

        st.write("**Location:**", job["jobLocation"])

        st.write("**Skills:**", job["tagsAndSkills"])

        st.write(
            "**Experience:**",
            f"{job['minimumExperience']} - "
            f"{job['maximumExperience']} years"
        )

        st.write(
            "**Salary:**",
            f"{job['minimumSalary']} - "
            f"{job['maximumSalary']} {job['currency']}"
        )

        st.write("**Job Description:**")

        st.write(job["jobDescription"])

        st.write(
            "**Current Status:**",
            job["applicationStatus"]
        )

        st.divider()

        # APPLY BUTTON LOGIC

        application_url = str(job["applicationURL"]).strip()

        if application_url and valid_url(application_url):

            st.link_button(
                "🚀 Apply Now",
                application_url,
                type="primary"
            )

        else:

            search_query = quote_plus(
                f"{job['title']} {job['companyName']} official careers apply"
            )

            google_url = (
                f"https://www.google.com/search?q={search_query}"
            )

            st.link_button(
                "🔎 Find Application Link",
                google_url,
                type="primary"
            )

            st.caption(
                "Search for the company's official application page. "
                "Verify the vacancy before applying."
            )

        st.divider()

        # UPDATE APPLICATION STATUS

        st.subheader("Update Application Status")

        current_status = str(job["applicationStatus"])

        new_status = st.selectbox(
            "Select your application status",
            STATUSES,
            index=(
                STATUSES.index(current_status)
                if current_status in STATUSES else 0
            ),
            key=f"status_{selected_id}"
        )

        if st.button("Save Application Status", type="primary"):

            idx = df.index[
                df["job_id"].astype(str) == selected_id
            ][0]

            df.loc[idx, "applicationStatus"] = new_status

            st.session_state.jobs = df
            save_data(df)

            st.success(
                f"Application status updated to {new_status}!"
            )

            st.rerun()

    else:

        st.info("No matching jobs found.")

    st.divider()

    st.download_button(
        "📥 Download Job Records as CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="job_openings.csv",
        mime="text/csv"
    )


# ==========================================
# 8. APPLICATION TRACKER
# ==========================================

elif menu == "Application Tracker":

    st.header("My Application Tracker")

    st.caption("Track the progress of your job applications.")

    my_applications = df[
        df["applicationStatus"].isin(
            ["Applied", "Interview", "Rejected", "Offer Received"]
        )
    ].copy()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Applications", len(my_applications))

    c2.metric(
        "Interviews",
        (my_applications["applicationStatus"] == "Interview").sum()
    )

    c3.metric(
        "Rejected",
        (my_applications["applicationStatus"] == "Rejected").sum()
    )

    c4.metric(
        "Offers Received",
        (my_applications["applicationStatus"] == "Offer Received").sum()
    )

    st.divider()

    if my_applications.empty:

        st.info(
            "No applications tracked yet. "
            "Go to Search & Apply and update your status."
        )

    else:

        st.subheader("My Applications")

        status_filter = st.selectbox(
            "Filter Application Status",
            [
                "All",
                "Applied",
                "Interview",
                "Rejected",
                "Offer Received"
            ]
        )

        tracker = my_applications.copy()

        if status_filter != "All":

            tracker = tracker[
                tracker["applicationStatus"] == status_filter
            ]

        st.dataframe(
            tracker[
                [
                    "job_id",
                    "title",
                    "companyName",
                    "jobLocation",
                    "applicationStatus",
                    "applicationURL"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Application Summary")

        summary = (
            my_applications["applicationStatus"]
            .value_counts()
            .reindex(
                [
                    "Applied",
                    "Interview",
                    "Rejected",
                    "Offer Received"
                ],
                fill_value=0
            )
            .reset_index()
        )

        summary.columns = ["Status", "Applications"]

        fig = px.bar(
            summary,
            x="Status",
            y="Applications",
            text="Applications",
            title="My Application Progress"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.success(
            f"You are currently tracking "
            f"{len(my_applications)} applications."
        )
