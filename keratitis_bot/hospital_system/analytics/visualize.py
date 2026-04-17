import matplotlib.pyplot as plt
from dashboard import get_analytics_summary


def plot_daily_screenings(daily_data):
    dates = [row[0] for row in daily_data]
    counts = [row[1] for row in daily_data]

    plt.figure()
    plt.bar(dates, counts)
    plt.xlabel("Date")
    plt.ylabel("Number of Screenings")
    plt.title("Daily AI Eye Screenings")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()


def plot_risk_distribution(risk_data):
    labels = list(risk_data.keys())
    sizes = list(risk_data.values())

    plt.figure()
    plt.pie(sizes, labels=labels, autopct="%1.1f%%")
    plt.title("Risk Level Distribution")
    plt.show()


def plot_feedback_accuracy(feedback_data):
    labels = list(feedback_data.keys())
    counts = list(feedback_data.values())

    plt.figure()
    plt.bar(labels, counts)
    plt.xlabel("User Feedback")
    plt.ylabel("Count")
    plt.title("Patient Feedback Distribution")
    plt.show()


def show_all_analytics():
    analytics = get_analytics_summary()

    plot_daily_screenings(analytics["daily_screenings"])
    plot_risk_distribution(analytics["risk_distribution"])
    plot_feedback_accuracy(analytics["feedback_accuracy"])


if __name__ == "__main__":
    show_all_analytics()
