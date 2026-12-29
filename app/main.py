import logging
import os

from dotenv import load_dotenv
from openai import OpenAI

from .agent import answer_question
from .database import require_database
from .execution_logger import save_execution_record


def main():
    require_database()
    load_dotenv()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY was not found in the environment."
        )

    user_question = input(
        "Ask a customer analytics question: "
    )

    result = answer_question(OpenAI(api_key=api_key), user_question)

    print("\nAnswer:")
    print(result.text)

    print("\nExecution summary:")

    for metric, value in result.metrics.summary().items():
        print(f"{metric}: {value}")

    save_execution_record(
        question=user_question,
        answer=result.text,
        metrics=result.metrics,
    )


if __name__ == "__main__":
    main()
