
import pandas as pd
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def match_resume(uploaded_file, jobs):

    # Extract text from PDF resume
    reader = PdfReader(uploaded_file)

    resume_text = " ".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    if not resume_text.strip():
        return pd.DataFrame()

    # Prepare job descriptions
    job_text = (
        jobs["title"].fillna("").astype(str) + " " +
        jobs["tagsAndSkills"].fillna("").astype(str) + " " +
        jobs["jobDescription"].fillna("").astype(str)
    )

    # Compare resume with jobs
    documents = [resume_text] + job_text.tolist()

    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=20000
    )

    matrix = vectorizer.fit_transform(documents)

    scores = cosine_similarity(
        matrix[0:1],
        matrix[1:]
    ).flatten()

    # Add matching percentage
    results = jobs.copy()
    results["Match Score"] = (scores * 100).round(2)

    # Show best matching jobs first
    results = results.sort_values(
        "Match Score",
        ascending=False
    )

    return results
