"""VADER sentiment with explicit transport keywords for administrator review."""
import re
from collections import Counter
from functools import cached_property
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class FeedbackSentimentEngine:
    TOPIC_KEYWORDS = {
        "PUNCTUALITY": ["late", "delay", "delayed", "timing", "schedule", "punctual", "on time", "wait", "missed"],
        "DRIVING_SAFETY": ["rash", "reckless", "speeding", "brake", "braking", "unsafe", "accident"],
        "COMFORT_AC": ["ac", "air conditioning", "heat", "hot", "broken", "dirty", "smell", "clean", "comfortable", "condition"],
        "OVERCROWDING": ["crowded", "overcrowded", "standing", "space", "seats", "full", "rush"],
    }
    _TOPIC_PATTERNS = {
        name: re.compile(r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b", re.IGNORECASE)
        for name, words in TOPIC_KEYWORDS.items()
    }

    @cached_property
    def vader(self):
        analyzer = SentimentIntensityAnalyzer()
        analyzer.lexicon.update({
            "reckless": -3.0,
            "unsafe": -3.0,
            "overcrowded": -2.2,
            "punctual": 2.2,
            "delayed": -1.8,
            "late": -1.5,
        })
        return analyzer

    def _detect_topics(self, text: str) -> list[str]:
        return [name for name, pattern in self._TOPIC_PATTERNS.items() if pattern.search(text)] or ["GENERAL"]

    def analyze_feedback(self, text: str, star_rating: int = 3) -> dict:
        compound = self.vader.polarity_scores(text)["compound"]
        score = round(max(-1, min(1, 0.8 * compound + 0.2 * (star_rating - 3) / 2)), 3)
        return {
            "sentiment_score": score,
            "sentiment_label": "POSITIVE" if score > 0.15 else "NEGATIVE" if score < -0.15 else "NEUTRAL",
            "vader_compound": compound,
            "detected_topics": self._detect_topics(text),
            "word_count": len(text.split()),
            "requires_admin_review": score < -0.4 or star_rating <= 2,
            "method": "VADER compound (80%) + normalized star rating (20%) with keyword topic tagging.",
        }

    def generate_fleet_sentiment_summary(self, feedback_list: list) -> dict:
        distribution = {"POSITIVE": 0, "NEUTRAL": 0, "NEGATIVE": 0}
        topic_counts: Counter[str] = Counter()
        flagged_for_review = 0
        scores: list[float] = []
        for row in feedback_list:
            label = row.get("sentiment_label", "NEUTRAL")
            distribution[label] = distribution.get(label, 0) + 1
            comment = row.get("comment", "")
            rating = row.get("rating", 3)
            for topic in self._detect_topics(comment):
                topic_counts[topic] += 1
            score = row.get("sentiment_score")
            if score is None:
                score = self.analyze_feedback(comment, rating)["sentiment_score"]
            scores.append(score)
            if score < -0.4 or rating <= 2:
                flagged_for_review += 1
        average = round(sum(scores) / len(scores), 3) if scores else None
        return {
            "average_sentiment_score": average,
            "sentiment_distribution": distribution,
            "topic_counts": dict(topic_counts.most_common()),
            "flagged_for_admin_review": flagged_for_review,
            "total_reviews": len(scores),
            "satisfaction_index_percent": round((average + 1) / 2 * 100, 1) if average is not None else None,
        }


nlp_engine = FeedbackSentimentEngine()
