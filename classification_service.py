#!/usr/bin/env python3

import os
import joblib
import logging
from typing import Optional, Tuple
from text_extraction import extract_text_from_file

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CVClassificationService:

    def __init__(self, model_dir="models"):

        self.model_dir = model_dir
        self.vectorizer = None
        self.classifier = None
        self.is_loaded = False

        self.load_models()

    def load_models(self) -> bool:

        try:
            vectorizer_path = os.path.join(self.model_dir, "vectorizer.joblib")
            classifier_path = os.path.join(self.model_dir, "classifier.joblib")

            if not os.path.exists(vectorizer_path):
                logger.error(f"Vectorizer file not found: {vectorizer_path}")
                return False

            if not os.path.exists(classifier_path):
                logger.error(f"Classifier file not found: {classifier_path}")
                return False

            logger.info("Loading vectorizer and classifier...")
            self.vectorizer = joblib.load(vectorizer_path)
            self.classifier = joblib.load(classifier_path)

            self.is_loaded = True
            logger.info("✅ Models loaded successfully!")

            logger.info(f"Vectorizer vocabulary size: {len(self.vectorizer.vocabulary_)}")
            logger.info(f"Classifier classes: {list(self.classifier.classes_)}")

            return True

        except Exception as e:
            logger.error(f"Failed to load models: {str(e)}")
            self.is_loaded = False
            return False

    def predict_from_text(self, text: str) -> Optional[Tuple[str, float]]:

        if not self.is_loaded:
            logger.error("Models not loaded. Please call load_models() first.")
            return None

        if not text or len(text.strip()) < 10:
            logger.warning("Text is too short for classification")
            return None

        try:

            text_vector = self.vectorizer.transform([text])

            predicted_category = self.classifier.predict(text_vector)[0]

            probabilities = self.classifier.predict_proba(text_vector)[0]
            class_index = list(self.classifier.classes_).index(predicted_category)
            confidence_score = probabilities[class_index]

            logger.info(f"Predicted category: {predicted_category} (confidence: {confidence_score:.4f})")

            return predicted_category, confidence_score

        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            return None

    def predict_from_file(self, file_path: str) -> Optional[Tuple[str, float]]:

        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None

        try:

            logger.info(f"Extracting text from: {file_path}")
            extracted_text = extract_text_from_file(file_path)

            if not extracted_text:
                logger.error(f"Failed to extract text from: {file_path}")
                return None

            return self.predict_from_text(extracted_text)

        except Exception as e:
            logger.error(f"Failed to predict from file {file_path}: {str(e)}")
            return None

    def get_all_categories(self) -> list:

        if not self.is_loaded:
            logger.error("Models not loaded")
            return []

        return list(self.classifier.classes_)

    def get_prediction_probabilities(self, text: str) -> Optional[dict]:

        if not self.is_loaded:
            logger.error("Models not loaded")
            return None

        if not text or len(text.strip()) < 10:
            logger.warning("Text is too short for classification")
            return None

        try:

            text_vector = self.vectorizer.transform([text])

            probabilities = self.classifier.predict_proba(text_vector)[0]

            result = {}
            for i, category in enumerate(self.classifier.classes_):
                result[category] = float(probabilities[i])

            result = dict(sorted(result.items(), key=lambda x: x[1], reverse=True))

            return result

        except Exception as e:
            logger.error(f"Failed to get probabilities: {str(e)}")
            return None

_classification_service = None

def get_classification_service() -> CVClassificationService:

    global _classification_service
    if _classification_service is None:
        _classification_service = CVClassificationService()
    return _classification_service

def classify_cv_text(text: str) -> Optional[Tuple[str, float]]:

    service = get_classification_service()
    return service.predict_from_text(text)

def classify_cv_file(file_path: str) -> Optional[Tuple[str, float]]:

    service = get_classification_service()
    return service.predict_from_file(file_path)

if __name__ == "__main__":

    print("🧪 Testing CV Classification Service...")

    service = CVClassificationService()

    if service.is_loaded:
        print(f"✅ Service loaded successfully!")
        print(f"Available categories: {service.get_all_categories()}")

        sample_text = """
        John Doe
        Senior Java Developer

        Experience:
        - 5+ years of Java development experience
        - Proficient in Spring Boot, Hibernate, Maven
        - Experience with microservices architecture
        - Strong knowledge of REST APIs and database design
        - Worked with MySQL, PostgreSQL

        Skills:
        Java, Spring Boot, Hibernate, Maven, MySQL, PostgreSQL, REST API
        """

        result = service.predict_from_text(sample_text)
        if result:
            category, confidence = result
            print(f"\n📊 Prediction: {category} (confidence: {confidence:.4f})")

            probabilities = service.get_prediction_probabilities(sample_text)
            if probabilities:
                print("\n📈 All probabilities:")
                for cat, prob in probabilities.items():
                    print(f"  {cat}: {prob:.4f}")
        else:
            print("❌ Prediction failed")
    else:
        print("❌ Failed to load service")