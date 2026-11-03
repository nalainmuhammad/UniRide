"""VADER sentiment with explicit transport keywords and fitted LDA topic discovery."""
import re
from collections import Counter
from functools import cached_property
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer

class FeedbackSentimentEngine:
    TOPIC_KEYWORDS={
        "PUNCTUALITY":["late","delay","delayed","timing","schedule","punctual","on time","wait","missed"],
        "DRIVING_SAFETY":["rash","reckless","speeding","brake","braking","unsafe","accident"],
        "COMFORT_AC":["ac","air conditioning","heat","hot","broken","dirty","smell","clean","comfortable"],
        "OVERCROWDING":["crowded","overcrowded","standing","space","seats","full","rush"],
    }
    @cached_property
    def vader(self):
        analyzer=SentimentIntensityAnalyzer()
        analyzer.lexicon.update({"reckless":-3.0,"unsafe":-3.0,"overcrowded":-2.2,"punctual":2.2,"delayed":-1.8,"late":-1.5})
        return analyzer

    def analyze_feedback(self,text: str,star_rating: int=3) -> dict:
        compound=self.vader.polarity_scores(text)["compound"]
        score=round(max(-1,min(1,.8*compound+.2*(star_rating-3)/2)),3)
        topics=[name for name,words in self.TOPIC_KEYWORDS.items() if any(re.search(r"\b"+re.escape(w)+r"\b",text.lower()) for w in words)]
        return {"sentiment_score":score,"sentiment_label":"POSITIVE" if score>.15 else "NEGATIVE" if score<-.15 else "NEUTRAL",
            "vader_compound":compound,"detected_topics":topics or ["GENERAL"],"word_count":len(text.split()),
            "requires_admin_review":score<-.4 or star_rating<=2,"method":"VADER compound (80%) + normalized star rating (20%); transport lexicon additions."}

    def generate_fleet_sentiment_summary(self,feedback_list: list) -> dict:
        distribution={"POSITIVE":0,"NEUTRAL":0,"NEGATIVE":0}
        for row in feedback_list:
            label=row.get("sentiment_label","NEUTRAL")
            distribution[label]=distribution.get(label,0)+1
        scores=[r.get("sentiment_score",0) for r in feedback_list]
        average=round(sum(scores)/len(scores),3) if scores else None
        return {"average_sentiment_score":average,"sentiment_distribution":distribution,"total_reviews":len(scores),
            "satisfaction_index_percent":round((average+1)/2*100,1) if average is not None else None}

    def discover_topics(self,comments: list[str]) -> dict:
        texts=[t.strip() for t in comments if t and len(t.split())>=3]
        if len(texts)<5:
            return {"status":"INSUFFICIENT_DATA","topics":[]}
        vectorizer=CountVectorizer(stop_words="english",min_df=2,max_features=500,ngram_range=(1,2))
        try:
            matrix=vectorizer.fit_transform(texts)
        except ValueError:
            return {"status":"INSUFFICIENT_VOCABULARY","topics":[]}
        count=min(4,len(texts),matrix.shape[1])
        model=LatentDirichletAllocation(n_components=count,max_iter=20,random_state=42,learning_method="batch")
        distribution=model.fit_transform(matrix)
        terms=vectorizer.get_feature_names_out()
        dominant=Counter(distribution.argmax(axis=1).tolist())
        return {"status":"FITTED","method":"LatentDirichletAllocation (bag of words/bigrams)","documents":len(texts),"distinct_comments":len(set(texts)),
            "topics":[{"topic":i+1,"top_terms":[str(terms[j]) for j in component.argsort()[-6:][::-1]],"dominant_documents":dominant.get(i,0)}
                for i,component in enumerate(model.components_)],
            "limitations":"Exploratory themes; repeated synthetic comments limit generalization. Topic labels require human interpretation."}

nlp_engine=FeedbackSentimentEngine()

