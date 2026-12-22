
# ==================================================
# SEARCH AND APPLY
# ==================================================

elif menu == "Search & Apply":

    st.header("Discover and Apply for Jobs")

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

    st.write(f"Matching jobs: {len(filtered)}")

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

    if not filtered.empty:

        selected_id = st.selectbox(
            "Select a job",
            filtered["job_id"].astype(str).tolist(),
            format_func=lambda x: (
                f"{filtered.loc[filtered['job_id'].astype(str) == x, 'title'].iloc[0]}"
                f" - {filtered.loc[filtered['job_id'].astype(str) == x, 'companyName'].iloc[0]}"
            ),
            key="apply_job_select"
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
            "**Current Application Status:**",
            job["applicationStatus"]
        )

        application_url = str(
            job["applicationURL"]
        ).strip()

        if application_url.startswith(("https://", "http://")):

            st.link_button(
                "🚀 Apply Now",
                application_url,
                type="primary"
            )

            st.caption(
                "Submit your application on the company's website. "
                "Return here afterwards to update your status."
            )

        else:

            st.warning(
                "Application link unavailable. "
                "Add the genuine company application URL through Manage Jobs."
            )

        st.divider()

        st.subheader("Update Your Application Status")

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

        if st.button(
            "Save Application Status",
            type="primary",
            key=f"save_status_{selected_id}"
        ):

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

    csv_data = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "📥 Download Job Records as CSV",
        data=csv_data,
        file_name="job_openings.csv",
        mime="text/csv",
        key="download_jobs_csv"
    )
