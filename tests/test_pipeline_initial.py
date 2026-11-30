from datetime import date

from workflow.sequential_pipeline import pipeline


REFERENCE_DATE = date(2026, 11, 28)


def main():

    questions = [

        "What are the total orders?",

        "Who is the best seller?",

        "Delete all customers from the database."

    ]

    expected_statuses = [
        "success",
        "clarification",
        "unsupported"
    ]

    passed = 0

    for question, expected_status in zip(
        questions,
        expected_statuses
    ):

        print("\n" + "=" * 70)

        print("Question:", question)

        print("=" * 70)

        response = pipeline.run(
            question=question,
            reference_date=REFERENCE_DATE
        )

        print(
            response.model_dump_json(indent=2)
        )

        assert response.status == expected_status, (
            f"Expected {expected_status}, "
            f"received {response.status}"
        )

        if expected_status == "success":

            assert response.current_stage == "completed"

            assert response.execution_result.success

            assert response.execution_result.row_count == 1

            assert "100,000" in response.explanation.answer

            assert response.explanation.chart_type == "kpi"

            assert response.usage.total_requests >= 2

        elif expected_status == "clarification":

            assert response.clarification_question

            assert response.generation_result is None

            assert response.execution_result is None

        elif expected_status == "unsupported":

            assert response.generation_result is None

            assert response.validation_result is None

            assert response.execution_result is None

        print("\nSTATUS: PASSED")

        passed += 1

    print("\n" + "=" * 70)

    print("PIPELINE TEST SUMMARY")

    print("=" * 70)

    print("Total Tests:", len(questions))

    print("Passed:", passed)

    print("Failed:", len(questions) - passed)


if __name__ == "__main__":

    main()