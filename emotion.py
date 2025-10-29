from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline


class Emotion:
    def __init__(self, top_k: int | None = None):
        # Local pre-trained model loads
        self.top_k = top_k

        self.model_one_path = "./models/bhadresh_emotion"
        self.model_two_path = "./models/hartmann_emotion"

        self.model_one = AutoModelForSequenceClassification.from_pretrained(
            self.model_one_path
        )
        self.model_two = AutoModelForSequenceClassification.from_pretrained(
            self.model_two_path
        )

        self.tokenizer_one = AutoTokenizer.from_pretrained(self.model_one_path)
        self.tokenizer_two = AutoTokenizer.from_pretrained(self.model_two_path)

        self.classifier_one = pipeline(
            "text-classification",
            model=self.model_one,
            tokenizer=self.tokenizer_one,
            top_k=self.top_k,
        )
        self.classifier_two = pipeline(
            "text-classification",
            model=self.model_two,
            tokenizer=self.tokenizer_two,
            top_k=self.top_k,
        )

    def classify_model_one(self, user_input: str):
        return self.classifier_one(user_input)

    def classify_model_two(self, user_input: str):
        return self.classifier_two(user_input)


if __name__ == "__main__":
    from pprint import pprint

    emotion = Emotion(1)
    sentence: str = "I am feeling happy"
    pprint(emotion.classify_model_one(sentence))
    print()
    pprint(emotion.classify_model_two(sentence))
