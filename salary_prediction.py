
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neighbors import KNeighborsRegressor

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from xgboost import XGBRegressor


# ==========================================
# 1. LOAD DATA
# ==========================================

print("Loading dataset...")

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "processed" / "jobs_cleaned.csv"

if not DATA_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

df = pd.read_csv(DATA_FILE)

print("Dataset shape:", df.shape)


# ==========================================
# 2. PREPARE COLUMNS
# ==========================================

if "jobLocation" in df.columns and "location" not in df.columns:
    df.rename(columns={"jobLocation": "location"}, inplace=True)

required_columns = [
    "title",
    "location",
    "minimumExperience",
    "maximumExperience",
    "minimumSalary",
    "maximumSalary",
    "tagsAndSkills"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")


# ==========================================
# 3. CLEAN DATA
# ==========================================

for col in [
    "minimumSalary",
    "maximumSalary",
    "minimumExperience",
    "maximumExperience"
]:
    df[col] = pd.to_numeric(
        df[col].astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    )

df = df.dropna(
    subset=["minimumSalary", "maximumSalary"]
).copy()

df = df[
    (df["minimumSalary"] > 0) &
    (df["maximumSalary"] >= df["minimumSalary"])
].copy()

df["averageSalary"] = (
    df["minimumSalary"] + df["maximumSalary"]
) / 2

df["title"] = df["title"].fillna("Unknown").astype(str)
df["location"] = df["location"].fillna("Unknown").astype(str)
df["tagsAndSkills"] = df["tagsAndSkills"].fillna("").astype(str)

print("Usable records:", len(df))

if len(df) < 30:
    raise ValueError("Not enough valid salary records to train the models.")


# ==========================================
# 4. FEATURES AND TARGET
# ==========================================

features = [
    "title",
    "location",
    "minimumExperience",
    "maximumExperience",
    "tagsAndSkills"
]

X = df[features]
y = df["averageSalary"]


# ==========================================
# 5. TRAIN TEST SPLIT
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# ==========================================
# 6. PREPROCESSING
# ==========================================

categorical_features = ["title", "location"]
numeric_features = [
    "minimumExperience",
    "maximumExperience"
]

preprocessor = ColumnTransformer(
    transformers=[
        (
            "categorical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encoder", OneHotEncoder(handle_unknown="ignore"))
            ]),
            categorical_features
        ),
        (
            "numeric",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler())
            ]),
            numeric_features
        ),
        (
            "skills",
            TfidfVectorizer(max_features=500),
            "tagsAndSkills"
        )
    ]
)


# ==========================================
# 7. DEFINE SIX ML MODELS
# ==========================================

models = {
    "Decision Tree": DecisionTreeRegressor(
        max_depth=15,
        random_state=42
    ),

    "Random Forest": RandomForestRegressor(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    ),

    "Extra Trees": ExtraTreesRegressor(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    ),

    "Ridge Regression": Ridge(
        alpha=1.0
    ),

    "K-Nearest Neighbors": KNeighborsRegressor(
        n_neighbors=5,
        weights="distance",
        n_jobs=-1
    ),

    "XGBoost": XGBRegressor(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=6,
        random_state=42,
        n_jobs=-1
    )
}


# ==========================================
# 8. TRAIN AND EVALUATE MODELS
# ==========================================

results = []
trained_models = {}

for name, regressor in models.items():

    print(f"\nTraining {name}...")

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", regressor)
    ])

    try:
        pipeline.fit(X_train, y_train)

        predictions = pipeline.predict(X_test)

        mae = mean_absolute_error(y_test, predictions)

        rmse = np.sqrt(
            mean_squared_error(y_test, predictions)
        )

        r2 = r2_score(y_test, predictions)

        results.append({
            "Model": name,
            "MAE": mae,
            "RMSE": rmse,
            "R2 Score": r2
        })

        trained_models[name] = pipeline

        print("MAE:", round(mae, 2))
        print("RMSE:", round(rmse, 2))
        print("R2 Score:", round(r2, 4))

    except Exception as error:
        print(f"{name} failed: {error}")


# ==========================================
# 9. COMPARE MODELS
# ==========================================

if not results:
    raise RuntimeError(
        "All models failed. Check the dataset and dependencies.")

comparison = pd.DataFrame(results)

comparison = comparison.sort_values(
    by="MAE",
    ascending=True
).reset_index(drop=True)

print("\n========== MODEL COMPARISON ==========")

print(comparison.to_string(index=False))


# ==========================================
# 10. SELECT BEST MODEL
# ==========================================

best_model_name = comparison.iloc[0]["Model"]

best_model = trained_models[best_model_name]

print("\nBest Model:", best_model_name)

print(
    "Best MAE:",
    round(comparison.iloc[0]["MAE"], 2)
)


# ==========================================
# 11. SAVE MODELS AND REPORT
# ==========================================

joblib.dump(
    best_model,
    BASE_DIR / "best_salary_model.pkl"
)

joblib.dump(
    trained_models,
    BASE_DIR / "all_salary_models.pkl"
)

comparison.to_csv(
    BASE_DIR / "model_comparison.csv",
    index=False
)

with open(BASE_DIR / "best_salary_model_name.txt", "w") as file:
    file.write(best_model_name)

print("\n========== SAVING COMPLETED ==========")
print("Best model saved: best_salary_model.pkl")
print("All models saved: all_salary_models.pkl")
print("Comparison saved: model_comparison.csv")
print("Best model name saved: best_salary_model_name.txt")
