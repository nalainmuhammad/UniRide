from django.core.management.base import BaseCommand
from transit.models import Feedback
from ids_analytics.sentiment_engine import nlp_engine

class Command(BaseCommand):
    help="Recompute sentiment from saved feedback using the current NLP model."
    def handle(self,*args,**options):
        records=list(Feedback.objects.all())
        for record in records:
            result=nlp_engine.analyze_feedback(record.comment,record.rating)
            record.sentiment_score=result["sentiment_score"]
            record.sentiment_label=result["sentiment_label"]
        Feedback.objects.bulk_update(records,["sentiment_score","sentiment_label"],batch_size=500)
        self.stdout.write(f"Recomputed {len(records)} feedback records.")

