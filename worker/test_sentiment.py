try:
    from worker.sentiment import score_messages
except ModuleNotFoundError:
    from sentiment import score_messages

def main():
    messages = [
        "I feel really hopeless today",
        "I had a great day with my friends",
        "I went to the shop to buy milk",
        "",
    ]

    for text, result in zip(messages, score_messages(messages)):
        print(repr(text), "->", result)


if __name__ == "__main__":
    main()