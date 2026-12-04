"""
Trains a classic ML sector classifier (TF-IDF + Logistic Regression) on the
hand-reviewed labels in ml/label_data.csv, reports precision/recall/F1,
saves the model, and fills in the `sector` column for every article in the database.
"""
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

import config
from ingest.database import get_articles, update_article

_model = None  # loaded once, then reused by predict_sector()


def build_pipeline() -> Pipeline:
    """TF-IDF turns text into word-weight vectors; logistic regression picks the sector."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=5000, stop_words="english")),
        # "Other" is ~half the labels; balanced weights stop the model from
        # simply predicting "Other" for everything (macro F1 0.20 -> 0.69 in 5-fold CV)
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])


def load_training_data() -> tuple[list[str], list[str]]:
    """Read the labelled CSV and join title + text into one input string."""
    df = pd.read_csv(config.LABEL_CSV).dropna(subset=["sector"])
    texts = (df["title"].fillna("") + ". " + df["text"].fillna("")).tolist()
    return texts, df["sector"].tolist()


def train_and_evaluate() -> Pipeline:
    """80/20 split, train, print the scores, then retrain on all data and save."""
    texts, labels = load_training_data()
    # Stratify keeps sector proportions equal in train and test,
    # but needs at least 2 examples per sector.
    counts = pd.Series(labels).value_counts()
    stratify = labels if counts.min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=stratify)

    model = build_pipeline().fit(X_train, y_train)
    predictions = model.predict(X_test)
    print(f"Trained on {len(X_train)} articles, tested on {len(X_test)}")
    print(f"Accuracy: {accuracy_score(y_test, predictions):.2f}\n")
    print(classification_report(y_test, predictions, zero_division=0))

    # With ~200 labels one 20% split is noisy, so also report 5-fold cross-validation
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_f1 = cross_val_score(build_pipeline(), texts, labels, cv=folds, scoring="f1_macro")
    print(f"5-fold cross-validation macro F1: {cv_f1.mean():.2f} (+/- {cv_f1.std():.2f})")

    # The scores above are our honest estimate; for the saved model we use all labels.
    final_model = build_pipeline().fit(texts, labels)
    joblib.dump(final_model, config.MODEL_PATH)
    print(f"Saved model to {config.MODEL_PATH}")
    return final_model


def ensure_model() -> None:
    """Train the model if the .joblib file is missing (it is git-ignored,
    so a fresh clone or a cloud deploy trains it from label_data.csv in a second)."""
    if not config.MODEL_PATH.exists() and config.LABEL_CSV.exists():
        print("No sector model yet, training one from ml/label_data.csv...")
        train_and_evaluate()


def predict_sector(text: str) -> str:
    """Predict the sector of one article. Returns 'Other' if no model is trained yet."""
    global _model
    if _model is None:
        if not config.MODEL_PATH.exists():
            print("No sector model found. Run: python -m ml.train_classifier")
            return "Other"
        _model = joblib.load(config.MODEL_PATH)
    return _model.predict([text])[0]


def label_all_articles() -> None:
    """Fill in the sector column for every article in the database."""
    articles = get_articles()
    for article in articles:
        text = f"{article['title']}. {article['text'] or ''}"
        update_article(article["id"], {"sector": predict_sector(text)})
    print(f"Updated sector for {len(articles)} articles in the database")


if __name__ == "__main__":
    _model = train_and_evaluate()
    label_all_articles()
