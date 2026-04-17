from analytics.queries import (
    total_screenings,
    risk_distribution,
    daily_screenings,
    feedback_accuracy
)


def get_analytics_summary():
    return {
        "total_screenings": total_screenings(),
        "risk_distribution": risk_distribution(),
        "daily_screenings": daily_screenings(),
        "feedback_accuracy": feedback_accuracy()
    }
