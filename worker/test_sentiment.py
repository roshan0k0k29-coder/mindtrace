from transformers import pipeline

model = pipeline(
    "sentiment-analysis",
    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
)

print(model("I feel really hopeless today"))
print(model("I had a great day with my friends"))